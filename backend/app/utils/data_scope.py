"""
PO Entity Data Scoping Utility

This module implements row-level data filtering based on user's PO entity access.

Core Principles:
1. ADMIN users with ["*"] in po_entities see everything.
2. Users with NULL / empty po_entities have NO access (fail-closed).
3. PO-scoped users see only their entity's data.
4. Filtering happens exclusively in the backend (security layer).
5. UI reflects scope but never enforces it.

Usage:
    from app.utils.data_scope import apply_po_entity_filter, get_visible_columns

    filtered_rows = apply_po_entity_filter(rows, current_user)
    columns      = get_visible_columns(all_columns, current_user)
"""

import json
from typing import List, Dict, Any, Optional
from app.models.schemas import User
from app.utils.logger import logger
from fastapi import HTTPException
from sqlalchemy.orm import Session

# Import at module level to avoid repeated import inside hot loops
try:
    from app.utils.po_entity_master import get_column_name as _get_column_name
except ImportError:
    def _get_column_name(entity_code: str, column_prefix: str) -> str:   # type: ignore[misc]
        return f"{column_prefix}_{entity_code}"


# ── Public entity resolution ──────────────────────────────────────────────────

def get_user_po_entities(user: User) -> List[str]:
    """
    Extract PO entities from user object.

    Returns:
        - ["*"]             — admin / full-access
        - ["01", "02", …]  — scoped access
        - []                — no access (NULL / unparseable — FAIL CLOSED)

    SECURITY: A missing or malformed po_entities field now yields [] (no data),
    not ["*"]. Legacy accounts must be explicitly granted ["*"] or a specific
    entity list by an administrator.
    """
    if not user.po_entities:
        # NULL means "not configured" → no data access
        logger.debug(f"User {user.email} has no po_entities configured — returning empty scope")
        return []

    try:
        entities = json.loads(user.po_entities)
        if not isinstance(entities, list):
            logger.warning(
                f"Invalid po_entities format for user {user.email}: expected list, "
                f"got {type(entities).__name__}"
            )
            return []
        # Normalise to uppercase stripped strings
        return [str(e).strip().upper() for e in entities if e]
    except json.JSONDecodeError:
        logger.error(f"Failed to parse po_entities for user {user.email} — failing closed")
        return []


def is_admin_scope(user: User) -> bool:
    """
    Return True only if the user explicitly holds the wildcard ["*"] token.

    SECURITY: An empty entity list is NOT admin scope — it means no access.
    """
    entities = get_user_po_entities(user)
    return "*" in entities


# ── Row-level filtering ───────────────────────────────────────────────────────

def filter_row_by_scope(
    row: Dict[str, Any],
    user: User,
    column_prefix: str = "02",
) -> Dict[str, Any]:
    """
    Filter a single row to expose only the columns the user is allowed to see.

    Strategy:
    - Non-entity columns (uid, vendor, service …) are always kept.
    - Entity columns whose entity code is NOT in visible_entities are set to 0.
    - The TOTAL column is recalculated from the remaining (non-zeroed) columns.

    Args:
        row:           Data row dictionary.
        user:          Current authenticated user.
        column_prefix: Column-name prefix shared by entity columns (e.g. "02").

    Returns:
        Filtered row dictionary.
    """
    if is_admin_scope(user):
        return row

    visible_entities = get_user_po_entities(user)
    if not visible_entities:
        # No access: zero out all entity columns and total
        filtered = row.copy()
        for k in list(filtered.keys()):
            if k.startswith(f"{column_prefix}_"):
                filtered[k] = 0.0
        return filtered

    visible_upper = {e.upper() for e in visible_entities}
    filtered_row = row.copy()
    entity_cols = [
        k for k in row.keys()
        if k.startswith(f"{column_prefix}_") and k != f"{column_prefix}_TOTAL"
    ]

    for col in entity_cols:
        target = _get_column_name
        should_keep = any(
            entity_code in col.upper() or
            col.upper().startswith(f"{column_prefix}_{entity_code}") or
            col == _get_column_name(entity_code, column_prefix)
            for entity_code in visible_upper
        )
        if not should_keep:
            filtered_row[col] = 0.0

    # Recalculate total from the (post-filter) entity columns
    total_key = f"{column_prefix}_TOTAL"
    if total_key in filtered_row:
        filtered_row[total_key] = sum(
            filtered_row.get(c, 0) or 0 for c in entity_cols
        )

    return filtered_row


def get_visible_columns(
    all_columns: List[str],
    user: User,
    column_prefix: str = "02",
) -> List[str]:
    """
    Return only the column names the user is allowed to see.

    Non-entity columns and the TOTAL column are always visible.
    """
    if is_admin_scope(user):
        return all_columns

    visible_entities = get_user_po_entities(user)
    if not visible_entities:
        # Keep non-entity columns but drop all entity-specific ones
        return [
            c for c in all_columns
            if not c.startswith(f"{column_prefix}_") or c == f"{column_prefix}_TOTAL"
        ]

    visible_upper = {e.upper() for e in visible_entities}
    result: List[str] = []

    for col in all_columns:
        if not col.startswith(f"{column_prefix}_"):
            result.append(col)
            continue
        if col == f"{column_prefix}_TOTAL":
            result.append(col)
            continue

        for entity_code in visible_upper:
            if (
                entity_code in col.upper() or
                col.upper().startswith(f"{column_prefix}_{entity_code}") or
                col == _get_column_name(entity_code, column_prefix)
            ):
                result.append(col)
                break

    return result


# ── Batch filtering (main entry point) ───────────────────────────────────────

def apply_po_entity_filter(
    rows: List[Dict[str, Any]],
    user: User,
    column_prefixes: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """
    Apply PO entity filtering to a list of rows.

    For each row:
    1. Zero out columns for entities the user cannot see.
    2. Drop the row entirely if the user has no relevant data in it.

    A row is kept if:
    - Its po_entity field matches one of the user's entities (Dedicated), OR
    - Any entity TOTAL column has a value > 0 after filtering (Shared/Allocated).

    Args:
        rows:            List of data rows.
        user:            Current authenticated user.
        column_prefixes: Prefixes of entity column groups (default: all 5).

    Returns:
        Filtered list of rows.
    """
    if column_prefixes is None:
        column_prefixes = ["01", "02", "03", "04", "05"]

    if is_admin_scope(user):
        return rows

    visible_entities = get_user_po_entities(user)
    if not visible_entities:
        return []   # User has no entities → return nothing

    filtered_rows: List[Dict[str, Any]] = []

    for row in rows:
        # 1. Dedicated match
        is_dedicated = str(row.get("po_entity", "")).strip().upper() in {
            e.upper() for e in visible_entities
        }

        # 2. Filter entity columns for each prefix series
        temp_row = row.copy()
        has_allocation = False

        for prefix in column_prefixes:
            temp_row = filter_row_by_scope(temp_row, user, prefix)
            total_key = f"{prefix}_TOTAL"
            if (temp_row.get(total_key) or 0) > 0:
                has_allocation = True

        # 3. Keep row only if user has a stake in it
        if is_dedicated or has_allocation:
            filtered_rows.append(temp_row)

    return filtered_rows


# ── Debug helper ──────────────────────────────────────────────────────────────

def get_po_entity_filter_summary(user: User) -> Dict[str, Any]:
    """Return a loggable summary of a user's data-scope."""
    entities = get_user_po_entities(user)
    return {
        "user_email": user.email,
        "is_admin_scope": is_admin_scope(user),
        "visible_entities": entities,
        "entity_count": "ALL" if "*" in entities else len(entities),
    }


def validate_service_access(db: Session, user: User, service_id: int):
    """
    Check if a user is authorized to access a specific service record.
    Used to prevent IDOR (Insecure Direct Object Reference) vulnerabilities.
    """
    if is_admin_scope(user):
        return
        
    from app.models.schemas import ServiceMaster
    service = db.query(ServiceMaster).filter(ServiceMaster.id == service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
        
    # Check dedicated entity match
    visible_entities = get_user_po_entities(user)
    
    # 1. Dedicated match
    if service.po_entity and service.po_entity.upper() in visible_entities:
        return
        
    # 2. Shared service (visible to everyone who has some entity access for now, 
    # or should we check allocations?)
    if service.service_type == "SHARED":
        return
        
    # 3. No match -> Deny
    logger.warning(f"SECURITY: User {user.email} attempted to access unauthorized service {service_id}")
    raise HTTPException(status_code=403, detail="Access denied: Resource outside of authorized scope")
