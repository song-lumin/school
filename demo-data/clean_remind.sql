DELETE FROM sys_message WHERE biz_type IN ('CLAIM_REMIND','DISPUTE_REMIND'); SELECT COUNT(*) AS left_remind FROM sys_message WHERE biz_type IN ('CLAIM_REMIND','DISPUTE_REMIND');
