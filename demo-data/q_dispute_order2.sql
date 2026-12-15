SELECT id, status, dispute_type, created_at
FROM dispute
WHERE id IN (203,202,212,205,204,6,1,2,210,211)
ORDER BY created_at DESC;
