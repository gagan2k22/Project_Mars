/**
 * exportPPT.js
 * ─────────────────────────────────────────────────────────────────────────────
 * Generates a PowerPoint presentation from OPEX Manager dashboard data.
 *
 * Usage:
 *   import { exportDashboardPPT } from '../utils/exportPPT';
 *   exportDashboardPPT(dashData, trackerRows);
 *
 * Slides produced:
 *   1. Title slide
 *   2. KPI summary (Budget, Actual, Contracts, Utilisation)
 *   3. OPEX by Tower (table)
 *   4. Top 10 Vendors (bar-style table)
 *   5. OPEX Trend (FY25 → FY27)
 *   6. Budget Tracker — top 20 contracts
 *   7. Thank you / closing
 * ─────────────────────────────────────────────────────────────────────────────
 */

import PptxGenJS from 'pptxgenjs';

// ── Brand colours ─────────────────────────────────────────────────────────────
const COLOR = {
  blue:       '1D4ED8',   // primary blue
  blueLight:  'DBEAFE',
  green:      '16A34A',
  greenLight: 'DCFCE7',
  amber:      'D97706',
  amberLight: 'FEF3C7',
  slate:      '64748B',
  slateLight: 'F1F5F9',
  white:      'FFFFFF',
  dark:       '1A202C',
  border:     'E2E8F0',
  red:        'DC2626',
};

// ── Helpers ───────────────────────────────────────────────────────────────────

/** Format a raw number (in full rupees) to "₹X,XXX L" Lacs string */
function toL(n) {
  if (!n || n === 0) return '—';
  const lacs = n / 100000;
  return '₹' + lacs.toLocaleString('en-IN', { maximumFractionDigits: 1 }) + ' L';
}

/** Truncate a string to max characters */
function trunc(s, max = 35) {
  if (!s) return '—';
  return s.length > max ? s.substring(0, max) + '…' : s;
}

/** Add a consistent section heading to a slide */
function addHeading(slide, text, y = 0.3) {
  slide.addText(text, {
    x: 0.4, y, w: '90%', h: 0.4,
    fontSize: 16, bold: true, color: COLOR.dark,
    fontFace: 'Calibri',
  });
  // Underline separator
  slide.addShape('rect', {
    x: 0.4, y: y + 0.42, w: 9.2, h: 0.02,
    fill: { color: COLOR.blue }, line: { color: COLOR.blue },
  });
}

/** Add a light footer on every slide */
function addFooter(slide, pptx) {
  slide.addText('OPEX Manager — Pharmova DIT  |  Confidential', {
    x: 0, y: 7.2, w: '100%', h: 0.3,
    fontSize: 8, color: COLOR.slate, align: 'center',
    fontFace: 'Calibri',
  });
}

// ── Slide builders ────────────────────────────────────────────────────────────

/** Slide 1 — Title */
function addTitleSlide(pptx) {
  const slide = pptx.addSlide();

  // Background gradient-style header block
  slide.addShape('rect', {
    x: 0, y: 0, w: '100%', h: 3.5,
    fill: { color: COLOR.blue },
  });

  slide.addText('OPEX Manager', {
    x: 0.6, y: 0.7, w: 9, h: 0.8,
    fontSize: 36, bold: true, color: COLOR.white,
    fontFace: 'Calibri',
  });
  slide.addText('IT Budget & Expenditure Dashboard', {
    x: 0.6, y: 1.6, w: 9, h: 0.5,
    fontSize: 18, color: 'BFDBFE', fontFace: 'Calibri',
  });
  slide.addText(`Generated: ${new Date().toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })}`, {
    x: 0.6, y: 2.2, w: 9, h: 0.4,
    fontSize: 13, color: 'DBEAFE', fontFace: 'Calibri',
  });

  slide.addText('Pharmova DIT  |  Confidential', {
    x: 0.6, y: 4.2, w: 9, h: 0.4,
    fontSize: 12, color: COLOR.slate, fontFace: 'Calibri',
  });
}

/** Slide 2 — KPI Cards */
function addKPISlide(pptx, summary) {
  const slide = pptx.addSlide();
  addHeading(slide, 'Key Performance Indicators');
  addFooter(slide, pptx);

  const fy27b = summary?.fy27_budget  ?? summary?.totalBudget  ?? 0;
  const fy26a = summary?.fy26_actuals ?? summary?.totalActuals ?? 0;
  const fy27a = summary?.fy27_actuals ?? 0;
  const contracts = summary?.total_services ?? summary?.totalServices ?? 0;
  const utilPct  = fy27b > 0 ? ((fy27a / fy27b) * 100).toFixed(1) : '0.0';
  const yoyPct   = fy26a > 0 ? (((fy27b - fy26a) / fy26a) * 100).toFixed(1) : null;

  // 4 KPI boxes in a 2×2 grid
  const kpis = [
    { label: 'FY27 OPEX Budget',     value: toL(fy27b), sub: yoyPct ? `${yoyPct > 0 ? '+' : ''}${yoyPct}% vs FY26 Actual` : '',    bg: COLOR.blueLight,  accent: COLOR.blue  },
    { label: 'FY27 OPEX Actual',     value: toL(fy27a), sub: `${utilPct}% of budget utilised`,                                       bg: COLOR.greenLight, accent: COLOR.green },
    { label: 'FY26 Actual (Base)',   value: toL(fy26a), sub: 'Prior year actual spend',                                              bg: COLOR.amberLight, accent: COLOR.amber },
    { label: 'Total Contracts',      value: String(contracts), sub: `${summary?.new_initiative_count ?? 0} new initiatives FY27`,    bg: 'EDE9FE',         accent: '7C3AED'    },
  ];

  kpis.forEach((kpi, i) => {
    const col = i % 2;        // 0 or 1
    const row = Math.floor(i / 2);  // 0 or 1
    const x = col === 0 ? 0.4  : 5.2;
    const y = row === 0 ? 1.0  : 3.6;

    slide.addShape('rect', { x, y, w: 4.5, h: 2.2, fill: { color: kpi.bg }, line: { color: kpi.accent, pt: 1 }, rounding: true });
    slide.addText(kpi.label, { x: x + 0.2, y: y + 0.15, w: 4.1, h: 0.35, fontSize: 10, bold: true, color: COLOR.slate, fontFace: 'Calibri' });
    slide.addText(kpi.value, { x: x + 0.2, y: y + 0.55, w: 4.1, h: 0.9,  fontSize: 28, bold: true, color: kpi.accent, fontFace: 'Calibri' });
    if (kpi.sub) {
      slide.addText(kpi.sub, { x: x + 0.2, y: y + 1.5,  w: 4.1, h: 0.45, fontSize: 10, color: COLOR.slate, fontFace: 'Calibri' });
    }
  });
}

/** Slide 3 — OPEX by Tower table */
function addTowerSlide(pptx, towerData) {
  const slide = pptx.addSlide();
  addHeading(slide, 'OPEX by Tower — FY27 Budget vs FY26 Actual');
  addFooter(slide, pptx);

  if (!towerData?.length) {
    slide.addText('No tower data available.', { x: 0.4, y: 2, w: 9, h: 0.5, color: COLOR.slate, fontSize: 13 });
    return;
  }

  // Table header
  const headerRow = [
    { text: 'Tower',          options: { bold: true, fill: COLOR.blue,  color: COLOR.white, fontSize: 11 } },
    { text: 'FY27 Budget',    options: { bold: true, fill: COLOR.blue,  color: COLOR.white, fontSize: 11, align: 'right' } },
    { text: 'FY26 Actual',    options: { bold: true, fill: COLOR.blue,  color: COLOR.white, fontSize: 11, align: 'right' } },
    { text: 'YoY Change',     options: { bold: true, fill: COLOR.blue,  color: COLOR.white, fontSize: 11, align: 'right' } },
  ];

  const dataRows = towerData.map((t, i) => {
    const b = t.fy27_budget  ?? t.totalBudget  ?? 0;
    const a = t.fy26_actuals ?? t.totalActuals ?? 0;
    const yoy = a > 0 ? (((b - a) / a) * 100).toFixed(1) : null;
    const bg = i % 2 === 0 ? COLOR.white : COLOR.slateLight;
    const yoyColor = yoy ? (parseFloat(yoy) >= 0 ? COLOR.blue : COLOR.red) : COLOR.slate;

    return [
      { text: t.tower || '—',                         options: { fill: bg, fontSize: 11, color: COLOR.dark } },
      { text: toL(b),                                  options: { fill: bg, fontSize: 11, color: COLOR.blue,  align: 'right', bold: true } },
      { text: toL(a),                                  options: { fill: bg, fontSize: 11, color: COLOR.slate, align: 'right' } },
      { text: yoy ? `${yoy > 0 ? '+' : ''}${yoy}%` : '—', options: { fill: bg, fontSize: 11, color: yoyColor, align: 'right', bold: true } },
    ];
  });

  slide.addTable([headerRow, ...dataRows], {
    x: 0.4, y: 0.95, w: 9.2,
    border: { type: 'solid', color: COLOR.border, pt: 0.5 },
    rowH: 0.45,
    fontFace: 'Calibri',
  });
}

/** Slide 4 — Top 10 Vendors */
function addVendorSlide(pptx, vendorData) {
  const slide = pptx.addSlide();
  addHeading(slide, 'Top 10 Vendors — FY27 Budget');
  addFooter(slide, pptx);

  const vendors = (vendorData || []).slice(0, 10);
  if (!vendors.length) {
    slide.addText('No vendor data available.', { x: 0.4, y: 2, w: 9, h: 0.5, color: COLOR.slate, fontSize: 13 });
    return;
  }

  const maxVal = vendors[0]?.fy27_budget ?? vendors[0]?.totalBudget ?? 1;

  const headerRow = [
    { text: '#',       options: { bold: true, fill: COLOR.blue, color: COLOR.white, fontSize: 10, align: 'center' } },
    { text: 'Vendor',  options: { bold: true, fill: COLOR.blue, color: COLOR.white, fontSize: 10 } },
    { text: 'FY27 Budget', options: { bold: true, fill: COLOR.blue, color: COLOR.white, fontSize: 10, align: 'right' } },
    { text: '% Share', options: { bold: true, fill: COLOR.blue, color: COLOR.white, fontSize: 10, align: 'right' } },
  ];

  const dataRows = vendors.map((v, i) => {
    const val  = v.fy27_budget ?? v.totalBudget ?? 0;
    const pct  = ((val / maxVal) * 100).toFixed(1);
    const bg   = i % 2 === 0 ? COLOR.white : COLOR.slateLight;
    return [
      { text: String(i + 1),       options: { fill: bg, fontSize: 10, color: COLOR.slate, align: 'center' } },
      { text: trunc(v.vendor || v.vendor_name, 30), options: { fill: bg, fontSize: 10, color: COLOR.dark } },
      { text: toL(val),            options: { fill: bg, fontSize: 10, color: COLOR.blue, align: 'right', bold: true } },
      { text: pct + '%',           options: { fill: bg, fontSize: 10, color: COLOR.slate, align: 'right' } },
    ];
  });

  slide.addTable([headerRow, ...dataRows], {
    x: 0.4, y: 0.95, w: 9.2,
    border: { type: 'solid', color: COLOR.border, pt: 0.5 },
    rowH: 0.48,
    fontFace: 'Calibri',
  });
}

/** Slide 5 — OPEX Trend */
function addTrendSlide(pptx, summary) {
  const slide = pptx.addSlide();
  addHeading(slide, 'OPEX Trend — FY25 to FY27');
  addFooter(slide, pptx);

  const fy25a = summary?.fy25_actuals ?? 0;
  const fy26b = summary?.fy26_budget  ?? 0;
  const fy26a = summary?.fy26_actuals ?? summary?.totalActuals ?? 0;
  const fy27b = summary?.fy27_budget  ?? summary?.totalBudget  ?? 0;
  const fy27a = summary?.fy27_actuals ?? 0;

  const points = [
    { label: 'FY25 Actual',  value: fy25a, color: COLOR.amber },
    { label: 'FY26 Budget',  value: fy26b, color: COLOR.slate },
    { label: 'FY26 Actual',  value: fy26a, color: COLOR.amber },
    { label: 'FY27 Budget',  value: fy27b, color: COLOR.blue  },
    ...(fy27a > 0 ? [{ label: 'FY27 Actual', value: fy27a, color: COLOR.green }] : []),
  ].filter(p => p.value > 0);

  if (points.length < 2) {
    slide.addText('Insufficient trend data available.', { x: 0.4, y: 2, w: 9, h: 0.5, color: COLOR.slate, fontSize: 13 });
    return;
  }

  const maxVal  = Math.max(...points.map(p => p.value));
  const chartH  = 4.5;   // chart area height
  const chartY  = 1.2;   // chart top
  const chartX  = 0.8;
  const chartW  = 8.4;
  const barW    = 1.0;
  const gap     = (chartW - barW * points.length) / (points.length + 1);

  points.forEach((p, i) => {
    const barH = maxVal > 0 ? (p.value / maxVal) * chartH : 0;
    const x    = chartX + gap + i * (barW + gap);
    const y    = chartY + chartH - barH;

    // Bar
    slide.addShape('rect', { x, y, w: barW, h: barH, fill: { color: p.color } });
    // Value label above bar
    slide.addText(toL(p.value), { x: x - 0.1, y: y - 0.35, w: barW + 0.2, h: 0.32, fontSize: 8, bold: true, color: p.color, align: 'center', fontFace: 'Calibri' });
    // X-axis label below bar
    slide.addText(p.label, { x: x - 0.1, y: chartY + chartH + 0.1, w: barW + 0.2, h: 0.35, fontSize: 9, color: COLOR.slate, align: 'center', fontFace: 'Calibri' });
  });

  // Baseline
  slide.addShape('line', { x: chartX, y: chartY + chartH, w: chartW, h: 0, line: { color: COLOR.border, pt: 1 } });
}

/** Slide 6 — Contract List (top 20) */
function addContractsSlide(pptx, trackerRows) {
  const slide = pptx.addSlide();
  addHeading(slide, 'Budget Tracker — Top 20 Contracts by Budget');
  addFooter(slide, pptx);

  const rows = [...(trackerRows || [])]
    .sort((a, b) => (b.fy_budget ?? 0) - (a.fy_budget ?? 0))
    .slice(0, 20);

  if (!rows.length) {
    slide.addText('No contract data available.', { x: 0.4, y: 2, w: 9, h: 0.5, color: COLOR.slate, fontSize: 13 });
    return;
  }

  const headerRow = [
    { text: 'UID',         options: { bold: true, fill: COLOR.blue, color: COLOR.white, fontSize: 9 } },
    { text: 'Vendor',      options: { bold: true, fill: COLOR.blue, color: COLOR.white, fontSize: 9 } },
    { text: 'Service',     options: { bold: true, fill: COLOR.blue, color: COLOR.white, fontSize: 9 } },
    { text: 'Tower',       options: { bold: true, fill: COLOR.blue, color: COLOR.white, fontSize: 9 } },
    { text: 'Budget',      options: { bold: true, fill: COLOR.blue, color: COLOR.white, fontSize: 9, align: 'right' } },
    { text: 'Actual',      options: { bold: true, fill: COLOR.blue, color: COLOR.white, fontSize: 9, align: 'right' } },
    { text: 'Variance',    options: { bold: true, fill: COLOR.blue, color: COLOR.white, fontSize: 9, align: 'right' } },
  ];

  const dataRows = rows.map((r, i) => {
    const budget   = r.fy_budget  ?? 0;
    const actual   = r.fy_actuals ?? 0;
    const variance = budget - actual;
    const bg       = i % 2 === 0 ? COLOR.white : COLOR.slateLight;
    const varColor = variance >= 0 ? COLOR.green : COLOR.red;

    return [
      { text: trunc(r.uid, 16),         options: { fill: bg, fontSize: 8, color: COLOR.dark } },
      { text: trunc(r.vendor, 18),      options: { fill: bg, fontSize: 8, color: COLOR.slate } },
      { text: trunc(r.description, 22), options: { fill: bg, fontSize: 8, color: COLOR.dark } },
      { text: r.tower || '—',           options: { fill: bg, fontSize: 8, color: COLOR.slate } },
      { text: toL(budget),              options: { fill: bg, fontSize: 8, color: COLOR.blue,  align: 'right', bold: true } },
      { text: toL(actual),              options: { fill: bg, fontSize: 8, color: COLOR.green, align: 'right' } },
      { text: toL(Math.abs(variance)),  options: { fill: bg, fontSize: 8, color: varColor,    align: 'right', bold: true } },
    ];
  });

  slide.addTable([headerRow, ...dataRows], {
    x: 0.2, y: 0.95, w: 9.6,
    border: { type: 'solid', color: COLOR.border, pt: 0.4 },
    rowH: 0.31,
    fontFace: 'Calibri',
  });
}

/** Slide 7 — Closing */
function addClosingSlide(pptx) {
  const slide = pptx.addSlide();

  slide.addShape('rect', {
    x: 0, y: 0, w: '100%', h: '100%',
    fill: { color: COLOR.blue },
  });

  slide.addText('Thank You', {
    x: 0.6, y: 2.5, w: 9, h: 1,
    fontSize: 40, bold: true, color: COLOR.white,
    align: 'center', fontFace: 'Calibri',
  });
  slide.addText('OPEX Manager — Pharmova DIT  |  Confidential', {
    x: 0.6, y: 3.7, w: 9, h: 0.5,
    fontSize: 14, color: 'BFDBFE',
    align: 'center', fontFace: 'Calibri',
  });
}

// ── Main export function ──────────────────────────────────────────────────────

/**
 * Generate and download an OPEX Manager PowerPoint.
 *
 * @param {Object} dashData     — data from /api/reports/dashboard
 * @param {Array}  trackerRows  — rows from /api/budgets/tracker
 * @param {string} title        — optional custom presentation title
 */
export async function exportDashboardPPT(dashData = {}, trackerRows = [], title = 'OPEX_Manager_Dashboard') {
  const pptx = new PptxGenJS();

  // Slide dimensions: Widescreen 10" × 7.5"
  pptx.layout   = 'LAYOUT_WIDE';
  pptx.author   = 'OPEX Manager';
  pptx.company  = 'Pharmova DIT';
  pptx.subject  = 'IT Budget Dashboard';
  pptx.title    = title;

  const summary    = dashData?.summary    || {};
  const towerData  = dashData?.towerWise  || [];
  const vendorData = dashData?.vendorWise || [];

  // Build all slides
  addTitleSlide(pptx);
  addKPISlide(pptx, summary);
  addTowerSlide(pptx, towerData);
  addVendorSlide(pptx, vendorData);
  addTrendSlide(pptx, summary);
  addContractsSlide(pptx, trackerRows);
  addClosingSlide(pptx);

  // Download the file
  const date = new Date().toISOString().slice(0, 10).replace(/-/g, '');
  await pptx.writeFile({ fileName: `${title}_${date}.pptx` });
}

/**
 * Generate a PPT from just the Budget Tracker / Variance table.
 *
 * @param {Array}  rows  — tracker rows
 * @param {string} fy    — fiscal year label, e.g. "FY2027"
 */
export async function exportTrackerPPT(rows = [], fy = '') {
  const pptx = new PptxGenJS();
  pptx.layout  = 'LAYOUT_WIDE';
  pptx.author  = 'OPEX Manager';
  pptx.company = 'Pharmova DIT';
  pptx.title   = `Budget Tracker ${fy}`;

  addTitleSlide(pptx);
  addContractsSlide(pptx, rows);
  addClosingSlide(pptx);

  const date = new Date().toISOString().slice(0, 10).replace(/-/g, '');
  await pptx.writeFile({ fileName: `Budget_Tracker_${fy}_${date}.pptx` });
}
