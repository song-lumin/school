package com.school.lostfound.dto;

import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import lombok.Data;

/** 丢失档案补录：失主是谁、电话多少（渠道由系统按「有没有账号 / 有没有电话」自动推导） */
@Data
public class LostRecordUpdateRequest {

    /** 失主（平台用户 id）；传 0 表示清空 */
    private Long ownerUserId;

    @Size(max = 50, message = "失主称呼最多 50 字")
    private String ownerName;

    /** 失主联系电话：手机 11 位或座机（可带 -），留空表示不登记 */
    @Pattern(regexp = "^$|^1[3-9]\\d{9}$|^0\\d{2,3}-?\\d{7,8}$", message = "请填 11 位手机号，或带区号的座机号")
    private String ownerPhone;

    /** PLATFORM / OFFLINE / NONE；不传则按账号与电话自动推导 */
    private String contactChannel;

    @Size(max = 500, message = "补充说明最多 500 字")
    private String ownerNote;
}