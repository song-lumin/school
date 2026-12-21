package com.school.lostfound.dto;

import jakarta.validation.constraints.Size;
import lombok.Data;

import java.time.LocalDateTime;

/**
 * 失主自己补录的丢失经过，只能写进自己名下的那份档案。
 * 站点补录失主、联系方式仍然走 {@link LostRecordUpdateRequest}。
 */
@Data
public class LostSelfRequest {

    /** 自己记得的丢失时间（可空：不记得就留空） */
    private LocalDateTime selfLostAt;

    @Size(max = 255, message = "丢失地点最多 255 字")
    private String selfLostPlace;

    @Size(max = 1000, message = "丢失经过最多 1000 字")
    private String selfLostDesc;
}