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
    update_record,
)
from module_admin import render_admin_panel
from module_assessment import BODY_REGIONS, render_assessment_page
from pdf_utils import create_assessment_pdf

st.set_page_config(
    page_title="Dr. Geetanjali's PhysioWorks — Clinic OS",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- TIVEQO-INSPIRED CLEAN WORKSPACE + CLINIC NAVY (#1B365D) & ORANGE (#F47920) ---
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
    .block-container { padding-top: 1.15rem; padding-bottom: 2.4rem; max-width: 1420px; }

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

    .tv-topbar {
        background: #FFFFFF;
        border: 1px solid var(--border);
        border-left: 5px solid var(--orange);
        border-radius: 12px;
        padding: 16px 22px;
        margin-bottom: 14px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .tv-topbar h1 { color: var(--navy) !important; margin: 0 0 2px 0; font-size: 1.48rem; font-weight: 700; }
    .tv-topbar p { color: var(--text-muted); margin: 0; font-size: 0.88rem; }

    .ui-card, .tv-card, .login-card {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 16px 18px;
        margin-bottom: 14px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    }
    .queue-pill {
        background: #FFF7ED;
        border: 1px solid #FDBA74;
        border-left: 4px solid var(--orange);
        border-radius: 8px;
        padding: 10px 12px;
        margin-bottom: 8px;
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
        font-size: 1.04rem;
        font-weight: 700;
        margin: 0 0 10px 0;
        padding-bottom: 6px;
        border-bottom: 1px solid var(--border);
    }
    .stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
        background-color: var(--orange) !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        padding: 0.45rem 1.0rem !important;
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
        padding: 12px 14px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

ROLE_MENUS = {
    "Admin / Clinic Owner": [
        "Today",
        "Patients",
        "Clinical Assessment",
        "Daily Treatment Log",
        "Billing",
        "Reports & Protocol ML",
        "Staff",
        "Settings",
    ],
    "Physiotherapist": [
        "Today",
        "Patients",
        "Clinical Assessment",
        "Daily Treatment Log",
        "Reports & Protocol ML",
    ],
    "Front Desk": [
        "Today",
        "Patients",
        "Billing",
        "Staff",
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
            <strong>Clinic ID:</strong> <code>{selected_pid}</code> &nbsp;•&nbsp;
            <strong>Gender (3D Model):</strong> {p_gender} &nbsp;•&nbsp;
            <strong>Phone:</strong> {p_phone} &nbsp;•&nbsp;
            <strong>Branch:</strong> {p_clinic}
        </div>
        """,
        unsafe_allow_html=True,
    )
    if p_hist:
        alert_keywords = [
            "diabet", "hypertens", "bp", "anticoagulant", "blood thinner",
            "pregnan", "osteopor", "cancer", "surger", "fracture", "pacemaker", "metal implant",
        ]
        if any(k in p_hist.lower() for k in alert_keywords):
            st.warning(f"⚠️ **Contraindications / Precautions:** {p_hist}")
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
        <div class="tv-topbar">
            <h1>🩺 {cfg.get('clinic_title')}</h1>
            <p>{cfg.get('clinic_tagline')} • Sign in to Clinic Workspace</p>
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
        with st.expander("Default Staff Credentials"):
            st.markdown(
                """
                - **Admin / Owner:** `dr.geetanjali@physioworks.in` / `admin123` or `dhamil@physioworks.in` / `admin123`
                - **Physiotherapist:** `physio@physioworks.in` / `physio123`
                - **Front Desk:** `desk@physioworks.in` / `desk123`
                """
            )
        st.markdown("</div>", unsafe_allow_html=True)
    st.stop()

current_user = st.session_state["auth_user"]
active_role = current_user.get("role", "Physiotherapist")
allowed_menus = ROLE_MENUS.get(active_role, ROLE_MENUS["Physiotherapist"])

# Handle instant navigation jump (e.g. "Proceed to Patient Assessment" right after registration)
if "nav_override" in st.session_state and st.session_state["nav_override"] in allowed_menus:
    st.session_state["main_nav_radio"] = st.session_state.pop("nav_override")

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

    active_clinic = st.selectbox("Clinic Switcher", branch_choices, index=branch_choices.index(default_branch))
    st.session_state["active_clinic"] = active_clinic
    menu = st.radio("Navigation", allowed_menus, key="main_nav_radio")

    st.markdown("---")
    st.caption("Gemini AI: Ready" if get_gemini_api_key() else "Gemini AI: Fallback Summary Mode")
    st.caption("Supabase Sync: Active" if db_connected else "Storage: Session Memory")

    if st.button("Sign Out"):
        st.session_state["auth_user"] = None
        st.rerun()

patients_all = filter_by_clinic(get_data("patients"), active_clinic)
assessments_all = filter_by_clinic(get_data("assessments"), active_clinic)
logs_all = filter_by_clinic(get_data("daily_logs"), active_clinic)
appointments_all = filter_by_clinic(get_data("appointments"), active_clinic)
billing_all = filter_by_clinic(get_data("billing"), active_clinic)

# ==============================================================================
# 1. TODAY (FRONT DESK LIVE QUEUE + HOURLY SCHEDULE + WALK-IN)
# ==============================================================================
if menu == "Today":
    st.markdown(
        f"""
        <div class="tv-topbar">
            <h1>Today • {active_clinic}</h1>
            <p>{cfg.get('clinic_title')} • Live Front-Desk Queue & Hourly Clinician Schedule</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    today_str = str(datetime.date.today())
    df_today = appointments_all.copy()
    if not df_today.empty and "appointment_date" in df_today.columns:
        df_today = df_today[df_today["appointment_date"].astype(str) == today_str]

    treated_cnt = len(df_today[df_today["status"] == "Treated"]) if (not df_today.empty and "status" in df_today.columns) else 0
    waiting_cnt = len(df_today[df_today["status"] == "Waiting"]) if (not df_today.empty and "status" in df_today.columns) else 0
    insess_cnt = len(df_today[df_today["status"] == "In Session"]) if (not df_today.empty and "status" in df_today.columns) else 0
    noshow_cnt = len(df_today[df_today["status"] == "No-Show"]) if (not df_today.empty and "status" in df_today.columns) else 0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Treated", treated_cnt)
    m2.metric("Waiting", waiting_cnt)
    m3.metric("In Session", insess_cnt)
    m4.metric("No-Show", noshow_cnt)

    q_col, sched_col = st.columns([1.05, 1.35])

    with q_col:
        st.markdown('<div class="tv-card"><div class="section-heading">Walk-In & Quick Booking</div>', unsafe_allow_html=True)
        pid_col = col_val(patients_all, ["patient_id", "Patient_ID"])
        name_col = col_val(patients_all, ["name", "Name"])
        if patients_all.empty or not pid_col:
            st.info("Register a patient under **Patients** first to add a Walk-In or Appointment.")
        else:
            with st.form("walkin_form"):
                p_opts = patients_all[pid_col].tolist()
                def _pfmt(pid):
                    m = patients_all[patients_all[pid_col] == pid]
                    return f"{pid} • {m.iloc[0][name_col]}" if (not m.empty and name_col) else pid

                w_pid = st.selectbox("Patient*", p_opts, format_func=_pfmt)
                wc1, wc2 = st.columns(2)
                with wc1:
                    w_time = st.selectbox("Time Slot", ["09:00 AM", "10:00 AM", "11:00 AM", "12:00 PM", "02:00 PM", "04:00 PM", "05:00 PM"])
                    w_status = st.selectbox("Initial Status", ["Waiting", "In Session", "Booked"])
                with wc2:
                    w_therapist = st.selectbox("Therapist", ["Dr. Geetanjali", "Dr. Dhamil", "Senior Physiotherapist"])
                    w_service = st.selectbox("Service", ["IFT • 30 min • ₹600", "Initial Assessment • 45 min • ₹1000", "Follow-Up Session • 40 min • ₹800", "CryoPush • 25 min • ₹650"])
                if st.form_submit_button("+ Add Walk-In / Book"):
                    p_row = patients_all[patients_all[pid_col] == w_pid].iloc[0]
                    save_data(
                        "appointments",
                        {
                            "appointment_id": f"APT-{datetime.datetime.now().strftime('%H%M%S')}",
                            "patient_id": w_pid,
                            "patient_name": p_row.get(name_col, w_pid) if name_col else w_pid,
                            "clinic": branches[0] if active_clinic == "All Clinics" else active_clinic,
                            "appointment_date": today_str,
                            "time_slot": w_time,
                            "therapist": w_therapist,
                            "service": w_service,
                            "status": w_status,
                        },
                    )
                    st.success("Added to Today's Queue.")
                    st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown('<div class="tv-card"><div class="section-heading">Live Queue (Waiting & In Session)</div>', unsafe_allow_html=True)
        if df_today.empty:
            st.caption("No queue entries for today yet.")
        else:
            for idx, r in df_today.iterrows():
                aid = r.get("appointment_id", "")
                st.markdown(
                    f"""
                    <div class="queue-pill">
                        <strong>{r.get('patient_name', r.get('patient_id'))}</strong> (<code>{r.get('patient_id')}</code>) — <strong>{r.get('status')}</strong><br/>
                        <small>{r.get('time_slot')} • {r.get('therapist')} • {r.get('service')}</small>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                ac1, ac2, ac3 = st.columns(3)
                with ac1:
                    if st.button("Assess / Re-Assess", key=f"q_asm_{aid}_{idx}"):
                        st.session_state["selected_patient_for_asm"] = r.get("patient_id")
                        st.session_state["nav_override"] = "Clinical Assessment"
                        st.rerun()
                with ac2:
                    if st.button("Mark Treated", key=f"q_tr_{aid}_{idx}"):
                        update_record("appointments", "appointment_id", aid, {"status": "Treated"})
                        st.rerun()
                with ac3:
                    if st.button("Create Bill", key=f"q_bl_{aid}_{idx}"):
                        st.session_state["selected_patient_for_bill"] = r.get("patient_id")
                        st.session_state["nav_override"] = "Billing"
                        st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    with sched_col:
        st.markdown('<div class="tv-card"><div class="section-heading">All of Today • Hourly Schedule</div>', unsafe_allow_html=True)
        t_filter = st.radio("Therapist Filter", ["All therapists", "Dr. Geetanjali", "Dr. Dhamil", "Senior Physiotherapist"], horizontal=True)
        df_sched = df_today.copy()
        if t_filter != "All therapists" and not df_sched.empty and "therapist" in df_sched.columns:
            df_sched = df_sched[df_sched["therapist"] == t_filter]
        if df_sched.empty:
            st.info("No scheduled appointments match the selected therapist filter.")
        else:
            st.dataframe(df_sched, width="stretch", hide_index=True)
        st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# 2. PATIENTS (REGISTRATION -> GENERATE CLINIC ID -> IMMEDIATE ASSESSMENT CTA)
# ==============================================================================
elif menu == "Patients":
    st.markdown(
        f"""
        <div class="tv-topbar">
            <h1>Patients • {active_clinic}</h1>
            <p>Register patient, generate Clinic ID, and launch Initial Assessment or Re-Assessment directly</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Banner right after registration offering one-click jump to Clinical Assessment
    just_created_pid = st.session_state.get("just_registered_pid")
    if just_created_pid:
        st.success(f"✅ Patient registered with Clinic ID **`{just_created_pid}`**.")
        if st.button(f"🩺 Start Initial Clinical Assessment for {just_created_pid}", key="btn_start_asm_after_reg"):
            st.session_state["selected_patient_for_asm"] = just_created_pid
            st.session_state.pop("just_registered_pid", None)
            st.session_state["nav_override"] = "Clinical Assessment"
            st.rerun()

    with st.expander("➕ New Patient Registration (Two-Column Intake)", expanded=patients_all.empty):
        with st.form("reg_form"):
            col_l, col_r = st.columns(2)
            with col_l:
                st.markdown("**Personal & Contact Details**")
                name = st.text_input("Full Name*")
                phone = st.text_input("Phone (+91)*")
                g1, g2 = st.columns(2)
                with g1:
                    gender = st.selectbox("Gender* (Drives 3D Model)", ["Female", "Male", "Other"])
                with g2:
                    age_occ = st.text_input("Age / Occupation", placeholder="e.g., 38 yrs • IT Professional")
                area_city = st.text_input("Area / City / PIN", placeholder="Paschim Vihar, New Delhi 110063")
                reg_clinic = st.selectbox(
                    "Home Clinic Branch*",
                    branches,
                    index=0 if active_clinic == "All Clinics" else branches.index(active_clinic),
                )
            with col_r:
                st.markdown("**Contraindications & Referral Details**")
                contra_pills = st.multiselect(
                    "Contraindications & Medical Precautions",
                    ["None known", "Pacemaker", "Pregnancy", "Metal implant", "Diabetes", "High blood pressure", "Recent fracture"],
                    default=["None known"],
                )
                med_notes = st.text_area("Additional Medical / Surgical History", height=85)
                r1, r2 = st.columns(2)
                with r1:
                    dominant_side = st.selectbox("Dominant Side", ["Right", "Left", "Bilateral / Mixed"])
                with r2:
                    referral = st.text_input("Referred By / Source", placeholder="Dr. / Google / Walk-in")

            if st.form_submit_button("Register Patient & Generate Clinic ID"):
                if name and phone:
                    all_p = get_data("patients")
                    counter = len(all_p) + 1 if not all_p.empty else 1
                    patient_id = f"PW{datetime.datetime.now().strftime('%m%y')}{counter:03d}"
                    contra_clean = [c for c in contra_pills if c != "None known"]
                    meta_parts = [
                        f"Contraindications: {', '.join(contra_clean)}" if contra_clean else "",
                        med_notes.strip(),
                        f"Profile: {age_occ.strip()}" if age_occ.strip() else "",
                        f"Dominant: {dominant_side}",
                        f"Address: {area_city.strip()}" if area_city.strip() else "",
                        f"Referral: {referral.strip()}" if referral.strip() else "",
                    ]
                    combined_hist = " | ".join([m for m in meta_parts if m])

                    save_data(
                        "patients",
                        {
                            "patient_id": patient_id,
                            "name": name.strip(),
                            "phone": phone.strip(),
                            "gender": gender,
                            "clinic": reg_clinic,
                            "medical_history": combined_hist,
                            "registration_date": str(datetime.date.today()),
                        },
                    )
                    st.session_state["just_registered_pid"] = patient_id
                    st.rerun()
                else:
                    st.error("Please enter both Full Name and Phone.")

    if not patients_all.empty:
        st.markdown('<div class="tv-card"><div class="section-heading">Patient Directory & Quick Assessment Launcher</div>', unsafe_allow_html=True)
        pf1, pf2, pf3 = st.columns([1.8, 1.0, 1.2])
        with pf1:
            p_query = st.text_input("Search Name, Clinic ID, or Phone", key="pat_dir_search")
        with pf2:
            g_filter = st.selectbox("Filter Gender", ["All", "Female", "Male", "Other"], key="pat_dir_gender")
        with pf3:
            pid_col = col_val(patients_all, ["patient_id", "Patient_ID"])
            name_col = col_val(patients_all, ["name", "Name"])
            quick_pid = st.selectbox(
                "Quick Launch Assessment for",
                patients_all[pid_col].tolist(),
                format_func=lambda x: f"{x} • {patients_all[patients_all[pid_col]==x].iloc[0][name_col]}" if name_col else x,
            )

        if st.button("🩺 Open Assessment / Re-Assessment for Selected Patient"):
            st.session_state["selected_patient_for_asm"] = quick_pid
            st.session_state["nav_override"] = "Clinical Assessment"
            st.rerun()

        df_p = patients_all.copy()
        if p_query.strip():
            df_p = df_p[df_p.apply(lambda r: p_query.lower() in str(r.values).lower(), axis=1)]
        if g_filter != "All" and "gender" in df_p.columns:
            df_p = df_p[df_p["gender"] == g_filter]
        st.dataframe(df_p, width="stretch", hide_index=True)
        st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# 3. CLINICAL ASSESSMENT & RE-ASSESSMENT (ALL 10 BODY REGIONS + 3D + AI + ML KB)
# ==============================================================================
elif menu == "Clinical Assessment":
    render_assessment_page(active_clinic, patients_all, assessments_all, render_patient_banner)

# ==============================================================================
# 4. DAILY TREATMENT LOG
# ==============================================================================
elif menu == "Daily Treatment Log":
    pid_col = col_val(patients_all, ["patient_id", "Patient_ID"])
    if patients_all.empty or not pid_col:
        st.warning("Register a patient first under **Patients**.")
    else:
        log_patient = st.selectbox("Select Patient", patients_all[pid_col].tolist())
        render_patient_banner(patients_all, log_patient)
        with st.form("daily_log_form"):
            c1, c2 = st.columns(2)
            with c1:
                log_date = st.date_input("Session Date*", datetime.date.today())
            with c2:
                current_vas = st.slider("Session NPRS (0-10)*", 0, 10, 3)
            treatment_given = st.text_area("Treatment & Modalities Delivered*")
            notes = st.text_area("Session Response & Next-Visit Plan")
            if st.form_submit_button("Save Daily Log"):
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
                st.success("Daily treatment log saved.")
                st.rerun()
        if not logs_all.empty:
            st.dataframe(logs_all, width="stretch", hide_index=True)

# ==============================================================================
# 5. BILLING & POS
# ==============================================================================
elif menu == "Billing":
    pid_col = col_val(patients_all, ["patient_id", "Patient_ID"])
    if patients_all.empty or not pid_col:
        st.warning("Register a patient first under **Patients**.")
    else:
        total_billed = pd.to_numeric(billing_all["amount_inr"], errors="coerce").sum() if (not billing_all.empty and "amount_inr" in billing_all.columns) else 0
        collected_amt = pd.to_numeric(billing_all[billing_all["payment_status"] == "Paid"]["amount_inr"], errors="coerce").sum() if (not billing_all.empty and "payment_status" in billing_all.columns) else 0
        due_amt = total_billed - collected_amt

        b1, b2, b3 = st.columns(3)
        b1.metric("Billed (INR)", f"₹{int(total_billed):,}")
        b2.metric("Collected (INR)", f"₹{int(collected_amt):,}")
        b3.metric("Due (INR)", f"₹{int(due_amt):,}")

        with st.form("billing_pos_form"):
            c1, c2, c3 = st.columns(3)
            with c1:
                p_list = patients_all[pid_col].tolist()
                pre_b = st.session_state.get("selected_patient_for_bill")
                b_idx = p_list.index(pre_b) if (pre_b and pre_b in p_list) else 0
                b_pid = st.selectbox("Patient*", p_list, index=b_idx)
                b_pkg = st.selectbox(
                    "Service / Package*",
                    ["IFT • 30 min • ₹600", "Physiotherapy Session • ₹800", "Initial Assessment • ₹1000", "5-Session Rehab Pack • ₹3500", "JOINT Package (10 Sessions) • ₹6500"],
                )
            with c2:
                b_amt = st.number_input("Total Amount (INR)*", min_value=0, value=800, step=100)
                b_mode = st.selectbox("Payment Mode*", ["UPI", "Cash", "Card", "Pending"])
            with c3:
                b_status = st.selectbox("Payment Status*", ["Paid", "Partial", "Pending"])
                b_followup = st.date_input("Next Follow-Up Date", datetime.date.today() + datetime.timedelta(days=2))
            if st.form_submit_button("Issue Bill"):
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
                st.success(f"Issued bill `{inv_id}`.")
                st.rerun()
        if not billing_all.empty:
            st.dataframe(billing_all, width="stretch", hide_index=True)

# ==============================================================================
# 6. REPORTS, PDF SUMMARY & PROTOCOL ML KNOWLEDGE BASE
# ==============================================================================
elif menu == "Reports & Protocol ML":
    tab_rep, tab_ml, tab_pdf = st.tabs(["Clinic Analytics", "Protocol ML Knowledge Base", "Patient Assessment PDF"])
    with tab_rep:
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Total Patients", len(patients_all))
        k2.metric("Assessments & Re-Assessments", len(assessments_all))
        k3.metric("Daily Sessions", len(logs_all))
        k4.metric("Bills Issued", len(billing_all))
        if not assessments_all.empty and "body_parts" in assessments_all.columns:
            st.markdown("#### Case Distribution by Body Region")
            st.bar_chart(assessments_all["body_parts"].value_counts())

    with tab_ml:
        st.markdown('<div class="tv-card"><div class="section-heading">Clinical Protocol Knowledge Base (Machine Learning Dataset)</div>', unsafe_allow_html=True)
        kb_df = get_data("protocol_kb")
        st.caption("Every saved assessment and AI-assisted protocol feeds this structured dataset for outcome-based clinical learning.")
        if not kb_df.empty:
            st.dataframe(kb_df, width="stretch", hide_index=True)
            st.download_button(
                "Export Protocol ML Training Dataset (CSV)",
                data=kb_df.to_csv(index=False).encode("utf-8"),
                file_name=f"physioworks_protocol_ml_dataset_{datetime.date.today()}.csv",
                mime="text/csv",
            )
        st.markdown("</div>", unsafe_allow_html=True)

    with tab_pdf:
        pid_col = col_val(patients_all, ["patient_id", "Patient_ID"])
        if patients_all.empty or not pid_col:
            st.warning("No patient records available.")
        else:
            dash_patient = st.selectbox("Select Patient for PDF Report", patients_all[pid_col].tolist())
            render_patient_banner(patients_all, dash_patient)
            p_asm = assessments_all[assessments_all["patient_id"] == dash_patient] if (not assessments_all.empty and "patient_id" in assessments_all.columns) else pd.DataFrame()
            p_row = patients_all[patients_all[pid_col] == dash_patient].iloc[0].to_dict()
            latest_asm = p_asm.iloc[-1].to_dict() if not p_asm.empty else None
            if latest_asm and st.button("Generate AI Progress Summary"):
                with st.spinner("Generating summary..."):
                    st.markdown(generate_clinical_insights(latest_asm, detailed_plan=False))
            pdf_bytes = create_assessment_pdf(
                p_row,
                asm_row=latest_asm,
                clinic_title=cfg.get("clinic_title"),
                logo_path=cfg.get("logo_path", "image_500b64.jpg"),
            )
            st.download_button(
                "Download Assessment & Re-Assessment PDF",
                data=pdf_bytes,
                file_name=f"{dash_patient}_clinical_report.pdf",
                mime="application/pdf",
            )

# ==============================================================================
# 7. STAFF & TASKS
# ==============================================================================
elif menu == "Staff":
    st.markdown('<div class="tv-card"><div class="section-heading">Clinic Staff & Role Access</div>', unsafe_allow_html=True)
    st.dataframe(get_data("staff_users")[["staff_id", "full_name", "email", "role", "assigned_clinic"]], width="stretch", hide_index=True)
    st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# 8. SETTINGS (CLINIC, SERVICES, PACKAGES, MACHINES & PROTOCOLS)
# ==============================================================================
elif menu == "Settings":
    render_admin_panel()

