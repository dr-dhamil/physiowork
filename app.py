import datetime
import pandas as pd
import streamlit as st

from ai_assistant import generate_clinical_insights, get_gemini_api_key
from db_manager import (
    authenticate_staff,
    col_val,
    db_connected,
    filter_by_clinic,
    get_branches_list,
    get_clinic_settings,
    get_data,
    save_data,
)
from module_admin import render_admin_panel
from module_assessment import BODY_REGIONS, render_assessment_page
from module_frontdesk import render_frontdesk_page
from pdf_utils import create_assessment_pdf

st.set_page_config(
    page_title="Dr. Geetanjali's PhysioWorks — Clinical Management",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
        --navy: #1B365D;
        --navy-dark: #11223B;
        --orange: #F47920;
        --orange-hover: #D96412;
        --canvas: #F8FAFC;
        --surface: #FFFFFF;
        --border: #E2E8F0;
        --text-main: #0F172A;
        --text-muted: #475569;
    }
    .stApp { background-color: var(--canvas); color: var(--text-main); }
    .block-container { padding-top: 1.2rem; padding-bottom: 2.4rem; max-width: 1400px; }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, var(--navy) 0%, var(--navy-dark) 100%);
        border-right: 2px solid var(--orange);
    }
    [data-testid="stSidebar"] .stMarkdown,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] span { color: #F8FAFC !important; }
    [data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] > div {
        background-color: rgba(255, 255, 255, 0.12);
        color: #FFFFFF !important;
        border-color: rgba(255, 255, 255, 0.24);
    }

    .tv-hero {
        background: #FFFFFF;
        border: 1px solid var(--border);
        border-left: 5px solid var(--orange);
        border-radius: 12px;
        padding: 20px 24px;
        margin-bottom: 16px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .tv-eyebrow {
        display: inline-block;
        background: #FFF7ED;
        color: var(--orange-hover);
        border: 1px solid #FDBA74;
        font-size: 0.74rem;
        font-weight: 700;
        padding: 3px 10px;
        border-radius: 999px;
        margin-bottom: 6px;
    }
    .tv-hero h1 { color: var(--navy) !important; margin: 0 0 4px 0; font-size: 1.6rem; font-weight: 700; }
    .tv-hero p { color: var(--text-muted); margin: 0; font-size: 0.92rem; }

    .ui-card, .tv-card, .login-card {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 18px 20px;
        margin-bottom: 14px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    }
    .patient-strip {
        background: #FFFFFF;
        border: 1px solid var(--border);
        border-left: 4px solid var(--orange);
        border-radius: 10px;
        padding: 12px 16px;
        margin-bottom: 14px;
    }
    .section-heading {
        color: var(--navy) !important;
        font-size: 1.06rem;
        font-weight: 700;
        margin: 0 0 12px 0;
        padding-bottom: 6px;
        border-bottom: 1px solid var(--border);
    }
    .stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
        background-color: var(--orange) !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        padding: 0.48rem 1.05rem !important;
    }
    .stButton > button:hover, .stFormSubmitButton > button:hover, .stDownloadButton > button:hover {
        background-color: var(--orange-hover) !important;
        color: #FFFFFF !important;
    }
    [data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid var(--border);
        border-top: 3px solid var(--navy);
        border-radius: 10px;
        padding: 12px 16px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

ROLE_MENUS = {
    "Admin / Clinic Owner": [
        "Home Overview",
        "Front Desk & Queue",
        "Clinical Assessment",
        "Patient Directory",
        "Daily Treatment Log",
        "Billing & Reminders",
        "Progress & Summary",
        "Admin Panel & Settings",
    ],
    "Physiotherapist": [
        "Home Overview",
        "Front Desk & Queue",
        "Clinical Assessment",
        "Patient Directory",
        "Daily Treatment Log",
        "Progress & Summary",
    ],
    "Front Desk": [
        "Home Overview",
        "Front Desk & Queue",
        "Patient Directory",
        "Billing & Reminders",
        "Progress & Summary",
    ],
}


def render_patient_banner(patients_df: pd.DataFrame, selected_pid: str) -> str:
    pid_col = col_val(patients_df, ["patient_id", "Patient_ID"])
    name_col = col_val(patients_df, ["name", "Name"])
    phone_col = col_val(patients_df, ["phone", "Phone"])
    gender_col = col_val(patients_df, ["gender", "Gender"])
    hist_col = col_val(patients_df, ["medical_history", "Medical_History"])
    clinic_col = col_val(patients_df, ["clinic", "Clinic"])

    row = patients_df[patients_df[pid_col] == selected_pid]
    if row.empty:
        return ""
    r = row.iloc[0]
    p_name = r.get(name_col, "N/A") if name_col else "N/A"
    p_phone = r.get(phone_col, "N/A") if phone_col else "N/A"
    p_gender = r.get(gender_col, "N/A") if gender_col else "N/A"
    p_clinic = r.get(clinic_col, "A-3 Paschim Vihar") if clinic_col else "A-3 Paschim Vihar"
    p_hist = str(r.get(hist_col, "") or "").strip()

    st.markdown(
        f"""
        <div class="patient-strip">
            <strong>{p_name}</strong> &nbsp;•&nbsp;
            <strong>ID:</strong> <code>{selected_pid}</code> &nbsp;•&nbsp;
            <strong>Gender:</strong> {p_gender} &nbsp;•&nbsp;
            <strong>Phone:</strong> {p_phone} &nbsp;•&nbsp;
            <strong>Clinic:</strong> {p_clinic}
        </div>
        """,
        unsafe_allow_html=True,
    )
    if p_hist:
        alert_keywords = [
            "diabet", "hypertens", "bp", "anticoagulant", "blood thinner",
            "pregnan", "osteopor", "cancer", "surger", "fracture", "pacemaker",
        ]
        if any(k in p_hist.lower() for k in alert_keywords):
            st.warning(f"⚠️ **Precaution Flags:** {p_hist}")
        else:
            st.info(f"📋 **Medical History:** {p_hist}")
    return p_hist


cfg = get_clinic_settings()
branches = get_branches_list()

if "auth_user" not in st.session_state:
    st.session_state["auth_user"] = None

if st.session_state["auth_user"] is None:
    st.markdown(
        f"""
        <div class="tv-hero">
            <span class="tv-eyebrow">Physiotherapy Clinic Management</span>
            <h1>{cfg.get('clinic_title')}</h1>
            <p>{cfg.get('clinic_tagline')}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    _, col_mid, _ = st.columns([1, 1.25, 1])
    with col_mid:
        st.markdown('<div class="login-card">', unsafe_allow_html=True)
        try:
            st.image(cfg.get("logo_path", "image_500b64.jpg"), width=180)
        except Exception:
            pass
        with st.form("staff_login_form"):
            login_email = st.text_input("Email or Staff ID", value="dr.geetanjali@physioworks.in")
            login_pass = st.text_input("Password", type="password", placeholder="Enter password")
            login_branch = st.selectbox("Clinic Branch", branches + ["All Clinics"])
            if st.form_submit_button("Sign In"):
                user_rec = authenticate_staff(login_email, login_pass)
                if user_rec:
                    if user_rec.get("role") != "Admin / Clinic Owner" and login_branch == "All Clinics":
                        login_branch = user_rec.get("assigned_clinic") or branches[0]
                    st.session_state["auth_user"] = user_rec
                    st.session_state["active_clinic"] = login_branch
                    st.rerun()
                else:
                    st.error("Invalid credentials.")
        with st.expander("Default Clinic Staff Credentials"):
            st.markdown(
                """
                - **Admin / Clinic Owner:** `dr.geetanjali@physioworks.in` / `admin123`
                - **Physiotherapist:** `physio@physioworks.in` / `physio123`
                - **Front Desk:** `desk@physioworks.in` / `desk123`
                """
            )
        st.markdown("</div>", unsafe_allow_html=True)
    st.stop()

current_user = st.session_state["auth_user"]
active_role = current_user.get("role", "Physiotherapist")
allowed_menus = ROLE_MENUS.get(active_role, ROLE_MENUS["Physiotherapist"])

with st.sidebar:
    try:
        st.image(cfg.get("logo_path", "image_500b64.jpg"), width=195)
    except Exception:
        st.markdown(f"### {cfg.get('clinic_title')}")

    st.markdown("---")
    st.markdown(f"**{current_user.get('full_name', 'Staff')}**")
    st.caption(active_role)

    branch_choices = branches + ["All Clinics"] if active_role == "Admin / Clinic Owner" else branches
    default_branch = st.session_state.get("active_clinic", branches[0])
    if default_branch not in branch_choices:
        default_branch = branch_choices[0]

    active_clinic = st.selectbox("Clinic Branch", branch_choices, index=branch_choices.index(default_branch))
    st.session_state["active_clinic"] = active_clinic
    menu = st.radio("Workspace", allowed_menus)

    st.markdown("---")
    st.caption("Gemini AI: Ready" if get_gemini_api_key() else "Gemini AI: Fallback Summary Mode")
    st.caption("Database: Supabase Connected" if db_connected else "Database: Session Memory")

    if st.button("Sign Out"):
        st.session_state["auth_user"] = None
        st.rerun()

patients_all = filter_by_clinic(get_data("patients"), active_clinic)
assessments_all = filter_by_clinic(get_data("assessments"), active_clinic)
logs_all = filter_by_clinic(get_data("daily_logs"), active_clinic)
appointments_all = filter_by_clinic(get_data("appointments"), active_clinic)
billing_all = filter_by_clinic(get_data("billing"), active_clinic)

if menu == "Home Overview":
    st.markdown(
        f"""
        <div class="tv-hero">
            <span class="tv-eyebrow">{active_clinic} • {active_role}</span>
            <h1>{cfg.get('clinic_title')}</h1>
            <p>{cfg.get('clinic_tagline')}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Active Patients", len(patients_all))
    k2.metric("Today's Queue", len(appointments_all))
    k3.metric("Assessments", len(assessments_all))
    k4.metric("Sessions Logged", len(logs_all))

    if not assessments_all.empty:
        st.markdown('<div class="tv-card"><div class="section-heading">Recent Clinical Assessments (Filterable)</div>', unsafe_allow_html=True)
        hf1, hf2 = st.columns([1.2, 2.0])
        with hf1:
            reg_flt = st.selectbox("Filter by Body Region", ["All Regions"] + BODY_REGIONS, key="home_reg_flt")
        with hf2:
            search_flt = st.text_input("Search Patient ID or Treatment", placeholder="Type ID or keyword...", key="home_search_flt")
        df_home = assessments_all.copy()
        if reg_flt != "All Regions" and "body_parts" in df_home.columns:
            df_home = df_home[df_home["body_parts"].astype(str).str.contains(reg_flt, case=False, na=False, regex=False)]
        if search_flt.strip():
            mask = df_home.apply(lambda r: search_flt.lower() in str(r.values).lower(), axis=1)
            df_home = df_home[mask]
        st.dataframe(df_home, width="stretch", hide_index=True)
        st.markdown("</div>", unsafe_allow_html=True)

elif menu == "Front Desk & Queue":
    render_frontdesk_page(active_clinic, patients_all)

elif menu == "Clinical Assessment":
    render_assessment_page(active_clinic, patients_all, assessments_all, render_patient_banner)

elif menu == "Patient Directory":
    st.markdown('<div class="tv-card"><div class="section-heading">Register New Patient</div>', unsafe_allow_html=True)
    with st.form("reg_form"):
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("Full Name*")
            email = st.text_input("Email")
            gender = st.selectbox("Gender", ["Female", "Male", "Other"])
            age_occ = st.text_input("Age / Occupation")
        with c2:
            phone = st.text_input("Phone*")
            dominant_side = st.selectbox("Dominant Side", ["Right", "Left", "Bilateral / Mixed"])
            referral = st.text_input("Referral Source")
            med_history = st.text_area("Medical History & Precautions")
        reg_clinic = st.selectbox(
            "Clinic Branch*",
            branches,
            index=0 if active_clinic == "All Clinics" else branches.index(active_clinic),
        )
        if st.form_submit_button("Save Patient"):
            if name and phone:
                all_p = get_data("patients")
                counter = len(all_p) + 1 if not all_p.empty else 1
                patient_id = f"PW{datetime.datetime.now().strftime('%m%y')}{counter:03d}"
                meta = [
                    x
                    for x in [
                        f"Profile: {age_occ.strip()}" if age_occ.strip() else "",
                        f"Dominant: {dominant_side}" if dominant_side else "",
                        f"Ref: {referral.strip()}" if referral.strip() else "",
                    ]
                    if x
                ]
                combined_hist = (
                    f"{med_history.strip()} | {' ; '.join(meta)}".strip(" |")
                    if meta
                    else med_history.strip()
                )
                save_data(
                    "patients",
                    {
                        "patient_id": patient_id,
                        "name": name.strip(),
                        "email": email.strip(),
                        "gender": gender,
                        "phone": phone.strip(),
                        "clinic": reg_clinic,
                        "medical_history": combined_hist,
                        "registration_date": str(datetime.date.today()),
                    },
                )
                st.success(f"Patient saved with ID `{patient_id}`.")
                st.rerun()
            else:
                st.error("Please enter Full Name and Phone.")
    st.markdown("</div>", unsafe_allow_html=True)

    if not patients_all.empty:
        st.markdown('<div class="tv-card"><div class="section-heading">Patient Directory & Search Filter</div>', unsafe_allow_html=True)
        pf1, pf2 = st.columns([2, 1])
        with pf1:
            p_query = st.text_input("Search by Name, Patient ID, or Phone", key="pat_dir_search")
        with pf2:
            g_filter = st.selectbox("Filter Gender", ["All", "Female", "Male", "Other"], key="pat_dir_gender")
        df_p = patients_all.copy()
        if p_query.strip():
            df_p = df_p[df_p.apply(lambda r: p_query.lower() in str(r.values).lower(), axis=1)]
        if g_filter != "All" and "gender" in df_p.columns:
            df_p = df_p[df_p["gender"] == g_filter]
        st.dataframe(df_p, width="stretch", hide_index=True)
        st.markdown("</div>", unsafe_allow_html=True)

elif menu == "Daily Treatment Log":
    pid_col = col_val(patients_all, ["patient_id", "Patient_ID"])
    if patients_all.empty or not pid_col:
        st.warning("Add a patient first under **Patient Directory**.")
    else:
        log_patient = st.selectbox("Select Patient", patients_all[pid_col].tolist())
        render_patient_banner(patients_all, log_patient)
        with st.form("daily_log_form"):
            c1, c2 = st.columns(2)
            with c1:
                log_date = st.date_input("Session Date*", datetime.date.today())
            with c2:
                current_vas = st.slider("Session NPRS (0-10)*", 0, 10, 3)
            treatment_given = st.text_area("Treatment Provided*")
            notes = st.text_area("Progress & Next-Session Notes")
            if st.form_submit_button("Save Treatment Log"):
                save_data(
                    "daily_logs",
                    {
                        "patient_id": log_patient,
                        "clinic": branches[0] if active_clinic == "All Clinics" else active_clinic,
                        "session_date": str(log_date),
                        "treatment_given": treatment_given,
                        "current_vas": int(current_vas),
                        "notes": notes.strip(),
                    },
                )
                st.success("Treatment log saved.")
                st.rerun()

elif menu == "Billing & Reminders":
    pid_col = col_val(patients_all, ["patient_id", "Patient_ID"])
    if patients_all.empty or not pid_col:
        st.warning("Add a patient first under **Patient Directory**.")
    else:
        with st.form("billing_entry_form"):
            c1, c2, c3 = st.columns(3)
            with c1:
                b_pid = st.selectbox("Patient*", patients_all[pid_col].tolist())
                b_pkg = st.selectbox(
                    "Package*",
                    ["Single Session", "5-Session Rehab Pack", "10-Session Recovery Pack", "Assessment + Initial Therapy"],
                )
            with c2:
                b_amt = st.number_input("Amount (INR)*", min_value=0, value=int(cfg.get("default_fee_inr", 800)), step=100)
                b_mode = st.selectbox("Payment Mode*", ["UPI", "Cash", "Card", "Pending"])
            with c3:
                b_status = st.selectbox("Status*", ["Paid", "Partial", "Pending"])
                b_followup = st.date_input("Next Follow-Up", datetime.date.today() + datetime.timedelta(days=2))
            if st.form_submit_button("Save Billing Entry"):
                inv_id = f"INV-{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"
                save_data(
                    "billing",
                    {
                        "invoice_id": inv_id,
                        "patient_id": b_pid,
                        "clinic": branches[0] if active_clinic == "All Clinics" else active_clinic,
                        "package_name": b_pkg,
                        "amount_inr": int(b_amt),
                        "payment_mode": b_mode,
                        "payment_status": b_status,
                        "next_followup": str(b_followup),
                        "date": str(datetime.date.today()),
                    },
                )
                st.success(f"Saved billing entry `{inv_id}`.")
                st.rerun()
        if not billing_all.empty:
            st.dataframe(billing_all, width="stretch", hide_index=True)

elif menu == "Progress & Summary":
    pid_col = col_val(patients_all, ["patient_id", "Patient_ID"])
    if patients_all.empty or not pid_col:
        st.warning("No patient records available.")
    else:
        dash_patient = st.selectbox("Select Patient", patients_all[pid_col].tolist())
        render_patient_banner(patients_all, dash_patient)
        p_asm = (
            assessments_all[assessments_all["patient_id"] == dash_patient]
            if (not assessments_all.empty and "patient_id" in assessments_all.columns)
            else pd.DataFrame()
        )
        p_row = patients_all[patients_all[pid_col] == dash_patient].iloc[0].to_dict()
        latest_asm = p_asm.iloc[-1].to_dict() if not p_asm.empty else None
        if latest_asm:
            st.markdown('<div class="tv-card"><div class="section-heading">On-Demand AI Clinical Summary</div>', unsafe_allow_html=True)
            if st.button("Generate AI Summary"):
                with st.spinner("Generating clinical summary..."):
                    st.markdown(generate_clinical_insights(latest_asm, detailed_plan=False))
            st.markdown("</div>", unsafe_allow_html=True)
        pdf_bytes = create_assessment_pdf(
            p_row,
            asm_row=latest_asm,
            clinic_title=cfg.get("clinic_title"),
            logo_path=cfg.get("logo_path", "image_500b64.jpg"),
        )
        st.download_button(
            "Download Assessment PDF",
            data=pdf_bytes,
            file_name=f"{dash_patient}_assessment.pdf",
            mime="application/pdf",
        )

elif menu == "Admin Panel & Settings":
    render_admin_panel()

