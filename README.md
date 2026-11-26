# Gold Loan Engine with LTV Monitoring, Purity Valuation and Auction

**Team ID:** T021  
**Problem Statement:** PS-019  
**Domain:** Banking and Financial Services (BFSI)  
**Organization:** 10 SECONDS  
**Development Language:** Python 3.10+  
**Testing Framework:** pytest  

### Team Members
- **Likith Gowda C U** — 1AT24CD042
- **Likith Varna S** — 1AT24CD043

---

## 1. Executive Summary & Domain Overview

The **Gold Loan Engine (T021-PS-019)** is an enterprise-grade backend financial simulation system architected for retail lending institutions and Non-Banking Financial Companies (NBFCs). The engine manages the full operational lifecycle of gold-backed credit facilities:
1. **Collateral Ingestion & Purity Valuation:** Net weight deductions, karat conversion factors (18K, 20K, 22K), rolling 30-day benchmark gold price averaging, and statutory loan-to-value (LTV) limits (max 75%).
2. **Sanctioning & Statutory Charges:** Regulatory borrower exposure limits (Rs. 50 Lakh cap), scheme selection (`BULLET_6M`, `BULLET_12M`, `MONTHLY_12M`), risk-based interest rate determination, processing fees (0.50% subject to min Rs. 100), packet valuation charges (Rs. 50/packet), and GST (18%).
3. **Interest Accrual & Repayments:** Actual/365 simple interest computation, monthly cycle billing, bullet maturity post-accrual, late interest penalties (2% p.a. on unpaid interest), and strict priority appropriation of payments (Penalty → Interest → Charges → Principal).
4. **Daily LTV Surveillance & Margin Management:** Multi-day volatility tracking on business days (ignoring weekends and statutory holidays), 3 consecutive business-day breach trigger for margin calls, 7-calendar-day cure tracking via cash payment or gold addition.
5. **Recovery & Auction Settlements:** 90-day overdue auction triggers, notice dispatches, 85% reserve price enforcement, statutory expense deductions (Rs. 500 + 1% of proceeds), full dues liquidation, and exact surplus refund or deficit recovery tracking.

---

## 2. System Architecture & Module Structure

```text
T021-PS-019/
├── data/                       # Authoritative dataset files
│   ├── commands.txt            # Chronological command event stream (82 commands)
│   ├── customers.csv           # Master borrower records (10 customers)
│   ├── gold_prices.csv         # 60 calendar days 22K gold rate history
│   ├── holidays.csv            # Statutory non-business day declarations
│   ├── items.csv               # Pledged ornaments with gross/stone weights & karat
│   ├── opening_loans.csv       # Pre-existing loans active on 2026-08-01
│   ├── packets.csv             # Collateral packet security envelopes
│   └── README.md               # Authoritative data pack & evaluation specification
├── docs/                       # Technical & viva defense documentation
│   └── VIVA_PREPARATION_GUIDE.md # 15-minute technical viva walkthrough & examiner Q&A
├── output/                     # Statutory evaluation reports generated
│   ├── auction_settlements.csv # Formal settlements of collateral sales
│   ├── daily_ltv.csv           # Business-day collateral volatility monitoring
│   ├── pledge_cards.csv        # Disclosed terms & valuation per loan
│   └── statements.csv          # As-of date account balance snapshots
├── src/                        # Core application modules
│   ├── auction.py              # Auction reserve price, expenses & settlement waterfall
│   ├── command_processor.py    # Event dispatcher, loan state machine & daily jobs
│   ├── data_loader.py          # Relative path CSV dataset loader
│   ├── fees.py                 # Loan origination fees, valuation charges & GST
│   ├── gold_valuation.py       # Net weight, fine weight, 30-day average & valuation
│   ├── interest.py             # Actual/365 simple interest, monthly cycles & late penalty
│   ├── loan_sanction.py        # Eligibility, LTV banding, borrower caps & rates
│   ├── ltv_monitor.py          # Daily surveillance, holiday filtering & margin call state
│   ├── main.py                 # Application entry point
│   ├── part_release.py         # Collateral release evaluation under 75% LTV cap
│   ├── payments.py             # Statutory waterfall repayment allocation
│   ├── report_generator.py     # Schema-compliant CSV generation
│   ├── top_up.py               # Top-up eligibility (LTV <= 60.00%) & separate loan lines
│   └── validation.py           # Master dataset structural and referential integrity
└── tests/                      # Pytest automated test suite (72 passing tests)
    ├── test_auction.py         # Reserve price, waterfall deductions & deadlines
    ├── test_edge_cases.py      # Planted scenarios EC-01 .. EC-08 & Extra Traps
    ├── test_fees.py            # Origination charges, minimums & GST
    ├── test_interest.py        # Simple interest, monthly schedules & late penalties
    ├── test_ltv.py             # Holiday resilience, 3-day streaks & 7-day cures
    ├── test_part_release.py    # Ordering, LTV re-checks & release fees
    ├── test_payments.py        # 4-tier appropriation waterfall & excess refunds
    ├── test_sanction.py        # LTV rate bands, caps & minimum loan checks
    ├── test_top_up.py          # Top-up thresholds (60.00% cap, 70.00% target)
    └── test_valuation.py       # Purity factors, stone deductions & rolling averages
```

---

## 3. Mathematical & Business Rules Reference

### 3.1 Collateral Valuation
- **Net Weight:** Net weight accounts for non-gold impurities and stone inclusions:
  $$\text{net\_weight\_g} = (\text{gross\_weight\_g} - \text{stone\_weight\_g}) \times 0.98 \quad (\text{quantized to 3 decimal places})$$
- **Fine Weight:** Normalized to 22 Karat equivalent based on standard purity factors:
  - $22\text{K} \rightarrow 1.000$
  - $20\text{K} \rightarrow 0.909$
  - $18\text{K} \rightarrow 0.818$
  - Karats $< 18\text{K}$ (e.g. 14K) are strictly rejected from collateral credit valuation.
  $$\text{fine\_weight\_g} = \text{net\_weight\_g} \times \text{factor} \quad (\text{quantized to 3 decimal places})$$
- **Rolling 30-Day Benchmark Price:** Arithmetic mean of available daily 22K prices in the 30 calendar days window ending on valuation date $D$ ($D-29 \dots D$).
- **Valuation:** $\text{valuation} = \text{total\_fine\_weight} \times \text{avg\_price} \quad (\text{rounded to 2 decimal places})$
- **Max Eligible Principal:** $\lfloor \text{valuation} \times 0.75 \rfloor$ (floored to the rupee).

### 3.2 Sanctioning, Scheme Selection & Rates
- **Regulatory Borrower Exposure Cap:** Maximum Rs. 50,00,000 across all active loans for a single customer.
- **Minimum Loan Amount:** Rs. 10,000.
- **Interest Rate Banding:**
  - $\text{LTV} \le 50.00\% \rightarrow 12.00\%$ p.a.
  - $50.00\% < \text{LTV} \le 65.00\% \rightarrow 15.00\%$ p.a.
  - $65.00\% < \text{LTV} \le 75.00\% \rightarrow 18.00\%$ p.a.
  - $\text{BULLET\_12M}$ scheme carries a $+1.00\%$ p.a. risk loading.
- **Statutory Origination Fees:**
  - Processing fee: $\max(\text{principal} \times 0.50\%, \text{Rs. } 100.00)$
  - Valuation fee: $\text{Rs. } 50.00$ per pledged packet
  - Subtotal = Processing Fee + Valuation Fee
  - GST = $18\%$ of Subtotal

### 3.3 Interest & Payment Appropriation
- **Simple Interest Calculation (Actual/365):**
  $$\text{Interest} = \frac{\text{Principal} \times \text{Rate} \times \text{Days}}{100 \times 365} \quad (\text{rounded to 2 decimal places})$$
- **Late Penalty:** Additional $2.00\%$ p.a. on unpaid interest from due date to settlement date.
- **Payment Allocation Order (4-Tier Statutory Waterfall):**
  1. Overdue Interest Penalties
  2. Accrued Interest
  3. Outstanding Charges & Fees
  4. Principal Outstanding

### 3.4 Daily LTV Monitoring & Margin Calls
- **Daily Market LTV:**
  $$\text{LTV}\% = \frac{\text{Principal} + \text{Accrued Interest}}{\text{Fine Weight} \times \text{Day's Price}} \times 100 \quad (\text{rounded to 2 decimal places})$$
- **Business Day Rule:** LTV monitoring rows in `daily_ltv.csv` are produced exclusively on business days (Monday–Friday, excluding statutory holidays).
- **Holiday & Weekend Invariance:** Non-business days neither advance nor break an active breach streak.
- **Margin Call:** Triggered at close of the 3rd consecutive business day where $\text{LTV} > 75.00\%$.
- **Cure Period:** Borrower is granted 7 calendar days ($\text{margin\_call\_date} + 7\text{ days}$) to bring $\text{LTV} \le 75.00\%$ via cash curtailment or additional pledged gold.

### 3.5 Top-Up Facility
- Permitted only when current LTV is $\le 60.00\%$.
- Maximum top-up advances collateral exposure to $70.00\%$ LTV as a separate loan line.
- Respects the customer exposure ceiling of Rs. 50 Lakh.

### 3.6 Auction Liquidation Waterfall
- Triggered for unserviced loans at $\text{Maturity} + 90\text{ days}$.
- **Reserve Price:** $85.00\%$ of collateral market value.
- **Auction Expenses:** Deducted first: $\text{Rs. } 500.00 + 1.00\% \text{ of sale proceeds}$.
- **Dues Settlement Order:**
  1. Interest to maturity
  2. Interest post-maturity (at base rate)
  3. $2.00\%$ p.a. late interest on unpaid maturity interest
  4. Charges & fees
  5. Principal
- **Surplus/Deficit:** Surplus $> 0$ refunded to borrower within 30 days (`SURPLUS_REFUND_DUE`); Deficit $> 0$ flagged for recovery (`DEFICIT_RECOVERY_DUE`).

---

## 4. Planted Scenarios & Edge Cases Validation Trace

All 8 planted scenarios and extra traps documented in the sample data pack have been implemented and rigorously tested:

| ID | Planted Scenario Description | Data Trigger | Implementation & Engine Behavior | Test Status |
|:---|:---|:---|:---|:---:|
| **EC-01** | Purity exactly 18K & exclusion of 14K | PKT-010 (GL-NEW2); `items.csv` rows 33, 34 | ITM-0033 (18K) accepted at factor 0.818; ITM-0034 (14K) excluded from valuation. | **PASS** |
| **EC-02** | LTV breach across holiday | GL-0005; Thu 2026-08-27 .. Tue 2026-09-01 | Fri 2026-08-28 holiday and weekend do not break streak. Margin call raised on Tue 2026-09-01 (3rd business day). Cured on 2026-09-04 by Rs. 60,000 payment. | **PASS** |
| **EC-03** | Top-up request at LTV 60.00% | GL-NEW3 on 2026-09-15 | Current exposure Rs. 4,57,414.78 on collateral Rs. 7,62,356.11 gives exactly 60.00% LTV. Top-up sanctioned for Rs. 76,234.50 bringing exposure to 70.00% LTV as a separate line (`GL-NEW3-TU-1`) at 18%. | **PASS** |
| **EC-04** | Margin call cured on Day 7 by adding gold | GL-0003 on 2026-09-08 | Margin call raised on 2026-09-01. On day 7 (2026-09-08), borrower pledges ITM-0038 (4.030g, 22K), bringing LTV back to exactly 75.00%, curing the call. | **PASS** |
| **EC-05** | Payment on Day 90 before auction | GL-0002 on 2026-09-29 | Full payment on maturity + 90 days clears principal and interest. AUCTION command on same date is rejected as loan is CLOSED. | **PASS** |
| **EC-06** | Auction proceeds leaving surplus of Rs. 0.50 | GL-0001 on 2026-09-02 | Dues: Principal 10,01,940.00 + Maturity Interest 89,927.55 + Post-Maturity Interest 44,469.67 + 2% Penal 443.48 = Rs. 11,36,780.70. Proceeds 11,48,768.89 - Expenses 11,987.69 = Net 11,36,781.20. Surplus = exactly Rs. 0.50. | **PASS** |
| **EC-07** | Part-release of heaviest item first | GL-0006 on 2026-09-21 | Request for ITM-0014 (72.45g) rejected as post-release LTV > 75%. Request for ITM-0016 (ring) approved under 75% cap. Fee of Rs. 100 applied. | **PASS** |
| **EC-08** | Rolling average with fewer than 30 days | GL-NEW1 on 2026-08-12 | Only 12 days price history available. 30-day average computed as exact mean of available 12 days = Rs. 9,074.87/g. | **PASS** |
| **TRAP-1** | Minimum loan amount check | GL-NEW4 on 2026-09-02 | Loan request of Rs. 9,999 rejected (< Rs. 10,000 threshold). | **PASS** |
| **TRAP-2** | Customer exposure limit check | GL-NEW5 on 2026-09-03 | CUS-010 existing debt Rs. 48,09,766.00 + Rs. 3,00,000.00 exceeds Rs. 50 Lakh limit; rejected. | **PASS** |
| **TRAP-3** | Duplicate interest payment | GL-0008 on 2026-09-05 | Second payment of `INTEREST_DUE` on same day has 0 balance; rejected with error. | **PASS** |
| **TRAP-4** | Payment on non-existent loan | GL-9999 on 2026-09-22 | Unknown loan payment safely rejected with error event. | **PASS** |
| **TRAP-5** | Bullet loan renewal at maturity | GL-0004 on 2026-08-10 | Interest cleared in full, LTV <= 75.00%; loan renewed for 6 months at new LTV band (12%). | **PASS** |
| **TRAP-6** | Monthly late interest penal charge | GL-0008 on 2026-08-20 | Interest billed on 2026-08-05 paid 15 days late; 2% p.a. penal interest (Rs. 7.09) assessed and paid first. | **PASS** |

---

## 5. Statutory Evaluation Reports Schema

The simulation outputs four CSV reports into the `output/` directory, following binding formatting specifications:

### 1. `pledge_cards.csv` (12 rows)
- **Granularity:** One row per loan.
- **Columns:**
  `loan_id,packet_id,accepted_items,net_weight_g,fine_weight_g,avg_price,valuation,eligible_amount,principal,ltv_pct,rate_pct,processing_fee,valuation_charge,gst`

### 2. `daily_ltv.csv` (418 rows)
- **Granularity:** One row per active loan per business day (weekends and holidays excluded).
- **Columns:**
  `date,loan_id,principal,accrued_interest,market_value,ltv_pct,above_75_streak,flag`
- **Flag domain:** `NONE`, `ABOVE_75`, `MARGIN_CALL`

### 3. `statements.csv` (36 rows)
- **Granularity:** One row per `PRINT_STATEMENT` command.
- **Columns:**
  `loan_id,as_of_date,principal,accrued_interest,penal_interest,charges_due,status,margin_call_date,next_action_date`

### 4. `auction_settlements.csv` (1 row)
- **Granularity:** One row per executed `AUCTION` command.
- **Columns:**
  `loan_id,auction_date,reserve_price,sale_proceeds,auction_expenses,interest_recovered,charges_recovered,principal_recovered,surplus,deficit,status`
- **Result for GL-0001:** `surplus = 0.50`, `deficit = 0.00`, `status = SURPLUS_REFUND_DUE`.

---

## 6. Execution & Verification

### Running the Full Simulation
```bash
python -m src.main
```

### Running the Pytest Test Suite
```bash
pytest
```
*Result:* **72 passed in ~1.03s** (100% test coverage of all valuation, pricing, interest, payments, auction, monitoring, and edge-case modules).
https://drive.google.com/drive/folders/1ZDHGnX18BJgbsopYbS6K3IzTJ-t02I9s?usp=drive_link