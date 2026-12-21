"""Evaluate only the validated local subset. No code or shell evaluation."""

from collections import Counter, defaultdict, deque
from datetime import timedelta
from time import perf_counter

from app.services.catalog import SOURCES
from app.services.synthetic import timestamp
from app.services.validation import condition_tree, inspect, require


def metrics(truth, predicted):
    if not truth or any(type(v) is not bool for v in truth):
        return None
    tp = fp = tn = fn = 0
    for actual, hit in zip(truth, predicted, strict=True):
        if actual and hit:
            tp += 1
        elif actual:
            fn += 1
        elif hit:
            fp += 1
        else:
            tn += 1

    def ratio(a, b):
        return a / b if b else None

    precision, recall = ratio(tp, tp + fp), ratio(tp, tp + fn)
    f1 = None
    if precision is not None and recall is not None:
        f1 = ratio(2 * precision * recall, precision + recall)
    return dict(
        tp=tp,
        fp=fp,
        tn=tn,
        fn=fn,
        accuracy=ratio(tp + tn, len(truth)),
        precision=precision,
        recall=recall,
        f1=f1,
        fpr=ratio(fp, fp + tn),
        fnr=ratio(fn, tp + fn),
    )


def glob(text, pattern):
    """Bounded wildcard matching with no regex evaluation."""
    if "?" not in pattern and "*" not in pattern:
        return text == pattern
    i = j = retry = 0
    star = -1
    while i < len(text):
        if j < len(pattern) and pattern[j] == "*":
            star = j
            retry = i
            j += 1
        elif j < len(pattern) and pattern[j] in ("?", text[i]):
            i += 1
            j += 1
        elif star >= 0:
            retry += 1
            i, j = retry, star + 1
        else:
            return False
    return not pattern[j:].strip("*")


def matches(record, spec, raw):
    field, _, op = spec.partition("|")
    if op == "exists":
        return (field in record) == raw
    if field not in record:
        return False
    actual = str(record[field]).casefold()
    for value in raw if isinstance(raw, list) else [raw]:
        pattern = str(value).casefold()
        if "*" not in pattern and "?" not in pattern:
            if (
                op == "contains"
                and pattern in actual
                or op == "startswith"
                and actual.startswith(pattern)
                or op == "endswith"
                and actual.endswith(pattern)
                or not op
                and actual == pattern
            ):
                return True
            continue
        if op in ("contains", "endswith"):
            pattern = "*" + pattern
        if op in ("contains", "startswith"):
            pattern += "*"
        if glob(actual, pattern):
            return True
    return False


def evaluate(tree, flags):
    if isinstance(tree, str):
        return flags[tree]
    if tree[0] == "not":
        return not evaluate(tree[1], flags)
    left, right = evaluate(tree[1], flags), evaluate(tree[2], flags)
    return (left and right) if tree[0] == "and" else (left or right)


def single(doc, events):
    detection = doc["detection"]
    tree = condition_tree(detection)
    hits = {}
    allowed = {k for k, v in SOURCES.items() if doc["logsource"].items() <= v.items()}
    for i, event in enumerate(events):
        if event["source"] not in allowed:
            continue
        flags = {
            k: all(matches(event, s, v) for s, v in selection.items())
            for k, selection in detection.items()
            if k != "condition"
        }
        if evaluate(tree, flags):
            hits[i] = 1 << i
    return hits


def correlate(c, events, stamps, prior):
    kind, span = c["type"], c["timespan"]
    width = timedelta(seconds=int(span[:-1]) * {"s": 1, "m": 60, "h": 3600}[span[-1]])
    first = prior[c["rules"][0]]
    ordered = kind == "temporal_ordered"
    second = prior[c["rules"][-1]]
    # One bit per event retains evidence without copying a set for each window.
    buckets = defaultdict(deque)
    members = defaultdict(int)
    counts = defaultdict(Counter)
    hits = {}
    field = c.get("condition", {}).get("field")
    for i, event in enumerate(events):
        if any(k not in event for k in c["group-by"]) or field and field not in event:
            continue
        key = tuple(str(event[k]).casefold() for k in c["group-by"])
        window = buckets[key]
        while window and stamps[i] - stamps[window[0]] > width:
            j = window.popleft()
            members[key] &= ~(1 << j)
            if field:
                value = str(events[j][field]).casefold()
                counts[key][value] -= 1
                if not counts[key][value]:
                    del counts[key][value]
        if ordered and i in second:
            previous = next(
                (j for j in reversed(window) if stamps[j] < stamps[i]), None
            )
            if previous is not None:
                hits[i] = first[previous] | (1 << i)
        if i in first:
            window.append(i)
            if not ordered:
                members[key] |= 1 << i
                if field:
                    counts[key][str(event[field]).casefold()] += 1
                size = len(counts[key]) if field else len(window)
                if size >= c["condition"]["gte"]:
                    hits[i] = members[key]
    return hits


def run(text, dataset):
    start = perf_counter()
    docs = []
    validation = inspect(text, parsed=docs)
    if not validation["valid"]:
        raise ValueError(validation["errors"][0])
    ordered = sorted(
        ((timestamp(e), e) for e in dataset["events"]), key=lambda item: item[0]
    )
    stamps = [dt for dt, _ in ordered]
    events = [event for _, event in ordered]
    require(
        len({e["id"] for e in events}) == len(events), "Duplicate event identifiers."
    )
    # Remove labels before matching. IDs remain output metadata only.
    rows = [{k: v for k, v in e.items() if k not in ("label", "id")} for e in events]
    prior = {}
    fields = set()
    reasons = []
    warnings = validation["warnings"]
    for doc in docs:
        name = doc.get("name", "root")
        if "correlation" in doc:
            c = doc["correlation"]
            fields.update(c["group-by"])
            if "field" in c.get("condition", {}):
                fields.add(c["condition"]["field"])
            hits = correlate(c, rows, stamps, prior)
            reasons.append(
                f"{name}: {c['type']} by {', '.join(c['group-by'])} within {c['timespan']} {c.get('condition', '')}"
            )
        else:
            if not any(
                doc["logsource"].items() <= SOURCES[e["source"]].items() for e in rows
            ):
                warnings.append(
                    f"No matching source for {name}. Check logsource and dataset."
                )
            detection = doc["detection"]
            fields.update(
                spec.split("|")[0]
                for k, v in detection.items()
                if k != "condition"
                for spec in v
            )
            hits = single(doc, rows)
            reasons.append(f"{name}: {detection['condition']} ({len(hits)} events)")
        prior[name] = hits
    require(
        not fields.intersection({"label", "id"}),
        "Labels and record IDs cannot be detection inputs.",
    )
    correlated = "correlation" in docs[-1]
    evidence = 0
    for mask in hits.values():
        evidence |= mask
    indexes = {i for i in range(len(events)) if evidence & (1 << i)}
    scores = (
        metrics([dataset["truth"]], [bool(hits)])
        if correlated
        else metrics(
            [e.get("label") for e in events], [i in hits for i in range(len(events))]
        )
    )
    if scores is None:
        warnings.append(
            "Independent labels unavailable for this scope. Metrics omitted."
        )
    return dict(
        rule=validation["metadata"],
        yaml=text,
        scope="scenario" if correlated else "event",
        evaluated=len(events),
        matched=len(indexes),
        metrics=scores,
        fields=sorted(fields),
        ids=[events[i]["id"] for i in sorted(indexes)],
        explanation=reasons,
        warnings=warnings,
        correlations=[events[i]["id"] for i in hits] if correlated else [],
        duration=round((perf_counter() - start) * 1000, 2),
        status="completed",
    )
