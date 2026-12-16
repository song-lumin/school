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

    /** 失主已取走：找回之后的最后一步，登记时间与经办人，奖励按件只结算一次 */
    String lostTaken(Long itemId, Long operatorId);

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
}
