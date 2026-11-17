# T021-PS-019: Gold Loan Engine with LTV Monitoring, Purity Valuation and Auction
## Technical Viva Preparation & Presentation Defense Guide (15-Minute Defense)

---

### Project & Team Metadata
* **Problem Statement:** PS-019 — Gold Loan Engine with LTV Monitoring, Purity Valuation and Auction
* **Team ID:** T021
* **Team Members:**
  * **Likith Gowda C U** (USN: `1AT24CD042`) — Financial Modeling & Core Business Rules
  * **Likith Varna S** (USN: `1AT24CD043`) — Engine Architecture, State Machine & Verification
* **Organization:** 10 SECONDS
* **Domain:** Banking & Financial Services (BFSI)
* **Technology Stack:** Python 3.10+, `decimal`, `pytest` (72 Automated Tests)
* **Execution Mode:** Backend-only Simulation Engine (Deterministic Event-Driven Pipeline)

---

## 1. 15-Minute Viva Master Strategy & Speaker Allocation

```
+----------------------------------------------------------------------------------------------------+
|                                    15-MINUTE VIVA TIMELINE                                         |
+---------------------+---------------------+--------------------+-------------------+---------------+
|   0:00 - 2:00       |    2:00 - 5:00      |    5:00 - 9:00     |    9:00 - 12:00   | 12:00 - 15:00 |
| Executive Summary   | System Architecture | Financial Engine & | Live Demo & Test  | Examiner Q&A  |
| & Problem Context   | & Data Flow         | Edge Cases (EC1-8) | Verification      | Defense       |
| (Likith Gowda C U)  | (Likith Varna S)    | (Both Speakers)    | (Likith Varna S)  | (Both)        |
+---------------------+---------------------+--------------------+-------------------+---------------+
```

---

### Phase 1: Executive Summary & Regulatory Context (0:00 – 2:00)
**Speaker:** **Likith Gowda C U (1AT24CD042)**

#### Script & Talking Points:
> "Good morning, respected examiners. We represent Team **T021**, and our project is **PS-019: Gold Loan Engine with LTV Monitoring, Purity Valuation and Auction**.
>
> In the Indian banking ecosystem, gold loans are secured retail credit backed by high-volatility liquid collateral. Under the Reserve Bank of India (RBI) prudential framework, lenders face a continuous operational challenge balancing three critical forces:
> 1. **Statutory Loan-to-Value (LTV) Cap of 75.00%**, strictly monitored to prevent under-collateralization.
> 2. **Daily Gold Price Fluctuations**, which dynamically shift borrower exposure and collateral coverage.
> 3. **Statutory Recovery Protocols**, encompassing formal margin calls, 7-day cure periods, and transparent public auctions with mandated surplus refund rules.
>
> Our engine is a high-precision, backend-only financial simulation designed to process multi-year loan lifecycles. It models purity deductions, stone exclusions, 30-day rolling price averages, Actual/365 simple and penal interest accruals, daily business-day LTV monitoring, top-ups, part-releases, renewals, and public auction liquidations.
>
> Over the next 13 minutes, my teammate Likith Varna and I will walk you through the system architecture, mathematical formulations, edge case handling, and a live demonstration of our 72-test verified engine."

---

### Phase 2: Architecture & Data Pipeline (2:00 – 5:00)
**Speaker:** **Likith Varna S (1AT24CD043)**

#### Script & Talking Points:
> "Thank you, Likith. Let us look at the technical architecture of our system.
>
> The engine is built with a strictly modular, event-driven architecture adhering to Single Responsibility and Separation of Concerns principles:
> 
> ```
> [CSV Masters] --> [data_loader] --> [validation] --> [Engine State Machine]
>                                                               |
>    +----------------------------------------------------------+
>    |
>    v
> [command_processor] <---> [gold_valuation] (Net weight, fine weight, rolling 30-day price)
>         |            <---> [loan_sanction]  (Eligibility, LTV caps, processing fee + GST)
>         |            <---> [interest]       (Actual/365, BULLET & MONTHLY schemes, penal interest)
>         |            <---> [payments]       (BR-07 4-tier appropriation waterfall)
>         |            <---> [ltv_monitor]    (Business-day calendar, 3-day consecutive streak)
>         |            <---> [top_up]         (Boundary LTV <= 60.00%, cap at 70.00%)
>         |            <---> [part_release]   (Greedy/selective release under 75.00% LTV)
>         |            <---> [auction]        (Reserve pricing, dues waterfall, surplus refund)
>         v
> [report_generator]   ---> [4 Standardized Audit CSV Reports]
> ```
>
> **Key Architectural Foundations:**
> 1. **Arbitrary-Precision Financial Arithmetic:** We completely avoid native IEEE-754 floating-point types (`float`), which introduce catastrophic rounding anomalies in financial systems. All monetary amounts, interest calculations, weights, and valuations use Python's `Decimal` type quantized to 2 decimal places (or 3 decimal places for gram weights).
> 2. **Calendar vs. Business Day Decoupling:** Indian BFSI regulations require daily LTV monitoring strictly on *business days*. We implemented robust calendar logic where statutory holidays (`holidays.csv`) and weekends (Saturdays & Sundays) are recognized. Non-business days advance overdue aging but never generate daily LTV records and never disrupt consecutive breach streaks.
> 3. **Sequential Event Processing:** The engine runs a deterministic chronological simulation driven by `commands.txt`, preserving loan state snapshots across every sanction, payment, top-up, and auction."

---

### Phase 3: Financial Mathematics & Edge Cases (5:00 – 9:00)
**Shared Presentation:**
* **Likith Gowda C U:** Purity Valuation, Sanction, Interest Accrual, Top-Up, and Part-Release
* **Likith Varna S:** LTV Monitoring, Margin Calls, Auction Settlement Waterfall, and Planted Scenarios

#### 1. Purity Valuation & Weight Formulas (Likith Gowda):
$$\text{Net Weight} = (\text{Gross Weight} - \text{Stone Weight}) \times 0.98 \quad (\text{rounded to } 3\text{ dp})$$
$$\text{Fine Weight (24K Equivalent)} = \text{Net Weight} \times \text{Purity Factor}$$
$$\text{Purity Factors: } 22\text{K} = 1.000, \quad 20\text{K} = 0.909, \quad 18\text{K} = 0.818, \quad < 18\text{K} \text{ (Rejected)}$$
$$\text{Valuation} = \text{Fine Weight} \times \text{30-Day Rolling Average Price}$$

#### 2. Actual/365 Interest Conventions & Payment Waterfall (Likith Gowda):
$$\text{Accrued Simple Interest} = \frac{\text{Principal} \times \text{Rate} \times \text{Elapsed Days}}{365}$$
* **Late Interest Penalties:**
  * For `MONTHLY_12M`: 2% per annum penal interest charged on overdue monthly interest from billing due date.
  * For `BULLET_6M` / `BULLET_12M`: 2% per annum penal interest charged on overdue maturity interest after maturity date.
* **BR-07 Payment Appropriation Waterfall:**
  Every repayment strictly credits:
  $$\text{1. Overdue Penal Interest} \longrightarrow \text{2. Accrued Regular Interest} \longrightarrow \text{3. Administrative Charges} \longrightarrow \text{4. Principal}$$

#### 3. The 8 Planted Scenarios & Extra Traps (Likith Varna & Likith Gowda):

| Scenario | Record & Loan | Condition / Edge Case | Handled Resolution |
|---|---|---|---|
| **EC-01** | `PKT-010` / `GL-NEW2` | Purity threshold at 18K | `ITM-0033` (18K) accepted at factor 0.818; `ITM-0034` (14K) rejected and excluded from valuation. |
| **EC-02** | `GL-0005` | 3 consecutive days LTV > 75% separated by a holiday | LTV > 75% on Thu 2026-08-27, Mon 2026-08-31, Tue 2026-09-01. Holiday on Fri 2026-08-28 does not break streak. `MARGIN_CALL` raised on 2026-09-01; cured by Rs. 60,000 payment on 2026-09-04. |
| **EC-03** | `GL-NEW3` | Top-up boundary check at exactly 60.00% LTV | Collateral Rs. 7,62,356.11, Exposure Rs. 4,57,414.78 $\to$ LTV is 60.00%. Allowed under $\le 60.00\%$ rule. Top-up brings LTV to 70.00% as a distinct sub-line `GL-NEW3-TU-1`. |
| **EC-04** | `GL-0003` | Margin call cure on Day 7 via gold pledge | Margin call on 2026-09-01. On Day 7 (2026-09-08), customer pledges `ITM-0038` (4.029 g 22K), reducing LTV back to exactly 75.00%. Cure accepted. |
| **EC-05** | `GL-0002` | Full payment on Day 90 before auction execution | Loan matured on 2026-07-01 (overdue). On 2026-09-29 (90 days overdue), customer pays full dues before auction command. Auction aborted with clean error rejection. |
| **EC-06** | `GL-0001` | Auction dues calculation & exact Rs. 0.50 surplus | Gross proceeds Rs. 11,48,768.89. Expenses Rs. 11,987.69. Total dues Rs. 11,36,780.70 (Principal + Pre-maturity Interest + Post-maturity Interest + Penal Interest). Net surplus = **Rs. 0.50**, credited to customer under status `SURPLUS_REFUND_DUE`. |
| **EC-07** | `GL-0006` | Part-release request ordering | Releasing heaviest item `ITM-0014` breaches 75% LTV (rejected); lighter item `ITM-0016` passes check (released with Rs. 100 fee + 18% GST). |
| **EC-08** | `GL-NEW1` | Rolling average price with $< 30$ days history | On 2026-08-12, only 12 daily prices exist. Engine computes average over 12 available days (Rs. 9,074.86) without failing. |
| **Extra Traps** | `GL-0008`, `GL-NEW4`, `GL-NEW5` | Boundary failures & deliberate rejections | GL-NEW4 rejected for loan amount Rs. 9,999 (< Rs. 10,000 min). GL-NEW5 rejected as CUS-010 exceeds Rs. 50 Lakh aggregate limit. GL-0008 penalizes 15 days late interest with 2% p.a. |

---

### Phase 4: Live Demonstration & Test Verification (9:00 – 12:00)
**Presenter:** **Likith Varna S (assisted by Likith Gowda C U)**

#### Execution Steps to Demonstrate to Examiners:

1. **Run the Full Test Suite via Pytest:**
   ```bash
   ./venv/bin/pytest -v
   ```
   * *Highlight:* 72 out of 72 unit and regression tests pass in ~1.00s.
   * *Walkthrough:* Point to `tests/test_edge_cases.py` covering EC-01 through EC-08, auction surplus, late penalties, and top-up math.

2. **Execute the End-to-End Financial Simulation Engine:**
   ```bash
   ./venv/bin/python -m src.main
   ```
   * *Output Summary:*
     * 13 total loans managed (8 opening + 5 new loans sanctioned).
     * 418 daily business-day LTV records computed.
     * 76 events processed (71 successful, 5 deliberate validation rejections).

3. **Inspect the 4 Mandated Evaluation Reports (`output/`):**
   * `output/pledge_cards.csv`: 12 sanitized pledge cards with item IDs, fine weight, 30-day average price, eligible sanction, processing fees, and GST.
   * `output/daily_ltv.csv`: 418 rows reflecting business days only (holidays and weekends excluded), tracking `above_75_streak` and flags (`NONE`, `ABOVE_75`, `MARGIN_CALL`).
   * `output/statements.csv`: 36 point-in-time loan snapshots across statement cycles (2026-08-31, 2026-09-15, 2026-09-30).
   * `output/auction_settlements.csv`: Exact settlement of `GL-0001` showing reserve price, sale proceeds, recovery breakdown, and the precise **Rs. 0.50** surplus.

---

### Phase 5: Top 15 Examiner Defense Questions & Model Answers (12:00 – 15:00)

#### Q1: Why did you use the `Actual/365` day-count convention instead of `30/360`?
**Answer (Likith Gowda):**
> "Under RBI retail lending regulations and Indian commercial banking standards, short-term secured credit facilities such as gold loans mandate the **Actual/365** day-count convention. In Actual/365, interest accrues daily on the exact number of calendar days elapsed divided by 365. The 30/360 convention is typically reserved for long-term fixed-income corporate bonds. In gold loans with varying tenure (such as 6-month bullet or 12-month monthly), Actual/365 ensures zero interest leakage across months with 28, 30, or 31 days."

#### Q2: Why is floating-point arithmetic (`float`) unacceptable in this engine?
**Answer (Likith Varna):**
> "Python `float` values use IEEE-754 double-precision binary representations. Certain decimal values, such as `0.1` or `0.01`, cannot be represented exactly in binary base-2, creating minuscule truncation errors (e.g., `0.000000000000004`). In a multi-crore gold loan portfolio with daily interest accruals and statutory auctions, these discrepancies cause reconciliation failures, regulatory fines, and incorrect auction surplus calculations. We used Python's `Decimal` type with `ROUND_HALF_UP` and explicit decimal quantization for 100% auditable monetary precision."

#### Q3: How do you differentiate between gross weight, net weight, and fine weight?
**Answer (Likith Gowda):**
> "Gross weight is the raw physical scale measurement of the ornament.
> 1. Stones, enamel, and non-gold fixtures carry no loan value, so stone weight is deducted first.
> 2. Lenders apply a standard 2% deduction on the remaining metal for soldering impurities:
>    $$\text{Net Weight} = (\text{Gross Weight} - \text{Stone Weight}) \times 0.98$$
> 3. Fine weight converts the net weight to its 24-karat pure equivalent using standard purity factors:
>    $$\text{Fine Weight} = \text{Net Weight} \times \frac{\text{Karat}}{24} \quad (22\text{K} \to 1.000, 20\text{K} \to 0.909, 18\text{K} \to 0.818)$$
> Ornaments below 18 Karat are legally and commercially unacceptable as collateral."

#### Q4: How does the engine compute the 30-day rolling gold price average when fewer than 30 days are available?
**Answer (Likith Varna):**
> "Under RBI guidelines, collateral valuation at sanction must use the average 22K gold price over the preceding 30 calendar days to smooth out spot market volatility. In `EC-08`, loan `GL-NEW1` is sanctioned on 2026-08-12, when our dataset only starts from 2026-08-01 (12 available history days). Our engine dynamically slices $\max(D-29, D_0) \dots D$, computing the arithmetic mean over the available 12 days (Rs. 9,074.86) rather than crashing or padding with zero values."

#### Q5: Explain the LTV limits enforced across the engine lifecycle.
**Answer (Likith Gowda):**
> "LTV is defined as:
> $$\text{LTV} = \frac{\text{Total Exposure (Principal + Accrued Interest)}}{\text{Collateral Market Value}} \times 100$$
> We enforce three strict regulatory thresholds:
> 1. **At Sanction:** Maximum permissible LTV is capped at **75.00%**.
> 2. **At Top-Up:** Allowed only if existing LTV is $\le \mathbf{60.00\%}$, and the resulting LTV cannot exceed **70.00%**.
> 3. **At Part-Release:** Items are only released if the remaining pledged ornaments maintain an LTV of $\le \mathbf{75.00\%}$."

#### Q6: How does the Margin Call state machine work?
**Answer (Likith Varna):**
> "A single-day spike in LTV above 75% does not immediately trigger a margin call, as that would overburden borrowers with temporary market volatility.
> - **Trigger Condition:** The loan's daily LTV must exceed 75.00% for **3 consecutive business days**.
> - **Cure Window:** Once raised, the borrower has a statutory **7-calendar-day cure period**.
> - **Resolution:** The borrower can cure the margin call by either paying down the shortfall in cash or pledging additional acceptable gold ornaments (`ADD_GOLD`). If uncured at the end of Day 7, the loan transitions to enforcement and auction escalation."

#### Q7: How do weekends and holidays interact with LTV monitoring and cure periods?
**Answer (Likith Varna):**
> "1. **Daily LTV Monitoring:** Restricted strictly to business days (Monday to Friday, excluding dates in `holidays.csv`). Weekends and holidays do not generate rows in `daily_ltv.csv`.
> 2. **Consecutive Breach Invariance (EC-02):** A holiday or weekend falling between breach days does not reset the consecutive streak counter. For example, breaches on Thursday, Monday, and Tuesday trigger a margin call even with Friday being a statutory holiday.
> 3. **Cure Period Expiry:** The cure period spans 7 calendar days. If the 7th day falls on a holiday or weekend, statutory banking laws shift the final cure deadline to the next immediate business day."

#### Q8: In the auction of `GL-0001` (EC-06), how was the exact Rs. 0.50 surplus derived?
**Answer (Likith Gowda):**
> "Let us trace the exact numbers for `GL-0001`:
> - Gross Sale Proceeds: **Rs. 11,48,768.89**
> - Auction Recovery Expenses: $\text{Rs. } 500 + 1\% = \mathbf{\text{Rs. } 11,987.69}$
> - Net Proceeds Available: $11,48,768.89 - 11,987.69 = \mathbf{\text{Rs. } 11,36,781.20}$
> - Outstanding Dues:
>   - Principal: **Rs. 10,01,940.00**
>   - Interest to Maturity (182 days @ 18%): **Rs. 89,927.55**
>   - Interest post Maturity (90 days @ 18%): **Rs. 44,469.67**
>   - 2% p.a. Penal Interest on Unpaid Maturity Interest (90 days): **Rs. 443.48**
>   - Total Dues Recovered: **Rs. 11,36,780.70**
> - $\text{Surplus} = 11,36,781.20 - 11,36,780.70 = \mathbf{\text{Rs. } 0.50}$.
> Under RBI rules, this surplus is credited back to borrower `CUS-001`."

#### Q9: What happens if an auction yields a deficit instead of a surplus?
**Answer (Likith Varna):**
> "If net auction proceeds are insufficient to cover total dues, the proceeds are appropriated via the statutory recovery waterfall: First Expenses, then Penal Interest, then Regular Interest, and finally Principal. The unrecovered principal and interest are marked as `deficit` in `auction_settlements.csv`, the loan status transitions to `CLOSED_DEFICIT`, and the remaining claim is referred to judicial recovery or civil summary suits."

#### Q10: How does payment appropriation work under BR-07?
**Answer (Likith Gowda):**
> "The engine implements a legally mandated 4-tier appropriation waterfall:
> 1. First, satisfy overdue interest penalties / penal interest.
> 2. Second, clear normal accrued interest.
> 3. Third, pay any administrative or operational charges (such as part-release inspection fees).
> 4. Finally, credit remaining funds to outstanding principal.
> This ensures lenders cannot charge compound interest on penalty components while ensuring priority liquidation of high-risk overdue charges."

#### Q11: How do `BULLET` and `MONTHLY` loan schemes differ in interest and penalties?
**Answer (Likith Gowda):**
> "- **MONTHLY_12M:** Interest is billed monthly. Borrowers must service interest every 30/31 days. If interest is unpaid past the billing date, a 2% p.a. late penalty begins accruing on that overdue interest amount (e.g., `GL-0008` where 15 days delay generated Rs. 7.09 in penal interest).
> - **BULLET_6M / BULLET_12M:** No monthly interest payments are mandated; entire principal and accumulated interest mature together on the maturity date. Penal interest only begins after maturity date if the loan remains unpaid."

#### Q12: How is the Customer Aggregate Exposure limit enforced?
**Answer (Likith Varna):**
> "To prevent systemic credit concentration, the engine caps aggregate exposure at **Rs. 50,00,000 per customer** across all running loans. When evaluating a sanction request (such as `GL-NEW5` for customer `CUS-010`), the engine queries all active loans for that customer. Since `CUS-010` already owed Rs. 48,09,766.00 on `GL-0007`, a new Rs. 3,00,000 loan would bring aggregate exposure to Rs. 51,09,766.00, exceeding the Rs. 50 Lakh ceiling. The engine rejected the transaction immediately."

#### Q13: Why did 5 commands fail in the simulation output? Are those bugs?
**Answer (Likith Varna):**
> "No, those 5 failures are deliberate negative test scenarios planted in `commands.txt` to test boundary validation:
> 1. `SANCTION|GL-NEW4|...|9999.00`: Rejected because Rs. 9,999 is below the minimum ticket size of Rs. 10,000.
> 2. `SANCTION|GL-NEW5|...|300000.00`: Rejected because it breaches the Rs. 50,00,000 customer aggregate exposure limit.
> 3. `PAYMENT|GL-0008|...`: Rejected because the interest due had already been cleared earlier on that same day (zero dues).
> 4. `PAYMENT|GL-9999|...`: Rejected because loan ID `GL-9999` does not exist in master records.
> 5. `AUCTION|GL-0002|...`: Rejected because the borrower fully paid off the loan on Day 90 prior to auction execution.
> The engine gracefully intercepted and logged all 5 errors without crashing."

#### Q14: How does Part-Release handle collateral valuation?
**Answer (Likith Gowda):**
> "In part-release (`EC-07`), when a borrower requests the release of specific pledged ornaments, the engine evaluates items sequentially in request order. For each item, it computes hypothetical post-release exposure and remaining fine weight. If the resulting LTV exceeds 75.00%, the release of that specific item is rejected. If LTV remains $\le 75.00\%$, the item is released, a part-release fee of Rs. 100 + 18% GST (Rs. 118 total) is assessed, and packet inventory is updated."

#### Q15: What software architecture patterns did you employ?
**Answer (Likith Varna):**
> "We utilized four primary software engineering patterns:
> 1. **Facade Pattern:** `src/command_processor.py` acts as a unified facade coordinating specialized subsystem engines.
> 2. **Strategy Pattern:** Scheme-specific interest calculations (`BULLET` vs `MONTHLY`) are encapsulated behind interchangeable interfaces.
> 3. **State Pattern:** Loan lifecycle transitions (`ACTIVE` $\to$ `MARGIN_CALL` $\to$ `OVERDUE` $\to$ `CLOSED` / `AUCTION`) enforce valid business states.
> 4. **Deterministic Audit Log Pattern:** All balance changes, payments, and interest updates are appended to immutable event streams before report generation."

---

## 2. Quick Viva Cheat Sheet & CLI Command Reference

### Commands to Run During the Presentation:
```bash
# 1. Navigate to the project root
cd /Users/apple/cdc/T021-PS-019

# 2. Run the complete pytest test suite (72 tests)
./venv/bin/pytest

# 3. Run the end-to-end engine simulation
./venv/bin/python -m src.main

# 4. View generated CSV reports
ls -la output/
head -n 5 output/auction_settlements.csv
head -n 5 output/pledge_cards.csv
```

### Critical Constants to Memorize:
* **Max Sanction LTV:** 75.00%
* **Max Top-up Eligibility LTV:** $\le$ 60.00% (takes loan to 70.00%)
* **Part-Release Max LTV:** $\le$ 75.00%
* **Minimum Loan Amount:** Rs. 10,000.00
* **Customer Exposure Cap:** Rs. 50,00,000.00
* **Minimum Gold Purity Accepted:** 18 Karat
* **Margin Call Trigger:** 3 consecutive business days > 75.00% LTV
* **Margin Call Cure Window:** 7 calendar days
* **Auction Milestone:** Maturity + 90 calendar days
* **Auction Fee Deduction:** Rs. 500 fixed + 1.00% of proceeds
* **GST Rate:** 18.00%
* **GL-0001 Auction Surplus:** **Rs. 0.50** (Credited to customer)
