package com.school.lostfound.service;

import com.school.lostfound.dto.LostRecordUpdateRequest;
import com.school.lostfound.entity.FoundItem;
import com.school.lostfound.vo.LostRecordVO;

import java.util.List;
import java.util.Map;

/**
 * 丢失档案：一件丢件一条记录，回答「什么时候丢的、谁判的、失主是谁、怎么联系、
 * 通知过几次、谁取走的」。判丢时自动开档，找回 / 取走 / 归档 / 结论被驳回时回写。
 */
public interface LostRecordService {

    /** 开档（幂等）：判为丢失时调用。owner 会自动从被终止的认领申请里推断 */
    void open(FoundItem item, String source, Long operatorId, String reason);

    /** 标记找回：实物回到站点，档案记一笔，等失主来取 */
    void onRecovered(Long itemId, Long operatorId);

    /** 失主取走：记取走人、交付说明，并结案 */
    void onTaken(Long itemId, Long operatorId, Long takerUserId, String takerName, String handoverNote);

    /** 结案：ARCHIVED（确认找不回）/ TAKEN（已取走）/ VOIDED（结论被驳回） */
    void onClosed(Long itemId, Long operatorId, String closeType, String note);

    /** 档案详情（含认领尝试与处置轨迹） */
    LostRecordVO getArchive(Long itemId, Long operatorId);

    /** 补录失主 / 联系方式 / 说明 */
    LostRecordVO updateArchive(Long itemId, LostRecordUpdateRequest request, Long operatorId);

    /** 按档案给失主发一条平台通知，返回最新档案 */
    LostRecordVO notifyOwner(Long itemId, Long operatorId);

    /** 失主候选搜索（按用户名 / 姓名），供档案补录选择 */
    List<Map<String, Object>> searchOwners(String keyword, Long operatorId);

    /** 失主自己补录丢失经过（只有本人名下的档案可写），写完通知站点 */
    LostRecordVO updateSelf(Long itemId, com.school.lostfound.dto.LostSelfRequest request, Long userId);

    /** 我的丢失：我作为失主的全部档案（判丢即留存，归档也还在） */
    List<LostRecordVO> myLost(Long userId);
}