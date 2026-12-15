# -*- coding: utf-8 -*-
"""404 不再刷长堆栈：给 GlobalExceptionHandler 加 NoResourceFoundException 处理"""
import io

p = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\exception\GlobalExceptionHandler.java"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

if 'NoResourceFoundException' not in t:
    old_imp = "import org.springframework.web.bind.annotation.RestControllerAdvice;"
    new_imp = old_imp + "\nimport org.springframework.web.servlet.resource.NoResourceFoundException;"
    assert t.count(old_imp) == 1
    t = t.replace(old_imp, new_imp)

    old_tail = "    @ExceptionHandler(Exception.class)"
    new_tail = (
        "    @ExceptionHandler(NoResourceFoundException.class)\n"
        "    @ResponseStatus(HttpStatus.NOT_FOUND)\n"
        "    public Result<?> handleNoResource(NoResourceFoundException e) {\n"
        "        // 接口路径写错时直接给 404，不必打整条堆栈\n"
        "        log.debug(\"资源不存在: {}\", e.getResourcePath());\n"
        "        return Result.error(404, \"接口不存在: \" + e.getResourcePath());\n"
        "    }\n\n"
        "    @ExceptionHandler(Exception.class)"
    )
    assert t.count(old_tail) == 1
    t = t.replace(old_tail, new_tail)

    io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
    print('handler patched')
else:
    print('already patched')
