package com.school.lostfound.service;

import com.baomidou.mybatisplus.core.metadata.IPage;
import com.school.lostfound.dto.ReportCreateRequest;
import com.school.lostfound.dto.ReportHandleRequest;
import com.school.lostfound.vo.ReportVO;

public interface ReportService {

    ReportVO create(ReportCreateRequest request, Long reporterId);

    IPage<ReportVO> list(Integer status, String reportType, int page, int size);

    void handle(Long id, ReportHandleRequest request, Long operatorId);

    IPage<ReportVO> listMy(Long reporterId, int page, int size);

    /**
     * 举报处置时限催办：待处理满 24 小时提醒系统管理员，单条最多 3 次。返回本次催办条数。
     */
    int escalateUnhandledReports();
}
