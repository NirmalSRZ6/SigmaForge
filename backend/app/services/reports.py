import csv
import unicodedata
from io import BytesIO, StringIO

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from app.database.sqlite import now
from app.services.catalog import TECHNIQUES


def safe_cell(value):
    text = "".join(
        ch for ch in str(value) if not unicodedata.category(ch).startswith("C")
    )
    if unicodedata.normalize("NFKC", text).lstrip().startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


def csv_export(result):
    buffer = StringIO(newline="")
    writer = csv.writer(buffer, quoting=csv.QUOTE_ALL)
    ids = set(result["ids"])
    writer.writerow(
        [
            "test",
            "rule",
            "severity",
            "scope",
            "event",
            "timestamp",
            "source",
            "matched",
            "label",
            "relevant fields",
        ]
    )
    for event in result["dataset"]["events"]:
        values = [
            result["id"],
            result["rule"]["title"],
            result["rule"]["level"],
            result["scope"],
            event["id"],
            event["Timestamp"],
            event["source"],
            event["id"] in ids,
            event.get("label", ""),
            ", ".join(k + "=" + str(event.get(k, "missing")) for k in result["fields"]),
        ]
        writer.writerow(map(safe_cell, values))
    return buffer.getvalue()


def pdf_export(r):
    stream = BytesIO()
    page = Canvas(stream, pagesize=A4)
    page.setTitle("SigmaForge | Detection test")
    w, h = A4
    navy, blue, slate, teal = "#102039", "#1958A6", "#455A70", "#007B75"

    def box(x, y, width, height, fill):
        page.setFillColor(HexColor(fill))
        page.rect(x, h - y - height, width, height, stroke=0, fill=1)

    def line(y, value, x=40, size=11, color=navy, bold=False, width=516):
        font = "Helvetica-Bold" if bold else "Helvetica"
        page.setFont(font, size)
        page.setFillColor(HexColor(color))
        text = " ".join(str(value).split()).encode("cp1252", "replace").decode("cp1252")
        if page.stringWidth(text, font, size) > width:
            text = text[:160]
            while page.stringWidth(text + "...", font, size) > width:
                text = text[:-1]
            text += "..."
        page.drawString(x, h - y, text)

    def heading(y, title):
        line(y, title, size=10, color=blue, bold=True)
        box(40, y + 8, 515, 1, "#D4DFE9")

    box(0, 0, w, 113, navy)
    box(0, 113, w, 4, "#39CBBF")
    line(
        34,
        "SIGMAFORGE    /    LOCAL DETECTION LAB",
        size=11,
        color="#78ECDD",
        bold=True,
    )
    line(74, "Detection test report", size=25, color="#FFFFFF", bold=True)
    line(
        97,
        "Generated " + now()[:19] + " UTC    |    Test " + r["id"],
        size=9,
        color="#D6E5F3",
    )
    title = " ".join(r["rule"]["title"].split())
    if page.stringWidth(title, "Helvetica-Bold", 17) <= 510:
        line(154, title, size=17, bold=True)
    else:
        for index in range(3):
            line(
                132 + index * 14,
                title[index * 54 : (index + 1) * 54],
                size=10,
                bold=True,
            )
    line(
        177,
        f"{r['rule']['level'].upper()}   /   {r['rule']['category']}   /   {r['rule']['id']}",
        size=10,
        color=slate,
    )
    settings = r["dataset"]["settings"]
    line(
        202,
        f"Dataset    {r['datasetTitle']}   |   {r['dataset']['source']}   |   Seed {settings.get('seed', 'n/a')}",
    )
    line(
        222,
        f"Tested    {r['created'][:19]} UTC   |   {r['duration']} ms   |   {r['scope']} scope",
    )
    for i, (title, value) in enumerate(
        [
            ("Evaluated events", r["evaluated"]),
            ("Matched events", r["matched"]),
            ("Unmatched events", r["evaluated"] - r["matched"]),
        ]
    ):
        x = 40 + 175 * i
        box(x, 245, 165, 65, "#EDF4FA")
        line(265, title, x + 13, 10, slate)
        line(296, value, x + 13, 21, teal, True)
    heading(340, "01    /    DETECTION QUALITY")
    m = r["metrics"]
    if m:
        for j, (name, key) in enumerate(
            [
                ("Accuracy", "accuracy"),
                ("Precision", "precision"),
                ("Recall", "recall"),
                ("F1 score", "f1"),
                ("False-positive rate", "fpr"),
                ("False-negative rate", "fnr"),
            ]
        ):
            x, y = 40 + j % 3 * 175, 373 + j // 3 * 48
            line(y, name, x, 10, slate)
            line(
                y + 19,
                "Undefined" if m[key] is None else f"{m[key]:.2%}",
                x,
                13,
                navy,
                True,
            )
        heading(474, "02    /    CONFUSION MATRIX")
        for j, values in enumerate(
            [
                ("Ground truth", "Matched", "No match"),
                ("Positive", f"TP   {m['tp']}", f"FN   {m['fn']}"),
                ("Negative", f"FP   {m['fp']}", f"TN   {m['tn']}"),
            ]
        ):
            box(40, 494 + 24 * j, 515, 23, "#EDF4FA" if j != 1 else "#F6F9FC")
            for i, value in enumerate(values):
                line(510 + 24 * j, value, 50 + i * 175, 10, navy, j == 0)
    else:
        line(
            385,
            "Metrics and confusion matrix unavailable. Independent labels are missing.",
        )
        line(415, "Use a dataset with independent labels to assess accuracy.")
        line(
            439,
            "Correlation scoring requires a scenario label. Imported files contain event data only.",
        )
        heading(474,"02    /    CONFUSION MATRIX")
        line(508,"The event count is available, but there is no verified positive or negative class.")
        line(531,"Do not treat unmatched records as true negatives without ground truth.")
    heading(597, "03    /    MITRE ATT&CK MAPPINGS")
    line(
        626,
        ", ".join(
            t + " " + TECHNIQUES.get(t, ["Unverified"])[0] for t in r["rule"]["tags"]
        )
        or "No mapped techniques",
    )
    line(
        646,
        "Source: MITRE ATT&CK Enterprise | https://attack.mitre.org/techniques/",
        size=9,
        color=slate,
    )
    heading(664, "04    /    LIMITATIONS AND NEXT STEPS")
    line(
        692,
        "Synthetic results depend on the selected scenario. They do not establish production coverage.",
    )
    line(
        713,
        "One dataset is one correlation trial. Undefined rates have zero denominators."
        if r["scope"] == "scenario"
        else "Each event is scored independently. Undefined rates have zero denominators.",
    )
    line(
        734,
        "Review benign matches and refine the selection before retesting."
        if m and m["fp"]
        else "Review missed events, source mapping and thresholds. Retest with other seeds.",
    )
    line(
        755,
        r["warnings"][0]
        if r["warnings"]
        else "Use the JSON snapshot for full field values, labels and rule criteria.",
        color=slate,
    )
    box(40, 787, 515, 1, "#D4DFE9")
    line(
        807,
        "SigmaForge    /    Synthetic security testing    |    1 of 1",
        size=10,
        color=slate,
    )
    page.save()
    return stream.getvalue()
