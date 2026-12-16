package com.school.lostfound.controller;

import com.school.lostfound.dto.CheckRequest;
import com.school.lostfound.dto.DropPointRequest;
import com.school.lostfound.dto.ItemIntakeRequest;
import com.school.lostfound.dto.ItemQuestionRequest;
import com.school.lostfound.dto.SiteLiabilityRequest;
import com.school.lostfound.entity.FoundItem;
import com.school.lostfound.service.DropPointService;
import com.school.lostfound.vo.ClaimApplyVO;
import com.school.lostfound.vo.InventoryItemVO;
import com.school.lostfound.vo.LostItemVO;
import com.school.lostfound.vo.SiteLiabilityVO;
import com.school.lostfound.vo.DropPointVO;
import com.school.lostfound.vo.Result;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/drop-points")
@RequiredArgsConstructor
public class DropPointController {

    private final DropPointService dropPointService;

    @GetMapping
    public Result<List<DropPointVO>> list() {
        return Result.success(dropPointService.listAll());
    }

    @GetMapping("/{id}")
    public Result<DropPointVO> getById(@PathVariable Long id) {
        return Result.success(dropPointService.getById(id));
    }

    @PostMapping
    @PreAuthorize("hasRole('SYS_ADMIN')")
    public Result<DropPointVO> create(@Valid @RequestBody DropPointRequest request) {
        return Result.success(dropPointService.create(request));
    }

    @PutMapping("/{id}")
    @PreAuthorize("hasRole('SYS_ADMIN')")
    public Result<DropPointVO> update(@PathVariable Long id,
                                      @Valid @RequestBody DropPointRequest request) {
        return Result.success(dropPointService.update(id, request));
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasRole('SYS_ADMIN')")
    public Result<Void> delete(@PathVariable Long id) {
        dropPointService.delete(id);
        return Result.success("删除成功", null);
    }

    @GetMapping("/{id}/items")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<List<FoundItem>> getPendingItems(@PathVariable Long id, Authentication authentication) {
        return Result.success(dropPointService.getPendingItems(id, (Long) authentication.getPrincipal()));
    }

    @GetMapping("/{id}/pending-pickups")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<List<ClaimApplyVO>> getPendingPickups(@PathVariable Long id, Authentication authentication) {
        return Result.success(dropPointService.getPendingPickups(id, (Long) authentication.getPrincipal()));
    }

    @PutMapping("/{id}/check")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<Void> checkItem(@PathVariable Long id,
                                  @Valid @RequestBody CheckRequest request,
                                  Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        dropPointService.checkItem(id, request, userId);
        return Result.success("巡检完成，已发放积分", null);
    }

    @PutMapping("/{id}/items/{itemId}/intake")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<Void> intakeItem(@PathVariable Long id,
                                   @PathVariable Long itemId,
                                   @Valid @RequestBody ItemIntakeRequest request,
                                   Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        dropPointService.intakeItem(id, itemId, request, userId);
        return Result.success("已入库公开，失主现在能看到这件招领了", null);
    }

    /** 改题：在站公开的招领重新拟定防伪问题与答案（点位负责人或系统管理员） */
    @PutMapping("/{id}/items/{itemId}/question")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<Void> updateQuestion(@PathVariable Long id,
                                       @PathVariable Long itemId,
                                       @Valid @RequestBody ItemQuestionRequest request,
                                       Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        dropPointService.updateQuestion(id, itemId, request, userId);
        return Result.success("防伪问题已更新，之后提交的认领按新题核对", null);
    }

    @PutMapping("/{id}/items/{itemId}/return-in")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<String> returnIn(@PathVariable Long id,
                                   @PathVariable Long itemId,
                                   Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        String outcome = dropPointService.returnIn(id, itemId, userId);
        if ("VOIDED".equals(outcome)) {
            return Result.success("已确认收回：该件已定责为「物品损坏」，已作废归档，不再重新公开", outcome);
        }
        return Result.success("已确认归还入库，物品重新公开待认领", outcome);
    }

    @PutMapping("/{id}/items/{itemId}/lost-recovered")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<String> lostRecovered(@PathVariable Long id,
                                        @PathVariable Long itemId,
                                        Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        String outcome = dropPointService.lostRecovered(id, itemId, userId);
        return Result.success("已标记为已找回：物品不再重新公开，实物请线下联系站点取回", outcome);
    }

    @PutMapping("/{id}/items/{itemId}/lost-confirm")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<String> lostConfirmed(@PathVariable Long id,
                                        @PathVariable Long itemId,
                                        Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        String outcome = dropPointService.lostConfirmed(id, itemId, userId);
        return Result.success("已确认丢失：物品归档结束，这一单到此终止", outcome);
    }

    /** 失主已取走：找回之后的最后一步，物品仍留在丢失清单，满 7 天自动归档 */
    @PutMapping("/lost/{itemId}/taken")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<String> lostTaken(@PathVariable Long itemId, Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        String outcome = dropPointService.lostTaken(itemId, userId);
        return Result.success("已登记失主取走：奖励按件只结算一次", outcome);
    }

    @GetMapping("/lost/list")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<List<LostItemVO>> lostItems(@RequestParam(required = false) String state,
                                              Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        return Result.success(dropPointService.listLostItems(state, userId));
    }

    /** 认定「站点保管不当」：只生成线下赔偿 / 督办记录，不进学生诚信分 */
    @PostMapping("/lost/{itemId}/liability")
    @PreAuthorize("hasRole('SYS_ADMIN')")
    public Result<SiteLiabilityVO> flagSiteCustody(@PathVariable Long itemId,
                                                   @RequestBody(required = false) SiteLiabilityRequest request,
                                                   Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        String description = request == null ? null : request.getDescription();
        return Result.success("已生成站点督办，点位负责人已收到通知",
                dropPointService.flagSiteCustody(itemId, description, userId));
    }

    @GetMapping("/site-liabilities")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<List<SiteLiabilityVO>> siteLiabilities(@RequestParam(required = false) Integer status,
                                                         Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        return Result.success(dropPointService.listSiteLiabilities(status, userId));
    }

    @PutMapping("/site-liabilities/{id}/resolve")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<Void> resolveSiteLiability(@PathVariable Long id,
                                             @RequestBody(required = false) SiteLiabilityRequest request,
                                             Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        dropPointService.resolveSiteLiability(id, request == null ? null : request.getDescription(), userId);
        return Result.success("督办已标记为处置完成", null);
    }

    @GetMapping("/{id}/inventory")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<List<InventoryItemVO>> getInventory(@PathVariable Long id, Authentication authentication) {
        return Result.success(dropPointService.getInventory(id, (Long) authentication.getPrincipal()));
    }
}