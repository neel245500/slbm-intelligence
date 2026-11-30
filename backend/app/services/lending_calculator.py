from typing import Dict, Any

class LendingCalculator:
    @staticmethod
    def calculate(
        quantity: float,
        lending_fee_per_share: float,
        underlying_price: float,
        tenor_days: int = 30,
        custody_charges_bps: float = 2.0,
        transaction_fee_bps: float = 5.0,
        gst_pct: float = 18.0,
        haircut_pct: float = 10.0
    ) -> Dict[str, Any]:
        """
        Calculates exact gross and net institutional lending yield and income.
        """
        tenor_days = max(1, tenor_days)
        quantity = max(0.0, quantity)
        lending_fee_per_share = max(0.0, lending_fee_per_share)
        underlying_price = max(0.01, underlying_price)

        total_market_value = round(quantity * underlying_price, 2)
        effective_collateral_value = round(total_market_value * (1.0 - (haircut_pct / 100.0)), 2)

        # Gross Income
        gross_income = round(quantity * lending_fee_per_share, 2)

        # Custody & Clearing Charges (annualised basis points on market value adjusted for tenor)
        # e.g. (Market Value * BPS / 10000) * (Tenor / 365)
        custody_charges = round((total_market_value * (custody_charges_bps / 10000.0)) * (tenor_days / 365.0), 2)
        
        # Transaction & Exchange charges (bps on gross income or nominal contract value)
        transaction_fees = round(max(50.0, gross_income * (transaction_fee_bps / 100.0)), 2) if gross_income > 0 else 0.0

        # GST on fees
        taxable_fees = custody_charges + transaction_fees
        gst_amount = round(taxable_fees * (gst_pct / 100.0), 2)

        total_deductions = round(custody_charges + transaction_fees + gst_amount, 2)
        estimated_net_income = round(max(0.0, gross_income - total_deductions), 2)

        # Annualised Yield (%) = (Lending Fee / Underlying Price) * (365 / Tenor) * 100
        annualised_yield = round(((lending_fee_per_share / underlying_price) * (365.0 / tenor_days)) * 100.0, 2)

        return {
            "quantity": quantity,
            "underlying_price": underlying_price,
            "total_market_value": total_market_value,
            "effective_collateral_value": effective_collateral_value,
            "lending_fee_per_share": lending_fee_per_share,
            "gross_income": gross_income,
            "custody_charges": custody_charges,
            "transaction_fees": transaction_fees,
            "gst_amount": gst_amount,
            "total_deductions": total_deductions,
            "estimated_net_income": estimated_net_income,
            "annualised_yield_pct": annualised_yield,
            "tenor_days": tenor_days,
            "disclaimer": "Expected lending income is an estimate based on current market parameters and is not guaranteed. Final returns depend on order matching, tenure, borrower recall, and prevailing clearing corporation charges."
        }
