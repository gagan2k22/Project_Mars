'use strict';
// ===== CAPEX ROUTES =====
const express = require('express');
const { getDb, auditLog } = require('../database/db');
const { requireAuth, requireAdmin } = require('./auth');

const capexRouter = express.Router();
capexRouter.use(requireAuth);

capexRouter.get('/', (req, res) => {
  const db = getDb();
  const { tower, type, entity, search } = req.query;
  let where = ['active = 1'];
  const params = [];
  if (tower)  { where.push('tower = ?'); params.push(tower); }
  if (type)   { where.push('initiative_type = ?'); params.push(type); }
  if (entity) { where.push('entity_name = ?'); params.push(entity); }
  if (search) {
    where.push('(uid LIKE ? OR vendor_name LIKE ? OR capex_description LIKE ? OR entity_name LIKE ?)');
    const s = `%${search}%`; params.push(s,s,s,s);
  }
  const wc = 'WHERE ' + where.join(' AND ');
  const rows = db.prepare(`SELECT * FROM capex ${wc} ORDER BY tower, entity_name`).all(...params);
  const summary = db.prepare(`SELECT tower, COUNT(*) as count, ROUND(SUM(fy27_budget_inr),2) as budget_inr, ROUND(SUM(fy27_budget_usd),2) as budget_usd FROM capex WHERE active=1 GROUP BY tower ORDER BY budget_inr DESC`).all();
  const total = db.prepare(`SELECT COUNT(*) as count, ROUND(SUM(fy27_budget_inr),2) as budget_inr, ROUND(SUM(fy27_budget_usd),2) as budget_usd FROM capex WHERE active=1`).get();
  res.json({ data: rows, summary, total });
});

capexRouter.post('/', (req, res) => {
  const db = getDb();
  const d = req.body;
  if (!d.uid) return res.status(400).json({ error: 'UID required' });
  const stmt = db.prepare(`INSERT INTO capex (uid,company,business,entity_name,owner_name,tower,vendor_name,capex_description,qty,initiative_type,fy27_budget_inr,fy27_budget_usd,category,remark,created_by) VALUES (@uid,@company,@business,@entity_name,@owner_name,@tower,@vendor_name,@capex_description,@qty,@initiative_type,@fy27_budget_inr,@fy27_budget_usd,@category,@remark,@created_by)`);
  const r = stmt.run({ ...d, qty: d.qty||1, fy27_budget_inr: d.fy27_budget_inr||0, fy27_budget_usd: d.fy27_budget_usd||0, created_by: req.session.user.username });
  auditLog(db, req.session.user, 'CREATE', 'capex', d.uid, null, d, req.ip);
  res.status(201).json({ id: r.lastInsertRowid });
});

capexRouter.put('/:id', (req, res) => {
  const db = getDb();
  const old = db.prepare('SELECT * FROM capex WHERE id = ? OR uid = ?').get(req.params.id, req.params.id);
  if (!old) return res.status(404).json({ error: 'Not found' });
  const d = req.body;
  db.prepare(`UPDATE capex SET company=@company,business=@business,entity_name=@entity_name,owner_name=@owner_name,tower=@tower,vendor_name=@vendor_name,capex_description=@capex_description,qty=@qty,initiative_type=@initiative_type,fy27_budget_inr=@fy27_budget_inr,fy27_budget_usd=@fy27_budget_usd,category=@category,remark=@remark,updated_at=datetime('now') WHERE id=@id`).run({ ...d, id: old.id });
  auditLog(db, req.session.user, 'UPDATE', 'capex', old.uid, old, d, req.ip);
  res.json({ success: true });
});

capexRouter.delete('/:id', requireAdmin, (req, res) => {
  const db = getDb();
  const old = db.prepare('SELECT * FROM capex WHERE id = ? OR uid = ?').get(req.params.id, req.params.id);
  if (!old) return res.status(404).json({ error: 'Not found' });
  db.prepare('UPDATE capex SET active=0, updated_at=datetime("now") WHERE id=?').run(old.id);
  auditLog(db, req.session.user, 'DELETE', 'capex', old.uid, old, null, req.ip);
  res.json({ success: true });
});

// ===== BOA ROUTES =====
const boaRouter = express.Router();
boaRouter.use(requireAuth);
boaRouter.get('/', (req, res) => {
  const db = getDb();
  const { period } = req.query;
  let rows;
  if (period) rows = db.prepare('SELECT * FROM boa_allocation WHERE period = ? ORDER BY vendor_service').all(period);
  else rows = db.prepare('SELECT * FROM boa_allocation ORDER BY period, vendor_service').all();
  const periods = db.prepare('SELECT DISTINCT period FROM boa_allocation ORDER BY period').all().map(r=>r.period);
  res.json({ data: rows, periods });
});

// ===== DASHBOARD ROUTES =====
const dashRouter = express.Router();
dashRouter.use(requireAuth);
dashRouter.get('/', (req, res) => {
  const db = getDb();
  const opexTotals = db.prepare(`SELECT ROUND(SUM(fy25_actual),2) as fy25, ROUND(SUM(fy26_budget),2) as fy26b, ROUND(SUM(fy26_actual),2) as fy26a, ROUND(SUM(fy27_budget),2) as fy27 FROM contracts WHERE active=1`).get();
  const capexTotal = db.prepare(`SELECT COUNT(*) as projects, ROUND(SUM(fy27_budget_inr),2) as budget_inr, ROUND(SUM(fy27_budget_usd),2) as budget_usd FROM capex WHERE active=1`).get();
  const contractCount = db.prepare(`SELECT COUNT(*) as total, SUM(CASE WHEN initiative_type LIKE '%New%' THEN 1 ELSE 0 END) as new_count FROM contracts WHERE active=1`).get();
  const byTower = db.prepare(`SELECT tower, ROUND(SUM(fy26_actual),2) as fy26a, ROUND(SUM(fy27_budget),2) as fy27b FROM contracts WHERE active=1 GROUP BY tower ORDER BY fy27b DESC`).all();
  const topVendors = db.prepare(`SELECT vendor, ROUND(SUM(fy27_budget),2) as fy27b, COUNT(*) as contracts FROM contracts WHERE active=1 GROUP BY vendor ORDER BY fy27b DESC LIMIT 10`).all();
  const newInitiatives = db.prepare(`SELECT ROUND(SUM(fy27_budget),2) as budget, COUNT(*) as count FROM contracts WHERE active=1 AND initiative_type LIKE '%New%'`).get();
  const recentAudit = db.prepare(`SELECT * FROM audit_log ORDER BY timestamp DESC LIMIT 10`).all();
  res.json({ opexTotals, capexTotal, contractCount, byTower, topVendors, newInitiatives, recentAudit });
});

// ===== REPORTS ROUTES =====
const reportsRouter = express.Router();
reportsRouter.use(requireAuth);
reportsRouter.get('/yoy', (req, res) => {
  const db = getDb();
  const data = db.prepare(`SELECT tower, ROUND(SUM(fy25_actual),2) as fy25, ROUND(SUM(fy26_budget),2) as fy26b, ROUND(SUM(fy26_actual),2) as fy26a, ROUND(SUM(fy27_budget),2) as fy27b FROM contracts WHERE active=1 GROUP BY tower ORDER BY fy27b DESC`).all();
  res.json(data);
});
reportsRouter.get('/variance', (req, res) => {
  const db = getDb();
  const data = db.prepare(`SELECT uid, vendor, service_description, tower, po_entity, fy26_actual, fy27_budget, ROUND(fy27_budget - fy26_actual, 2) as abs_change, ROUND(CASE WHEN fy26_actual > 0 THEN (fy27_budget - fy26_actual) / fy26_actual * 100 ELSE NULL END, 2) as pct_change FROM contracts WHERE active=1 ORDER BY abs_change DESC`).all();
  res.json(data);
});
reportsRouter.get('/audit', requireAdmin, (req, res) => {
  const db = getDb();
  const { user, table, from, to, limit = 100 } = req.query;
  let where = [];
  const params = [];
  if (user)  { where.push('username = ?'); params.push(user); }
  if (table) { where.push('table_name = ?'); params.push(table); }
  if (from)  { where.push('timestamp >= ?'); params.push(from); }
  if (to)    { where.push('timestamp <= ?'); params.push(to); }
  const wc = where.length ? 'WHERE ' + where.join(' AND ') : '';
  const rows = db.prepare(`SELECT * FROM audit_log ${wc} ORDER BY timestamp DESC LIMIT ?`).all(...params, parseInt(limit));
  res.json(rows);
});

// ===== BACKUP ROUTES =====
const backupRouter = express.Router();
backupRouter.use(requireAuth);
const { createBackup, listBackups, restoreBackup } = require('../backup');
backupRouter.get('/', (req, res) => {
  const db = getDb();
  const rows = db.prepare('SELECT * FROM backups ORDER BY created_at DESC LIMIT 50').all();
  res.json(rows);
});
backupRouter.post('/create', (req, res) => {
  try {
    const file = createBackup(req.session.user.username);
    const stats = require('fs').statSync(file);
    getDb().prepare('INSERT INTO backups (filename, size_bytes, created_by) VALUES (?,?,?)').run(require('path').basename(file), stats.size, req.session.user.username);
    auditLog(getDb(), req.session.user, 'BACKUP_CREATE', 'backups', file, null, null, req.ip);
    res.json({ success: true, file: require('path').basename(file), size: stats.size });
  } catch(e) { res.status(500).json({ error: e.message }); }
});
backupRouter.get('/download/:filename', requireAdmin, (req, res) => {
  const filePath = require('path').join('./backups', req.params.filename);
  if (!require('fs').existsSync(filePath)) return res.status(404).json({ error: 'File not found' });
  res.download(filePath);
});
backupRouter.post('/restore/:filename', requireAdmin, (req, res) => {
  try {
    restoreBackup(req.params.filename);
    auditLog(getDb(), req.session.user, 'BACKUP_RESTORE', 'backups', req.params.filename, null, null, req.ip);
    res.json({ success: true, message: 'Database restored. Please restart the server.' });
  } catch(e) { res.status(500).json({ error: e.message }); }
});

// ===== USERS ROUTES =====
const usersRouter = express.Router();
usersRouter.use(requireAdmin);
const bcrypt = require('bcryptjs');
usersRouter.get('/', (req, res) => {
  const rows = getDb().prepare('SELECT id,username,full_name,role,email,active,created_at,last_login FROM users ORDER BY username').all();
  res.json(rows);
});
usersRouter.post('/', (req, res) => {
  const { username, password, full_name, role, email } = req.body;
  if (!username || !password) return res.status(400).json({ error: 'Username and password required' });
  try {
    const r = getDb().prepare('INSERT INTO users (username,password,full_name,role,email) VALUES (?,?,?,?,?)').run(username, bcrypt.hashSync(password, 10), full_name, role||'viewer', email);
    res.status(201).json({ id: r.lastInsertRowid });
  } catch(e) { res.status(409).json({ error: 'Username exists' }); }
});
usersRouter.put('/:id', (req, res) => {
  const { full_name, role, email, active, password } = req.body;
  const db = getDb();
  if (password) db.prepare('UPDATE users SET password=? WHERE id=?').run(bcrypt.hashSync(password, 10), req.params.id);
  db.prepare('UPDATE users SET full_name=?,role=?,email=?,active=? WHERE id=?').run(full_name, role, email, active?1:0, req.params.id);
  res.json({ success: true });
});
usersRouter.delete('/:id', (req, res) => {
  if (parseInt(req.params.id) === req.session.user.id) return res.status(400).json({ error: 'Cannot delete yourself' });
  getDb().prepare('UPDATE users SET active=0 WHERE id=?').run(req.params.id);
  res.json({ success: true });
});

module.exports = { capexRouter, boaRouter, dashRouter, reportsRouter, backupRouter, usersRouter };

// ── Enhanced Dashboard with full data ──────────────────────────────────
const dashRouterV2 = require('express').Router();
const { requireAuth: _reqAuth } = require('./auth');
dashRouterV2.use(_reqAuth);
dashRouterV2.get('/', (req, res) => {
  const db = require('../database/db').getDb();
  const opexTotals = db.prepare(`SELECT
    ROUND(SUM(fy25_actual),2) as fy25,
    ROUND(SUM(fy26_budget),2) as fy26b,
    ROUND(SUM(fy26_actual),2) as fy26a,
    ROUND(SUM(fy27_budget),2) as fy27b,
    ROUND(SUM(fy27_actual),2) as fy27a,
    ROUND(SUM(fy26_budget_usd),2) as fy26b_usd,
    ROUND(SUM(fy27_budget_usd),2) as fy27b_usd
    FROM contracts WHERE active=1`).get();
  const capexTotal = db.prepare(`SELECT COUNT(*) as projects,
    ROUND(SUM(fy27_budget_inr),2) as budget_inr,
    ROUND(SUM(fy27_budget_usd),2) as budget_usd
    FROM capex WHERE active=1`).get();
  const contractCount = db.prepare(`SELECT COUNT(*) as total,
    SUM(CASE WHEN initiative_type LIKE '%New%' THEN 1 ELSE 0 END) as new_count,
    SUM(CASE WHEN contract_yn='Yes' THEN 1 ELSE 0 END) as contracted
    FROM contracts WHERE active=1`).get();
  const byTower = db.prepare(`SELECT tower,
    ROUND(SUM(fy25_actual),2) as fy25,
    ROUND(SUM(fy26_budget),2) as fy26b,
    ROUND(SUM(fy26_actual),2) as fy26a,
    ROUND(SUM(fy27_budget),2) as fy27b,
    COUNT(*) as cnt
    FROM contracts WHERE active=1 GROUP BY tower ORDER BY fy27b DESC`).all();
  const topVendors = db.prepare(`SELECT vendor,
    ROUND(SUM(fy25_actual),2) as fy25,
    ROUND(SUM(fy26_actual),2) as fy26a,
    ROUND(SUM(fy27_budget),2) as fy27b,
    COUNT(*) as contracts
    FROM contracts WHERE active=1 GROUP BY vendor ORDER BY fy27b DESC LIMIT 25`).all();
  const newInitiatives = db.prepare(`SELECT ROUND(SUM(fy27_budget),2) as budget,
    COUNT(*) as count FROM contracts WHERE active=1 AND initiative_type LIKE '%New%'`).get();
  const pivotSummary = db.prepare('SELECT * FROM pivot_tower_summary ORDER BY fy27_budget DESC').all();
  const entitySpend = db.prepare(`SELECT period,
    ROUND(SUM(jpm_corporate),2) as jpm_corporate,
    ROUND(SUM(ingrevia),2) as ingrevia,
    ROUND(SUM(jdi_radiopharmacies),2) as jdi_radiopharmacies,
    ROUND(SUM(jhs_llc_cmo),2) as jhs_llc_cmo,
    ROUND(SUM(biosys_bengaluru),2) as biosys_bengaluru,
    ROUND(SUM(jgl_dosage),2) as jgl_dosage,
    ROUND(SUM(jdi_radio_pharma),2) as jdi_radio_pharma,
    ROUND(SUM(biosys_greater_noida),2) as biosys_greater_noida,
    ROUND(SUM(jil_jacpl),2) as jil_jacpl,
    ROUND(SUM(jhs_gp_cmo),2) as jhs_gp_cmo
    FROM budget_calculations GROUP BY period ORDER BY period`).all();
  const recentAudit = db.prepare('SELECT * FROM audit_log ORDER BY timestamp DESC LIMIT 10').all();
  const settings = {};
  db.prepare('SELECT key,value FROM app_settings').all().forEach(r => settings[r.key]=r.value);
  res.json({ opexTotals, capexTotal, contractCount, byTower, topVendors, 
             newInitiatives, pivotSummary, entitySpend, recentAudit, settings });
});

// Override the dashRouter export
Object.assign(module.exports, { dashRouter: dashRouterV2 });
