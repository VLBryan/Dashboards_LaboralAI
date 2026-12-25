from __future__ import annotations

import re
from pathlib import Path
import pandas as pd

from config import DB_NAME
from mongodb import get_collection_df, get_mongo_client
from src.postulantes.cargar_datos import cargar_postulantes


EDU_RANK = {
    "sin_registro": 0,
    "Other": 1,
    "Certificate": 2,
    "Student": 3,
    "Diploma": 4,
    "Bachelor": 5,
    "Master": 6,
    "PhD": 7,
}

SKILL_LEVEL_MAP = {
    "beginner": "Beginner",
    "basic": "Basic",
    "básico": "Basic",
    "basico": "Basic",
    "intermediate": "Intermediate",
    "intermedio": "Intermediate",
    "advanced": "Advanced",
    "avanzado": "Advanced",
}

LANG_LEVEL_MAP = {
    "beginner": "Beginner",
    "basic": "Basic",
    "intermediate": "Intermediate",
    "advanced": "Advanced",
    "native": "Native",
}

LANG_RANK = {"sin_registro": 0, "Beginner": 1, "Basic": 2, "Intermediate": 3, "Advanced": 4, "Native": 5}


def _clean_text(series: pd.Series) -> pd.Series:
    return series.fillna("").astype(str).str.strip()


def _parse_ats_pct(val):
    if pd.isna(val):
        return pd.NA
    m = re.search(r"(\d+(?:\.\d+)?)", str(val))
    return float(m.group(1)) if m else pd.NA


def _parse_video_pct(val):
    if not isinstance(val, list) or len(val) == 0:
        return pd.NA
    pcts = [
        float(item["percentWatched"])
        for item in val
        if isinstance(item, dict) and item.get("percentWatched") is not None
    ]
    return max(pcts) if pcts else pd.NA


def _clean_emp_level(val) -> str:
    if pd.isna(val):
        return "sin_registro"
    s = str(val).strip().lower()
    if s in {"", "n/a", "sin clasificar", "ninguno"}:
        return "sin_registro"
    if "entry" in s or "practicante" in s:
        return "junior_entry"
    if "mid-level" in s or "intermediate" in s or "semi-senior" in s:
        return "junior_mid"
    if "intermedio / senior" in s:
        return "mid_senior"
    if "senior" in s or "expert" in s:
        return "senior_expert"
    if s == "junior":
        return "junior"
    return s


def construir_dataframe_base(db_name: str = DB_NAME) -> pd.DataFrame:
    datos = cargar_postulantes(db_name=db_name)
    u = datos["usuarios_base"].copy()

    with get_mongo_client() as client:
        cvs = get_collection_df(client, db_name=db_name, coll_name="cvs")

    # Base: 1 fila por postulante único (4,218+)
    base = pd.DataFrame({
        "user_id": u["_id"].astype(str),
        "is_active": u["isActive"].astype(bool),
        "role": u["role"].fillna("sin_registro").astype(str).str.strip(),
        "has_invitation_code": (_clean_text(u["invitationCode"]) != "").astype(int) if "invitationCode" in u.columns else 0,
    }).drop_duplicates(subset=["user_id"])

    # Mapa completo cv_id -> user_id (rescata los CVs secundarios)
    cvs = cvs.copy()
    cvs["cv_id"] = cvs["_id"].astype(str)
    cvs["user_id"] = cvs["user"].astype(str)
    cv_to_user = dict(zip(cvs["cv_id"], cvs["user_id"]))

    # Dominio 1: CVs (conteo total + CV principal)
    total_cvs = cvs.groupby("user_id").size().rename("total_cvs")
    cvs["_is_main_sort"] = cvs["isMain"].fillna(False).astype(bool).astype(int)
    cvs["_updated_sort"] = pd.to_datetime(cvs.get("updatedAt"), errors="coerce")
    cvs_main = (
        cvs.sort_values(["user_id", "_is_main_sort", "_updated_sort"], ascending=[True, False, False])
        .drop_duplicates(subset=["user_id"])
        .copy()
    )
    cv_feats = pd.DataFrame({
        "user_id": cvs_main["user_id"],
        "has_cv": 1,
        "profession_clean": _clean_text(cvs_main["profession"]).str.lower() if "profession" in cvs_main.columns else "",
        "summary_len": _clean_text(cvs_main["summary"]).str.len() if "summary" in cvs_main.columns else 0,
        "has_linkedin": (_clean_text(cvs_main["linkedin"]) != "").astype(int) if "linkedin" in cvs_main.columns else 0,
        "has_phone": (_clean_text(cvs_main["phone"]) != "").astype(int) if "phone" in cvs_main.columns else 0,
        "location_clean": _clean_text(cvs_main["location"]).str.lower() if "location" in cvs_main.columns else "",
        "cv_type": cvs_main["cvType"].fillna("sin_registro").astype(str) if "cvType" in cvs_main.columns else "sin_registro",
        "page_count": pd.to_numeric(cvs_main["pageCount"], errors="coerce") if "pageCount" in cvs_main.columns else pd.NA,
        "corrected_words_count": pd.to_numeric(cvs_main["correctedWordsCount"], errors="coerce") if "correctedWordsCount" in cvs_main.columns else pd.NA,
    })
    cv_feats["has_location"] = (cv_feats["location_clean"] != "").astype(int)

    base = base.merge(total_cvs, on="user_id", how="left").merge(cv_feats, on="user_id", how="left")
    base["total_cvs"] = base["total_cvs"].fillna(0).astype(int)
    base["has_cv"] = base["has_cv"].fillna(0).astype(int)

    # Dominio 2: workexperiences
    we = datos["workexperiences"].copy()
    we["user_id"] = we["cv"].astype(str).map(cv_to_user)
    we = we[we["user_id"].notna()]
    we_type = _clean_text(we["type"]).str.lower()
    we_agg = we.assign(
        is_laboral=(we_type == "work_experience").astype(int),
        is_extra=(we_type == "extracurricular").astype(int),
        is_proj=(we_type == "project").astype(int),
        is_remote=we["remote"].fillna(False).astype(bool).astype(int),
        is_prog=we["inProgress"].fillna(False).astype(bool).astype(int),
    ).groupby("user_id").agg(
        n_work_exp_total=("cv", "size"),
        n_work_exp_laboral=("is_laboral", "sum"),
        n_extracurricular=("is_extra", "sum"),
        n_projects=("is_proj", "sum"),
        has_remote_exp=("is_remote", "max"),
        has_in_progress_exp=("is_prog", "max"),
    ).reset_index()
    base = base.merge(we_agg, on="user_id", how="left")

    # Dominio 2: educations
    ed = datos["educations"].copy()
    ed["user_id"] = ed["cv"].astype(str).map(cv_to_user)
    ed = ed[ed["user_id"].notna()]
    ed_type = ed["type"].fillna("sin_registro").astype(str).str.strip()
    ed_type = ed_type.replace({"": "sin_registro", "Universitario": "Bachelor"})
    ed_rank = ed_type.map(EDU_RANK).fillna(0).astype(int)
    inv_edu = {v: k for k, v in EDU_RANK.items()}
    ed_agg = ed.assign(
        is_cert=(ed_type == "Certificate").astype(int),
        edu_rank=ed_rank,
        is_prog=ed["inProgress"].fillna(False).astype(bool).astype(int),
    ).groupby("user_id").agg(
        n_educations=("cv", "size"),
        n_certificates=("is_cert", "sum"),
        _edu_rank=("edu_rank", "max"),
        is_studying_now=("is_prog", "max"),
    ).reset_index()
    ed_agg["highest_education_level"] = ed_agg["_edu_rank"].map(inv_edu).fillna("sin_registro")
    base = base.merge(ed_agg.drop(columns=["_edu_rank"]), on="user_id", how="left")

    # Dominio 2: skills
    sk = datos["skills"].copy()
    sk["user_id"] = sk["cv"].astype(str).map(cv_to_user)
    sk = sk[sk["user_id"].notna()]
    sk_type = _clean_text(sk["type"]).str.lower()
    sk_agg = sk.assign(
        is_hard=(sk_type == "hard").astype(int),
        is_soft=(sk_type == "soft").astype(int),
        is_lang=(sk_type == "language").astype(int),
    ).groupby("user_id").agg(
        n_skills_total=("cv", "size"),
        n_hard_skills=("is_hard", "sum"),
        n_soft_skills=("is_soft", "sum"),
        n_skills_lang=("is_lang", "sum"),
    ).reset_index()
    base = base.merge(sk_agg, on="user_id", how="left")

    # Dominio 2: languages
    lg = datos["languages"].copy()
    lg["user_id"] = lg["user"].astype(str)
    lg_name = _clean_text(lg["language"]).str.lower()
    lg_lvl = _clean_text(lg["level"]).str.lower().map(LANG_LEVEL_MAP).fillna("sin_registro")
    inv_lang = {v: k for k, v in LANG_RANK.items()}
    lg_agg = lg.assign(
        is_eng=lg_name.str.contains("ingl|english", regex=True).astype(int),
        lang_rank=lg_lvl.map(LANG_RANK).fillna(0).astype(int),
    ).groupby("user_id").agg(
        n_languages=("language", "size"),
        has_english=("is_eng", "max"),
        _lang_rank=("lang_rank", "max"),
    ).reset_index()
    lg_agg["max_lang_level"] = lg_agg["_lang_rank"].map(inv_lang).fillna("sin_registro")
    base = base.merge(lg_agg.drop(columns=["_lang_rank"]), on="user_id", how="left")

    # Dominio 3: user_events
    ue = datos["user_events"].copy()
    ue["user_id"] = ue["userId"].astype(str)
    ue_agg = ue.assign(
        cv_up=(ue["eventName"] == "cv_uploaded").astype(int),
        cv_cr=(ue["eventName"] == "cv_created").astype(int),
        cv_pr=(ue["eventName"] == "cv_set_as_primary").astype(int),
    ).groupby("user_id").agg(
        n_user_events_total=("eventName", "size"),
        n_cv_uploaded=("cv_up", "sum"),
        n_cv_created=("cv_cr", "sum"),
        n_cv_set_as_primary=("cv_pr", "sum"),
    ).reset_index()
    base = base.merge(ue_agg, on="user_id", how="left")

    # Dominio 3: courseenrollments
    ce = datos["courseenrollments"].copy()
    ce["user_id"] = ce["user"].astype(str)
    ce_agg = ce.assign(
        is_app=(ce["status"] == "APPROVED").astype(int),
        is_paid=(ce["status"] == "PAID").astype(int),
        is_exam=ce["examCompleted"].fillna(False).astype(bool).astype(int),
        vid_prog=ce["videoProgress"].apply(_parse_video_pct),
        exam_sc=pd.to_numeric(ce["examScore"], errors="coerce"),
        cert_paid=ce["certificatePaymentPaid"].fillna(False).astype(bool).astype(int),
    ).groupby("user_id").agg(
        n_courses_enrolled=("status", "size"),
        n_courses_approved=("is_app", "sum"),
        n_courses_paid=("is_paid", "sum"),
        n_exams_completed=("is_exam", "sum"),
        max_video_progress=("vid_prog", "max"),
        max_exam_score=("exam_sc", "max"),
        has_certificate_paid=("cert_paid", "max"),
    ).reset_index()
    base = base.merge(ce_agg, on="user_id", how="left")

    # Dominio 3: employabilities
    em = datos["employabilities"].copy()
    em["user_id"] = em["user"].astype(str)
    em_runs = em.groupby("user_id").size().rename("n_employability_runs").reset_index()
    em["_upd"] = pd.to_datetime(em.get("updatedAt"), errors="coerce")
    em_last = (
        em[em["score"].notna()]
        .sort_values(["user_id", "_upd"], ascending=[True, False])
        .drop_duplicates(subset=["user_id"])
    )
    em_feats = pd.DataFrame({
        "user_id": em_last["user_id"],
        "last_employability_score": pd.to_numeric(em_last["score"], errors="coerce"),
        "last_ats_compatibility": em_last["ats_compatibility"].apply(_parse_ats_pct),
        "employability_level_clean": em_last["level"].apply(_clean_emp_level),
    })
    base = base.merge(em_runs, on="user_id", how="left").merge(em_feats, on="user_id", how="left")

    # Dominio 3: IA y quiz
    ac = datos["aiconversations"].copy()
    ac_agg = ac.assign(user_id=ac["user"].astype(str)).groupby("user_id").size().rename("n_ai_conversations").reset_index()
    am = datos["aimessages"].copy()
    am_agg = (
        am[am["role"] == "user"]
        .assign(user_id=am["user"].astype(str))
        .groupby("user_id").size().rename("n_ai_user_messages").reset_index()
    )
    qr = datos["quizresults"].copy()
    qr_agg = qr.assign(user_id=qr["user"].astype(str)).groupby("user_id").size().rename("n_quiz_results").reset_index()
    base = base.merge(ac_agg, on="user_id", how="left").merge(am_agg, on="user_id", how="left").merge(qr_agg, on="user_id", how="left")
    base["has_quiz_result"] = (base["n_quiz_results"].fillna(0) > 0).astype(int)

    # Dominio 4: applications (solo con user no nulo)
    ap = datos["applications"].copy()
    ap = ap[ap["user"].notna()].copy()
    ap["user_id"] = ap["user"].astype(str)
    ap_st = _clean_text(ap["applicationStatus"]).str.upper()
    ap_agg = ap.assign(
        is_sent=ap_st.isin(["ENVIADO", "POSTULADO"]).astype(int),
        is_rev=ap_st.isin(["EN_REVISION", "EVALUACION"]).astype(int),
        is_int=(ap_st == "ENTREVISTA").astype(int),
        is_sel=ap_st.isin(["SELECCIONADO", "ACEPTADO"]).astype(int),
        is_rej=ap_st.isin(["DESCARTADO", "RETIRADO"]).astype(int),
    ).groupby("user_id").agg(
        n_applications_total=("applicationStatus", "size"),
        n_applications_sent=("is_sent", "sum"),
        n_applications_in_review=("is_rev", "sum"),
        n_applications_interview=("is_int", "sum"),
        n_applications_selected=("is_sel", "sum"),
        n_applications_rejected=("is_rej", "sum"),
    ).reset_index()
    base = base.merge(ap_agg, on="user_id", how="left")

    # Dominio 4: savedjobs
    sj = datos["savedjobs"].copy()
    sj_agg = sj.assign(user_id=sj["user"].astype(str)).groupby("user_id").size().rename("n_saved_jobs").reset_index()
    base = base.merge(sj_agg, on="user_id", how="left")

    # Dominio 4: usercredits (columna origen: creditsAmmount con doble 'm')
    uc = datos["usercredits"].copy()
    uc["user_id"] = uc["userId"].astype(str)
    uc_agg = uc.assign(
        amt=pd.to_numeric(uc["creditsAmmount"], errors="coerce").fillna(0),
        is_wel=(uc["eventName"] == "welcome_credits").astype(int),
    ).groupby("user_id").agg(
        credits_balance=("amt", "sum"),
        n_credit_movements=("eventName", "size"),
        n_welcome_credits=("is_wel", "sum"),
    ).reset_index()
    base = base.merge(uc_agg, on="user_id", how="left")

    # Dominio 4: creditoperations (solo válidas)
    co = datos["creditoperations"].copy()
    co_ok = co[(co["status"] == "completed") & (co["creditRestored"].fillna(False) == False)].copy()
    co_ok["user_id"] = co_ok["userId"].astype(str)
    co_agg = co_ok.assign(
        op_first_cv=(co_ok["event"] == "first_cv").astype(int),
        op_ikigai=(co_ok["event"] == "ikigai_profile").astype(int),
        op_upload_cv=(co_ok["event"] == "upload_cv").astype(int),
        op_feedback=(co_ok["event"] == "feedback_employability").astype(int),
        op_compat=(co_ok["event"] == "job_compatibility_analysis").astype(int),
        op_enhance=(co_ok["event"] == "cv_enhancement").astype(int),
    ).groupby("user_id").agg(
        n_credit_ops_validas=("event", "size"),
        n_op_first_cv=("op_first_cv", "sum"),
        n_op_ikigai=("op_ikigai", "sum"),
        n_op_upload_cv=("op_upload_cv", "sum"),
        n_op_feedback_emp=("op_feedback", "sum"),
        n_op_job_compat=("op_compat", "sum"),
        n_op_cv_enhance=("op_enhance", "sum"),
    ).reset_index()
    base = base.merge(co_agg, on="user_id", how="left")

    # Dominio 4: payments
    pa = datos["payments"].copy()
    pa_ok = pa[pa["status"] == "approved"].copy()
    pa_ok["user_id"] = pa_ok["userId"].astype(str)
    pa_agg = pa_ok.assign(amt=pd.to_numeric(pa_ok["amount"], errors="coerce").fillna(0)).groupby("user_id").agg(
        n_payments_approved=("amount", "size"),
        total_paid_pen=("amt", "sum"),
    ).reset_index()
    base = base.merge(pa_agg, on="user_id", how="left")
    base["has_payment"] = (base["n_payments_approved"].fillna(0) > 0).astype(int)

    # Rellenar conteos y flags nulos con 0
    zero_cols = [c for c in base.columns if c.startswith(("n_", "has_", "is_studying", "credits_", "total_paid_pen"))]
    for c in zero_cols:
        base[c] = base[c].fillna(0)

    cat_cols = ["highest_education_level", "max_lang_level", "employability_level_clean", "cv_type"]
    for c in cat_cols:
        if c in base.columns:
            base[c] = base[c].fillna("sin_registro")

    return base


if __name__ == "__main__":
    df_base = construir_dataframe_base()
    out_dir = Path("data")
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / "postulantes_base.csv"
    df_base.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"OK -> {out_path} | shape={df_base.shape} | user_id unicos={df_base['user_id'].nunique()} | nulos user_id={int(df_base['user_id'].isna().sum())}")