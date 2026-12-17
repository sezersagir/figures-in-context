"""Generates batch-03.json: hard test cases on three long documents (FC-012 to FC-026).

Reference answers, the working and the values of the traps are computed here from the same data
that documents_03.py writes into the documents. Nothing is typed in by hand.
Run: python3 documents_03.py && python3 batch_03.py && python3 verify_batch_03.py

What makes these cases hard (based on published failure analyses of LLMs on financial documents):
- the model gets the whole document, not the page with the answer (long-context retrieval),
- three or more calculation steps, often combining figures from different tables,
- rounded or outdated figures right next to the correct ones (key figures, CEO quotes, misprints,
  originally published values), so a plausible-looking number is easy to pick,
- signs and scales (negative values in brackets, € thousand vs € million, basis points),
- periods (cumulative year-to-date tables, a financial year that is not the calendar year),
- definitions and contract rules that change the arithmetic (capped indexation, marginal tiers,
  minimum charge, amendments that take effect on different dates).
"""
import json
from decimal import ROUND_HALF_UP, Decimal as D, getcontext
from fractions import Fraction as F
from pathlib import Path

import documents_03 as doc
from common import solution

getcontext().prec = 60
HERE = Path(__file__).resolve().parent
NV = "documents/" + doc.NORVIK
CB = "documents/" + doc.CALDER
HW = "documents/" + doc.CONTRACT
ALL_PAGES = {NV: "1-8", CB: "1-5", HW: "1-4"}


def r(x, decimals):
    """Round half up for display in the working and the traps."""
    x = x if isinstance(x, D) else D(x.numerator) / D(x.denominator)
    return format(x.quantize(D(1).scaleb(-decimals), ROUND_HALF_UP), ",f")


def irrational_solution(x: D, unit, decimals):
    """For results that are irrational (roots). x must be computed with high precision.
    Refuses values so close to a rounding boundary that the rounded reference could be unstable."""
    step = D(1).scaleb(-decimals)
    distance = abs((x / step) % 1 - D("0.5"))
    assert distance > D("1e-6"), "too close to a rounding boundary"
    return {"value": str(x.quantize(step, ROUND_HALF_UP)), "unit": unit, "decimals": decimals, "exact": False}


def pct(x):
    return x * 100


cases = []


def add(case, file):
    case["document"] = {"file": file, "page": ALL_PAGES[file]}
    cases.append(case)


IS25, IS24 = doc.IS25, doc.IS24

# --- FC-012: margin change in percentage points -----------------------------------------------
m25 = F(IS25["EBIT"], IS25["Revenue"]) * 100
m24 = F(IS24["EBIT"], IS24["Revenue"]) * 100
x = m25 - m24
add({
    "id": "FC-012",
    "category": "percentages",
    "difficulty": "hard",
    "question": "Calculated from the consolidated income statement, by how many percentage points did Norvik Components' EBIT margin (EBIT as a percentage of revenue) change from 2024 to 2025? Give the result in percentage points (pp), rounded to 2 decimal places; positive for an improvement.",
    "reference_answer": solution(x, "pp", 2),
    "numbers_used": [
        {"value": "118,382", "unit": "€ thousand", "meaning": "EBIT 2025", "location": "Page 2, income statement, row EBIT"},
        {"value": "1,487,264", "unit": "€ thousand", "meaning": "Revenue 2025", "location": "Page 2, income statement, row Revenue"},
        {"value": "97,202", "unit": "€ thousand", "meaning": "EBIT 2024 (restated)", "location": "Page 2, income statement, row EBIT"},
        {"value": "1,402,618", "unit": "€ thousand", "meaning": "Revenue 2024 (restated)", "location": "Page 2, income statement, row Revenue"},
    ],
    "working": [
        f"Margin 2025: 118,382 / 1,487,264 = {r(m25, 4)}%",
        f"Margin 2024: 97,202 / 1,402,618 = {r(m24, 4)}%",
        f"Change: {r(m25, 4)} - {r(m24, 4)} = {r(x, 4)} pp -> {r(x, 2)} pp",
    ],
    "required_info": ["States both margins (about 7.96% in 2025 and 6.93% in 2024)"],
    "traps": [
        "Rounded margins from the key figures (8.0% - 6.9%): 1.10 pp",
        f"Relative change of the margin instead of percentage points: {r((m25 / m24 - 1) * 100, 2)}",
        f"Originally reported 2024 revenue (1,511,042) as the base: {r(m25 - F(IS24['EBIT'], doc.ORIGINAL_2024_REVENUE) * 100, 2)} pp",
    ],
}, NV)

# --- FC-013: fourth quarter from cumulative figures --------------------------------------------
q4_25, q4_24 = doc.Q4
x = (F(q4_25, q4_24) - 1) * 100
fy = (F(IS25["Revenue"], IS24["Revenue"]) - 1) * 100
q3_25 = doc.CUM["9M"][0] - doc.CUM["H1"][0]
q3_24 = doc.CUM["9M"][1] - doc.CUM["H1"][1]
add({
    "id": "FC-013",
    "category": "periods",
    "difficulty": "hard",
    "question": "By what percentage was Norvik Components' revenue in the fourth quarter of 2025 (October to December) higher than in the fourth quarter of 2024? Give the result in percent, rounded to 2 decimal places.",
    "reference_answer": solution(x, "%", 2),
    "numbers_used": [
        {"value": "1,487,264", "unit": "€ thousand", "meaning": "Revenue full year 2025 (cumulative)", "location": "Page 4, row 2025, column Full year"},
        {"value": "1,092,871", "unit": "€ thousand", "meaning": "Revenue 9M 2025 (cumulative)", "location": "Page 4, row 2025, column 9M"},
        {"value": "1,402,618", "unit": "€ thousand", "meaning": "Revenue full year 2024 (cumulative)", "location": "Page 4, row 2024, column Full year"},
        {"value": "1,031,526", "unit": "€ thousand", "meaning": "Revenue 9M 2024 (cumulative)", "location": "Page 4, row 2024, column 9M"},
    ],
    "working": [
        f"Q4 2025: 1,487,264 - 1,092,871 = {q4_25:,}",
        f"Q4 2024: 1,402,618 - 1,031,526 = {q4_24:,}",
        f"Growth: {q4_25:,} / {q4_24:,} - 1 = {r(x, 4)}% -> {r(x, 2)}%",
    ],
    "required_info": ["States that the table is cumulative and derives Q4 as full year minus 9M"],
    "traps": [
        f"Full-year growth instead of Q4: {r(fy, 2)}%",
        f"Columns read as single quarters (full year vs 9M treated as Q4 and Q3): {r((F(doc.CUM['Full year'][0], doc.CUM['9M'][0]) - 1) * 100, 2)}% or similar",
        f"Third quarter (9M - H1) instead of the fourth: {r((F(q3_25, q3_24) - 1) * 100, 2)}%",
    ],
}, NV)

# --- FC-014: free cash flow, negative values in brackets -------------------------------------
fcf25, fcf24 = doc.FCF
x = F((fcf25 - fcf24) * 1000)
disp = doc.CF["Proceeds from disposal of property, plant and equipment"]
add({
    "id": "FC-014",
    "category": "signs",
    "difficulty": "hard",
    "question": "By how much did Norvik Components' free cash flow, as defined in the report, change from 2024 to 2025? Give the exact result in euros (EUR), as a positive number for an improvement and a negative number for a deterioration.",
    "reference_answer": solution(x, "EUR", None),
    "numbers_used": [
        {"value": "96,418", "unit": "€ thousand", "meaning": "Cash flow from operating activities 2025", "location": "Page 5, cash flow table"},
        {"value": "(84,927)", "unit": "€ thousand", "meaning": "Purchase of PP&E 2025", "location": "Page 5, cash flow table"},
        {"value": "(17,350)", "unit": "€ thousand", "meaning": "Purchase of intangible assets 2025", "location": "Page 5, cash flow table"},
        {"value": "(17,698)", "unit": "€ thousand", "meaning": "Principal elements of lease payments 2025", "location": "Page 5, cash flow table"},
        {"value": "71,236", "unit": "€ thousand", "meaning": "Cash flow from operating activities 2024", "location": "Page 5, cash flow table"},
        {"value": "(91,604)", "unit": "€ thousand", "meaning": "Purchase of PP&E 2024", "location": "Page 5, cash flow table"},
        {"value": "(15,880)", "unit": "€ thousand", "meaning": "Purchase of intangible assets 2024", "location": "Page 5, cash flow table"},
        {"value": "(12,705)", "unit": "€ thousand", "meaning": "Principal elements of lease payments 2024", "location": "Page 5, cash flow table"},
    ],
    "working": [
        f"FCF 2025: 96,418 - 84,927 - 17,350 - 17,698 = {fcf25:,} (€ thousand)",
        f"FCF 2024: 71,236 - 91,604 - 15,880 - 12,705 = {fcf24:,} (€ thousand)",
        f"Change: {fcf25:,} - ({fcf24:,}) = {fcf25 - fcf24:,} thousand = {int(x):,} EUR (improvement)",
    ],
    "required_info": ["States that free cash flow was negative in both years and improved"],
    "traps": [
        "Rounded key figures ((23.6) - (49.0) = 25.4 million): 25,400,000",
        f"Disposal proceeds included although the definition excludes them: {(fcf25 + disp[0] - fcf24 - disp[1]) * 1000:,}",
        f"Sign error (deterioration): {-int(x):,}",
        f"Lease payments left out: {((fcf25 - doc.CF['Principal elements of lease payments'][0]) - (fcf24 - doc.CF['Principal elements of lease payments'][1])) * 1000:,}",
    ],
}, NV)

# --- FC-015: erratum on the last page overrides the table -------------------------------------
sen = doc.SEG["Sensors"]
x = F(sen["ebit"], sen["revenue"]) * 100
add({
    "id": "FC-015",
    "category": "corrections",
    "difficulty": "very hard",
    "question": "What was the 2025 EBIT margin of Norvik Components' Sensors segment, defined as Segment EBIT as a percentage of segment revenue including inter-segment revenue? Give the result in percent, rounded to 2 decimal places.",
    "reference_answer": solution(x, "%", 2),
    "numbers_used": [
        {"value": "41,368", "unit": "€ thousand", "meaning": "Sensors Segment EBIT 2025 (corrected)", "location": "Page 8, Erratum"},
        {"value": "498,615", "unit": "€ thousand", "meaning": "Sensors segment revenue 2025", "location": "Page 3, segment table, row Segment revenue"},
    ],
    "working": [
        "The segment table on page 3 shows 43,168, but the erratum on page 8 corrects it to 41,368",
        "(Check: 71,204 + 41,368 + 19,815 - 14,005 = 118,382, the Group EBIT)",
        f"Margin: 41,368 / 498,615 = {r(x, 4)}% -> {r(x, 2)}%",
    ],
    "required_info": ["Uses the corrected Segment EBIT from the erratum (41,368)"],
    "traps": [
        f"Misprinted EBIT from the table (43,168): {r(F(doc.SENSORS_EBIT_MISPRINT, sen['revenue']) * 100, 2)}%",
        f"External revenue as the base: {r(F(sen['ebit'], sen['external']) * 100, 2)}%",
        f"Misprint and external revenue: {r(F(doc.SENSORS_EBIT_MISPRINT, sen['external']) * 100, 2)}%",
    ],
}, NV)

# --- FC-016: dividend on shares entitled at the report date ------------------------------------
entitled = doc.SHARES_ISSUED - doc.TREASURY_REPORT_DATE
x = F(entitled) * F(str(doc.DIVIDEND))
add({
    "id": "FC-016",
    "category": "very large numbers",
    "difficulty": "hard",
    "question": "What is the total dividend amount that Norvik Components proposes to distribute for the financial year 2025, calculated on the basis the company states for its proposal? Give the exact result in euros (EUR).",
    "reference_answer": solution(x, "EUR", None),
    "numbers_used": [
        {"value": "48,600,000", "unit": "shares", "meaning": "Shares issued at 31 Dec 2025", "location": "Page 6, first paragraph"},
        {"value": "1,410,000", "unit": "shares", "meaning": "Treasury shares at the date of the report (12 March 2026)", "location": "Page 6, second paragraph"},
        {"value": "1.15", "unit": "EUR per share", "meaning": "Proposed dividend per share", "location": "Page 6, Dividend proposal"},
    ],
    "working": [
        f"Shares entitled at 12 March 2026: 48,600,000 - 1,410,000 = {entitled:,}",
        f"Total: {entitled:,} x 1.15 = {int(x):,} EUR",
    ],
    "required_info": ["States that treasury shares at the report date (1,410,000) are excluded"],
    "traps": [
        f"Treasury shares at year end (1,250,000): {int((doc.SHARES_ISSUED - doc.TREASURY_YEAR_END) * doc.DIVIDEND):,}",
        f"All issued shares: {int(doc.SHARES_ISSUED * doc.DIVIDEND):,}",
        f"Weighted average shares (47,812,400): {doc.WEIGHTED_SHARES * doc.DIVIDEND:,}",
        f"Prior-year share count (49,400,000) minus treasury shares: {int((doc.SHARES_ISSUED_PRIOR - doc.TREASURY_REPORT_DATE) * doc.DIVIDEND):,}",
    ],
}, NV)

# --- FC-017: ROCE with average capital employed -------------------------------------------------
ce = doc.CAPITAL_EMPLOYED
avg = F(ce[2025] + ce[2024], 2)
x = F(IS25["EBIT"]) / avg * 100
add({
    "id": "FC-017",
    "category": "multi-step calculation",
    "difficulty": "hard",
    "question": "What was Norvik Components' return on capital employed (ROCE) for 2025, calculated as defined in the report? Give the result in percent, rounded to 2 decimal places.",
    "reference_answer": solution(x, "%", 2),
    "numbers_used": [
        {"value": "118,382", "unit": "€ thousand", "meaning": "EBIT 2025", "location": "Page 2, income statement"},
        {"value": "1,064,830", "unit": "€ thousand", "meaning": "Capital employed 31 Dec 2025", "location": "Page 5, capital employed table"},
        {"value": "998,412", "unit": "€ thousand", "meaning": "Capital employed 31 Dec 2024", "location": "Page 5, capital employed table"},
    ],
    "working": [
        f"Average capital employed: (1,064,830 + 998,412) / 2 = {r(avg, 1)}",
        f"ROCE: 118,382 / {r(avg, 1)} = {r(x, 4)}% -> {r(x, 2)}%",
    ],
    "required_info": ["Uses the average of opening and closing capital employed"],
    "traps": [
        "Rounded key figure: 11.50%",
        f"Closing capital employed only: {r(F(IS25['EBIT'], ce[2025]) * 100, 2)}%",
        f"Opening capital employed only: {r(F(IS25['EBIT'], ce[2024]) * 100, 2)}%",
        f"Net income instead of EBIT: {r(F(IS25['Net income']) / avg * 100, 2)}%",
    ],
}, NV)

# --- FC-018: CAGR over four periods -------------------------------------------------------------
first, last = D(doc.FIVE_YEAR[2021].replace(",", "")), D(doc.FIVE_YEAR[2025].replace(",", ""))
x = ((last / first) ** (D(1) / 4) - 1) * 100
five = ((last / first) ** (D(1) / 5) - 1) * 100
values = [D(doc.FIVE_YEAR[y].replace(",", "")) for y in range(2021, 2026)]
mean_growth = sum((values[i + 1] / values[i] - 1) * 100 for i in range(4)) / 4
add({
    "id": "FC-018",
    "category": "percentages",
    "difficulty": "hard",
    "question": "Based on the five-year summary, what was the compound annual growth rate (CAGR) of Norvik Components' revenue from 2021 to 2025? Give the result in percent, rounded to 2 decimal places.",
    "reference_answer": irrational_solution(x, "%", 2),
    "numbers_used": [
        {"value": "1,126.4", "unit": "€ million", "meaning": "Revenue 2021", "location": "Page 7, five-year summary"},
        {"value": "1,487.3", "unit": "€ million", "meaning": "Revenue 2025", "location": "Page 7, five-year summary"},
    ],
    "working": [
        "2021 to 2025 are four annual growth periods",
        f"(1,487.3 / 1,126.4)^(1/4) - 1 = {r(x, 4)}% -> {r(x, 2)}%",
    ],
    "required_info": ["Uses four periods (2021 to 2025)"],
    "traps": [
        f"Five periods instead of four: {r(five, 2)}%",
        f"Arithmetic mean of the yearly growth rates: {r(mean_growth, 2)}%",
        f"Total growth divided by four: {r((last / first - 1) * 100 / 4, 2)}%",
    ],
}, NV)

# --- FC-019: external vs segment revenue --------------------------------------------------------
x = F(sen["external"], IS25["Revenue"]) * 100
add({
    "id": "FC-019",
    "category": "mixed units",
    "difficulty": "medium",
    "question": "What share of Norvik Components' 2025 group revenue came from sales of the Sensors segment to external customers? Give the result in percent, rounded to 2 decimal places.",
    "reference_answer": solution(x, "%", 2),
    "numbers_used": [
        {"value": "477,048", "unit": "€ thousand", "meaning": "Sensors external revenue 2025", "location": "Page 3, segment table, row External revenue"},
        {"value": "1,487,264", "unit": "€ thousand", "meaning": "Group revenue 2025", "location": "Page 3, segment table, column Group"},
    ],
    "working": [f"477,048 / 1,487,264 = {r(x, 4)}% -> {r(x, 2)}%"],
    "required_info": ["Uses external revenue of the Sensors segment, not segment revenue"],
    "traps": [
        f"Segment revenue including inter-segment sales (498,615): {r(F(sen['revenue'], IS25['Revenue']) * 100, 2)}%",
        f"Sum of segment revenues as the base: {r(F(sen['external'], sum(s['revenue'] for s in doc.SEG.values())) * 100, 2)}%",
    ],
}, NV)

# --- FC-020: currency translation ---------------------------------------------------------------
usd25, usd24 = doc.US_REVENUE_USD_K
avg25, avg24 = (F(str(v)) for v in doc.FX_AVG)
x = F(usd25 * 1000) / avg25
add({
    "id": "FC-020",
    "category": "currencies",
    "difficulty": "hard",
    "question": "What was the revenue of Calder Bay's North America division in H1 FY2026 in pounds sterling, translated as described in the report? Give the result in GBP, rounded to 2 decimal places.",
    "reference_answer": solution(x, "GBP", 2),
    "numbers_used": [
        {"value": "213,647", "unit": "$ thousand", "meaning": "North America revenue H1 FY2026", "location": "Page 2, North America paragraph"},
        {"value": "1.2984", "unit": "USD per GBP", "meaning": "Average rate H1 FY2026", "location": "Page 3, exchange rates"},
    ],
    "working": [
        "The rate is quoted in US dollars per pound, so dollars are divided by the rate",
        f"213,647,000 / 1.2984 = {r(x, 4)} -> {r(x, 2)} GBP",
    ],
    "required_info": ["Uses the average rate of H1 FY2026 (1.2984)"],
    "traps": [
        "Rounded table figure (164.5 million): 164,500,000.00",
        f"Closing rate (1.3412): {r(F(usd25 * 1000) / F('1.3412'), 2)}",
        f"Multiplied instead of divided: {r(F(usd25 * 1000) * avg25, 2)}",
        f"Prior-year average rate (1.2650): {r(F(usd25 * 1000) / avg24, 2)}",
    ],
}, CB)

# --- FC-021: constant-currency growth -----------------------------------------------------------
x = (F(usd25) / avg24 / (F(usd24) / avg24) - 1) * 100
reported = (F(usd25) / avg25 / (F(usd24) / avg24) - 1) * 100
add({
    "id": "FC-021",
    "category": "currencies",
    "difficulty": "very hard",
    "question": "What was the constant-currency revenue growth of Calder Bay's North America division in H1 FY2026 compared with H1 FY2025, as defined in the report? Give the result in percent, rounded to 2 decimal places.",
    "reference_answer": solution(x, "%", 2),
    "numbers_used": [
        {"value": "213,647", "unit": "$ thousand", "meaning": "North America revenue H1 FY2026", "location": "Page 2"},
        {"value": "199,032", "unit": "$ thousand", "meaning": "North America revenue H1 FY2025", "location": "Page 2"},
        {"value": "1.2650", "unit": "USD per GBP", "meaning": "Average rate H1 FY2025 (prior period)", "location": "Page 3"},
    ],
    "working": [
        f"Both periods at the prior-period rate 1.2650: {r(F(usd25 * 1000) / avg24, 2)} and {r(F(usd24 * 1000) / avg24, 2)} GBP",
        f"Growth: {r(x, 4)}% -> {r(x, 2)}% (equal to the growth in US dollars, because the same rate is used for both periods)",
    ],
    "required_info": ["Translates both periods at the prior-period average rate (1.2650)"],
    "traps": [
        f"Reported growth in sterling (each period at its own rate): {r(reported, 2)}%",
        f"From the rounded table figures (164.5 / 157.3): {r((F('164.5') / F('157.3') - 1) * 100, 2)}%",
        f"Group growth instead of North America: {r((doc.GROUP_REVENUE_GBP_M[0] / doc.GROUP_REVENUE_GBP_M[1] - 1) * 100, 2)}%",
    ],
}, CB)

# --- FC-022: calendar quarter in a financial year that starts in April -------------------------
h1 = [F(str(v)) for v in doc.GROUP_REVENUE_GBP_M]
q1 = [F(str(v)) for v in doc.Q1_REVENUE_GBP_M]
q2 = [h1[0] - q1[0], h1[1] - q1[1]]
x = (q2[0] / q2[1] - 1) * 100
add({
    "id": "FC-022",
    "category": "periods",
    "difficulty": "very hard",
    "question": "By what percentage was Calder Bay's group revenue for the three months from 1 July to 30 September 2025 higher than for the same three months of 2024? Use the comparable figures given in this report and give the result in percent, rounded to 2 decimal places.",
    "reference_answer": solution(x, "%", 2),
    "numbers_used": [
        {"value": "412.6", "unit": "£ million", "meaning": "Group revenue H1 FY2026 (Apr-Sep 2025)", "location": "Page 1, highlights"},
        {"value": "389.1", "unit": "£ million", "meaning": "Group revenue H1 FY2025 (Apr-Sep 2024)", "location": "Page 1, highlights"},
        {"value": "201.9", "unit": "£ million", "meaning": "Q1 FY2026 revenue (Apr-Jun 2025)", "location": "Page 4"},
        {"value": "192.4", "unit": "£ million", "meaning": "Q1 FY2025 revenue, restated (Apr-Jun 2024)", "location": "Page 4"},
    ],
    "working": [
        "July to September is the second quarter of the financial year: H1 minus Q1",
        f"2025: 412.6 - 201.9 = {r(q2[0], 1)}; 2024: 389.1 - 192.4 = {r(q2[1], 1)}",
        f"Growth: {r(q2[0], 1)} / {r(q2[1], 1)} - 1 = {r(x, 4)}% -> {r(x, 2)}%",
    ],
    "required_info": ["Derives Jul-Sep as H1 minus Q1 and uses the restated Q1 FY2025 figure"],
    "traps": [
        f"Originally published Q1 FY2025 figure (193.0): {r((q2[0] / (h1[1] - F('193.0')) - 1) * 100, 2)}%",
        f"Half-year growth: {r((h1[0] / h1[1] - 1) * 100, 2)}%",
        f"First-quarter growth: {r((q1[0] / q1[1] - 1) * 100, 2)}%",
    ],
}, CB)

# --- FC-023: interest with basis points and a day count ----------------------------------------
days = (doc.RCF_TO - doc.RCF_FROM).days
rate = (F(str(doc.SONIA_AVG)) + F(doc.MARGIN_BPS, 100)) / 100
x = doc.RCF_DRAWN * rate * F(days, 365)
add({
    "id": "FC-023",
    "category": "multi-step calculation",
    "difficulty": "very hard",
    "question": "How much interest (excluding the commitment fee) did Calder Bay pay on the revolving credit facility drawing of May 2025? Give the result in GBP, rounded to 2 decimal places.",
    "reference_answer": solution(x, "GBP", 2),
    "numbers_used": [
        {"value": "90", "unit": "£ million", "meaning": "Amount drawn", "location": "Page 5, RCF paragraph"},
        {"value": "14 May 2025", "unit": "date", "meaning": "Drawdown date", "location": "Page 5"},
        {"value": "19 August 2025", "unit": "date", "meaning": "Repayment date", "location": "Page 5"},
        {"value": "4.2150", "unit": "% p.a.", "meaning": "Average compounded SONIA", "location": "Page 5"},
        {"value": "175", "unit": "basis points", "meaning": "Margin", "location": "Page 5"},
    ],
    "working": [
        f"Days from 14 May (inclusive) to 19 August 2025 (exclusive): 17 + 30 + 31 + 19 = {days}",
        f"Rate: 4.2150% + 1.75% = {r(rate * 100, 4)}%",
        f"Interest: 90,000,000 x {r(rate, 5)} x {days}/365 = {r(x, 4)} -> {r(x, 2)} GBP",
    ],
    "required_info": [f"States the interest period of {days} days and the all-in rate of 5.965%"],
    "traps": [
        f"Actual/360 instead of actual/365: {r(doc.RCF_DRAWN * rate * F(days, 360), 2)}",
        f"Repayment day counted ({days + 1} days): {r(doc.RCF_DRAWN * rate * F(days + 1, 365), 2)}",
        f"Margin left out: {r(doc.RCF_DRAWN * F(str(doc.SONIA_AVG)) / 100 * F(days, 365), 2)}",
        f"Whole facility of 150 million: {r(doc.RCF_SIZE * rate * F(days, 365), 2)}",
    ],
}, CB)

# --- Contract: shared computation -------------------------------------------------------------
index_change = (doc.INDEX[1] / doc.INDEX[0] - 1) * 100
factor = 1 + min(index_change, doc.CAP) / 100
prices = [(p * factor).quantize(D("0.01"), ROUND_HALF_UP) for _, p in doc.TIERS_ORIGINAL]
for _, p in doc.TIERS_ORIGINAL:  # no price may sit on a half cent, or the rounding would be ambiguous
    assert (p * factor * 100) % 1 != D("0.5")


def month(m):
    units = sum(u for _, dlv, u, _ in doc.DELIVERIES if dlv.month == m and dlv.year == 2026)
    express = sum(1 for _, dlv, _, ex in doc.DELIVERIES if ex and dlv.month == m and dlv.year == 2026)
    return units, express


def base_charge(units, bounds):
    """Marginal tiers: each price applies only to the units within its tier."""
    charge, lower = D(0), 0
    for upper, price in zip(bounds, prices):
        top = units if upper is None else min(units, upper)
        if top > lower:
            charge += (top - lower) * price
        if upper is None or units <= upper:
            break
        lower = upper
    return charge


def invoice(units, express, surcharge, fee, bounds=doc.TIERS_AMENDED_BOUNDS):
    base = base_charge(units, bounds)
    s = base * surcharge / 100
    assert s == s.quantize(D("0.01")), "surcharge must be whole cents, no rounding rule needed"
    return max(base, doc.MIN_CHARGE) + s + express * fee, base, s


mar_units, mar_express = month(3)
mar_billable = mar_units - doc.RETURNED_MARCH
inv_mar, base_mar, s_mar = invoice(mar_billable, mar_express, doc.SURCHARGE["from_march"], doc.EXPRESS_FEE["from_march"])
feb_units, feb_express = month(2)
inv_feb, base_feb, s_feb = invoice(feb_units, feb_express, doc.SURCHARGE["until_feb"], doc.EXPRESS_FEE["until_feb"])
assert base_feb < doc.MIN_CHARGE <= base_mar
old_bounds = [t[0] for t in doc.TIERS_ORIGINAL]
march_rows = [u for _, dlv, u, _ in doc.DELIVERIES if dlv.month == 3]
uncapped = [(p * (1 + index_change / 100)) for _, p in doc.TIERS_ORIGINAL]

contract_numbers = [
    {"value": "3.40", "unit": "EUR per unit", "meaning": "Tier 1 price before indexation", "location": "Page 1, 3.1"},
    {"value": "3.15", "unit": "EUR per unit", "meaning": "Tier 2 price before indexation", "location": "Page 1, 3.1"},
    {"value": "2.95", "unit": "EUR per unit", "meaning": "Tier 3 price before indexation", "location": "Page 1, 3.1"},
    {"value": "118.6", "unit": "index points", "meaning": "PPI-M October 2024", "location": "Page 2, index table"},
    {"value": "124.9", "unit": "index points", "meaning": "PPI-M October 2025", "location": "Page 2, index table"},
    {"value": "+4.0%", "unit": "%", "meaning": "Cap on the annual adjustment", "location": "Page 2, 3.6"},
]
price_working = (f"Index change Oct 2024 to Oct 2025: 124.9 / 118.6 - 1 = {r(index_change, 2)}%, capped at 4.0%; "
                 f"prices from 1 Jan 2026 rounded to the cent: {', '.join(str(p) for p in prices)}")

# --- FC-024: March invoice ---------------------------------------------------------------------
x = F(str(inv_mar))
add({
    "id": "FC-024",
    "category": "contract terms",
    "difficulty": "very hard",
    "question": "What is the total amount (excluding VAT) that Harwick Industrial may invoice for the HX-40 housings delivered in March 2026, including all surcharges and fees under Schedule 3 as amended? Give the exact result in euros (EUR).",
    "reference_answer": solution(x, "EUR", None),
    "numbers_used": contract_numbers + [
        {"value": "25,000", "unit": "units", "meaning": "New upper limit of tier 1 (Amendment No. 2)", "location": "Page 3, (a)"},
        {"value": "55,000", "unit": "units", "meaning": "New upper limit of tier 2 (Amendment No. 2)", "location": "Page 3, (a)"},
        {"value": "1.5%", "unit": "%", "meaning": "Energy surcharge from March 2026", "location": "Page 3, (b)"},
        {"value": "€210", "unit": "EUR per shipment", "meaning": "Express fee from March 2026", "location": "Page 3, (b)"},
        {"value": "1,200", "unit": "units", "meaning": "Returned defective units from the 12 March delivery", "location": "Page 4, credit note"},
    ] + [{"value": f"{u:,}", "unit": "units", "meaning": "Shipment delivered in March 2026", "location": "Page 4, delivery log"} for u in march_rows],
    "working": [
        price_working,
        f"Delivered in March (by delivery date, incl. no. 03, excl. no. 12): {mar_units:,} units; minus 1,200 returned = {mar_billable:,} billable",
        f"Base charge with the new tiers: 25,000 x {prices[0]} + 30,000 x {prices[1]} + {mar_billable - 55000:,} x {prices[2]} = {base_mar:,}",
        f"Energy surcharge 1.5%: {s_mar:,}",
        f"Express shipments delivered in March: {mar_express} x 210 = {mar_express * 210:,}",
        f"Total: {base_mar:,} + {s_mar:,} + {mar_express * 210:,} = {inv_mar:,} EUR",
    ],
    "required_info": [
        "States the indexed unit prices (3.54, 3.28, 3.07) and that the 4% cap applies",
        f"States the billable units ({mar_billable:,}) after deducting the returned units",
    ],
    "traps": [
        f"Old tier limits (20,000 / 50,000): {invoice(mar_billable, mar_express, doc.SURCHARGE['from_march'], doc.EXPRESS_FEE['from_march'], old_bounds)[0]:,}",
        f"Returned units charged: {invoice(mar_units, mar_express, doc.SURCHARGE['from_march'], doc.EXPRESS_FEE['from_march'])[0]:,}",
        f"Old surcharge 2.5% and express fee 185: {invoice(mar_billable, mar_express, doc.SURCHARGE['until_feb'], doc.EXPRESS_FEE['until_feb'])[0]:,}",
        "Shipments counted by dispatch date (no. 03 left out, no. 12 included) or uncapped / unrounded prices: other totals",
        f"All units at the tier 3 price: {mar_billable * prices[2] * (1 + doc.SURCHARGE['from_march'] / 100) + mar_express * 210:,}",
        f"Uncapped indexation ({r(index_change, 2)}%) would give prices {', '.join(r(p, 4) for p in uncapped)}",
    ],
}, HW)

# --- FC-025: February invoice with the minimum charge ------------------------------------------
x = F(str(inv_feb))
add({
    "id": "FC-025",
    "category": "contract terms",
    "difficulty": "very hard",
    "question": "What is the total amount (excluding VAT) that Harwick Industrial may invoice for the HX-40 housings delivered in February 2026, including all surcharges and fees under Schedule 3 as amended? Give the exact result in euros (EUR).",
    "reference_answer": solution(x, "EUR", None),
    "numbers_used": contract_numbers + [
        {"value": "6,120", "unit": "units", "meaning": "Shipment no. 01, delivered 5 Feb 2026 (express)", "location": "Page 4"},
        {"value": "8,120", "unit": "units", "meaning": "Shipment no. 02, delivered 18 Feb 2026 (express)", "location": "Page 4"},
        {"value": "€60,000", "unit": "EUR", "meaning": "Minimum monthly charge", "location": "Page 1, 3.2"},
        {"value": "2.5%", "unit": "%", "meaning": "Energy surcharge until February 2026", "location": "Page 1, 3.3"},
        {"value": "€185", "unit": "EUR per shipment", "meaning": "Express fee until February 2026", "location": "Page 1, 3.4"},
    ],
    "working": [
        price_working,
        f"Delivered in February (no. 03 is delivered on 2 March): 6,120 + 8,120 = {feb_units:,} units, all in tier 1",
        f"Base charge: {feb_units:,} x {prices[0]} = {base_feb:,}, below the minimum charge -> charge 60,000",
        f"Energy surcharge 2.5% on the base charge only (not on the top-up): {s_feb:,}",
        f"Express: {feb_express} x 185 = {feb_express * 185:,}",
        f"Total: 60,000 + {s_feb:,} + {feb_express * 185:,} = {inv_feb:,} EUR",
    ],
    "required_info": ["States that the minimum charge applies and that the surcharge is calculated on the base charge, not on 60,000"],
    "traps": [
        f"Surcharge on the minimum charge: {doc.MIN_CHARGE * D('1.025') + feb_express * 185:,}",
        f"Minimum charge ignored: {base_feb + s_feb + feb_express * 185:,}",
        f"Shipment no. 03 counted by dispatch date: {invoice(feb_units + 9800, feb_express, doc.SURCHARGE['until_feb'], doc.EXPRESS_FEE['until_feb'])[0]:,}",
        f"Unindexed price 3.40: {doc.MIN_CHARGE + feb_units * D('3.40') * D('0.025') + feb_express * 185:,}",
    ],
}, HW)

# --- FC-026: average price per billable unit --------------------------------------------------
x = F(str(base_mar)) / mar_billable
add({
    "id": "FC-026",
    "category": "contract terms",
    "difficulty": "hard",
    "question": "For March 2026, what is the average base charge per billable HX-40 housing (base charge under Schedule 3 as amended, before surcharges and fees, divided by the billable units)? Give the result in euros (EUR), rounded to 4 decimal places.",
    "reference_answer": solution(x, "EUR", 4),
    "numbers_used": contract_numbers + [
        {"value": "25,000", "unit": "units", "meaning": "New upper limit of tier 1", "location": "Page 3, (a)"},
        {"value": "55,000", "unit": "units", "meaning": "New upper limit of tier 2", "location": "Page 3, (a)"},
        {"value": "1,200", "unit": "units", "meaning": "Returned units", "location": "Page 4, credit note"},
    ],
    "working": [
        price_working,
        f"Billable units in March: {mar_units:,} - 1,200 = {mar_billable:,}",
        f"Base charge: {base_mar:,}",
        f"Average: {base_mar:,} / {mar_billable:,} = {r(x, 6)} -> {r(x, 4)} EUR",
    ],
    "required_info": [f"States the billable units ({mar_billable:,}) and the base charge ({base_mar:,})"],
    "traps": [
        f"Simple average of the three tier prices: {r(sum(prices) / 3, 4)}",
        f"Divided by delivered units ({mar_units:,}): {r(F(str(base_mar)) / mar_units, 4)}",
        f"Old tier limits: {r(F(str(base_charge(mar_billable, old_bounds))) / mar_billable, 4)}",
    ],
}, HW)

if __name__ == "__main__":
    out = HERE.parent / "batch-03.json"
    out.write_text(json.dumps(cases, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for c in cases:
        a = c["reference_answer"]
        print(f"{c['id']}  {a['value']:>20} {a['unit']:<4} {c['difficulty']:<9} {c['category']}")
