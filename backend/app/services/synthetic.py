"""Synthetic records only. Labels are assigned before any detection runs."""

import json
import random
from datetime import UTC, datetime, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .catalog import SOURCES
from .validation import identifier, require

SCENARIOS = {
    "normal": (
        "Normal authentication",
        "Windows Security",
        "Routine successful sign-ins and typing mistakes.",
        "success",
        "",
    ),
    "brute": (
        "Brute-force indicators",
        "Windows Security",
        "Failures on one account from a single address.",
        "brute",
        "T1110",
    ),
    "sequence": (
        "Failures then success",
        "Windows Security",
        "Failed attempts followed by one successful session.",
        "sequence",
        "T1110",
    ),
    "spray": (
        "Password spraying indicators",
        "Windows Security",
        "Distinct accounts failing from one shared address.",
        "spray",
        "T1110.003",
    ),
    "powershell": (
        "Suspicious PowerShell",
        "Windows process",
        "Office-parent shell events alongside approved automation.",
        "powershell",
        "T1059.001",
    ),
    "encoded": (
        "Encoded PowerShell",
        "Windows process",
        "Redacted encoded-command markers only.",
        "encoded",
        "T1059.001",
    ),
    "account": (
        "Unauthorized account creation",
        "Windows Security",
        "Unapproved workstation account additions.",
        "account",
        "T1136",
    ),
    "admin": (
        "Administrator privilege changes",
        "Windows Security",
        "Unapproved local administrators group additions.",
        "admin",
        "T1098",
    ),
    "clear": (
        "Security log clearing",
        "Windows Security",
        "Audit records of log clearing.",
        "clear",
        "T1685.005",
    ),
    "task": (
        "Suspicious scheduled tasks",
        "Windows Security",
        "Task metadata references temporary storage.",
        "task",
        "T1053.005",
    ),
    "process": (
        "Unexpected process activity",
        "Sysmon",
        "Process paths under temporary storage.",
        "process",
        "",
    ),
    "network": (
        "Suspicious outbound activity",
        "Network",
        "Unapproved alternate HTTPS traffic.",
        "network",
        "",
    ),
    "ssh": (
        "Repeated SSH failures",
        "SSH",
        "Grouped authentication failures on a fictional SSH server.",
        "ssh",
        "T1110",
    ),
    "linux": (
        "Linux sign-in anomalies",
        "Linux authentication",
        "Authentication failures and benign sign-ins.",
        "custom",
        "",
    ),
    "firewall": (
        "Firewall activity",
        "Firewall",
        "Review denied egress to documentation addresses.",
        "custom",
        "",
    ),
    "service": (
        "Service installation",
        "Windows System",
        "Temporary service paths and routine installs.",
        "service",
        "T1543.003",
    ),
    "file": (
        "Sensitive file access",
        "Windows Security",
        "Access to fictional finance documents.",
        "file",
        "",
    ),
}


class Generator(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    scenario: str
    quantity: Literal[10, 50, 100, 500, 1000] = 50
    suspicious: int = Field(default=30, ge=0, le=100)
    seed: int = Field(default=42, ge=0, le=2147483647)


def generate(params):
    key, n = params.scenario, params.quantity
    require(key in SCENARIOS, "Choose a listed scenario.")
    title, source, description, target, technique = SCENARIOS[key]
    rng = random.Random(params.seed)
    count = 0 if key == "normal" else round(n * params.suspicious / 100)
    start = rng.randint(0, n - count)
    events = []
    for i in range(n):
        bad = start <= i < start + count
        # Approved activity can share exactly the same observable fields.
        benign = (
            i == (start + count) % n
            and not bad
            and key not in ("normal", "brute", "spray", "sequence", "ssh")
        )
        marker = bad or benign
        ip = "192.0.2.10" if bad else f"198.51.100.{rng.randint(1, 200)}"
        user = (
            ("demo-user" if key != "spray" else f"demo-{i}")
            if bad
            else f"staff-{rng.randrange(20)}"
        )
        stamp = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(seconds=i * 10)
        record = dict(
            id=f"e{i + 1:04}",
            Timestamp=stamp.isoformat(),
            User=user,
            SourceIp=ip,
            Computer=f"lab-{rng.randrange(1, 6)}",
            source=source,
            label=bad,
        )
        if key in ("normal", "brute", "spray", "sequence", "ssh", "linux"):
            failure = (bad and not (key == "sequence" and i == start + count - 1)) or (
                not bad and i % 9 == 0
            )
            record.update(
                action="failed" if failure else "success",
                Status="failure" if failure else "success",
            )
            if source == "Windows Security":
                record.update(
                    EventID=4625 if failure else 4624, TargetUserName=user, IpAddress=ip
                )
        elif key in ("encoded", "powershell"):
            record.update(
                EventID=4688,
                Image=r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",
                ParentImage=r"C:\Office\WINWORD.EXE"
                if marker and key == "powershell"
                else r"C:\Windows\explorer.exe",
                CommandLine="[redacted] -EncodedCommand [omitted]"
                if marker and key == "encoded"
                else "[inventory]",
            )
        elif key in ("network", "firewall"):
            record.update(
                DestinationIp=f"203.0.113.{rng.randint(1, 200)}",
                Direction="outbound",
                DestinationPort=8443 if marker else 443,
                action="deny" if key == "firewall" and marker else "allow",
            )
        else:
            path = r"C:\Temp\demo.exe" if marker else r"C:\Tools\demo.exe"
            record.update(
                {
                    "account": dict(
                        EventID=4720 if marker else 4738, HostRole="workstation"
                    ),
                    "admin": dict(
                        EventID=4732,
                        TargetSid="S-1-5-32-544" if marker else "S-1-5-32-545",
                    ),
                    "clear": dict(EventID=1102 if marker else 1100),
                    "task": dict(EventID=4698, TaskContent=path),
                    "process": dict(EventID=1, Image=path, CommandLine="[omitted]"),
                    "service": dict(EventID=7045, ImagePath=path),
                    "file": dict(
                        EventID=4663,
                        ObjectName=r"C:\Finance\Payroll.xlsx"
                        if marker
                        else r"C:\Public\Notes.txt",
                    ),
                }[key]
            )
        events.append(record)
    expected = (
        count >= (4 if key == "sequence" else 3)
        if key in ("brute", "spray", "sequence", "ssh")
        else bool(count)
    )
    return dict(
        title=title,
        source=source,
        description=description,
        target=target,
        technique=technique,
        truth=expected,
        positives=count,
        settings=params.model_dump(),
        events=events,
    )


def unique_pairs(pairs):
    require(len(pairs) == len(dict(pairs)), "Remove duplicate JSON keys.")
    return dict(pairs)


def timestamp(row):
    value = row.get("Timestamp")
    require(isinstance(value, str), "Use ISO Timestamp with a timezone.")
    try:
        stamp = datetime.fromisoformat(value)
    except ValueError:
        raise ValueError("Invalid Timestamp. Use ISO 8601 with an offset.") from None
    require(stamp.tzinfo is not None, "Add a timezone to Timestamp.")
    return stamp.astimezone(UTC)


def imported(text):
    require(len(text.encode()) <= 1_048_576, "Maximum import size is 1 MiB.")

    def decode_lines():
        count = 0
        for line in text.split("\n"):
            if line.strip():
                count += 1
                require(count <= 1000, "Supply at most 1000 events.")
                yield decode(line)

    def decode(line):
        return json.loads(line, object_pairs_hook=unique_pairs)

    try:
        events = decode(text) if text.lstrip().startswith("[") else list(decode_lines())
        require(
            isinstance(events, list) and 1 <= len(events) <= 1000,
            "Supply 1-1000 events.",
        )
        ids = set()
        for i, row in enumerate(events):
            require(
                isinstance(row, dict) and 1 <= len(row) <= 40,
                "Use flat event objects with up to 40 fields.",
            )
            require(
                "label" not in row or type(row["label"]) is bool,
                "Use true or false for label.",
            )
            for field, value in row.items():
                require(
                    identifier(field)
                    and (
                        type(value) is int
                        and abs(value) < 2**53
                        or isinstance(value, str)
                        and len(value.encode()) <= 512
                        or field == "label"
                        and type(value) is bool
                    ),
                    "Use short strings, integers and optional boolean label.",
                )
            require(
                row.get("source") in SOURCES,
                "Unknown source. Use an exact generator source name.",
            )
            timestamp(row)
            uid = row.setdefault("id", f"e{i + 1:04}")
            require(
                isinstance(uid, str) and 0 < len(uid) <= 64 and uid not in ids,
                "Use unique string IDs.",
            )
            ids.add(uid)
    except (
        OverflowError,
        RecursionError,
        UnicodeError,
        json.JSONDecodeError,
        TypeError,
    ):
        raise ValueError("Malformed or excessively nested JSON/JSONL.") from None
    return dict(
        title="Imported synthetic events",
        source="Import",
        truth=None,
        events=events,
        description="Local import. No scenario-level ground truth.",
        settings={},
    )
