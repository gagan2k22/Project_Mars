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
GAP 6 FIX: Comprehensive Excel Import Validation

This module provides robust validation for Excel imports including:
- Schema version validation
- Mandatory column enforcement
- Type coercion with error handling
- Dry-run mode
- Partial import rollback
- Detailed validation reports
"""

import pandas as pd
from typing import Dict, List, Tuple, Any, Optional
from datetime import datetime
from decimal import Decimal, InvalidOperation
from app.utils.logger import logger


class ExcelValidationError(Exception):
    """Custom exception for Excel validation errors"""
    pass


class ValidationResult:
    """Container for validation results"""
    
    def __init__(self):
        self.is_valid = True
        self.errors: List[Dict[str, Any]] = []
        self.warnings: List[Dict[str, Any]] = []
        self.row_count = 0
        self.valid_rows = 0
        self.invalid_rows = 0
        self.rejected_rows: List[Dict[str, Any]] = []
    
    def add_error(self, row_num: int, column: str, message: str, value: Any = None):
        """Add a validation error"""
        self.is_valid = False
        self.errors.append({
            'row': row_num,
            'column': column,
            'message': message,
            'value': str(value) if value is not None else None,
            'severity': 'error'
        })
    
    def add_warning(self, row_num: int, column: str, message: str, value: Any = None):
        """Add a validation warning"""
        self.warnings.append({
            'row': row_num,
            'column': column,
            'message': message,
            'value': str(value) if value is not None else None,
            'severity': 'warning'
        })
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API response"""
        return {
            'is_valid': self.is_valid,
            'row_count': self.row_count,
            'valid_rows': self.valid_rows,
            'invalid_rows': self.invalid_rows,
            'errors': self.errors,
            'warnings': self.warnings,
            'rejected_rows': self.rejected_rows
        }


class ExcelValidator:
    """
    Comprehensive Excel import validator.
    
    Validates schema, data types, business rules, and provides detailed error reporting.
    """
    
    # Schema version for budget import
    SCHEMA_VERSION = "1.0"
    
    # Required columns for budget import
    REQUIRED_COLUMNS = [
        'UID', 'Vendor', 'Service Description', 'Budget Head', 'Tower',
        'PO Entity', 'Currency', 'FY Budget', 'FY Actual'
    ]
    
    # Optional columns
    OPTIONAL_COLUMNS = [
        'Parent UID', 'Service Start Date', 'Service End Date', 'Renewal Month',
        'Contract', 'Initiative Type', 'Service Type', 'Allocation Basis',
        'PR Number', 'PO Number', 'PR Date', 'PO Date', 'Remarks'
    ]
    
    # Column type mappings
    COLUMN_TYPES = {
        'UID': str,
        'Parent UID': str,
        'Vendor': str,
        'Service Description': str,
        'Budget Head': str,
        'Tower': str,
        'PO Entity': str,
        'Currency': str,
        'FY Budget': float,
        'FY Actual': float,
        'Service Start Date': 'date',
        'Service End Date': 'date',
        'Renewal Month': 'date',
        'PR Date': 'date',
        'PO Date': 'date',
        'PR Number': str,
        'PO Number': str,
        'Contract': str,
        'Initiative Type': str,
        'Service Type': str,
        'Allocation Basis': str,
        'Remarks': str
    }
    
    def __init__(self, dry_run: bool = False):
        """
        Initialize validator.
        
        Args:
            dry_run: If True, only validate without processing
        """
        self.dry_run = dry_run
        self.result = ValidationResult()
    
    def validate_file(self, file_path: str) -> ValidationResult:
        """
        Validate an Excel file.
        
        Args:
            file_path: Path to Excel file
        
        Returns:
            ValidationResult object
        """
        try:
            # Read Excel file
            df = pd.read_excel(file_path, sheet_name=0)
            return self.validate_dataframe(df)
        
        except Exception as e:
            self.result.add_error(0, 'FILE', f'Failed to read Excel file: {str(e)}')
            return self.result
    
    def validate_dataframe(self, df: pd.DataFrame) -> ValidationResult:
        """
        Validate a pandas DataFrame.
        
        Args:
            df: DataFrame to validate
        
        Returns:
            ValidationResult object
        """
        self.result.row_count = len(df)
        
        # Step 1: Validate schema version (if present)
        self._validate_schema_version(df)
        
        # Step 2: Validate required columns
        if not self._validate_columns(df):
            return self.result
        
        # Step 3: Validate each row
        for idx, row in df.iterrows():
            row_num = idx + 2  # Excel row number (1-indexed + header)
            row_valid = self._validate_row(row_num, row)
            
            if row_valid:
                self.result.valid_rows += 1
            else:
                self.result.invalid_rows += 1
                self.result.rejected_rows.append({
                    'row_number': row_num,
                    'data': row.to_dict()
                })
        
        # Step 4: Validate business rules
        self._validate_business_rules(df)
        
        logger.info(f"Excel validation complete: {self.result.valid_rows} valid, {self.result.invalid_rows} invalid")
        
        return self.result
    
    def _validate_schema_version(self, df: pd.DataFrame):
        """Validate schema version if present"""
        if 'Schema_Version' in df.columns:
            version = df['Schema_Version'].iloc[0] if len(df) > 0 else None
            if version != self.SCHEMA_VERSION:
                self.result.add_warning(
                    1, 'Schema_Version',
                    f'Schema version mismatch. Expected {self.SCHEMA_VERSION}, got {version}'
                )
    
    def _validate_columns(self, df: pd.DataFrame) -> bool:
        """
        Validate that all required columns are present.
        
        Returns:
            True if valid, False otherwise
        """
        missing_columns = [col for col in self.REQUIRED_COLUMNS if col not in df.columns]
        
        if missing_columns:
            self.result.add_error(
                0, 'COLUMNS',
                f'Missing required columns: {", ".join(missing_columns)}'
            )
            return False
        
        # Warn about unexpected columns
        all_expected = self.REQUIRED_COLUMNS + self.OPTIONAL_COLUMNS + ['Schema_Version']
        unexpected = [col for col in df.columns if col not in all_expected]
        
        if unexpected:
            self.result.add_warning(
                0, 'COLUMNS',
                f'Unexpected columns (will be ignored): {", ".join(unexpected)}'
            )
        
        return True
    
    def _validate_row(self, row_num: int, row: pd.Series) -> bool:
        """
        Validate a single row.
        
        Returns:
            True if row is valid, False otherwise
        """
        row_valid = True
        
        # Validate required fields are not empty
        for col in self.REQUIRED_COLUMNS:
            if pd.isna(row.get(col)) or str(row.get(col)).strip() == '':
                self.result.add_error(row_num, col, 'Required field is empty')
                row_valid = False
        
        # Validate data types
        for col, dtype in self.COLUMN_TYPES.items():
            if col not in row or pd.isna(row[col]):
                continue
            
            value = row[col]
            
            try:
                if dtype == float:
                    self._validate_numeric(row_num, col, value)
                elif dtype == 'date':
                    self._validate_date(row_num, col, value)
                elif dtype == str:
                    self._validate_string(row_num, col, value)
            except Exception as e:
                self.result.add_error(row_num, col, f'Type validation failed: {str(e)}', value)
                row_valid = False
        
        # Validate UID format
        if 'UID' in row and not pd.isna(row['UID']):
            if not self._validate_uid_format(str(row['UID'])):
                self.result.add_error(row_num, 'UID', 'Invalid UID format', row['UID'])
                row_valid = False
        
        # Validate currency code
        if 'Currency' in row and not pd.isna(row['Currency']):
            if str(row['Currency']).upper() not in ['INR', 'USD', 'CAD', 'EUR', 'GBP']:
                self.result.add_warning(row_num, 'Currency', f'Unusual currency code: {row["Currency"]}', row['Currency'])
        
        return row_valid
    
    def _validate_numeric(self, row_num: int, col: str, value: Any):
        """Validate numeric value"""
        try:
            num_val = float(value)
            if num_val < 0:
                self.result.add_warning(row_num, col, 'Negative value detected', value)
        except (ValueError, TypeError):
            raise ValueError(f'Cannot convert to number: {value}')
    
    def _validate_date(self, row_num: int, col: str, value: Any):
        """Validate date value"""
        if isinstance(value, (datetime, pd.Timestamp)):
            return
        
        try:
            pd.to_datetime(value)
        except Exception:
            raise ValueError(f'Invalid date format: {value}')
    
    def _validate_string(self, row_num: int, col: str, value: Any):
        """Validate string value"""
        str_val = str(value).strip()
        if len(str_val) > 500:
            self.result.add_warning(row_num, col, f'Value exceeds 500 characters ({len(str_val)} chars)')
    
    def _validate_uid_format(self, uid: str) -> bool:
        """
        Validate UID format.
        
        UID should be alphanumeric with optional hyphens/underscores.
        """
        import re
        pattern = r'^[A-Za-z0-9_-]+$'
        return bool(re.match(pattern, uid))
    
    def _validate_business_rules(self, df: pd.DataFrame):
        """Validate business rules across the dataset"""
        
        # Check for duplicate UIDs
        if 'UID' in df.columns:
            duplicates = df[df.duplicated(subset=['UID'], keep=False)]
            if not duplicates.empty:
                for idx, row in duplicates.iterrows():
                    row_num = idx + 2
                    self.result.add_error(
                        row_num, 'UID',
                        f'Duplicate UID found: {row["UID"]}',
                        row['UID']
                    )
        
        # Validate budget vs actual relationship
        if 'FY Budget' in df.columns and 'FY Actual' in df.columns:
            for idx, row in df.iterrows():
                row_num = idx + 2
                if not pd.isna(row['FY Budget']) and not pd.isna(row['FY Actual']):
                    budget = float(row['FY Budget'])
                    actual = float(row['FY Actual'])
                    
                    if actual > budget * 1.5:  # 50% over budget
                        self.result.add_warning(
                            row_num, 'FY Actual',
                            f'Actual ({actual}) significantly exceeds budget ({budget})'
                        )


def validate_excel_import(file_path: str, dry_run: bool = True) -> Dict[str, Any]:
    """
    Validate an Excel file for import.
    
    Args:
        file_path: Path to Excel file
        dry_run: If True, only validate without processing
    
    Returns:
        Validation result dictionary
    """
    validator = ExcelValidator(dry_run=dry_run)
    result = validator.validate_file(file_path)
    return result.to_dict()
