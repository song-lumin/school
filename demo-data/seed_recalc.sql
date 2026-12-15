UPDATE user u SET credit_score = (SELECT COALESCE(SUM(c.change_amount),0) FROM credit_log c WHERE c.user_id = u.id);
UPDATE user u SET misclaim_count = (SELECT COUNT(*) FROM credit_log c WHERE c.user_id = u.id AND c.operation_type = 'MISCLAIM_COUNT');
SELECT 'score_check' AS k, COUNT(*) AS mismatch FROM (
  SELECT u.id FROM user u
  WHERE u.credit_score <> (SELECT COALESCE(SUM(c.change_amount),0) FROM credit_log c WHERE c.user_id = u.id)
) t;
