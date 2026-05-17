from colorama import Fore


def map_severity(severity: str) -> str:
    """
    Map an alert severity to an incident escalation level.

    Args:
        severity (str): The calculated severity (e.g., HIGH, MEDIUM, LOW).

    Returns:
        str: The escalation level (SEV-1, SEV-2, SEV-3).
    """
    if severity == "HIGH":
        return "SEV-1"
    elif severity == "MEDIUM":
        return "SEV-2"
    else:
        return "SEV-3"


def show_escalation_details(final_severity: str) -> str:
    """
    Print and return escalation details based on final severity.

    Args:
        final_severity (str): The calculated severity.

    Returns:
        str: The mapped escalation level.
    """
    sev_level = map_severity(final_severity)

    print(Fore.MAGENTA + "\n🚨 ESCALATION DETAILS")
    print(Fore.MAGENTA + "=" * 50)
    print(f"Escalation Level : {sev_level}")

    if sev_level == "SEV-1":
        print(Fore.RED + "\nCritical incident detected → Immediate response required")
    elif sev_level == "SEV-2":
        print(Fore.YELLOW + "\nModerate incident detected → Quick investigation required")
    else:
        print(Fore.GREEN + "\nLow priority incident → Monitoring recommended")

    return sev_level
