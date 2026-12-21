package com.school.lostfound.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import lombok.Data;

/**
 * 点位入库核验：管理员拿到实物后补的几项。
 * 出「防伪问题 + 参考答案」是这一环的核心职责 —— 只有看着实物的人才出得好的题。
 */
@Data
public class ItemIntakeRequest {

    /** 分类（可空，空则沿用发布时填的或「其他」） */
    @Size(max = 50, message = "物品类别最多 50 字")
    private String category;

    @NotBlank(message = "请填写防伪问题，否则失主无法证明物品是自己的")
    @Size(max = 500, message = "防伪问题最多 500 字")
    private String claimQuestion;

    @NotBlank(message = "请填写参考答案，审核认领时要对照")
    @Size(max = 5000, message = "参考答案最多 5000 字")
    private String referenceAnswer;

    /** 1=贵重物品（实物进储物柜，认领通过后发取件码） */
    private Integer isValuable;

    @Size(max = 20, message = "储物柜编号最多 20 字")
    private String lockerNo;

    /** 实际拾获者（同行的人代发时填），空则沿用发布人 */
    private Long actualFounderId;

    private Integer perishable;
}