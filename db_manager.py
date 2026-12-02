import datetime
import json
import os
import uuid
import pandas as pd
import streamlit as st

try:
  from supabase import Client, create_client
except Exception:
  create_client = None
  Client = None

DEFAULT_BRANCHES = ["A-3 Paschim Vihar", "A-4 Paschim Vihar"]

DEFAULT_CLINIC_SETTINGS = {
    "clinic_title": "Dr. Geetanjali's PhysioWorks",
    "clinic_tagline": (
        "Evidence-Based Musculoskeletal, Neuro & Sports Rehabilitation"
    ),
    "clinic_badge": "NABH-Aligned Clinical & Front-Desk Workspace",
    "logo_path": "image_500b64.jpg",
    "default_fee_inr": 800,
    "default_sessions": 10,
}

DEFAULT_STAFF = [
    {
        "staff_id": "STF-001",
        "full_name": "Dr. Geetanjali",
        "email": "dr.geetanjali@physioworks.in",
        "password": "admin123",
        "role": "Admin / Clinic Owner",
        "assigned_clinic": "All Clinics",
        "active": True,
    },
    {
        "staff_id": "STF-002",
        "full_name": "Dr. Dhamil",
        "email": "dhamil@physioworks.in",
        "password": "admin123",
        "role": "Admin / Clinic Owner",
        "assigned_clinic": "All Clinics",
        "active": True,
    },
    {
        "staff_id": "STF-003",
        "full_name": "Senior Physiotherapist",
        "email": "physio@physioworks.in",
        "password": "physio123",
        "role": "Physiotherapist",
        "assigned_clinic": "A-3 Paschim Vihar",
        "active": True,
    },
    {
        "staff_id": "STF-004",
        "full_name": "Front Desk Coordinator",
        "email": "desk@physioworks.in",
        "password": "desk123",
        "role": "Front Desk",
        "assigned_clinic": "A-3 Paschim Vihar",
        "active": True,
    },
]

DEFAULT_SERVICES = [
    {
        "service_name": "Initial Assessment + Consultation",
        "duration_min": 45,
        "fee_inr": 1000,
        "category": "Consultation",
    },
    {
        "service_name": "Physiotherapy Follow-Up Session",
        "duration_min": 40,
        "fee_inr": 800,
        "category": "Session",
    },
    {
        "service_name": "IFT (Interferential Therapy)",
        "duration_min": 30,
        "fee_inr": 600,
        "category": "Electrotherapy",
    },
    {
        "service_name": "Ultrasound Therapy (HMS Sonomed)",
        "duration_min": 20,
        "fee_inr": 500,
        "category": "Electrotherapy",
    },
    {
        "service_name": "CryoPush / Cold Compression",
        "duration_min": 25,
        "fee_inr": 650,
        "category": "Modality",
    },
    {
        "service_name": "Dry Needling / MFR Session",
        "duration_min": 45,
        "fee_inr": 1200,
        "category": "Manual Therapy",
    },
    {
        "service_name": "Home Visit Physiotherapy",
        "duration_min": 45,
        "fee_inr": 1500,
        "category": "Home Visit",
    },
]

DEFAULT_PACKAGES = [
    {
        "package_name": "5-Session Rehab Pack",
        "sessions": 5,
        "price_inr": 3500,
        "validity_days": 15,
    },
    {
        "package_name": "JOINT Package (10 Sessions)",
        "sessions": 10,
        "price_inr": 6500,
        "validity_days": 30,
    },
    {
        "package_name": "Post-Op Recovery Pack (15 Sessions)",
        "sessions": 15,
        "price_inr": 9000,
        "validity_days": 45,
    },
]

DEFAULT_MACHINES = [
    {"machine_name": "HMS Sonomed (Ultrasound)", "enabled": True},
    {"machine_name": "HMS UniStim SS (IFT / TENS / MS)", "enabled": True},
    {"machine_name": "CryoPush Cold Compression", "enabled": True},
    {"machine_name": "Cervical / Lumbar Traction Unit", "enabled": True},
    {"machine_name": "Dynamic Cupping & Dry Needling Kit", "enabled": True},
]

SEED_PROTOCOL_KB = [
    {
        "protocol_id": "PRT-SHD-001",
        "body_region": "Shoulder Complex",
        "gender_group": "All",
        "age_group": "30-60",
        "irritability": "Moderate",
        "condition_stage": "Subacute (3-12 wks)",
        "clinical_pattern": (
            "Subacromial Impingement / Rotator Cuff Tendinopathy (Painful Arc"
            " 60-120 deg, Hawkins-Kennedy +ve)"
        ),
        "modalities": "HMS Sonomed Ultrasound + Scapular Taping",
        "exercise_protocol": (
            "Isometric ER 3x15s, Wall Slides 3x10, Scapular Retraction Rows 3x12"
        ),
        "home_exercises": (
            "Pendulum swings, Wall angels 2x10, Sleep with pillow under arm"
        ),
        "recommended_sessions": 10,
        "outcome_delta_nprs": 4.2,
        "success_rating": 5,
        "source": "Clinic Master Protocol",
    },
    {
        "protocol_id": "PRT-LUM-001",
        "body_region": "Lumbar Spine (Lower Back)",
        "gender_group": "All",
        "age_group": "25-55",
        "irritability": "High",
        "condition_stage": "Acute (0-3 wks)",
        "clinical_pattern": (
            "L4-L5 / L5-S1 Discogenic Radiculopathy (SLR +ve <60 deg,"
            " Centralizes on Extension)"
        ),
        "modalities": "HMS UniStim IFT + Intermittent Lumbar Traction",
        "exercise_protocol": (
            "McKenzie Prone Press-Ups 3x10, Bird-Dog 2x8 (5s hold), Glute"
            " Bridge 3x12"
        ),
        "home_exercises": (
            "Hourly standing lumbar extensions, Lumbar roll while sitting, Avoid"
            " slumped flexion"
        ),
        "recommended_sessions": 12,
        "outcome_delta_nprs": 5.0,
        "success_rating": 5,
        "source": "Clinic Master Protocol",
    },
    {
        "protocol_id": "PRT-KNE-001",
        "body_region": "Knee Joint",
        "gender_group": "All",
        "age_group": "18-45",
        "irritability": "Low",
        "condition_stage": "Subacute (3-12 wks)",
        "clinical_pattern": (
            "Patellofemoral Pain Syndrome / VMO Lag (Clarke's +ve, Mild"
            " Effusion)"
        ),
        "modalities": "CryoPush Cold Compression + McConnell Patellar Taping",
        "exercise_protocol": (
            "Terminal Knee Extension 3x15, Side-Lying Clamshells 3x15, Spanish"
            " Squats 3x10"
        ),
        "home_exercises": (
            "Quad sets 3x15, Step-down control on 4-inch step, Post-walk icing"
            " 15 min"
        ),
        "recommended_sessions": 8,
        "outcome_delta_nprs": 4.5,
        "success_rating": 5,
        "source": "Clinic Master Protocol",
    },
]


def _get_supabase_client():
  if create_client is None:
    return None
  try:
    url = st.secrets.get("SUPABASE_URL") or os.environ.get("SUPABASE_URL")
    key = st.secrets.get("SUPABASE_KEY") or os.environ.get("SUPABASE_KEY")
    if url and key:
      return create_client(str(url).strip(), str(key).strip())
  except Exception:
    pass
  return None


_SB = _get_supabase_client()
db_connected = _SB is not None


def _init_session_store():
  if "pw_store" not in st.session_state:
    st.session_state["pw_store"] = {
        "staff_users": list(DEFAULT_STAFF),
        "clinic_settings": [dict(DEFAULT_CLINIC_SETTINGS)],
        "patients": [],
        "appointments": [],
        "assessments": [],
        "daily_logs": [],
        "billing": [],
        "protocol_kb": list(SEED_PROTOCOL_KB),
        "services_catalog": list(DEFAULT_SERVICES),
        "packages_catalog": list(DEFAULT_PACKAGES),
        "machines_catalog": list(DEFAULT_MACHINES),
        "tasks": [],
        "enquiries": [],
    }


def col_val(df: pd.DataFrame, candidates: list):
  if df is None or df.empty:
    return None
  lower_map = {c.lower(): c for c in df.columns}
  for cand in candidates:
    if cand in df.columns:
      return cand
    if cand.lower() in lower_map:
      return lower_map[cand.lower()]
  return None


def get_data(table_name: str) -> pd.DataFrame:
  _init_session_store()
  if _SB is not None:
    try:
      res = _SB.table(table_name).select("*").execute()
      rows = res.data or []
      if rows:
        return pd.DataFrame(rows)
    except Exception:
      pass
  local_rows = st.session_state["pw_store"].get(table_name, [])
  return pd.DataFrame(local_rows) if local_rows else pd.DataFrame()


def save_data(table_name: str, record: dict) -> dict:
  _init_session_store()
  rec = dict(record)
  if "created_at" not in rec:
    rec["created_at"] = datetime.datetime.now().isoformat(timespec="seconds")

  if _SB is not None:
    try:
      res = _SB.table(table_name).insert(rec).execute()
      if res.data:
        return res.data[0]
    except Exception:
      pass

  if table_name not in st.session_state["pw_store"]:
    st.session_state["pw_store"][table_name] = []
  if "id" not in rec:
    rec["id"] = str(uuid.uuid4())[:8]
  st.session_state["pw_store"][table_name].append(rec)
  return rec


def update_record(
    table_name: str, match_col: str, match_val, updates: dict
) -> bool:
  _init_session_store()
  if _SB is not None:
    try:
      _SB.table(table_name).update(updates).eq(match_col, match_val).execute()
    except Exception:
      pass
  rows = st.session_state["pw_store"].get(table_name, [])
  updated = False
  for r in rows:
    if str(r.get(match_col)) == str(match_val):
      r.update(updates)
      updated = True
  return updated


def filter_by_clinic(df: pd.DataFrame, active_clinic: str) -> pd.DataFrame:
  if (
      df is None
      or df.empty
      or not active_clinic
      or active_clinic == "All Clinics"
  ):
    return df if df is not None else pd.DataFrame()
  c_col = col_val(df, ["clinic", "branch", "Clinic"])
  if not c_col:
    return df
  return df[df[c_col].astype(str).str.strip() == active_clinic.strip()].copy()


def get_clinic_settings() -> dict:
  df = get_data("clinic_settings")
  if not df.empty:
    row = df.iloc[-1].to_dict()
    merged = dict(DEFAULT_CLINIC_SETTINGS)
    merged.update(
        {k: v for k, v in row.items() if v is not None and str(v) != ""}
    )
    return merged
  return dict(DEFAULT_CLINIC_SETTINGS)


def get_branches_list() -> list:
  return list(DEFAULT_BRANCHES)


def get_therapists_list() -> list:
  df = get_data("staff_users")
  if not df.empty and "full_name" in df.columns:
    clinicians = (
        df[df["role"].isin(["Admin / Clinic Owner", "Physiotherapist"])][
            "full_name"
        ]
        .dropna()
        .tolist()
    )
    if clinicians:
      return clinicians
  return ["Dr. Geetanjali", "Dr. Dhamil", "Senior Physiotherapist"]


def authenticate_staff(login_id: str, password: str):
  df = get_data("staff_users")
  if df.empty:
    return None
  lid = str(login_id or "").strip().lower()
  pwd = str(password or "").strip()
  for _, row in df.iterrows():
    email_m = str(row.get("email", "")).strip().lower() == lid
    sid_m = str(row.get("staff_id", "")).strip().lower() == lid
    if (email_m or sid_m) and str(row.get("password", "")).strip() == pwd:
      if row.get("active", True):
        return row.to_dict()
  return None


def query_similar_protocols(
    body_regions: list, irritability: str = "", stage: str = "", gender: str = ""
) -> pd.DataFrame:
  kb = get_data("protocol_kb")
  if kb.empty:
    return pd.DataFrame()
  df = kb.copy()
  if body_regions and "body_region" in df.columns:
    pattern = "|".join([r.split("(")[0].strip() for r in body_regions if r])
    if pattern:
      matched = df[
          df["body_region"].astype(str).str.contains(pattern, case=False, na=False)
      ]
      if not matched.empty:
        df = matched
  if irritability and "irritability" in df.columns:
    irr_m = df[df["irritability"].astype(str).str.lower() == irritability.lower()]
    if not irr_m.empty:
      df = irr_m
  if "success_rating" in df.columns:
    df = df.sort_values(by="success_rating", ascending=False)
  return df
