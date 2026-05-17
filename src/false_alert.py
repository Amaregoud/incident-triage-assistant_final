from colorama import Fore


# ==========================================
# CONDITION EVALUATION
# ==========================================
def evaluate_condition(alert_value, operator, rule_value):

    if operator == ">":
        return alert_value > rule_value

    elif operator == "<":
        return alert_value < rule_value

    elif operator == "==":
        return alert_value == rule_value

    return False


# ==========================================
# DETECT FALSE ALERT
# ==========================================
def is_false_alert(alert, results):

    reasons = []
    score = 0

    # 🔹 No rules matched → strong false positive
    if len(results) == 0:
        return {
            "is_false_alert": True,
            "confidence": 90,
            "reasons": ["No rule matched"]
        }

    # 🔹 Check rule-based false positive signals
    for r in results:

        signals = r.get("false_positive_signals", [])

        for signal in signals:

            field = signal.get("field")
            operator = signal.get("operator")
            value = signal.get("value")

            alert_value = alert.get(field)

            if alert_value is None:
                continue

            if evaluate_condition(alert_value, operator, value):
                score += 1
                reasons.append(f"{field} {operator} {value}")

    # 🔹 Extra heuristic
    if alert.get("status") == "healthy":
        score += 2
        reasons.append("System status is healthy")

    # 🔹 Convert score → confidence
    confidence = min(score * 20, 100)

    is_false = confidence >= 50

    return {
        "is_false_alert": is_false,
        "confidence": confidence,
        "reasons": reasons
    }


# ==========================================
# PRINT FALSE ALERT MESSAGE
# ==========================================
def handle_false_alert(alert, fp_result):

    print(Fore.GREEN + "\n✅ FALSE ALERT DETECTED")

    print(Fore.GREEN + f"Confidence: {fp_result['confidence']}%")

    print(Fore.GREEN + f"Service '{alert.get('service')}' appears healthy")

    if fp_result["reasons"]:
        print(Fore.GREEN + "Reasons:")
        for reason in fp_result["reasons"]:
            print(Fore.GREEN + f" - {reason}")

    print(Fore.GREEN + "No escalation or notification required\n")