
from decimal import Decimal
from datetime import date
import pandas as pd
import pytest

from src.auction import settle_auction, calculate_reserve_price
from src.gold_valuation import (
    calculate_packet_valuation,
    calculate_net_weight,
    calculate_fine_weight,
    calculate_average_price,
)
from src.loan_sanction import sanction_loan
from src.interest import calculate_simple_interest, calculate_late_penalty
from src.ltv_monitor import update_ltv_monitoring, cure_margin_call, calculate_ltv
from src.top_up import calculate_top_up
from src.part_release import process_part_release
from src.data_loader import load_datasets
from src.command_processor import process_commands
from src.report_generator import generate_reports, OUTPUT_DIR


def test_auction_exactly_fifty_paise_surplus():
    result = settle_auction(
        current_gold_value=100000,
        sale_proceeds=85000,
        outstanding_interest=10000,
        outstanding_charges=5000,
        outstanding_principal=68649.50,
        auction_date="2026-09-01"
    )

    assert result["surplus_refund"] == Decimal("0.50")
    assert result["surplus"] == Decimal("0.50")
    assert result["deficit"] == Decimal("0.00")
    assert result["status"] == "SURPLUS_REFUND_DUE"


def test_ec01_purity_18k_accepted_14k_rejected():
    """EC-01: 18K purity accepted at factor 0.818; 14K excluded from valuation."""
    datasets = load_datasets()
    val = calculate_packet_valuation(
        "PKT-010",
        datasets["Items"],
        datasets["Gold Prices"],
        "2026-08-06"
    )
    assert "ITM-0033" in val["accepted_items"]
    assert "ITM-0034" in val["rejected_items"]
    assert "ITM-0034" not in val["accepted_items"]
    # Check 18K conversion factor
    net = calculate_net_weight(15.640, 0.0)
    fine = calculate_fine_weight(net, 18)
    assert fine == (net * Decimal("0.818")).quantize(Decimal("0.001"))


def test_ec02_consecutive_ltv_breach_across_holiday():
    """EC-02: LTV breach across holiday triggers margin call on 3rd business day; payment cures it."""
    holidays = ["2026-08-28"]
    state = {}
    # Thu 2026-08-27: business day 1 above 75%
    state = update_ltv_monitoring(state, "2026-08-27", 75.76, holidays)
    assert state["consecutive_breach_days"] == 1
    assert state["status"] == "NORMAL"

    # Fri 2026-08-28: Holiday (non-business day, does not break streak)
    state = update_ltv_monitoring(state, "2026-08-28", 75.84, holidays)
    assert state["consecutive_breach_days"] == 1

    # Sat & Sun (weekend, does not break streak)
    state = update_ltv_monitoring(state, "2026-08-29", 75.84, holidays)
    state = update_ltv_monitoring(state, "2026-08-30", 75.92, holidays)
    assert state["consecutive_breach_days"] == 1

    # Mon 2026-08-31: business day 2 above 75%
    state = update_ltv_monitoring(state, "2026-08-31", 75.93, holidays)
    assert state["consecutive_breach_days"] == 2
    assert state["status"] == "NORMAL"

    # Tue 2026-09-01: business day 3 above 75% -> MARGIN CALL!
    state = update_ltv_monitoring(state, "2026-09-01", 75.99, holidays)
    assert state["consecutive_breach_days"] == 3
    assert state["margin_call_active"] is True
    assert state["status"] == "MARGIN_CALL"

    # Cured by payment bringing LTV <= 75%
    cured_state = cure_margin_call(state, 68.73, "2026-09-04")
    assert cured_state["margin_call_active"] is False
    assert cured_state["margin_call_cured"] is True
    assert cured_state["status"] == "NORMAL"


def test_ec03_top_up_at_exact_sixty_percent_ltv():
    """EC-03: Top-up allowed when current LTV is <= 60.00% (rounded 2dp)."""
    # 457414.78 exposure on 762356.11 collateral is 60.00% LTV rounded
    result = calculate_top_up(
        loan_id="GL-NEW3",
        customer_id="CUS-008",
        current_principal=Decimal("452579.00"),
        accrued_interest=Decimal("4835.78"),
        fine_weight=Decimal("82.283"),
        current_gold_price=Decimal("9265.05"),
        scheme="BULLET_6M",
        requested_amount="MAX",
        total_customer_principal=Decimal("452579.00"),
        round_ltv=True
    )
    assert result["current_ltv_pct"] == Decimal("60.00")
    assert result["resulting_ltv_pct"] == Decimal("70.00")
    assert result["maximum_topup"] == Decimal("76234.50")
    assert result["rate_pct"] == Decimal("18")


def test_ec04_margin_call_cured_on_day_seven_by_adding_gold():
    """EC-04: Margin call cured on day 7 by adding gold bringing LTV <= 75.00%."""
    state = {
        "consecutive_breach_days": 3,
        "margin_call_active": True,
        "margin_call_date": "2026-09-01",
        "cure_deadline": "2026-09-08"
    }
    # Cured on exactly day 7 (2026-09-08) with LTV 75.00%
    cured = cure_margin_call(state, Decimal("75.00"), "2026-09-08")
    assert cured["margin_call_cured"] is True
    assert cured["margin_call_active"] is False


def test_ec05_payment_before_auction_in_simulation():
    """EC-05: Full payment on day 90 stops auction."""
    datasets = load_datasets()
    state = process_commands(datasets)
    gl2 = state["loans"]["GL-0002"]
    assert gl2["status"] == "CLOSED"
    assert gl2["principal"] == Decimal("0.00")
    # Verify the AUCTION command on GL-0002 was rejected
    rejected_auctions = [
        ev for ev in state["events"]
        if "AUCTION|GL-0002" in ev["command"] and not ev["success"]
    ]
    assert len(rejected_auctions) == 1
    assert "Closed loan cannot be auctioned" in rejected_auctions[0]["message"]


def test_ec06_gl0001_auction_dues_and_fifty_paise_surplus():
    """EC-06: GL-0001 auction settlement leaves surplus of exactly Rs 0.50."""
    principal = Decimal("1001940.00")
    rate = Decimal("18")
    # Pre-maturity: 2025-12-04 to 2026-06-04 = 182 days
    int_to_mat = calculate_simple_interest(principal, rate, "2025-12-04", "2026-06-04")
    assert int_to_mat == Decimal("89927.55")

    # Post-maturity: 2026-06-04 to 2026-09-02 = 90 days
    int_post_mat = calculate_simple_interest(principal, rate, "2026-06-04", "2026-09-02")
    assert int_post_mat == Decimal("44469.67")

    # Penal interest: 2% p.a. on unpaid maturity interest for 90 days
    late_penal = calculate_late_penalty(int_to_mat, "2026-06-04", "2026-09-02")
    assert late_penal == Decimal("443.48")

    total_dues = principal + int_to_mat + int_post_mat + late_penal
    assert total_dues == Decimal("1136780.70")

    # Collateral value: 151.465 * 8473.27
    collateral_val = (Decimal("151.465") * Decimal("8473.27")).quantize(Decimal("0.01"))
    reserve = calculate_reserve_price(collateral_val)
    assert reserve == Decimal("1090893.26")

    settlement = settle_auction(
        current_gold_value=collateral_val,
        sale_proceeds=Decimal("1148768.89"),
        outstanding_interest=int_to_mat + int_post_mat + late_penal,
        outstanding_charges=Decimal("0.00"),
        outstanding_principal=principal,
        auction_date="2026-09-02"
    )
    assert settlement["auction_expenses"] == Decimal("11987.69")
    assert settlement["surplus"] == Decimal("0.50")
    assert settlement["deficit"] == Decimal("0.00")
    assert settlement["status"] == "SURPLUS_REFUND_DUE"


def test_ec07_part_release_selective():
    """EC-07: Part release evaluates items in order, rejecting heavy item if LTV > 75%."""
    datasets = load_datasets()
    items = datasets["Items"]
    # GL-0006 packet PKT-005: ITM-0014 (72.450g) and ITM-0016 (5.350g)
    res = process_part_release(
        packet_id="PKT-005",
        items=items,
        requested_item_ids=["ITM-0014", "ITM-0016"],
        principal=Decimal("486160.00"),
        accrued_interest=Decimal("0.00"),
        current_gold_price=Decimal("8700.00"),
        release_date="2026-09-21"
    )
    assert len(res["released_items"]) == 1
    assert res["released_items"][0]["item_id"] == "ITM-0016"
    assert len(res["rejected_items"]) == 1
    assert res["rejected_items"][0]["item_id"] == "ITM-0014"


def test_ec08_average_price_short_history():
    """EC-08: 30-day average price with only 12 days history calculates mean of 12 days."""
    datasets = load_datasets()
    avg_price = calculate_average_price(datasets["Gold Prices"], "2026-08-12")
    # First 12 days average
    assert avg_price == Decimal("9074.87")


def test_extra_trap_sanction_minimum_and_exposure_limit():
    """Extra traps: Sanction under 10k rejected; Customer limit over 50L rejected."""
    with pytest.raises(ValueError, match="Minimum loan amount"):
        sanction_loan("CUS-001", "PKT-001", 9999, 50000, 0, "BULLET_6M")

    with pytest.raises(ValueError, match="50 lakh"):
        sanction_loan("CUS-010", "PKT-001", 300000, 500000, 4809766, "BULLET_12M")


def test_extra_trap_gl0008_late_interest_penalty():
    """Extra trap: GL-0008 interest paid 15 days late charges 2% p.a. on unpaid interest."""
    principal = Decimal("677143.00")
    rate = Decimal("15.00")
    # Billed on 2026-08-05 for 31 days (2026-07-05 to 2026-08-05)
    billed_interest = calculate_simple_interest(principal, rate, "2026-07-05", "2026-08-05")
    assert billed_interest == Decimal("8626.62")
    # 15 days late (paid on 2026-08-20)
    penal = calculate_late_penalty(billed_interest, "2026-08-05", "2026-08-20")
    assert penal == Decimal("7.09")


def test_end_to_end_simulation_and_csv_reports():
    """End-to-end simulation verification and CSV schema validation."""
    datasets = load_datasets()
    state = process_commands(datasets)
    reports = generate_reports(state)

    # 1. pledge_cards.csv
    df_pledge = pd.read_csv(reports["pledge_cards"])
    expected_pledge_cols = [
        "loan_id", "packet_id", "accepted_items", "net_weight_g", "fine_weight_g",
        "avg_price", "valuation", "eligible_amount", "principal", "ltv_pct",
        "rate_pct", "processing_fee", "valuation_charge", "gst"
    ]
    assert list(df_pledge.columns) == expected_pledge_cols
    assert len(df_pledge) == 12

    # 2. daily_ltv.csv
    df_ltv = pd.read_csv(reports["daily_ltv"])
    expected_ltv_cols = [
        "date", "loan_id", "principal", "accrued_interest", "market_value",
        "ltv_pct", "above_75_streak", "flag"
    ]
    assert list(df_ltv.columns) == expected_ltv_cols
    assert set(df_ltv["flag"].unique()).issubset({"NONE", "ABOVE_75", "MARGIN_CALL"})
    # Verify no weekends in daily_ltv
    for dt in df_ltv["date"].unique():
        d = date.fromisoformat(dt)
        assert d.weekday() < 5, f"Weekend found in daily_ltv: {dt}"

    # 3. statements.csv
    df_stmt = pd.read_csv(reports["statements"])
    expected_stmt_cols = [
        "loan_id", "as_of_date", "principal", "accrued_interest", "penal_interest",
        "charges_due", "status", "margin_call_date", "next_action_date"
    ]
    assert list(df_stmt.columns) == expected_stmt_cols
    assert len(df_stmt) == 36

    # 4. auction_settlements.csv
    df_auction = pd.read_csv(reports["auction_settlements"])
    expected_auction_cols = [
        "loan_id", "auction_date", "reserve_price", "sale_proceeds", "auction_expenses",
        "interest_recovered", "charges_recovered", "principal_recovered", "surplus",
        "deficit", "status"
    ]
    assert list(df_auction.columns) == expected_auction_cols
    assert len(df_auction) == 1
    assert Decimal(str(df_auction.iloc[0]["surplus"])) == Decimal("0.50")
    assert Decimal(str(df_auction.iloc[0]["deficit"])) == Decimal("0.00")

