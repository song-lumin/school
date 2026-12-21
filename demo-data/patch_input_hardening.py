# -*- coding: utf-8 -*-
"""异常输入加固：字段长度校验、日期宽松解析、DB 越界转 400、分页封顶"""
import io
import sys

ROOT = r"D:\codex\codex-data\schoollose"


def patch(rel, pairs):
    p = ROOT + "\\" + rel
    raw = io.open(p, "r", encoding="utf-8", newline="").read()
    crlf = "\r\n" in raw
    text = raw.replace("\r\n", "\n")
    for tag, old, new in pairs:
        if text.count(old) != 1:
            print("FAIL %s / %s count=%d" % (rel, tag, text.count(old)))
            sys.exit(1)
        text = text.replace(old, new)
        print("OK %s / %s" % (rel, tag))
    io.open(p, "w", encoding="utf-8", newline="").write(
        text.replace("\n", "\r\n") if crlf else text)


# ---------- 1. 全局异常：请求体格式错 / 入库超长 都转 400 ----------
patch(r"backend\src\main\java\com\school\lostfound\exception\GlobalExceptionHandler.java", [
    ("import", "import org.springframework.http.HttpStatus;",
     "import org.springframework.dao.DataIntegrityViolationException;\nimport org.springframework.http.HttpStatus;\nimport org.springframework.http.converter.HttpMessageNotReadableException;"),
    ("handlers",
     "    @ExceptionHandler(NoResourceFoundException.class)",
     """    /** 请求体格式不对（最常见是日期写成 2026-12-01 10:00:00）：给 400，别把解析异常抛成 500 */
    @ExceptionHandler(HttpMessageNotReadableException.class)
    @ResponseStatus(HttpStatus.BAD_REQUEST)
    public Result<?> handleUnreadable(HttpMessageNotReadableException e) {
        log.warn("请求体解析失败: {}", e.getMessage());
        return Result.badRequest("请求内容格式不正确，请检查日期和数字格式");
    }

    /** 长度越界（比如标题超过 200 字）：数据库会抛 DataIntegrityViolation，这里转成人话 */
    @ExceptionHandler(DataIntegrityViolationException.class)
    @ResponseStatus(HttpStatus.BAD_REQUEST)
    public Result<?> handleDataIntegrity(DataIntegrityViolationException e) {
        log.warn("数据越界: {}", e.getMostSpecificCause().getMessage());
        return Result.badRequest("提交的内容超出长度限制，请精简后再试");
    }

    @ExceptionHandler(NoResourceFoundException.class)"""),
])

# ---------- 2. DTO 长度校验（与库字段上限对齐） ----------
patch(r"backend\src\main\java\com\school\lostfound\dto\FoundItemRequest.java", [
    ("title",
     '    @NotBlank(message = "物品标题不能为空")\n    private String title;',
     '    @NotBlank(message = "物品标题不能为空")\n    @Size(max = 200, message = "物品标题最多 200 字")\n    private String title;'),
    ("category",
     '    @NotBlank(message = "物品类别不能为空")\n    private String category;',
     '    @NotBlank(message = "物品类别不能为空")\n    @Size(max = 50, message = "物品类别最多 50 字")\n    private String category;'),
    ("description",
     "    private String description;",
     '    @Size(max = 20000, message = "物品描述最多 20000 字")\n    private String description;'),
    ("foundLocation",
     '    @NotBlank(message = "拾取地点不能为空")\n    private String foundLocation;',
     '    @NotBlank(message = "拾取地点不能为空")\n    @Size(max = 255, message = "拾取地点最多 255 字")\n    private String foundLocation;'),
    ("claimQuestion",
     '    @NotBlank(message = "防伪问题不能为空")\n    private String claimQuestion;',
     '    @NotBlank(message = "防伪问题不能为空")\n    @Size(max = 500, message = "防伪问题最多 500 字")\n    private String claimQuestion;'),
    ("referenceAnswer",
     "    private String referenceAnswer;",
     '    @Size(max = 5000, message = "参考答案最多 5000 字")\n    private String referenceAnswer;'),
])

patch(r"backend\src\main\java\com\school\lostfound\dto\ClaimApplyRequest.java", [
    ("import", "import jakarta.validation.constraints.NotNull;",
     "import jakarta.validation.constraints.NotNull;\nimport jakarta.validation.constraints.Size;"),
    ("answer",
     '    @NotBlank(message = "问题答案不能为空")\n    private String answer;',
     '    @NotBlank(message = "问题答案不能为空")\n    @Size(max = 500, message = "答案最多 500 字，写关键特征就行")\n    private String answer;'),
])

# ---------- 3. 分页封顶 ----------
patch(r"backend\src\main\java\com\school\lostfound\config\MybatisPlusConfig.java", [
    ("limit",
     "        interceptor.addInnerInterceptor(new PaginationInnerInterceptor(DbType.MYSQL));",
     """        PaginationInnerInterceptor pagination = new PaginationInnerInterceptor(DbType.MYSQL);
        // 单页封顶 100 条：前端传 size=100000 也不会把整库拉走
        pagination.setMaxLimit(100L);
        pagination.setOverflow(false);
        interceptor.addInnerInterceptor(pagination);"""),
])

# ---------- 4. 日期宽松解析 ----------
jackson = r"""package com.school.lostfound.config;

import com.fasterxml.jackson.databind.module.SimpleModule;
import com.fasterxml.jackson.datatype.jsr310.deser.LocalDateTimeDeserializer;
import org.springframework.boot.autoconfigure.jackson.Jackson2ObjectMapperBuilderCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.time.format.DateTimeFormatterBuilder;
import java.time.temporal.ChronoField;

@Configuration
public class JacksonConfig {

    /**
     * 同时接受 2026-12-01T10:00:00 / 2026-12-01 10:00:00 / 2026-12-01 三种写法。
     * 之前只认带 T 的 ISO 格式，前端或 Postman 换个空格就直接 500。
     */
    private static final DateTimeFormatter LENIENT = new DateTimeFormatterBuilder()
            .appendPattern("yyyy-MM-dd")
            .optionalStart().appendLiteral('T').optionalEnd()
            .optionalStart().appendLiteral(' ').optionalEnd()
            .optionalStart().appendPattern("HH:mm").optionalEnd()
            .optionalStart().appendPattern(":ss").optionalEnd()
            .parseDefaulting(ChronoField.HOUR_OF_DAY, 0)
            .parseDefaulting(ChronoField.MINUTE_OF_HOUR, 0)
            .parseDefaulting(ChronoField.SECOND_OF_MINUTE, 0)
            .toFormatter();

    @Bean
    public Jackson2ObjectMapperBuilderCustomizer lenientLocalDateTime() {
        return builder -> {
            SimpleModule module = new SimpleModule();
            module.addDeserializer(LocalDateTime.class, new LocalDateTimeDeserializer(LENIENT));
            builder.modulesToInstall(module);
        };
    }
}
"""
io.open(ROOT + r"\backend\src\main\java\com\school\lostfound\config\JacksonConfig.java",
        "w", encoding="utf-8", newline="").write(jackson)
print("OK new JacksonConfig.java")
print("DONE")
