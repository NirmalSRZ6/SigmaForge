"""Local ATT&CK metadata and deterministic Sigma templates."""

import re
from datetime import date
from uuid import NAMESPACE_URL, uuid4, uuid5

TECHNIQUES = {
    "T1110": (
        "Brute Force",
        "Credential Access",
        "2.8",
        "Repeated attempts to discover valid credentials.",
    ),
    "T1110.003": (
        "Password Spraying",
        "Credential Access",
        "1.8",
        "Trying a small set of passwords across accounts.",
    ),
    "T1059.001": (
        "PowerShell",
        "Execution",
        "1.6",
        "Use of the PowerShell interpreter for execution.",
    ),
    "T1136": (
        "Create Account",
        "Persistence",
        "2.6",
        "Adding an account to retain access.",
    ),
    "T1098": (
        "Account Manipulation",
        "Persistence, Privilege Escalation",
        "2.8",
        "Changing permissions or account properties to maintain access.",
    ),
    "T1685.005": (
        "Clear Windows Event Logs",
        "Defense Impairment",
        "1.0",
        "Removing Windows event records to reduce visibility. Legacy ID T1070.001.",
    ),
    "T1053.005": (
        "Scheduled Task",
        "Execution, Persistence, Privilege Escalation",
        "1.8",
        "Using Windows task scheduling for execution.",
    ),
    "T1543.003": (
        "Windows Service",
        "Persistence, Privilege Escalation",
        "1.6",
        "Creating or altering a Windows service to run code.",
    ),
}
LEVELS = ["informational", "low", "medium", "high", "critical"]
SOURCES = {
    "Windows Security": {"product": "windows", "service": "security"},
    "Windows process": {"product": "windows", "category": "process_creation"},
    "Windows System": {"product": "windows", "service": "system"},
    "Sysmon": {"product": "windows", "service": "sysmon"},
    "Linux authentication": {"product": "linux", "service": "auth"},
    "SSH": {"product": "linux", "service": "sshd"},
    "Firewall": {"category": "firewall"},
    "Network": {"category": "network_connection"},
}
# Title, source, selection, severity, technique, benign explanation
EXAMPLES = {
    "failure": (
        "Failed Windows login",
        "Windows Security",
        {"EventID": 4625},
        "low",
        "",
        "Mistyped password",
    ),
    "success": (
        "Successful Windows login",
        "Windows Security",
        {"EventID": 4624},
        "informational",
        "",
        "Routine sign-in",
    ),
    "powershell": (
        "Suspicious PowerShell execution",
        "Windows process",
        {"Image|endswith": "\\powershell.exe", "ParentImage|endswith": "\\winword.exe"},
        "high",
        "T1059.001",
        "Approved document automation",
    ),
    "encoded": (
        "Encoded PowerShell command",
        "Windows process",
        {
            "Image|endswith": "\\powershell.exe",
            "CommandLine|contains": "-EncodedCommand ",
        },
        "high",
        "T1059.001",
        "Configuration management",
    ),
    "account": (
        "New local user account",
        "Windows Security",
        {"EventID": 4720, "HostRole": "workstation"},
        "medium",
        "T1136",
        "Authorized onboarding",
    ),
    "admin": (
        "Administrator group addition",
        "Windows Security",
        {"EventID": 4732, "TargetSid": "S-1-5-32-544"},
        "high",
        "T1098",
        "Approved role change",
    ),
    "clear": (
        "Windows security log cleared",
        "Windows Security",
        {"EventID": 1102},
        "high",
        "T1685.005",
        "Approved lab reset",
    ),
    "task": (
        "Scheduled task in temporary directory",
        "Windows Security",
        {"EventID": 4698, "TaskContent|contains": "\\Temp\\"},
        "high",
        "T1053.005",
        "Software installer",
    ),
    "process": (
        "Unusual process in temporary directory",
        "Sysmon",
        {"EventID": 1, "Image|contains": "\\Temp\\"},
        "medium",
        "",
        "Installer helper",
    ),
    "network": (
        "Unusual outbound network connection",
        "Network",
        {"Direction": "outbound", "DestinationPort": 8443},
        "medium",
        "",
        "Alternate HTTPS service",
    ),
    "service": (
        "Unexpected service installation",
        "Windows System",
        {"EventID": 7045, "ImagePath|contains": "\\Temp\\"},
        "high",
        "T1543.003",
        "Temporary maintenance agent",
    ),
    "file": (
        "Sensitive file access",
        "Windows Security",
        {"EventID": 4663, "ObjectName|endswith": "\\Payroll.xlsx"},
        "medium",
        "",
        "Finance staff access",
    ),
    "ssh_event": (
        "SSH authentication failure",
        "SSH",
        {"action": "failed"},
        "low",
        "",
        "Stale SSH configuration",
    ),
}
COUNTS = {
    "brute": "Repeated failed Windows logins",
    "ssh": "Repeated SSH failures",
    "sequence": "Repeated failures followed by successful login",
    "spray": "Password spraying indicators",
}


# Match complete ideas so that unrecognized qualifiers cannot disappear.
IDEAS = {
    "spray": r"password spraying(?: indicators)?(?: across \d+ accounts)?",
    "powershell": r"(?:suspicious |unusual )?powershell(?: execution| commands?)?",
    "encoded": r"(?:suspicious )?encoded powershell(?: commands?)?|powershell encoded commands?",
    "account": r"(?:unauthorized |new )?(?:local )?(?:user )?account creation|(?:a )?new (?:local )?user account|create account",
    "admin": r"(?:unexpected |unauthorized )?(?:administrator|admin)(?: group)? (?:privilege changes?|membership changes?|additions?)",
    "clear": r"(?:windows )?(?:security )?log clearing|clear (?:windows |security )?(?:event )?logs",
    "task": r"(?:suspicious )?scheduled tasks?(?: creation)?",
    "process": r"(?:unusual|unexpected|suspicious) process (?:execution|activity)",
    "network": r"(?:unusual |suspicious |unexpected )?outbound (?:network )?(?:connections?|activity)",
    "service": r"(?:unexpected |suspicious )?(?:windows )?service installation",
    "file": r"(?:suspicious )?(?:access to sensitive files?|sensitive file access)",
    "success": r"(?:windows )?successful (?:windows )?(?:login|logon)s?",
}


def idea_key(idea):
    text = " ".join(idea.casefold().strip(" .!?").split())
    text = re.sub(r"^(?:detect|identify|find|alert on|flag|monitor for) ", "", text)
    window = re.search(
        r" (?:within|in) \d+\s*(?:minutes?|mins?|m|seconds?|s|hours?|h)$", text
    )
    if window:
        text = text[: window.start()]
    for key, pattern in IDEAS.items():
        if re.fullmatch(pattern, text) and (not window or key == "spray"):
            return key

    failure = r"(?:failed (?:windows )?(?:login|logon|sign-in|authentication)s?(?: attempts?)?|(?:login|logon|authentication) failures?)"
    repeated = r"(?:multiple|repeated|several|\d+) "
    success = IDEAS["success"]
    if re.fullmatch(
        success + " after " + repeated + "(?:" + failure + "|failed attempts)", text
    ) or re.fullmatch(
        "(?:" + repeated + ")?" + failure + " (?:followed by|then) (?:a )?" + success,
        text,
    ):
        return "sequence"
    if re.fullmatch(
        r"(?:windows )?brute[ -]force(?: login)?(?: attempts?| activity)?", text
    ):
        return "brute"
    ssh = "ssh " in text
    text = text.replace("ssh ", "", 1)
    if re.fullmatch(repeated + failure, text):
        return "ssh" if ssh else "brute"
    if re.fullmatch(failure, text) and not window:
        return "ssh_event" if ssh else "failure"
    raise ValueError(
        "Unsupported idea or qualifier. Try '5 failed logins within 10 minutes' or select a template and edit YAML."
    )


def template(key, idea="", seed=False):
    if key not in EXAMPLES and key not in COUNTS:
        raise ValueError("Unknown template.")

    def meta(name, title, level, tag, benign, description):
        uid = uuid5(NAMESPACE_URL, "sigmaforge/" + name) if seed else uuid4()
        return dict(
            title=title,
            id=str(uid),
            name=name,
            status="experimental",
            description=description,
            author="SigmaForge",
            date="2026-12-13" if seed else date.today().isoformat(),
            tags=["attack." + tag.lower()] if tag else [],
            falsepositives=[benign],
            level=level,
        )

    if key in EXAMPLES:
        title, source, selection, level, tag, benign = EXAMPLES[key]
        doc = meta(
            key,
            title,
            level,
            tag,
            benign,
            f"Review {source} records matching {selection}. Confirm authorization separately.",
        )
        return [
            dict(
                doc,
                logsource=SOURCES[source],
                detection=dict(selection=selection, condition="selection"),
            )
        ]

    base = "ssh_event" if key == "ssh" else "failure"
    docs = template(base, seed=seed)
    number = re.search(r"\b(\d+)\s+(?:failed|failures|accounts)", idea.lower())
    duration = re.search(
        r"\b(\d+)\s*(minutes?|mins?|m|seconds?|s|hours?|h)\b", idea.lower()
    )
    threshold = int(number[1]) if number else 3
    span = duration[1] + duration[2][0] if duration else "5m"
    group = ["SourceIp"] if key == "spray" else ["SourceIp", "User"]
    cond = {"gte": threshold}
    if key == "spray":
        cond["field"] = "User"
    name = "brute" if key == "sequence" else key
    count = meta(
        name,
        COUNTS[name],
        "high",
        "T1110.003" if key == "spray" else "T1110",
        "Shared gateways or outdated credentials",
        "Review grouped failures. Distinct accounts are a proxy for spraying."
        if key == "spray"
        else "Review grouped login failures in a sliding window.",
    )
    docs.append(
        dict(
            count,
            correlation={
                "type": "value_count" if key == "spray" else "event_count",
                "rules": [base],
                "group-by": group,
                "timespan": span,
                "condition": cond,
            },
        )
    )
    if key == "sequence":
        docs.extend(template("success", seed=seed))
        final = meta(
            key,
            COUNTS[key],
            "high",
            "T1110",
            "User recovered password",
            "Success after a completed failure threshold for the same user and address.",
        )
        docs.append(
            dict(
                final,
                correlation={
                    "type": "temporal_ordered",
                    "rules": ["brute", "success"],
                    "group-by": group,
                    "timespan": span,
                },
            )
        )
    return docs
