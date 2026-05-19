import json
import os


def load_risk_rules():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(base_dir, "rules", "risk_rules.json")

    with open(path, "r") as f:
        return json.load(f)["rules"]


def evaluate_condition(alert_value, operator, rule_value):

    if operator == ">":
        return alert_value > rule_value

    elif operator == "<":
        return alert_value < rule_value

    elif operator == "==":
        return alert_value == rule_value

    return False


def calculate_risk_score(alert):

    rules = load_risk_rules()
    score = 0

    for rule in rules:

        field = rule["field"]
        operator = rule["operator"]
        value = rule["value"]
        weight = rule["weight"]

        alert_value = alert.get(field)

        if alert_value is None:
            continue

        if evaluate_condition(alert_value, operator, value):
            score += weight
    # Cap the score at 100 to keep risk within UI bounds
    return min(score, 100)