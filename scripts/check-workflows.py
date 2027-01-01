#!/usr/bin/env python3
"""检查本仓的行式 YAML，非通用 YAML 解析器。

顶层只允许一次 contents: read。仅 security.yml 的 notify 可写 issues。
禁止 pull_request_target。外部 Action 固定提交 SHA，Docker 固定镜像摘要。
用法: check-workflows.py [workflows 目录]
"""
import pathlib
import re
import sys

FIELD = re.compile(r"""(?:-\s+)?(['"]?)([\w.-]+)\1\s*:\s*(.*)""")
SHA = re.compile(r"[\w.-]+/[\w.-]+(?:/[\w.-]+)*@[0-9a-f]{40}")
DIGEST = re.compile(r"(?i:docker)://[^@\s]+@sha256:[0-9a-f]{64}")


def unquote(value):
    if len(value) >= 2 and value[0] in "'\"" and value[0] == value[-1]:
        return value[1:-1]
    return value


def permissions(value, lines, start, indent):
    """支持缩进块和简单的单行映射，拒绝别名、重复项和不明确的写法。"""
    if value:
        if not (value.startswith("{") and value.endswith("}")):
            raise ValueError("permissions 必须逐项声明")
        body = value[1:-1].strip()
        entries = body.split(",") if body else []
        if body.endswith(","):  # YAML 行内映射允许一个尾逗号
            entries.pop()
    else:
        entries = []
        for line in lines[start:]:
            if not line:
                continue
            if len(line) - len(line.lstrip()) <= indent:
                break
            entries.append(line)
        if not entries:
            raise ValueError("permissions 不能为空块")

    scopes = {}
    for entry in entries:
        field = FIELD.fullmatch(entry.strip())
        if entry.lstrip().startswith("-") or not field or field[2] in scopes:
            raise ValueError("permissions 格式错误或权限重复")
        scopes[field[2]] = unquote(field[3])
    return scopes


def check(path):
    source = path.read_text(encoding="utf-8-sig")
    lines = [re.sub(r"(^|\s+)#.*$", "", line).rstrip() for line in source.splitlines()]
    parents = []
    seen = set()
    scalar = None
    for number, line in enumerate(lines, 1):
        if not line:
            continue
        indent = len(line) - len(line.lstrip())
        if scalar is not None and indent > scalar:
            continue  # run: | 等多行文本不是 YAML 字段
        scalar = None
        while parents and parents[-1][0] >= indent:
            parents.pop()
        context = tuple(key for _, key in parents)
        where = f"{path}:{number}"
        if re.search(r"\bpull_request_target\b", line):
            yield f"{where} 禁止使用 pull_request_target"
        if re.search(r"""[{,]\s*['"]?(permissions|uses)['"]?\s*:""", line):
            yield f"{where} permissions 和 uses 必须独立成行"
        field = FIELD.fullmatch(line.lstrip())
        if not field:
            continue
        key, value = field[2], field[3]
        if not value:
            parents.append((indent, key))
        elif value.startswith(("|", ">")):
            scalar = indent

        if key == "uses":
            ref = unquote(value)
            if ref.lower().startswith("docker://"):
                if not DIGEST.fullmatch(ref):
                    yield f"{where} Docker uses 必须固定到 @sha256: 和 64 位十六进制摘要"
            elif not (ref.startswith("./") or SHA.fullmatch(ref)):
                yield f"{where} uses 未钉 40 位 SHA"

        if key != "permissions":
            continue
        if context in seen:
            yield f"{where} 重复的 permissions"
        seen.add(context)
        try:
            scopes = permissions(value, lines, number, indent)
        except ValueError as exc:
            yield f"{where} {exc}"
            continue
        if not context:
            if scopes != {"contents": "read"}:
                yield f"{where} 顶层 permissions 只能是 contents: read"
        elif len(context) == 2 and context[0] == "jobs":
            notify = path.name == "security.yml" and context[1] == "notify"
            for scope, mode in scopes.items():
                if mode in ("read", "none"):
                    continue
                if notify and scope == "issues" and mode == "write":
                    continue
                yield f"{where} job {context[1]} 不允许此权限: {scope}"
        else:
            yield f"{where} permissions 只能在顶层或 job 级声明"
    if () not in seen:
        yield f"{path}: 缺少顶层 permissions: contents: read"


if __name__ == "__main__":
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".github/workflows")
    files = sorted([*root.glob("*.yml"), *root.glob("*.yaml")])
    if not files:
        sys.exit(f"{root}: 没有 workflow 文件")
    errors = [error for path in files for error in check(path)]
    if errors:
        sys.exit("\n".join(errors))
    print(f"check-workflows: {len(files)} 个 workflow 通过")
