'use strict';
const express = require('express');
const { getDb } = require('../database/db');
const { requireAuth } = require('./auth');
const router = express.Router();
router.use(requireAuth);

const PERMITTED_COLUMNS = new Set([
  'jpm_corporate','jphi_corporate','biosys_bengaluru','biosys_noida',
  'biosys_greater_noida','biosys_api','jgl_dosage','jgl_ibp','cadista_dosage',
  'jdi_radio_pharma','jdi_radiopharmacies','jhs_gp_cmo','jhs_llc_cmo',
  'jhs_llc_allergy','ingrevia','jil_jacpl','jfl','consumer','jti','jogpl','enpro'
]);

// Helper to validate columns before arbitrary SQL interpolation
function validateColumns(cols) {
  for (const c of cols) {
    if (!PERMITTED_COLUMNS.has(c)) {
      throw new Error(`Invalid column identifier rejected: ${c}`);
    }
  }
}


// GET /api/calculations?period=FY27 Budget&uid=DIT-OPEX-XXX&tower=Infrastructure
router.get('/', (req, res) => {
  const db = getDb();
  const { period, uid, tower, entity, search, page=1, limit=100 } = req.query;
  let where = ['1=1'];
  const params = [];
  if (period)  { where.push('period = ?'); params.push(period); }
  if (uid)     { where.push('uid = ?');    params.push(uid); }
  if (tower)   { where.push('tower = ?');  params.push(tower); }
  if (entity)  { where.push('po_entity = ?'); params.push(entity); }
  if (search)  {
    where.push('(uid LIKE ? OR vendor LIKE ? OR service_description LIKE ?)');
    const s = `%${search}%`; params.push(s,s,s);
  }
  const wc = 'WHERE ' + where.join(' AND ');
  const lim = Math.min(parseInt(limit)||100, 500);
  const offset = (Math.max(parseInt(page),1)-1)*lim;
  const total = db.prepare(`SELECT COUNT(*) as cnt FROM budget_calculations ${wc}`).get(...params).cnt;
  const rows  = db.prepare(`SELECT * FROM budget_calculations ${wc} ORDER BY period,tower,vendor LIMIT ? OFFSET ?`).all(...params, lim, offset);
  res.json({ data: rows, total, page: parseInt(page), limit: lim, pages: Math.ceil(total/lim) });
});

// GET /api/calculations/summary — entity totals by period
router.get('/summary', (req, res) => {
  const db = getDb();
  const { period } = req.query;
  const periods = period ? [period] : ['FY27 Budget','FY26 Budget','FY26 Actual','FY25 Actual'];
  const result = {};
  const entities = ['jpm_corporate','jphi_corporate','biosys_bengaluru','biosys_noida',
    'biosys_greater_noida','biosys_api','jgl_dosage','jgl_ibp','cadista_dosage',
    'jdi_radio_pharma','jdi_radiopharmacies','jhs_gp_cmo','jhs_llc_cmo',
    'jhs_llc_allergy','ingrevia','jil_jacpl','jfl','consumer','jti','jogpl','enpro'];
  
  validateColumns(entities);

  for (const p of periods) {
    const totals = db.prepare(`SELECT ROUND(SUM(total_budget),2) as grand_total,
      ${entities.map(e=>`ROUND(SUM(${e}),2) as ${e}`).join(',')}
      FROM budget_calculations WHERE period = ?`).get(p);
    const byTower = db.prepare(`SELECT tower, ROUND(SUM(total_budget),2) as total,
      COUNT(*) as contracts FROM budget_calculations WHERE period=? GROUP BY tower ORDER BY total DESC`).all(p);
    result[p] = { totals, byTower };
  }
  res.json(result);
});

// GET /api/calculations/entity-view — see how costs split across entities for a contract
router.get('/entity-view/:uid', (req, res) => {
  const db = getDb();
  const rows = db.prepare(`SELECT * FROM budget_calculations WHERE uid=? ORDER BY period`).all(req.params.uid);
  if (!rows.length) return res.status(404).json({ error: 'Not found' });
  // Also get the contract details
  const contract = db.prepare('SELECT * FROM contracts WHERE uid=?').get(req.params.uid);
  res.json({ contract, calculations: rows });
});

// GET /api/calculations/entity-spend — total spend per entity per period
router.get('/entity-spend', (req, res) => {
  const db = getDb();
  const entities = ['jpm_corporate','jphi_corporate','biosys_bengaluru','biosys_noida',
    'biosys_greater_noida','biosys_api','jgl_dosage','jgl_ibp','cadista_dosage',
    'jdi_radio_pharma','jdi_radiopharmacies','jhs_gp_cmo','jhs_llc_cmo',
    'jhs_llc_allergy','ingrevia','jil_jacpl','jfl','consumer','jti','jogpl','enpro'];
  
  validateColumns(entities);
  
  const result = db.prepare(`SELECT period,
    ${entities.map(e=>`ROUND(SUM(${e}),2) as ${e}`).join(',')}
    FROM budget_calculations GROUP BY period ORDER BY period`).all();
  res.json(result);
});

// GET /api/calculations/yoy-by-entity — entity-wise YoY comparison
router.get('/yoy-by-entity', (req, res) => {
  const db = getDb();
  const entities = ['jpm_corporate','jphi_corporate','biosys_bengaluru','biosys_noida',
    'biosys_greater_noida','biosys_api','jgl_dosage','jgl_ibp','cadista_dosage',
    'jdi_radio_pharma','jdi_radiopharmacies','jhs_gp_cmo','jhs_llc_cmo',
    'jhs_llc_allergy','ingrevia','jil_jacpl','jfl','consumer','jti','jogpl','enpro'];
  const entityLabels = ['JPM Corporate','JPHI Corporate','Biosys - Bengaluru','Biosys - Noida',
    'Biosys - Greater Noida','Pharmova - API','JGL - Dosage','JGL - IBP','Cadista - Dosage',
    'JDI - Radio Pharmaceuticals','JDI - Radiopharmacies','JHS GP CMO','JHS LLC - CMO',
    'JHS LLC - Allergy','Ingrevia','JIL - JACPL','JFL','Consumer','JTI','JOGPL','Enpro'];
  const periods = ['FY25 Actual','FY26 Budget','FY26 Actual','FY27 Budget'];
  
  validateColumns(entities);
  
  const result = entities.map((e, idx) => {
    const row = { entity: entityLabels[idx], entity_key: e };
    for (const p of periods) {
      const val = db.prepare(`SELECT ROUND(SUM(${e}),2) as v FROM budget_calculations WHERE period=?`).get(p);
      row[p.replace(/ /g,'_').toLowerCase()] = val?.v || 0;
    }
    return row;
  });
  res.json(result);
});

module.exports = router;
