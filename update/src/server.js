'use strict';
require('dotenv').config();
const express    = require('express');
const session    = require('express-session');
const helmet     = require('helmet');
const cors       = require('cors');
const morgan     = require('morgan');
const compression= require('compression');
const rateLimit  = require('express-rate-limit');
const path       = require('path');
const fs         = require('fs');
const cron       = require('node-cron');

const app  = express();
const PORT = process.env.PORT || 3000;
const HOST = process.env.HOST || '0.0.0.0';

['./database','./backups','./public','./public/downloads'].forEach(d => {
  if (!fs.existsSync(d)) fs.mkdirSync(d, { recursive: true });
});

app.use(helmet({ contentSecurityPolicy: false }));
app.use(compression());
app.use(cors({ origin: true, credentials: true }));
app.use(morgan('combined'));
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true, limit: '10mb' }));
app.use('/api/auth/login', rateLimit({ windowMs: 15*60*1000, max: 20 }));
app.use('/api/', rateLimit({ windowMs: 60*1000, max: 500 }));
app.use(session({
  secret: process.env.SESSION_SECRET || 'pharmova-erp-v3-secret-2027',
  resave: false, saveUninitialized: false,
  cookie: { secure: false, httpOnly: true, maxAge: 28800000 }
}));

app.use(express.static(path.join(__dirname, '../public')));

// Core routes
app.use('/api/auth',        require('./routes/auth'));
app.use('/api/contracts',   require('./routes/contracts'));
app.use('/api/capex',       require('./routes/capex'));
app.use('/api/boa',         require('./routes/boa'));
app.use('/api/calculations',require('./routes/calculations'));
app.use('/api/reports',     require('./routes/reports'));
app.use('/api/backup',      require('./routes/backup'));
app.use('/api/users',       require('./routes/users'));
app.use('/api/dashboard',   require('./routes/dashboard'));
app.use('/api/ppt',         require('./routes/ppt'));

app.get('*', (req, res) => res.sendFile(path.join(__dirname, '../public/index.html')));

// Auto-backup
cron.schedule(process.env.BACKUP_CRON || '0 2 * * *', () => {
  try { require('./backup').createBackup('scheduled'); }
  catch(e) { console.error('[CRON] Backup failed:', e.message); }
});

app.use((err, req, res, next) => {
  console.error(err.stack);
  res.status(500).json({ error: 'Internal server error', message: err.message });
});

app.listen(PORT, HOST, () => {
  console.log(`\n╔═══════════════════════════════════════════════╗`);
  console.log(`║   Pharmova DIT Budget ERP v3.0 (Full Data)   ║`);
  console.log(`║   URL: http://${HOST}:${PORT}                    ║`);
  console.log(`╚═══════════════════════════════════════════════╝\n`);
});
module.exports = app;
