package com.school.lostfound.entity;

import com.baomidou.mybatisplus.annotation.*;
import lombok.Data;

import java.time.LocalDateTime;

/**
 * 站点保管责任：丢失件被认定「站点保管不当」后的线下赔偿 / 督办记录。
 * 只约束站点（管理方），不涉及学生诚信分。
 */
@Data
@TableName("site_liability")
public class SiteLiability {
    @TableId(type = IdType.AUTO)
    private Long id;

    private Long itemId;

    private Long disputeId;

    private Long pointId;

    private String pointName;

    private Long pointAdminId;

    /** CUSTODY 保管不当 */
    private String faultType;

    private String description;

    /** 0 待处置 1 已处置 */
    private Integer status;

    private String handleNote;

    private Long handledBy;

    private LocalDateTime handledAt;

    private Long createdBy;

    @TableField(fill = FieldFill.INSERT)
    private LocalDateTime createdAt;

    @TableField(fill = FieldFill.INSERT_UPDATE)
    private LocalDateTime updatedAt;
}
