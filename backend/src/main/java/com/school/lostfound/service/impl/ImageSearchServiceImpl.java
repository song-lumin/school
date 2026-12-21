package com.school.lostfound.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.school.lostfound.entity.FoundItem;
import com.school.lostfound.entity.ItemImageFingerprint;
import com.school.lostfound.enums.ItemStatus;
import com.school.lostfound.exception.BusinessException;
import com.school.lostfound.mapper.DropPointMapper;
import com.school.lostfound.mapper.FoundItemMapper;
import com.school.lostfound.mapper.UserMapper;
import com.school.lostfound.service.ImageFingerprintService;
import com.school.lostfound.vo.FoundItemVO;
import com.school.lostfound.vo.ImageSearchResultVO;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.util.Comparator;
import java.util.List;

/**
 * 以图找物：零依赖的 dHash 64 位指纹 + 汉明距离排序。
 *
 * <p>改造要点（第二轮，把「像不像」判准）：</p>
 * <ol>
 *   <li><b>结构校验</b>：纯色图 / 浅底截图 / 大面积同色照片算出来的指纹几乎全 0 或全 1，
 *       它会和任何一件「主体小、背景大」的物品都很像（实测纯白图与雨伞只差 11 位）。
 *       这类图在进入比较前就被拒掉，不再给出「相似 83%」的假结果。</li>
 *   <li><b>距离阈值收紧到 18 位</b>：64 位里差 18 位 ≈ 72% 一致。实测同一张照片差 0 位，
 *       不同物品之间最少 19 位，阈值卡在中间，不跨类命中。</li>
 *   <li><b>模糊判定</b>：最好的一条本身就 ≥12 位、且和第二名贴得很近（差 ≤4 位），
 *       说明是「普遍相似」而不是「真的像」，直接返回空，不硬凑 10 条。</li>
 *   <li>结果里带上真实距离位数，前端显示「距离 N 位 · 相似 NN%」，答辩时可以解释每一分怎么来的。</li>
 * </ol>
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class ImageSearchServiceImpl {

    /** 64 位指纹最多允许差 18 位（约 72% 一致）；实测不同物品之间最少 19 位 */
    private static final int MAX_DISTANCE = 18;
    /** 指纹中 1 的个数：少于 8 或多于 56，说明整张图几乎同色，没有可比较的结构 */
    private static final int MIN_BITS = 8;
    private static final int MAX_BITS = 56;
    /** 第一名本身较远（≥12 位）且与第二名差距 ≤4 位 → 判为「普遍相似」，不给结果 */
    private static final int AMBIGUOUS_MIN_DISTANCE = 12;
    private static final int AMBIGUOUS_GAP = 4;

    private final FoundItemMapper foundItemMapper;
    private final ImageFingerprintService fingerprintService;
    private final UserMapper userMapper;
    private final DropPointMapper dropPointMapper;

    public List<ImageSearchResultVO> searchByImage(MultipartFile image, String category) {
        if (image == null || image.isEmpty() || image.getSize() > 10 * 1024 * 1024) {
            throw new BusinessException(400, "请上传不超过10MB的图片");
        }
        final String queryHash;
        try {
            queryHash = fingerprintService.hash(image);
        } catch (IOException | RuntimeException exception) {
            throw new BusinessException(400, "图片无法识别，请上传有效的 JPG、PNG 或 GIF 图片");
        }
        if (!hasStructure(queryHash)) {
            log.info("以图找物：查询图缺少可比较的结构（hash={}），按无匹配返回", queryHash);
            return List.of();
        }

        LambdaQueryWrapper<FoundItem> query = new LambdaQueryWrapper<>();
        query.eq(FoundItem::getItemStatus, ItemStatus.PUBLIC.getCode());
        if (StringUtils.hasText(category)) query.eq(FoundItem::getCategory, category);
        query.orderByDesc(FoundItem::getPublishedAt).last("LIMIT 200");
        List<FoundItem> candidates = foundItemMapper.selectList(query);

        List<ImageSearchResultVO> ranked = candidates.stream()
                .filter(item -> item.getItemStatus() != null && item.getItemStatus().equals(ItemStatus.PUBLIC.getCode()))
                .filter(item -> !StringUtils.hasText(category) || category.equals(item.getCategory()))
                .map(item -> bestMatch(item, queryHash))
                .filter(result -> result != null && result.getDistance() <= MAX_DISTANCE)
                .sorted(Comparator.comparingInt(ImageSearchResultVO::getDistance))
                .limit(10)
                .toList();

        if (ranked.size() >= 2) {
            int first = ranked.get(0).getDistance();
            int second = ranked.get(1).getDistance();
            if (first >= AMBIGUOUS_MIN_DISTANCE && second - first <= AMBIGUOUS_GAP) {
                log.info("以图找物：结果过于接近（最好 {} 位、其次 {} 位），判为无匹配", first, second);
                return List.of();
            }
        }
        return ranked;
    }

    /**
     * 指纹有没有「结构」：64 位里 0/1 的分布不能太极端。
     * 纯白、纯黑、整块渐变都会落到 0 或 64 附近，这类指纹拿去比什么都像。
     */
    private boolean hasStructure(String hash) {
        if (!StringUtils.hasText(hash)) return false;
        try {
            int bits = Long.bitCount(Long.parseUnsignedLong(hash, 16));
            return bits >= MIN_BITS && bits <= MAX_BITS;
        } catch (NumberFormatException exception) {
            return false;
        }
    }

    private ImageSearchResultVO bestMatch(FoundItem item, String queryHash) {
        List<ItemImageFingerprint> fingerprints = fingerprintService.getFingerprints(item);
        fingerprints = fingerprints.stream()
                .filter(fingerprint -> item.getId().equals(fingerprint.getItemId()))
                .toList();
        if (fingerprints.isEmpty()) return null;
        int distance = fingerprints.stream()
                .filter(fingerprint -> hasStructure(fingerprint.getHashValue()))
                .map(ItemImageFingerprint::getHashValue)
                .mapToInt(hash -> DifferenceHash.distance(queryHash, hash))
                .min().orElse(64);
        if (distance >= 64) return null;
        int similarity = Math.max(0, Math.round((64 - distance) * 100f / 64));
        return new ImageSearchResultVO(toVO(item), similarity, distance);
    }

    private FoundItemVO toVO(FoundItem item) {
        var founder = item.getFounderId() == null ? null : userMapper.selectById(item.getFounderId());
        var point = item.getDropPointId() == null ? null : dropPointMapper.selectById(item.getDropPointId());
        String founderName = founder == null ? null : founder.getRealName();
        String pointName = point == null ? null : point.getName();
        return FoundItemVO.fromEntity(item, founderName, pointName, false);
    }
}