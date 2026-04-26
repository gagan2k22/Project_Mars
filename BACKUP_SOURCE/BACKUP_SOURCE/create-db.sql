CREATE DATABASE opex_manager;
CREATE USER opex_user WITH PASSWORD 'OpexSecure2026!';
ALTER ROLE opex_user SET client_encoding TO 'utf8';
ALTER ROLE opex_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE opex_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE opex_manager TO opex_user;
