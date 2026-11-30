import io
from datetime import datetime
from typing import List, Dict, Any, Optional
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from app.models.client import Client
from app.models.portfolio import ClientHolding
from app.models.market import Security, SlbmContract, SlbmMarketSnapshot, UnderlyingMarketSnapshot
from app.models.opportunity import Opportunity, LiquidityMetric
from app.models.alert import Alert

class ReportService:
    @classmethod
    async def generate_client_portfolio_excel(cls, db: AsyncSession, client_id: Optional[str] = None) -> io.BytesIO:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Client Portfolio"

        headers = ["Client Code", "Client Name", "Symbol", "ISIN", "Total Quantity", "Available Quantity", "Avg Price (₹)", "Current LTP (₹)", "Total Value (₹)"]
        ws.append(headers)

        header_fill = PatternFill(start_color="0B0F19", end_color="0B0F19", fill_type="solid")
        header_font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
        border = Border(
            left=Side(style='thin', color='E5E7EB'),
            right=Side(style='thin', color='E5E7EB'),
            top=Side(style='thin', color='E5E7EB'),
            bottom=Side(style='thin', color='E5E7EB')
        )

        for col_num in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_num)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

        query = select(ClientHolding, Client).join(Client, ClientHolding.client_id == Client.id)
        if client_id:
            query = query.where(Client.id == client_id)
        
        result = await db.execute(query)
        rows = result.all()

        for holding, client in rows:
            # Get underlying LTP
            und_res = await db.execute(
                select(UnderlyingMarketSnapshot.current_ltp)
                .where(UnderlyingMarketSnapshot.symbol == holding.symbol)
                .order_by(desc(UnderlyingMarketSnapshot.timestamp)).limit(1)
            )
            ltp = und_res.scalar_one_or_none() or holding.average_purchase_price
            val = round(holding.quantity * ltp, 2)

            ws.append([
                client.client_code,
                client.name,
                holding.symbol,
                holding.isin or "N/A",
                holding.quantity,
                holding.available_quantity,
                holding.average_purchase_price,
                ltp,
                val
            ])

        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = openpyxl.utils.get_column_letter(col[0].column)
            ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer

    @classmethod
    async def generate_opportunity_excel(cls, db: AsyncSession, series_filter: Optional[str] = None) -> io.BytesIO:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = f"SLBM {'Series ' + series_filter if series_filter else 'All'} Opportunities"

        headers = ["Client Code", "Client Name", "Symbol", "Contract ID", "Series", "Expiry", "Avail Qty", "Suggested Qty", "Lending Fee (₹)", "Yield (%)", "Gross Income (₹)", "Net Income (₹)", "Liquidity"]
        ws.append(headers)

        header_fill = PatternFill(start_color="0B0F19", end_color="0B0F19", fill_type="solid")
        header_font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")

        for col_num in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_num)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

        query = select(Opportunity, Client, SlbmContract).join(
            Client, Opportunity.client_id == Client.id
        ).join(
            SlbmContract, Opportunity.contract_id == SlbmContract.contract_id
        )

        if series_filter:
            query = query.where(SlbmContract.contract_series == series_filter)

        res = await db.execute(query)
        rows = res.all()

        for opp, client, contract in rows:
            ws.append([
                client.client_code,
                client.name,
                opp.symbol,
                opp.contract_id,
                contract.contract_series,
                contract.expiry_date.strftime("%Y-%m-%d"),
                opp.client_available_qty,
                opp.suggested_lending_qty,
                opp.lending_fee,
                opp.annualised_yield,
                opp.expected_gross_income,
                opp.estimated_net_income,
                opp.liquidity_category.value
            ])

        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = openpyxl.utils.get_column_letter(col[0].column)
            ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer

    @classmethod
    async def generate_pdf_report(cls, title: str, headers: List[str], data_rows: List[List[Any]]) -> io.BytesIO:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=landscape(letter), leftMargin=30, rightMargin=30, topMargin=30, bottomMargin=30)
        elements = []

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'TitleStyle',
            parent=styles['Heading1'],
            fontSize=16,
            textColor=colors.HexColor('#0B0F19'),
            spaceAfter=10
        )
        subtitle_style = ParagraphStyle(
            'SubTitleStyle',
            parent=styles['Normal'],
            fontSize=9,
            textColor=colors.HexColor('#6B7280'),
            spaceAfter=15
        )

        elements.append(Paragraph(f"<b>SLBM INTELLIGENCE</b> — {title}", title_style))
        elements.append(Paragraph(f"Generated: {datetime.now().strftime('%d %b %Y, %H:%M:%S UTC')} | Institutional Portfolio Analysis", subtitle_style))

        # Format Table Data
        table_content = [headers]
        for row in data_rows:
            table_content.append([str(item) for item in row])

        t = Table(table_content, repeatRows=1)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0B0F19')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
            ('TOPPADDING', (0, 0), (-1, 0), 6),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F9FAFB')]),
        ]))

        elements.append(t)
        doc.build(elements)
        buffer.seek(0)
        return buffer
