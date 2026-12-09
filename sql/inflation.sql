-- Input: monthly CPI index levels on the same 2018=100 base.
-- Keep the official all-items index separate from the two illustrative baskets.
WITH RECURSIVE
months(month) AS (
    SELECT :first_month
    UNION ALL
    SELECT strftime('%Y-%m', month || '-01', '+1 month')
    FROM months WHERE month < :last_month
),
places(location) AS (VALUES ('Baguio City'), ('Pangasinan')),
wide AS (
    -- The month/place grid keeps gaps visible. Input keys are unique on load.
    SELECT p.location, m.month,
           MAX(CASE WHEN c.category = 'all_items' THEN c.cpi END) AS all_items,
           MAX(CASE WHEN c.category = 'food'      THEN c.cpi END) AS food,
           MAX(CASE WHEN c.category = 'transport' THEN c.cpi END) AS transport,
           MAX(CASE WHEN c.category = 'housing'   THEN c.cpi END) AS housing
    FROM places AS p CROSS JOIN months AS m
    LEFT JOIN cpi AS c ON c.location = p.location AND c.month = m.month
    GROUP BY p.location, m.month
),
components AS (
    SELECT *,
           rtrim(CASE WHEN food IS NULL THEN 'food|' ELSE '' END ||
                 CASE WHEN transport IS NULL THEN 'transport|' ELSE '' END ||
                 CASE WHEN housing IS NULL THEN 'housing|' ELSE '' END, '|')
               AS missing_basket
    FROM wide
),
levels(location, month, series, idx, missing) AS (
    SELECT location, month, 'all_items', all_items,
           CASE WHEN all_items IS NULL THEN 'all_items' ELSE '' END
    FROM components
    UNION ALL
    -- Fixed base-year spending shares: food / transport / housing. The second
    -- scenario moves ten percentage points from housing to food, not transport.
    -- Arithmetic with any NULL component returns NULL; never reweight survivors.
    SELECT location, month, 'baseline',
           0.40 * food + 0.25 * transport + 0.35 * housing, missing_basket
    FROM components
    UNION ALL
    SELECT location, month, 'food_heavy',
           0.50 * food + 0.25 * transport + 0.25 * housing, missing_basket
    FROM components
),
paired AS (
    SELECT cur.location, cur.month, cur.series, cur.idx AS current_index,
           prev.idx AS prior_year_index, cur.missing AS missing_current,
           COALESCE(prev.missing, CASE WHEN cur.series = 'all_items'
                                      THEN 'all_items'
                                      ELSE 'food|transport|housing' END) AS missing_prior
    FROM levels AS cur
    LEFT JOIN levels AS prev
        ON prev.location = cur.location AND prev.series = cur.series
       AND prev.month = strftime('%Y-%m', cur.month || '-01', '-1 year')
    WHERE cur.month BETWEEN :report_start AND :report_end
)
SELECT location, month, series,
       100.0 * (current_index / prior_year_index - 1.0) AS inflation_pct,
       current_index, prior_year_index, missing_current, missing_prior,
       CASE WHEN current_index IS NULL AND prior_year_index IS NULL THEN 'missing_both'
            WHEN current_index IS NULL THEN 'missing_current'
            WHEN prior_year_index IS NULL THEN 'missing_prior'
            ELSE 'complete' END AS status
FROM paired
ORDER BY location, month, series;
