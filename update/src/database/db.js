'use strict';
const path = require('path');
const fs   = require('fs');
require('dotenv').config();

const DB_PATH = process.env.DB_PATH || './database/pharmova_erp.db';
const dbDir   = path.dirname(DB_PATH);
if (!fs.existsSync(dbDir)) fs.mkdirSync(dbDir, { recursive: true });

let _db = null;

function getDb() {
  if (_db) return _db;

  // ── Option 1: better-sqlite3 (native, fastest) ──────────────────
  try {
    const Database = require('better-sqlite3');
    _db = new Database(DB_PATH);
    _db.pragma('journal_mode = WAL');
    _db.pragma('foreign_keys = ON');
    _db.pragma('cache_size = 10000');
    console.log('[DB] ✓ better-sqlite3 loaded');
    return _db;
  } catch(e) {
    console.warn('[DB] better-sqlite3 unavailable:', e.message.split('\n')[0]);
  }

  // ── Option 2: node-sqlite3 (alternative native) ──────────────────
  try {
    _db = buildNodeSqlite3Wrapper();
    console.log('[DB] ✓ node-sqlite3 loaded');
    return _db;
  } catch(e) {
    console.warn('[DB] node-sqlite3 unavailable:', e.message.split('\n')[0]);
  }

  // ── Option 3: sql.js (pure WebAssembly, zero compilation) ────────
  try {
    _db = buildSqlJsWrapper();
    console.log('[DB] ✓ sql.js (WebAssembly) loaded');
    return _db;
  } catch(e) {
    console.warn('[DB] sql.js unavailable:', e.message.split('\n')[0]);
  }

  throw new Error(
    '\n\n❌ No SQLite driver found. Run:\n' +
    '   npm install sql.js\n' +
    'Then restart the server.\n'
  );
}

// ── node-sqlite3 sync wrapper ────────────────────────────────────────
function buildNodeSqlite3Wrapper() {
  const sqlite3 = require('sqlite3');
  const db = new sqlite3.Database(DB_PATH);
  // Note: sqlite3 is async but we force sync with Atomics + SharedArrayBuffer
  // Simple approach: use better-sqlite3-session-store compatible shim
  return makeSyncProxy(db, 'sqlite3');
}

// ── sql.js wrapper ───────────────────────────────────────────────────
function buildSqlJsWrapper() {
  const initSqlJs = require('sql.js');
  let sqlDb;

  // sql.js init is async but we need sync — use deasync trick
  let done = false;
  let err  = null;
  initSqlJs().then(SQL => {
    if (fs.existsSync(DB_PATH)) {
      sqlDb = new SQL.Database(fs.readFileSync(DB_PATH));
    } else {
      sqlDb = new SQL.Database();
    }
    done = true;
  }).catch(e => { err = e; done = true; });

  // Busy-wait (only runs once at startup)
  const now = Date.now();
  while (!done && Date.now() - now < 10000) {
    require('child_process').spawnSync('node', ['-e', ''], { timeout: 100 });
  }
  if (err) throw err;
  if (!sqlDb) throw new Error('sql.js init timeout');

  const save = () => {
    const data = sqlDb.export();
    fs.writeFileSync(DB_PATH, Buffer.from(data));
  };

  return {
    prepare: (sql) => ({
      run(...args) {
        const params = args.flat().map(v => v === undefined ? null : v);
        sqlDb.run(sql, params);
        save();
        const r = sqlDb.exec('SELECT last_insert_rowid() AS id');
        return { lastInsertRowid: r[0]?.values[0]?.[0] || 0, changes: 1 };
      },
      get(...args) {
        const params = args.flat().map(v => v === undefined ? null : v);
        try {
          const stmt = sqlDb.prepare(sql);
          stmt.bind(params);
          if (!stmt.step()) { stmt.free(); return undefined; }
          const row = stmt.getAsObject();
          stmt.free();
          return row;
        } catch(e) { return undefined; }
      },
      all(...args) {
        const params = args.flat().map(v => v === undefined ? null : v);
        try {
          const result = sqlDb.exec(sql, params);
          if (!result[0]) return [];
          return result[0].values.map(row => {
            const obj = {};
            result[0].columns.forEach((c,i) => obj[c] = row[i]);
            return obj;
          });
        } catch(e) { console.error('sql.js all:', e.message); return []; }
      }
    }),
    exec(sql) {
      try { sqlDb.run(sql); save(); } catch(e) {}
    },
    pragma() {},
    close() {},
    transaction(fn) {
      return (...args) => {
        sqlDb.run('BEGIN');
        try { fn(...args); sqlDb.run('COMMIT'); save(); }
        catch(e) { sqlDb.run('ROLLBACK'); throw e; }
      };
    }
  };
}

function makeSyncProxy() {
  throw new Error('node-sqlite3 sync not implemented, using sql.js');
}

function auditLog(db, user, action, table, recordId, oldVals, newVals, ip) {
  try {
    db.prepare(`INSERT INTO audit_log
      (user_id,username,action,table_name,record_id,old_values,new_values,ip_address)
      VALUES (?,?,?,?,?,?,?,?)`).run(
      user?.id||0, user?.username||'system', action, table, recordId,
      oldVals ? JSON.stringify(oldVals) : null,
      newVals ? JSON.stringify(newVals) : null,
      ip||null
    );
  } catch(e) {}
}

module.exports = { getDb, auditLog };
