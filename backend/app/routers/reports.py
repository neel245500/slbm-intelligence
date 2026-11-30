import io
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from app.database import get_db
from app.models.client import Client
from app.models.portfolio import ClientHolding
from app.models.market import UnderlyingMarketSnapshot, SlbmContract, SlbmMarketSnapshot
from app.models.opportunity import Opportunity, LiquidityMetric
from app.models.alert import Alert
from app.services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["Reporting"])

@router.get("/download")
async def download_report(
    report_type: str = Query(..., description="One of: client_portfolio, client_opportunity, series_b, liquidity, movement, lending_income, monthly_performance"),
    format: str = Query("excel", description="excel or pdf"),
    client_id: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    format = format.lower()
    report_type = report_type.lower()

    if report_type == "client_portfolio":
        if format == "excel":
            buf = await ReportService.generate_client_portfolio_excel(db, client_id)
            return StreamingResponse(
                buf,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={"Content-Disposition": "attachment; filename=Client_Portfolio_Report.xlsx"}
            )
        else:
            # Generate PDF
            query = select(ClientHolding, Client).join(Client, ClientHolding.client_id == Client.id)
            if client_id:
                query = query.where(Client.id == client_id)
            res = await db.execute(query)
            data_rows = []
            for h, c in res.all():
                data_rows.append([c.client_code, c.name, h.symbol, f"{h.quantity:,.0f}", f"{h.available_quantity:,.0f}", f"₹{h.average_purchase_price:,.2f}"])
            buf = await ReportService.generate_pdf_report(
                title="Client Portfolio Holdings Report",
                headers=["Client Code", "Client Name", "Symbol", "Total Shares", "Available Shares", "Avg Price"],
                data_rows=data_rows
            )
            return StreamingResponse(
                buf,
                media_type="application/pdf",
                headers={"Content-Disposition": "attachment; filename=Client_Portfolio_Report.pdf"}
            )

    elif report_type in ["client_opportunity", "series_b"]:
        series = "B" if report_type == "series_b" else None
        if format == "excel":
            buf = await ReportService.generate_opportunity_excel(db, series_filter=series)
            return StreamingResponse(
                buf,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={"Content-Disposition": f"attachment; filename=SLBM_{'Series_B_' if series else ''}Opportunity_Report.xlsx"}
            )
        else:
            query = select(Opportunity, Client, SlbmContract).join(
                Client, Opportunity.client_id == Client.id
            ).join(
                SlbmContract, Opportunity.contract_id == SlbmContract.contract_id
            )
            if series:
                query = query.where(SlbmContract.contract_series == series)
            res = await db.execute(query)
            data_rows = []
            for opp, client, contract in res.all():
                data_rows.append([
                    client.client_code, opp.symbol, contract.contract_series,
                    f"{opp.suggested_lending_qty:,.0f}", f"₹{opp.lending_fee:,.2f}",
                    f"{opp.annualised_yield:.2f}%", f"₹{opp.expected_gross_income:,.0f}",
                    opp.liquidity_category.value
                ])
            buf = await ReportService.generate_pdf_report(
                title=f"SLBM {'Series B ' if series else ''}Opportunity Report",
                headers=["Client", "Symbol", "Series", "Suggested Qty", "Lending Fee", "Yield", "Gross Income", "Liquidity"],
                data_rows=data_rows
            )
            return StreamingResponse(
                buf,
                media_type="application/pdf",
                headers={"Content-Disposition": f"attachment; filename=SLBM_{'Series_B_' if series else ''}Opportunity_Report.pdf"}
            )

    elif report_type == "movement":
        # Underlying Movement Report
        query = select(Alert, Client).join(Client, Alert.client_id == Client.id).order_by(desc(Alert.created_at)).limit(200)
        res = await db.execute(query)
        data_rows = []
        for a, c in res.all():
            data_rows.append([
                a.created_at.strftime("%Y-%m-%d %H:%M"),
                c.client_code, a.symbol, a.severity.value,
                f"{'+' if a.movement_pct > 0 else ''}{a.movement_pct:.2f}%",
                f"₹{a.current_underlying_ltp:,.2f}", f"₹{a.slbm_ltp:,.2f}", f"{a.annualised_yield:.2f}%"
            ])

        buf = await ReportService.generate_pdf_report(
            title="Underlying Price Movement & Alert Report",
            headers=["Time", "Client", "Symbol", "Severity", "Movement", "Underlying LTP", "SLBM LTP", "Yield"],
            data_rows=data_rows
        )
        return StreamingResponse(
            buf,
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=Underlying_Movement_Report.pdf"}
        )

    else:
        # Generic export fallback
        buf = await ReportService.generate_client_portfolio_excel(db, client_id)
        return StreamingResponse(
            buf,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=SLBM_Report.xlsx"}
        )
