-- ============================================================
--  K-Drama Analytics Dashboard  |  Analysis Queries
--  "What Makes a Drama a Hit?"
--  Run against kdrama.db (SQLite). Each block answers one
--  business question from the project brief.
-- ============================================================


-- ------------------------------------------------------------
-- 1) TOP 10 HIGHEST-RATED DRAMAS
--    Tie-break on viewers so the most-loved hit wins.
-- ------------------------------------------------------------
SELECT title, release_year, genre, platform, rating, viewers_millions
FROM kdramas
ORDER BY rating DESC, viewers_millions DESC
LIMIT 10;


-- ------------------------------------------------------------
-- 2) MOST POPULAR GENRES
--    Popularity = number of titles + total audience reached.
-- ------------------------------------------------------------
SELECT genre,
       COUNT(*)                       AS drama_count,
       ROUND(AVG(rating), 2)          AS avg_rating,
       ROUND(SUM(viewers_millions), 1) AS total_viewers_m
FROM kdramas
GROUP BY genre
ORDER BY total_viewers_m DESC;


-- ------------------------------------------------------------
-- 3) WHICH ACTORS APPEAR IN THE MOST HIT DRAMAS  (rating >= 8.5)
--    Actors and actresses unioned into a single leaderboard.
-- ------------------------------------------------------------
WITH talent AS (
    SELECT main_actor   AS star, rating, revenue_musd FROM kdramas
    UNION ALL
    SELECT main_actress AS star, rating, revenue_musd FROM kdramas
)
SELECT star,
       COUNT(*)                                            AS total_dramas,
       SUM(CASE WHEN rating >= 8.5 THEN 1 ELSE 0 END)      AS hit_dramas,
       ROUND(AVG(rating), 2)                               AS avg_rating,
       ROUND(SUM(revenue_musd), 1)                         AS total_revenue_m
FROM talent
WHERE star NOT LIKE 'Actor %' AND star NOT LIKE 'Actress %'
GROUP BY star
HAVING hit_dramas > 0
ORDER BY hit_dramas DESC, avg_rating DESC
LIMIT 15;


-- ------------------------------------------------------------
-- 4) HIGHEST REVENUE DRAMAS (with profit & ROI)
-- ------------------------------------------------------------
SELECT title, release_year, platform,
       budget_musd, revenue_musd,
       ROUND(revenue_musd - budget_musd, 2)            AS profit_musd,
       ROUND(revenue_musd / NULLIF(budget_musd, 0), 2) AS roi
FROM kdramas
ORDER BY revenue_musd DESC
LIMIT 10;


-- ------------------------------------------------------------
-- 5) BEST PLATFORM FOR K-DRAMAS
--    Ranked by avg rating, but with volume, reach & revenue context.
-- ------------------------------------------------------------
SELECT platform,
       COUNT(*)                        AS titles,
       ROUND(AVG(rating), 2)           AS avg_rating,
       ROUND(AVG(viewers_millions), 2) AS avg_viewers_m,
       ROUND(SUM(revenue_musd), 1)     AS total_revenue_m,
       SUM(awards_won)                 AS total_awards
FROM kdramas
GROUP BY platform
HAVING titles >= 20
ORDER BY avg_rating DESC;


-- ------------------------------------------------------------
-- 6) AVERAGE RATINGS BY GENRE
-- ------------------------------------------------------------
SELECT genre,
       ROUND(AVG(rating), 2)  AS avg_rating,
       ROUND(MIN(rating), 1)  AS min_rating,
       ROUND(MAX(rating), 1)  AS max_rating,
       COUNT(*)               AS titles
FROM kdramas
GROUP BY genre
ORDER BY avg_rating DESC;


-- ------------------------------------------------------------
-- 7) MOST SUCCESSFUL RELEASE YEAR
--    "Success" blended: avg rating + total revenue + hit count.
-- ------------------------------------------------------------
SELECT release_year,
       COUNT(*)                                       AS titles,
       ROUND(AVG(rating), 2)                          AS avg_rating,
       SUM(CASE WHEN rating >= 8.5 THEN 1 ELSE 0 END) AS hits,
       ROUND(SUM(revenue_musd), 1)                    AS total_revenue_m
FROM kdramas
GROUP BY release_year
ORDER BY total_revenue_m DESC;


-- ------------------------------------------------------------
-- 8) AWARD-WINNING TRENDS
--    Are awards concentrated in certain genres / years?
-- ------------------------------------------------------------
-- 8a. Awards by genre
SELECT genre,
       SUM(awards_won)                 AS total_awards,
       ROUND(AVG(awards_won), 2)       AS avg_awards_per_title,
       ROUND(AVG(rating), 2)           AS avg_rating
FROM kdramas
GROUP BY genre
ORDER BY total_awards DESC;

-- 8b. Awards trend over time
SELECT release_year,
       SUM(awards_won)           AS total_awards,
       ROUND(AVG(rating), 2)     AS avg_rating
FROM kdramas
GROUP BY release_year
ORDER BY release_year;


-- ------------------------------------------------------------
-- BONUS) WHAT CORRELATES WITH A HIGH RATING?
--    Compare hits vs the rest on budget, episodes & star power.
-- ------------------------------------------------------------
SELECT CASE WHEN rating >= 8.5 THEN 'Hit (>=8.5)' ELSE 'Non-hit' END AS bucket,
       COUNT(*)                        AS titles,
       ROUND(AVG(budget_musd), 2)      AS avg_budget_m,
       ROUND(AVG(episodes), 1)         AS avg_episodes,
       ROUND(AVG(viewers_millions), 2) AS avg_viewers_m,
       ROUND(AVG(revenue_musd), 2)     AS avg_revenue_m
FROM kdramas
GROUP BY bucket;
