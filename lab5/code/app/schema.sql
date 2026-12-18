PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS users(
 id TEXT PRIMARY KEY, username TEXT NOT NULL UNIQUE, salt BLOB NOT NULL,
 password_hash BLOB NOT NULL, displayName TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('admin','buyer')),
 status TEXT NOT NULL CHECK(status IN ('active','disabled')));
CREATE TABLE IF NOT EXISTS installation(
 singleton INTEGER PRIMARY KEY CHECK(singleton=1),
 initial_admin TEXT NOT NULL REFERENCES users(id));
CREATE TABLE IF NOT EXISTS sessions(
 digest BLOB PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id));
CREATE INDEX IF NOT EXISTS sessions_owner ON sessions(user_id);
CREATE TABLE IF NOT EXISTS counters(kind TEXT PRIMARY KEY, last_id INTEGER NOT NULL);

-- Original items table from lab4/project/src/service.cpp.
CREATE TABLE IF NOT EXISTS items(
 id TEXT PRIMARY KEY, seller_id TEXT NOT NULL REFERENCES users(id),
 title TEXT NOT NULL, category TEXT NOT NULL, description TEXT NOT NULL,
 quality TEXT NOT NULL, location TEXT NOT NULL,
 price_fen INTEGER NOT NULL CHECK(price_fen BETWEEN 0 AND 9999999),
 status TEXT NOT NULL CHECK(status IN
 ('draft','pending','rejected','published','reserved','handover','sold','offline')),
 locked INTEGER NOT NULL DEFAULT 0, version INTEGER NOT NULL DEFAULT 1,
 created_at INTEGER NOT NULL);
