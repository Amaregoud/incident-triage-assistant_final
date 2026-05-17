# 🛡️ Incident Triage Assistant

> *Because the last thing you want at 3am is to stare at a wall of alerts wondering "is this real or not?"*

A smart, rule-based security operations tool that ingests raw JSON alert payloads, classifies their severity, runs false positive detection, generates diagnostic checklists, and tells you exactly who to wake up. Built with Python and a minimal Streamlit UI — no dashboards, no bloat, just signal.

---

## 🤔 What Problem Does This Solve?

Every SOC team knows the pain: your monitoring tool fires an alert. Is it a real DDoS? Or is it just a marketing email blast that spiked traffic for 30 seconds? Is the brute force attempt an actual attacker, or was it your own QA team running automated tests?

**The Incident Triage Assistant** sits between the raw alert and the engineer pager. It reads the alert, checks it against a library of rules, scores the likelihood of it being a false positive, and spits out a prioritized checklist of exactly what to investigate — before you escalate.

Think of it as your first-line analyst that never sleeps.

---

## ✨ Features

| Feature | What it does |
|---|---|
| 🔍 **Dynamic Rules Engine** | Evaluates incoming alert fields against per-type rules (brute force, DDoS, firewall breach, etc.) |
| 🧠 **False Positive Detection** | Scores each alert 0-100% for false positive confidence based on rule signals + heuristics |
| 📋 **Triage Checklists** | Generates a specific, actionable checklist per incident type — not generic advice |
| 🔎 **Diagnostic Checks** | Provides exact investigation steps tailored to the alert (e.g. "check if scan is from a single IP or botnet") |
| 🚨 **Severity + Escalation** | Maps alerts to HIGH/MEDIUM/LOW → SEV-1/2/3 escalation with on-call engineer lookup |
| 📘 **Runbook Integration** | Links matched rules directly to the full runbook with diagnostic commands |
| 🎨 **Dark Mode UI** | Clean, minimal Streamlit interface — paste JSON, hit analyze, get your report |
| 🔔 **Alert Suppression** | Confirmed false positives are suppressed — no engineer paged, no noise |

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- pip

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Launch the web UI
```bash
streamlit run app.py
```

Open **http://localhost:8501** in your browser. You'll see a dark, minimal interface with a JSON input area ready to go.

### 3. Run via CLI
```bash
# Single alert
python src/triage.py data/ddos_attack.json

# Process all alerts at once
python src/triage.py all
```

---

## 🏗️ Project Structure

```
incident-triage-assistant/
│
├── app.py                    # Main Streamlit UI — the single page you interact with
│
├── src/
│   ├── rule_engine.py        # Core: loads rules.json, evaluates conditions, returns matches
│   ├── false_alert.py        # False positive scoring engine
│   ├── severity.py           # Dynamic severity classifier (CRITICAL/HIGH/MEDIUM/LOW)
│   ├── risk_engine.py        # Calculates a 0-100 risk score from alert field weights
│   ├── escalation.py         # Severity → SEV-1/2/3 escalation tier mapping
│   ├── engineer.py           # Returns on-call engineer details from config
│   ├── notification.py       # Simulates email + phone notification dispatch
│   ├── triage.py             # CLI entry point — single or batch alert processing
│   └── test_engine.py        # Smoke test: runs all alert files through the engine
│
├── rules/
│   └── rules.json            # The brain — all rule definitions live here
│
├── data/                     # Sample JSON alert payloads for testing
│   ├── ddos_attack.json
│   ├── bruteforce_alert.json
│   ├── firewall_breach.json
│   ├── port_scanning_alert.json
│   ├── unauthorized_access.json
│   ├── sample_alert.json
│   ├── sample_alert2.json
│   └── false_positive_test.json   # Specifically crafted to trigger FP detection ✅
│
├── runbook/
│   └── runbook.md            # Full step-by-step response procedures per incident type
│
├── config/
│   └── engineers.json        # On-call engineer directory (name, email, phone per SEV tier)
│
├── output/
│   └── reports.txt           # Auto-generated report log (CLI mode output)
│
├── SCENARIOS.md              # 7 documented test scenarios with expected outputs
├── requirements.txt
└── README.md
```

---

## ⚙️ How It Works

When you paste an alert and hit **Analyze**, here's what happens under the hood:

```
Alert JSON  →  Rule Engine  →  Risk Score  →  Severity  →  False Positive Check
                                                               ↓
                                               [ Suppressed? ] → "No escalation needed"
                                                               ↓
                                                    Escalation Tier + Engineer
                                                               ↓
                                          Diagnostic Checks + Triage Checklist + Runbook
```

### Step-by-step breakdown

1. **Alert JSON parsed** — The tool reads fields like `type`, `service`, `failed_login_attempts`, `status`, etc.
2. **Rule Engine** (`rule_engine.py`) — Each rule in `rules.json` has a `condition` string (e.g. `"failed_login_attempts > 200"`). The engine evaluates this against the alert's actual values and collects all matching rules.
3. **Risk Score** (`risk_engine.py`) — A weighted risk score (0–100) is computed from key alert fields independent of the rule match. This catches severity nuances rules might miss.
4. **Severity Classification** — The final severity is: `CRITICAL` or `HIGH` from the risk engine takes precedence, otherwise the rule's own severity wins.
5. **False Positive Detection** (`false_alert.py`) — Each matched rule ships with `false_positive_signals`. These are conditions that suggest the alert is noise (e.g. status is "healthy", blocked_ips are already >40). Each passing signal adds to a confidence score. ≥50% → marked as False Positive → alert suppressed, no engineer paged.
6. **Escalation + On-Call** — Real incidents are escalated: HIGH → SEV-1, MEDIUM → SEV-2, LOW → SEV-3. The right on-call engineer is pulled from `config/engineers.json`.
7. **Output** — You get: false positive banner, diagnostic checks, issue list, immediate actions, runbook steps, and a triage checklist.

---

## 📐 Rules Format

All rules live in `rules/rules.json`. Here's the full anatomy of a rule:

```json
{
  "name": "Brute Force Attack",
  "type": "bruteforce_attack",
  "condition": "failed_login_attempts > 200",
  "severity": "HIGH",
  "message": "Brute force attack detected - {failed_login_attempts} failed login attempts",
  "action": "Block suspicious IPs and enable rate limiting",
  "checks": [
    "Check if failed_login_attempts originate from a single IP or are distributed (botnet)",
    "Verify if attack targets specific usernames (credential stuffing) or random accounts",
    "Review whether any attempts succeeded before the block was applied"
  ],
  "checklist": [
    "Block all attacking IP addresses at the WAF/firewall level",
    "Enable account lockout policy after 5 consecutive failures",
    "Force password reset for any accounts that received 10+ failed attempts",
    "Enable MFA on all user accounts, especially privileged ones"
  ],
  "false_positive_signals": [
    { "field": "failed_login_attempts", "operator": "<", "value": 250 },
    { "field": "blocked_ips",           "operator": ">", "value": 40  },
    { "field": "response_time",         "operator": "<", "value": 300 }
  ]
}
```

| Field | Description |
|---|---|
| `name` | Human-readable name — must match the `## Heading` in `runbook.md` to link correctly |
| `type` | Must match the `type` field in the incoming alert JSON |
| `condition` | A Python expression evaluated against alert fields. Supports `>`, `<`, `==` |
| `severity` | `HIGH`, `MEDIUM`, or `LOW` |
| `message` | Short description shown in the UI — supports `{field}` interpolation for live values |
| `action` | Single immediate remediation action |
| `checks` | 3–5 specific investigation questions to run for *this* alert type |
| `checklist` | Actionable resolution steps rendered as interactive checkboxes in the UI |
| `false_positive_signals` | Signal conditions — each match adds +20% to the FP confidence score |

---

## 🚨 Supported Alert Types

| Alert Type | `type` field | Severity | Key Trigger |
|---|---|---|---|
| High CPU Usage | `system_monitoring` | HIGH | `cpu_usage > 90` |
| High Error Rate | `system_monitoring` | HIGH | `error_rate > 50` |
| Slow Response | `system_monitoring` | MEDIUM | `response_time > 1000` |
| High Memory | `system_monitoring` | MEDIUM | `memory_usage > 80` |
| Brute Force | `bruteforce_attack` | HIGH | `failed_login_attempts > 200` |
| DDoS Attack | `ddos_attack` | HIGH | `requests_per_second > 10000` |
| Firewall Breach | `firewall_breach` | HIGH | `intrusion_attempts > 50` |
| Port Scanning | `port_scanning` | MEDIUM | `port_scan_attempts > 100` |
| Unauthorized Access | `unauthorized_access` | HIGH | `unauthorized_access_attempts > 50` |
| High Network Latency | `network_latency` | MEDIUM | `network_latency > 500` |

---

## 🧠 False Positive Detection

This is the fun part. The FP engine works on a simple but effective scoring model:

1. **Rule Signals** — Each rule defines `false_positive_signals`. These are "soft" conditions that alone don't disprove an incident, but together they build a picture. For example, for a brute force alert:
   - If `failed_login_attempts < 250` → marginal threshold, could be noise (+20%)
   - If `blocked_ips > 40` → attack is already contained (+20%)
   - If `response_time < 300` → auth service isn't struggling (+20%)
2. **Heuristic Bonus** — If `status == "healthy"`, that's a big hint the system isn't actually under attack (+40%)
3. **Final Score** — Each signal adds 20 points, capped at 100. Score ≥ 50 → `is_false_positive: True`

When an alert is marked as a false positive, the UI shows a **green "False Positive (Suppressed)"** banner instead of red, and no engineer is assigned. The escalation path is set to `NO-ESCALATION`.

> **Test it yourself!** Load `data/false_positive_test.json` — it's a brute force alert that fires the rule but ticks enough FP signals to be suppressed.

---

## 🧪 Sample Scenarios

See [`SCENARIOS.md`](SCENARIOS.md) for 7 fully documented test scenarios. Quick reference:

| File | Incident Type | Severity | FP? |
|---|---|---|---|
| `ddos_attack.json` | DDoS Attack | HIGH (SEV-1) | No 🚨 |
| `bruteforce_alert.json` | Brute Force | HIGH (SEV-1) | No 🚨 |
| `firewall_breach.json` | Firewall Breach | HIGH (SEV-1) | No 🚨 |
| `port_scanning_alert.json` | Port Scanning | MEDIUM (SEV-2) | No 🚨 |
| `unauthorized_access.json` | Unauthorized Access | HIGH (SEV-1) | No 🚨 |
| `sample_alert.json` | System Degradation | HIGH (SEV-1) | No 🚨 |
| `false_positive_test.json` | Brute Force (Dev env) | LOW | Yes ✅ |

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.10+ |
| Web UI | Streamlit |
| Styling | Custom CSS injected via `st.markdown` |
| Rule Evaluation | Python `eval()` in sandboxed scope |
| Type checking | mypy |
| Linting | (add your linter here) |
| Package management | pip + `requirements.txt` |

---

## 📘 On-Call Contacts

Configured in `config/engineers.json`. The right person is auto-selected based on severity:

| SEV Level | Triggered by | On-Call Engineer |
|---|---|---|
| SEV-1 | HIGH severity | Ramesh Kumar — Senior SRE |
| SEV-2 | MEDIUM severity | Priya Sharma — Cloud Support |
| SEV-3 | LOW severity | NOC Team — Network Operations |

---

## 📋 Alert JSON Schema

Every alert you paste (or load) should follow this structure. Fields not used by the matching rule are simply ignored — so you don't need to include all of them.

```json
{
  "alert_id":      "INC-0001-XYZ",
  "timestamp":     "2026-05-17T10:00:00Z",
  "environment":   "production",
  "datacenter":    "us-east-1",
  "source_system": "Cloudflare / Splunk / AWS CloudWatch / etc.",
  "description":   "Human-readable summary of the alert",
  "type":          "bruteforce_attack",
  "service":       "auth-service",
  "status":        "under_attack",

  "failed_login_attempts": 450,
  "blocked_ips":           12,
  "response_time":         800
}
```

The `type` and `service` fields are **required**. Everything else is optional but the more fields you provide, the more accurate the false positive detection will be.

---

## 💡 Tips

- **FP detection is only as good as the signals you define.** If you're adding a new rule type, spend time on `false_positive_signals` — they make a huge difference.
- **Messages support live interpolation.** Write `"message": "CPU at {cpu_usage}%"` and the actual value from the alert will be injected automatically.
- **The runbook links automatically.** As long as the `name` field in a rule matches a `## Heading` in `runbook.md`, the runbook steps will appear in the UI.
- **Test your new rules** by dropping a matching JSON file in `data/` and loading it from the Quick Load dropdown in the UI.

---

## 🙏 Contributing

Found a bug? Want to add a new rule? PRs are welcome. Keep the rule format consistent, add a scenario to `SCENARIOS.md`, and you're good to go.

---

*Built with Python and coffee*
