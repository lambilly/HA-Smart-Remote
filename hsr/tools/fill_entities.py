# -*- coding: utf-8 -*-
"""把仓库里的通用占位符回填成你自己的真实实体，生成可直接部署的副本。

覆盖两处（两边必须一致，否则屏上按钮发的 entity 与 HA 白名单对不上）：
  - ha/*.yaml                  HA packages（数据帧 SLOT 表、控制白名单）
  - ui_ha_smart_remote/*.yaml  固件实体表（三级页单灯、窗帘、空调、场景）

依赖 ha/ENTITIES.local.md（本地私密映射表，不入库）。若没有该文件，
说明你是从开源仓库克隆的，请直接手工替换占位符。

用法：
    python tools/fill_entities.py                    # 输出到 ./deploy/
    python tools/fill_entities.py --out D:/deploy    # 指定输出目录
    python tools/fill_entities.py --dry-run          # 只看会替换哪些
"""
import argparse
import io
import os
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HA = os.path.join(ROOT, "ha")
UI = os.path.join(ROOT, "ui_ha_smart_remote")
MAP = os.path.join(HA, "ENTITIES.local.md")

ROW = re.compile(r"^\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|")


def load_map():
    if not os.path.exists(MAP):
        raise SystemExit(
            "找不到 ha/ENTITIES.local.md（本地映射表不在开源仓库内）。\n"
            "请手工把 ha/*.yaml 与 ui_ha_smart_remote/*.yaml 中的占位符改成你自己的 entity_id。"
        )
    pairs = []
    for line in io.open(MAP, encoding="utf-8"):
        m = ROW.match(line.strip())
        if m:
            pairs.append((m.group(2), m.group(1)))  # (占位符, 真实实体)
    if not pairs:
        raise SystemExit("映射表解析为空，请检查格式：| `真实实体` | `占位符` | 次数 |")
    return sorted(pairs, key=lambda p: len(p[0]), reverse=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "deploy"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    pairs = load_map()
    pat = re.compile(
        r"(?<![\w.])(" + "|".join(re.escape(p) for p, _ in pairs) + r")(?![\w.])"
    )
    table = dict(pairs)
    total = 0

    for src_dir, out_name in ((HA, "ha"), (UI, "ui_ha_smart_remote")):
        out_dir = os.path.join(args.out, out_name)
        if not args.dry_run:
            os.makedirs(out_dir, exist_ok=True)
        for name in sorted(os.listdir(src_dir)):
            if not name.endswith(".yaml"):
                continue
            text = io.open(os.path.join(src_dir, name), encoding="utf-8").read()
            n = [0]

            def _rep(m):
                n[0] += 1
                return table[m.group(1)]

            out = pat.sub(_rep, text)
            total += n[0]
            if args.dry_run:
                print("%-42s 回填 %d 处" % (out_name + "/" + name, n[0]))
            else:
                io.open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="\n").write(out)
                print("写入 %-42s 回填 %d 处" % (out_name + "/" + name, n[0]))

    if args.dry_run:
        print("\n预览：共 %d 处待替换" % total)
        return

    if os.path.exists(MAP):
        shutil.copyfile(MAP, os.path.join(args.out, "ha", "ENTITIES.local.md"))
    print("\n完成：%d 处替换，输出目录 %s" % (total, args.out))
    print("部署：ha/*.yaml → HA 的 packages/；ui_ha_smart_remote/*.yaml → ESPHome 固件目录后重新编译。")
    print("注意：ha/hsr_scripts.yaml 是例外——必须合并到 HA 的 scripts.yaml（script: !include scripts.yaml），")
    print("      切勿放进 packages/，否则 HA 会把脚本 id 当 integration 加载，报 Integration not found。")
    print("注意：该目录含真实 entity_id，切勿提交到公开仓库。")


if __name__ == "__main__":
    main()
