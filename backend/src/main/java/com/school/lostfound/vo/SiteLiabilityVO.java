package com.school.lostfound.vo;

import lombok.Data;

import java.time.LocalDateTime;

/** 站点保管责任 / 督办单 */
@Data
public class SiteLiabilityVO {
    private Long id;
    private Long itemId;
    private String itemTitle;
    private Long disputeId;
    private Long pointId;
    private String pointName;
    private String faultType;
    private String description;
    private Integer status;
    private String handleNote;
    private LocalDateTime handledAt;
    private LocalDateTime createdAt;
}
