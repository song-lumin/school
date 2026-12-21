package com.school.lostfound.controller;

import com.baomidou.mybatisplus.core.metadata.IPage;
import com.school.lostfound.service.AdminService;
import com.school.lostfound.service.ClaimService;
import com.school.lostfound.service.LostLifecycleService;
import com.school.lostfound.service.ReportService;
import com.school.lostfound.service.impl.ReturningLifecycleService;
import com.school.lostfound.vo.DashboardVO;
import com.school.lostfound.vo.ExpireWarningVO;
import com.school.lostfound.vo.Result;
import com.school.lostfound.vo.UserVO;
import lombok.RequiredArgsConstructor;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/admin")
@RequiredArgsConstructor
public class AdminController {

    private final AdminService adminService;
    private final LostLifecycleService lostLifecycleService;
    private final ClaimService claimService;
    private final ReportService reportService;
    private final ReturningLifecycleService returningLifecycleService;

    @GetMapping("/users")
    public Result<IPage<UserVO>> listUsers(@RequestParam(required = false) String keyword,
                                           @RequestParam(required = false) String role,
                                           @RequestParam(required = false) Integer status,
                                           @RequestParam(defaultValue = "1") int page,
                                           @RequestParam(defaultValue = "10") int size) {
        return Result.success(adminService.listUsers(keyword, role, status, page, size));
    }

    @PutMapping("/users/{id}/role")
    public Result<Void> updateUserRole(@PathVariable Long id,
                                       @RequestBody Map<String, String> body) {
        adminService.updateUserRole(id, body.get("role"));
        return Result.success("角色更新成功", null);
    }

    @PutMapping("/users/{id}/status")
    public Result<Void> updateUserStatus(@PathVariable Long id,
                                         @RequestBody Map<String, Integer> body) {
        adminService.updateUserStatus(id, body.get("status"));
        return Result.success("状态更新成功", null);
    }

    @GetMapping("/dashboard")
    public Result<DashboardVO> getDashboard() {
        return Result.success(adminService.getDashboard());
    }

    /** 一键提醒待办：type=CLAIM 提醒物品发布人审认领，type=DISPUTE 提醒点位负责人处理工单 */
    @PostMapping("/remind-pending")
    public Result<Integer> remindPending(@RequestParam String type) {
        int sent = adminService.remindPending(type);
        return Result.success(sent == 0 ? "当前没有待办，无需提醒" : "已提醒 " + sent + " 人", sent);
    }

    /** 物品详情的管理员视图：只催办这一件的发布人 */
    @PostMapping("/items/{itemId}/remind-claims")
    public Result<Integer> remindItemClaims(@PathVariable Long itemId) {
        int sent = adminService.remindItemClaims(itemId);
        return Result.success(sent == 0 ? "该物品没有待审核的申请" : "已提醒发布人审核", sent);
    }

    /** 手动跑一次认领单兜底对账：物品已下架还挂着的申请，一次清干净 */
    @PostMapping("/claims/reconcile")
    public Result<Integer> reconcileClaims() {
        int n = claimService.reconcileClosedItemApplies();
        return Result.success(n == 0 ? "没有需要终止的申请" : "已终止 " + n + " 笔并通知本人", n);
    }

    /** 手动跑一次认领审核 SLA 催办（每小时也自动跑一次）：超 24h 未审的先催点位，之后升级管理员 */
    @PostMapping("/claims/escalate")
    public Result<Integer> escalatePendingReviews() {
        int n = claimService.escalatePendingReviews();
        return Result.success(n == 0 ? "当前没有超时未审的认领" : "已催办 " + n + " 笔待审认领", n);
    }

    /** 手动跑一次举报处置 SLA 催办（每小时也自动跑一次） */
    @PostMapping("/reports/escalate")
    public Result<Integer> escalateUnhandledReports() {
        int n = reportService.escalateUnhandledReports();
        return Result.success(n == 0 ? "当前没有超时未处置的举报" : "已催办 " + n + " 条举报", n);
    }

    /** 手动释放超期未取件（默认 30 天）：演示与补跑用 */
    @PostMapping("/pickups/release-stale")
    public Result<Integer> releaseStalePickups(@RequestParam(defaultValue = "30") int days) {
        int n = claimService.releaseStalePickups(days);
        return Result.success(n == 0 ? "没有超期未取件的申请" : "已释放 " + n + " 笔，物品重新公开", n);
    }

    /** 手动跑一次丢失件巡检：3 天催办 / 30 天归档 / 取走后 7 天归档，返回处理条数 */
    @PostMapping("/lost/sweep")
    public Result<java.util.Map<String, Object>> sweepLost() {
        java.util.Map<String, Object> r = lostLifecycleService.sweep();
        return Result.success("巡检完成", r);
    }

    /** 手动跑一次待归还巡检：14 天催点位 / 30 天自动作废（每天 03:55 也自动跑） */
    @PostMapping("/returning/sweep")
    public Result<java.util.Map<String, Object>> sweepReturning() {
        java.util.Map<String, Object> r = returningLifecycleService.sweep();
        return Result.success("巡检完成", r);
    }

    @GetMapping("/expire-warnings")
    public Result<List<ExpireWarningVO>> getExpireWarnings() {
        return Result.success(adminService.getExpireWarnings());
    }

    @PutMapping("/users/{id}/credit")
    public Result<Void> adjustCredit(@PathVariable Long id,
                                     @RequestBody Map<String, Object> body,
                                     Authentication authentication) {
        Long operatorId = (Long) authentication.getPrincipal();
        Integer newScore = body.get("newScore") == null ? null : Integer.valueOf(body.get("newScore").toString());
        String reason = body.get("reason") == null ? null : body.get("reason").toString();
        adminService.adjustCredit(id, newScore, reason, operatorId);
        return Result.success("积分调整成功", null);
    }

    @GetMapping("/users/{id}/credit-logs")
    public Result<java.util.List<com.school.lostfound.entity.CreditLog>> userCreditLogs(@PathVariable Long id) {
        return Result.success(adminService.userCreditLogs(id));
    }

    @PostMapping("/credits/rollback")
    public Result<Void> rollbackCredit(@RequestBody Map<String, Object> request,
                                       Authentication authentication) {
        Long operatorId = (Long) authentication.getPrincipal();
        adminService.rollbackCredit(request, operatorId);
        return Result.success("积分回滚成功", null);
    }
}
