/**
 * Dashboard.jsx - High Performance OPEX Dashboard
 * Features: Dynamic FY selection, Entity filtering, Multi-year comparison cards,
 * Real-time trend analysis, and Premium UI with Glassmorphism.
 */

import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { useOutletContext, useNavigate } from 'react-router-dom';
import {
    Box, Grid, Typography, Paper, Skeleton, Card, Avatar,
    Chip, Divider, Table, TableBody, TableCell, TableContainer,
    TableHead, TableRow, LinearProgress, IconButton, Tooltip as MuiTooltip,
    CircularProgress, FormControl, InputLabel, Select, MenuItem, Stack
} from '@mui/material';
import {
    TrendingUp, TrendingDown, AccountBalance, Business,
    Assignment, ArrowForward, Refresh, BarChart as BarChartIcon,
    Slideshow, FilterList, CalendarMonth
} from '@mui/icons-material';
import { exportDashboardPPT } from '../utils/exportPPT';
import {
    BarChart, Bar, LineChart, Line, PieChart, Pie, Cell,
    XAxis, YAxis, CartesianGrid, Tooltip, Legend,
    ResponsiveContainer
} from 'recharts';
import api from '../utils/api';
import { getCurrentFiscalYear } from '../utils/fiscalYearUtils';

// ── Color System ──────────────────
const C = {
    blue:   '#2563eb',
    blueL:  '#dbeafe',
    green:  '#16a34a',
    greenL: '#dcfce7',
    red:    '#dc2626',
    redL:   '#fee2e2',
    amber:  '#d97706',
    teal:   '#0d9488',
    tealL:  '#ccfbf1',
    purple: '#7c3aed',
    slate:  '#64748b',
    border: '#e2e8f0',
    bg:     '#f8fafc',
};

const TOWER_COLORS = {
    'Infrastructure': C.blue,
    'Application':    C.green,
    'CyberSecurity':  C.red,
    'Cyber Security': C.red,
    'Digital':        C.amber,
    'General':        C.slate,
};

const PIE_COLORS = [C.blue, C.green, C.amber, C.red, C.teal, C.purple];

// ── Helpers ──────────────────
const fmtL = (n) => {
    if (n == null || n === 0) return '₹0.00 L';
    const lacs = parseFloat(n) / 100000;
    return '₹' + lacs.toLocaleString('en-IN', { 
        maximumFractionDigits: 2,
        minimumFractionDigits: 2 
    }) + ' L';
};

const fmtPct = (base, curr) => {
    if (!base || base === 0) return null;
    return (((curr - base) / Math.abs(base)) * 100).toFixed(1);
};

const truncate = (s, n = 30) => (s && s.length > n ? s.substring(0, n) + '…' : s || '—');

// ── Sub-components ──────────────────

const KPICard = ({ label, value, sub, subUp, icon, color, loading }) => (
    <Card sx={{
        p: 2.5,
        borderRadius: 3,
        position: 'relative',
        overflow: 'hidden',
        border: `1px solid ${C.border}`,
        boxShadow: '0 4px 6px -1px rgba(0,0,0,0.1), 0 2px 4px -1px rgba(0,0,0,0.06)',
        background: 'linear-gradient(135deg, #ffffff 0%, #f9fafb 100%)',
        height: '100%',
        transition: 'all 0.2s ease-in-out',
        '&:hover': { transform: 'translateY(-4px)', boxShadow: '0 20px 25px -5px rgba(0,0,0,0.1), 0 10px 10px -5px rgba(0,0,0,0.04)' }
    }}>
        {loading ? (
            <Skeleton variant="rectangular" height="100%" />
        ) : (
            <>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 1.5 }}>
                    <Typography variant="caption" sx={{
                        fontWeight: 800, textTransform: 'uppercase',
                        letterSpacing: '.1em', color: C.slate, fontSize: '0.65rem'
                    }}>
                        {label}
                    </Typography>
                    <Avatar sx={{ bgcolor: `${color}15`, color, width: 36, height: 36, borderRadius: 2 }}>
                        {icon}
                    </Avatar>
                </Box>
                <Typography sx={{ fontSize: '1.75rem', fontWeight: 900, color: '#111827', lineHeight: 1, mb: 1 }}>
                    {value}
                </Typography>
                {sub && (
                    <Stack direction="row" spacing={0.5} alignItems="center">
                        {subUp !== undefined && (
                            subUp ? <TrendingUp sx={{ color: C.green, fontSize: 14 }} /> : <TrendingDown sx={{ color: C.red, fontSize: 14 }} />
                        )}
                        <Typography variant="caption" sx={{
                            fontWeight: 700,
                            color: subUp === true ? C.green : subUp === false ? C.red : C.slate
                        }}>
                            {sub}
                        </Typography>
                    </Stack>
                )}
                {/* Subtle bottom accent */}
                <Box sx={{ position: 'absolute', bottom: 0, left: 0, width: '100%', height: '4px', bgcolor: color, opacity: 0.8 }} />
            </>
        )}
    </Card>
);

const SectionCard = ({ title, action, children, height }) => (
    <Card sx={{
        borderRadius: 3, border: `1px solid ${C.border}`,
        boxShadow: '0 4px 6px -1px rgba(0,0,0,0.05)', mb: 3, overflow: 'hidden',
        background: '#fff'
    }}>
        <Box sx={{
            px: 2.5, py: 2, borderBottom: `1px solid ${C.border}`,
            display: 'flex', alignItems: 'center', justifyContent: 'space-between',
            background: 'rgba(248, 250, 252, 0.5)'
        }}>
            <Typography sx={{ fontWeight: 800, fontSize: '0.9rem', color: '#1e293b', textTransform: 'uppercase', letterSpacing: '0.02em' }}>
                {title}
            </Typography>
            {action}
        </Box>
        <Box sx={{ p: 2.5, height }}>
            {children}
        </Box>
    </Card>
);

const ChartTooltip = ({ active, payload, label }) => {
    if (!active || !payload?.length) return null;
    return (
        <Paper elevation={10} sx={{ p: 1.5, borderRadius: 2, border: `1px solid ${C.border}`, backdropFilter: 'blur(8px)', background: 'rgba(255,255,255,0.9)' }}>
            <Typography variant="caption" sx={{ fontWeight: 800, display: 'block', mb: 1, color: '#1e293b' }}>{label}</Typography>
            {payload.map((p, i) => (
                <Stack key={i} direction="row" justifyContent="space-between" spacing={3} sx={{ mb: 0.5 }}>
                    <Typography variant="caption" sx={{ color: p.color, fontWeight: 700 }}>{p.name}:</Typography>
                    <Typography variant="caption" sx={{ color: '#1e293b', fontWeight: 800 }}>₹{(+p.value || 0).toLocaleString('en-IN', { maximumFractionDigits: 1 })}</Typography>
                </Stack>
            ))}
        </Paper>
    );
};

export default function Dashboard() {
    const navigate = useNavigate();
    const { searchQuery } = useOutletContext();
    
    // ── State ──────────────────
    const [loading, setLoading]               = useState(true);
    const [dash, setDash]                     = useState(null);
    const [recentContracts, setRecentContracts] = useState([]);
    const [availableFYs, setAvailableFYs]     = useState([]);
    const [availableEntities, setAvailableEntities] = useState([]);
    
    // Filters
    const [selectedFY, setSelectedFY]         = useState(() => localStorage.getItem('dash_fy') || getCurrentFiscalYear());
    const [selectedEntity, setSelectedEntity] = useState(() => localStorage.getItem('dash_entity') || 'all');
    
    const [refreshKey, setRefreshKey]         = useState(0);
    const [pptLoading, setPptLoading]         = useState(false);

    // ── Fetching ──────────────────
    const fetchMetadata = async () => {
        try {
            const [fys, entities] = await Promise.all([
                api.get('/reports/available-fys'),
                api.get('/reports/available-entities')
            ]);
            setAvailableFYs(fys || []);
            setAvailableEntities(entities || []);
        } catch (e) { console.error("Metadata fetch failed", e); }
    };

    const fetchDashData = useCallback(async () => {
        setLoading(true);
        try {
            const params = { fy: selectedFY };
            if (selectedEntity !== 'all') params.entityId = selectedEntity;
            
            const [summaryRes, contractRes] = await Promise.allSettled([
                api.get('/reports/dashboard', { params }),
                api.get('/budgets/tracker', { params: { ...params, page: 0, pageSize: 10 } }),
            ]);

            if (summaryRes.status === 'fulfilled') setDash(summaryRes.value);
            if (contractRes.status === 'fulfilled') {
                const d = contractRes.value;
                setRecentContracts(d?.rows || d?.data || d?.items || []);
            }
        } finally {
            setLoading(false);
        }
    }, [selectedFY, selectedEntity, refreshKey]);

    useEffect(() => { fetchMetadata(); }, []);
    useEffect(() => { fetchDashData(); }, [fetchDashData]);

    useEffect(() => {
        localStorage.setItem('dash_fy', selectedFY);
        localStorage.setItem('dash_entity', selectedEntity);
    }, [selectedFY, selectedEntity]);

    // ── Derived Data ──────────────────
    const dashboardMetrics = useMemo(() => {
        if (!dash) return {};
        const s = dash.summary || {};
        
        // Year Labels
        const currYear = selectedFY;
        const prevYear = s.prev_fy_label || 'Prev FY';
        const priorYear = s.prior_fy_label || 'Prior FY';

        // KPI Calculations
        const pVsPrev = s.prev_fy_actuals > 0 ? fmtPct(s.prev_fy_actuals, s.budget) : null;
        
        return {
            currYear, prevYear, priorYear,
            budget: s.budget || 0,
            actuals: s.actuals || 0,
            prevActuals: s.prev_fy_actuals || 0,
            priorActuals: s.prior_fy_actuals || 0,
            utilization: s.utilization || 0,
            totalContracts: s.total_contracts || 0,
            newInits: s.new_initiative_count || 0,
            growth: pVsPrev,
            towerData: (dash.towerWise || []).map(t => ({
                tower: t.tower?.split(' ').join('\n'),
                [currYear]: t.budget,
                [prevYear]: t.actuals
            })),
            trendData: (dash.monthlyTrend || []).map(m => ({
                name: m.month,
                value: m.amount
            })),
            vendorData: (dash.vendorWise || []).slice(0, 8),
            vendorMax: (dash.vendorWise || [])[0]?.actuals || 1
        };
    }, [dash, selectedFY]);

    const filteredContracts = useMemo(() => {
        if (!searchQuery) return recentContracts;
        const q = searchQuery.toLowerCase();
        return recentContracts.filter(c => 
            c.uid?.toLowerCase().includes(q) || 
            c.vendor?.toLowerCase().includes(q) || 
            c.description?.toLowerCase().includes(q)
        );
    }, [recentContracts, searchQuery]);

    const handleExportPPT = async () => {
        setPptLoading(true);
        try { await exportDashboardPPT(dash, recentContracts); } finally { setPptLoading(false); }
    };

    if (loading && !dash) {
        return (
            <Box sx={{ p: 4 }}>
                <Skeleton variant="text" width={200} height={40} sx={{ mb: 4 }} />
                <Grid container spacing={3}>
                    {[...Array(4)].map((_, i) => <Grid item xs={12} sm={6} md={3} key={i}><Skeleton variant="rectangular" height={140} sx={{ borderRadius: 3 }} /></Grid>)}
                </Grid>
            </Box>
        );
    }

    const m = dashboardMetrics;

    return (
        <Box sx={{ p: { xs: 2, md: 4 }, bgcolor: C.bg, minHeight: '100vh' }}>
            {/* Header / Filter Bar */}
            <Box sx={{ display: 'flex', flexDirection: { xs: 'column', md: 'row' }, justifyContent: 'space-between', alignItems: { xs: 'flex-start', md: 'center' }, mb: 4, gap: 2 }}>
                <Box>
                    <Typography variant="h4" sx={{ fontWeight: 900, color: '#0f172a', letterSpacing: '-0.04em' }}>
                        Executive Dashboard
                    </Typography>
                    <Typography variant="body2" sx={{ color: C.slate, fontWeight: 600, mt: 0.5 }}>
                        Financial performance and operational insights for {selectedFY}
                    </Typography>
                </Box>
                
                <Stack direction="row" spacing={1.5} sx={{ width: { xs: '100%', md: 'auto' } }}>
                    <FormControl size="small" sx={{ minWidth: 140 }}>
                        <InputLabel><CalendarMonth sx={{ fontSize: 16, mr: 0.5 }} /> Fiscal Year</InputLabel>
                        <Select
                            value={selectedFY}
                            label="Fiscal Year"
                            onChange={(e) => setSelectedFY(e.target.value)}
                            sx={{ borderRadius: 2, bgcolor: '#fff' }}
                        >
                            {availableFYs.map(fy => <MenuItem key={fy} value={fy}>{fy}</MenuItem>)}
                        </Select>
                    </FormControl>

                    <FormControl size="small" sx={{ minWidth: 160 }}>
                        <InputLabel><Business sx={{ fontSize: 16, mr: 0.5 }} /> Entity</InputLabel>
                        <Select
                            value={selectedEntity}
                            label="Entity"
                            onChange={(e) => setSelectedEntity(e.target.value)}
                            sx={{ borderRadius: 2, bgcolor: '#fff' }}
                        >
                            <MenuItem value="all">All Entities</MenuItem>
                            {availableEntities.map(ent => <MenuItem key={ent.id} value={ent.id}>{ent.entity_name}</MenuItem>)}
                        </Select>
                    </FormControl>

                    <MuiTooltip title="Download Presentation">
                        <IconButton 
                            onClick={handleExportPPT} 
                            disabled={pptLoading}
                            sx={{ bgcolor: '#fff', border: `1px solid ${C.border}`, borderRadius: 2, width: 40, height: 40 }}
                        >
                            {pptLoading ? <CircularProgress size={20} /> : <Slideshow sx={{ color: C.purple }} />}
                        </IconButton>
                    </MuiTooltip>
                    
                    <IconButton 
                        onClick={() => setRefreshKey(k => k + 1)}
                        sx={{ bgcolor: '#fff', border: `1px solid ${C.border}`, borderRadius: 2, width: 40, height: 40 }}
                    >
                        <Refresh />
                    </IconButton>
                </Stack>
            </Box>

            {/* KPI Cards */}
            <Grid container spacing={3} sx={{ mb: 4 }}>
                <Grid item xs={12} sm={6} md={3}>
                    <KPICard
                        label={`${m.currYear} Budget`}
                        value={fmtL(m.budget)}
                        sub={m.growth ? `${m.growth}% vs ${m.prevYear} Actual` : `vs ${m.prevYear} Actual`}
                        subUp={parseFloat(m.growth) > 0}
                        icon={<AccountBalance />}
                        color={C.blue}
                        loading={loading}
                    />
                </Grid>
                <Grid item xs={12} sm={6} md={3}>
                    <KPICard
                        label={`${m.currYear} Actuals`}
                        value={fmtL(m.actuals)}
                        sub={`${m.utilization}% Budget Utilised`}
                        subUp={m.utilization < 90}
                        icon={<TrendingUp />}
                        color={C.green}
                        loading={loading}
                    />
                </Grid>
                <Grid item xs={12} sm={6} md={3}>
                    <KPICard
                        label={`${m.prevYear} Spend`}
                        value={fmtL(m.prevActuals)}
                        sub={`Benchmark prior year actuals`}
                        icon={<BarChartIcon />}
                        color={C.amber}
                        loading={loading}
                    />
                </Grid>
                <Grid item xs={12} sm={6} md={3}>
                    <KPICard
                        label="Portfolio Size"
                        value={m.totalContracts.toLocaleString()}
                        sub={`${m.newInits} New Initiatives`}
                        icon={<Assignment />}
                        color={C.purple}
                        loading={loading}
                    />
                </Grid>
            </Grid>

            {/* Charts Row 1 */}
            <Grid container spacing={3} sx={{ mb: 4 }}>
                <Grid item xs={12} lg={7}>
                    <SectionCard title={`Budget Allocation by Tower — ${m.currYear} vs ${m.prevYear} Actual`} height={300}>
                        <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={m.towerData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                                <XAxis dataKey="tower" tick={{ fontSize: 10, fontWeight: 700, fill: C.slate }} axisLine={false} tickLine={false} />
                                <YAxis tick={{ fontSize: 10, fontWeight: 700, fill: C.slate }} axisLine={false} tickLine={false} tickFormatter={v => `₹${(v/100000).toFixed(0)}L`} />
                                <Tooltip content={<ChartTooltip />} />
                                <Legend wrapperStyle={{ paddingTop: 10 }} />
                                <Bar dataKey={m.currYear} fill={C.blue} radius={[6, 6, 0, 0]} maxBarSize={40} />
                                <Bar dataKey={m.prevYear} fill="#cbd5e1" radius={[6, 6, 0, 0]} maxBarSize={40} />
                            </BarChart>
                        </ResponsiveContainer>
                    </SectionCard>
                </Grid>
                <Grid item xs={12} lg={5}>
                    <SectionCard title="Expense Trend (Monthly)" height={300}>
                        <ResponsiveContainer width="100%" height="100%">
                            <LineChart data={m.trendData}>
                                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                                <XAxis dataKey="name" tick={{ fontSize: 10, fontWeight: 700, fill: C.slate }} axisLine={false} tickLine={false} />
                                <YAxis tick={{ fontSize: 10, fontWeight: 700, fill: C.slate }} axisLine={false} tickLine={false} tickFormatter={v => `₹${(v/100000).toFixed(0)}L`} />
                                <Tooltip content={<ChartTooltip />} />
                                <Line type="monotone" dataKey="value" name="Actual Spend" stroke={C.blue} strokeWidth={4} dot={{ r: 6, fill: C.blue, strokeWidth: 2, stroke: '#fff' }} activeDot={{ r: 8 }} />
                            </LineChart>
                        </ResponsiveContainer>
                    </SectionCard>
                </Grid>
            </Grid>

            {/* Row 3 */}
            <Grid container spacing={3} sx={{ mb: 4 }}>
                <Grid item xs={12} md={5}>
                    <SectionCard title="Top Vendors by Expenditure" height={380}>
                        <Box sx={{ mt: 1 }}>
                            {m.vendorData.map((v, i) => {
                                const val = v.actuals || 0;
                                const pct = Math.min((val / m.vendorMax) * 100, 100);
                                return (
                                    <Box key={i} sx={{ mb: 2.5 }}>
                                        <Stack direction="row" justifyContent="space-between" sx={{ mb: 0.8 }}>
                                            <Typography sx={{ fontSize: '0.8rem', fontWeight: 700, color: '#1e293b' }}>{truncate(v.vendor, 32)}</Typography>
                                            <Typography sx={{ fontSize: '0.8rem', fontWeight: 800, color: C.blue }}>{fmtL(val)}</Typography>
                                        </Stack>
                                        <LinearProgress 
                                            variant="determinate" 
                                            value={pct} 
                                            sx={{ height: 8, borderRadius: 4, bgcolor: '#f1f5f9', '& .MuiLinearProgress-bar': { borderRadius: 4, bgcolor: C.blue } }}
                                        />
                                    </Box>
                                );
                            })}
                        </Box>
                    </SectionCard>
                </Grid>
                
                <Grid item xs={12} md={7}>
                    <SectionCard 
                        title="Recent Contracts Activity" 
                        height={380}
                        action={
                            <Chip 
                                label="View All" 
                                size="small" 
                                onClick={() => navigate('/tracker')} 
                                sx={{ bgcolor: C.blueL, color: C.blue, fontWeight: 800, cursor: 'pointer' }} 
                            />
                        }
                    >
                        <TableContainer sx={{ maxHeight: 320 }}>
                            <Table size="small" stickyHeader>
                                <TableHead>
                                    <TableRow>
                                        {['UID', 'Vendor', 'Tower', 'Budget', 'Type'].map(h => (
                                            <TableCell key={h} sx={{ fontWeight: 800, fontSize: '0.65rem', color: C.slate, bgcolor: '#f8fafc', borderBottom: `2px solid ${C.border}`, textTransform: 'uppercase' }}>{h}</TableCell>
                                        ))}
                                    </TableRow>
                                </TableHead>
                                <TableBody>
                                    {filteredContracts.slice(0, 8).map((c, i) => (
                                        <TableRow key={i} hover onClick={() => navigate('/tracker')} sx={{ cursor: 'pointer' }}>
                                            <TableCell sx={{ fontSize: '0.75rem', fontWeight: 600 }}>{c.uid}</TableCell>
                                            <TableCell sx={{ fontSize: '0.75rem', fontWeight: 600 }}>{truncate(c.vendor, 20)}</TableCell>
                                            <TableCell sx={{ fontSize: '0.75rem' }}>{c.tower}</TableCell>
                                            <TableCell sx={{ fontSize: '0.75rem', fontWeight: 800, color: C.blue }}>{fmtL(c.budget)}</TableCell>
                                            <TableCell>
                                                <Chip 
                                                    label={c.initiative_type?.includes('New') ? 'New' : 'Existing'} 
                                                    size="small" 
                                                    sx={{ height: 20, fontSize: '0.6rem', fontWeight: 800, bgcolor: c.initiative_type?.includes('New') ? C.tealL : '#f1f5f9', color: c.initiative_type?.includes('New') ? C.teal : C.slate }} 
                                                />
                                            </TableCell>
                                        </TableRow>
                                    ))}
                                </TableBody>
                            </Table>
                        </TableContainer>
                    </SectionCard>
                </Grid>
            </Grid>
        </Box>
    );
}
