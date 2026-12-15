package com.school.lostfound.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import lombok.Data;

import java.time.LocalDateTime;
import java.util.List;

@Data
public class FoundItemRequest {
    @NotBlank(message = "物品标题不能为空")
    @Size(max = 200, message = "物品标题最多 200 字")
    private String title;

    @NotBlank(message = "物品类别不能为空")
    @Size(max = 50, message = "物品类别最多 50 字")
    private String category;

    @Size(max = 20000, message = "物品描述最多 20000 字")
    private String description;

    @NotBlank(message = "拾取地点不能为空")
    @Size(max = 255, message = "拾取地点最多 255 字")
    private String foundLocation;

    @NotNull(message = "投放点不能为空")
    private Long dropPointId;

    @NotNull(message = "拾取时间不能为空")
    private LocalDateTime foundTime;

    /** 拾取时间模糊描述（选填，≤60 字），例如「周三傍晚左右」「午休时间」 */
    @Size(max = 60, message = "时间描述最多 60 字")
    private String foundTimeText;

    /** 0=精确时刻 1=只知道日期 2=上午 3=下午 4=傍晚 5=晚上；缺省按 0 处理 */
    private Integer foundTimePrecision;

    private List<String> images;

    @NotBlank(message = "防伪问题不能为空")
    @Size(max = 500, message = "防伪问题最多 500 字")
    private String claimQuestion;

    @Size(max = 5000, message = "参考答案最多 5000 字")
    private String referenceAnswer;

    private Integer perishable;

    /** 1=贵重物品（进储物柜保管） */
    private Integer isValuable;

    /** 储物柜编号（贵重物品填写，≤20 字） */
    @Size(max = 20, message = "储物柜编号最多 20 字")
    private String lockerNo;

    private Long actualFounderId;
}
