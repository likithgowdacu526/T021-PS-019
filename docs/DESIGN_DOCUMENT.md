# PS-019: Gold Loan Engine with LTV Monitoring, Purity Valuation and Auction
## Comprehensive System Design Document

**Team ID:** T021  
**Problem Statement:** PS-019  
**Team Members:**
- **Likith Gowda C U** (USN: `1AT24CD042`) — Financial Logic, Interest Modeling & Business Rules
- **Likith Varna S** (USN: `1AT24CD043`) — Systems Architecture, Surveillance Engine & Testing

**Organization:** 10 SECONDS  
**Domain:** Banking and Financial Services (BFSI)  
**Technology Stack:** Python 3.10+, `decimal`, `pytest`  
**Evaluation Repository:** [https://github.com/likithgowdacu526/T021-PS-019](https://github.com/likithgowdacu526/T021-PS-019)  

---

## 1. Executive Summary & Business Objectives

In Indian retail banking and NBFC operations, gold loans represent credit facilities secured by liquid physical collateral. Because gold spot prices fluctuate daily while loan interest accrues continuously, lenders face collateral risk.

The **Gold Loan Engine (T021-PS-019)** is a backend-only simulation engine designed to automate the full lifecycle of gold-backed loans under RBI regulatory guidelines:
1. **Purity Valuation & Collateral Ingestion:** Precision weighing, stone deductions, karat purity factors, and rolling 30-day benchmark averaging.
2. **Loan Sanctioning:** Scheme assignment (`BULLET_6M`, `BULLET_12M`, `MONTHLY_12M`), risk-banded interest determination, statutory charges, and borrower credit caps.
3. **Interest Accrual & Billing:** Actual/365 simple interest computation, monthly cycle billing, bullet maturity post-accrual, and overdue interest penalties.
4. **Repayment Appropriation:** Strict statutory 4-tier waterfall priority allocation.
5. **Daily LTV Surveillance:** Multi-day volatility monitoring on business days only, 3-consecutive-day breach thresholding, and 7-day cure periods.
6. **Statutory Auctions & Liquidation:** Reserve pricing, recovery expense deductions, debt liquidation, and exact surplus refund or deficit recovery tracking.

---

## 2. Architectural Design & Component Diagram

The engine employs a modular, event-driven architecture adhering to the **Single Responsibility Principle (SRP)** and the **Facade Pattern**.

```
+---------------------------------------------------------------------------------------+
|                                    DATA INGESTION                                     |
|  [data_loader.py] reads CSVs -> [validation.py] validates schemas & business constraints |
+-------------------------------------------+-------------------------------------------+
                                            |
                                            v
+---------------------------------------------------------------------------------------+
|                              CORE ENGINE FACADE ORCHESTRATION                         |
|                                [command_processor.py]                                 |
|                                           |                                           |
|   +-------------------+-------------------+-------------------+-------------------+   |
|   |                   |                   |                   |                   |   |
|   v                   v                   v                   v                   v   |
| [gold_valuation]   [loan_sanction]     [interest]          [ltv_monitor]       [auction] |
| - Net weight       - 75% LTV cap       - Actual/365        - Business days     - Expenses|
| - Karat factors    - Fee + GST         - Penal interest    - 3-day breach      - Dues    |
| - 30-day average   - 50L limit         - Repayment order   - 7-day cure        - Surplus |
|                                                                                       |
|                      [top_up]                     [part_release]                      |
|                      - LTV <= 60%                 - Post LTV <= 75%                   |
|                      - Result <= 70%              - Selective release                 |
+-------------------------------------------+-------------------------------------------+
                                            |
                                            v
+---------------------------------------------------------------------------------------+
|                                  REPORT GENERATION                                    |
|  [report_generator.py] outputs: pledge_cards, daily_ltv, statements, auction_settlements|
+---------------------------------------------------------------------------------------+
```

---

## 3. Financial & Mathematical Formulations

### 3.1 Purity Valuation & Weight Formulas
1. **Net Gold Weight:** Deducts non-gold stones, enamel, and a standard 2% allowance for soldering alloys:
   $$\text{Net Weight (g)} = (\text{Gross Weight} - \text{Stone Weight}) \times 0.98 \quad (\text{rounded to } 3\text{ dp})$$
2. **Fine Gold Weight (24K Equivalent):** Converts net weight to 24-karat equivalent based on tested purity:
   $$\text{Fine Weight (g)} = \text{Net Weight} \times \text{Purity Factor}$$
   $$\text{Factors: } 22\text{K} = 1.000, \quad 20\text{K} = 0.909, \quad 18\text{K} = 0.818, \quad < 18\text{K} \text{ (Rejected)}$$
3. **30-Day Rolling Benchmark Average Gold Price:**
   $$\text{Average Price} = \frac{1}{N} \sum_{i=0}^{N-1} \text{Price}(D - i) \quad \text{where } N = \min(30, \text{days available})$$
4. **Collateral Valuation:**
   $$\text{Valuation} = \text{Fine Weight (g)} \times \text{Average Price (Rs/g)}$$

---

### 3.2 Sanctioning, Fees & Statutory Levies
* **Maximum Loan Eligibility:**
  $$\text{Eligible Principal} = \lfloor \text{Valuation} \times 0.75 \rfloor$$
* **Customer Exposure Cap:** Maximum Rs. 50,00,000 across all active loans for a single borrower.
* **Minimum Loan Amount:** Rs. 10,000.00.
* **Interest Rate Bands:**
  * $\text{LTV} \le 50.00\% \implies 12.00\%$ p.a.
  * $50.00\% < \text{LTV} \le 65.00\% \implies 15.00\%$ p.a.
  * $65.00\% < \text{LTV} \le 75.00\% \implies 18.00\%$ p.a.
  * *Scheme Loading:* `BULLET_12M` carries an additional $+1.00\%$ risk premium.
* **Statutory Charges & GST:**
  $$\text{Processing Fee} = \max(\text{Principal} \times 0.005, \text{Rs. } 100.00)$$
  $$\text{Valuation Charge} = \text{Rs. } 50.00 \times \text{Number of Packets}$$
  $$\text{GST} = (\text{Processing Fee} + \text{Valuation Charge}) \times 0.18$$

---

### 3.3 Interest Accrual & Day-Count Convention
Interest accrues strictly on an **Actual/365** day-count basis:
$$\text{Accrued Simple Interest} = \frac{\text{Principal} \times \text{Rate} \times \text{Elapsed Days}}{365 \times 100}$$

* **Late Interest Penalties:**
  * For `MONTHLY_12M`: 2% p.a. penal interest charged on overdue monthly billed interest if unpaid past cycle due date.
  * For `BULLET_6M` / `BULLET_12M`: 2% p.a. penal interest charged on overdue maturity interest if unpaid past maturity date.

---

### 3.4 Repayment Appropriation Waterfall (BR-07)
Every borrower payment is appropriated strictly in the following priority order:
$$\text{1. Overdue Penal Interest} \longrightarrow \text{2. Accrued Regular Interest} \longrightarrow \text{3. Administrative Charges} \longrightarrow \text{4. Principal Reduction}$$

---

### 3.5 Daily LTV Surveillance & Margin Management
$$\text{Current LTV (\%)} = \frac{\text{Principal} + \text{Accrued Interest}}{\text{Fine Weight} \times \text{Spot Gold Price}} \times 100 \quad (\text{rounded to } 2\text{ dp})$$
* **Calendar Rule:** LTV surveillance executes strictly on **business days** (Monday–Friday, excluding holidays in `holidays.csv`).
* **Margin Call Trigger:** Raised at the close of the **3rd consecutive business day** where $\text{LTV} > 75.00\%$. Weekends and holidays do not reset the streak counter.
* **Cure Period:** The borrower has **7 calendar days** to cure by cash payment or pledging additional gold (`ADD_GOLD`). If Day 7 falls on a holiday or weekend, the deadline extends to the next business day.

---

### 3.6 Top-Up & Part-Release Operations
* **Top-Up Eligibility (EC-03):** Permitted only if current $\text{LTV} \le 60.00\%$. The top-up brings resulting LTV to exactly $70.00\%$ disbursed as a distinct line (`GL-xxxx-TU-1`).
* **Part-Release Collateral Adequacy (EC-07):** Evaluates requested items sequentially. If releasing an ornament maintains post-release $\text{LTV} \le 75.00\%$, the ornament is released with an administrative fee of Rs. 100 + 18% GST (Rs. 118 total).

---

### 3.7 Public Auction Resolution Waterfall (EC-06)
1. **Auction Trigger:** Loans overdue $\ge 90$ calendar days past maturity.
2. **Reserve Price:** $85.00\%$ of collateral market value on auction date.
3. **Statutory Recovery Expense Deduction:**
   $$\text{Expenses} = \text{Rs. } 500.00 + (\text{Sale Proceeds} \times 0.01)$$
4. **Liquidation Priority Waterfall:**
   $$\text{Net Proceeds} \longrightarrow \text{Penal Interest} \longrightarrow \text{Regular Interest} \longrightarrow \text{Charges} \longrightarrow \text{Principal}$$
5. **Surplus Refund:** Any remaining funds after full debt liquidation must be refunded to the borrower within 30 days under status `SURPLUS_REFUND_DUE`.

---

## 4. State Machine & Loan Lifecycle

```
       [SANCTION]
           |
           v
       (ACTIVE) <------------------------+
        |     |                          |
        |     +---> [LTV > 75% 3 days]   | (Payment / Add Gold)
        |     |           |              |
        |     |           v              |
        |     |     (MARGIN_CALL) -------+
        |     |           |
        |     |           | (Uncured at Day 7)
        |     v           v
        +--> (OVERDUE past Maturity)
                 |
                 +---> [Maturity + 90 days]
                 |            |
                 |            v
                 |        (AUCTION)
                 |            |
                 |            +---> Surplus > 0  ===> [SURPLUS_REFUND_DUE]
                 |            +---> Deficit > 0  ===> [CLOSED_DEFICIT]
                 v
           [Full Payment] ===> [CLOSED]
```

---

## 5. Verification & Testing Strategy

The engine is accompanied by an automated test suite implemented in `pytest` comprising **72 tests** across 10 test modules:

1. `test_valuation.py` (6 tests): Net weight, fine weight karat conversions, short history rolling averages.
2. `test_sanction.py` (8 tests): Eligibility, LTV ceiling, processing fees, GST, interest bands.
3. `test_fees.py` (5 tests): Minimum fee thresholds, multi-packet fee scaling.
4. `test_interest.py` (8 tests): Actual/365 calculation, monthly cycle billing, bullet accruals, late penal interest.
5. `test_payments.py` (7 tests): Priority appropriation waterfall, partial/full settlements.
6. `test_ltv.py` (9 tests): Business day filtering, holiday invariance, 3-day breach streaks, 7-day cure window.
7. `test_top_up.py` (5 tests): Boundary conditions ($\le 60\%$), $70\%$ cap, sub-loan creation.
8. `test_part_release.py` (4 tests): Sequential item testing, collateral adequacy, fee assessments.
9. `test_auction.py` (8 tests): Reserve pricing, expenses deduction, waterfall recovery, refund deadlines.
10. `test_edge_cases.py` (12 tests): EC-01 through EC-08, extra traps, and end-to-end report generation.

---

## 6. Regulatory Compliance & Output Specification

All generated evaluation reports match the binding specifications in `data/README.md`:
* **`pledge_cards.csv` (12 rows):** Complete itemization, fine weights to 3dp, valuations and fees to 2dp.
* **`daily_ltv.csv` (418 rows):** Business days only (weekends and holidays excluded), streak counters, and risk flags.
* **`statements.csv` (36 rows):** Periodic account snapshots as of Aug 31, Sep 15, and Sep 30.
* **`auction_settlements.csv` (1 row):** GL-0001 auction settlement with exact Rs. 0.50 surplus.
