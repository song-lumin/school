# -*- coding: utf-8 -*-
import io

P = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DisputeServiceImpl.java'
s = io.open(P, encoding='utf-8').read()


def rep(old, new, msg):
    global s
    assert old in s, 'anchor missing: ' + msg
    s = s.replace(old, new, 1)
    print('OK ' + msg)


# 1) applyCredit：其他纠纷的 EXECUTE 按处置单勾选项执行，避免「看到的建议」与「实际回滚」不一致
rep('''        String actualItems;
        if ("ADJUST".equals(action)) {''',
    '''        String actualItems;
        // 其他纠纷的旧自动分支只回滚认领方与转发方，与处置单展示的四项不一致，
        // 因此该类型的 EXECUTE 也按处置单的建议项执行（等价于逐条调整），保证「看到什么就执行什么」
        boolean manualPath = "ADJUST".equals(action)
                || (TYPE_OTHER.equals(dispute.getDisputeType()) && outcomeOfVerdict(dispute.getSiteVerdict()) == null);
        if (manualPath) {''',
    'applyCredit manual path')

rep('''            handleReq.setOutcome(outcomeOfVerdict(dispute.getSiteVerdict()));
            handleReq.setRollbackItems(null);
            handleReq.setItemDispose(null);''',
    '''            handleReq.setOutcome(outcomeOfVerdict(dispute.getSiteVerdict()));
            handleReq.setRollbackItems(null);
            handleReq.setItemDispose(null);''',
    'noop placement check')

# 2) 处置单里补上「附加处罚」：站点看到的结论要能把扣分一并说清
rep('''                                + "。应回滚项：" + (suggest == null || suggest.isBlank() ? "无" : suggest)
                                + "。现场情况：" + dispute.getPointCheckNote()''',
    '''                                + "。应回滚项：" + (suggest == null || suggest.isBlank() ? "无" : suggest)
                                + punishTextOf(verdict)
                                + "。现场情况：" + dispute.getPointCheckNote()''',
    'punish in order message')

# 3) 新增 punishTextOf
rep('''    private boolean needReviewOf(String verdict) {''',
    '''    /** 结论附带的固定处罚（不体现在回滚项里，但处置单必须写清，免得系统执行后与站点预期不符） */
    private String punishTextOf(String verdict) {
        if (verdict == null) {
            return "";
        }
        return switch (verdict) {
            case VERDICT_FALSE_CLAIM_TRUE -> "；另按规则扣认领人 5 分、计 1 次误领";
            case VERDICT_DAMAGE_PUBLISHER -> "；另按规则扣发布人 2 分";
            case VERDICT_NF_NOT_DELIVERED -> "；另按规则扣发布人 2 分";
            default -> "";
        };
    }

    private boolean needReviewOf(String verdict) {''',
    'punishTextOf')

io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('backend extra rules patched')
