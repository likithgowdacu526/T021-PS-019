# Architecture & Financial Decision Log (ADR)
## Team T021 — PS-019: Gold Loan Engine

**Project:** Gold Loan Engine with LTV Monitoring, Purity Valuation and Auction  
**Team Members:** Likith Gowda C U (1AT24CD042), Likith Varna S (1AT24CD043)  
**Organization:** 10 SECONDS  
**Domain:** Banking & Financial Services (BFSI)  

---

### Overview
This log documents all architectural, financial, and engineering decisions made during the design, implementation, and hardening of the Gold Loan Engine.

---

### ADR-01: Adoption of Arbitrary-Precision Decimal Arithmetic over IEEE-754 Floats
* **Status:** Accepted
* **Context:** Financial applications require deterministic rounding to the paisa (Rs. 0.01) and milligram (0.001g). Standard binary floating-point numbers (`float`) create cumulative base-2 conversion inaccuracies.
* **Decision:** Enforce Python's `Decimal` type across all balances, interest amounts, weights, valuations, and LTV calculations with explicit `ROUND_HALF_UP` quantization.
* **Impact:** Eliminated rounding drift; enabled exact calculation of the statutory Rs. 0.50 auction surplus for loan `GL-0001`.

---

### ADR-02: Day-Count Convention (Actual/365)
* **Status:** Accepted
* **Context:** Need standard day-count logic for interest accruals across variable tenure loans.
* **Decision:** Implement the `Actual/365` convention strictly in accordance with RBI retail lending norms. Days elapsed is calculated as $(\text{end\_date} - \text{start\_date}).\text{days}$, dividing by 365.
* **Impact:** Prevents interest leakage across 28, 30, and 31-day months.

---

### ADR-03: Business-Day Calendar Decoupling for LTV Surveillance
* **Status:** Accepted
* **Context:** Market surveillance regulations require LTV monitoring on business days while loan aging occurs continuously.
* **Decision:** Create helper `is_business_day(date, holidays)` excluding Saturdays, Sundays, and statutory dates in `holidays.csv`. Restrict `daily_ltv.csv` rows strictly to business days.
* **Impact:** Consecutive breach counters persist across weekends and holidays without false resets (EC-02).

---

### ADR-04: Four-Tier Payment Appropriation Waterfall (BR-07)
* **Status:** Accepted
* **Context:** Incoming borrower repayments must be allocated according to statutory priority rules.
* **Decision:** Implement strict priority allocation:
  $$\text{1. Overdue Penal Interest} \longrightarrow \text{2. Accrued Regular Interest} \longrightarrow \text{3. Administrative Charges} \longrightarrow \text{4. Principal}$$
* **Impact:** Completely compliant with consumer credit protection standards.

---

### ADR-05: Rolling 30-Day Collateral Benchmark Pricing with Dynamic Windowing (EC-08)
* **Status:** Accepted
* **Context:** Collateral valuation requires a 30-day rolling average of 22K gold prices, but sanction dates near the dataset boundary have fewer than 30 historical days.
* **Decision:** Dynamically slice $\max(D-29, D_0) \dots D$ and calculate the arithmetic mean over all available trading days.
* **Impact:** Loan `GL-NEW1` calculates exact Rs. 9,074.86 average across its 12 available days without errors.

---

### ADR-06: Boundary Condition Quantization in Top-Up Loans (EC-03)
* **Status:** Accepted
* **Context:** Borrowers are eligible for top-ups if current $\text{LTV} \le 60.00\%$. Floating-point calculation for loan `GL-NEW3` produced `60.000146%`.
* **Decision:** Quantize current LTV to 2 decimal places before boundary evaluation, ensuring post-top-up exposure remains capped at $\le 70.00\%$. Disburse top-up as a distinct line (`GL-NEW3-TU-1`).
* **Impact:** Clean qualification of `GL-NEW3` without violating regulatory caps.

---

### ADR-07: Statutory Auction Settlement and Priority Liquidation Waterfall (EC-06)
* **Status:** Accepted
* **Context:** Collateral liquidation proceeds must first cover administrative auction expenses before satisfying debt dues.
* **Decision:** Deduct recovery charges ($\text{Rs. } 500 + 1\% \text{ of proceeds}$) first. Liquidation waterfall covers: Penal Interest $\to$ Regular Interest $\to$ Charges $\to$ Principal. Any residual funds are assigned to `surplus_refund` with status `SURPLUS_REFUND_DUE`.
* **Impact:** Exactly accounts for the Rs. 0.50 surplus owed to borrower `CUS-001`.

---

### ADR-08: Sequential Collateral Re-Evaluation in Part-Release (EC-07)
* **Status:** Accepted
* **Context:** Borrowers requesting release of multiple pledged ornaments must maintain $\text{LTV} \le 75.00\%$ after each item release.
* **Decision:** Evaluate items sequentially in request order. If releasing an ornament causes remaining collateral LTV to exceed 75%, reject that specific item while allowing subsequent lighter ornaments to be released if they qualify.
* **Impact:** Protects lender portfolio from under-collateralization while maximizing borrower liquidity.

---

### ADR-09: Single Facade Orchestration with Deterministic Audit Trail
* **Status:** Accepted
* **Context:** A chronological command stream (`commands.txt`) contains inter-dependent lifecycle operations.
* **Decision:** Maintain immutable state history and snapshot dictionaries across all transactions in `command_processor.py`.
* **Impact:** Produces 100% reproducible reports across `pledge_cards.csv`, `daily_ltv.csv`, `statements.csv`, and `auction_settlements.csv`.

---

### ADR-10: Automated Test-Driven Verification Architecture
* **Status:** Accepted
* **Context:** Need regression verification across all BFSI rules (BR-01 to BR-12) and edge cases (EC-01 to EC-08).
* **Decision:** Build modular `pytest` test suites covering unit financial calculations, boundary limits, and end-to-end report generation.
* **Impact:** 72 passing automated tests with 0 failures and 0 warnings.
