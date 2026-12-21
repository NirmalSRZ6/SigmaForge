"""A bounded YAML reader and explicit SigmaForge execution profile."""

import re
from datetime import date
from hashlib import sha256
from uuid import UUID

import yaml
from sigma.collection import SigmaCollection

from .catalog import LEVELS, SOURCES, TECHNIQUES

MODIFIERS = {"contains", "startswith", "endswith", "exists"}
FEATURES = "Field maps, lists, * and ?, contains, startswith, endswith, exists, and/or/not, event_count, value_count and ordered pairs."
LIMITS = "No regex, scripts, aggregation pipes, nested selections, quantifiers or arbitrary correlation graphs."


def require(ok, message):
    if not ok:
        raise ValueError(message)


class Reader(yaml.SafeLoader):
    depth = nodes = 0

    def compose_node(self, parent, index):
        self.depth += 1
        self.nodes += 1
        event = self.peek_event()
        require(
            self.depth <= 12
            and self.nodes <= 800
            and not getattr(event, "anchor", None)
            and not getattr(event, "tag", None),
            "Remove aliases, anchors, explicit tags or excessive nesting.",
        )
        node = super().compose_node(parent, index)
        self.depth -= 1
        return node

    def construct_mapping(self, node, deep=False):
        keys = [k.value for k, _ in node.value if k.tag == "tag:yaml.org,2002:str"]
        require(
            len(keys) == len(node.value) == len(set(keys)),
            "Use unique string keys without merges.",
        )
        return super().construct_mapping(node, deep)


def read(text):
    require(0 < len(text.encode()) <= 32768, "Provide 1 to 32768 bytes of Sigma YAML.")
    try:
        docs = list(yaml.load_all(text, Loader=Reader))
    except (OverflowError, RecursionError, UnicodeError):
        raise ValueError("Check YAML depth, dates and text encoding.") from None
    except yaml.YAMLError as error:
        mark = getattr(error, "problem_mark", None)
        raise ValueError(
            f"Invalid YAML near line {mark.line + 1 if mark else 1}. Check indentation and quotes."
        ) from None
    require(
        1 <= len(docs) <= 4 and all(isinstance(x, dict) for x in docs),
        "Use one rule or a linked bundle of up to four mappings.",
    )
    return docs


def identifier(value):
    return isinstance(value, str) and re.fullmatch(
        r"[A-Za-z_][A-Za-z0-9_.-]{0,63}", value
    )


def condition_tree(d):
    """Parse with NOT > AND > OR precedence. Never evaluate source text."""
    require(
        isinstance(d, dict) and 2 <= len(d) <= 17,
        "Supply a detection mapping with 1-16 selections.",
    )
    expr = d.get("condition")
    require(
        isinstance(expr, str) and len(expr) <= 256, "Supply one short condition string."
    )
    tokens = expr.replace("(", " ( ").replace(")", " ) ").split()
    require(0 < len(tokens) <= 48 and tokens.count("(") <= 5, "Simplify the condition.")
    used = set()

    def parse(level=0):
        if level < 2:
            op = ["or", "and"][level]
            node = parse(level + 1)
            while tokens and tokens[0] == op:
                tokens.pop(0)
                node = (op, node, parse(level + 1))
            return node
        require(tokens, "Missing condition operand.")
        name = tokens.pop(0)
        if name == "not":
            require(tokens and tokens[0] != "not", "Simplify negation.")
            return ("not", parse(2))
        if name == "(":
            inner = parse()
            require(tokens and tokens.pop(0) == ")", "Close the condition group.")
            return inner
        require(
            name in d and name not in ("condition", "and", "or"),
            f"Undefined selection or unsupported operator: {name}",
        )
        used.add(name)
        return name

    tree = parse()
    require(
        not tokens and used == set(d) - {"condition"},
        "Use every selection and only and/or/not with parentheses.",
    )
    terms = 0
    for name in used:
        selection = d[name]
        require(
            re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9]{0,63}", name)
            and isinstance(selection, dict)
            and selection,
            "Use named selections containing field maps.",
        )
        for spec, raw in selection.items():
            field, _, modifier = spec.partition("|")
            require(
                field not in ("label", "id")
                and identifier(field)
                and ("|" not in spec or modifier in MODIFIERS),
                f"Unsupported field or modifier: {spec}",
            )
            items = raw if isinstance(raw, list) else [raw]
            terms += len(items)
            require(items and terms <= 64, "Use 1-64 comparison values.")
            if modifier == "exists":
                require(type(raw) is bool, "Use true or false for exists.")
            else:
                for value in items:
                    require(
                        (type(value) is int and not modifier)
                        or (
                            isinstance(value, str)
                            and 0 < len(value) <= 256
                            and "\\*" not in value
                            and "\\?" not in value
                        ),
                        "Use short strings or exact integers. Escaped wildcards are unsupported.",
                    )
    return tree


def check_docs(docs):
    seen = {}
    warnings = []
    for index, doc in enumerate(docs):
        for k in ("title", "id", "level"):
            require(
                isinstance(doc.get(k), str) and doc[k].strip(),
                f"Missing or invalid {k}. Supply text.",
            )
        require(len(doc["title"]) <= 160, "Shorten title to 160 characters.")
        try:
            parsed_id = UUID(doc["id"])
        except ValueError:
            raise ValueError("Use a valid hyphenated UUID.") from None
        require(str(parsed_id) == doc["id"].lower(), "Use a hyphenated UUID.")
        require(
            doc["level"] in LEVELS,
            "Choose informational, low, medium, high or critical.",
        )
        for k in ("description", "author", "status", "name"):
            require(k not in doc or isinstance(doc[k], str), f"Use a string for {k}.")
        for k in ("tags", "references", "falsepositives"):
            require(
                isinstance(doc.get(k, []), list)
                and all(isinstance(v, str) for v in doc.get(k, [])),
                f"Use a text list for {k}.",
            )
        require(
            "status" not in doc
            or doc["status"]
            in ("stable", "test", "experimental", "deprecated", "unsupported"),
            "Choose a supported Sigma status.",
        )
        if "date" in doc:
            try:
                date.fromisoformat(str(doc["date"]))
            except ValueError:
                raise ValueError("Use a valid ISO creation date.") from None
        for tag in doc.get("tags", []):
            if tag.lower().startswith("attack."):
                require(tag == tag.lower(), "Use lowercase attack.tNNNN tags.")
                code = tag[7:].upper()
                require(
                    re.fullmatch(r"T\d{4}(?:\.\d{3})?|[A-Z_]+", code),
                    "Check ATT&CK tag format.",
                )
                if code == "T1070.001":
                    warnings.append("Legacy ID T1070.001 maps to T1685.005.")
                elif code not in TECHNIQUES:
                    warnings.append(
                        f"{tag} is outside this local catalog. Verify it with MITRE."
                    )
        name = doc.get("name", "root")
        require(identifier(name) and name not in seen, "Use distinct rule names.")
        allowed = set(
            [
                "title",
                "id",
                "name",
                "author",
                "status",
                "description",
                "references",
                "date",
                "modified",
                "tags",
                "falsepositives",
                "level",
                "fields",
                "license",
                "logsource",
                "detection",
                "correlation",
            ]
        )
        require(
            not set(doc) - allowed,
            f"Unsupported rule keys: {', '.join(set(doc) - allowed)}",
        )
        if "correlation" in doc:
            c = doc["correlation"]
            require(
                "detection" not in doc
                and "logsource" not in doc
                and isinstance(c, dict),
                "Separate correlation from detection.",
            )
            kind = c.get("type")
            ordered = kind == "temporal_ordered"
            require(
                kind in ("event_count", "value_count", "temporal_ordered"),
                "Unsupported correlation type.",
            )
            require(
                set(c)
                == {"type", "rules", "timespan", "group-by"}
                | (set() if ordered else {"condition"}),
                "Check correlation keys.",
            )
            refs = c["rules"]
            require(
                isinstance(refs, list)
                and len(refs) == (2 if ordered else 1)
                and all(isinstance(r, str) and r in seen for r in refs)
                and len(set(refs)) == len(refs),
                "Reference distinct preceding named rules.",
            )
            require(
                "correlation" not in seen[refs[-1]]
                and (not ordered or index == len(docs) - 1),
                "Unsupported correlation chain.",
            )
            require(
                isinstance(c["group-by"], list)
                and 1 <= len(c["group-by"]) <= 4
                and all(map(identifier, c["group-by"]))
                and not {"label", "id"}.intersection(c["group-by"]),
                "Supply 1-4 grouping fields.",
            )
            span = c["timespan"]
            require(
                isinstance(span, str) and re.fullmatch(r"[1-9]\d{0,3}[smh]", span),
                "Use a positive window, e.g. 5m.",
            )
            if not ordered:
                cond = c["condition"]
                distinct = kind == "value_count"
                require(
                    isinstance(cond, dict)
                    and set(cond) == ({"field", "gte"} if distinct else {"gte"})
                    and (
                        not distinct
                        or (
                            identifier(cond["field"])
                            and cond["field"] not in ("label", "id")
                        )
                    )
                    and type(cond["gte"]) is int
                    and 2 <= cond["gte"] <= 1000,
                    "Use gte from 2 to 1000 and a field for value_count.",
                )
        else:
            source = doc.get("logsource")
            require(
                isinstance(source, dict)
                and source
                and set(source) <= {"product", "service", "category"}
                and all(map(identifier, source.values())),
                "Use logsource product, category or service identifiers.",
            )
            require(
                not (
                    source.get("product") == "windows"
                    and source.get("service") in ("auth", "sshd")
                )
                and not (
                    source.get("product") == "linux"
                    and source.get("service") in ("security", "sysmon")
                ),
                "Incompatible product and service.",
            )
            condition_tree(doc.get("detection"))
        seen[name] = doc
    used = {r for doc in docs for r in doc.get("correlation", {}).get("rules", [])}
    require(
        used == set(list(seen)[:-1])
        and len({d["id"].lower() for d in docs}) == len(docs),
        "Link every document to the final rule and use unique IDs.",
    )
    return warnings


def parse_sigma(docs):
    try:
        SigmaCollection.from_yaml(yaml.safe_dump_all(docs))
    except Exception as error:  # noqa: BLE001 - isolate third-party parser errors
        raise ValueError(
            f"pySigma rejected this rule ({type(error).__name__}). Check status, field values and references."
        ) from None


def inspect(text, *, parsed=None):
    result = dict(
        valid=False,
        structure="not checked",
        local=False,
        errors=[],
        warnings=[],
        supported=FEATURES,
        unsupported=LIMITS,
        advice="Test against independently labeled synthetic events. Valid syntax does not prove effectiveness.",
    )
    try:
        docs = read(text)
        # Bound conditions before passing any document to the third-party parser.
        warnings = check_docs(docs)
        result["structure"] = "rejected"
        parse_sigma(docs)
        result["structure"] = "accepted"
        for doc in docs:
            if "logsource" in doc:
                require(
                    any(
                        doc["logsource"].items() <= src.items()
                        for src in SOURCES.values()
                    ),
                    "No local adapter for this logsource. Choose a supported source.",
                )
        if parsed is not None:
            parsed.extend(docs)
        root = docs[-1]
        tags = [
            ("T1685.005" if tag == "attack.t1070.001" else tag[7:].upper())
            for tag in root.get("tags", [])
            if tag.startswith("attack.t")
        ]
        result.update(
            valid=True,
            local=True,
            warnings=warnings,
            metadata=dict(
                revision=sha256(text.encode()).hexdigest(),
                id=root["id"].lower(),
                title=root["title"],
                level=root["level"],
                category=root.get("correlation", {}).get("type", "detection"),
                tags=tags,
                created=str(root.get("date", date.today())),
            ),
        )
    except (UnicodeError, RecursionError):
        result["errors"] = ["Invalid character or document depth."]
    except ValueError as error:
        result["errors"] = [str(error)[:300]]
    except (TypeError, OverflowError, KeyError, AttributeError):
        result["errors"] = ["Invalid document types. Check metadata and selections."]
    return result
