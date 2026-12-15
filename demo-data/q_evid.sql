SELECT id, dispute_type, status, evidence_images
FROM dispute
WHERE evidence_images IS NOT NULL AND evidence_images <> ''
ORDER BY id;
