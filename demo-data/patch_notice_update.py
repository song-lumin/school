# -*- coding: utf-8 -*-
"""寻物启事后端：新增「修改并重新提交」接口；自行删除归入已下架"""
import io

BASE = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound"

def patch(path, pairs):
    raw = io.open(path, encoding='utf-8', newline='').read()
    crlf = '\r\n' in raw
    t = raw.replace('\r\n', '\n')
    for old, new in pairs:
        assert t.count(old) == 1, (path, old[:60])
        t = t.replace(old, new)
    io.open(path, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
    print('patched', path.split('\\')[-1])

# 1 接口声明
patch(BASE + r"\service\LostNoticeService.java", [
    ("    LostNoticeVO close(Long id, Long currentUserId);",
     "    LostNoticeVO close(Long id, Long currentUserId);\n\n"
     "    /** 发布者修改启事；若原为已下架，修改即重新提交，回到公开列表 */\n"
     "    LostNoticeVO update(Long id, LostNoticeRequest request, Long currentUserId);"),
])

# 2 impl：close 改口径 + 新增 update
patch(BASE + r"\service\impl\LostNoticeServiceImpl.java", [
    ("import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;",
     "import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;\n"
     "import com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper;"),
    ("""        if (notice.getStatus() != 0) {
            throw new BusinessException(409, "启事当前状态不可关闭");
        }

        notice.setStatus(2);
        lostNoticeMapper.updateById(notice);""",
     """        if (notice.getStatus() != 0) {
            throw new BusinessException(409, "这条启事已经不在公开列表里了");
        }

        // 发布者自行删除：统一归入「已下架」，自己仍能在「被下架申诉」里看到并可修改重提
        notice.setStatus(3);
        notice.setTakedownReason("发布者自行删除");
        notice.setTakedownAt(LocalDateTime.now());
        notice.setTakedownBy(currentUserId);
        lostNoticeMapper.updateById(notice);"""),
])

t = io.open(BASE + r"\service\impl\LostNoticeServiceImpl.java", encoding='utf-8', newline='').read()
crlf = '\r\n' in t
tt = t.replace('\r\n', '\n')
anchor = """    @Override
    public void deleteByAdmin(Long id) {"""
assert tt.count(anchor) == 1
new_method = """    @Override
    @Transactional
    public LostNoticeVO update(Long id, LostNoticeRequest request, Long currentUserId) {
        LostNotice notice = getNoticeOrThrow(id);
        if (!notice.getPublisherId().equals(currentUserId)) {
            throw new BusinessException(403, "只有发布者可以修改启事");
        }

        LambdaUpdateWrapper<LostNotice> wrapper = new LambdaUpdateWrapper<LostNotice>()
                .eq(LostNotice::getId, id)
                .set(LostNotice::getTitle, request.getTitle())
                .set(LostNotice::getCategory, request.getCategory())
                .set(LostNotice::getDescription, request.getDescription())
                .set(LostNotice::getLostLocation, request.getLostLocation())
                .set(LostNotice::getLostTime, request.getLostTime())
                .set(LostNotice::getContactInfo, request.getContactInfo())
                // 修改即重新提交：回到进行中，清掉下架与申诉痕迹
                .set(LostNotice::getStatus, 0)
                .set(LostNotice::getTakedownReason, null)
                .set(LostNotice::getTakedownAt, null)
                .set(LostNotice::getTakedownBy, null)
                .set(LostNotice::getAppealStatus, 0)
                .set(LostNotice::getAppealReason, null)
                .set(LostNotice::getAppealAt, null);
        if (request.getImages() != null) {
            wrapper.set(LostNotice::getImages, request.getImages());
        }
        lostNoticeMapper.update(null, wrapper);

        LostNotice fresh = lostNoticeMapper.selectById(id);
        User publisher = userMapper.selectById(currentUserId);
        return LostNoticeVO.fromEntity(fresh, publisher != null ? publisher.getRealName() : null);
    }

"""
tt = tt.replace(anchor, new_method + anchor)
io.open(BASE + r"\service\impl\LostNoticeServiceImpl.java", 'w', encoding='utf-8', newline='').write(
    tt.replace('\n', '\r\n') if crlf else tt)
print('update method added')

# 3 controller
patch(BASE + r"\controller\LostNoticeController.java", [
    ("""    @PutMapping("/{id}/close")""",
     """    @PutMapping("/{id}")
    public Result<LostNoticeVO> updateNotice(@PathVariable Long id,
                                             @Validated @RequestBody LostNoticeRequest request,
                                             Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        return Result.success(lostNoticeService.update(id, request, userId));
    }

    @PutMapping("/{id}/close")"""),
])
