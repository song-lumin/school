SELECT id, status, dispute_type, created_at, point_checked_at
FROM dispute
ORDER BY status ASC, created_at DESC
LIMIT 12;
