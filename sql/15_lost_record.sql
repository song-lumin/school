-- 15: 丢失档案（lost_record）
-- 说明：判为丢失之后，此前只有 found_item 上的几个时间戳，没有「这一件是什么时候丢的、
--       失主是谁、怎么联系、通知过几次、谁取走的」这样一份可以查、可以补、可以追的档案。
--       这里一件丢件一条记录，判丢时自动开档，找回/取走/归档时回写结果。
--       contact_channel 统一走平台站内信：系统不额外收集手机号，避免隐私面扩大。

CREATE TABLE IF NOT EXISTS lost_record (
    id                  BIGINT       NOT NULL AUTO_INCREMENT,
    item_id             BIGINT       NOT NULL COMMENT 'found_item.id，一件丢件一条档案',
    drop_point_id       BIGINT       NULL     COMMENT '判丢时所在点位',
    lost_at             DATETIME     NULL     COMMENT '何时判为丢失（found_item.lost_at 的快照）',
    lost_by             BIGINT       NULL     COMMENT '判丢经办人（点位负责人或系统管理员）',
    lost_source         VARCHAR(20)  NULL     COMMENT 'DISPUTE=工单定责 / POINT=点位手判 / AUTO=巡检；历史回填为 BACKFILL',
    lost_reason         VARCHAR(500) NULL     COMMENT '判丢依据（工单结论或点位说明）',

    owner_user_id       BIGINT       NULL     COMMENT '失主（平台用户）；未认领过时为空，可取走时补登',
    owner_name          VARCHAR(50)  NULL     COMMENT '失主称呼（现场登记用，可为空）',
    contact_channel     VARCHAR(20)  NOT NULL DEFAULT 'PLATFORM' COMMENT '联系方式：PLATFORM=平台站内信 / OFFLINE=线下当面 / NONE=暂不联系',
    owner_note          VARCHAR(500) NULL     COMMENT '补充说明（如「同宿舍同学代领」「失主只留了微信」）',

    notify_count        INT          NOT NULL DEFAULT 0 COMMENT '已向失主发出通知次数',
    first_notified_at   DATETIME     NULL     COMMENT '第一次通知时间',
    last_notified_at    DATETIME     NULL     COMMENT '最近一次通知时间',

    recovered_at        DATETIME     NULL     COMMENT '找回时间（实物回到站点）',
    recovered_by        BIGINT       NULL     COMMENT '找回经办人',
    taken_at            DATETIME     NULL     COMMENT '失主取走时间',
    taken_by            BIGINT       NULL     COMMENT '取走登记经办人',
    taker_user_id       BIGINT       NULL     COMMENT '实际取走人（平台用户，可空）',
    taker_name          VARCHAR(50)  NULL     COMMENT '实际取走人姓名（现场登记）',
    handover_note       VARCHAR(500) NULL     COMMENT '交付说明（证件核对、代领关系等）',

    close_type          VARCHAR(20)  NULL     COMMENT 'TAKEN=已取走 / ARCHIVED=确认找不回 / VOIDED=丢失结论被驳回',
    closed_at           DATETIME     NULL     COMMENT '结案时间',
    close_note          VARCHAR(500) NULL     COMMENT '结案说明',

    created_at          DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_lost_record_item (item_id),
    KEY idx_lost_record_point (drop_point_id),
    KEY idx_lost_record_owner (owner_user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='丢失档案：一件丢件一条，记录何时丢、失主、联系方式与处置轨迹';

-- 历史丢件回填：判丢时间、点位、失主（优先取被「物品丢失」终止的那条申请的认领人）
INSERT INTO lost_record (item_id, drop_point_id, lost_at, lost_source, notify_count, recovered_at, taken_at, taken_by)
SELECT i.id, i.drop_point_id, i.lost_at, 'BACKFILL', 0, i.lost_recovered_at, i.taken_at, i.taken_by
FROM found_item i
WHERE i.lost_at IS NOT NULL
  AND NOT EXISTS (SELECT 1 FROM lost_record r WHERE r.item_id = i.id);

UPDATE lost_record r
JOIN (
    SELECT c.item_id, c.claimer_id
    FROM claim_apply c
    JOIN (
        SELECT item_id, MAX(id) AS max_id
        FROM claim_apply
        WHERE apply_status = 2 AND reject_reason LIKE '%物品丢失%'
        GROUP BY item_id
    ) t ON t.max_id = c.id
) o ON o.item_id = r.item_id
SET r.owner_user_id = o.claimer_id
WHERE r.owner_user_id IS NULL;

-- 已经归档的历史丢件：档案同步结案，避免「物品已归档、档案还挂着」
UPDATE lost_record r
JOIN found_item i ON i.id = r.item_id
SET r.close_type = CASE WHEN r.taken_at IS NOT NULL THEN 'TAKEN' ELSE 'ARCHIVED' END,
    r.closed_at = COALESCE(i.takedown_at, i.auto_archived_at)
WHERE i.item_status = 4
  AND r.close_type IS NULL;