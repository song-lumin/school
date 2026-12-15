# -*- coding: utf-8 -*-
import io, sys

P = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\controller\DisputeController.java'
s = io.open(P, encoding='utf-8').read()

if 'DisputeCreditApplyRequest' not in s:
    s = s.replace('import com.school.lostfound.dto.DisputeCreateRequest;',
                  'import com.school.lostfound.dto.DisputeCreateRequest;\nimport com.school.lostfound.dto.DisputeCreditApplyRequest;', 1)

old_tail = '''    @PutMapping("/{id}/handle")
    @PreAuthorize("hasRole('SYS_ADMIN')")
    public Result<Void> handle(@PathVariable Long id,
                               @Valid @RequestBody DisputeHandleRequest request,
                               Authentication authentication) {
        Long operatorId = (Long) authentication.getPrincipal();
        disputeService.handle(id, request, operatorId);
        return Result.success("处理完成", null);
    }
}'''
new_tail = '''    @PutMapping("/{id}/handle")
    @PreAuthorize("hasRole('SYS_ADMIN')")
    public Result<Void> handle(@PathVariable Long id,
                               @Valid @RequestBody DisputeHandleRequest request,
                               Authentication authentication) {
        Long operatorId = (Long) authentication.getPrincipal();
        disputeService.handle(id, request, operatorId);
        return Result.success("处理完成", null);
    }

    /**
     * 积分处置：站点已给结论的工单（状态 4）由系统管理员执行积分。
     * action = EXECUTE 按站点结论执行 / ADJUST 按勾选项执行 / REJECT 打回站点重判。
     */
    @PutMapping("/{id}/credit-apply")
    @PreAuthorize("hasRole('SYS_ADMIN')")
    public Result<Void> applyCredit(@PathVariable Long id,
                                    @Valid @RequestBody DisputeCreditApplyRequest request,
                                    Authentication authentication) {
        Long operatorId = (Long) authentication.getPrincipal();
        disputeService.applyCredit(id, request, operatorId);
        return Result.success("积分处置完成", null);
    }
}'''
assert old_tail in s, 'controller 尾部锚点不存在'
s = s.replace(old_tail, new_tail, 1)
assert 'credit-apply' in s
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('controller patched')
