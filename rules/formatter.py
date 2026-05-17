import json

with open("rules/rules.json", "r") as f:
    data = json.load(f)

def convert_signal(signal):
    if "<" in signal:
        field, value = signal.split("<")
        return {
            "field": field.strip(),
            "operator": "<",
            "value": float(value.strip())
        }
    elif ">" in signal:
        field, value = signal.split(">")
        return {
            "field": field.strip(),
            "operator": ">",
            "value": float(value.strip())
        }
    elif "==" in signal:
        field, value = signal.split("==")
        value = value.strip().replace("'", "")
        return {
            "field": field.strip(),
            "operator": "==",
            "value": value
        }

for rule in data["rules"]:
    new_signals = []
    for signal in rule.get("false_positive_signals", []):
        new_signals.append(convert_signal(signal))
    rule["false_positive_signals"] = new_signals

with open("rules/rules.json", "w") as f:
    json.dump(data, f, indent=2)

print("✅ Converted successfully")