package com.school.lostfound.controller;

import com.school.lostfound.dto.LostRecordUpdateRequest;
import com.school.lostfound.dto.LostSelfRequest;
import com.school.lostfound.service.LostRecordService;
import com.school.lostfound.vo.LostRecordVO;
import com.school.lostfound.vo.Result;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

/**
 * 丢失档案：判丢时自动开档，这里提供查看、补录失主与联系方式、按档案再次通知失主。
 * 可见范围与点位工作台一致：系统管理员看全校，点位负责人只看自己站点。
 */
@RestController
@RequestMapping("/api/lost-records")
@RequiredArgsConstructor
public class LostRecordController {

    private final LostRecordService lostRecordService;

    @GetMapping("/{itemId}")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<LostRecordVO> archive(@PathVariable Long itemId, Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        return Result.success(lostRecordService.getArchive(itemId, userId));
    }

    @PutMapping("/{itemId}")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<LostRecordVO> update(@PathVariable Long itemId,
                                       @Valid @RequestBody LostRecordUpdateRequest request,
                                       Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        return Result.success("档案已更新", lostRecordService.updateArchive(itemId, request, userId));
    }

    @PostMapping("/{itemId}/notify")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<LostRecordVO> notifyOwner(@PathVariable Long itemId, Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        return Result.success("已按档案通知失主", lostRecordService.notifyOwner(itemId, userId));
    }

    /** 失主候选搜索：补录档案时按用户名 / 姓名找人 */
    @GetMapping("/owners")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<List<Map<String, Object>>> searchOwners(@RequestParam(required = false) String keyword,
                                                          Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        return Result.success(lostRecordService.searchOwners(keyword, userId));
    }

    /** 我的丢失：我作为失主的全部档案（判丢即留存，结案也还在） */
    @GetMapping("/mine")
    public Result<List<LostRecordVO>> mine(Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        return Result.success(lostRecordService.myLost(userId));
    }

    /** 失主自己补录丢失经过（只有本人名下的档案可写） */
    @PutMapping("/{itemId}/self")
    public Result<LostRecordVO> updateSelf(@PathVariable Long itemId,
                                           @Valid @RequestBody LostSelfRequest request,
                                           Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        return Result.success("已记下你补的丢失经过", lostRecordService.updateSelf(itemId, request, userId));
    }
}