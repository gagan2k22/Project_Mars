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
backend/app/models/schemas.py
Database models for OPEX Manager
"""
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Table, Text, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base

class Role(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True) # Admin, User, Viewer
    
    users = relationship("User", secondary="user_roles", back_populates="roles")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    email = Column(String, unique=True, index=True)
    password_hash = Column(String)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # PO Entity-based Data Scoping
    # Stores JSON array of PO entity codes user can access
    # Examples: '["01", "02"]' for specific entities, '["*"]' for admin (all entities)
    # NULL or empty array = no entity-specific restrictions (backward compatible)
    po_entities = Column(Text, nullable=True, default=None)

    roles = relationship("Role", secondary="user_roles", back_populates="users")

class UserRole(Base):
    __tablename__ = "user_roles"
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    role_id = Column(Integer, ForeignKey("roles.id"), primary_key=True)

class ServiceMaster(Base):
    __tablename__ = "service_master"
    id = Column(Integer, primary_key=True, index=True)
    uid = Column(String, unique=True, index=True)
    vendor = Column(String, index=True)
    service = Column(String)
    description = Column(Text)
    tower = Column(String, index=True)
    budget_head = Column(String, index=True)
    allocation_basis = Column(String, nullable=True) # e.g. "Employee Count", "Revenue"
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    remarks = Column(Text)
    
    # Extended fields
    parent_uid = Column(String, nullable=True)
    renewal_month = Column(DateTime, nullable=True)
    contract = Column(String, nullable=True)
    po_entity = Column(String, nullable=True)
    initiative_type = Column(String, nullable=True)
    service_type = Column(String, nullable=True)
    currency = Column(String, nullable=True) # Added currency column
    
    # PR/PO Details
    pr_number = Column(String, nullable=True)
    pr_date = Column(DateTime, nullable=True)
    po_number = Column(String, nullable=True)
    po_date = Column(DateTime, nullable=True)
    
    # Concurrency control
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # Soft Delete & Archival
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    archived = Column(Boolean, default=False)
    
    financials = relationship("FYFinancials", back_populates="service", cascade="all, delete-orphan")
    history = relationship("RemarksHistory", back_populates="service", cascade="all, delete-orphan")
    
    # Composite indexes for common dashboard query patterns
    __table_args__ = (
        # Fix #10: DB Indexing on heavy queries
        Index('idx_sm_po_entity',    'po_entity'),          # entity filter (most used)
        Index('idx_sm_vendor_tower', 'vendor', 'tower'),    # vendor + tower group-by
        Index('idx_sm_budget_head',  'budget_head'),        # budget head group-by
        Index('idx_sm_end_date',     'end_date'),           # renewal alert queries
        Index('idx_sm_archived',     'archived', 'deleted_at'),  # soft-delete filter
    )

class FYFinancials(Base):
    __tablename__ = "fy_financials"
    id = Column(Integer, primary_key=True, index=True)
    service_id = Column(Integer, ForeignKey("service_master.id"))
    fy = Column(String, index=True) # FY2024
    budget = Column(Float, default=0.0)
    actuals = Column(Float, default=0.0)
    
    # Concurrency control
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # Soft Delete & Archival
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    archived = Column(Boolean, default=False)
    
    service = relationship("ServiceMaster", back_populates="financials")

    __table_args__ = (
        # Fix #10: Composite index for the most-used dashboard join
        Index('idx_fyf_service_fy', 'service_id', 'fy'),
    )

class EntityMaster(Base):
    __tablename__ = "entity_master"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True)
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(Integer, ForeignKey("users.id"), nullable=True)

class TowerMaster(Base):
    __tablename__ = "tower_master"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True)
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(Integer, ForeignKey("users.id"), nullable=True)

class BudgetHeadMaster(Base):
    __tablename__ = "budget_head_master"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True)
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(Integer, ForeignKey("users.id"), nullable=True)

class POEntityMaster(Base):
    __tablename__ = "po_entity_master"
    id = Column(Integer, primary_key=True, index=True)
    entity_name = Column(String, unique=True)
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(Integer, ForeignKey("users.id"), nullable=True)

class AllocationTypeMaster(Base):
    __tablename__ = "allocation_type_master"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True)
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(Integer, ForeignKey("users.id"), nullable=True)

class AllocationBasisMaster(Base):
    __tablename__ = "allocation_basis_master"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True)
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(Integer, ForeignKey("users.id"), nullable=True)

class CurrencyMaster(Base):
    __tablename__ = "currency_master"
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, unique=True) # USD, CAD, INR
    rate = Column(Float, default=1.0)  # Multiplier to convert TO INR
    
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(Integer, ForeignKey("users.id"), nullable=True)


class RemarksHistory(Base):
    __tablename__ = "remarks_history"
    id = Column(Integer, primary_key=True, index=True)
    parent_id = Column(Integer, ForeignKey("service_master.id"))
    remark_text = Column(Text)
    created_by = Column(String) # username
    created_at = Column(DateTime, server_default=func.now())

    service = relationship("ServiceMaster", back_populates="history")


class ImportLog(Base):
    __tablename__ = "import_logs"
    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, server_default=func.now())
    type = Column(String)  # MASTER, BUDGET, PO, ACTUALS
    filename = Column(String)
    user_id = Column(Integer, ForeignKey("users.id"))
    total_rows = Column(Integer, default=0)
    accepted_rows = Column(Integer, default=0)
    rejected_rows = Column(Integer, default=0)
    status = Column(String)  # Completed, Failed, Partial
    error_details = Column(Text, nullable=True)

    user = relationship("User", backref="imports")

class Allocation(Base):
    __tablename__ = "allocations"
    id = Column(Integer, primary_key=True, index=True)
    service_id = Column(Integer, ForeignKey("service_master.id"))
    entity_name = Column(String, index=True)
    value = Column(Float, default=0.0)
    fy = Column(String, index=True)
    
    service = relationship("ServiceMaster", backref="allocations")

class BOARow(Base):
    __tablename__ = "boa_rows"
    id = Column(Integer, primary_key=True, index=True)
    service_name = Column(String, index=True) # "Vendor / Service" or "Service"
    basis = Column(String)
    total_count = Column(Float, default=0.0)
    fy = Column(String, index=True)
    
    values = relationship("BOAValue", backref="row", cascade="all, delete-orphan")

class BOAValue(Base):
    __tablename__ = "boa_values"
    id = Column(Integer, primary_key=True, index=True)
    row_id = Column(Integer, ForeignKey("boa_rows.id"))
    entity = Column(String)
    value = Column(Float, default=0.0)

class ActivityLog(Base):
    __tablename__ = "activity_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    action = Column(String) # e.g. "LOGIN", "UPDATE_BUDGET"
    details = Column(String)
    ip_address = Column(String, nullable=True)
    timestamp = Column(DateTime, server_default=func.now())
    
    user = relationship("User")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    table_name = Column(String) # e.g. "service_master"
    record_id = Column(Integer)
    field_name = Column(String)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    timestamp = Column(DateTime, server_default=func.now())
    
    user = relationship("User")

class ImportBatch(Base):
    __tablename__ = "import_batches"
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String)
    user_id = Column(Integer, ForeignKey("users.id"))
    fy = Column(String)
    status = Column(String, default="STAGED")  # STAGED, CONFIRMED, CANCELLED
    created_at = Column(DateTime, server_default=func.now())
    completed_at = Column(DateTime, nullable=True)
    
    # JSON-encoded summary: {"new": 10, "modified": 5, "deleted": 2, "unchanged": 100}
    summary = Column(Text, nullable=True) 

    user = relationship("User", backref="batches")
    staged_data = relationship("StagingBudget", back_populates="batch", cascade="all, delete-orphan")
    changes = relationship("StagingChange", back_populates="batch", cascade="all, delete-orphan")

class StagingBudget(Base):
    __tablename__ = "staging_budgets"
    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(Integer, ForeignKey("import_batches.id"))
    
    # Mirror ServiceMaster + FYFinancials
    uid = Column(String, index=True)
    parent_uid = Column(String, nullable=True)
    vendor = Column(String, nullable=True)
    service = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    tower = Column(String, nullable=True)
    budget_head = Column(String, nullable=True)
    contract = Column(String, nullable=True)
    po_entity = Column(String, nullable=True)
    allocation_basis = Column(String, nullable=True)
    initiative_type = Column(String, nullable=True)
    service_type = Column(String, nullable=True)
    currency = Column(String, nullable=True)
    start_date = Column(DateTime, nullable=True)
    end_date = Column(DateTime, nullable=True)
    renewal_month = Column(DateTime, nullable=True)
    remarks = Column(Text, nullable=True)
    
    budget = Column(Float, default=0.0)
    actuals = Column(Float, default=0.0)

    batch = relationship("ImportBatch", back_populates="staged_data")

class StagingChange(Base):
    __tablename__ = "staging_changes"
    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(Integer, ForeignKey("import_batches.id"))
    uid = Column(String, index=True)
    change_type = Column(String) # NEW, MODIFIED, DELETED, UNCHANGED
    
    # Description of what changed (e.g., "description, budget")
    changed_fields = Column(String, nullable=True)
    
    # Full row snapshots or specific field diffs as JSON
    diff_data = Column(Text, nullable=True) 

    batch = relationship("ImportBatch", back_populates="changes")

class ActualApproval(Base):
    __tablename__ = "actual_approvals"
    id = Column(Integer, primary_key=True, index=True)
    service_id = Column(Integer, ForeignKey("service_master.id"))
    fy = Column(String, index=True)
    
    # Amounts
    budget_amount = Column(Float)
    requested_actual = Column(Float)
    
    # 🔐 GAP 1 FIX: Snapshot at time of request (immutable audit trail)
    budget_at_request = Column(Float, nullable=True)  # Budget when request created
    actual_at_request = Column(Float, nullable=True)  # Actual before this request
    variance_at_request = Column(Float, nullable=True)  # Calculated variance
    
    # Status and workflow
    status = Column(String, default="PENDING_APPROVAL")  # PENDING_APPROVAL, APPROVED, REJECTED
    remarks = Column(Text)  # User's reason for exceeding budget
    
    # 🔐 GAP 2 FIX: Admin override tracking
    override_type = Column(String, nullable=True)  # "ADMIN_OVERRIDE" or NULL
    override_remarks = Column(Text, nullable=True)  # Required for admin overrides
    
    # 🔐 GAP 3 FIX: Re-submission linking
    parent_request_id = Column(Integer, ForeignKey("actual_approvals.id"), nullable=True)
    
    # Request tracking
    requested_by = Column(Integer, ForeignKey("users.id"))
    requested_at = Column(DateTime, server_default=func.now())
    
    # Approval/Rejection tracking
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    rejection_remarks = Column(Text, nullable=True)
    
    # Relationships
    service = relationship("ServiceMaster")
    requester = relationship("User", foreign_keys=[requested_by])
    approver = relationship("User", foreign_keys=[approved_by])
    parent_request = relationship("ActualApproval", remote_side=[id], backref="resubmissions")


class Notification(Base):
    """
    🔐 GAP 6 FIX: Notification system with governance
    Supports severity levels, expiry, and deduplication
    """
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    
    # Notification details
    type = Column(String, index=True)  # ACTUAL_REJECTED, ACTUAL_APPROVED, ACTUAL_PENDING
    severity = Column(String, default="INFO")  # INFO, WARNING, CRITICAL
    title = Column(String)
    message = Column(Text)
    
    # Reference to related entity
    reference_id = Column(Integer, nullable=True)  # e.g., approval_id
    reference_type = Column(String, nullable=True)  # e.g., "actual_approval"
    
    # Status
    is_read = Column(Boolean, default=False, index=True)
    is_dismissed = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), index=True)
    expires_at = Column(DateTime, nullable=True)  # Auto-dismiss after this date
    
    # Deduplication
    dedup_key = Column(String, nullable=True, index=True)  # e.g., "actual_rejected_123"
    
    # Relationship
    user = relationship("User", backref="notifications")


class FYArchive(Base):
    """
    🔐 GAP 5 FIX: Fiscal Year Archive and Lock
    Prevents modifications to archived/closed fiscal years
    """
    __tablename__ = "fy_archives"
    id = Column(Integer, primary_key=True, index=True)
    fy = Column(String, unique=True, index=True)  # FY2024, FY2025, etc.
    
    # Archive metadata
    archived_at = Column(DateTime, server_default=func.now())
    archived_by = Column(Integer, ForeignKey("users.id"))
    is_locked = Column(Boolean, default=True, index=True)
    remarks = Column(Text, nullable=True)  # Reason for archiving
    
    # Unlock tracking (emergency only)
    unlocked_at = Column(DateTime, nullable=True)
    unlocked_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    unlock_reason = Column(Text, nullable=True)
    
    # Relationships
    archived_by_user = relationship("User", foreign_keys=[archived_by])
    unlocked_by_user = relationship("User", foreign_keys=[unlocked_by])


class RevokedToken(Base):
    """
    Token Revocation System.
    Blacklists individual tokens OR all tokens for a user (via sentinel records).
    Sentinel records have token values like '<user:{id}:revoked:{reason}:...>'
    and carry user_id so security.py can query by user.
    """
    __tablename__ = "revoked_tokens"
    id         = Column(Integer, primary_key=True, index=True)
    token      = Column(String, unique=True, index=True)
    user_id    = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    revoked_at = Column(DateTime, server_default=func.now())
    expires_at = Column(DateTime, index=True)   # When the token naturally expires
    reason     = Column(String, nullable=True)  # "logout" | "password_reset" | "account_modified" | etc.


class PasswordResetToken(Base):
    """
    Password Reset Token System
    Stores temporary tokens for password reset functionality
    """
    __tablename__ = "password_reset_tokens"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    token = Column(String, unique=True, index=True)
    created_at = Column(DateTime, server_default=func.now())
    expires_at = Column(DateTime, index=True)
    used = Column(Boolean, default=False, index=True)
    
    user = relationship("User", backref="password_reset_tokens")


class NetBudgetAllocation(Base):
    """
    1. AUDIT-SAFE ALLOCATION RECORD (MANDATORY)
    Ensures Excel parity and zero audit ambiguity.
    """
    __tablename__ = "net_budget_allocations"
    id = Column(Integer, primary_key=True, index=True)
    uid = Column(String, index=True)
    service_type = Column(String)
    allocation_basis = Column(String, nullable=True)
    po_entity = Column(String)  # Target PO Entity
    target_column = Column(String) # 02_<PO_ENTITY>
    allocation_pct = Column(Float)
    allocated_amount = Column(Float)
    allocation_rule = Column(String) # Dedicated / Shared-Basis / Shared-Fallback
    allocation_type = Column(String, index=True) # BUDGET / ACTUAL
    fy = Column(String, index=True)
    timestamp = Column(DateTime, server_default=func.now())
    
    # 🟡 GAP 6 FIX: Explainability fields
    allocation_reason = Column(Text, nullable=True) # Human readable explanation
    basis_name = Column(String, nullable=True) # Original basis name for tracking

class SystemSetting(Base):
    """
    Global system settings for governance and control
    """
    __tablename__ = "system_settings"
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String, unique=True, index=True) # e.g., "recalculation_mode"
    value = Column(String) # e.g., "AUTO", "MANUAL"
    description = Column(Text, nullable=True)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    updated_by = Column(Integer, ForeignKey("users.id"), nullable=True)

class Employee(Base):
    __tablename__ = "employees"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    first_name = Column(String)
    last_name = Column(String)
    department = Column(String)
    designation = Column(String)
    salary = Column(Float, default=0.0)
    join_date = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())

class InventoryItem(Base):
    __tablename__ = "inventory_items"
    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String, unique=True, index=True)
    name = Column(String)
    category = Column(String)
    quantity = Column(Integer, default=0)
    unit_price = Column(Float, default=0.0)
    reorder_level = Column(Integer, default=10)
    last_restocked = Column(DateTime, nullable=True)

class Invoice(Base):
    __tablename__ = "invoices"
    id = Column(Integer, primary_key=True, index=True)
    invoice_number = Column(String, unique=True, index=True)
    customer_name = Column(String)
    amount = Column(Float, default=0.0)
    status = Column(String, default="PENDING") # PENDING, PAID, CANCELLED
    issue_date = Column(DateTime, server_default=func.now())
    due_date = Column(DateTime)

# --- Ported Logic schemas ---
class BOAAllocation(Base):
    __tablename__ = "boa_allocation"
    id = Column(Integer, primary_key=True, autoincrement=True)
    period = Column(String, nullable=False, index=True)
    vendor_service = Column(String, nullable=False)
    basis_of_allocation = Column(String)
    total_count = Column(Float, default=0.0)
    
    # Financial/Count cols
    jpm_corporate = Column(Float, default=0.0)
    jphi_corporate = Column(Float, default=0.0)
    biosys_bengaluru = Column(Float, default=0.0)
    biosys_noida = Column(Float, default=0.0)
    biosys_greater_noida = Column(Float, default=0.0)
    biosys_api = Column(Float, default=0.0)
    jgl_dosage = Column(Float, default=0.0)
    jgl_ibp = Column(Float, default=0.0)
    cadista_dosage = Column(Float, default=0.0)
    jdi_radio_pharma = Column(Float, default=0.0)
    jdi_radiopharmacies = Column(Float, default=0.0)
    jhs_gp_cmo = Column(Float, default=0.0)
    jhs_llc_cmo = Column(Float, default=0.0)
    jhs_llc_allergy = Column(Float, default=0.0)
    ingrevia = Column(Float, default=0.0)
    jil_jacpl = Column(Float, default=0.0)
    jfl = Column(Float, default=0.0)
    consumer = Column(Float, default=0.0)
    jti = Column(Float, default=0.0)
    jogpl = Column(Float, default=0.0)
    enpro = Column(Float, default=0.0)
    
    # Percentages
    jpm_corporate_pct = Column(Float, default=0.0)
    jphi_corporate_pct = Column(Float, default=0.0)
    biosys_bengaluru_pct = Column(Float, default=0.0)
    biosys_noida_pct = Column(Float, default=0.0)
    biosys_greater_noida_pct = Column(Float, default=0.0)
    biosys_api_pct = Column(Float, default=0.0)
    jgl_dosage_pct = Column(Float, default=0.0)
    jgl_ibp_pct = Column(Float, default=0.0)
    cadista_dosage_pct = Column(Float, default=0.0)
    jdi_radio_pharma_pct = Column(Float, default=0.0)
    jdi_radiopharmacies_pct = Column(Float, default=0.0)
    jhs_gp_cmo_pct = Column(Float, default=0.0)
    jhs_llc_cmo_pct = Column(Float, default=0.0)
    jhs_llc_allergy_pct = Column(Float, default=0.0)
    ingrevia_pct = Column(Float, default=0.0)
    jil_jacpl_pct = Column(Float, default=0.0)
    jfl_pct = Column(Float, default=0.0)
    consumer_pct = Column(Float, default=0.0)
    jti_pct = Column(Float, default=0.0)
    jogpl_pct = Column(Float, default=0.0)
    enpro_pct = Column(Float, default=0.0)
    
    created_at = Column(DateTime, server_default=func.now())

class BudgetCalculation(Base):
    __tablename__ = "budget_calculations"
    id = Column(Integer, primary_key=True, autoincrement=True)
    period = Column(String, nullable=False, index=True)
    uid = Column(String, nullable=False, index=True)
    vendor = Column(String)
    service_description = Column(Text)
    tower = Column(String)
    po_entity = Column(String)
    allocation_type = Column(String)
    allocation_basis = Column(String)
    initiative_type = Column(String)
    total_budget = Column(Float, default=0.0)
    
    # Financial splits
    jpm_corporate = Column(Float, default=0.0)
    jphi_corporate = Column(Float, default=0.0)
    biosys_bengaluru = Column(Float, default=0.0)
    biosys_noida = Column(Float, default=0.0)
    biosys_greater_noida = Column(Float, default=0.0)
    biosys_api = Column(Float, default=0.0)
    jgl_dosage = Column(Float, default=0.0)
    jgl_ibp = Column(Float, default=0.0)
    cadista_dosage = Column(Float, default=0.0)
    jdi_radio_pharma = Column(Float, default=0.0)
    jdi_radiopharmacies = Column(Float, default=0.0)
    jhs_gp_cmo = Column(Float, default=0.0)
    jhs_llc_cmo = Column(Float, default=0.0)
    jhs_llc_allergy = Column(Float, default=0.0)
    ingrevia = Column(Float, default=0.0)
    jil_jacpl = Column(Float, default=0.0)
    jfl = Column(Float, default=0.0)
    consumer = Column(Float, default=0.0)
    jti = Column(Float, default=0.0)
    jogpl = Column(Float, default=0.0)
    enpro = Column(Float, default=0.0)
    
    created_at = Column(DateTime, server_default=func.now())

class PivotTowerSummary(Base):
    __tablename__ = "pivot_tower_summary"
    id = Column(Integer, primary_key=True, autoincrement=True)
    tower = Column(String, nullable=False, index=True)
    fy26_actual = Column(Float, default=0.0)
    fy27_budget = Column(Float, default=0.0)
    existing_budget = Column(Float, default=0.0)
    new_initiatives = Column(Float, default=0.0)
    increase_existing = Column(Float, default=0.0)
    total_pct_increase = Column(Float, default=0.0)

