-- How stable is each large institution's index over the last eight quarters?
WITH recent AS (
    SELECT *, DENSE_RANK() OVER (ORDER BY year DESC, quarter DESC) AS q_back
    FROM ranking WHERE is_large AND complaint_index IS NOT NULL
)
SELECT institution, segment,
       COUNT(*)                          AS quarters,
       ROUND(AVG(complaint_index), 1)    AS avg_index,
       ROUND(MIN(complaint_index), 1)    AS best,
       ROUND(MAX(complaint_index), 1)    AS worst,
       ROUND(STDDEV_SAMP(complaint_index), 1) AS std_dev
FROM recent
WHERE q_back <= 8
GROUP BY institution, segment
HAVING COUNT(*) >= 6
ORDER BY avg_index;
