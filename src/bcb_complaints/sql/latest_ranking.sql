-- Large institutions in the most recent quarter, ranked by complaint index (lower is better).
WITH latest AS (SELECT MAX(year * 10 + quarter) AS yq FROM ranking)
SELECT institution, segment, complaint_index,
       ROUND(clients / 1e6, 1)          AS clients_millions,
       complaints_upheld,
       RANK() OVER (ORDER BY complaint_index) AS position
FROM ranking, latest
WHERE is_large AND year * 10 + quarter = latest.yq AND complaint_index IS NOT NULL
ORDER BY complaint_index;
