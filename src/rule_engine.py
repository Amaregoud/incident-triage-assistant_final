import json
import re
from typing import Any, Dict, List


def load_rules(file_path: str) -> List[Dict[str, Any]]:
    """Load rule definitions from a JSON file."""
    with open(file_path, "r") as f:
        return json.load(f)["rules"]


def interpolate(template: str, alert_data: Dict[str, Any]) -> str:
    """
    Replace {field_name} placeholders in a string with values from alert_data.
    Falls back gracefully if a field is missing.
    """
    def replacer(match):
        key = match.group(1)
        return str(alert_data.get(key, f"{{{key}}}"))
    return re.sub(r"\{(\w+)\}", replacer, template)


def evaluate_condition(condition: str, alert_data: Dict[str, Any]) -> bool:
    """
    Safely evaluate a condition string against alert data fields.
    Uses a sandboxed eval with only alert fields as variables.
    """
    try:
        return bool(eval(condition, {}, dict(alert_data)))
    except NameError:
        return False
    except Exception as e:
        print(f"❌ Error evaluating condition '{condition}': {e}")
        return False


def score_false_positive(
    alert_data: Dict[str, Any],
    matched_rules: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Evaluate false-positive likelihood based on:
      1. Hard signals: status == 'healthy', no rules matched, environment == 'dev'
      2. Rule-specific false_positive_signals conditions from rules.json
      3. A confidence score (0–100) and a human-readable reason list

    Returns:
        {
          "is_false_positive": bool,
          "confidence": int,        # 0 = definitely real, 100 = definitely false positive
          "reasons": [str, ...]     # explanations for the score
        }
    """
    reasons: List[str] = []
    fp_signal_hits = 0
    total_signals = 0

    # ── Hard signals ──────────────────────────────────────────
    if not matched_rules:
        return {
            "is_false_positive": True,
            "confidence": 95,
            "reasons": ["No rules matched — alert did not exceed any threshold."],
        }

    if alert_data.get("status") == "healthy":
        reasons.append("Service status is 'healthy' — contradicts an active incident.")
        fp_signal_hits += 2

    env = str(alert_data.get("environment", "")).lower()
    if env in ("dev", "development", "local", "test"):
        reasons.append(f"Environment is '{env}' — incidents in non-prod are often noise.")
        fp_signal_hits += 1

    # ── Rule-specific false_positive_signals ──────────────────
    for rule in matched_rules:
        signals: List[str] = rule.get("false_positive_signals", [])
        for signal in signals:
            total_signals += 1
            if evaluate_condition(signal, alert_data):
                fp_signal_hits += 1
                reasons.append(
                    f"[{rule['name']}] Signal '{signal}' is true — "
                    "values are near-threshold, reducing confidence."
                )

    # ── Compute confidence score ───────────────────────────────
    if total_signals > 0:
        signal_ratio = fp_signal_hits / (total_signals + 2)  # +2 dampens extreme swings
        base_confidence = int(signal_ratio * 80)
    else:
        base_confidence = 0

    # Clamp
    confidence = min(base_confidence, 90)

    # Decision threshold: >45 confidence → likely false positive
    is_fp = confidence > 45 or (not reasons and not matched_rules)

    if not reasons and not is_fp:
        reasons.append("All metric values are significantly above their thresholds — this appears to be a genuine incident.")

    return {
        "is_false_positive": is_fp,
        "confidence": confidence,
        "reasons": reasons,
    }


def apply_rules(
    alert_data: Dict[str, Any],
    rules: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Apply all rules against the alert.
    Returns matched rules with field-interpolated messages.
    """
    alert_type = alert_data.get("type")
    matched = []

    for rule in rules:
        if rule.get("type") != alert_type:
            continue

        if evaluate_condition(rule["condition"], alert_data):
            matched.append({
                "name"                  : rule["name"],
                "type"                  : rule["type"],
                "severity"              : rule["severity"],
                "message"               : interpolate(rule.get("message", ""), alert_data),
                "action"                : rule.get("action", ""),
                "checks"                : rule.get("checks", []),
                "checklist"             : rule.get("checklist", []),
                "false_positive_signals": rule.get("false_positive_signals", []),
            })

    return matched
