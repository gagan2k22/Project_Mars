-- Create database and user for OPEX Manager
CREATE DATABASE opex_manager;
CREATE USER opex_user WITH PASSWORD 'OpexSecure2026!';

-- Connect to the new database
\c opex_manager

-- Grant privileges
ALTER ROLE opex_user SET client_encoding TO 'utf8';
ALTER ROLE opex_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE opex_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE opex_manager TO opex_user;

-- Grant schema privileges
GRANT ALL ON SCHEMA public TO opex_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO opex_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO opex_user;

-- Verify setup
\l opex_manager
\du opex_user
