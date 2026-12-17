# Test cases

- `batch-01.json`: first batch, 6 test cases (FC-001 to FC-006)
- `batch-02.json`: second batch, 5 test cases (FC-007 to FC-011), focus on very large numbers
- `batch-03.json`: third batch, 15 hard test cases (FC-012 to FC-026) on three long documents, see below
- `documents/`: the documents the model receives (English, fictional companies)
- `_source/batch_NN.py`: generates batch-NN.json and computes the reference answers exactly (`python3 batch_01.py`), helpers in `_source/common.py`
- `_source/documents_03.py`: generates the three documents of batch 03 from data, so every table adds up
- `_source/verify_batch_03.py`: independent check of batch 03 (reads the numbers back from the documents and recomputes every answer by a second route)

| id | Category | Difficulty | Answer | Main trap |
|---|---|---|---|---|
| FC-001 | percentages | easy | 7.29 % | restated vs. original prior-year revenue |
| FC-002 | mixed units | medium | 130,522.25 GBP | £ million → GBP |
| FC-003 | mixed units | medium | 34.17 % | £ thousand vs. £ million |
| FC-004 | very large numbers | medium | 32,334,339.375 GBP | pence → GBP, the 11.25p total appears nowhere |
| FC-005 | percentages | easy | 5.57 % | provisional price 5.25 |
| FC-006 | multi-step calculation | hard | 1,345,925.40 EUR | rebate only above the threshold, packs of 1,000 |
| FC-007 | very large numbers | hard | 3,616,565,400 EUR | TWh → MWh, total revenue as a distraction |
| FC-008 | very large numbers | medium | 26,961,464,480.20 EUR | price from the wrong date |
| FC-009 | very large numbers | hard | 53,281,250 EUR | semi-annual coupon, a second bond |
| FC-010 | very large numbers | hard | 500.64 EUR | rounded customer count from the CEO quote |
| FC-011 | mixed units | medium | 887,000,000 EUR | bn vs. million in one table |

## Batch 03: hard cases

Batches 01 and 02 turned out to be too easy: Claude Haiku 5.5 and Claude Opus 5.5 both answered all 11 cases correctly. Batch 03 is built around the failure modes that published evaluations of LLMs on financial documents report most often:

- **Long documents.** The model gets the whole document (4 to 8 pages), not the page with the answer. Moving from short excerpts to full reports makes the same questions much harder, even for the strongest systems ([DocFinQA](https://arxiv.org/abs/2401.06915), [FinLongDocQA](https://arxiv.org/abs/2604.03664)).
- **Three or more calculation steps**, often across several tables. Accuracy drops as the number of steps grows and when several metrics are combined ([FinQA](https://arxiv.org/abs/2109.00122), [FinMaster](https://arxiv.org/abs/2505.13533)).
- **Signs and scales**: values in brackets, € thousand next to € million, basis points. Sign errors, decimal misplacement and scale errors are typical error classes ([Daloopa benchmark](https://daloopa.com/blog/ai/open-source-benchmark-to-measure-llm-accuracy-in-financial-retrieval), [FinVerBench](https://arxiv.org/abs/2605.29586)).
- **Plausible wrong numbers next to the right ones**: rounded key figures, CEO quotes, a misprint corrected only in an erratum, originally published figures. Answers that look reasonable but use the wrong figure are a main finding of [FinanceBench](https://arxiv.org/abs/2311.11944).
- **Periods and definitions**: cumulative year-to-date tables, a financial year starting in April, contract rules (capped indexation, marginal tiers, minimum charge, amendments with different effective dates).

| id | Document | Category | Difficulty | Answer | Main trap |
|---|---|---|---|---|---|
| FC-012 | Norvik | percentages | hard | 1.03 pp | rounded margins in the key figures (8.0% - 6.9%) |
| FC-013 | Norvik | periods | hard | 6.28 % | cumulative table: Q4 = full year - 9M |
| FC-014 | Norvik | signs | hard | 25,396,000 EUR | negative values in brackets, rounded key figures, definition excludes disposals |
| FC-015 | Norvik | corrections | very hard | 8.30 % | erratum on the last page corrects the segment table |
| FC-016 | Norvik | very large numbers | hard | 54,268,500 EUR | treasury shares at the report date, not at year end |
| FC-017 | Norvik | multi-step calculation | hard | 11.48 % | average capital employed, rounded key figure |
| FC-018 | Norvik | percentages | hard | 7.20 % | four growth periods, not five |
| FC-019 | Norvik | mixed units | medium | 32.08 % | external revenue, not segment revenue |
| FC-020 | Calder Bay | currencies | hard | 164,546,364.76 GBP | rate in USD per GBP (divide), average not closing rate |
| FC-021 | Calder Bay | currencies | very hard | 7.34 % | constant currency = growth in local currency |
| FC-022 | Calder Bay | periods | very hard | 7.12 % | financial year starts in April, restated Q1 comparative |
| FC-023 | Calder Bay | multi-step calculation | very hard | 1,426,697.26 GBP | basis points, actual/365, interest period end exclusive |
| FC-024 | Supply contract | contract terms | very hard | 213,399.06 EUR | capped indexation, rounded prices, amended tiers, delivery date, returns, new fees |
| FC-025 | Supply contract | contract terms | very hard | 61,630.24 EUR | minimum charge, surcharge only on the base charge |
| FC-026 | Supply contract | contract terms | hard | 3.3602 EUR | weighted average, not the mean of the tier prices |

**How the reference answers are protected against mistakes:** `documents_03.py` writes the documents from data, so all totals are computed. `batch_03.py` computes every reference answer, every working step and every trap value from the same data. `verify_batch_03.py` does not use that data: it reads the numbers back from the Markdown the model sees, recomputes each answer by a different route, checks that the tables add up, that no rounded answer sits near a rounding boundary and that no trap gives the reference answer. Rebuild with:

```
cd test_cases/_source
python3 documents_03.py && python3 batch_03.py && python3 verify_batch_03.py
```
