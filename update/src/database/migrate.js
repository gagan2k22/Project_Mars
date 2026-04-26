'use strict';
// ============================================================
//  DATABASE MIGRATION — run this to upgrade existing DB
//  or use init.js for a fresh install
// ============================================================
const Database = require('better-sqlite3');
const path = require('path');
require('dotenv').config();

const DB_PATH = process.env.DB_PATH || './database/pharmova_erp.db';

const db = new Database(DB_PATH);
db.pragma('journal_mode = WAL');
db.pragma('foreign_keys = ON');

console.log('Running v2 migrations...');

// Add new columns if they don't exist yet
const migrations = [
  // FY27 Actual column
  `ALTER TABLE contracts ADD COLUMN fy27_actual REAL DEFAULT 0`,
  // Remarks column (separate from notes — for mandatory remarks on edits)
  `ALTER TABLE contracts ADD COLUMN remarks TEXT`,
  // CAPEX FY27 actual
  `ALTER TABLE capex ADD COLUMN fy27_actual_inr REAL DEFAULT 0`,
  `ALTER TABLE capex ADD COLUMN fy27_actual_usd REAL DEFAULT 0`,
  `ALTER TABLE capex ADD COLUMN remarks TEXT`,
];

migrations.forEach(sql => {
  try {
    db.exec(sql);
    console.log(`  ✓ ${sql.substring(0, 60)}...`);
  } catch (e) {
    if (e.message.includes('duplicate column')) {
      console.log(`  → Already exists: ${sql.substring(20, 60)}`);
    } else {
      console.error(`  ✗ ${e.message}`);
    }
  }
});

// Enhanced audit_log — add field_changes column
try {
  db.exec(`ALTER TABLE audit_log ADD COLUMN field_changes TEXT`);
  console.log('  ✓ audit_log.field_changes added');
} catch (e) { console.log('  → audit_log.field_changes already exists'); }

// Create changelog view for easy querying
db.exec(`
  CREATE VIEW IF NOT EXISTS v_changelog AS
  SELECT
    al.id,
    al.timestamp,
    al.username,
    u.full_name,
    al.action,
    al.table_name,
    al.record_id,
    al.old_values,
    al.new_values,
    al.ip_address
  FROM audit_log al
  LEFT JOIN users u ON al.username = u.username
  WHERE al.action IN ('CREATE','UPDATE','DELETE')
  ORDER BY al.timestamp DESC;
`);
console.log('  ✓ v_changelog view created');

// Create indexes for performance
const indexes = [
  `CREATE INDEX IF NOT EXISTS idx_contracts_fy27b ON contracts(fy27_budget DESC)`,
  `CREATE INDEX IF NOT EXISTS idx_contracts_fy26a ON contracts(fy26_actual DESC)`,
  `CREATE INDEX IF NOT EXISTS idx_contracts_search ON contracts(vendor, tower, po_entity)`,
  `CREATE INDEX IF NOT EXISTS idx_audit_record ON audit_log(table_name, record_id)`,
  `CREATE INDEX IF NOT EXISTS idx_audit_time ON audit_log(timestamp DESC)`,
];
indexes.forEach(sql => {
  try { db.exec(sql); } catch(e) { /* already exists */ }
});
console.log('  ✓ Performance indexes created');

db.close();
console.log('\n✅ Migration complete!');
