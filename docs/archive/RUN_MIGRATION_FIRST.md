# ⚠️ DATABASE MIGRATION REQUIRED

## CRITICAL: Run Database Migration Before Testing

The backend code has been updated with new database schema changes:

### New Table Created:
- `actual_approvals` - Stores approval requests for actual amounts exceeding budget

### New Columns Added to `service_master`:
- `pr_number` (VARCHAR)
- `pr_date` (DATETIME)
- `po_number` (VARCHAR)
- `po_date` (DATETIME)

## How to Run Migration

### Option 1: Using create_tables.py (Recommended)
```bash
cd backend
python create_tables.py
```

### Option 2: Manual SQL (if needed)
```sql
-- Add PR/PO columns to service_master
ALTER TABLE service_master ADD COLUMN pr_number VARCHAR;
ALTER TABLE service_master ADD COLUMN pr_date DATETIME;
ALTER TABLE service_master ADD COLUMN po_number VARCHAR;
ALTER TABLE service_master ADD COLUMN po_date DATETIME;

-- Create actual_approvals table
CREATE TABLE actual_approvals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_id INTEGER NOT NULL,
    fy VARCHAR NOT NULL,
    budget_amount REAL,
    requested_actual REAL,
    status VARCHAR DEFAULT 'PENDING_APPROVAL',
    remarks TEXT,
    requested_by INTEGER,
    requested_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    approved_by INTEGER,
    approved_at DATETIME,
    rejection_remarks TEXT,
    FOREIGN KEY (service_id) REFERENCES service_master(id),
    FOREIGN KEY (requested_by) REFERENCES users(id),
    FOREIGN KEY (approved_by) REFERENCES users(id)
);

CREATE INDEX idx_actual_approvals_status ON actual_approvals(status);
CREATE INDEX idx_actual_approvals_fy ON actual_approvals(fy);
```

## After Migration

1. ✅ Restart the backend server
2. ✅ Test the approval workflow
3. ✅ Verify PR/PO fields are visible

## Testing Checklist

- [ ] Create a budget entry with actual <= budget (should auto-approve)
- [ ] Create a budget entry with actual > budget (should require approval)
- [ ] Admin can view pending approvals
- [ ] Admin can approve/reject requests
- [ ] PR/PO fields can be updated
- [ ] PO Date validation works (must be >= PR Date)

---
**Created**: 2026-01-03
**Run this BEFORE testing the new features!**
