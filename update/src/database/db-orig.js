'use strict';
const Database = require('better-sqlite3');
const path = require('path');
const fs = require('fs');
require('dotenv').config();

const DB_PATH = process.env.DB_PATH || './database/pharmova_erp.db';
const dbDir = path.dirname(DB_PATH);
if (!fs.existsSync(dbDir)) fs.mkdirSync(dbDir, { recursive: true });

let _db = null;

function getDb() {
  if (!_db) {
    _db = new Database(DB_PATH);
    _db.pragma('journal_mode = WAL');
    _db.pragma('foreign_keys = ON');
    _db.pragma('cache_size = 10000');
  }
  return _db;
}

function auditLog(db, user, action, table, recordId, oldVals, newVals, ip) {
  try {
    db.prepare(`INSERT INTO audit_log (user_id,username,action,table_name,record_id,old_values,new_values,ip_address)
                VALUES (?,?,?,?,?,?,?,?)`).run(
      user?.id || 0, user?.username || 'system', action, table, recordId,
      oldVals ? JSON.stringify(oldVals) : null,
      newVals ? JSON.stringify(newVals) : null,
      ip || null
    );
  } catch(e) { console.error('Audit log error:', e.message); }
}

module.exports = { getDb, auditLog };
