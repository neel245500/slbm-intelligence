import io
import re
from datetime import datetime, timezone
from typing import List, Dict, Any, Tuple
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.models.client import Client, ClientStatus
from app.models.portfolio import PortfolioUpload, UploadStatus, ClientHolding, HoldingHistory
from app.models.market import Security
from app.schemas.portfolio import PortfolioUploadPreviewRow, HoldingDiffItem

COLUMN_SYNONYMS = {
    "client_code": [
        "client id", "client_id", "client code", "client_code", "client", "account",
        "account no", "account_no", "ucc", "party code", "party_code"
    ],
    "client_name": [
        "client name", "client_name", "party name", "account name", "investor name", "name"
    ],
    "symbol": [
        "symbol", "stock", "stock symbol", "scrip", "security", "ticker", "instrument"
    ],
    "isin": [
        "isin", "isin number", "isin code", "isin_code"
    ],
    "quantity": [
        "quantity", "qty", "total quantity", "total_quantity", "total shares", "shares held", "holding qty"
    ],
    "available_quantity": [
        "available quantity", "available_quantity", "available qty", "free quantity", "free shares",
        "lendable quantity", "lending qty", "available for lending", "unencumbered qty"
    ],
    "average_purchase_price": [
        "average purchase price", "average_purchase_price", "avg price", "avg_price", "buy price",
        "purchase price", "cost price", "avg cost", "acquisition price"
    ]
}

class ExcelService:
    @staticmethod
    def detect_column_mapping(columns: List[str]) -> Dict[str, str]:
        mapping = {}
        cleaned_columns = {c: re.sub(r'[^a-zA-Z0-9]', ' ', str(c)).strip().lower() for c in columns}
        
        for standard_key, synonyms in COLUMN_SYNONYMS.items():
            for orig_col, cleaned_col in cleaned_columns.items():
                if cleaned_col in synonyms or any(s in cleaned_col for s in synonyms):
                    if standard_key not in mapping.values():
                        mapping[orig_col] = standard_key
                        break

        # Fallbacks for exact or partial matches
        for orig_col, cleaned in cleaned_columns.items():
            if orig_col not in mapping:
                if "client" in cleaned and "client_code" not in mapping.values():
                    mapping[orig_col] = "client_code"
                elif ("sym" in cleaned or "scrip" in cleaned) and "symbol" not in mapping.values():
                    mapping[orig_col] = "symbol"
                elif ("avail" in cleaned or "free" in cleaned) and "available_quantity" not in mapping.values():
                    mapping[orig_col] = "available_quantity"
                elif ("qty" in cleaned or "quant" in cleaned) and "quantity" not in mapping.values():
                    mapping[orig_col] = "quantity"
                elif ("price" in cleaned or "cost" in cleaned) and "average_purchase_price" not in mapping.values():
                    mapping[orig_col] = "average_purchase_price"

        return mapping

    @classmethod
    def read_file_to_df(cls, file_content: bytes, filename: str) -> pd.DataFrame:
        filename_lower = filename.lower()
        if filename_lower.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(file_content))
        elif filename_lower.endswith((".xlsx", ".xls")):
            df = pd.read_excel(io.BytesIO(file_content))
        else:
            raise ValueError("Unsupported file format. Please upload XLSX, XLS, or CSV.")
        
        df = df.dropna(how="all")
        return df

    @classmethod
    async def preview_upload(
        cls,
        file_content: bytes,
        filename: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        df = cls.read_file_to_df(file_content, filename)
        detected_columns = [str(c) for c in df.columns]
        mapping = cls.detect_column_mapping(detected_columns)
        
        # Check required columns
        has_client = "client_code" in mapping.values()
        has_symbol = "symbol" in mapping.values()
        has_qty = "quantity" in mapping.values()
        
        preview_rows: List[PortfolioUploadPreviewRow] = []
        valid_count = 0
        invalid_count = 0

        # Invert mapping to find source col for each standard field
        col_for_key = {v: k for k, v in mapping.items()}

        # Fetch known clients and securities for validation hints
        clients_res = await db.execute(select(Client.client_code))
        known_client_codes = set(clients_res.scalars().all())

        securities_res = await db.execute(select(Security.symbol))
        known_symbols = set(securities_res.scalars().all())

        seen_keys = set()

        for idx, row in df.head(100).iterrows(): # Preview up to 100 rows
            row_num = idx + 1
            client_code = str(row[col_for_key["client_code"]]).strip() if has_client and pd.notna(row[col_for_key["client_code"]]) else ""
            client_name = str(row[col_for_key["client_name"]]).strip() if "client_name" in col_for_key and pd.notna(row[col_for_key["client_name"]]) else None
            symbol = str(row[col_for_key["symbol"]]).strip().upper() if has_symbol and pd.notna(row[col_for_key["symbol"]]) else ""
            isin = str(row[col_for_key["isin"]]).strip().upper() if "isin" in col_for_key and pd.notna(row[col_for_key["isin"]]) else None

            # Quantities
            raw_qty = row[col_for_key["quantity"]] if has_qty and pd.notna(row[col_for_key["quantity"]]) else 0
            raw_avail = row[col_for_key["available_quantity"]] if "available_quantity" in col_for_key and pd.notna(row[col_for_key["available_quantity"]]) else raw_qty
            raw_price = row[col_for_key["average_purchase_price"]] if "average_purchase_price" in col_for_key and pd.notna(row[col_for_key["average_purchase_price"]]) else 0.0

            try:
                qty = float(raw_qty)
                avail_qty = float(raw_avail)
                price = float(raw_price)
            except (ValueError, TypeError):
                qty, avail_qty, price = 0.0, 0.0, 0.0

            # Validation checks
            status = "VALID"
            messages = []

            if not client_code:
                status = "ERROR"
                messages.append("Missing Client ID/Code.")
            elif client_code not in known_client_codes:
                messages.append("New client (will be created automatically).")

            if not symbol:
                status = "ERROR"
                messages.append("Missing stock symbol.")
            elif known_symbols and symbol not in known_symbols:
                messages.append("Symbol not currently in master index (will be added).")

            if qty <= 0:
                status = "ERROR"
                messages.append("Quantity must be greater than zero.")

            if avail_qty > qty:
                status = "WARNING"
                avail_qty = qty
                messages.append(f"Available quantity ({raw_avail}) exceeded total shares; capped to {qty}.")

            # Duplicate check
            key = (client_code, symbol)
            if key in seen_keys:
                status = "WARNING"
                messages.append("Duplicate holding row for this client and symbol in file.")
            else:
                seen_keys.add(key)

            if status == "VALID":
                valid_count += 1
            elif status == "WARNING":
                valid_count += 1
            else:
                invalid_count += 1

            preview_rows.append(
                PortfolioUploadPreviewRow(
                    row_number=row_num,
                    client_code=client_code,
                    client_name=client_name,
                    symbol=symbol,
                    isin=isin,
                    quantity=qty,
                    available_quantity=avail_qty,
                    average_purchase_price=price,
                    validation_status=status,
                    validation_message="; ".join(messages) if messages else "Record verified."
                )
            )

        can_proceed = has_client and has_symbol and has_qty and (valid_count > 0)

        return {
            "total_rows": len(df),
            "valid_rows": valid_count,
            "invalid_rows": invalid_count,
            "detected_columns": detected_columns,
            "column_mapping": mapping,
            "preview_rows": preview_rows,
            "can_proceed": can_proceed
        }

    @classmethod
    async def process_and_save_upload(
        cls,
        file_content: bytes,
        filename: str,
        user_id: str,
        db: AsyncSession,
        custom_mapping: Dict[str, str] = None
    ) -> Tuple[PortfolioUpload, List[HoldingDiffItem]]:
        df = cls.read_file_to_df(file_content, filename)
        detected_columns = [str(c) for c in df.columns]
        mapping = custom_mapping or cls.detect_column_mapping(detected_columns)
        
        col_for_key = {v: k for k, v in mapping.items()}
        if "client_code" not in col_for_key or "symbol" not in col_for_key or "quantity" not in col_for_key:
            raise ValueError("Mapping must contain client_code, symbol, and quantity.")

        # Create Upload Record
        upload = PortfolioUpload(
            uploaded_by=user_id,
            filename=filename,
            file_format="CSV" if filename.lower().endswith(".csv") else "XLSX",
            status=UploadStatus.PROCESSING,
            total_rows=len(df)
        )
        db.add(upload)
        await db.commit()
        await db.refresh(upload)

        diffs: List[HoldingDiffItem] = []
        valid_rows = 0
        error_count = 0
        clients_affected = set()

        for _, row in df.iterrows():
            try:
                raw_code = str(row[col_for_key["client_code"]]).strip() if pd.notna(row[col_for_key["client_code"]]) else ""
                raw_name = str(row[col_for_key["client_name"]]).strip() if "client_name" in col_for_key and pd.notna(row[col_for_key["client_name"]]) else None
                raw_symbol = str(row[col_for_key["symbol"]]).strip().upper() if pd.notna(row[col_for_key["symbol"]]) else ""
                raw_isin = str(row[col_for_key["isin"]]).strip().upper() if "isin" in col_for_key and pd.notna(row[col_for_key["isin"]]) else None

                qty = float(row[col_for_key["quantity"]]) if pd.notna(row[col_for_key["quantity"]]) else 0.0
                avail_qty = float(row[col_for_key["available_quantity"]]) if "available_quantity" in col_for_key and pd.notna(row[col_for_key["available_quantity"]]) else qty
                price = float(row[col_for_key["average_purchase_price"]]) if "average_purchase_price" in col_for_key and pd.notna(row[col_for_key["average_purchase_price"]]) else 0.0

                if not raw_code or not raw_symbol or qty <= 0:
                    error_count += 1
                    continue

                if avail_qty > qty:
                    avail_qty = qty

                # Ensure client exists
                client_stmt = select(Client).where(Client.client_code == raw_code)
                client_res = await db.execute(client_stmt)
                client = client_res.scalars().first()
                if not client:
                    client = Client(
                        client_code=raw_code,
                        name=raw_name or f"Client {raw_code}",
                        status=ClientStatus.ACTIVE
                    )
                    db.add(client)
                    await db.flush()

                clients_affected.add(client.client_code)

                # Ensure Security exists
                sec_stmt = select(Security).where(Security.symbol == raw_symbol)
                sec_res = await db.execute(sec_stmt)
                sec = sec_res.scalars().first()
                if not sec:
                    sec = Security(
                        symbol=raw_symbol,
                        isin=raw_isin or f"INE{raw_symbol[:6]}01",
                        name=f"{raw_symbol} Limited",
                        is_slbm_eligible=True
                    )
                    db.add(sec)
                    await db.flush()

                # Check existing holding for client and symbol
                holding_stmt = select(ClientHolding).where(
                    and_(ClientHolding.client_id == client.id, ClientHolding.symbol == raw_symbol)
                )
                holding_res = await db.execute(holding_stmt)
                holding = holding_res.scalars().first()

                prev_qty = 0.0
                prev_avail = 0.0

                if holding:
                    prev_qty = holding.quantity
                    prev_avail = holding.available_quantity
                    holding.quantity = qty
                    holding.available_quantity = avail_qty
                    holding.average_purchase_price = price
                    if raw_isin:
                        holding.isin = raw_isin
                    holding.last_upload_id = upload.id
                    holding.updated_at = datetime.now(timezone.utc)
                else:
                    holding = ClientHolding(
                        client_id=client.id,
                        symbol=raw_symbol,
                        isin=raw_isin or (sec.isin if sec else None),
                        quantity=qty,
                        available_quantity=avail_qty,
                        average_purchase_price=price,
                        last_upload_id=upload.id
                    )
                    db.add(holding)

                # Log diff & history
                change_qty = qty - prev_qty
                change_avail = avail_qty - prev_avail
                
                history = HoldingHistory(
                    upload_id=upload.id,
                    client_id=client.id,
                    symbol=raw_symbol,
                    isin=holding.isin,
                    prev_quantity=prev_qty,
                    new_quantity=qty,
                    change_quantity=change_qty,
                    prev_available_quantity=prev_avail,
                    new_available_quantity=avail_qty
                )
                db.add(history)

                diffs.append(
                    HoldingDiffItem(
                        symbol=raw_symbol,
                        client_code=client.client_code,
                        prev_quantity=prev_qty,
                        new_quantity=qty,
                        change_quantity=change_qty,
                        prev_available_quantity=prev_avail,
                        new_available_quantity=avail_qty,
                        change_available_quantity=change_avail
                    )
                )

                valid_rows += 1

            except Exception as e:
                error_count += 1
                continue

        upload.status = UploadStatus.COMPLETED
        upload.valid_rows = valid_rows
        upload.error_count = error_count
        upload.summary_json = f'{{"clients_affected": {len(clients_affected)}, "symbols_processed": {valid_rows}}}'
        await db.commit()

        return upload, diffs

    @classmethod
    def generate_excel_template(cls) -> io.BytesIO:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "SLBM Portfolio Template"

        headers = [
            "Client ID", "Client Name", "Symbol", "ISIN",
            "Quantity", "Available Quantity", "Average Purchase Price", "Upload Date"
        ]
        
        header_fill = PatternFill(start_color="0B0F19", end_color="0B0F19", fill_type="solid")
        header_font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
        border = Border(
            left=Side(style='thin', color='374151'),
            right=Side(style='thin', color='374151'),
            top=Side(style='thin', color='374151'),
            bottom=Side(style='thin', color='374151')
        )

        ws.append(headers)
        for col_num in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_num)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = border

        # Sample institutional records
        sample_data = [
            ["CLI-001", "Acme Prime Alpha Fund", "COFORGE", "INE591G01017", 50000, 45000, 2010.50, datetime.now().strftime("%Y-%m-%d")],
            ["CLI-001", "Acme Prime Alpha Fund", "INFY", "INE009A01021", 120000, 100000, 1845.00, datetime.now().strftime("%Y-%m-%d")],
            ["CLI-002", "Nexus Global Wealth", "RELIANCE", "INE002A01018", 85000, 80000, 2920.00, datetime.now().strftime("%Y-%m-%d")],
            ["CLI-002", "Nexus Global Wealth", "TATASTEEL", "INE081A01020", 350000, 300000, 162.40, datetime.now().strftime("%Y-%m-%d")],
            ["CLI-003", "Apex Family Office", "HDFCBANK", "INE040A01034", 110000, 95000, 1680.00, datetime.now().strftime("%Y-%m-%d")],
            ["CLI-003", "Apex Family Office", "ICICIBANK", "INE090A01021", 75000, 60000, 1260.00, datetime.now().strftime("%Y-%m-%d")],
            ["CLI-004", "Vanguard Institutional PMS", "TCS", "INE467B01029", 40000, 35000, 4120.00, datetime.now().strftime("%Y-%m-%d")],
            ["CLI-004", "Vanguard Institutional PMS", "BAJFINANCE", "INE296A01024", 25000, 20000, 7150.00, datetime.now().strftime("%Y-%m-%d")],
        ]

        for row in sample_data:
            ws.append(row)

        for row in ws.iter_rows(min_row=2, max_row=len(sample_data)+1, min_col=1, max_col=len(headers)):
            for cell in row:
                cell.font = Font(name="Segoe UI", size=9)
                cell.border = border
                if cell.column in [5, 6]:
                    cell.number_format = '#,##0'
                elif cell.column == 7:
                    cell.number_format = '₹#,##0.00'

        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = openpyxl.utils.get_column_letter(col[0].column)
            ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer
