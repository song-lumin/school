SELECT d.id, d.dispute_type, d.site_verdict, d.site_dispose, d.status, d.item_id,
       fi.item_status, fi.lost_at, fi.title
FROM dispute d LEFT JOIN found_item fi ON fi.id = d.item_id
WHERE d.status IN (0, 3, 4)
ORDER BY d.id;
