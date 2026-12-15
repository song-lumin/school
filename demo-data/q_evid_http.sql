SELECT id, dispute_type, evidence_images
FROM dispute
WHERE evidence_images LIKE '%http%'
ORDER BY id;
