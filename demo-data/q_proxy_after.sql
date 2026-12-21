select id, user_id, change_amount, operation_type, related_item_id, related_apply_id, reason, created_at
from credit_log where related_item_id = 8 order by id;
select id, nickname, real_name, credit_score from sys_user where id in (6, 11);
