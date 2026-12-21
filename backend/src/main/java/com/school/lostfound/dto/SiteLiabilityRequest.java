package com.school.lostfound.dto;

import lombok.Data;

/** 站点保管督办：认定说明 / 处置说明都只有一个可选短句 */
@Data
public class SiteLiabilityRequest {
    private String description;
}
