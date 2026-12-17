package com.school.lostfound.vo;

import lombok.AllArgsConstructor;
import lombok.Data;

@Data
@AllArgsConstructor
public class ImageSearchResultVO {
    private FoundItemVO item;
    /** 相似度百分比（由距离换算，仅供展示） */
    private int similarity;
    /** 64 位 dHash 的汉明距离：真正用来判断「像不像」的指标，越小越像 */
    private int distance;
}