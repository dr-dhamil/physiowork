import datetime
import json
import pandas as pd
import streamlit as st

from ai_assistant import generate_clinical_insights
from anatomy_3d import render_ecorche_3d_viewer
from db_manager import (
    col_val,
    get_branches_list,
    get_clinic_settings,
    get_therapists_list,
    save_data,
)

BODY_REGIONS = [
    "Cervical Spine (Neck)",
    "Thoracic Spine (Upper Back)",
    "Lumbar Spine (Lower Back)",
    "Shoulder Complex",
    "Elbow & Forearm",
    "Wrist & Hand",
    "Hip & Groin",
    "Knee Joint",
    "Ankle & Foot",
    "TMJ / Jaw",
]

REGION_CONFIG = {
    "Cervical Spine (Neck)": {
        "rom_label": "Cervical AROM/PROM (Normal: Flex 45-50 deg, Ext 45-75 deg, Lat Flex 45 deg, Rot 80 deg)",
        "rom_placeholder": "Flex: 40 deg (pain), Ext: 35 deg, Lat Flex L/R: 35/25 deg, Rot L/R: 70/55 deg",
        "neuro_label": "Myotomes (C5-T1), Dermatomes & Reflexes (Biceps/Brach/Tri)",
        "neuro_placeholder": "C5-T1 5/5; Hypoesthesia C6; Biceps/Triceps DTR 2+",
        "special_tests": [
            "Spurling's Test (+ve)",
            "Cervical Distraction (+ve relief)",
            "ULNT-1 (Median)",
            "Bakody's Sign",
            "Deep Neck Flexor Endurance <20s",
            "Negative",
        ],
        "scale_name": "NDI (Neck Disability Index %)",
        "treatment": "Cervical Traction + Deep Neck Flexor Endurance + Postural Re-education",
    },
    "Thoracic Spine (Upper Back)": {
        "rom_label": "Thoracic AROM & Chest Expansion (Normal: Rot 35-45 deg, Expansion >=4.5 cm)",
        "rom_placeholder": "Rot L/R: 35/25 deg, Extension restricted, Chest expansion 3.5 cm",
        "neuro_label": "Rib Mobility, PA Springing & Postural Alignment",
        "neuro_placeholder": "T4-T8 PA hypomobile; Mild hyperkyphosis",
        "special_tests": [
            "PA Spring Test (+ve)",
            "Thoracic Slump Test",
            "First Rib Mobility Restricted",
            "Costovertebral Tenderness",
            "Adam's Forward Bend (+ve)",
            "Negative",
        ],
        "scale_name": "PSFS (Patient-Specific Functional Scale 0-10)",
        "treatment": "Thoracic Extension Mobilization + Rib Springing + Scapular Stabilization",
    },
    "Lumbar Spine (Lower Back)": {
        "rom_label": "Lumbar AROM & Repeated Movement Response (Normal: Flex 60 deg, Ext 25 deg)",
        "rom_placeholder": "Flex: 35 deg (peripheralizes), Ext: 15 deg (centralizes), Side-Glide L/R: 20/15 deg",
        "neuro_label": "Lower Limb Myotomes (L2-S1) & Reflexes (Patellar/Achilles)",
        "neuro_placeholder": "L5 EHL 4/5 Right; Patellar 2+, Achilles 1+ diminished",
        "special_tests": [
            "SLR (+ve <60 deg)",
            "Crossed SLR (+ve)",
            "Slump Test (+ve)",
            "Femoral Nerve Stretch",
            "Prone Instability Test",
            "SIJ Cluster (FABER/Thigh Thrust/Compression)",
            "Negative",
        ],
        "scale_name": "ODI (Oswestry Disability Index %)",
        "treatment": "McKenzie Directional Preference + IFT/Traction + Core Stabilization",
    },
    "Shoulder Complex": {
        "rom_label": "Shoulder AROM/PROM & Painful Arc (Normal: Flex 180 deg, Abd 180 deg, ER 60 deg, IR T7)",
        "rom_placeholder": "AROM Flex 135 deg, Abd 120 deg (Painful Arc 70-115 deg), ER 45 deg, IR L3 | PROM Flex 165 deg",
        "neuro_label": "Scapulohumeral Rhythm & C5-T1 Neuro Screen",
        "neuro_placeholder": "Scapular Dyskinesis Type II; C5-T1 intact",
        "special_tests": [
            "Neer Impingement (+ve)",
            "Hawkins-Kennedy (+ve)",
            "Empty Can / Jobe (+ve)",
            "Drop Arm Test",
            "Speed's / Yergason's",
            "O'Brien's (SLAP)",
            "Apprehension / Relocation",
            "Cross-Body Adduction",
            "Negative",
        ],
        "scale_name": "SPADI (Shoulder Pain & Disability Index %)",
        "treatment": "Ultrasound + Scapular Retraction & Depressor Control + Rotator Cuff Isometrics",
    },
    "Elbow & Forearm": {
        "rom_label": "Elbow AROM & Carrying Angle (Normal: Flex 145 deg, Ext 0 deg, Pro/Sup 85 deg)",
        "rom_placeholder": "Flex 140 deg, Ext -5 deg, Pronation 80 deg, Supination 85 deg; Grip R 22 kg vs L 34 kg",
        "neuro_label": "Pain-Free Grip Strength (kg) & Ulnar/Radial Nerve Screen",
        "neuro_placeholder": "Pain-free grip 22 kg; Ulnar nerve intact",
        "special_tests": [
            "Cozen's Test (+ve)",
            "Mill's Test (+ve)",
            "Maudsley's Test (+ve)",
            "Golfer's Elbow Test (+ve)",
            "Valgus / Varus Stress",
            "Tinel's at Cubital Tunnel",
            "Negative",
        ],
        "scale_name": "PRTEE (Tennis Elbow Score 0-100)",
        "treatment": "Eccentric Wrist Extensor Loading + Ultrasound + Counterforce Taping",
    },
    "Wrist & Hand": {
        "rom_label": "Wrist AROM & Grip/Pinch Strength (Normal: Flex 80 deg, Ext 70 deg, RD 20 deg, UD 30 deg)",
        "rom_placeholder": "Flex 65 deg, Ext 45 deg (painful), RD 18 deg, UD 30 deg | Grip 18 kg",
        "neuro_label": "Median / Ulnar / Radial Sensory & Thenar Screen",
        "neuro_placeholder": "Median paresthesia digits 1-3; Thenar 4/5",
        "special_tests": [
            "Phalen's Test (+ve)",
            "Reverse Phalen's (+ve)",
            "Tinel's at Wrist (+ve)",
            "Finkelstein's Test (+ve)",
            "TFCC Load Test",
            "Watson Scaphoid Shift",
            "Negative",
        ],
        "scale_name": "QuickDASH Score (0-100)",
        "treatment": "Median Nerve Glides + Tendon Gliding + Wrist Splinting & Paraffin/US",
    },
    "Hip & Groin": {
        "rom_label": "Hip AROM, Gait & Leg Length (Normal: Flex 120 deg, Ext 20 deg, Abd 45 deg, IR 35 deg, ER 45 deg)",
        "rom_placeholder": "Flex 105 deg (pinch), Ext 15 deg, IR 15 deg (stiff), ER 40 deg | Trendelenburg gait",
        "neuro_label": "L2-S1 Screen, Leg Length Discrepancy & Gait Pattern",
        "neuro_placeholder": "True LLD 0 cm; Glute Med weakness",
        "special_tests": [
            "FABER / Patrick's (+ve)",
            "FADIR Impingement (+ve)",
            "Thomas Test (+ve)",
            "Ober's Test (+ve)",
            "Trendelenburg Sign (+ve)",
            "Scour Test (+ve)",
            "Piriformis Stretch (+ve)",
            "Negative",
        ],
        "scale_name": "LEFS (Lower Extremity Functional Scale 0-80)",
        "treatment": "Hip Joint Mobilization + Gluteus Medius Strengthening + Hip Flexor Stretching",
    },
    "Knee Joint": {
        "rom_label": "Knee AROM & Effusion Sweep (Normal: Flex 135-140 deg, Ext 0 deg)",
        "rom_placeholder": "Flex 115 deg, Ext -5 deg lag | +1.5 cm joint-line effusion; Sweep +ve",
        "neuro_label": "Quadriceps / Hamstring Balance & Patellar Tracking",
        "neuro_placeholder": "VMO lag on SLR; Lateral patellar tilt",
        "special_tests": [
            "Lachman (ACL)",
            "Anterior / Posterior Drawer",
            "Valgus / Varus Stress (0/30 deg)",
            "McMurray's (Meniscus)",
            "Thessaly Test",
            "Clarke's / Patellar Apprehension",
            "Negative",
        ],
        "scale_name": "KOOS / Lysholm Score (0-100)",
        "treatment": "VMO & Quad Strengthening + Patellar Mobilization/Taping + Closed-Chain Control",
    },
    "Ankle & Foot": {
        "rom_label": "Ankle AROM, Knee-to-Wall & Foot Posture (Normal: DF 20 deg / >=10 cm, PF 50 deg)",
        "rom_placeholder": "Knee-to-wall 5.5 cm R vs 11 cm L, PF 42 deg, Inv 25 deg | Pes Planus",
        "neuro_label": "Single-Leg Heel Raises (reps) & Single-Leg Balance (sec)",
        "neuro_placeholder": "12 heel raises; Single-leg stance 14 sec",
        "special_tests": [
            "Anterior Drawer (ATFL)",
            "Talar Tilt (CFL)",
            "Thompson Test (Achilles)",
            "Windlass Test (Plantar Fascia)",
            "Kleiger's / Squeeze Test",
            "Ottawa Ankle Rules (+ve)",
            "Negative",
        ],
        "scale_name": "FAAM (Foot & Ankle Ability Measure %)",
        "treatment": "Ankle Dorsiflexion Mobilization + Eccentric Calf Loading + Proprioceptive Balance",
    },
    "TMJ / Jaw": {
        "rom_label": "Max Mouth Opening (mm) & Lateral Excursion (Normal: Opening 40-50 mm, Lat 8-12 mm)",
        "rom_placeholder": "Opening 28 mm (C-curve right), Lat Dev L/R: 6/9 mm, Protrusion 5 mm",
        "neuro_label": "Masticatory Palpation & Upper Cervical (C1-C3) Co-Screen",
        "neuro_placeholder": "Masseter & temporalis tender; C1-C2 hypomobile",
        "special_tests": [
            "Opening / Closing Click",
            "Crepitus",
            "Joint Distraction / Load (+ve)",
            "Masseter / Pterygoid Tenderness",
            "Cervical C1-C3 Involvement",
            "Negative",
        ],
        "scale_name": "JFLS (Jaw Functional Limitation Scale 0-100)",
        "treatment": "Rocabado 6x6 Exercises + Masticatory MFR + Upper Cervical Mobilization",
    },
}


def render_assessment_page(active_clinic: str, patients_all: pd.DataFrame, assessments_all: pd.DataFrame, banner_fn):
    pid_col = col_val(patients_all, ["patient_id", "Patient_ID"])
    name_col = col_val(patients_all, ["name", "Name"])
    branches = get_branches_list()
    therapists = get_therapists_list()
    cfg = get_clinic_settings()

    if patients_all.empty or not pid_col:
        st.warning("Register a patient first under **Patient Directory**.")
        return

    patient_ids = patients_all[pid_col].tolist()

    def _fmt(pid):
        if name_col:
            match = patients_all[patients_all[pid_col] == pid]
            if not match.empty:
                return f"{pid} • {match.iloc[0][name_col]}"
        return pid

    selected_patient = st.selectbox("Select Patient", patient_ids, format_func=_fmt)
    med_hist = banner_fn(patients_all, selected_patient)

    sub_3d, sub_rom, sub_plan, sub_history = st.tabs([
        "1. 3D Écorché & SINSS",
        "2. Regional ROM, MMT & Tests",
        "3. AI Insights & Treatment Plan",
        "4. Assessment History & Filters",
    ])

    with sub_3d:
        col_map, col_sinss = st.columns([1.22, 1.0])
        with col_map:
            cur_regions = st.session_state.get("asm_body_parts", [])
            cur_side = st.session_state.get("asm_side", "Right")
            render_ecorche_3d_viewer(cur_regions, cur_side)

            r_col1, r_col2 = st.columns([1.5, 1.0])
            with r_col1:
                body_parts = st.multiselect(
                    "Affected Body Region(s)*",
                    BODY_REGIONS,
                    key="asm_body_parts",
                )
            with r_col2:
                side_affected = st.selectbox(
                    "Affected Side*",
                    ["Right", "Left", "Bilateral", "Central / Midline"],
                    key="asm_side",
                )

            pain_spot_notes = st.text_input(
                "Pinned Muscle / Tendon / Joint Note",
                placeholder="e.g., #1 Right Supraspinatus / Deltoid | #2 Long Head Biceps Tendon",
                key="asm_pain_spots",
            )

        with col_sinss:
            st.markdown('<div class="ui-card"><div class="section-heading">Subjective, SINSS & Safety Gate</div>', unsafe_allow_html=True)
            chief_complaint = st.text_input(
                "Chief Complaint & Onset Mechanism*",
                placeholder="e.g., Right shoulder pain x 3 weeks after overhead lifting",
                key="asm_cc",
            )
            s_c1, s_c2 = st.columns(2)
            with s_c1:
                onset_mech = st.selectbox(
                    "Onset Type",
                    ["Gradual / Overuse", "Sudden / Traumatic", "Post-Surgical", "Insidious"],
                    key="asm_onset",
                )
                condition_stage = st.selectbox(
                    "Stage of Condition*",
                    ["Acute (0-3 wks)", "Subacute (3-12 wks)", "Chronic (>12 wks)", "Acute-on-Chronic"],
                    index=1,
                    key="asm_stage",
                )
            with s_c2:
                irritability = st.selectbox(
                    "Symptom Irritability*",
                    ["Low", "Moderate", "High"],
                    index=1,
                    key="asm_irritability",
                )
                behavior_24hr = st.selectbox(
                    "24-Hour Pain Behavior",
                    ["Worse Evening / Load", "Morning Stiffness >30m", "Night Pain Waking", "Constant"],
                    key="asm_24hr",
                )

            p1, p2, p3 = st.columns(3)
            with p1:
                nprs_rest = st.slider("Rest NPRS", 0, 10, 1, key="nprs_rest_s")
            with p2:
                nprs_activity = st.slider("Activity NPRS*", 0, 10, 6, key="nprs_act_s")
            with p3:
                nprs_night = st.slider("Night NPRS", 0, 10, 2, key="nprs_night_s")

            agg_ease_1, agg_ease_2 = st.columns(2)
            with agg_ease_1:
                agg_factors = st.text_input("Aggravating Factors", placeholder="Overhead reach, lying on R side", key="asm_agg")
            with agg_ease_2:
                ease_factors = st.text_input("Easing Factors", placeholder="Arm support, ice/heat, rest", key="asm_ease")

            rf_col1, rf_col2 = st.columns(2)
            with rf_col1:
                red_flags = st.multiselect(
                    "Red Flags Screen*",
                    [
                        "Cleared (None)",
                        "Unexplained Weight Loss",
                        "Night Sweats / Fever",
                        "Bowel / Bladder Change",
                        "Saddle Anesthesia",
                        "Recent Trauma / Fracture",
                        "Progressive Motor Deficit",
                    ],
                    default=["Cleared (None)"],
                    key="asm_red_flags",
                )
            with rf_col2:
                comorbidities = st.multiselect(
                    "Comorbidities & Electrotherapy Flags",
                    [
                        "None",
                        "Diabetes",
                        "Hypertension",
                        "Osteoporosis",
                        "Cardiac / Pacemaker",
                        "Pregnancy",
                        "Anticoagulants",
                    ],
                    default=["None"],
                    key="asm_comorb",
                )
            st.markdown("</div>", unsafe_allow_html=True)

    with sub_rom:
        st.markdown('<div class="ui-card"><div class="section-heading">Objective Examination, Regional ROM & Special Tests</div>', unsafe_allow_html=True)
        o1, o2 = st.columns(2)
        with o1:
            posture_obs = st.text_input(
                "Posture, Gait & Swelling Observation",
                placeholder="e.g., Forward head posture, mild effusion, antalgic gait",
                key="asm_posture",
            )
        with o2:
            joint_end_feel = st.selectbox(
                "Primary Joint End-Feel",
                [
                    "Normal (Soft / Firm / Hard)",
                    "Empty (Pain-Limited)",
                    "Capsular / Leathery",
                    "Muscle Spasm",
                    "Springy Block",
                ],
                key="asm_endfeel",
            )

        regional_payload = {}
        suggested_treatments = []

        if not body_parts:
            st.info("Select one or more **Affected Body Region(s)** in Tab 1 (**3D Écorché & SINSS**) to load region-specific normative ROM ranges, special test clusters, and outcome scales.")
        else:
            for reg in body_parts:
                rcfg = REGION_CONFIG.get(reg, {})
                st.markdown(f"#### {reg} ({side_affected})")
                c_r1, c_r2 = st.columns(2)
                with c_r1:
                    r_rom = st.text_input(
                        rcfg.get("rom_label", f"{reg} AROM/PROM (deg)"),
                        placeholder=rcfg.get("rom_placeholder", ""),
                        key=f"rom_{reg}",
                    )
                with c_r2:
                    r_neuro = st.text_input(
                        rcfg.get("neuro_label", f"{reg} Neuro / Palpation"),
                        placeholder=rcfg.get("neuro_placeholder", ""),
                        key=f"neuro_{reg}",
                    )
                c_r3, c_r4 = st.columns([1.4, 1.0])
                with c_r3:
                    r_tests = st.multiselect(
                        f"{reg} — Special Tests Cluster",
                        rcfg.get("special_tests", ["Negative"]),
                        key=f"tests_{reg}",
                    )
                with c_r4:
                    r_scale = st.text_input(
                        rcfg.get("scale_name", "Outcome Scale Score"),
                        placeholder="e.g., 44%",
                        key=f"scale_{reg}",
                    )
                regional_payload[reg] = {
                    "ROM": r_rom,
                    "Neuro_Palpation": r_neuro,
                    "Special_Tests": r_tests,
                    "Outcome_Scale": f"{rcfg.get('scale_name', 'Scale')}: {r_scale}" if r_scale else "",
                }
                if rcfg.get("treatment"):
                    suggested_treatments.append(rcfg["treatment"])
                st.markdown("---")

        m1, m2 = st.columns(2)
        with m1:
            mmt_grade = st.selectbox(
                "Overall Oxford Manual Muscle Testing (MMT)*",
                [
                    "Grade 5 (Normal - Full ROM against max resistance)",
                    "Grade 4 (Good - Full ROM against moderate resistance)",
                    "Grade 3 (Fair - Full ROM against gravity only)",
                    "Grade 2 (Poor - ROM with gravity eliminated)",
                    "Grade 1 (Trace - Flicker of contraction)",
                    "Grade 0 (Zero - No movement)",
                ],
                index=1,
                key="asm_mmt",
            )
        with m2:
            functional_goal = st.text_input(
                "Patient-Centered Functional Goal*",
                placeholder="e.g., Pain-free overhead reach & uninterrupted sleep within 4 weeks",
                key="asm_goal",
            )
        st.markdown("</div>", unsafe_allow_html=True)

    with sub_plan:
        col_ai_box, col_save_box = st.columns([1.05, 1.15])

        full_context = {
            "patient_id": selected_patient,
            "clinic": active_clinic,
            "medical_history": med_hist or "None noted",
            "affected_regions": body_parts or ["General"],
            "side_affected": side_affected,
            "pain_pins": pain_spot_notes,
            "chief_complaint": chief_complaint,
            "onset_mechanism": onset_mech,
            "condition_stage": condition_stage,
            "irritability": irritability,
            "behavior_24hr": behavior_24hr,
            "nprs_rest": nprs_rest,
            "nprs_activity": nprs_activity,
            "nprs_night": nprs_night,
            "aggravating_factors": agg_factors,
            "easing_factors": ease_factors,
            "red_flags": red_flags,
            "comorbidities": comorbidities,
            "posture_observation": posture_obs,
            "joint_end_feel": joint_end_feel,
            "mmt_grade": mmt_grade,
            "functional_goal": functional_goal,
            "regional_findings": regional_payload,
        }

        with col_ai_box:
            st.markdown('<div class="ui-card"><div class="section-heading">AI-Driven Clinical Insights (Gemini)</div>', unsafe_allow_html=True)
            ai_state_key = f"ai_insight_{selected_patient}"
            b_ai1, b_ai2 = st.columns(2)
            with b_ai1:
                if st.button("Quick Clinical Summary", key="btn_ai_quick"):
                    with st.spinner("Analyzing clinical findings..."):
                        st.session_state[ai_state_key] = generate_clinical_insights(full_context, detailed_plan=False)
            with b_ai2:
                if st.button("Detailed Rehab Protocol", key="btn_ai_full"):
                    with st.spinner("Building session-by-session protocol..."):
                        st.session_state[ai_state_key] = generate_clinical_insights(full_context, detailed_plan=True)

            if st.session_state.get(ai_state_key):
                st.markdown(st.session_state[ai_state_key])
            else:
                st.info("Generate an on-demand **Quick Clinical Summary** or **Detailed Rehab Protocol** synthesized from the regional ROM, MMT, special tests, SINSS, and comorbidities.")
            st.markdown("</div>", unsafe_allow_html=True)

        with col_save_box:
            st.markdown('<div class="ui-card"><div class="section-heading">Final Clinical Impression & Protocol Sign-Off</div>', unsafe_allow_html=True)
            if not suggested_treatments:
                suggested_treatments.append("Targeted Pain Modulation + Graded Mobility & Neuromuscular Control")
            default_plan = " | ".join(suggested_treatments)
            ai_text_cur = st.session_state.get(ai_state_key, "")

            with st.form("assessment_save_form"):
                modalities_sel = st.multiselect(
                    "Electrotherapy & Manual Modalities",
                    ["IFT", "TENS", "Ultrasound", "Laser", "Dry Needling", "MFR / Manual Therapy", "Traction", "Kinesio Taping"],
                    key="asm_modalities",
                )
                treatment_plan_input = st.text_area(
                    "Final Rehabilitation & Exercise Protocol*",
                    value=default_plan,
                    height=105,
                )
                home_program = st.text_input(
                    "Home Exercise Program (HEP) & Ergonomic Advice",
                    placeholder="e.g., Hourly postural resets, ice 15 min post-activity",
                    key="asm_hep",
                )
                attach_ai = st.checkbox("Embed AI Clinical Insights into Saved Assessment", value=bool(ai_text_cur))
                s1, s2 = st.columns(2)
                with s1:
                    suggested_time = st.number_input("Recommended Sessions*", min_value=1, value=int(cfg.get("default_sessions", 10)))
                with s2:
                    therapist = st.selectbox("Assigned Physiotherapist*", therapists)

                if st.form_submit_button("Save Complete Assessment"):
                    if not body_parts:
                        st.error("Please select at least one Affected Body Region in Tab 1.")
                    elif any(rf != "Cleared (None)" for rf in red_flags):
                        st.error("Red Flag detected! Document medical clearance or physician referral before saving active rehab.")
                    else:
                        assessment_id = f"ASM-{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"
                        mod_str = f"Modalities: {', '.join(modalities_sel)} | " if modalities_sel else ""
                        hep_str = f" | HEP: {home_program.strip()}" if home_program.strip() else ""
                        spot_str = f" | Pain Pins: {pain_spot_notes.strip()}" if pain_spot_notes.strip() else ""
                        ai_str = f" | AI Insights: {ai_text_cur}" if (attach_ai and ai_text_cur) else ""

                        structured_details = (
                            f"Side: {side_affected} | CC: {chief_complaint} ({onset_mech}) | "
                            f"SINSS[Stage:{condition_stage}, Irritability:{irritability}, 24h:{behavior_24hr}] | "
                            f"NPRS[Rest:{nprs_rest}, Act:{nprs_activity}, Night:{nprs_night}] | "
                            f"Comorbidities: {', '.join(comorbidities)} | EndFeel: {joint_end_feel} | "
                            f"MMT: {mmt_grade} | Goal: {functional_goal}{spot_str} | "
                            f"Regional: {json.dumps(regional_payload)}{ai_str}"
                        )

                        save_data(
                            "assessments",
                            {
                                "assessment_id": assessment_id,
                                "patient_id": selected_patient,
                                "clinic": branches[0] if active_clinic == "All Clinics" else active_clinic,
                                "body_parts": ", ".join(body_parts),
                                "vas_score": int(nprs_activity),
                                "assessment_details": structured_details,
                                "suggested_treatment": f"{mod_str}{treatment_plan_input.strip() or default_plan}{hep_str}",
                                "suggested_duration": f"{suggested_time} Sessions",
                                "therapist": therapist,
                                "date": str(datetime.date.today()),
                            },
                        )
                        st.success(f"Complete clinical assessment saved under ID `{assessment_id}`.")
                        st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

    with sub_history:
        st.markdown('<div class="ui-card"><div class="section-heading">Clinical Assessment Registry & Multi-Criteria Filters</div>', unsafe_allow_html=True)
        if assessments_all.empty:
            st.info("No saved assessments found for the active clinic branch.")
        else:
            f1, f2, f3, f4 = st.columns(4)
            with f1:
                scope_filter = st.selectbox("Patient Scope", ["Selected Patient Only", "All Clinic Patients"], key="flt_scope")
            with f2:
                region_filter = st.selectbox("Filter by Body Region", ["All Regions"] + BODY_REGIONS, key="flt_region")
            with f3:
                min_nprs = st.slider("Minimum Activity NPRS", 0, 10, 0, key="flt_nprs")
            with f4:
                therapist_filter = st.selectbox("Filter by Therapist", ["All Therapists"] + therapists, key="flt_therapist")

            df_filtered = assessments_all.copy()
            if scope_filter == "Selected Patient Only" and "patient_id" in df_filtered.columns:
                df_filtered = df_filtered[df_filtered["patient_id"] == selected_patient]
            if region_filter != "All Regions" and "body_parts" in df_filtered.columns:
                df_filtered = df_filtered[df_filtered["body_parts"].astype(str).str.contains(region_filter, case=False, na=False, regex=False)]
            if "vas_score" in df_filtered.columns:
                df_filtered["vas_num"] = pd.to_numeric(df_filtered["vas_score"], errors="coerce").fillna(0)
                df_filtered = df_filtered[df_filtered["vas_num"] >= min_nprs].drop(columns=["vas_num"])
            if therapist_filter != "All Therapists" and "therapist" in df_filtered.columns:
                df_filtered = df_filtered[df_filtered["therapist"] == therapist_filter]

            st.caption(f"Showing **{len(df_filtered)}** matching assessment record(s).")
            st.dataframe(df_filtered, width="stretch", hide_index=True)

            csv_export = df_filtered.to_csv(index=False).encode("utf-8")
            st.download_button(
                "Export Filtered Assessments (CSV)",
                data=csv_export,
                file_name=f"physioworks_assessments_{datetime.date.today()}.csv",
                mime="text/csv",
            )
        st.markdown("</div>", unsafe_allow_html=True)
