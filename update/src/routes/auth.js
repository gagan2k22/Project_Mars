'use strict';
const express = require('express');
const bcrypt = require('bcryptjs');
const { getDb, auditLog } = require('../database/db');
const router = express.Router();

// Auth middleware - export for use in other routes
function requireAuth(req, res, next) {
  if (!req.session?.user) return res.status(401).json({ error: 'Not authenticated' });
  next();
}

function requireAdmin(req, res, next) {
  if (!req.session?.user) return res.status(401).json({ error: 'Not authenticated' });
  if (req.session.user.role !== 'admin') return res.status(403).json({ error: 'Admin access required' });
  next();
}

// POST /api/auth/login
router.post('/login', (req, res) => {
  const { username, password } = req.body;
  if (!username || !password) return res.status(400).json({ error: 'Username and password required' });
  const db = getDb();
  const user = db.prepare('SELECT * FROM users WHERE username = ? AND active = 1').get(username);
  if (!user || !bcrypt.compareSync(password, user.password)) {
    auditLog(db, { username }, 'LOGIN_FAIL', 'users', username, null, null, req.ip);
    return res.status(401).json({ error: 'Invalid credentials' });
  }
  db.prepare('UPDATE users SET last_login = datetime("now") WHERE id = ?').run(user.id);
  req.session.user = { id: user.id, username: user.username, full_name: user.full_name, role: user.role, email: user.email };
  auditLog(db, req.session.user, 'LOGIN', 'users', String(user.id), null, null, req.ip);
  res.json({ success: true, user: req.session.user });
});

// POST /api/auth/logout
router.post('/logout', (req, res) => {
  const user = req.session.user;
  req.session.destroy(() => {
    if (user) auditLog(getDb(), user, 'LOGOUT', 'users', String(user.id), null, null, req.ip);
    res.json({ success: true });
  });
});

// GET /api/auth/me
router.get('/me', requireAuth, (req, res) => {
  res.json({ user: req.session.user });
});

// POST /api/auth/change-password
router.post('/change-password', requireAuth, (req, res) => {
  const { current, newPass } = req.body;
  if (!current || !newPass) return res.status(400).json({ error: 'Both fields required' });
  if (newPass.length < 8) return res.status(400).json({ error: 'Password must be at least 8 characters' });
  const db = getDb();
  const user = db.prepare('SELECT * FROM users WHERE id = ?').get(req.session.user.id);
  if (!bcrypt.compareSync(current, user.password)) return res.status(400).json({ error: 'Current password incorrect' });
  db.prepare('UPDATE users SET password = ? WHERE id = ?').run(bcrypt.hashSync(newPass, 10), user.id);
  auditLog(db, req.session.user, 'CHANGE_PASSWORD', 'users', String(user.id), null, null, req.ip);
  res.json({ success: true });
});

module.exports = router;
module.exports.requireAuth = requireAuth;
module.exports.requireAdmin = requireAdmin;
