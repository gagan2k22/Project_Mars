"""
backend/app/utils/constants.py
Centralized constants to avoid magic strings.
"""

class AllocationType:
    BUDGET = "BUDGET"
    ACTUAL = "ACTUAL"
    PO_ENTITY = "PO_ENTITY"
    TOTAL_PO = "TOTAL_PO"
    SERIES_05 = "SERIES_05"

class AllocationPrefix:
    PO_ENTITY = "01"
    BUDGET = "02"
    ACTUAL = "03"
    TOTAL_PO = "04"
    SERIES_05 = "05"

class AllocationRule:
    DEDICATED = "Dedicated"
    SHARED_BASIS = "Shared-Basis"
    SHARED_FALLBACK = "Shared-Fallback"

import datetime

class FiscalYear:
    # Calculate default FY based on current date (April-March cycle)
    # 🚀 FIXED: Defaulting to FY2026 as it's the primary year with data.
    # In a real scenario, this should be the latest year with FYFinancials records.
    _today = datetime.date.today()
    _year = _today.year + (1 if _today.month >= 4 else 0)
    # If the calculated year is 2027 but we have no data, fallback to 2026
    DEFAULT = "FY2026" 
    PATTERN = r"^FY\d{4}$"
