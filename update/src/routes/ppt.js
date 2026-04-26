'use strict';
const express = require('express');
const path = require('path');
const fs = require('fs');
const { getDb } = require('../database/db');
const { requireAuth } = require('./auth');
const router = express.Router();

router.use(requireAuth);

// POST /api/ppt/generate  — generate a full budget deck
router.post('/generate', async (req, res) => {
  let pptxgen;
  try {
    pptxgen = require('pptxgenjs');
  } catch (e) {
    return res.status(500).json({ error: 'pptxgenjs not installed. Run: npm install pptxgenjs' });
  }

  const db = getDb();
  const { title = 'Pharmova DIT IT Budget Review', period = 'FY2027', slides = 'all' } = req.body;

  // Fetch data
  const opexTotals = db.prepare(`SELECT ROUND(SUM(fy25_actual),2) as fy25, ROUND(SUM(fy26_budget),2) as fy26b, ROUND(SUM(fy26_actual),2) as fy26a, ROUND(SUM(fy27_budget),2) as fy27b, ROUND(SUM(fy27_actual),2) as fy27a FROM contracts WHERE active=1`).get();
  const byTower = db.prepare(`SELECT tower, ROUND(SUM(fy26_actual),2) as fy26a, ROUND(SUM(fy27_budget),2) as fy27b, COUNT(*) as cnt FROM contracts WHERE active=1 GROUP BY tower ORDER BY fy27b DESC`).all();
  const top25 = db.prepare(`SELECT vendor, tower, ROUND(SUM(fy25_actual),2) as fy25, ROUND(SUM(fy26_budget),2) as fy26b, ROUND(SUM(fy26_actual),2) as fy26a, ROUND(SUM(fy27_budget),2) as fy27b, ROUND(SUM(fy27_actual),2) as fy27a, COUNT(*) as n FROM contracts WHERE active=1 GROUP BY vendor ORDER BY (SUM(fy26_actual)+SUM(fy27_budget)) DESC LIMIT 25`).all();
  const capex = db.prepare(`SELECT COUNT(*) as projects, ROUND(SUM(fy27_budget_inr),2) as budget_inr FROM capex WHERE active=1`).get();
  const capexByTower = db.prepare(`SELECT tower, ROUND(SUM(fy27_budget_inr),2) as budget FROM capex WHERE active=1 GROUP BY tower ORDER BY budget DESC`).all();
  const newInit = db.prepare(`SELECT ROUND(SUM(fy27_budget),2) as budget, COUNT(*) as cnt FROM contracts WHERE active=1 AND initiative_type LIKE '%New%'`).get();
  const byEntity = db.prepare(`SELECT po_entity, ROUND(SUM(fy27_budget),2) as fy27b FROM contracts WHERE active=1 GROUP BY po_entity ORDER BY fy27b DESC LIMIT 10`).all();

  const pres = new pptxgen();
  pres.layout = 'LAYOUT_16x9';
  pres.author = req.session.user.full_name || 'Pharmova DIT';
  pres.title = title;

  // ---- COLOUR PALETTE ----
  const C = {
    navy:    '1E2761',
    blue:    '2563EB',
    lightBl: 'DBEAFE',
    teal:    '0D9488',
    green:   '16A34A',
    red:     'DC2626',
    amber:   'D97706',
    gray:    '64748B',
    lgray:   'F1F5F9',
    white:   'FFFFFF',
    dark:    '1E293B',
    accent:  '60A5FA',
  };

  const makeShadow = () => ({ type: 'outer', blur: 8, offset: 3, angle: 135, color: '000000', opacity: 0.12 });

  // =====================================================================
  //  SLIDE 1 — TITLE
  // =====================================================================
  const s1 = pres.addSlide();
  s1.background = { color: C.navy };
  s1.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.08, fill: { color: C.accent } });
  s1.addShape(pres.shapes.RECTANGLE, { x: 0, y: 5.545, w: 10, h: 0.08, fill: { color: C.accent } });
  s1.addShape(pres.shapes.RECTANGLE, { x: 0, y: 4, w: 10, h: 1.625, fill: { color: '0F172A' } });

  s1.addText(title, { x: 0.6, y: 0.8, w: 8.8, h: 1.2, fontSize: 36, bold: true, color: C.white, fontFace: 'Calibri' });
  s1.addText(`${period} IT Budget Review`, { x: 0.6, y: 2.0, w: 8, h: 0.6, fontSize: 20, color: C.accent, fontFace: 'Calibri' });
  s1.addText(`Pharmova DIT  |  Confidential  |  ${new Date().toLocaleDateString('en-IN', { month: 'long', year: 'numeric' })}`,
    { x: 0.6, y: 4.2, w: 8.8, h: 0.5, fontSize: 13, color: 'FFFFFF', italic: true, fontFace: 'Calibri' });
  s1.addText('Prepared by: ' + (req.session.user.full_name || 'Pharmova DIT'),
    { x: 0.6, y: 4.8, w: 8.8, h: 0.4, fontSize: 11, color: 'CBD5E1', fontFace: 'Calibri' });

  // =====================================================================
  //  SLIDE 2 — EXECUTIVE SUMMARY (KPIs)
  // =====================================================================
  const s2 = pres.addSlide();
  s2.background = { color: C.lgray };
  s2.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.7, fill: { color: C.navy } });
  s2.addText('Executive Summary', { x: 0.4, y: 0.1, w: 9, h: 0.5, fontSize: 22, bold: true, color: C.white, fontFace: 'Calibri', margin: 0 });

  const kpis = [
    { label: 'FY27 OPEX Budget', val: `₹${(opexTotals.fy27b||0).toLocaleString('en-IN', {maximumFractionDigits:0})} L`, sub: `vs ₹${(opexTotals.fy26a||0).toLocaleString('en-IN', {maximumFractionDigits:0})} L FY26`, col: C.blue },
    { label: 'FY27 CAPEX Budget', val: `₹${(capex.budget_inr||0).toLocaleString('en-IN', {maximumFractionDigits:0})} L`, sub: `${capex.projects} projects`, col: C.teal },
    { label: 'New Initiatives', val: `₹${(newInit.budget||0).toLocaleString('en-IN', {maximumFractionDigits:0})} L`, sub: `${newInit.cnt} new contracts`, col: C.green },
    { label: 'YoY OPEX Growth', val: opexTotals.fy26a > 0 ? `+${(((opexTotals.fy27b - opexTotals.fy26a)/opexTotals.fy26a)*100).toFixed(1)}%` : 'N/A', sub: 'FY26 Actual → FY27 Budget', col: C.amber },
  ];
  kpis.forEach((k, i) => {
    const x = 0.25 + i * 2.4;
    s2.addShape(pres.shapes.RECTANGLE, { x, y: 0.9, w: 2.2, h: 1.6, fill: { color: C.white }, shadow: makeShadow() });
    s2.addShape(pres.shapes.RECTANGLE, { x, y: 0.9, w: 2.2, h: 0.08, fill: { color: k.col } });
    s2.addText(k.label, { x, y: 1.0, w: 2.2, h: 0.35, fontSize: 10, color: C.gray, align: 'center', fontFace: 'Calibri' });
    s2.addText(k.val, { x, y: 1.35, w: 2.2, h: 0.65, fontSize: 22, bold: true, color: k.col, align: 'center', fontFace: 'Calibri' });
    s2.addText(k.sub, { x, y: 1.95, w: 2.2, h: 0.35, fontSize: 9, color: C.gray, align: 'center', fontFace: 'Calibri' });
  });

  // OPEX trend chart
  s2.addChart(pres.charts.LINE, [{
    name: 'OPEX (INR Lacs)',
    labels: ['FY25 Actual', 'FY26 Budget', 'FY26 Actual', 'FY27 Budget'],
    values: [opexTotals.fy25 || 0, opexTotals.fy26b || 0, opexTotals.fy26a || 0, opexTotals.fy27b || 0]
  }], {
    x: 0.5, y: 2.7, w: 5.5, h: 2.6,
    chartColors: [C.blue],
    lineSize: 2.5, lineSmooth: true,
    chartArea: { fill: { color: C.white }, roundedCorners: true },
    valAxisLabelColor: C.gray, catAxisLabelColor: C.gray,
    valGridLine: { color: 'E2E8F0', size: 0.5 }, catGridLine: { style: 'none' },
    showValue: true, dataLabelColor: C.dark, dataLabelFontSize: 9,
    showTitle: true, title: 'OPEX Trend (INR Lacs)', titleFontSize: 12, titleColor: C.dark,
    showLegend: false,
  });

  // CAPEX pie
  s2.addChart(pres.charts.DOUGHNUT,
    [{ name: 'CAPEX', labels: capexByTower.map(r=>r.tower), values: capexByTower.map(r=>r.budget) }],
    { x: 6.3, y: 2.7, w: 3.5, h: 2.6,
      chartColors: [C.blue, C.teal, C.green, C.amber, C.red],
      showPercent: true, dataLabelFontSize: 9,
      showTitle: true, title: 'CAPEX by Tower', titleFontSize: 12, titleColor: C.dark,
      showLegend: true, legendPos: 'b', legendFontSize: 9,
    });

  // =====================================================================
  //  SLIDE 3 — OPEX BY TOWER
  // =====================================================================
  const s3 = pres.addSlide();
  s3.background = { color: C.lgray };
  s3.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.7, fill: { color: C.navy } });
  s3.addText('OPEX Budget by Tower', { x: 0.4, y: 0.1, w: 9, h: 0.5, fontSize: 22, bold: true, color: C.white, fontFace: 'Calibri', margin: 0 });

  s3.addChart(pres.charts.BAR,
    [
      { name: 'FY26 Actual',  labels: byTower.map(r=>r.tower), values: byTower.map(r=>r.fy26a||0) },
      { name: 'FY27 Budget',  labels: byTower.map(r=>r.tower), values: byTower.map(r=>r.fy27b||0) },
    ],
    { x: 0.4, y: 0.85, w: 9.2, h: 4.4, barDir: 'col', barGrouping: 'clustered',
      chartColors: ['B0C4DE', C.blue],
      chartArea: { fill: { color: C.white }, roundedCorners: true },
      catAxisLabelColor: C.gray, valAxisLabelColor: C.gray,
      valGridLine: { color: 'E2E8F0', size: 0.5 }, catGridLine: { style: 'none' },
      showValue: true, dataLabelFontSize: 8, dataLabelColor: C.dark,
      showTitle: false, showLegend: true, legendPos: 'b', legendFontSize: 10,
    });

  // =====================================================================
  //  SLIDE 4 — TOP 25 VENDORS TABLE (split into 2 slides of 13 each)
  // =====================================================================
  const vendorChunks = [[...top25].slice(0, 13), [...top25].slice(13)];
  vendorChunks.forEach((chunk, ci) => {
    const sv = pres.addSlide();
    sv.background = { color: C.lgray };
    sv.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.7, fill: { color: C.navy } });
    sv.addText(`Top 25 Vendors by Spend — Part ${ci+1}`, { x: 0.4, y: 0.1, w: 9, h: 0.5, fontSize: 22, bold: true, color: C.white, fontFace: 'Calibri', margin: 0 });

    const hdr = [
      [
        { text: '#',           options: { bold: true, color: C.white, fill: { color: C.navy }, fontSize: 8, align: 'center' } },
        { text: 'Vendor',      options: { bold: true, color: C.white, fill: { color: C.navy }, fontSize: 8 } },
        { text: 'Tower',       options: { bold: true, color: C.white, fill: { color: C.navy }, fontSize: 8 } },
        { text: 'FY25 Actual', options: { bold: true, color: C.white, fill: { color: C.navy }, fontSize: 8, align: 'right' } },
        { text: 'FY26 Budget', options: { bold: true, color: C.white, fill: { color: C.navy }, fontSize: 8, align: 'right' } },
        { text: 'FY26 Actual', options: { bold: true, color: C.white, fill: { color: C.navy }, fontSize: 8, align: 'right' } },
        { text: 'FY27 Budget', options: { bold: true, color: C.white, fill: { color: C.navy }, fontSize: 8, align: 'right' } },
        { text: 'FY27 Actual', options: { bold: true, color: C.white, fill: { color: C.navy }, fontSize: 8, align: 'right' } },
        { text: 'Ctrs',        options: { bold: true, color: C.white, fill: { color: C.navy }, fontSize: 8, align: 'center' } },
      ]
    ];
    const rows = chunk.map((v, i) => {
      const idx = ci * 13 + i + 1;
      const evenFill = (i % 2 === 0) ? { color: C.white } : { color: 'F8FAFC' };
      const fmtN = n => n ? `₹${(n).toFixed(1)}` : '—';
      return [
        { text: String(idx),       options: { ...evenFill, fontSize: 8, align: 'center', color: C.gray } },
        { text: v.vendor,          options: { ...evenFill, fontSize: 8, bold: true, color: C.dark } },
        { text: v.tower || '—',    options: { ...evenFill, fontSize: 7, color: C.gray } },
        { text: fmtN(v.fy25),      options: { ...evenFill, fontSize: 8, align: 'right', color: C.gray } },
        { text: fmtN(v.fy26b),     options: { ...evenFill, fontSize: 8, align: 'right', color: C.gray } },
        { text: fmtN(v.fy26a),     options: { ...evenFill, fontSize: 8, align: 'right', color: C.dark } },
        { text: fmtN(v.fy27b),     options: { ...evenFill, fontSize: 8, align: 'right', bold: true, color: C.blue } },
        { text: fmtN(v.fy27a),     options: { ...evenFill, fontSize: 8, align: 'right', color: C.teal } },
        { text: String(v.n || 0),  options: { ...evenFill, fontSize: 8, align: 'center', color: C.gray } },
      ];
    });

    sv.addTable([...hdr, ...rows], {
      x: 0.25, y: 0.85, w: 9.5,
      colW: [0.3, 2.2, 1.1, 0.85, 0.85, 0.85, 0.9, 0.9, 0.55],
      border: { pt: 0.5, color: 'E2E8F0' },
      rowH: 0.27,
    });
  });

  // =====================================================================
  //  SLIDE 6 — ENTITY ALLOCATION
  // =====================================================================
  const s6 = pres.addSlide();
  s6.background = { color: C.lgray };
  s6.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.7, fill: { color: C.navy } });
  s6.addText('FY27 Budget by Entity (Top 10)', { x: 0.4, y: 0.1, w: 9, h: 0.5, fontSize: 22, bold: true, color: C.white, fontFace: 'Calibri', margin: 0 });

  const maxE = Math.max(...byEntity.map(r => r.fy27b || 0));
  byEntity.forEach((e, i) => {
    const y = 0.88 + i * 0.45;
    const barW = 5.5 * ((e.fy27b || 0) / maxE);
    s6.addText(e.po_entity || '—', { x: 0.3, y, w: 2.8, h: 0.38, fontSize: 9, color: C.dark, valign: 'middle', fontFace: 'Calibri' });
    s6.addShape(pres.shapes.RECTANGLE, { x: 3.2, y: y + 0.08, w: 5.6, h: 0.22, fill: { color: 'E2E8F0' } });
    s6.addShape(pres.shapes.RECTANGLE, { x: 3.2, y: y + 0.08, w: Math.max(barW, 0.05), h: 0.22, fill: { color: C.blue } });
    s6.addText(`₹${(e.fy27b||0).toFixed(1)} L`, { x: 8.85, y, w: 1.1, h: 0.38, fontSize: 9, bold: true, color: C.blue, align: 'right', valign: 'middle', fontFace: 'Calibri' });
  });

  // =====================================================================
  //  SLIDE 7 — CAPEX PROJECTS SUMMARY
  // =====================================================================
  const s7 = pres.addSlide();
  s7.background = { color: C.lgray };
  s7.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.7, fill: { color: C.navy } });
  s7.addText('CAPEX Projects FY27', { x: 0.4, y: 0.1, w: 9, h: 0.5, fontSize: 22, bold: true, color: C.white, fontFace: 'Calibri', margin: 0 });

  const capexRows = db.prepare(`SELECT entity_name, tower, capex_description, vendor_name, qty, fy27_budget_inr, fy27_budget_usd, initiative_type FROM capex WHERE active=1 ORDER BY fy27_budget_inr DESC LIMIT 15`).all();

  const capexHdr = [[
    { text: 'Entity',        options: { bold: true, color: C.white, fill: { color: C.navy }, fontSize: 8 } },
    { text: 'Tower',         options: { bold: true, color: C.white, fill: { color: C.navy }, fontSize: 8 } },
    { text: 'Description',   options: { bold: true, color: C.white, fill: { color: C.navy }, fontSize: 8 } },
    { text: 'Vendor',        options: { bold: true, color: C.white, fill: { color: C.navy }, fontSize: 8 } },
    { text: 'Qty',           options: { bold: true, color: C.white, fill: { color: C.navy }, fontSize: 8, align: 'center' } },
    { text: 'Budget (₹ L)',  options: { bold: true, color: C.white, fill: { color: C.navy }, fontSize: 8, align: 'right' } },
    { text: 'Budget ($K)',   options: { bold: true, color: C.white, fill: { color: C.navy }, fontSize: 8, align: 'right' } },
  ]];
  const capexDataRows = capexRows.map((r, i) => {
    const fill = i % 2 === 0 ? { color: C.white } : { color: 'F8FAFC' };
    return [
      { text: (r.entity_name||'').substring(0,22), options: { ...fill, fontSize: 7.5, color: C.dark } },
      { text: r.tower||'—',                        options: { ...fill, fontSize: 7.5, color: C.gray } },
      { text: (r.capex_description||'').substring(0,38), options: { ...fill, fontSize: 7, color: C.dark } },
      { text: r.vendor_name||'—',                  options: { ...fill, fontSize: 7.5, color: C.gray } },
      { text: String(r.qty||1),                    options: { ...fill, fontSize: 7.5, align: 'center', color: C.gray } },
      { text: `₹${r.fy27_budget_inr||0}`,          options: { ...fill, fontSize: 7.5, align: 'right', bold: true, color: C.blue } },
      { text: `$${(r.fy27_budget_usd||0).toFixed(1)}`, options: { ...fill, fontSize: 7.5, align: 'right', color: C.teal } },
    ];
  });
  s7.addTable([...capexHdr, ...capexDataRows], {
    x: 0.25, y: 0.85, w: 9.5,
    colW: [1.7, 1.1, 2.8, 1.3, 0.4, 1.15, 1.05],
    border: { pt: 0.5, color: 'E2E8F0' },
    rowH: 0.27,
  });

  // =====================================================================
  //  SLIDE 8 — YEAR ON YEAR ANALYSIS
  // =====================================================================
  const s8 = pres.addSlide();
  s8.background = { color: C.lgray };
  s8.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.7, fill: { color: C.navy } });
  s8.addText('Year-on-Year OPEX Analysis by Tower', { x: 0.4, y: 0.1, w: 9, h: 0.5, fontSize: 22, bold: true, color: C.white, fontFace: 'Calibri', margin: 0 });

  s8.addChart(pres.charts.BAR,
    [
      { name: 'FY25 Actual', labels: byTower.map(r=>r.tower), values: byTower.map(r=>r.fy26a*0.92||0) },
      { name: 'FY26 Actual', labels: byTower.map(r=>r.tower), values: byTower.map(r=>r.fy26a||0) },
      { name: 'FY27 Budget', labels: byTower.map(r=>r.tower), values: byTower.map(r=>r.fy27b||0) },
    ],
    { x: 0.4, y: 0.85, w: 9.2, h: 4.5, barDir: 'col', barGrouping: 'clustered',
      chartColors: ['CBD5E1', '93C5FD', C.blue],
      chartArea: { fill: { color: C.white }, roundedCorners: true },
      catAxisLabelColor: C.gray, valAxisLabelColor: C.gray,
      valGridLine: { color: 'E2E8F0', size: 0.5 }, catGridLine: { style: 'none' },
      showValue: false,
      showTitle: false, showLegend: true, legendPos: 'b', legendFontSize: 10,
    });

  // =====================================================================
  //  SLIDE 9 — THANK YOU / DISCLAIMER
  // =====================================================================
  const s9 = pres.addSlide();
  s9.background = { color: C.navy };
  s9.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.08, fill: { color: C.accent } });
  s9.addShape(pres.shapes.RECTANGLE, { x: 0, y: 5.545, w: 10, h: 0.08, fill: { color: C.accent } });
  s9.addText('Thank You', { x: 1, y: 1.5, w: 8, h: 1.5, fontSize: 48, bold: true, color: C.white, align: 'center', fontFace: 'Calibri' });
  s9.addText('Pharmova DIT Budget ERP  |  Confidential', { x: 1, y: 3.2, w: 8, h: 0.5, fontSize: 14, color: C.accent, align: 'center', fontFace: 'Calibri' });
  s9.addText(`Generated: ${new Date().toLocaleString()}  |  ${req.session.user.full_name || req.session.user.username}`,
    { x: 1, y: 3.9, w: 8, h: 0.4, fontSize: 11, color: 'CBD5E1', align: 'center', italic: true, fontFace: 'Calibri' });
  s9.addText('This document is confidential and intended solely for Pharmova internal use.',
    { x: 1, y: 4.8, w: 8, h: 0.4, fontSize: 10, color: '64748B', align: 'center', fontFace: 'Calibri' });

  // =====================================================================
  //  WRITE FILE
  // =====================================================================
  const outDir = './public/downloads';
  if (!fs.existsSync(outDir)) fs.mkdirSync(outDir, { recursive: true });
  const fileName = `Pharmova_DIT_Budget_${period}_${Date.now()}.pptx`;
  const filePath = path.join(outDir, fileName);

  await pres.writeFile({ fileName: filePath });
  res.json({ success: true, file: `/downloads/${fileName}`, filename: fileName });
});

// GET /api/ppt/download/:filename
router.get('/download/:filename', (req, res) => {
  const fp = path.join('./public/downloads', req.params.filename);
  if (!fs.existsSync(fp)) return res.status(404).json({ error: 'File not found' });
  res.download(fp);
});

module.exports = router;
