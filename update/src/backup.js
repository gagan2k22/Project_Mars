'use strict';
const fs = require('fs');
const path = require('path');
require('dotenv').config();

const DB_PATH = process.env.DB_PATH || './database/pharmova_erp.db';
const BACKUP_DIR = process.env.BACKUP_DIR || './backups';
const RETENTION_DAYS = parseInt(process.env.BACKUP_RETENTION_DAYS) || 30;

if (!fs.existsSync(BACKUP_DIR)) fs.mkdirSync(BACKUP_DIR, { recursive: true });

function createBackup(createdBy = 'system') {
  if (!fs.existsSync(DB_PATH)) throw new Error('Database file not found');
  const ts = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
  const filename = `pharmova_erp_backup_${ts}_${createdBy}.db`;
  const dest = path.join(BACKUP_DIR, filename);
  fs.copyFileSync(DB_PATH, dest);
  console.log(`[BACKUP] Created: ${filename} (${(fs.statSync(dest).size / 1024).toFixed(1)} KB)`);
  pruneOldBackups();
  return dest;
}

function listBackups() {
  return fs.readdirSync(BACKUP_DIR)
    .filter(f => f.endsWith('.db'))
    .map(f => {
      const full = path.join(BACKUP_DIR, f);
      const stat = fs.statSync(full);
      return { filename: f, size: stat.size, created: stat.mtime };
    })
    .sort((a, b) => b.created - a.created);
}

function restoreBackup(filename) {
  const src = path.join(BACKUP_DIR, filename);
  if (!fs.existsSync(src)) throw new Error('Backup file not found: ' + filename);
  // Save current as pre-restore backup
  if (fs.existsSync(DB_PATH)) {
    const ts = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
    fs.copyFileSync(DB_PATH, path.join(BACKUP_DIR, `pre_restore_${ts}.db`));
  }
  fs.copyFileSync(src, DB_PATH);
  console.log(`[RESTORE] Restored from: ${filename}`);
}

function pruneOldBackups() {
  const cutoff = Date.now() - RETENTION_DAYS * 24 * 60 * 60 * 1000;
  const files = fs.readdirSync(BACKUP_DIR).filter(f => f.startsWith('pharmova_erp_backup_'));
  let pruned = 0;
  for (const f of files) {
    const full = path.join(BACKUP_DIR, f);
    if (fs.statSync(full).mtimeMs < cutoff) {
      fs.unlinkSync(full);
      pruned++;
    }
  }
  if (pruned > 0) console.log(`[BACKUP] Pruned ${pruned} old backup(s)`);
}

module.exports = { createBackup, listBackups, restoreBackup, pruneOldBackups };

// CLI usage: node src/backup.js
if (require.main === module) {
  const action = process.argv[2] || 'create';
  if (action === 'create') {
    const f = createBackup('cli');
    console.log('Backup created:', f);
  } else if (action === 'list') {
    console.table(listBackups());
  } else if (action === 'restore') {
    if (!process.argv[3]) { console.error('Usage: node src/backup.js restore <filename>'); process.exit(1); }
    restoreBackup(process.argv[3]);
  }
}
