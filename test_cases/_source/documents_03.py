"""Generates the three long documents for batch 03 from the data below, so every table adds up.
Run: python3 documents_03.py   (writes ../documents/*.md)

The data are fictional. All totals, subtotals and derived figures are computed here, never typed.
The batch_03.py script imports the same data to compute the reference answers.
"""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal as D
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "documents"


def k(n):
    """Integer in thousands style with separators; negative in parentheses."""
    return f"({abs(n):,})" if n < 0 else f"{n:,}"


def m1(thousands):
    """€ thousand → € million with one decimal, half up; negative in parentheses."""
    v = (D(thousands) / 1000).quantize(D("0.1"), ROUND_HALF_UP)
    return f"({abs(v):,})" if v < 0 else f"{v:,}"


def pct1(x):
    return f"{D(x).quantize(D('0.1'), ROUND_HALF_UP)}%"


# =============================================================================
# A. Norvik Components AG, Annual Report 2025 (8 pages)
# =============================================================================
NORVIK = "norvik-components-annual-report-2025.md"

# Income statement, € thousand. Index 0 = 2025, 1 = 2024 (restated).
IS = {
    "Revenue": (1487264, 1402618),
    "Cost of sales": (-1108917, -1061345),
    "Selling expenses": (-142806, -135412),
    "Administrative expenses": (-98551, -94027),
    "Other operating income": (12904, 9118),
    "Other operating expenses": (-31512, -23750),
    "Financial income": (3218, 2904),
    "Financial expenses": (-19746, -17385),
    "Income taxes": (-27501, -22334),
    "Result from discontinued operations": (-6842, -2915),
    "Non-controlling interests": (3906, 3512),
}


def _is(i):
    r = {key: v[i] for key, v in IS.items()}
    r["Gross profit"] = r["Revenue"] + r["Cost of sales"]
    r["EBIT"] = (r["Gross profit"] + r["Selling expenses"] + r["Administrative expenses"]
                 + r["Other operating income"] + r["Other operating expenses"])
    r["Earnings before taxes"] = r["EBIT"] + r["Financial income"] + r["Financial expenses"]
    r["Net income from continuing operations"] = r["Earnings before taxes"] + r["Income taxes"]
    r["Net income"] = r["Net income from continuing operations"] + r["Result from discontinued operations"]
    r["Attributable to shareholders"] = r["Net income"] - r["Non-controlling interests"]
    return r


IS25, IS24 = _is(0), _is(1)

# Segments 2025, € thousand
SEG = {
    "Drive Systems": {"revenue": 812430, "inter": -34120, "ebit": 71204},
    "Sensors": {"revenue": 498615, "inter": -21567, "ebit": 41368},
    "Aftermarket": {"revenue": 231906, "inter": 0, "ebit": 19815},
}
SENSORS_EBIT_MISPRINT = 43168  # digits swapped in the table, corrected in the erratum on page 8
RECONCILIATION_EBIT = IS25["EBIT"] - sum(s["ebit"] for s in SEG.values())
for s in SEG.values():
    s["external"] = s["revenue"] + s["inter"]
assert sum(s["external"] for s in SEG.values()) == IS25["Revenue"]

# Cumulative revenue by period, € thousand: (2025, 2024 restated)
CUM = {"Q1": (351208, 330914), "H1": (718530, 684207), "9M": (1092871, 1031526),
       "Full year": (IS25["Revenue"], IS24["Revenue"])}
Q4 = (CUM["Full year"][0] - CUM["9M"][0], CUM["Full year"][1] - CUM["9M"][1])

# Cash flow, € thousand
CF = {
    "Cash flow from operating activities": (96418, 71236),
    "Purchase of property, plant and equipment": (-84927, -91604),
    "Purchase of intangible assets": (-17350, -15880),
    "Proceeds from disposal of property, plant and equipment": (2140, 1315),
    "Principal elements of lease payments": (-17698, -12705),
}


def fcf(i):
    return (CF["Cash flow from operating activities"][i] + CF["Purchase of property, plant and equipment"][i]
            + CF["Purchase of intangible assets"][i] + CF["Principal elements of lease payments"][i])


FCF = (fcf(0), fcf(1))
CAPITAL_EMPLOYED = {2025: 1064830, 2024: 998412, 2023: 942960}
ROCE = (D(IS25["EBIT"]) / ((D(CAPITAL_EMPLOYED[2025]) + CAPITAL_EMPLOYED[2024]) / 2) * 100,
        D(IS24["EBIT"]) / ((D(CAPITAL_EMPLOYED[2024]) + CAPITAL_EMPLOYED[2023]) / 2) * 100)

SHARES_ISSUED = 48600000
SHARES_ISSUED_PRIOR = 49400000
TREASURY_YEAR_END = 1250000
TREASURY_REPORT_DATE = 1410000
WEIGHTED_SHARES = 47812400
DIVIDEND = D("1.15")
DIVIDEND_PRIOR = D("0.98")
FIVE_YEAR = {2021: "1,126.4", 2022: "1,158.2", 2023: "1,321.8", 2024: m1(IS24["Revenue"]), 2025: m1(IS25["Revenue"])}
EMPLOYEES = (6214, 5987)
ORIGINAL_2024_REVENUE = 1511042


def norvik():
    ebit_margin = [D(r["EBIT"]) / r["Revenue"] * 100 for r in (IS25, IS24)]
    order = ["Revenue", "Cost of sales", "Gross profit", "Selling expenses", "Administrative expenses",
             "Other operating income", "Other operating expenses", "EBIT", "Financial income",
             "Financial expenses", "Earnings before taxes", "Income taxes",
             "Net income from continuing operations", "Result from discontinued operations", "Net income",
             "Non-controlling interests", "Attributable to shareholders"]
    bold = {"Gross profit", "EBIT", "Earnings before taxes", "Net income"}
    is_rows = []
    for key in order:
        a, b = IS25[key], IS24[key]
        label = f"**{key}**" if key in bold else key
        if key == "Non-controlling interests":
            label = "thereof attributable to non-controlling interests"
        if key == "Attributable to shareholders":
            label = "thereof attributable to shareholders of Norvik Components AG"
        is_rows.append(f"| {label} | {k(a)} | {k(b)} |")

    seg_names = list(SEG)
    seg_head = "| € thousand | " + " | ".join(seg_names) + " | Reconciliation | Group |"
    seg_rows = [
        "| Segment revenue | " + " | ".join(k(SEG[n]["revenue"]) for n in seg_names)
        + f" | – | – |",
        "| Inter-segment revenue | " + " | ".join(k(SEG[n]["inter"]) if SEG[n]["inter"] else "–" for n in seg_names)
        + " | – | – |",
        "| External revenue | " + " | ".join(k(SEG[n]["external"]) for n in seg_names)
        + f" | – | {k(IS25['Revenue'])} |",
        "| Segment EBIT | " + " | ".join(
            k(SENSORS_EBIT_MISPRINT if n == "Sensors" else SEG[n]["ebit"]) for n in seg_names)
        + f" | {k(RECONCILIATION_EBIT)} | {k(IS25['EBIT'])} |",
    ]

    cf_rows = [f"| {key} | {k(v[0])} | {k(v[1])} |" for key, v in CF.items()]

    text = f"""# Norvik Components AG
## Annual Report 2025 (extract)

*Norvik Components AG, Ulmenstadt. Financial year = calendar year. Unless stated otherwise, figures for 2024 are restated for the discontinued Hydraulics business (see Note 9).*

---

### Page 1 — Key Figures

*€ million, rounded. Percentages calculated from rounded figures may differ.*

| | 2025 | 2024 |
|---|---:|---:|
| Revenue | {m1(IS25['Revenue'])} | {m1(IS24['Revenue'])} |
| EBIT | {m1(IS25['EBIT'])} | {m1(IS24['EBIT'])} |
| EBIT margin | {pct1(ebit_margin[0])} | {pct1(ebit_margin[1])} |
| Net income | {m1(IS25['Net income'])} | {m1(IS24['Net income'])} |
| Free cash flow | {m1(FCF[0])} | {m1(FCF[1])} |
| Return on capital employed (ROCE) | {pct1(ROCE[0])} | {pct1(ROCE[1])} |
| Dividend per share (€) | {DIVIDEND}¹ | {DIVIDEND_PRIOR} |
| Employees at 31 December | {EMPLOYEES[0]:,} | {EMPLOYEES[1]:,} |

¹ Proposal to the Annual General Meeting on 7 May 2026.

**Letter from the Executive Board (excerpt).** "2025 was a year of focus. After selling our Hydraulics business, we grew revenue from continuing operations by around 6% to almost €1.5 billion and lifted our EBIT margin by roughly one percentage point to 8%. Free cash flow remained negative because of our capacity expansion in Sensors, but improved by about €25 million. We propose to raise the dividend to €1.15 per share."

---

### Page 2 — Consolidated Income Statement

*€ thousand. Expenses and losses are shown in brackets.*

| | 2025 | 2024 (restated) |
|---|---:|---:|
{chr(10).join(is_rows)}

---

### Page 3 — Segment Reporting 2025

*€ thousand. Segment EBIT is reported before the reconciliation for central functions and consolidation. Inter-segment transactions are priced at arm's length.*

{seg_head}
|---|---:|---:|---:|---:|---:|
{chr(10).join(seg_rows)}

Drive Systems supplies electric drive units to machinery manufacturers. Sensors develops and produces position and pressure sensors; a small part of its output (about 4%) is sold to the Drive Systems segment. Aftermarket comprises spare parts and service.

---

### Page 4 — Revenue by Reporting Period

*€ thousand, cumulative from 1 January (each column includes all earlier quarters of the year). 2024 restated.*

| | Q1 | H1 | 9M | Full year |
|---|---:|---:|---:|---:|
| 2025 | {k(CUM['Q1'][0])} | {k(CUM['H1'][0])} | {k(CUM['9M'][0])} | {k(CUM['Full year'][0])} |
| 2024 | {k(CUM['Q1'][1])} | {k(CUM['H1'][1])} | {k(CUM['9M'][1])} | {k(CUM['Full year'][1])} |

Order intake in the fourth quarter was supported by two large framework agreements in Drive Systems. The order backlog at 31 December 2025 amounted to €612.8 million (31 December 2024: €574.1 million).

---

### Page 5 — Cash Flow and Capital Employed

**Selected cash flow items** (€ thousand)

| | 2025 | 2024 (restated) |
|---|---:|---:|
{chr(10).join(cf_rows)}

*Definition: Free cash flow = cash flow from operating activities less purchase of property, plant and equipment, less purchase of intangible assets, less principal elements of lease payments. Proceeds from disposals are not included.*

**Capital employed** (€ thousand, at 31 December)

| 2025 | 2024 | 2023 |
|---:|---:|---:|
| {k(CAPITAL_EMPLOYED[2025])} | {k(CAPITAL_EMPLOYED[2024])} | {k(CAPITAL_EMPLOYED[2023])} |

*Definition: ROCE = EBIT divided by average capital employed, where average capital employed is the mean of the opening and closing balance of the year.*

---

### Page 6 — The Norvik Share

At 31 December 2025 the share capital was divided into {SHARES_ISSUED:,} no-par value shares (31 December 2024: {SHARES_ISSUED_PRIOR:,}). In September 2025, {SHARES_ISSUED_PRIOR - SHARES_ISSUED:,} treasury shares were cancelled.

The company held {TREASURY_YEAR_END:,} treasury shares at 31 December 2025. Under the share buyback programme, which continues in 2026, the company bought back further shares after the reporting date; at the date of this report (12 March 2026) it held {TREASURY_REPORT_DATE:,} treasury shares. The weighted average number of shares outstanding in 2025 was {WEIGHTED_SHARES:,}.

**Dividend proposal.** The Executive Board and the Supervisory Board propose to pay a dividend of €{DIVIDEND} per share entitled to dividend for the financial year 2025 (2024: €{DIVIDEND_PRIOR}). Treasury shares are not entitled to dividend. The total amount distributed depends on the number of shares entitled to dividend on the day of the Annual General Meeting; for the proposal, the company uses the number of shares entitled to dividend at the date of this report.

---

### Page 7 — Five-Year Summary

*€ million. All years restated to continuing operations.*

| | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|
| Revenue | {FIVE_YEAR[2021]} | {FIVE_YEAR[2022]} | {FIVE_YEAR[2023]} | {FIVE_YEAR[2024]} | {FIVE_YEAR[2025]} |
| Employees at 31 December | 5,102 | 5,388 | 5,741 | {EMPLOYEES[1]:,} | {EMPLOYEES[0]:,} |

---

### Page 8 — Selected Notes

**Note 9 — Discontinued operations.** On 30 June 2025 Norvik sold its Hydraulics business. Its results are shown in a single line, "Result from discontinued operations". The 2024 figures were restated accordingly. As originally reported, 2024 revenue was €{k(ORIGINAL_2024_REVENUE)} thousand.

**Note 12 — Events after the reporting date.** On 24 February 2026 Norvik signed an agreement to acquire 100% of a sensor start-up for a purchase price of €38.5 million. The transaction is expected to close in the second quarter of 2026.

**Erratum.** In the segment table on page 3, the 2025 Segment EBIT of the Sensors segment was misprinted. The correct figure is €{k(SEG['Sensors']['ebit'])} thousand. All other figures, including the Group total, are correct.
"""
    return text


# =============================================================================
# B. Calder Bay Holdings plc, Interim Results H1 FY2026 (5 pages)
# =============================================================================
CALDER = "calder-bay-interim-results-h1-fy2026.md"

US_REVENUE_USD_K = (213647, 199032)      # H1 FY2026, H1 FY2025, $ thousand
FX_AVG = (D("1.2984"), D("1.2650"))      # USD per GBP, average rate of the half year
FX_CLOSING = (D("1.3412"), D("1.2921"))  # USD per GBP, closing rate 30 Sep 2025, 30 Sep 2024
UK_REVENUE_GBP_M = (D("248.1"), D("231.8"))
Q1_REVENUE_GBP_M = (D("201.9"), D("192.4"))
Q1_FY25_ORIGINAL = D("193.0")
RCF_DRAWN = 90000000
RCF_FROM, RCF_TO = date(2025, 5, 14), date(2025, 8, 19)
SONIA_AVG = D("4.2150")
MARGIN_BPS = 175
COMMITMENT_FEE = D("0.6125")
RCF_SIZE = 150000000


def us_gbp_m(i):
    return (D(US_REVENUE_USD_K[i]) / FX_AVG[i] / 1000).quantize(D("0.1"), ROUND_HALF_UP)


GROUP_REVENUE_GBP_M = (UK_REVENUE_GBP_M[0] + us_gbp_m(0), UK_REVENUE_GBP_M[1] + us_gbp_m(1))


def calder():
    g = GROUP_REVENUE_GBP_M
    growth = (g[0] / g[1] - 1) * 100
    days = (RCF_TO - RCF_FROM).days
    return f"""# Calder Bay Holdings plc
## Interim Results for the Six Months Ended 30 September 2025 (H1 FY2026)

*Calder Bay's financial year runs from 1 April to 31 March. "H1 FY2026" is the six months from 1 April to 30 September 2025; "H1 FY2025" is the same period a year earlier. Figures in £ million unless stated otherwise; totals may not add due to rounding.*

---

### Page 1 — Highlights

| | H1 FY2026 | H1 FY2025 | Change |
|---|---:|---:|---:|
| Group revenue | {g[0]} | {g[1]} | +{growth.quantize(D('0.1'), ROUND_HALF_UP)}% |
| Underlying operating profit | 38.6 | 35.2 | +9.7% |
| Statutory operating profit | 31.9 | 33.8 | (5.6)% |
| Interim dividend per share (pence) | 4.6 | 4.3 | +7.0% |

"A solid first half. Our North American business grew strongly in local currency, although the weaker US dollar held back reported growth. Trading in the second quarter was noticeably stronger than in the first." — Chief Executive

---

### Page 2 — Divisional Review

| £ million | H1 FY2026 | H1 FY2025 |
|---|---:|---:|
| UK & Ireland | {UK_REVENUE_GBP_M[0]} | {UK_REVENUE_GBP_M[1]} |
| North America | {us_gbp_m(0)} | {us_gbp_m(1)} |
| **Group revenue** | **{g[0]}** | **{g[1]}** |

**North America.** The division reports in US dollars. Revenue was ${US_REVENUE_USD_K[0]:,} thousand in H1 FY2026 (H1 FY2025: ${US_REVENUE_USD_K[1]:,} thousand). It is translated into sterling at the average exchange rate of each half year (see page 3).

*Constant-currency growth translates the revenue of both periods at the prior period's average exchange rate, so that only changes in local-currency trading are shown.*

---

### Page 3 — Exchange Rates

*US dollars per pound sterling.*

| | H1 FY2026 | H1 FY2025 |
|---|---:|---:|
| Average rate for the half year | {FX_AVG[0]} | {FX_AVG[1]} |
| Closing rate at 30 September | {FX_CLOSING[0]} | {FX_CLOSING[1]} |

Income statement items are translated at average rates; balance sheet items at closing rates.

---

### Page 4 — Quarterly Trading

Group revenue for the first quarter of FY2026 (1 April to 30 June 2025), published in our trading update of 24 July 2025, was £{Q1_REVENUE_GBP_M[0]} million. The comparable figure for the first quarter of FY2025 is £{Q1_REVENUE_GBP_M[1]} million; it was originally published as £{Q1_FY25_ORIGINAL} million and has been restated for the reclassification of freight recharges, consistent with the half-year figures on page 1. No separate figures are published for the second quarter.

---

### Page 5 — Financing

**Revolving credit facility.** The group has a £{RCF_SIZE // 10**6} million revolving credit facility (RCF). On {RCF_FROM.day} May 2025 the group drew £{RCF_DRAWN // 10**6} million under the RCF to fund working capital; the drawing was repaid in full on {RCF_TO.day} August 2025. Interest on drawings is charged at compounded SONIA plus a margin of {MARGIN_BPS} basis points. Compounded SONIA over the drawing period averaged {SONIA_AVG}% per annum. Interest accrues from and including the drawdown date to but excluding the repayment date, on an actual/365 day-count basis. A commitment fee of {COMMITMENT_FEE}% per annum is payable on the undrawn part of the facility.

**Term loan.** The €60 million term loan from 2023 carries a fixed rate of 3.9% and matures in March 2028.

Net debt at 30 September 2025 was £84.3 million (31 March 2025: £61.7 million).
"""


# =============================================================================
# C. Supply agreement with pricing schedule and amendment (4 pages)
# =============================================================================
CONTRACT = "harwick-supply-agreement-schedule-3.md"

TIERS_ORIGINAL = [(20000, D("3.40")), (50000, D("3.15")), (None, D("2.95"))]  # upper bound of tier, price
TIERS_AMENDED_BOUNDS = [25000, 55000, None]
INDEX = (D("118.6"), D("124.9"))  # October 2024, October 2025
CAP = D("4.0")
MIN_CHARGE = D("60000")
SURCHARGE = {"until_feb": D("2.5"), "from_march": D("1.5")}
EXPRESS_FEE = {"until_feb": D("185"), "from_march": D("210")}

# Delivery log: (dispatch date, delivery date, units, express?)
DELIVERIES = [
    (date(2026, 2, 3), date(2026, 2, 5), 6120, True),
    (date(2026, 2, 16), date(2026, 2, 18), 8120, True),
    (date(2026, 2, 27), date(2026, 3, 2), 9800, False),
    (date(2026, 3, 5), date(2026, 3, 6), 11250, True),
    (date(2026, 3, 11), date(2026, 3, 12), 10400, True),
    (date(2026, 3, 16), date(2026, 3, 17), 4350, True),
    (date(2026, 3, 18), date(2026, 3, 20), 8900, False),
    (date(2026, 3, 23), date(2026, 3, 24), 3100, True),
    (date(2026, 3, 25), date(2026, 3, 26), 7600, True),
    (date(2026, 3, 27), date(2026, 3, 30), 5200, True),
    (date(2026, 3, 30), date(2026, 3, 31), 2800, False),
    (date(2026, 3, 31), date(2026, 4, 1), 8600, True),
]
RETURNED_MARCH = 1200  # defective units from the delivery of 12 March, credited


def contract():
    log = "\n".join(
        f"| {i:02d} | {disp.day} {disp:%b} {disp.year} | {dlv.day} {dlv:%b} {dlv.year} | {u:,} | {'yes' if ex else 'no'} |"
        for i, (disp, dlv, u, ex) in enumerate(DELIVERIES, 1)
    )
    return f"""# Master Supply Agreement between Harwick Industrial GmbH ("Supplier") and Lindqvist Robotics AB ("Customer")
## Schedule 3 — Prices, as amended by Amendment No. 2

*Consolidated working copy prepared by the Customer's procurement department. All amounts in euros (EUR), excluding VAT.*

---

### Page 1 — Schedule 3: Unit Prices (original version, valid from 1 January 2025)

**3.1 Tiered unit prices.** Housings of type HX-40 are charged per unit according to the number of units delivered in a calendar month. Each price applies only to the units within its tier (the first tier price is charged for units 1 to 20,000 of the month, the second for units 20,001 to 50,000, and so on):

| Tier | Units per calendar month | Unit price |
|---|---|---:|
| 1 | 1 – 20,000 | €{TIERS_ORIGINAL[0][1]} |
| 2 | 20,001 – 50,000 | €{TIERS_ORIGINAL[1][1]} |
| 3 | above 50,000 | €{TIERS_ORIGINAL[2][1]} |

The amount resulting from the tiered unit prices is the "base charge".

**3.2 Minimum monthly charge.** If the base charge for a calendar month is below €{MIN_CHARGE:,}, the Supplier charges €{MIN_CHARGE:,} instead of the base charge (minimum charge).

**3.3 Energy surcharge.** An energy surcharge of {SURCHARGE['until_feb']}% is charged on the base charge. The surcharge is calculated on the base charge only; a top-up to the minimum charge under 3.2 is not subject to the surcharge.

**3.4 Express deliveries.** For each shipment delivered by express service, a flat fee of €{EXPRESS_FEE['until_feb']} is charged. Express fees are not subject to the energy surcharge.

**3.5 Counting units.** Units are allocated to the calendar month in which they are delivered to the Customer (delivery date), not the month of dispatch. Units returned as defective and credited by the Supplier are not billable; they are deducted from the delivered units of the month in which they were delivered, before the tiers are applied, regardless of when the credit note is issued.

---

### Page 2 — Schedule 3: Annual Price Adjustment

**3.6 Indexation.** On 1 January of each year, the unit prices in 3.1 are adjusted by the percentage change of the Producer Price Index for metal products (PPI-M) between October of the year before last and October of the previous year. The adjustment is capped at +{CAP}% per year; a decrease of the index does not reduce the prices. Adjusted unit prices are rounded to the nearest cent. The minimum charge, the energy surcharge and the express fee are not indexed.

**Index values (PPI-M, 2021 = 100)**

| October 2023 | October 2024 | October 2025 |
|---:|---:|---:|
| 112.4 | {INDEX[0]} | {INDEX[1]} |

For 2025 the prices were not adjusted, because both parties agreed to keep the introductory prices for the first contract year.

---

### Page 3 — Amendment No. 2 (signed 20 January 2026)

The parties agree to amend Schedule 3 as follows:

**(a)** With effect for deliveries from 1 February 2026, the tier limits in 3.1 are changed. Tier 1 covers units 1 to 25,000 of a calendar month, tier 2 covers units 25,001 to 55,000, and tier 3 covers all units above 55,000. The unit prices of the tiers remain as adjusted under 3.6.

**(b)** With effect for deliveries from 1 March 2026, the energy surcharge in 3.3 is reduced to {SURCHARGE['from_march']}%, and the express fee in 3.4 is increased to €{EXPRESS_FEE['from_march']} per shipment.

**(c)** All other provisions of Schedule 3 remain unchanged.

---

### Page 4 — Delivery Log, February to April 2026

| No. | Dispatched | Delivered | Units | Express |
|---|---|---|---:|---|
{log}

**Credit note CN-2026-0412 (issued 2 April 2026).** {RETURNED_MARCH:,} units from shipment no. 05 (delivered 12 March 2026) were returned as defective and are credited in full.
"""


def write_all():
    for name, text in ((NORVIK, norvik()), (CALDER, calder()), (CONTRACT, contract())):
        (OUT / name).write_text(text, encoding="utf-8")
        print("written", name)


if __name__ == "__main__":
    write_all()
