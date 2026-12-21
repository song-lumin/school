select c.id, c.item_id, c.claimer_id, c.apply_status, f.founder_id, f.item_status, f.drop_point_id
from claim_apply c join found_item f on f.id=c.item_id
where c.apply_status=0 order by c.id;
select d.id, d.admin_id, d.name from drop_point d order by d.id;
