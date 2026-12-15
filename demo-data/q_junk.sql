SELECT '=== dispute notes ===' AS x;
SELECT id, handler_note, point_check_note FROM dispute ORDER BY id;
SELECT '=== item 100 ===' AS x;
SELECT id, title, description FROM found_item WHERE id=100;
SELECT '=== chat all ===' AS x;
SELECT id, dispute_id, LEFT(content,60) AS c FROM chat_message ORDER BY id;
SELECT '=== suspicious messages ===' AS x;
SELECT id, LEFT(content,70) AS c FROM sys_message WHERE content LIKE '%司法%' OR content LIKE '%阿斯顿%' OR content LIKE '%撒旦%';
