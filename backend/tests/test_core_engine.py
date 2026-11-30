import pytest
from app.services.alert_engine import AlertEngine
from app.models.alert import AlertSeverity
from app.services.liquidity_analyzer import LiquidityAnalyzer
from app.models.opportunity import LiquidityCategory
from app.services.lending_calculator import LendingCalculator
from app.services.excel_service import ExcelService

def test_alert_percentage_movement_formula():
    """
    Validates Section 8 formula:
    Change Percentage = ((Current Underlying LTP - Previous Close) / Previous Close) * 100
    Example: COFORGE Prev Close: ₹2,000, Current LTP: ₹2,025 -> +1.25% (LEVEL 2)
    """
    prev_close = 2000.0
    current_ltp = 2025.0
    change_pct = AlertEngine.calculate_change_pct(current_ltp, prev_close)
    assert change_pct == 1.25

    severity = AlertEngine.determine_severity(abs(change_pct))
    assert severity == AlertSeverity.LEVEL_2

def test_alert_threshold_levels():
    # Below threshold (< 0.50%)
    assert AlertEngine.determine_severity(0.49) is None

    # LEVEL 1: >= 0.50% and < 1.00%
    assert AlertEngine.determine_severity(0.50) == AlertSeverity.LEVEL_1
    assert AlertEngine.determine_severity(0.75) == AlertSeverity.LEVEL_1
    assert AlertEngine.determine_severity(0.99) == AlertSeverity.LEVEL_1

    # LEVEL 2: >= 1.00% and < 2.00%
    assert AlertEngine.determine_severity(1.00) == AlertSeverity.LEVEL_2
    assert AlertEngine.determine_severity(1.50) == AlertSeverity.LEVEL_2
    assert AlertEngine.determine_severity(1.99) == AlertSeverity.LEVEL_2

    # LEVEL 3: >= 2.00%
    assert AlertEngine.determine_severity(2.00) == AlertSeverity.LEVEL_3
    assert AlertEngine.determine_severity(4.50) == AlertSeverity.LEVEL_3

def test_liquidity_scoring_engine():
    """
    Validates Section 10 explainable scoring (0 to 100):
    High: 80-100, Medium: 50-79, Low: 0-49
    """
    high_res = LiquidityAnalyzer.calculate_score(
        bid_qty=60000, offer_qty=50000, spread_pct=1.5,
        slbm_vol=60000, open_pos=150000, turnover=3000000, underlying_vol=800000
    )
    assert high_res["score"] >= 80.0
    assert high_res["category"] == LiquidityCategory.HIGH

    low_res = LiquidityAnalyzer.calculate_score(
        bid_qty=500, offer_qty=400, spread_pct=18.5,
        slbm_vol=1000, open_pos=2000, turnover=50000, underlying_vol=10000
    )
    assert low_res["score"] < 50.0
    assert low_res["category"] == LiquidityCategory.LOW

def test_lending_income_calculator():
    """
    Validates Section 12 income calculations:
    Gross = Qty * Lending fee per share
    Net = Gross - (Custody charges + Transaction charges + GST)
    Annualised Yield = (Lending Fee / Price) * (365 / Tenor) * 100
    """
    res = LendingCalculator.calculate(
        quantity=50000,
        lending_fee_per_share=25.0,
        underlying_price=2000.0,
        tenor_days=30,
        custody_charges_bps=2.0,
        transaction_fee_bps=5.0,
        gst_pct=18.0,
        haircut_pct=10.0
    )
    # Gross = 50,000 * 25 = ₹1,250,000
    assert res["gross_income"] == 1250000.0
    assert res["total_market_value"] == 100000000.0 # 10 Crore
    assert res["effective_collateral_value"] == 90000000.0 # 10% haircut
    assert res["estimated_net_income"] < res["gross_income"]
    assert res["estimated_net_income"] > 0
    assert res["annualised_yield_pct"] > 0
    assert "not guaranteed" in res["disclaimer"]

def test_excel_column_detection():
    cols = ["Client ID", "Stock", "ISIN Code", "Total Shares", "Available For Lending", "Avg Cost"]
    mapping = ExcelService.detect_column_mapping(cols)
    assert mapping["Client ID"] == "client_code"
    assert mapping["Stock"] == "symbol"
    assert mapping["Total Shares"] == "quantity"
    assert mapping["Available For Lending"] == "available_quantity"
    assert mapping["Avg Cost"] == "average_purchase_price"
