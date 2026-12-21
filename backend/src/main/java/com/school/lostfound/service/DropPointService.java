package com.school.lostfound.service;

import com.school.lostfound.dto.CheckRequest;
import com.school.lostfound.dto.DropPointRequest;
import com.school.lostfound.entity.FoundItem;
import com.school.lostfound.vo.ClaimApplyVO;
import com.school.lostfound.vo.DropPointVO;
import com.school.lostfound.vo.InventoryItemVO;
import com.school.lostfound.vo.LostItemVO;
import com.school.lostfound.vo.SiteLiabilityVO;

import java.util.List;

public interface DropPointService {
    List<DropPointVO> listAll();

    DropPointVO getById(Long id);

    DropPointVO create(DropPointRequest request);

    DropPointVO update(Long id, DropPointRequest request);

    void delete(Long id);

    List<FoundItem> getPendingItems(Long dropPointId, Long operatorId);

    List<ClaimApplyVO> getPendingPickups(Long dropPointId, Long operatorId);

    void checkItem(Long dropPointId, CheckRequest request, Long operatorId);

    /** 误领/冒领物品归还入库：待归还(7) → 公开待认领(1)；已定责为「物品损坏」的一律作废(0)，返回 "VOIDED" */
    String returnIn(Long dropPointId, Long itemId, Long operatorId);

    /** 丢失待查物品找回：只把丢失管理标成「已找回」，物品不重新公开、不重开认领，实物线下自取 */
    String lostRecovered(Long dropPointId, Long itemId, Long operatorId);

    /** 丢失待查物品确认丢失：丢失(8) → 归档(4)，这一单在此彻底结束 */
    String lostConfirmed(Long dropPointId, Long itemId, Long operatorId);

    /** 失主已取走：找回之后的最后一步，登记取走人、交付说明与经办人，奖励按件只结算一次 */
    String lostTaken(Long itemId, Long operatorId, com.school.lostfound.dto.LostTakenRequest request);

    /** 丢失管理清单：state = all / pending(未找回) / recovered(已找回) / closed(已确认丢失归档) */
    List<LostItemVO> listLostItems(String state, Long operatorId);

    /** 认定「站点保管不当」：生成线下赔偿 / 督办记录并通知站点负责人，不计学生诚信分 */
    SiteLiabilityVO flagSiteCustody(Long itemId, String description, Long operatorId);

    /** 站点保管督办清单：系统管理员看全校，点位管理员看自己名下 */
    List<SiteLiabilityVO> listSiteLiabilities(Integer status, Long operatorId);

    /** 督办处置完成：站点说明保管经过、完成赔偿或整改 */
    void resolveSiteLiability(Long id, String note, Long operatorId);

    List<InventoryItemVO> getInventory(Long dropPointId, Long operatorId);

    /**
     * 入库核验：待入库(6) → 公开(1)。
     * 补齐分类、防伪问题与答案、贵重与柜号、实际拾获者，同时给拾获者结算「发布 1 分」。
     */
    void intakeItem(Long dropPointId, Long itemId, com.school.lostfound.dto.ItemIntakeRequest request, Long operatorId);

    /**
     * 改题：公开待认领(1) 的物品重新拟定防伪问题与答案。
     * 还挂着待审申请时不允许改 —— 申请人答的是旧题，改完等于偷偷换了考题。
     */
    void updateQuestion(Long dropPointId, Long itemId, com.school.lostfound.dto.ItemQuestionRequest request, Long operatorId);

    /**
     * 无参考答案的物品清单：状态 6 待入库 / 1 公开待认领，且 claim_question 或 reference_answer 为空。
     * 给点位一个「批量补题」入口，否则老物品只能靠规则估分，AI 判读永远用不上。
     */
    List<InventoryItemVO> listItemsWithoutAnswer(Long dropPointId, Long operatorId);

    /**
     * 批量补题：一次提交多条 {itemId, question, answer}，跳过不合法的行并返回成功条数与失败明细。
     * 只允许状态 6 / 1 且没有待审申请的物品，避免改到正在被答题的那一道。
     */
    java.util.Map<String, Object> batchUpdateQuestions(Long dropPointId,
                                                      com.school.lostfound.dto.BatchQuestionRequest request,
                                                      Long operatorId);

    /**
     * 点位移交：把源站点在库（6 待入库 / 1 公开 / 7 待归还）的物品整体移交给目标站点，
     * 连同未入库物品的送交记录一起转，并通知拾获者、目标站点负责人。源站点一件不留。
     */
    java.util.Map<String, Object> transferItems(Long fromPointId, Long toPointId, String reason, Long operatorId);
}
