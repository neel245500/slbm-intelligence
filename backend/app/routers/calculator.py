from fastapi import APIRouter
from app.schemas.calculator import LendingIncomeCalculateRequest, LendingIncomeCalculateResponse
from app.services.lending_calculator import LendingCalculator

router = APIRouter(prefix="/calculator", tags=["Lending Income Calculator"])

@router.post("/calculate", response_model=LendingIncomeCalculateResponse)
async def calculate_lending_income(req: LendingIncomeCalculateRequest):
    result = LendingCalculator.calculate(
        quantity=req.quantity,
        lending_fee_per_share=req.lending_fee,
        underlying_price=req.underlying_price,
        tenor_days=req.tenor_days,
        custody_charges_bps=req.custody_charges_bps or 2.0,
        transaction_fee_bps=req.transaction_fee_bps or 5.0,
        gst_pct=req.gst_pct or 18.0,
        haircut_pct=req.haircut_pct or 10.0
    )
    return LendingIncomeCalculateResponse(
        symbol=req.symbol.upper(),
        **result
    )
