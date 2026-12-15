# -*- coding: utf-8 -*-
"""同一点位负责人跨多个站点只提醒一次"""
import io

p = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\AdminServiceImpl.java"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = """            int sent = 0;
            for (Map.Entry<Long, List<Dispute>> e : byPoint.entrySet()) {
                DropPoint point = dropPointMapper.selectById(e.getKey());
                if (point == null || point.getAdminId() == null) {
                    continue;
                }
                List<Dispute> list = e.getValue();
                messageService.push(point.getAdminId(),
                        "有 " + list.size() + " 条工单等你现场核验",
                        "站点「" + point.getName() + "」有 " + list.size()
                        + " 条待处理工单（"
                        + list.stream().map(d -> "#" + d.getId()).limit(5).collect(Collectors.joining("、"))
                        + "）。请到「点位工作台 · 纠纷核验」回填现场核验并给出结论。",
                        "DISPUTE_REMIND", list.get(0).getItemId(), null);
                sent++;
            }
            return sent;
"""
assert t.count(old) == 1

new = """            // 同一个负责人可能管多个站点，合并成一条，避免一次点提醒收到五六条重复消息
            Map<Long, List<String>> byAdmin = new java.util.LinkedHashMap<>();
            Map<Long, Integer> countByAdmin = new java.util.LinkedHashMap<>();
            Map<Long, Long> firstItemByAdmin = new java.util.LinkedHashMap<>();
            for (Map.Entry<Long, List<Dispute>> e : byPoint.entrySet()) {
                DropPoint point = dropPointMapper.selectById(e.getKey());
                if (point == null || point.getAdminId() == null) {
                    continue;
                }
                List<Dispute> list = e.getValue();
                byAdmin.computeIfAbsent(point.getAdminId(), k -> new java.util.ArrayList<>())
                        .add("站点「" + point.getName() + "」" + list.size() + " 条（"
                                + list.stream().map(d -> "#" + d.getId()).limit(3)
                                .collect(Collectors.joining("、")) + "）");
                countByAdmin.merge(point.getAdminId(), list.size(), Integer::sum);
                firstItemByAdmin.putIfAbsent(point.getAdminId(), list.get(0).getItemId());
            }

            int sent = 0;
            for (Map.Entry<Long, List<String>> e : byAdmin.entrySet()) {
                messageService.push(e.getKey(),
                        "有 " + countByAdmin.get(e.getKey()) + " 条工单等你现场核验",
                        String.join("；", e.getValue())
                        + "。请到「点位工作台 · 纠纷核验」回填现场核验并给出结论。",
                        "DISPUTE_REMIND", firstItemByAdmin.get(e.getKey()), null);
                sent++;
            }
            return sent;
"""
t = t.replace(old, new)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('dispute remind merged per admin')
