SELECT 'item100' AS k, title FROM found_item WHERE id = 100;
SELECT 'dispute102' AS k, LEFT(handler_note, 26) AS v FROM dispute WHERE id = 102;
SELECT 'dispute103' AS k, LEFT(handler_note, 26) AS v FROM dispute WHERE id = 103;
SELECT 'dispute904' AS k, LEFT(point_check_note, 26) AS v FROM dispute WHERE id = 904;
SELECT 'chat_count' AS k, COUNT(*) AS v FROM chat_message;
SELECT 'sysmsg_junk' AS k, COUNT(*) AS v FROM sys_message WHERE content LIKE '%阿斯顿%' OR content LIKE '%司法活动%' OR content LIKE '%温热微软%';
