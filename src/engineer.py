from typing import Dict
from colorama import Fore


def get_oncall_engineer(severity: str) -> Dict[str, str]:
    """
    Get the on-call engineer contact details based on severity.

    Args:
        severity (str): The escalation level (e.g., SEV-1, SEV-2).

    Returns:
        Dict[str, str]: A dictionary containing engineer details.
    """
    if severity == "SEV-1":
        return {
            "name": "Ramesh",
            "team": "Senior SRE Team",
            "email": "ramesh.sre@company.com",
            "phone": "+91-9876543210"
        }
    elif severity == "SEV-2":
        return {
            "name": "Priya",
            "team": "Cloud Support Team",
            "email": "priya.support@company.com",
            "phone": "+91-9123456780"
        }
    else:
        return {
            "name": "Monitoring Team",
            "team": "NOC Team",
            "email": "noc@company.com",
            "phone": "+91-9000000000"
        }


def notify_oncall_engineer(engineer: Dict[str, str], escalation_level: str) -> None:
    """
    Print a notification message for the on-call engineer.

    Args:
        engineer (Dict[str, str]): The dictionary containing engineer details.
        escalation_level (str): The severity level to report.
    """
    print(Fore.CYAN + "\n📞 ON-CALL ENGINEER NOTIFIED")
    print(Fore.CYAN + "=" * 50)
    print(f"Engineer Name  : {engineer['name']}")
    print(f"Support Team   : {engineer['team']}")
    print(f"Contact Email  : {engineer['email']}")
    print(f"Phone Number   : {engineer['phone']}")
    print(f"Escalation     : {escalation_level}")
    print(Fore.GREEN + "\n✅ Engineer notification completed")
