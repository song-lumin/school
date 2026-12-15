select f.id, f.title, f.category, f.item_status, f.founder_id, f.drop_point_id,
       (select count(*) from claim_apply c where c.item_id=f.id and c.apply_status=0) pending
from found_item f
where f.item_status in (1,2)
order by pending desc, f.id
limit 15;
