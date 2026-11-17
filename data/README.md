# PS-019 – Gold Loan Engine with LTV Monitoring, Purity Valuation and Auction — Sample Data Pack

Prepared by 10 SECONDS for Team T021.

## Files

| File | What it holds | Row count |
|---|---|---|
| `gold_prices.csv` | 22K price per gram for 60 calendar days (2026-08-01 .. 2026-09-29) | 60 data rows |
| `holidays.csv` | Holidays (weekends are also non-business days) | 3 data rows |
| `customers.csv` | 10 borrowers | 10 data rows |
| `packets.csv` | 14 pledge packets | 14 data rows |
| `items.csv` | Ornaments per packet with gross weight, stone weight and purity | 43 data rows |
| `opening_loans.csv` | Loans already running on 2026-08-01 | 8 data rows |
| `commands.txt` | Sanctions, payments, top-up, part release, gold addition, renewal, auctions and prints | 82 command lines (excluding comments) |

Row numbers quoted below are 1-based data-row numbers (the header is row 0). Line numbers for `commands.txt` are physical line numbers including comment lines.

## Column reference

Conventions: dates `YYYY-MM-DD`; timestamps `YYYY-MM-DD HH:MM:SS` (24h, IST, no timezone suffix); money in Rs as plain decimals with 2 places (no commas, no symbol); percentages as plain numbers (12.5 means 12.5%); booleans `true`/`false`; IDs uppercase with a fixed prefix.

### `gold_prices.csv`

| Column | Type | Units / format | Allowed values | Notes |
|---|---|---|---|---|
| price_date | date | — | — | every calendar day |
| price_22k_per_gram | decimal | Rs per gram | — | — |

### `holidays.csv`

| Column | Type | Units / format | Allowed values | Notes |
|---|---|---|---|---|
| holiday_date | date | — | — | — |
| description | string | — | — | — |

### `customers.csv`

| Column | Type | Units / format | Allowed values | Notes |
|---|---|---|---|---|
| customer_id | string | CUS-nnn | — | — |
| customer_name | string | — | — | — |
| mobile | string | 10 digits | — | — |
| city | string | — | — | — |
| kyc_ref | string | masked | — | — |

### `packets.csv`

| Column | Type | Units / format | Allowed values | Notes |
|---|---|---|---|---|
| packet_id | string | PKT-nnn | — | — |
| customer_id | string | — | customers.csv | — |
| received_date | date | — | — | — |
| branch | string | — | — | — |

### `items.csv`

| Column | Type | Units / format | Allowed values | Notes |
|---|---|---|---|---|
| item_id | string | ITM-nnnn | — | — |
| packet_id | string | — | packets.csv | — |
| description | string | — | — | — |
| gross_weight_g | decimal | g, 3 dp | — | — |
| stone_weight_g | decimal | g, 3 dp | — | net = (gross − stone) × 0.98, rounded to 3 dp |
| purity_karat | int | karat | 14, 18, 20, 22 | below 18 not accepted |
| pledged_on | date | — | — | items added later (ADD_GOLD) carry their own date |

### `opening_loans.csv`

| Column | Type | Units / format | Allowed values | Notes |
|---|---|---|---|---|
| loan_id | string | GL-nnnn | — | — |
| packet_id | string | — | packets.csv | — |
| customer_id | string | — | — | — |
| scheme | enum | — | BULLET_6M, MONTHLY_12M, BULLET_12M | — |
| sanction_date | date | — | — | — |
| principal | decimal | Rs | — | outstanding principal on 2026-08-01 |
| rate_pct | decimal | % p.a. | — | fixed for the loan |
| avg_price_at_sanction | decimal | Rs/g | — | 30-day average used at sanction |
| valuation_at_sanction | decimal | Rs | — | — |
| interest_paid_upto | date | — | — | interest accrues from this date |
| maturity_date | date | — | — | — |
| status | enum | — | ACTIVE, OVERDUE | — |

## Command file format

`commands.txt` holds one command per line in the form `COMMAND_NAME|arg1|arg2|...`. Commands must be processed strictly in file order. Lines starting with `#` are comments and blank lines are ignored. Every command used in this pack:

| Command | Arguments (in order) | Meaning |
|---|---|---|
| `LOAD_GOLD_PRICES` | `file` |  |
| `LOAD_HOLIDAYS` | `file` |  |
| `LOAD_CUSTOMERS` | `file` |  |
| `LOAD_PACKETS` | `file` |  |
| `LOAD_ITEMS` | `file` |  |
| `LOAD_OPENING_LOANS` | `file` |  |
| `SANCTION` | `loan_id|packet_id|scheme|amount_or_MAX|date` | New loan; MAX = 75% of valuation, floored to the rupee |
| `PAYMENT` | `loan_id|date|amount_or_INTEREST_DUE_or_FULL` | Appropriated: overdue-interest penalty → interest → charges → principal |
| `TOP_UP` | `loan_id|date|amount_or_MAX` | Only if current LTV ≤ 60.00%; MAX brings LTV to 70% |
| `PART_RELEASE` | `loan_id|date|item_ids (;-separated, in request order)` | Each item released only if post-release LTV ≤ 75% |
| `ADD_GOLD` | `loan_id|date|item_id` | Add a pledged item (listed in items.csv) to the loan's packet |
| `RENEW` | `loan_id|date` | Renew a BULLET loan at maturity |
| `AUCTION` | `loan_id|date|sale_proceeds` | Auction sale and settlement |
| `PRINT_STATEMENT` | `loan_id|as_of_date` |  |
| `PRINT_PLEDGE_CARD` | `loan_id` |  |
| `PRINT_AUCTION_NOTICE` | `loan_id` |  |

## Planted scenarios

Every edge case in the brief, mapped to the exact record where it occurs, followed by extra traps.

- **EC-01 Purity exactly 18K**
  - Packet PKT-010 (GL-NEW2): ITM-0033 is exactly 18K → accepted at factor 0.818; ITM-0034 is 14K → not accepted (excluded from valuation, stays in the packet) — `items.csv rows 33, 34; commands.txt line 9`
- **EC-02 LTV above 75% on 2 business days separated by a holiday**
  - GL-0005 (MONTHLY_12M): LTV at the day's price is above 75% on Thu 2026-08-27, Mon 2026-08-31 and Tue 2026-09-01; Fri 2026-08-28 is a holiday (not a business day, not counted, does not break the run) → MARGIN_CALL on 2026-09-01 (3rd consecutive business day). PAYMENT of 60,000 on 2026-09-04 cures it — `gold_prices.csv 2026-08-26 .. 2026-09-01; holidays.csv 2026-08-28; commands.txt line 21`
- **EC-03 Top-up request at LTV 60.00%**
  - GL-NEW3 sanctioned 2026-08-20 at ~61% LTV; on 2026-09-15 the day's price (9265.05) makes current LTV exactly 60.00% → TOP_UP MAX allowed (≤ 60%); the top-up brings LTV to 70% as a separate loan line at the rate band for 70% — `gold_prices.csv 2026-09-15; commands.txt line 27`
- **EC-04 Margin call cured on day 7 by adding gold valued at exactly the shortfall**
  - GL-0003 (BULLET_12M) gets a MARGIN_CALL on 2026-09-01 (same dip). On 2026-09-08 = day 7 the customer adds ITM-0038 (4.029 g, 22K), valued at the day's price at exactly the shortfall → LTV back to exactly 75.00% → cured (not above 75%) — `items.csv row 38; commands.txt line 24`
- **EC-05 Payment on day 90 before auction run**
  - GL-0002 (BULLET_6M) matured 2026-07-01 and is OVERDUE (reminders +7/+30/+60, notice on 2026-09-14). On 2026-09-29 = maturity + 90 days the full PAYMENT comes before the AUCTION command of that day → auction stopped (AUCTION rejected) — `opening_loans.csv GL-0002; commands.txt lines 33, 34`
- **EC-06 Auction proceeds leaving surplus of Rs 0.50**
  - GL-0001 (BULLET_6M, matured 2026-06-04, LTV above 75% throughout the window, so it is also under MARGIN_CALL): AUCTION on 2026-09-02 (maturity 2026-06-04 + 90 days) for 1148768.89 (reserve 1090893.26); expenses 500 + 1% = 11987.69; dues = principal 1001940.00 + interest to maturity 89927.55 + interest after maturity 44469.67 + 2% p.a. on the unpaid interest 443.48 = 1136780.70 → surplus exactly 0.50 → refunded — `commands.txt line 19`
- **EC-07 Part-release of the heaviest item first**
  - GL-0006: PART_RELEASE requests ITM-0014 (the heaviest, 72.450 g haram) and then ITM-0016 (ring). Releasing the haram first would push LTV above 75% → not released; the ring passes the check → released (Rs 100 + GST) — `items.csv rows 14, 16; commands.txt line 30`
- **EC-08 30-day average when price history has fewer than 30 days**
  - GL-NEW1 sanctioned on 2026-08-12: only 12 days of price history (from 2026-08-01) → the 30-day average is the average of the 12 available days = 9074.86 — `gold_prices.csv rows 1-12; commands.txt line 13`
- **Extra traps (not in the brief, but realistic):**
  - GL-0004 (BULLET_6M) matures 2026-08-10: interest paid in full and LTV ≤ 75% at the day's price → RENEW allowed, new rate band by the new LTV — `commands.txt lines 10, 12`
  - GL-0008: interest billed 2026-08-05 paid on 2026-08-20 → 15 days late → 2% p.a. additional on the unpaid interest only — `commands.txt line 17`
  - SANCTION of 9,999 → rejected (minimum 10,000) — `commands.txt line 18`
  - CUS-010 already owes 4809766.00 on GL-0007 → a new 3,00,000 loan would exceed Rs 50 lakh per customer → rejected — `commands.txt line 20`
  - PAYMENT on an unknown loan GL-9999 → error line — `commands.txt line 31`

## What is NOT in this pack

Expected outputs are not provided for this set. Validate your engine with your own test suite against the rules in your brief (BR-01 … BR-12). A separate hidden input set with the same schema will be used at final evaluation; outputs are compared field-for-field, so follow the column formats above exactly in your own output.

## Output format expected at evaluation

Produce these CSV files (header row, same conventions as above, rows sorted as stated). Where the brief is silent on a format detail the choice below is binding for evaluation.

### `pledge_cards.csv`

One row per loan.

Columns, in order: `loan_id`, `packet_id`, `accepted_items`, `net_weight_g`, `fine_weight_g`, `avg_price`, `valuation`, `eligible_amount`, `principal`, `ltv_pct`, `rate_pct`, `processing_fee`, `valuation_charge`, `gst`

### `daily_ltv.csv`

One row per active loan per business day.

Columns, in order: `date`, `loan_id`, `principal`, `accrued_interest`, `market_value`, `ltv_pct`, `above_75_streak`, `flag`

### `statements.csv`

One row per PRINT_STATEMENT.

Columns, in order: `loan_id`, `as_of_date`, `principal`, `accrued_interest`, `penal_interest`, `charges_due`, `status`, `margin_call_date`, `next_action_date`

### `auction_settlements.csv`

One row per AUCTION.

Columns, in order: `loan_id`, `auction_date`, `reserve_price`, `sale_proceeds`, `auction_expenses`, `interest_recovered`, `charges_recovered`, `principal_recovered`, `surplus`, `deficit`, `status`

Binding choices: 30-day average on date D = mean of the gold_prices rows dated D−29 … D (fewer if the history is shorter), rounded to 2 dp. Fine weight = net × purity factor. LTV % = (principal + accrued) / (fine weight × price) × 100 rounded to 2 dp; 'above 75%' means > 75.00. Accrued interest = principal × rate × days / 365 since interest_paid_upto, to paisa. BULLET dues at auction = principal + interest to maturity + interest after maturity (same rate) + 2% p.a. on the unpaid maturity interest from maturity. Auction expenses = 500 + 1% of proceeds (to paisa), deducted first. A margin call is raised at end of the 3rd consecutive business day above 75%; it is cured when LTV is ≤ 75.00% by end of margin-call date + 7 days. `flag` NONE, ABOVE_75, MARGIN_CALL.
