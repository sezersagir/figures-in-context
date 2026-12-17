"""Independent check of batch-03.json. Run: python3 verify_batch_03.py

It does NOT import documents_03.py or batch_03.py. It reads the numbers back from the generated
Markdown documents (what the model sees), recomputes every answer by a second, separate route
with Decimal, and compares with the reference answers. It also checks:
- that the tables in the documents add up,
- that no rounded reference sits close to a rounding boundary,
- that every trap value differs from the reference answer.
"""
import json
import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal as D, getcontext
from pathlib import Path

getcontext().prec = 50
BASE = Path(__file__).resolve().parent.parent
DOCS = BASE / "documents"
CASES = {c["id"]: c for c in json.loads((BASE / "batch-03.json").read_text(encoding="utf-8"))}
failures = []


def num(cell):
    """'(1,234.5)' -> -1234.5; strips €, $, £, %, ¹ and bold markers."""
    s = re.sub(r"[€$£%¹*+\s]", "", cell).replace(",", "")
    if s in ("–", "-", ""):
        return D(0)
    neg = s.startswith("(") and s.endswith(")")
    return -D(s.strip("()")) if neg else D(s)


def row(text, label):
    """Cells of the first table row whose first cell is `label` (bold markers ignored)."""
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and cells[0].replace("*", "") == label:
            return cells[1:]
    raise KeyError(label)


def find(text, pattern):
    m = re.search(pattern, text)
    if not m:
        raise KeyError(pattern)
    return m.group(1)


def check(case_id, computed):
    ref = CASES[case_id]["reference_answer"]
    if ref["exact"]:
        ok = computed == D(ref["value"])
    else:
        step = D(1).scaleb(-ref["decimals"])
        ok = computed.quantize(step, ROUND_HALF_UP) == D(ref["value"])
        distance = abs((computed / step) % 1 - D("0.5"))
        if distance < D("1e-4"):
            failures.append(f"{case_id}: {computed} is close to a rounding boundary")
    status = "ok " if ok else "FAIL"
    print(f"{status} {case_id}: recomputed {computed:.6f} | reference {ref['value']} {ref['unit']}")
    if not ok:
        failures.append(f"{case_id}: recomputed {computed}, reference {ref['value']}")


def same(a, b, what):
    if a != b:
        failures.append(f"table does not add up: {what}: {a} != {b}")


# ----- Norvik ---------------------------------------------------------------------------------
nv = (DOCS / "norvik-components-annual-report-2025.md").read_text(encoding="utf-8")
lines = {l.split("|")[1].strip().replace("*", ""): [num(c) for c in l.strip().strip("|").split("|")[1:3]]
         for l in nv.split("### Page 2")[1].split("### Page 3")[0].splitlines()
         if l.startswith("| ") and not l.startswith("| |") and "---" not in l}
gp = lines["Revenue"][0] + lines["Cost of sales"][0]
same(gp, lines["Gross profit"][0], "gross profit 2025")
ebit_sum = gp + sum(lines[k][0] for k in ["Selling expenses", "Administrative expenses",
                                         "Other operating income", "Other operating expenses"])
same(ebit_sum, lines["EBIT"][0], "EBIT 2025")
same(lines["EBIT"][0] + lines["Financial income"][0] + lines["Financial expenses"][0],
     lines["Earnings before taxes"][0], "EBT 2025")
same(lines["Net income from continuing operations"][0] + lines["Result from discontinued operations"][0],
     lines["Net income"][0], "net income 2025")
revenue, ebit = lines["Revenue"], lines["EBIT"]

# FC-012: margin change
check("FC-012", (ebit[0] / revenue[0] - ebit[1] / revenue[1]) * 100)

# FC-013: Q4 from cumulative table
p4 = nv.split("### Page 4")[1].split("### Page 5")[0]
c25 = [num(c) for c in row(p4, "2025")]
c24 = [num(c) for c in row(p4, "2024")]
same(c25[3], revenue[0], "full year 2025 = income statement")
same(c24[3], revenue[1], "full year 2024 = income statement")
check("FC-013", ((c25[3] - c25[2]) / (c24[3] - c24[2]) - 1) * 100)

# FC-014: FCF
p5 = nv.split("### Page 5")[1].split("### Page 6")[0]
ocf = [num(c) for c in row(p5, "Cash flow from operating activities")]
ppe = [num(c) for c in row(p5, "Purchase of property, plant and equipment")]
intang = [num(c) for c in row(p5, "Purchase of intangible assets")]
lease = [num(c) for c in row(p5, "Principal elements of lease payments")]
f = [ocf[i] + ppe[i] + intang[i] + lease[i] for i in (0, 1)]
check("FC-014", (f[0] - f[1]) * 1000)

# FC-015: erratum
p3 = nv.split("### Page 3")[1].split("### Page 4")[0]
seg_rev = [num(c) for c in row(p3, "Segment revenue")[:3]]
seg_ebit_printed = [num(c) for c in row(p3, "Segment EBIT")]
corrected = num(find(nv, r"The correct figure is €([\d,]+) thousand"))
if sum(seg_ebit_printed[:4]) == seg_ebit_printed[4]:
    failures.append("the misprint should make the segment table not add up")
same(seg_ebit_printed[0] + corrected + seg_ebit_printed[2] + seg_ebit_printed[3], seg_ebit_printed[4],
     "segment EBIT with the corrected Sensors figure")
check("FC-015", corrected / seg_rev[1] * 100)

# FC-016: dividend
issued = num(find(nv, r"divided into ([\d,]+) no-par"))
treasury_now = num(find(nv, r"\(12 March 2026\) it held ([\d,]+) treasury"))
dps = num(find(nv, r"dividend of €([\d.]+) per share entitled"))
check("FC-016", (issued - treasury_now) * dps)

# FC-017: ROCE
ce_line = [l for l in p5.splitlines() if l.startswith("| 1,064,830")][0]
ce = [num(c) for c in ce_line.strip().strip("|").split("|")]
check("FC-017", ebit[0] / ((ce[0] + ce[1]) / 2) * 100)

# FC-018: CAGR
p7 = nv.split("### Page 7")[1].split("### Page 8")[0]
five = [num(c) for c in row(p7, "Revenue")]
check("FC-018", ((five[4] / five[0]) ** (D(1) / 4) - 1) * 100)

# FC-019
ext = [num(c) for c in row(p3, "External revenue")]
same(ext[0] + ext[1] + ext[2], ext[4], "external revenue = group")
check("FC-019", ext[1] / ext[4] * 100)

# ----- Calder Bay -----------------------------------------------------------------------------
cb = (DOCS / "calder-bay-interim-results-h1-fy2026.md").read_text(encoding="utf-8")
usd = [num(find(cb, r"Revenue was \$([\d,]+) thousand")), num(find(cb, r"H1 FY2025: \$([\d,]+) thousand"))]
avg = [num(c) for c in row(cb, "Average rate for the half year")]
check("FC-020", usd[0] * 1000 / avg[0])
check("FC-021", (usd[0] / usd[1] - 1) * 100)  # same rate for both periods cancels out
grp = [num(c) for c in row(cb, "Group revenue")[:2]]
q1_26 = num(find(cb, r"30 June 2025\), published in our trading update of 24 July 2025, was £([\d.]+) million"))
q1_25 = num(find(cb, r"first quarter of FY2025 is £([\d.]+) million"))
check("FC-022", ((grp[0] - q1_26) / (grp[1] - q1_25) - 1) * 100)
amount = num(find(cb, r"drew £([\d]+) million")) * 10**6
sonia = num(find(cb, r"averaged ([\d.]+)% per annum"))
bps = num(find(cb, r"margin of ([\d]+) basis points"))
start = date(2025, 5, int(find(cb, r"On (\d+) May 2025 the group drew")))
end = date(2025, 8, int(find(cb, r"repaid in full on (\d+) August 2025")))
check("FC-023", amount * (sonia + bps / 100) / 100 * (end - start).days / 365)

# ----- Contract -------------------------------------------------------------------------------
hw = (DOCS / "harwick-supply-agreement-schedule-3.md").read_text(encoding="utf-8")
base_prices = [num(row(hw, t)[1]) for t in ("1", "2", "3")]
idx_line = [l for l in hw.splitlines() if l.startswith("| 112.4")][0]
idx = [num(c) for c in idx_line.strip().strip("|").split("|")]
cap = num(find(hw, r"capped at \+([\d.]+)%"))
adj = min((idx[2] / idx[1] - 1) * 100, cap)
prices = [(p * (1 + adj / 100)).quantize(D("0.01"), ROUND_HALF_UP) for p in base_prices]
minimum = num(find(hw, r"below €([\d,]+), the Supplier"))

log = []
for l in hw.split("### Page 4")[1].splitlines():
    m = re.match(r"\| (\d\d) \| [^|]+ \| (\d+) (\w+) 2026 \| ([\d,]+) \| (yes|no) \|", l)
    if m:
        log.append((m.group(3), num(m.group(4)), m.group(5) == "yes"))
returned = num(find(hw, r"\*\* ([\d,]+) units from shipment no\. 05"))


def bill(units, prices, limits):
    """Second route: walk the tiers from the top instead of from the bottom."""
    t1, t2 = limits
    u3 = max(units - t2, 0)
    u2 = max(min(units, t2) - t1, 0)
    u1 = min(units, t1)
    return u1 * prices[0] + u2 * prices[1] + u3 * prices[2]


mar_units = sum(u for mon, u, _ in log if mon == "Mar") - returned
mar_express = sum(1 for mon, _, ex in log if mon == "Mar" and ex)
base = bill(mar_units, prices, (25000, 55000))
check("FC-024", max(base, minimum) + base * D("0.015") + mar_express * 210)
check("FC-026", base / mar_units)

feb_units = sum(u for mon, u, _ in log if mon == "Feb")
feb_express = sum(1 for mon, _, ex in log if mon == "Feb" and ex)
base_f = bill(feb_units, prices, (25000, 55000))
check("FC-025", max(base_f, minimum) + base_f * D("0.025") + feb_express * 185)

# ----- Traps must differ from the reference ---------------------------------------------------
for cid, c in CASES.items():
    ref = D(c["reference_answer"]["value"])
    for t in c["traps"]:
        for token in re.findall(r":\s*(-?[\d,]+(?:\.\d+)?)", t):
            v = D(token.replace(",", ""))
            if v == ref:
                failures.append(f"{cid}: trap '{t}' gives the reference answer")

print()
if failures:
    print("PROBLEMS:")
    for f in failures:
        print(" -", f)
    raise SystemExit(1)
print(f"All {len(CASES)} reference answers confirmed by an independent calculation; tables add up; traps differ.")
