"""
Incident Triage Assistant — Single-page Streamlit app.
User pastes an alert JSON → gets a full triage report.
"""

import json
import os
import sys
import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

from src.rule_engine import load_rules, apply_rules
from src.severity import calculate_severity
from src.false_alert import is_false_alert

from src.escalation import map_severity
from src.engineer import get_oncall_engineer

RULES_PATH   = os.path.join(BASE_DIR, "rules", "rules.json")
RUNBOOK_PATH = os.path.join(BASE_DIR, "runbook", "runbook.md")
DATA_DIR     = os.path.join(BASE_DIR, "data")


# ── Engine ─────────────────────────────────────────────────
def load_runbook() -> dict:
    runbook: dict = {}
    section = None
    current_subsection = None

    try:
        with open(RUNBOOK_PATH) as f:
            for line in f:
                line = line.strip()

                # Main section (##)
                if line.startswith("## "):
                    section = line.replace("##", "").strip()
                    runbook[section] = []

                # Subsections (###)
                elif line.startswith("### ") and section:
                    current_subsection = line.replace("###", "").strip()
                    runbook[section].append(f"🔹 {current_subsection}")

                # Bullet points
                elif line.startswith("-") and section:
                    item = line[1:].strip().replace("[ ]", "").strip()
                    runbook[section].append(item)

    except FileNotFoundError:
        pass

    return runbook


def triage(alert: dict) -> dict:
    rules   = load_rules(RULES_PATH)
    results = apply_rules(alert, rules)

        # 🔹 Severity (Dynamic + Rule)
    dynamic_sev, risk_score = calculate_severity(alert)

    rule_sev = ("HIGH" if any(r["severity"] == "HIGH" for r in results) else
                "MEDIUM" if any(r["severity"] == "MEDIUM" for r in results) else "LOW")

    sev = dynamic_sev if dynamic_sev in ["CRITICAL", "HIGH"] else rule_sev

    # 🔹 False Positive
    fp_analysis = is_false_alert(alert, results)

    score = sum(
        1 if r["severity"] == "HIGH" else
        2 if r["severity"] == "MEDIUM" else
        3
        for r in results
    )

    # 🔹 Suppression Logic
    if fp_analysis["is_false_alert"]:
        escalation = "NO-ESCALATION"
        engineer = {
            "name": "N/A",
            "team": "N/A",
            "email": "N/A",
            "phone": "N/A"
        }
        sev = "LOW"
    else:
        escalation = map_severity(sev)
        engineer = get_oncall_engineer(escalation)

    runbook      = load_runbook()
    runbook_hits = {}
    for r in results:
        rule_name = r["name"].strip().lower()
        for rb_key in runbook:
            if rb_key.strip().lower() == rule_name:
                runbook_hits[r["name"]] = runbook[rb_key]

    # Aggregate checks and checklist across all matched rules
    all_checks, all_checklist = [], []
    for r in results:
        for c in r.get("checks", []):
            if c not in all_checks:
                all_checks.append(c)
        for item in r.get("checklist", []):
            if item not in all_checklist:
                all_checklist.append(item)

    if not all_checklist:
        all_checklist = ["Verify system health metrics", "Confirm no user impact", "Close alert as no-action"]

    return {
        "severity"      : sev,
        "escalation"    : escalation,
        "priority_score": score,
        "matched_count" : len(results),
        "fp_analysis"   : fp_analysis,
        "engineer"      : engineer,
        "alert_id"      : alert.get("alert_id",      "N/A"),
        "timestamp"     : alert.get("timestamp",     "N/A"),
        "environment"   : alert.get("environment",   "N/A"),
        "source_system" : alert.get("source_system", "N/A"),
        "description"   : alert.get("description",  ""),
        "service"       : alert.get("service",       "Unknown"),
        "type"          : alert.get("type",          "Unknown"),
        "status"        : alert.get("status",        "Unknown"),
        "issues"        : [{"severity": r["severity"], "message": r["message"]} for r in results],
        "actions"       : [r["action"] for r in results],
        "checks"        : all_checks,
        "checklist"     : all_checklist,
        "runbook"       : runbook_hits,
        "risk_score"    : risk_score,
    }


# ── Page config ────────────────────────────────────────────
st.set_page_config(
    page_title="Incident Triage Assistant",
    page_icon="🛡️",
    layout="centered",
)

# ── CSS ────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, .stApp { font-family: 'Inter', sans-serif; background: #09090b; color: #e4e4e7; }
#MainMenu, footer, header { visibility: hidden; }
section[data-testid="stSidebar"] { display: none; }

.stTextArea textarea {
    background: #111115 !important; border: 1px solid #27272a !important;
    border-radius: 8px !important; color: #d4d4d8 !important;
    font-family: 'Menlo', 'Monaco', monospace !important;
    font-size: 0.82rem !important; line-height: 1.6 !important;
}
.stTextArea textarea:focus { border-color: #52525b !important; box-shadow: none !important; }
.stTextArea label { color: #52525b !important; font-size: 0.75rem !important; }

div[data-testid="stSelectbox"] > div > div {
    background: #111115 !important; border: 1px solid #27272a !important;
    border-radius: 8px !important; color: #d4d4d8 !important;
}

.stButton > button[kind="primary"] {
    background: #fafafa !important; color: #09090b !important; border: none !important;
    border-radius: 8px !important; font-weight: 600 !important; font-size: 0.85rem !important;
    padding: 10px 24px !important; width: 100% !important;
}
.stButton > button[kind="primary"]:hover { background: #d4d4d8 !important; }
.stButton > button:not([kind="primary"]) {
    background: #111115 !important; border: 1px solid #27272a !important;
    color: #71717a !important; border-radius: 8px !important; font-size: 0.8rem !important;
}
.stButton > button:not([kind="primary"]):hover { border-color: #52525b !important; color: #a1a1aa !important; }

hr { border-color: #1c1c1f !important; margin: 24px 0 !important; }

div[data-testid="stExpander"] {
    background: #111115; border: 1px solid #1c1c1f !important; border-radius: 8px;
}

/* Pills */
.pill {
    display: inline-block; padding: 3px 10px; border-radius: 99px;
    font-size: 0.72rem; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase;
}
.pill-high   { color:#ef4444; background:rgba(239,68,68,.1);  border:1px solid rgba(239,68,68,.2);  }
.pill-medium { color:#eab308; background:rgba(234,179,8,.1);  border:1px solid rgba(234,179,8,.2);  }
.pill-low    { color:#22c55e; background:rgba(34,197,94,.1);  border:1px solid rgba(34,197,94,.2);  }

/* Cards */
.card { background:#111115; border:1px solid #1c1c1f; border-radius:10px; padding:20px 24px; margin-bottom:12px; }
.card-title { font-size:0.68rem; font-weight:600; text-transform:uppercase; letter-spacing:0.1em; color:#3f3f46; margin-bottom:14px; }

/* Meta grid */
.meta-grid { display:grid; grid-template-columns:repeat(2,1fr); gap:14px 24px; }
.meta-label { font-size:0.68rem; color:#3f3f46; text-transform:uppercase; letter-spacing:0.07em; margin-bottom:2px; }
.meta-value { font-size:0.86rem; color:#a1a1aa; font-weight:500; }
.meta-value-main { font-size:0.86rem; color:#e4e4e7; font-weight:600; }

/* Issue rows */
.issue-row {
    display:flex; align-items:flex-start; gap:10px;
    padding:7px 0; border-bottom:1px solid #18181b; font-size:0.84rem; color:#71717a;
}
.issue-row:last-child { border-bottom:none; }

/* Checklist Container */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #111115 !important; border: 1px solid #1c1c1f !important;
    border-radius: 10px !important; padding: 4px 6px !important;
}

::-webkit-scrollbar { width:4px; }
::-webkit-scrollbar-track { background:#09090b; }
::-webkit-scrollbar-thumb { background:#27272a; border-radius:4px; }
</style>
""", unsafe_allow_html=True)


# ── Helpers ────────────────────────────────────────────────
def pill(sev: str) -> str:
    cls = {"HIGH": "pill-high", "MEDIUM": "pill-medium", "LOW": "pill-low"}
    return f'<span class="pill {cls.get(sev, "pill-low")}">{sev}</span>'


SEV_COLOR = {"CRITICAL": "#b91c1c", "HIGH": "#ef4444", "MEDIUM": "#eab308", "LOW": "#22c55e"}

SAMPLE = json.dumps({
    "alert_id": "INC-8891-DDS", "timestamp": "2026-05-17T10:39:15Z",
    "environment": "production", "source_system": "Cloudflare",
    "description": "Massive spike in inbound HTTP requests indicating a DDoS attack.",
    "type": "ddos_attack", "service": "api-gateway", "status": "under_attack",
    "requests_per_second": 25000, "network_latency": 1200,
    "packet_loss": 40, "response_time": 2000
}, indent=2)

DATA_FILES = {
    f.replace("_", " ").replace(".json", "").title(): os.path.join(DATA_DIR, f)
    for f in sorted(os.listdir(DATA_DIR)) if f.endswith(".json")
}


# ── Page header ────────────────────────────────────────────
st.markdown("""
<div style="text-align:center;padding:40px 0 28px 0;">
  <div style="font-size:2rem;margin-bottom:6px;">🛡️</div>
  <h1 style="font-size:1.4rem;font-weight:700;color:#fafafa;letter-spacing:-0.02em;margin:0;">
    Incident Triage Assistant
  </h1>
  <p style="font-size:0.83rem;color:#3f3f46;margin:6px 0 0 0;">
    Paste an alert payload to classify severity and generate a triage report
  </p>
</div>
""", unsafe_allow_html=True)

# ── Quick-load ─────────────────────────────────────────────
c1, c2, c3 = st.columns([0.22, 0.60, 0.18])
with c1:
    st.markdown("<div style='padding-top:8px;font-size:0.78rem;color:#3f3f46;'>Quick load</div>",
                unsafe_allow_html=True)
with c2:
    # Use session_state-backed select + explicit load button to avoid
    # selection inconsistencies across reruns
    choice = st.selectbox("x", list(DATA_FILES.keys()),
                          index=None, placeholder="Choose a sample file…",
                          label_visibility="collapsed", key="quick_choice")
with c3:
    load_clicked = st.button("Load →", use_container_width=True, key="quick_load")

if "alert_json" not in st.session_state:
    st.session_state.alert_json = SAMPLE

if "analyzed" not in st.session_state:
    st.session_state.analyzed = False

if "triage_result" not in st.session_state:
    st.session_state.triage_result = None

if load_clicked:
    # read the choice from session_state to ensure we use the current selection
    sel = st.session_state.get("quick_choice")
    if sel and sel in DATA_FILES:
        try:
            with open(DATA_FILES[sel]) as f:
                st.session_state.alert_json = json.dumps(json.load(f), indent=2)
            st.session_state.analyzed = False
        except Exception as e:
            st.error(f"Failed to load sample: {e}")

# ── JSON input ─────────────────────────────────────────────
st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
raw = st.text_area("Alert JSON", value=st.session_state.alert_json,
                   height=260, label_visibility="collapsed",
                   key="alert_textarea", placeholder="Paste alert JSON here…")
st.session_state.alert_json = raw

analyze = st.button("Analyze →", type="primary", use_container_width=True)


# ── Result ─────────────────────────────────────────────────
if analyze:
    try:
        alert = json.loads(raw)
    except json.JSONDecodeError as e:
        st.error(f"Invalid JSON — {e}")
        st.stop()

    if "type" not in alert or "service" not in alert:
        st.error("Alert must include at least `type` and `service` fields.")
        st.stop()

    with st.spinner("Analyzing…"):
        r = triage(alert)
        st.session_state.triage_result = r
        st.session_state.analyzed = True

if st.session_state.analyzed and st.session_state.triage_result:
    r = st.session_state.triage_result
    sev   = r["severity"]
    color = SEV_COLOR[sev]
    eng   = r["engineer"]
    fpa   = r["fp_analysis"]


    st.divider()

    # ── Header row ──
    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:14px;margin-bottom:20px;">
      <div style="width:10px;height:10px;border-radius:50%;background:{color};
                  box-shadow:0 0 10px {color}66;flex-shrink:0;"></div>
      <div>
        <div style="font-size:1.05rem;font-weight:700;color:#fafafa;letter-spacing:-0.01em;">
          {r['alert_id']}
        </div>
        <div style="font-size:0.78rem;color:#52525b;margin-top:2px;">
          {r['service']} &nbsp;·&nbsp; {r['type']} &nbsp;·&nbsp; {r['timestamp']}
        </div>
      </div>
      <div style="margin-left:auto;display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end;">
        {pill(sev)}
        <span class="pill" style="color:#3b82f6;background:rgba(59,130,246,.1);
            border:1px solid rgba(59,130,246,.2);">
            Risk: {r['risk_score']}
        </span>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── False-Positive Analysis banner ──
    is_fp = fpa["is_false_alert"]
    fp_conf  = fpa["confidence"]
    fp_color  = "#22c55e" if is_fp else "#ef4444"
    fp_icon   = "🟢" if is_fp else "🚨"
    fp_label  = "False Positive (Suppressed)" if is_fp else "Real Security Incident"
    fp_bg     = "rgba(234,179,8,0.06)" if is_fp else "rgba(239,68,68,0.06)"
    fp_border = "rgba(234,179,8,0.18)" if is_fp else "rgba(239,68,68,0.18)"
    reasons_html = "".join(
        f"<div style='font-size:0.78rem;color:#52525b;padding:3px 0;'>· {rr}</div>"
        for rr in fpa["reasons"]
    )
    # 🔥 Risk Score Bar
    st.markdown(f"""
    <div style="background:#111115;border:1px solid #1c1c1f;border-radius:10px;padding:14px 18px;margin-bottom:14px;">
    <div style="display:flex;justify-content:space-between;font-size:0.75rem;color:#52525b;margin-bottom:6px;">
        <span>Risk Score</span>
        <span>{r['risk_score']} / 100</span>
    </div>
    <div style="background:#18181b;border-radius:4px;height:6px;">
        <div style="background:#ef4444;width:{r['risk_score']}%;height:6px;border-radius:4px;"></div>
    </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Two-column cards ──
    left, right = st.columns(2, gap="medium")

    with left:
        # Alert info
        st.markdown(f"""
        <div class="card">
          <div class="card-title">Alert Info</div>
          <div class="meta-grid">
            <div><div class="meta-label">Environment</div><div class="meta-value-main">{r['environment'].upper()}</div></div>
            <div><div class="meta-label">Source</div><div class="meta-value-main">{r['source_system']}</div></div>
            <div><div class="meta-label">Status</div><div class="meta-value">{r['status']}</div></div>
            <div><div class="meta-label">Matched Rules</div><div class="meta-value">{r['matched_count']}</div></div>
            <div><div class="meta-label">Priority Score</div><div class="meta-value">{r['priority_score']}</div></div>
            <div><div class="meta-label">Escalation</div><div class="meta-value">{r['escalation']}</div></div>
          </div>
          {"<div style='margin-top:14px;font-size:0.78rem;color:#3f3f46;font-style:italic;'>" + r['description'] + "</div>" if r['description'] else ""}
        </div>
        """, unsafe_allow_html=True)

        # On-call engineer
        if not fpa["is_false_alert"]:
            st.markdown(f"""
            <div class="card">
            <div class="card-title">On-Call Engineer</div>
            <div style="font-size:0.92rem;font-weight:600;color:#e4e4e7;margin-bottom:4px;">{eng['name']}</div>
            <div style="font-size:0.8rem;color:#52525b;margin-bottom:12px;">{eng['team']}</div>
            <div class="meta-grid">
                <div><div class="meta-label">Email</div><div class="meta-value">{eng['email']}</div></div>
                <div><div class="meta-label">Phone</div><div class="meta-value">{eng['phone']}</div></div>
            </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="card">
            <div class="card-title">Alert Status</div>
            <div style="font-size:0.85rem;color:#22c55e;">
                🚫 Alert suppressed — no engineer assigned
            </div>
            </div>
            """, unsafe_allow_html=True)

    with right:
        # Issues found
        issues_html = "".join(
            f"<div class='issue-row'>{pill(i['severity'])} {i['message']}</div>"
            for i in r["issues"]
        ) or "<div style='color:#3f3f46;font-size:0.83rem;'>No issues detected.</div>"
        st.markdown(f'<div class="card"><div class="card-title">Issues Found</div>{issues_html}</div>',
                    unsafe_allow_html=True)

        # Immediate actions
        actions_html = "".join(
            f"<div class='issue-row'><span style='color:#3f3f46;min-width:18px;font-size:0.78rem;'>{i+1}.</span> {a}</div>"
            for i, a in enumerate(r["actions"])
        ) or "<div style='color:#3f3f46;font-size:0.83rem;'>No actions needed.</div>"
        st.markdown(f'<div class="card"><div class="card-title">Immediate Actions</div>{actions_html}</div>',
                    unsafe_allow_html=True)

    # ── Diagnostic Checks ──
    if r["checks"]:
        st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
        checks_html = "".join(
            f"<div class='issue-row'>"
            f"<span style='color:#3f3f46;min-width:22px;font-size:0.75rem;font-weight:600;'>{i+1}.</span>"
            f"<span>{c}</span></div>"
            for i, c in enumerate(r["checks"])
        )
        st.markdown(f"""
        <div class="card">
          <div class="card-title">🔍 Diagnostic Checks</div>
          <div style='font-size:0.75rem;color:#3f3f46;margin-bottom:10px;'>
            Run these checks to verify the incident and gather evidence before escalating.
          </div>
          {checks_html}
        </div>
        """, unsafe_allow_html=True)

    # ── Runbook ──
    if r["runbook"]:
        st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

        st.markdown("""
        <div style="font-size:0.68rem;font-weight:600;text-transform:uppercase;
        letter-spacing:0.1em;color:#3f3f46;margin-bottom:10px;">
        📘 Runbook
        </div>
        """, unsafe_allow_html=True)

        for title, steps in r["runbook"].items():

            steps_html = "".join(
                f"<div style='font-size:0.82rem;color:#a1a1aa;padding:4px 0;'>• {step}</div>"
                for step in steps
            )

            st.markdown(f"""
            <div class="card" style="padding:16px 18px;margin-bottom:10px;">
                <div class="card-title">{title}</div>
                {steps_html}
            </div>
            """, unsafe_allow_html=True)

    # ── Triage Checklist ──
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-size:0.68rem;font-weight:600;text-transform:uppercase;
    letter-spacing:0.1em;color:#3f3f46;margin-bottom:10px;">
    ✅ Triage Checklist
    </div>
    """, unsafe_allow_html=True)

    if "checklist_state" not in st.session_state:
        st.session_state.checklist_state = {}

    with st.container(border=True):
        for idx, item in enumerate(r["checklist"]):
            key = f"chk-{r['alert_id']}-{idx}"
            checked = st.checkbox(item, key=key)
            st.session_state.checklist_state[key] = checked

    st.markdown("<div style='height:40px'></div>", unsafe_allow_html=True)
