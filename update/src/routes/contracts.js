'use strict';
const express = require('express');
const { getDb, auditLog } = require('../database/db');
const { requireAuth, requireAdmin } = require('./auth');
const router = express.Router();

router.use(requireAuth);

// GET /api/contracts  — full list with search + pagination
router.get('/', (req, res) => {
  const db = getDb();
  const { tower, type, vendor, entity, currency, search, page = 1, limit = 100 } = req.query;

  let where = ['c.active = 1'];
  const params = [];

  if (tower)    { where.push('c.tower = ?');          params.push(tower); }
  if (type)     { where.push('c.initiative_type = ?'); params.push(type); }
  if (vendor)   { where.push('c.vendor = ?');          params.push(vendor); }
  if (entity)   { where.push('c.po_entity = ?');       params.push(entity); }
  if (currency) { where.push('c.base_currency = ?');   params.push(currency); }
  if (search) {
    where.push(`(c.uid LIKE ? OR c.vendor LIKE ? OR c.service_description LIKE ?
                 OR c.po_entity LIKE ? OR c.budget_head LIKE ? OR c.owner LIKE ?)`);
    const s = `%${search}%`;
    params.push(s, s, s, s, s, s);
  }

  const wc = 'WHERE ' + where.join(' AND ');
  const lim = Math.min(parseInt(limit) || 100, 500);
  const offset = (Math.max(parseInt(page), 1) - 1) * lim;

  const total = db.prepare(`SELECT COUNT(*) AS cnt FROM contracts c ${wc}`).get(...params).cnt;
  const rows  = db.prepare(`SELECT * FROM contracts c ${wc}
                             ORDER BY c.tower, c.vendor LIMIT ? OFFSET ?`).all(...params, lim, offset);

  res.json({ data: rows, total, page: parseInt(page), limit: lim,
             pages: Math.ceil(total / lim) });
});

// GET /api/contracts/summary
router.get('/summary', (req, res) => {
  const db = getDb();
  const byTower = db.prepare(`
    SELECT tower,
      COUNT(*) as count,
      ROUND(SUM(fy25_actual),2)  as fy25_actual,
      ROUND(SUM(fy26_budget),2)  as fy26_budget,
      ROUND(SUM(fy26_actual),2)  as fy26_actual,
      ROUND(SUM(fy27_budget),2)  as fy27_budget,
      ROUND(SUM(fy27_actual),2)  as fy27_actual
    FROM contracts WHERE active=1
    GROUP BY tower ORDER BY fy27_budget DESC`).all();

  const totals = db.prepare(`
    SELECT COUNT(*) as count,
      ROUND(SUM(fy25_actual),2)  as fy25_actual,
      ROUND(SUM(fy26_budget),2)  as fy26_budget,
      ROUND(SUM(fy26_actual),2)  as fy26_actual,
      ROUND(SUM(fy27_budget),2)  as fy27_budget,
      ROUND(SUM(fy27_actual),2)  as fy27_actual
    FROM contracts WHERE active=1`).get();

  const byInitiative = db.prepare(`
    SELECT initiative_type, COUNT(*) as count,
      ROUND(SUM(fy27_budget),2) as fy27_budget,
      ROUND(SUM(fy27_actual),2) as fy27_actual
    FROM contracts WHERE active=1 GROUP BY initiative_type`).all();

  const byEntity = db.prepare(`
    SELECT po_entity, ROUND(SUM(fy27_budget),2) as fy27_budget, COUNT(*) as count
    FROM contracts WHERE active=1
    GROUP BY po_entity ORDER BY fy27_budget DESC LIMIT 15`).all();

  // Top 25 vendors by spend (FY26 + FY27)
  const top25Vendors = db.prepare(`
    SELECT vendor, tower,
      ROUND(SUM(fy25_actual),2) as fy25_actual,
      ROUND(SUM(fy26_budget),2) as fy26_budget,
      ROUND(SUM(fy26_actual),2) as fy26_actual,
      ROUND(SUM(fy27_budget),2) as fy27_budget,
      ROUND(SUM(fy27_actual),2) as fy27_actual,
      COUNT(*) as contract_count
    FROM contracts WHERE active=1
    GROUP BY vendor
    ORDER BY (SUM(fy26_actual) + SUM(fy27_budget)) DESC
    LIMIT 25`).all();

  res.json({ byTower, totals, byInitiative, byEntity, top25Vendors });
});

// GET /api/contracts/meta/filters
router.get('/meta/filters', (req, res) => {
  const db = getDb();
  const towers   = db.prepare('SELECT DISTINCT tower   FROM contracts WHERE active=1 AND tower IS NOT NULL ORDER BY tower').all().map(r=>r.tower);
  const entities = db.prepare('SELECT DISTINCT po_entity FROM contracts WHERE active=1 AND po_entity IS NOT NULL ORDER BY po_entity').all().map(r=>r.po_entity);
  const vendors  = db.prepare('SELECT DISTINCT vendor  FROM contracts WHERE active=1 ORDER BY vendor').all().map(r=>r.vendor);
  const types    = db.prepare('SELECT DISTINCT initiative_type FROM contracts WHERE active=1 AND initiative_type IS NOT NULL ORDER BY initiative_type').all().map(r=>r.initiative_type);
  res.json({ towers, entities, vendors, types });
});

// GET /api/contracts/:id
router.get('/:id', (req, res) => {
  const db = getDb();
  const row = db.prepare('SELECT * FROM contracts WHERE id=? OR uid=?').get(req.params.id, req.params.id);
  if (!row) return res.status(404).json({ error: 'Not found' });
  res.json(row);
});

// GET /api/contracts/:id/changelog
router.get('/:id/changelog', (req, res) => {
  const db = getDb();
  const contract = db.prepare('SELECT uid FROM contracts WHERE id=? OR uid=?').get(req.params.id, req.params.id);
  if (!contract) return res.status(404).json({ error: 'Not found' });
  const logs = db.prepare(`
    SELECT al.*, u.full_name
    FROM audit_log al
    LEFT JOIN users u ON al.username = u.username
    WHERE al.table_name='contracts' AND al.record_id=?
    ORDER BY al.timestamp DESC`).all(contract.uid);
  res.json(logs);
});

// POST /api/contracts
router.post('/', (req, res) => {
  const db = getDb();
  const d = req.body;
  if (!d.uid || !d.vendor || !d.service_description)
    return res.status(400).json({ error: 'UID, vendor and service required' });
  if (db.prepare('SELECT id FROM contracts WHERE uid=?').get(d.uid))
    return res.status(409).json({ error: 'Contract UID already exists' });

  const r = db.prepare(`INSERT INTO contracts
    (uid,parent_uid,vendor,service_description,budget_head,tower,po_entity,
     allocation_type,allocation_basis,initiative_type,base_currency,contract_yn,
     owner,business_sponsor,fy25_actual,fy26_budget,fy26_actual,fy27_budget,
     fy27_actual,fy26b_fy26a,fy27b_fy26a,service_start,service_end,renewal_date,
     remarks,notes,created_by)
    VALUES (@uid,@parent_uid,@vendor,@service_description,@budget_head,@tower,@po_entity,
     @allocation_type,@allocation_basis,@initiative_type,@base_currency,@contract_yn,
     @owner,@business_sponsor,@fy25_actual,@fy26_budget,@fy26_actual,@fy27_budget,
     @fy27_actual,@fy26b_fy26a,@fy27b_fy26a,@service_start,@service_end,@renewal_date,
     @remarks,@notes,@created_by)`).run({
    ...d,
    fy25_actual: parseFloat(d.fy25_actual) || 0,
    fy26_budget: parseFloat(d.fy26_budget) || 0,
    fy26_actual: parseFloat(d.fy26_actual) || 0,
    fy27_budget: parseFloat(d.fy27_budget) || 0,
    fy27_actual: parseFloat(d.fy27_actual) || 0,
    fy26b_fy26a: parseFloat(d.fy26b_fy26a) || 0,
    fy27b_fy26a: parseFloat(d.fy27b_fy26a) || 0,
    created_by: req.session.user.username
  });
  auditLog(db, req.session.user, 'CREATE', 'contracts', d.uid, null, d, req.ip);
  res.status(201).json({ id: r.lastInsertRowid, uid: d.uid });
});

// PUT /api/contracts/:id
router.put('/:id', (req, res) => {
  const db = getDb();
  const old = db.prepare('SELECT * FROM contracts WHERE id=? OR uid=?').get(req.params.id, req.params.id);
  if (!old) return res.status(404).json({ error: 'Not found' });
  const d = req.body;

  // Build a detailed changelog entry showing exactly what changed
  const changedFields = {};
  const trackFields = ['vendor','service_description','tower','po_entity','initiative_type',
    'base_currency','contract_yn','owner','fy25_actual','fy26_budget','fy26_actual',
    'fy27_budget','fy27_actual','remarks','notes','service_start','service_end'];
  trackFields.forEach(f => {
    if (d[f] !== undefined && String(d[f]) !== String(old[f] ?? '')) {
      changedFields[f] = { from: old[f], to: d[f] };
    }
  });

  db.prepare(`UPDATE contracts SET
    vendor=@vendor, service_description=@service_description, budget_head=@budget_head,
    tower=@tower, po_entity=@po_entity, allocation_type=@allocation_type,
    allocation_basis=@allocation_basis, initiative_type=@initiative_type,
    base_currency=@base_currency, contract_yn=@contract_yn, owner=@owner,
    business_sponsor=@business_sponsor,
    fy25_actual=@fy25_actual, fy26_budget=@fy26_budget, fy26_actual=@fy26_actual,
    fy27_budget=@fy27_budget, fy27_actual=@fy27_actual,
    fy26b_fy26a=@fy26b_fy26a, fy27b_fy26a=@fy27b_fy26a,
    service_start=@service_start, service_end=@service_end, renewal_date=@renewal_date,
    remarks=@remarks, notes=@notes, updated_at=datetime('now')
    WHERE id=@id`).run({ ...d, id: old.id,
      fy27_actual: d.fy27_actual || 0,
      remarks: d.remarks || null
    });

  // Log with field-level diff
  auditLog(db, req.session.user, 'UPDATE', 'contracts', old.uid,
    { summary: changedFields, full: old },
    { summary: changedFields, full: d }, req.ip);

  res.json({ success: true, changed: Object.keys(changedFields) });
});

// DELETE /api/contracts/:id (soft)
router.delete('/:id', requireAdmin, (req, res) => {
  const db = getDb();
  const old = db.prepare('SELECT * FROM contracts WHERE id=? OR uid=?').get(req.params.id, req.params.id);
  if (!old) return res.status(404).json({ error: 'Not found' });
  db.prepare('UPDATE contracts SET active=0, updated_at=datetime("now") WHERE id=?').run(old.id);
  auditLog(db, req.session.user, 'DELETE', 'contracts', old.uid, old, null, req.ip);
  res.json({ success: true });
});

// GET /api/contracts/export/csv  — full CSV download
router.get('/export/csv', (req, res) => {
  const db = getDb();
  const { tower, type, vendor, entity, search } = req.query;
  let where = ['active = 1'];
  const params = [];
  if (tower)  { where.push('tower = ?');          params.push(tower); }
  if (type)   { where.push('initiative_type = ?'); params.push(type); }
  if (vendor) { where.push('vendor = ?');          params.push(vendor); }
  if (entity) { where.push('po_entity = ?');       params.push(entity); }
  if (search) {
    where.push('(uid LIKE ? OR vendor LIKE ? OR service_description LIKE ?)');
    const s = `%${search}%`; params.push(s, s, s);
  }
  const rows = db.prepare(`SELECT uid,parent_uid,vendor,service_description,budget_head,
    tower,po_entity,allocation_type,allocation_basis,initiative_type,base_currency,
    contract_yn,owner,business_sponsor,fy25_actual,fy26_budget,fy26_actual,fy27_budget,
    fy27_actual,remarks,notes,service_start,service_end,renewal_date,created_at,updated_at
    FROM contracts WHERE ${where.join(' AND ')} ORDER BY tower,vendor`).all(...params);

  const headers = ['UID','Parent UID','Vendor','Service Description','Budget Head','Tower',
    'PO Entity','Allocation Type','Allocation Basis','Initiative Type','Currency','Contract',
    'Owner','Business Sponsor','FY25 Actual','FY26 Budget','FY26 Actual','FY27 Budget',
    'FY27 Actual','Remarks','Notes','Service Start','Service End','Renewal Date','Created','Updated'];

  const escape = v => {
    if (v == null) return '';
    const s = String(v);
    return s.includes(',') || s.includes('"') || s.includes('\n')
      ? `"${s.replace(/"/g, '""')}"` : s;
  };

  let csv = headers.join(',') + '\n';
  rows.forEach(r => {
    csv += [r.uid,r.parent_uid,r.vendor,r.service_description,r.budget_head,r.tower,
      r.po_entity,r.allocation_type,r.allocation_basis,r.initiative_type,r.base_currency,
      r.contract_yn,r.owner,r.business_sponsor,r.fy25_actual,r.fy26_budget,r.fy26_actual,
      r.fy27_budget,r.fy27_actual,r.remarks,r.notes,r.service_start,r.service_end,
      r.renewal_date,r.created_at,r.updated_at].map(escape).join(',') + '\n';
  });

  res.setHeader('Content-Type', 'text/csv');
  res.setHeader('Content-Disposition', `attachment; filename="contracts_export_${Date.now()}.csv"`);
  res.send(csv);
});

module.exports = router;
