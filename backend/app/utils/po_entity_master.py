"""
PO Entity Master Mapping - Single Source of Truth
This module provides consistent PO entity normalization across the entire application.
"""

# Master PO Entity Mapping
# Format: "code" -> "display_name"
PO_ENTITY_MASTER = {
    "01": "JPM Corporate",
    "02": "JPHI Corporate",
    "03": "Biosys - Bengaluru",
    "04": "Biosys - Noida",
    "05": "Biosys - Greater Noida",
    "06": "Pharmova - API",
    "07": "JGL - Dosage",
    "08": "JGL - IBP",
    "09": "Cadista - Dosage",
    "10": "JDI – Radio Pharmaceuticals",
    "11": "JDI - Radiopharmacies",
    "12": "JHS GP CMO",
    "13": "JHS LLC - CMO",
    "14": "JHS LLC - Allergy",
    "15": "Ingrevia",
    "16": "JIL - JACPL",
    "17": "JFL",
    "18": "Consumer",
    "19": "JTI",
    "20": "JOGPL",
    "21": "Enpro",
}

# Reverse mapping for lookup
PO_ENTITY_BY_NAME = {v: k for k, v in PO_ENTITY_MASTER.items()}

def normalize_po_entity(entity_code_or_name: str) -> str:
    """
    Normalize PO entity to display format.
    
    Args:
        entity_code_or_name: Either a code ("01") or a name ("JPM Corporate")
    
    Returns:
        Normalized display name (e.g., "01 - JPM Corporate")
    """
    if not entity_code_or_name:
        return None
    
    entity_str = str(entity_code_or_name).strip()
    
    # Check if it's a code
    if entity_str in PO_ENTITY_MASTER:
        return f"{entity_str} - {PO_ENTITY_MASTER[entity_str]}"
    
    # Check if it's a name
    if entity_str in PO_ENTITY_BY_NAME:
        code = PO_ENTITY_BY_NAME[entity_str]
        return f"{code} - {entity_str}"
    
    # Check if it's already in normalized format "XX - Name"
    if " - " in entity_str:
        parts = entity_str.split(" - ", 1)
        if len(parts) == 2 and parts[0].strip() in PO_ENTITY_MASTER:
            return entity_str  # Already normalized
    
    # Fallback: return as-is
    return entity_str

def get_column_name(entity_code_or_name: str, prefix: str = "02") -> str:
    """
    Generate column name for a PO entity.
    
    Args:
        entity_code_or_name: PO entity code or name
        prefix: Column prefix (01, 02, 03, etc.)
    
    Returns:
        Column name in format: "02_JPM_CORPORATE"
    """
    if not entity_code_or_name:
        return f"{prefix}_UNALLOCATED"
    
    entity_str = str(entity_code_or_name).strip()
    
    # Get the display name
    if entity_str in PO_ENTITY_MASTER:
        display_name = PO_ENTITY_MASTER[entity_str]
    elif entity_str in PO_ENTITY_BY_NAME:
        display_name = entity_str
    elif " - " in entity_str:
        display_name = entity_str.split(" - ", 1)[1]
    else:
        display_name = entity_str
    
    # Sanitize: Uppercase and replace special chars with underscores
    sanitized = "".join([c if c.isalnum() else "_" for c in display_name.upper()])
    # Replace multiple underscores
    import re
    sanitized = re.sub(r'_+', '_', sanitized).strip('_')
    
    return f"{prefix}_{sanitized}"

def get_all_entity_columns(prefix: str = "02") -> list:
    """
    Get all possible entity column names for a given prefix.
    
    Args:
        prefix: Column prefix (01, 02, 03, etc.)
    
    Returns:
        List of all possible column names
    """
    return [get_column_name(code, prefix) for code in PO_ENTITY_MASTER.keys()]

def get_all_entity_display_names() -> list:
    """
    Get all entity display names in order.
    
    Returns:
        List of display names (e.g., ["JPM Corporate", "JPHI Corporate", ...])
    """
    return [PO_ENTITY_MASTER[code] for code in sorted(PO_ENTITY_MASTER.keys())]

def get_all_normalized_entities() -> list:
    """
    Get all entities in normalized format.
    
    Returns:
        List of normalized names (e.g., ["01 - JPM Corporate", "02 - JPHI Corporate", ...])
    """
    return [f"{code} - {name}" for code, name in sorted(PO_ENTITY_MASTER.items())]
