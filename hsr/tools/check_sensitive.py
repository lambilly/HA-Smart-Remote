# -*- coding: utf-8 -*-
"""提交前脱密检查：扫描内网地址、凭据、设备序列号、本地路径等可识别信息。

用法（在仓库根目录执行，覆盖 hsr/ 与 hmp-lb01/ 两版）：
    python hsr/tools/check_sensitive.py            # 只跑检查
    python hsr/tools/check_sensitive.py --strict   # 有 HIGH 命中即返回非零退出码
    python hsr/tools/check_sensitive.py --all      # 同时检查默认忽略的目录

默认跳过：.git / .workbuddy / backups / deploy / fonts / sounds
以及 ha/ENTITIES.local.md（本地私密映射表）。
"""
import argparse
import fnmatch
import os
import re

# 本脚本位于 hsr/tools/，向上三级即仓库根目录，可一次扫描两代固件
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SKIP_DIRS = {".git", ".workbuddy", "backups", "deploy", "fonts", "sounds",
             "__pycache__", ".esphome", ".pio", "node_modules"}
SKIP_FILES = {"ENTITIES.local.md", "check_sensitive.py"}
TEXT_EXT = {".yaml", ".yml", ".md", ".json", ".py", ".h", ".c", ".cpp",
            ".html", ".txt", ".example", ".gitignore"}

# (级别, 名称, 正则, 说明)
RULES = [
    ("HIGH", "内网 IP",
     re.compile(r"(?<![\d.])(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}(?![\d.])"),
     "内网地址会暴露网关/服务器拓扑，改成占位符或环境变量"),
    ("HIGH", "公网 IP",
     re.compile(r"(?<![\d.])(?!(?:127|0|255)\.)(?:\d{1,3}\.){3}\d{1,3}(?![\d.])"),
     "确认是否为真实公网地址"),
    ("HIGH", "硬编码密码",
     re.compile(r"(?:password|passwd|api_key|apikey|token|secret)\s*[:=]\s*[\"'](?![\"'])[^\"']{6,}[\"']", re.I),
     "凭据必须走 !secret 或环境变量"),
    ("HIGH", "HA Token 文件",
     re.compile(r"ha_token\.txt|access_token'\s*:\s*'ey", re.I),
     "不要引用/提交 HA 长期访问令牌"),
    ("HIGH", "设备序列号型实体",
     re.compile(r"\b(?:leishi|giot|yeelink|tuodi|mrbond|sonoff|ronco|lumi|miaomiaoc|maze|tplink_guard|istoreos|lamnas)_[a-z0-9_]*\d{6,}", re.I),
     "厂商账号型 ID 可反查设备归属，开源前替换为占位符"),
    ("MED", "MAC 地址",
     re.compile(r"\b(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}\b"),
     "MAC 可定位设备"),
    ("MED", "本地绝对路径",
     re.compile(r"(?<![A-Za-z])[A-Z]:\\\\(?:Users|Desktop|Documents)|\b[A-Z]:\\\\[^\s\"']{4,}", re.I),
     "Windows 绝对路径含用户名/目录结构"),
    ("MED", "个人目录",
     re.compile(r"C:\\\\Users\\\\[^\s\"'\\\\]+", re.I),
     "含系统用户名"),
    ("MED", "邮箱",
     re.compile(r"\b[A-Za-z][\w.+-]*@(?!example\.|test\.)[A-Za-z0-9-]+(?:\.[A-Za-z]{2,})+\b"),
     "邮箱属个人信息"),
    ("MED", "手机号",
     re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
     "手机号属个人信息"),
    ("LOW", "可疑长密钥串",
     re.compile(r"\b[A-Za-z0-9+/]{40,}={0,2}\b"),
     "疑似 base64 密钥，确认是否需脱密"),
]


def load_ignores():
    """读 .gitignore 里列出的模式，用于跳过不入库的文件（避免误报）。"""
    pats = []
    p = os.path.join(ROOT, ".gitignore")
    if not os.path.exists(p):
        return pats
    for line in open(p, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("!"):
            continue
        pats.append(line.lstrip("/"))
    return pats


IGNORES = load_ignores()

# ESPHome 配网热点的公开固定常量（非隐私信息，不计入泄露）：
#   192.168.4.1            = ESPHome captive portal 默认网关
#   password: "hmp12345"   = HMP-LB01 公开配网热点密码（不是家里 WiFi 密码）
PUBLIC_CONSTANTS = {"192.168.4.1", 'password: "hmp12345"'}


def ignored(rel):
    rel = rel.replace(os.sep, "/")
    base = os.path.basename(rel)
    for p in IGNORES:
        if p.endswith("/"):
            if rel.startswith(p) or ("/" + p) in ("/" + rel):
                return True
        elif fnmatch.fnmatch(base, p) or fnmatch.fnmatch(rel, p) or fnmatch.fnmatch(rel, "*/" + p):
            return True
    return False


def iter_files():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if name in SKIP_FILES:
                continue
            ext = os.path.splitext(name)[1].lower()
            if ext and ext not in TEXT_EXT:
                continue
            if not ext and name != ".gitignore":
                continue
            full = os.path.join(dirpath, name)
            if ignored(os.path.relpath(full, ROOT)):
                continue
            yield full


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true", help="HIGH 命中时返回退出码 1")
    ap.add_argument("--all", action="store_true", help="不跳过默认目录")
    args = ap.parse_args()

    if args.all:
        SKIP_DIRS.clear()

    counts = {"HIGH": 0, "MED": 0, "LOW": 0}
    rows = []

    for path in iter_files():
        try:
            lines = open(path, encoding="utf-8").read().splitlines()
        except (UnicodeDecodeError, OSError):
            continue
        rel = os.path.relpath(path, ROOT)
        for i, line in enumerate(lines, 1):
            if line.lstrip().startswith(("#!", "//")) and "token" not in line.lower():
                pass
            for level, name, rx, hint in RULES:
                # .gitignore 只是列出待忽略的文件名，不算泄露
                if name == "HA Token 文件" and rel == ".gitignore":
                    continue
                m = rx.search(line)
                if not m:
                    continue
                snippet = m.group(0)
                if snippet in PUBLIC_CONSTANTS:
                    continue
                # 过滤文档里明显是占位/示例的写法
                if any(k in snippet.lower() for k in ("example", "your_", "xxx", "<", "${")):
                    continue
                counts[level] += 1
                rows.append((level, rel, i, name, snippet[:60], hint))

    order = {"HIGH": 0, "MED": 1, "LOW": 2}
    rows.sort(key=lambda r: (order[r[0]], r[1], r[2]))
    for level, rel, i, name, snippet, hint in rows:
        print("[%s] %s:%d  %s → %s" % (level, rel, i, name, snippet))
    if rows:
        print("\n提示：")
        seen = set()
        for level, _, _, name, _, hint in rows:
            if name in seen:
                continue
            seen.add(name)
            print("  · %s：%s" % (name, hint))
    print("\nHIGH=%d MED=%d LOW=%d" % (counts["HIGH"], counts["MED"], counts["LOW"]))
    print("✓ 未发现可识别信息" if not rows else "⚠ 请逐条确认后再提交")

    if args.strict and counts["HIGH"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
