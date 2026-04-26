'use strict';
const express = require('express');
const { getDb } = require('../database/db');
const { requireAuth } = require('./auth');
const router = express.Router();
router.use(requireAuth);

// GET /api/boa?period=FY27B
router.get('/', (req, res) => {
  const db = getDb();
  const { period } = req.query;
  let rows, periods;
  if (period) rows = db.prepare('SELECT * FROM boa_allocation WHERE period=? ORDER BY vendor_service').all(period);
  else rows = db.prepare('SELECT * FROM boa_allocation ORDER BY period,vendor_service').all();
  periods = db.prepare('SELECT DISTINCT period FROM boa_allocation ORDER BY period').all().map(r=>r.period);
  res.json({ data: rows, periods });
});

// GET /api/boa/entity-comparison — compare same basis across all 4 periods
router.get('/entity-comparison', (req, res) => {
  const db = getDb();
  const { basis } = req.query;
  if (!basis) {
    const bases = db.prepare('SELECT DISTINCT vendor_service FROM boa_allocation WHERE period="FY27B" ORDER BY vendor_service').all().map(r=>r.vendor_service);
    return res.json({ bases });
  }
  const rows = db.prepare('SELECT * FROM boa_allocation WHERE vendor_service=? ORDER BY period').all(basis);
  res.json(rows);
});

// GET /api/boa/summary — totals by period and entity
router.get('/summary', (req, res) => {
  const db = getDb();
  const entities = ['jpm_corporate','jphi_corporate','biosys_bengaluru','biosys_noida',
    'biosys_greater_noida','biosys_api','jgl_dosage','jgl_ibp','cadista_dosage',
    'jdi_radio_pharma','jdi_radiopharmacies','jhs_gp_cmo','jhs_llc_cmo',
    'jhs_llc_allergy','ingrevia','jil_jacpl','jfl','consumer','jti','jogpl','enpro'];
  const result = db.prepare(`SELECT period,
    ${entities.map(e=>`ROUND(SUM(${e}),2) as ${e}`).join(',')},
    COUNT(*) as basis_count
    FROM boa_allocation GROUP BY period ORDER BY period`).all();
  res.json(result);
});

// GET /api/boa/headcount-trend — employee/mailbox count trend
router.get('/headcount-trend', (req, res) => {
  const db = getDb();
  const rows = db.prepare(`SELECT period, vendor_service, total_count, basis_of_allocation
    FROM boa_allocation WHERE basis_of_allocation IN ('Employee Count','Mailbox','EndPoints','End Points')
    ORDER BY basis_of_allocation, period`).all();
  res.json(rows);
});

module.exports = router;
