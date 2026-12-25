"""WMS SQLite schema DDL."""

WMS_SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    sku         TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    unit        TEXT NOT NULL DEFAULT 'Stk',
    weight_g    INTEGER NOT NULL DEFAULT 0,
    length_mm   INTEGER NOT NULL DEFAULT 0,
    width_mm    INTEGER NOT NULL DEFAULT 0,
    height_mm   INTEGER NOT NULL DEFAULT 0,
    tote_type   TEXT NOT NULL DEFAULT 'standard',
    min_stock   INTEGER NOT NULL DEFAULT 0,
    color       TEXT NOT NULL DEFAULT '#35e0c1',
    active      INTEGER NOT NULL DEFAULT 1,
    note        TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS locations (
    location_id  TEXT PRIMARY KEY,
    zone         TEXT NOT NULL DEFAULT 'LAGER',
    aisle        TEXT NOT NULL DEFAULT '',
    rack         TEXT NOT NULL DEFAULT '',
    level        INTEGER NOT NULL DEFAULT 1,
    capacity_qty INTEGER NOT NULL DEFAULT 100,
    capacity_g   INTEGER NOT NULL DEFAULT 25000,
    active       INTEGER NOT NULL DEFAULT 1,
    note         TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS stock (
    sku         TEXT NOT NULL,
    location_id TEXT NOT NULL,
    qty         INTEGER NOT NULL DEFAULT 0,
    reserved    INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (sku, location_id),
    FOREIGN KEY (sku) REFERENCES articles(sku),
    FOREIGN KEY (location_id) REFERENCES locations(location_id)
);

CREATE TABLE IF NOT EXISTS movements (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at    TEXT NOT NULL,
    kind          TEXT NOT NULL,
    sku           TEXT NOT NULL,
    qty           INTEGER NOT NULL,
    from_location TEXT,
    to_location   TEXT,
    reference     TEXT NOT NULL DEFAULT '',
    user_id       TEXT,
    detail        TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_stock_sku ON stock (sku);
CREATE INDEX IF NOT EXISTS idx_stock_loc ON stock (location_id);
CREATE INDEX IF NOT EXISTS idx_mov_created ON movements (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_mov_sku ON movements (sku);
"""
