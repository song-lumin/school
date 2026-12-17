package com.school.lostfound.entity;

import com.baomidou.mybatisplus.annotation.*;
import com.baomidou.mybatisplus.extension.handlers.JacksonTypeHandler;
import lombok.Data;

import java.time.LocalDateTime;
import java.util.List;

@Data
@TableName(value = "report_log", autoResultMap = true)
public class ReportLog {
    @TableId(type = IdType.AUTO)
    private Long id;

    private Long reporterId;

    private Long itemId;

    private String targetType;

    private Long noticeId;

    private String reportType;

    private String description;

    @TableField(typeHandler = JacksonTypeHandler.class)
    private List<String> evidenceImages;

    private Integer status;

    private String handlerNote;

    private Long handlerId;

    private LocalDateTime handledAt;

    /** 处置 SLA 催办次数（待处理超 24h 提醒管理员，单条最多 3 次） */
    private Integer slaRemindCount;

    /** 最近一次催办时间 */
    private LocalDateTime slaRemindedAt;

    @TableField(fill = FieldFill.INSERT)
    private LocalDateTime createdAt;

    @TableField(fill = FieldFill.INSERT_UPDATE)
    private LocalDateTime updatedAt;
}
