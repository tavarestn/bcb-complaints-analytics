-- Client-weighted complaint index per quarter for incumbent banks vs digital players.
-- Weighting by clients answers: "for the average customer of this segment, how many upheld complaints per million?"
SELECT period, year, quarter, segment,
       ROUND(SUM(complaint_index * clients) / SUM(clients), 2) AS weighted_index,
       ROUND(SUM(clients) / 1e6, 1)                           AS clients_millions,
       COUNT(*)                                               AS institutions
FROM ranking
WHERE is_large AND complaint_index IS NOT NULL AND segment <> 'Other'
GROUP BY period, year, quarter, segment
ORDER BY year, quarter, segment;
