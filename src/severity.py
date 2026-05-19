from src.risk_engine import calculate_risk_score

def calculate_severity(alert):

    score = calculate_risk_score(alert)

    # 🔥 Final classification (same as your logic)
    if score >= 80:
        return "CRITICAL", score
    elif score >= 50:
        return "HIGH", score
    elif score >= 25:
        return "MEDIUM", score
    else:
        return "LOW", score