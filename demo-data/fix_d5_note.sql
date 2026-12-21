UPDATE dispute
SET point_check_note = '11-17 下午到图书馆站核实：货架、还书箱与后台暂存区均未见该机；调取 11-13 至 11-17 的交接登记，最后一次记录为 11-15 由他人现场取走，交接栏无签字。'
WHERE id = 5;

SELECT id, point_check_note, point_checker_id, point_check_stand_in
FROM dispute WHERE id = 5;
