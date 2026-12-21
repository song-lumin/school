SELECT '=== answers ===' AS x;
SELECT id, item_id, LEFT(answer, 40) AS a FROM claim_apply ORDER BY id;
SELECT '=== junk scan: short/latin answers ===' AS x;
SELECT id, answer FROM claim_apply WHERE CHAR_LENGTH(answer) <= 6 OR answer LIKE '%测试%' OR answer LIKE '%wer%';
