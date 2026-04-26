"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                            OPEX MANAGER v3.0.0                                ║
║                                                                                ║
║  Project Architect & Lead Developer: Gagan Sharma                            ║
║  Copyright © 2026 Gagan Sharma. All Rights Reserved.                         ║
║                                                                                ║
║  This codebase was designed, architected, and implemented under the           ║
║  direction and authorship of Gagan Sharma. The system architecture,          ║
║  database design, API structure, and business logic are original works.      ║
║                                                                                ║
║  Unauthorized use, reproduction, modification, or redistribution of this      ║
║  software or any portion thereof without explicit written permission from     ║
║  Gagan Sharma is strictly prohibited and constitutes intellectual property   ║
║  infringement.                                                                ║
║                                                                                ║
║  For licensing inquiries: Contact Gagan Sharma                                ║
╚══════════════════════════════════════════════════════════════════════════════╝

SYSTEM SIGNATURE: OPEX_MANAGER_ARCHITECTED_BY_GAGAN_SHARMA_2026
"""

"""
backend/app/services/excel_import.py

Handles Excel import for both:
  - Single-FY format (legacy): columns named "Budget" / "Actual"
  - Multi-year format (Master file): columns named "FY25 Actual", "FY26 Budget", etc.

Column names are matched case-insensitively. Financial values may be in Lacs
(Lakhs) — detected from column name; if so they are multiplied ×100 000 to
store as full INR in the database.
"""
import io
import re

import pandas as pd
from sqlalchemy.orm import Session

from app.models.schemas import FYFinancials, ServiceMaster
from app.utils.config import settings
from app.utils.logger import logger

# Matches "FY25 Budget", "FY2026 Actual", "FY 27 Actuals", etc.
_FY_COL_RE = re.compile(
    r'^FY\s*(\d{2}|\d{4})\s+(Budget|Actual|Actuals?)$',
    re.IGNORECASE
)

# Maximum import file size (bytes)
_MAX_BYTES = settings.MAX_FILE_SIZE_MB * 1024 * 1024

# Magic bytes for Excel formats
_XLS_MAGIC  = b"\xD0\xCF\x11\xE0"   # .xls (OLE2 Compound Document)
_XLSX_MAGIC = b"PK\x03\x04"         # .xlsx (ZIP-based OOXML)


def _validate_excel_bytes(content: bytes) -> None:
    """Raise ValueError if content is too large or not a recognised Excel file."""
    if len(content) > _MAX_BYTES:
        raise ValueError(
            f"File size ({len(content) / 1024 / 1024:.1f} MB) exceeds the "
            f"maximum allowed size ({settings.MAX_FILE_SIZE_MB} MB)."
        )
    if not (content.startswith(_XLSX_MAGIC) or content.startswith(_XLS_MAGIC)):
        raise ValueError(
            "Invalid file format. Only .xlsx and .xls files are accepted."
        )


def _extract_fy(uid: str, default_fy: str) -> str:
    """
    Extract the fiscal year string from a UID field.

    Supported patterns (checked in order to prevent short-match shadowing):
      1. FY2024-25  → FY2024
      2. FY2025     → FY2025
      3. FY25       → FY2025

    Falls back to default_fy if nothing matches.
    """
    # 1. Range format: FY2024-25
    m = re.search(r"FY(\d{4})-\d{2}", uid, re.IGNORECASE)
    if m:
        return f"FY{m.group(1)}"

    # 2. Full 4-digit year: FY2025  (must come BEFORE 2-digit to avoid
    #    matching "FY20" from "FY2025")
    m = re.search(r"FY(\d{4})(?!\d)", uid, re.IGNORECASE)
    if m:
        return f"FY{m.group(1)}"

    # 3. Short 2-digit year: FY25
    m = re.search(r"FY(\d{2})(?!\d)", uid, re.IGNORECASE)
    if m:
        return f"FY20{m.group(1)}"

    return default_fy


def _is_empty(value) -> bool:
    """Return True if value represents a missing/empty cell."""
    if value is None:
        return True
    if pd.isna(value) if not isinstance(value, (list, dict)) else False:
        return True
    return str(value).strip().lower() in ("nan", "none", "")


def _parse_fy_columns(df_columns):
    """
    Scan column names for multi-year financial patterns.

    Detects columns like:
      "FY25 Budget"  "FY25 Actual"
      "FY26 Budget"  "FY26 Actual"
      "FY27 Budget"  "FY27 Actual"
      "FY2025 Budget"  "FY2026 Actuals"  (4-digit year also works)

    Returns:
      list of (col_name, fy_str, field_type)
        - col_name  : original column name in the DataFrame
        - fy_str    : normalised FY string, e.g. "FY2025"
        - field_type: "budget" or "actuals"
    """
    results = []
    for col in df_columns:
        m = _FY_COL_RE.match(str(col).strip())
        if m:
            yr, field = m.group(1), m.group(2).lower()
            fy_str = f"FY20{yr}" if len(yr) == 2 else f"FY{yr}"
            field_type = "actuals" if "actual" in field else "budget"
            results.append((col, fy_str, field_type))
    # Sort by FY then by field so budget comes before actuals
    results.sort(key=lambda x: (x[1], x[2]))
    return results


def _to_inr(raw_value, col_name: str) -> float:
    """
    Convert a cell value to INR (full rupees).

    If the column name contains "LAKH", "LAC", "LAKHS", or "LACS" the value
    is treated as Lakhs and multiplied by 100 000.
    If the column name starts with "FY" (multi-year format) values are
    always assumed to be in Lacs (standard convention in the Master Excel).
    """
    try:
        val = float(raw_value)
    except (ValueError, TypeError):
        return 0.0

    col_upper = str(col_name).upper()
    in_lacs = (
        any(x in col_upper for x in ("LAKH", "LAC", "LAKHS", "LACS"))
        or col_upper.startswith("FY")   # Multi-year columns are always in Lacs
    )
    return val * 100_000 if in_lacs else val


class ExcelService:
    @staticmethod
    def process_budget_import(db: Session, file_content: bytes, fy: str):
        # ── File-level validation ──────────────────────────────────────────
        _validate_excel_bytes(file_content)

        try:
            df = pd.read_excel(io.BytesIO(file_content))
            df = df.fillna("")

            # Robust Column Mapping
            def normalize(s):
                return re.sub(r'\s+', ' ', str(s)).strip().upper()

            orig_cols = {normalize(c): c for c in df.columns}
            
            def get_val(row, *aliases):
                for alias in aliases:
                    alias_norm = normalize(alias)
                    if alias_norm in orig_cols:
                        return row[orig_cols[alias_norm]]
                return ""

            # Detect multi-year columns (e.g. "FY25 Budget", "FY26 Actual")
            fy_columns = _parse_fy_columns(df.columns)
            use_multiyear = len(fy_columns) > 0

            if use_multiyear:
                logger.info(
                    f"Multi-year import detected. Columns: "
                    + ", ".join(f"{c} → {f}/{t}" for c, f, t in fy_columns)
                )
            else:
                logger.info("Single-FY import (legacy format). FY: " + fy)

            stats = {"success": 0, "failed": 0, "total": len(df)}

            def parse_date(val):
                if not val or str(val).strip() in ("", "nan", "None"):
                    return None
                try:
                    return pd.to_datetime(val).to_pydatetime()
                except Exception:
                    return None

            for index, row in df.iterrows():
                try:
                    uid = str(get_val(row, "UID", "Service ID", "ID")).strip()
                    if _is_empty(uid):
                        continue

                    # ── Upsert ServiceMaster ──────────────────────────────
                    service = db.query(ServiceMaster).filter(ServiceMaster.uid == uid).first()
                    if not service:
                        service = ServiceMaster(uid=uid)
                        db.add(service)
                        db.flush()

                    service.vendor          = str(get_val(row, "Vendor", "Supplier") or "")
                    service.service         = str(get_val(row, "Service", "Service Name") or "")
                    service.description     = str(get_val(row, "Service Description", "Description") or "")
                    service.tower           = str(get_val(row, "Tower", "Group") or "")
                    service.budget_head     = str(get_val(row, "Budget Head", "Head") or "")
                    service.remarks         = str(get_val(row, "Remarks", "Comments") or "")
                    service.parent_uid      = str(get_val(row, "Parent UID") or "")
                    service.contract        = str(get_val(row, "Contract") or "")
                    service.po_entity       = str(get_val(row, "PO Entity") or "")
                    service.initiative_type = str(get_val(row, "Initiative Type(New / Existing)", "Initiative Type") or "")
                    service.service_type    = str(get_val(row, "Service Type", "Type") or "")
                    service.allocation_basis= str(get_val(row, "Allocation Basis", "Basis", "Basis of Allocation") or "")
                    service.currency        = str(get_val(row, "Currency") or "INR")
                    service.start_date      = parse_date(get_val(row, "Service Start Date", "Start Date"))
                    service.end_date        = parse_date(get_val(row, "Service End Date", "End Date"))
                    service.renewal_month   = parse_date(get_val(row, "Renewal Month"))

                    # ── Financial data ─────────────────────────────────────
                    if use_multiyear:
                        # Multi-year format: "FY25 Budget", "FY26 Actual", etc.
                        # Values are in Lacs → convert to full INR (×100 000)
                        fy_data: dict = {}
                        for col_name, fy_str, field_type in fy_columns:
                            raw = row.get(col_name, "")
                            if not _is_empty(raw):
                                fy_data.setdefault(fy_str, {"budget": 0.0, "actuals": 0.0})
                                fy_data[fy_str][field_type] = _to_inr(raw, col_name)

                        for fy_str, values in fy_data.items():
                            fin = db.query(FYFinancials).filter_by(
                                service_id=service.id, fy=fy_str
                            ).first()
                            if not fin:
                                fin = FYFinancials(service_id=service.id, fy=fy_str)
                                db.add(fin)
                            fin.budget  = values["budget"]
                            fin.actuals = values["actuals"]
                            logger.debug(
                                f"UID {uid} | {fy_str}: "
                                f"budget={fin.budget/100000:.2f}L, actuals={fin.actuals/100000:.2f}L"
                            )
                    else:
                        # Legacy single-FY format: columns "Budget" / "Actual"
                        extracted_fy = _extract_fy(uid, fy)
                        fin = db.query(FYFinancials).filter_by(
                            service_id=service.id, fy=extracted_fy
                        ).first()
                        if not fin:
                            fin = FYFinancials(service_id=service.id, fy=extracted_fy)
                            db.add(fin)

                        b_raw = get_val(row, "Budget", "Allocated", "Budget (Lakh)", "Budget (Lac)", "Budget in Lakh", "Budget in Lac")
                        a_raw = get_val(row, "Actual", "Actuals", "Spent", "Actual (Lakh)", "Actual (Lac)", "Actuals in Lakh", "Actuals in Lac")

                        # Find actual column name for Lakh detection
                        budget_col = next((orig_cols[normalize(a)] for a in ["Budget", "Allocated"] if normalize(a) in orig_cols), "Budget")
                        actual_col = next((orig_cols[normalize(a)] for a in ["Actual", "Actuals", "Spent"] if normalize(a) in orig_cols), "Actual")

                        fin.budget  = _to_inr(b_raw, budget_col) if not _is_empty(b_raw) else 0.0
                        fin.actuals = _to_inr(a_raw, actual_col) if not _is_empty(a_raw) else 0.0

                    stats["success"] += 1

                except Exception as e:
                    logger.error(f"Row {index} import failed (UID={uid if 'uid' in dir() else '?'}): {e}")
                    stats["failed"] += 1

            db.commit()
            logger.info(f"Import complete: {stats}")
            return stats
        except Exception as e:
            db.rollback()
            logger.error(f"Import process crash: {e}")
            raise e
    @staticmethod
    def process_boa_import(db: Session, file_content: bytes, fy: str):
        """
        Import BOA Allocation data into independent BOARow/BOAValue tables.
        Returns validation warnings for review.
        """
        from app.models.schemas import BOARow, BOAValue
        
        try:
            df = pd.read_excel(io.BytesIO(file_content))
            
            # Clean data
            df = df.replace(['-', ' - ', ' -'], 0)
            df = df.fillna(0)
            
            stats = {"success": 0, "failed": 0, "total": len(df), "warnings": []}
            
            # Identify columns
            col_map = {c.lower().strip(): c for c in df.columns}
            
            # Find key columns
            service_col = col_map.get('service') or col_map.get('vendor / service') or col_map.get('uid')
            basis_col = col_map.get('basis of allocation') or col_map.get('basis')
            total_col = col_map.get('total count') or col_map.get('total')
            
            if not service_col:
                raise ValueError("Column 'Service' or 'Vendor / Service' not found")
            
            # Entities are remaining columns
            known_cols = [service_col, basis_col, total_col]
            known_cols = [c for c in known_cols if c] # filter None
            
            entity_cols = [c for c in df.columns if c not in known_cols]
            
            # VALIDATION PHASE: Check all rows before importing
            validation_errors = []
            
            for idx, row in df.iterrows():
                name = str(row.get(service_col, "")).strip()
                if not name: continue
                
                basis = str(row.get(basis_col, "Manual")).strip()
                try:
                    total_raw = row.get(total_col, 0)
                    if isinstance(total_raw, str): total_raw = total_raw.replace(',', '')
                    total_count = float(total_raw)
                except:
                    total_count = 0.0
                
                # Calculate sum of entity values
                entity_sum = 0.0
                for entity in entity_cols:
                    try:
                        val_raw = row.get(entity, 0)
                        if isinstance(val_raw, str): val_raw = val_raw.replace(',', '')
                        val = float(val_raw)
                        entity_sum += val
                    except:
                        pass
                
                # Validation: Check if sum matches total (with 0.1% tolerance)
                if total_count > 0:
                    diff = abs(entity_sum - total_count)
                    tolerance = total_count * 0.001  # 0.1% tolerance
                    
                    if diff > tolerance:
                        validation_errors.append({
                            "row": idx + 2,  # Excel row number (1-indexed + header)
                            "service": name,
                            "basis": basis,
                            "total_count": total_count,
                            "entity_sum": entity_sum,
                            "difference": diff,
                            "percentage_diff": (diff / total_count) * 100
                        })
            
            # If validation errors exist, return them as warnings
            if validation_errors:
                stats["warnings"] = validation_errors
                logger.warning(f"[BOA IMPORT] {len(validation_errors)} services have sum != total_count")
            
            # COMPOSITE KEY STRATEGY: Never delete by FY
            # Instead, use (fy, service_name, basis) as composite key for upsert
            # This allows multiple FYs to coexist
            
            for _, row in df.iterrows():
                try:
                    name = str(row.get(service_col, "")).strip()
                    if not name: continue
                    
                    basis = str(row.get(basis_col, "Manual")).strip()
                    try:
                        total_raw = row.get(total_col, 0)
                        if isinstance(total_raw, str): total_raw = total_raw.replace(',', '')
                        total_count = float(total_raw)
                    except:
                        total_count = 0.0
                    
                    # 🚀 FUTURE-ORIENTED FIX: Generic FY identification
                    # Automatically identify FY tags like FY24, FY26, FY27, FY28, etc.
                    target_fy = fy
                    import re
                    
                    # Look for FYXX or FY20XX patterns
                    # We look for 2-digit (20-99) or 4-digit (2020-2099)
                    fy_match = re.search(r"FY(20)?(\d{2})", f"{name} {basis}", re.IGNORECASE)
                    if fy_match:
                        matched_year_short = fy_match.group(2)
                        year_tag = f"FY20{matched_year_short}"
                        if target_fy != year_tag:
                            logger.info(f"[BOA IMPORT] Auto-detected FY for '{name}': {target_fy} -> {year_tag}")
                            target_fy = year_tag
                    
                    # Check if row exists with composite key (fy, service_name, basis)
                    existing_row = db.query(BOARow).filter(
                        BOARow.fy == target_fy,
                        BOARow.service_name == name,
                        BOARow.basis == basis
                    ).first()
                    
                    if existing_row:
                        # Update existing row
                        existing_row.total_count = total_count
                        # Delete old values
                        db.query(BOAValue).filter(BOAValue.row_id == existing_row.id).delete()
                        boa_row = existing_row
                    else:
                        # Create new row
                        boa_row = BOARow(
                            service_name=name,
                            basis=basis,
                            total_count=total_count,
                            fy=target_fy
                        )
                        db.add(boa_row)
                    
                    db.flush() # get ID
                    
                    # Create Values
                    values_to_add = []
                    for entity in entity_cols:
                        try:
                            val_raw = row.get(entity, 0)
                            if isinstance(val_raw, str): val_raw = val_raw.replace(',', '')
                            val = float(val_raw)
                        except:
                            val = 0.0
                            
                        # Store all values to ensure grid alignment
                        values_to_add.append(BOAValue(
                            row_id=boa_row.id,
                            entity=entity,
                            value=val
                        ))
                    
                    if values_to_add:
                        db.bulk_save_objects(values_to_add)
                        
                    stats["success"] += 1
                except Exception as e:
                    logger.error(f"Row error: {e}")
                    stats["failed"] += 1
            
            db.commit()
            return stats
        except Exception as e:
            db.rollback()
            logger.error(f"BOA Import failed: {e}")
            raise e

    @staticmethod
    def stage_budget_import(db: Session, file_content: bytes, fy: str, user_id: int, filename: str):
        """
        Step 1 & 2: Process Excel, save to staging, and detect changes.
        """
        from app.models.schemas import ImportBatch, StagingBudget, StagingChange, ServiceMaster, FYFinancials
        import json
        from datetime import datetime

        try:
            df = pd.read_excel(io.BytesIO(file_content))
            df = df.fillna("")
            
            # Create Import Batch
            batch = ImportBatch(
                filename=filename,
                user_id=user_id,
                fy=fy,
                status="STAGED",
                created_at=datetime.utcnow()
            )
            db.add(batch)
            db.flush()

            # Column Mapping
            orig_cols = {c.strip().upper(): c for c in df.columns}
            def get_val(row, *aliases):
                for alias in aliases:
                    alias_up = alias.strip().upper()
                    if alias_up in orig_cols:
                        return row[orig_cols[alias_up]]
                return ""

            summary = {"new": 0, "modified": 0, "deleted": 0, "unchanged": 0}
            uids_in_excel = []

            for index, row in df.iterrows():
                uid = str(get_val(row, "UID", "Service ID", "ID")).strip()
                if not uid or uid == "nan" or uid == "None": continue
                uids_in_excel.append(uid)

                def parse_date(val):
                    if not val or str(val).strip() == "" or str(val).lower() == "nan": return None
                    try: return pd.to_datetime(val).to_pydatetime()
                    except: return None

                # Numeric parsing helpers with Lakh detection
                # Check if values are in Lakhs based on column headers
                budget_col_name = None
                actual_col_name = None
                for alias in ["Budget", "Allocated"]:
                    alias_up = alias.strip().upper()
                    if alias_up in orig_cols:
                        budget_col_name = orig_cols[alias_up]
                        break
                for alias in ["Actual", "Actuals", "Spent"]:
                    alias_up = alias.strip().upper()
                    if alias_up in orig_cols:
                        actual_col_name = orig_cols[alias_up]
                        break
                
                # Detect if column contains "Lakh" or "Lac" (case-insensitive)
                budget_in_lakhs = budget_col_name and any(x in budget_col_name.upper() for x in ['LAKH', 'LAC', 'LAKHS', 'LACS'])
                actual_in_lakhs = actual_col_name and any(x in actual_col_name.upper() for x in ['LAKH', 'LAC', 'LAKHS', 'LACS'])
                
                def parse_float(val, is_lakh=False):
                    if not val or str(val).strip() == "" or str(val).lower() == "nan": return 0.0
                    try:
                        value = float(val)
                        # Convert lakhs to INR if indicated
                        if is_lakh:
                            value = value * 100000
                        return value
                    except: return 0.0
                
                # Helper to convert NaN to None for database insertion
                def safe_str(val):
                    """Convert value to string, handling NaN/None"""
                    if pd.isna(val) or val is None or str(val).lower() == 'nan':
                        return None
                    return str(val).strip() if str(val).strip() else None
                
                def safe_date(val):
                    """Convert date value, handling NaN/None"""
                    if pd.isna(val) or val is None:
                        return None
                    return val

                # Create Staging Record with proper NaN handling
                staged = StagingBudget(
                    batch_id=batch.id,
                    uid=uid,
                    vendor=safe_str(get_val(row, "Vendor", "Supplier")),
                    service=safe_str(get_val(row, "Service", "Service Name")),
                    description=safe_str(get_val(row, "Service Description", "Description")),
                    tower=safe_str(get_val(row, "Tower", "Group")),
                    budget_head=safe_str(get_val(row, "Budget Head", "Head")),
                    parent_uid=safe_str(get_val(row, "Parent UID")),
                    contract=safe_str(get_val(row, "Contract")),
                    po_entity=safe_str(get_val(row, "PO Entity")),
                    allocation_basis=safe_str(get_val(row, "Allocation Basis")),
                    initiative_type=safe_str(get_val(row, "Initiative Type(New / Existing)", "Initiative Type")),
                    service_type=safe_str(get_val(row, "Service Type")),
                    currency=safe_str(get_val(row, "Currency")) or "INR",
                    start_date=safe_date(parse_date(get_val(row, "Service Start Date", "Start Date"))),
                    end_date=safe_date(parse_date(get_val(row, "Service End Date", "End Date"))),
                    renewal_month=safe_date(parse_date(get_val(row, "Renewal Month"))),
                    remarks=safe_str(get_val(row, "Remarks", "Comments")),
                    budget=parse_float(get_val(row, "Budget", "Allocated", "Budget (Lakh)", "Budget (Lac)"), is_lakh=budget_in_lakhs),
                    actuals=parse_float(get_val(row, "Actual", "Actuals", "Spent", "Actual (Lakh)", "Actual (Lac)"), is_lakh=actual_in_lakhs)
                )
                db.add(staged)
                db.flush()

                # COMPARE WITH PRODUCTION
                service = db.query(ServiceMaster).filter_by(uid=uid).first()
                if not service:
                    change_type = "NEW"
                    changed_fields = "all"
                    diff_data = json.dumps({"new_record": True})
                    summary["new"] += 1
                else:
                    financial = db.query(FYFinancials).filter_by(service_id=service.id, fy=fy).first()
                    
                    # Detect modifications
                    diffs = {}
                    field_map = {
                        "vendor": service.vendor,
                        "description": service.description,
                        "tower": service.tower,
                        "budget_head": service.budget_head,
                        "budget": financial.budget if financial else 0,
                        "actuals": financial.actuals if financial else 0
                    }
                    
                    for field, prod_val in field_map.items():
                        excel_val = getattr(staged, field)
                        if str(prod_val) != str(excel_val):
                            diffs[field] = {"old": str(prod_val), "new": str(excel_val)}
                    
                    if diffs:
                        change_type = "MODIFIED"
                        changed_fields = ",".join(diffs.keys())
                        diff_data = json.dumps(diffs)
                        summary["modified"] += 1
                    else:
                        change_type = "UNCHANGED"
                        changed_fields = ""
                        diff_data = "{}"
                        summary["unchanged"] += 1

                # Save Change detection
                change = StagingChange(
                    batch_id=batch.id,
                    uid=uid,
                    change_type=change_type,
                    changed_fields=changed_fields,
                    diff_data=diff_data
                )
                db.add(change)

            # Detect Deleted Records (In DB but not in Excel for this FY)
            # This is complex because we only want to "delete" records for this specific FY context
            db_uids = db.query(ServiceMaster.uid).join(FYFinancials).filter(FYFinancials.fy == fy).all()
            db_uids = [u[0] for u in db_uids]
            deleted_uids = set(db_uids) - set(uids_in_excel)
            
            for d_uid in deleted_uids:
                summary["deleted"] += 1
                change = StagingChange(
                    batch_id=batch.id,
                    uid=d_uid,
                    change_type="DELETED",
                    changed_fields="",
                    diff_data=json.dumps({"description": "Record missing in Excel"})
                )
                db.add(change)

            batch.summary = json.dumps(summary)
            db.commit()
            return batch

        except Exception as e:
            db.rollback()
            logger.error(f"Staging failed: {e}")
            raise e

    @staticmethod
    def apply_staged_import(db: Session, batch_id: int):
        """
        Step 4: Confirm and update database transactionally.
        """
        from app.models.schemas import ImportBatch, StagingBudget, StagingChange, ServiceMaster, FYFinancials
        import json
        from datetime import datetime

        # First check if batch exists
        batch = db.query(ImportBatch).filter_by(id=batch_id).first()
        if not batch:
            error_msg = f"Batch {batch_id} not found in database"
            logger.error(f"❌ {error_msg}")
            raise ValueError(error_msg)
        
        # Check if batch has correct status
        if batch.status != "STAGED":
            error_msg = f"Batch {batch_id} has status '{batch.status}', expected 'STAGED'. Cannot apply already processed or cancelled batch."
            logger.error(f"❌ {error_msg}")
            raise ValueError(error_msg)

        try:
            # Process Changes
            changes = db.query(StagingChange).filter_by(batch_id=batch_id).all()
            for change in changes:
                if change.change_type in ["NEW", "MODIFIED"]:
                    staged = db.query(StagingBudget).filter_by(batch_id=batch_id, uid=change.uid).first()
                    if not staged: continue

                    service = db.query(ServiceMaster).filter_by(uid=change.uid).first()
                    if not service:
                        service = ServiceMaster(uid=staged.uid)
                        db.add(service)
                        db.flush()

                    # Update Master
                    service.vendor = staged.vendor
                    service.service = staged.service
                    service.description = staged.description
                    service.tower = staged.tower
                    service.budget_head = staged.budget_head
                    service.parent_uid = staged.parent_uid
                    service.contract = staged.contract
                    service.po_entity = staged.po_entity
                    service.allocation_basis = staged.allocation_basis
                    service.initiative_type = staged.initiative_type
                    service.service_type = staged.service_type
                    service.currency = staged.currency
                    service.start_date = staged.start_date
                    service.end_date = staged.end_date
                    service.renewal_month = staged.renewal_month
                    service.remarks = staged.remarks

                    # Update Financials
                    financial = db.query(FYFinancials).filter_by(service_id=service.id, fy=batch.fy).first()
                    if not financial:
                        financial = FYFinancials(service_id=service.id, fy=batch.fy)
                        db.add(financial)
                    
                    financial.budget = staged.budget
                    financial.actuals = staged.actuals

                elif change.change_type == "DELETED":
                    # For "DELETED", we might just remove the FYFinancials record for this FY
                    service = db.query(ServiceMaster).filter_by(uid=change.uid).first()
                    if service:
                        db.query(FYFinancials).filter_by(service_id=service.id, fy=batch.fy).delete()

            batch.status = "CONFIRMED"
            batch.completed_at = datetime.utcnow()
            db.commit()
            return {"status": "success", "batch_id": batch_id}

        except Exception as e:
            db.rollback()
            logger.error(f"Apply failed: {e}")
            raise e
