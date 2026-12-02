import json
import os
import requests
import streamlit as st

try:
    from google import genai
except Exception:
    genai = None

# Optional embedded fallback (prefer Streamlit Secrets or GEMINI_API_KEY env var)
EMBEDDED_GEMINI_API_KEY = ""


def get_gemini_api_key() -> str:
    try:
        s_val = st.secrets.get("AQ.Ab8RN6JfoJBPrMm5AvpjzN0EcLDn1lcK0NBguCH3xmfM-lCF_A")
        if s_val and str(s_val).strip():
            return str(s_val).strip()
    except Exception:
        pass
    e_val = os.environ.get("GEMINI_API_KEY")
    if e_val and e_val.strip():
        return e_val.strip()
    if EMBEDDED_GEMINI_API_KEY and EMBEDDED_GEMINI_API_KEY.strip():
        return EMBEDDED_GEMINI_API_KEY.strip()
    return ""


def generate_clinical_insights(context_payload: dict, detailed_plan: bool = False) -> str:
    """
    On-demand Gemini clinical decision-support engine for PhysioWorks.
    Uses free-tier friendly Gemini models (gemini-2.5-flash / gemini-2.5-flash-lite)
    with SDK + REST fallback, plus a deterministic clinical fallback when offline.
    """
    api_key = get_gemini_api_key()
    mode_instruction = (
        "Generate a structured, session-by-session rehabilitation protocol tailored to the exact "
        "regional ROM, MMT grade, special tests, SINSS irritability, and safety precautions below. "
        "Include: (1) Clinical Hypothesis & Tissue Differentiation, (2) Contraindications & Load Guardrails, "
        "(3) Phase 1 Pain Modulation & Mobility (with modality parameters), (4) Phase 2 Strengthening & Motor Control "
        "(exact sets, reps, hold times), and (5) Reassessment Milestones & Outcome Scale target."
        if detailed_plan
        else "Provide a concise clinical insight summary (5-6 crisp bullet points) covering probable tissue/kinetic "
        "driver, SINSS load tolerance, key red-flag/comorbidity precautions, and primary rehab focus."
    )

    prompt = (
        "You are a clinical physiotherapy decision-support assistant for Dr. Geetanjali's PhysioWorks.\n"
        "Frame all observations as clinical support for licensed physiotherapists (not a standalone medical diagnosis).\n"
        f"{mode_instruction}\n\n"
        f"Structured Assessment Data:\n{json.dumps(context_payload, indent=2)}"
    )

    models = ["gemini-2.5-flash", "gemini-2.5-flash-lite"]
    errors = []

    if api_key:
        if genai is not None:
            try:
                client = genai.Client(api_key=api_key)
                for m in models:
                    try:
                        resp = client.models.generate_content(model=m, contents=prompt)
                        txt = getattr(resp, "text", None)
                        if txt and txt.strip():
                            return txt.strip()
                    except Exception as ex:
                        errors.append(f"SDK[{m}]: {ex}")
            except Exception as ex:
                errors.append(f"SDK init: {ex}")

        for m in models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent"
            try:
                r = requests.post(
                    url,
                    params={"key": api_key},
                    json={"contents": [{"parts": [{"text": prompt}]}]},
                    timeout=30,
                )
                if r.status_code == 200:
                    data = r.json()
                    cands = data.get("candidates") or []
                    if cands:
                        parts = (cands[0].get("content") or {}).get("parts") or []
                        joined = "".join(p.get("text", "") for p in parts if p.get("text"))
                        if joined.strip():
                            return joined.strip()
                else:
                    errors.append(f"REST[{m}] HTTP {r.status_code}")
            except Exception as ex:
                errors.append(f"REST[{m}]: {ex}")

    regions = ", ".join(context_payload.get("affected_regions") or ["General Musculoskeletal"])
    side = context_payload.get("side_affected", "Right")
    nprs_act = context_payload.get("nprs_activity", "N/A")
    irr = context_payload.get("irritability", "Moderate")
    stage = context_payload.get("condition_stage", "Subacute")
    comorb = context_payload.get("comorbidities", "None")
    err_summary = "; ".join(errors[-2:]) if errors else "No GEMINI_API_KEY configured"
    status_note = f"*(Structured Clinical Fallback — {err_summary})*"

    if not detailed_plan:
        return (
            f"{status_note}\n\n"
            f"- **Region & Side:** {regions} ({side})\n"
            f"- **SINSS Profile:** Activity NPRS {nprs_act}/10 | Irritability: {irr} | Stage: {stage}\n"
            f"- **Safety & Comorbidities:** {comorb}\n"
            f"- **Primary Rehab Focus:** Symptom modulation within pain limits, targeted joint/soft-tissue mobility, and progressive neuromuscular control."
        )

    return (
        f"{status_note}\n\n"
        f"### Structured Rehabilitation Protocol — {regions} ({side})\n"
        f"1. **Precautions & SINSS Guardrails:** Stage **{stage}**, Irritability **{irr}**, Comorbidities: **{comorb}**. Keep intra-session pain <= 3/10.\n"
        f"2. **Phase 1 — Symptom Relief & Mobility (Sessions 1-4):** Indicated electrotherapy/thermal modalities, gentle articular/myofascial release, and pain-free AROM/AAROM (2 sets x 8-10 reps).\n"
        f"3. **Phase 2 — Strength & Kinetic Control (Sessions 5-10):** Progressive isometric (10s holds) to isotonic/eccentric loading and proximal stability drills (3 sets x 10-12 reps).\n"
        f"4. **Outcome Reassessment:** Re-measure NPRS (Rest/Activity/Night), regional ROM degrees, Oxford MMT grade, and baseline functional outcome score every 4-5 sessions."
    )

