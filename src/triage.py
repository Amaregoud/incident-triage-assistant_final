import json
import os
import sys
import argparse
from datetime import datetime
from colorama import Fore, Style, init

from severity import calculate_severity
from rule_engine import load_rules, apply_rules
from escalation import map_severity
from false_alert import is_false_alert

from engineer import get_oncall_engineer, notify_oncall_engineer

from notification import send_email_notification

# Force UTF-8 encoding for standard output to avoid UnicodeEncodeError on Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

init(autoreset=True)


# ==========================================
# FINAL SEVERITY CALCULATION
# ==========================================
def get_final_severity(results):

    if any(r["severity"] == "HIGH" for r in results):
        return "HIGH"

    elif any(r["severity"] == "MEDIUM" for r in results):
        return "MEDIUM"

    else:
        return "LOW"


# ==========================================
# PRIORITY SCORE
# ==========================================
def calculate_priority(results):

    score = 0

    for r in results:

        if r["severity"] == "HIGH":
            score += 1

        elif r["severity"] == "MEDIUM":
            score += 2

        else:
            score += 3

    return score




# ==========================================
# LOAD ALERT JSON
# ==========================================
def load_alert(file_path):

    with open(file_path, "r") as f:
        return json.load(f)


# ==========================================
# LOAD RUNBOOK
# ==========================================
def load_runbook():

    runbook = {}
    current_section = None

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    runbook_path = os.path.join(base_dir, "runbook", "runbook.md")

    with open(runbook_path, "r") as f:

        for line in f:

            line = line.strip()

            if line.startswith("##"):

                current_section = line.replace("##", "").strip()

                runbook[current_section] = []

            elif line.startswith("-") and current_section:

                runbook[current_section].append(line[1:].strip())

    return runbook


# ==========================================
# GENERATE REPORT
# ==========================================
def generate_report(alert, results):

    dynamic_severity, risk_score = calculate_severity(alert)

    rule_severity = get_final_severity(results)

    # Take the higher severity
    severity = dynamic_severity if dynamic_severity in ["CRITICAL", "HIGH"] else rule_severity

    fp_result = is_false_alert(alert, results)

    # 🚫 If false positive → override severity
    if fp_result["is_false_alert"]:
        severity = "LOW"
        escalation_level = "NO-ESCALATION"
        engineer = {
            "name": "N/A",
            "team": "N/A",
            "email": "N/A",
            "phone": "N/A"
        }
    else:
        escalation_level = map_severity(severity)
        engineer = get_oncall_engineer(escalation_level)

    priority = calculate_priority(results)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    runbook = load_runbook()

    fp_result = is_false_alert(alert, results)

    report_lines = []

    # ==========================================
    # HEADER
    # ==========================================
    report_lines.append("=" * 60)
    report_lines.append("🚨 INCIDENT TRIAGE REPORT 🚨")
    report_lines.append("=" * 60)

    # ==========================================
    # INCIDENT SUMMARY
    # ==========================================
    report_lines.append(f"Alert ID          : {alert.get('alert_id', 'N/A')}")
    report_lines.append(f"Time              : {alert.get('timestamp', timestamp)}")
    report_lines.append(f"Environment       : {alert.get('environment', 'N/A').upper()}")
    report_lines.append(f"Source System     : {alert.get('source_system', 'N/A')}")
    report_lines.append(f"Service           : {alert.get('service')}")
    report_lines.append(f"Type              : {alert.get('type')}")
    report_lines.append(f"Status            : {alert.get('status')}")
    report_lines.append(f"Final Severity    : {severity}")
    report_lines.append(f"Risk Score        : {risk_score}")
    report_lines.append(f"Escalation Level  : {escalation_level}")
    report_lines.append(f"Priority Score    : {priority}")
    report_lines.append(f"Matched Incidents : {len(results)}")

    # ==========================================
    # FALSE POSITIVE
    # ==========================================
    report_lines.append("\n🛡 False Positive Detection:")

    if fp_result["is_false_alert"]:
        report_lines.append(f"Possible False Positive ({fp_result['confidence']}%)")
    else:
        report_lines.append("Valid Security Incident")

    if fp_result["reasons"]:
        report_lines.append("Reasons:")
        for reason in fp_result["reasons"]:
            report_lines.append(f" - {reason}")

    # ==========================================
    # ON-CALL ENGINEER
    # ==========================================
    report_lines.append("\n📞 On-Call Engineer:")

    report_lines.append(f"Name              : {engineer['name']}")

    report_lines.append(f"Team              : {engineer['team']}")

    report_lines.append(f"Contact Email     : {engineer['email']}")

    report_lines.append(f"Phone             : {engineer['phone']}")

    # ==========================================
    # ISSUES FOUND
    # ==========================================
    report_lines.append("\n⚠ Issues Found:")

    if results:

        for r in results:

            report_lines.append(f"- [{r['severity']}] {r['message']}")

    else:

        report_lines.append("No issues detected")

    # ==========================================
    # SUGGESTED ACTIONS
    # ==========================================
    report_lines.append("\n✅ Suggested Actions:")

    if results:

        for r in results:

            report_lines.append(f"- {r['action']}")

    else:

        report_lines.append("No action needed")

    # ==========================================
    # RUNBOOK SUGGESTIONS
    # ==========================================
    report_lines.append("\n📘 Runbook Suggestions:")

    if results:

        for r in results:

            title = r["name"]

            if title in runbook:

                report_lines.append(f"\n{title}:")

                for step in runbook[title]:

                    report_lines.append(f"   • {step}")

    else:

        report_lines.append("No runbook actions needed")

    # ==========================================
    # INCIDENT CHECKLIST
    # ==========================================
    report_lines.append("\n📋 Incident Checklist:")

    if results:

        for r in results:

            report_lines.append(f"[ ] {r['name']}")

    else:

        report_lines.append("[ ] System is healthy")

    # ==========================================
    # FOOTER
    # ==========================================
    report_lines.append("\n" + "=" * 60)

    report_lines.append("✅ TRIAGE PROCESS COMPLETED")

    report_lines.append("=" * 60 + "\n")

    # ==========================================
    # CONSOLE OUTPUT
    # ==========================================
    for line in report_lines:

        if "INCIDENT TRIAGE REPORT" in line:

            print(Fore.RED + Style.BRIGHT + line)

        elif "Final Severity" in line:

            if severity in ["CRITICAL", "HIGH"]:
                print(Fore.RED + line)

            elif severity == "MEDIUM":
                print(Fore.YELLOW + line)

            else:
                print(Fore.GREEN + line)

        elif "Escalation Level" in line:

            print(Fore.MAGENTA + Style.BRIGHT + line)

        elif "False Positive" in line:

            print(Fore.YELLOW + Style.BRIGHT + line)

        elif "On-Call Engineer" in line:

            print(Fore.CYAN + Style.BRIGHT + line)

        elif "Priority Score" in line:

            print(Fore.MAGENTA + line)

        elif "Issues Found" in line:

            print(Fore.RED + Style.BRIGHT + line)

        elif "Suggested Actions" in line:

            print(Fore.GREEN + Style.BRIGHT + line)

        elif "Runbook Suggestions" in line:

            print(Fore.BLUE + Style.BRIGHT + line)

        elif "Checklist" in line:

            print(Fore.CYAN + Style.BRIGHT + line)

        elif "TRIAGE PROCESS COMPLETED" in line:

            print(Fore.GREEN + Style.BRIGHT + line)

        else:

            print(line)

    # ==========================================
    # SAVE REPORT
    # ==========================================
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    reports_path = os.path.join(base_dir, "output", "reports.txt")

    with open(reports_path, "a", encoding="utf-8") as f:

        for line in report_lines:

            f.write(line + "\n")

    if not fp_result["is_false_alert"]:
        send_email_notification(engineer, alert, escalation_level)
        notify_oncall_engineer(engineer, escalation_level)
    else:
        print(Fore.GREEN + "\n🚫 Notification skipped (False Positive)")


# ==========================================
# PROCESS SINGLE ALERT FILE
# ==========================================
def process_single_file(alert_file, rules):

    try:

        print(Fore.CYAN + Style.BRIGHT)

        print("=" * 60)

        print("📂 Processing Single Alert")

        print("=" * 60)

        alert = load_alert(alert_file)

        results = apply_rules(alert, rules)

        generate_report(alert, results)

    except FileNotFoundError:

        print(Fore.RED + "❌ Alert file not found")

    except Exception as e:

        print(Fore.RED + f"❌ Error: {e}")


# ==========================================
# PROCESS ALL ALERT FILES
# ==========================================
def process_all_files(rules):

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_folder = os.path.join(base_dir, "data")

    files = os.listdir(data_folder)

    print(Fore.CYAN + Style.BRIGHT)

    print("=" * 60)

    print("📂 PROCESSING ALL ALERT FILES")

    print("=" * 60)

    for file in files:

        if file.endswith(".json"):

            print(Fore.BLUE + f"\n📄 Processing: {file}")

            alert_path = os.path.join(data_folder, file)

            try:

                alert = load_alert(alert_path)

                results = apply_rules(alert, rules)

                generate_report(alert, results)

            except Exception as e:

                print(Fore.RED + f"❌ Error processing {file}")

                print(f"Reason: {e}")


# ==========================================
# MAIN FUNCTION
# ==========================================
def main():

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    rules_path = os.path.join(base_dir, "rules", "rules.json")
    rules = load_rules(rules_path)

    parser = argparse.ArgumentParser(
        description="Incident Triage Assistant: Analyze system alerts and classify severity."
    )
    parser.add_argument(
        "alert_file",
        nargs="?",
        help="Path to a specific alert JSON file, or 'all' to process all files in the data directory",
    )

    args = parser.parse_args()

    if not args.alert_file:
        parser.print_help()
        return

    if args.alert_file.lower() == "all":
        process_all_files(rules)
    else:
        process_single_file(args.alert_file, rules)


# ==========================================
# RUN APPLICATION
# ==========================================
if __name__ == "__main__":

    main()



