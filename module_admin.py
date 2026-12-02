from db_manager import (
    DEFAULT_BRANCHES,
    DEFAULT_CLINIC_SETTINGS,
    DEFAULT_MACHINES,
    DEFAULT_PACKAGES,
    DEFAULT_SERVICES,
    get_data,
    save_data,
    update_record,
)
import pandas as pd
import streamlit as st


def render_admin_panel():
  st.markdown(
      '<div class="ui-card"><div class="section-heading">Admin Panel, Clinic'
      ' Settings & Protocol Catalog</div>',
      unsafe_allow_html=True,
  )

  tabs = st.tabs([
      "Clinic Branding & Fees",
      "Services & Packages",
      "Machines & Equipment",
      "Staff Accounts",
  ])

  with tabs[0]:
    cfg = get_data("clinic_settings")
    cur = (
        cfg.iloc[-1].to_dict()
        if not cfg.empty
        else dict(DEFAULT_CLINIC_SETTINGS)
    )
    with st.form("clinic_branding_form"):
      c_title = st.text_input(
          "Clinic Title",
          value=str(
              cur.get("clinic_title", DEFAULT_CLINIC_SETTINGS["clinic_title"])
          ),
      )
      c_tag = st.text_input(
          "Tagline",
          value=str(
              cur.get(
                  "clinic_tagline", DEFAULT_CLINIC_SETTINGS["clinic_tagline"]
              )
          ),
      )
      c_badge = st.text_input(
          "Badge Text",
          value=str(
              cur.get("clinic_badge", DEFAULT_CLINIC_SETTINGS["clinic_badge"])
          ),
      )
      f1, f2 = st.columns(2)
      with f1:
        def_fee = st.number_input(
            "Default Session Fee (INR)",
            min_value=0,
            value=int(cur.get("default_fee_inr", 800)),
            step=50,
        )
      with f2:
        def_sess = st.number_input(
            "Default Recommended Sessions",
            min_value=1,
            value=int(cur.get("default_sessions", 10)),
            step=1,
        )
      if st.form_submit_button("Save Clinic Settings"):
        save_data(
            "clinic_settings",
            {
                "clinic_title": c_title.strip(),
                "clinic_tagline": c_tag.strip(),
                "clinic_badge": c_badge.strip(),
                "logo_path": str(cur.get("logo_path", "image_500b64.jpg")),
                "default_fee_inr": int(def_fee),
                "default_sessions": int(def_sess),
            },
        )
        st.success("Clinic branding and fee defaults updated.")
        st.rerun()

  with tabs[1]:
    st.markdown("#### Services & Fees")
    svc_df = get_data("services_catalog")
    if svc_df.empty:
      svc_df = pd.DataFrame(DEFAULT_SERVICES)
    st.dataframe(svc_df, width="stretch", hide_index=True)

    st.markdown("#### Rehab & Therapy Packages")
    pkg_df = get_data("packages_catalog")
    if pkg_df.empty:
      pkg_df = pd.DataFrame(DEFAULT_PACKAGES)
    st.dataframe(pkg_df, width="stretch", hide_index=True)

  with tabs[2]:
    st.markdown("#### Clinic Machines & Modalities")
    m_df = get_data("machines_catalog")
    if m_df.empty:
      m_df = pd.DataFrame(DEFAULT_MACHINES)
    st.dataframe(m_df, width="stretch", hide_index=True)

  with tabs[3]:
    st.markdown("#### Registered Clinic Staff")
    stf_df = get_data("staff_users")
    if not stf_df.empty:
      safe_cols = [
          c
          for c in [
              "staff_id",
              "full_name",
              "email",
              "role",
              "assigned_clinic",
              "active",
          ]
          if c in stf_df.columns
      ]
      st.dataframe(stf_df[safe_cols], width="stretch", hide_index=True)
    with st.form("add_staff_form"):
      sc1, sc2, sc3 = st.columns(3)
      with sc1:
        s_name = st.text_input("Full Name*")
        s_email = st.text_input("Email*")
      with sc2:
        s_pass = st.text_input("Password*", type="password")
        s_role = st.selectbox(
            "Role*", ["Physiotherapist", "Front Desk", "Admin / Clinic Owner"]
        )
      with sc3:
        s_clinic = st.selectbox(
            "Assigned Clinic*", DEFAULT_BRANCHES + ["All Clinics"]
        )
      if st.form_submit_button("Add Staff Member"):
        if s_name and s_email and s_pass:
          cnt = len(stf_df) + 1 if not stf_df.empty else 1
          save_data(
              "staff_users",
              {
                  "staff_id": f"STF-{cnt:03d}",
                  "full_name": s_name.strip(),
                  "email": s_email.strip().lower(),
                  "password": s_pass.strip(),
                  "role": s_role,
                  "assigned_clinic": s_clinic,
                  "active": True,
              },
          )
          st.success(f"Staff member `{s_name.strip()}` added.")
          st.rerun()
        else:
          st.error("Please fill Full Name, Email, and Password.")

  st.markdown("</div>", unsafe_allow_html=True)
