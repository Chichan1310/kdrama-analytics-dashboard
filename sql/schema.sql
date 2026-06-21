-- ============================================================
--  K-Drama Analytics Dashboard  |  Database Schema (SQLite)
-- ============================================================
--  A single, denormalized analytics table is used for fast
--  dashboard queries. (For a normalized model you would split
--  out platforms / actors into dimension tables — see README.)
-- ============================================================

DROP TABLE IF EXISTS kdramas;

CREATE TABLE kdramas (
    drama_id          INTEGER PRIMARY KEY,
    title             TEXT    NOT NULL,
    release_year      INTEGER NOT NULL,
    genre             TEXT    NOT NULL,
    episodes          INTEGER NOT NULL,
    rating            REAL    NOT NULL,   -- MyDramaList / IMDb style, 0-10
    viewers_millions  REAL    NOT NULL,   -- estimated total viewers (millions)
    platform          TEXT    NOT NULL,
    main_actor        TEXT,
    main_actress      TEXT,
    country           TEXT,
    budget_musd       REAL,               -- production budget (million USD)
    revenue_musd      REAL,               -- estimated revenue (million USD)
    awards_won        INTEGER DEFAULT 0,
    user_reviews      INTEGER DEFAULT 0
);

-- Indexes for the most common dashboard filters / sorts.
CREATE INDEX idx_kdramas_genre    ON kdramas (genre);
CREATE INDEX idx_kdramas_year     ON kdramas (release_year);
CREATE INDEX idx_kdramas_platform ON kdramas (platform);
CREATE INDEX idx_kdramas_rating   ON kdramas (rating DESC);

-- Convenience view: a drama is a "hit" if rating >= 8.5.
DROP VIEW IF EXISTS hit_dramas;
CREATE VIEW hit_dramas AS
SELECT *,
       (revenue_musd - budget_musd)            AS profit_musd,
       ROUND(revenue_musd / NULLIF(budget_musd, 0), 2) AS roi
FROM kdramas
WHERE rating >= 8.5;
