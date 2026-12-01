# -*- coding: utf-8 -*-
"""检查所有 id(xxx) 引用是否都有对应的定义，并检测重复 YAML 键。

ESPHome 会因重复键直接报错，PyYAML 默认静默覆盖，所以单独检查。
用法：python tools/check_ids.py
"""
import os
import re
import glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
files = [os.path.join(ROOT, "ha-smart-remote.yaml")]
files += glob.glob(os.path.join(ROOT, "ui_ha_smart_remote", "*.yaml"))
files += glob.glob(os.path.join(ROOT, "board", "*.yaml"))

refs = set()
defs = set()
for f in files:
    text = open(f, encoding="utf-8").read()
    refs |= set(re.findall(r"id\(([A-Za-z_]\w*)\)", text))
    for line in text.splitlines():
        m = re.search(r"(?:^|[\s])id:\s*([A-Za-z_]\w*)", line)
        if m:
            defs.add(m.group(1))

missing = sorted(x for x in refs if x not in defs and x not in {
    "system_time", "lcd_backlight", "lcd_display", "touch_panel",
})
print("refs=%d defs=%d missing=%d" % (len(refs), len(defs), len(missing)))
for x in missing:
    print("  MISSING", x)

# 检测任意层级的重复 YAML 键
try:
    import yaml

    class _L(yaml.SafeLoader):
        pass

    _L.add_multi_constructor(
        "!", lambda l, t, n: l.construct_scalar(n) if isinstance(n, yaml.ScalarNode) else None
    )
    dups = []

    def _walk(n, path="root"):
        if isinstance(n, yaml.MappingNode):
            seen = set()
            for k, v in n.value:
                key = k.value if isinstance(k, yaml.ScalarNode) else "<complex>"
                if key in seen:
                    dups.append((path, key))
                seen.add(key)
                _walk(v, path + "." + str(key))
        elif isinstance(n, yaml.SequenceNode):
            for i, v in enumerate(n.value):
                _walk(v, path + "[%d]" % i)

    for f in files:
        try:
            _walk(yaml.compose(open(f, encoding="utf-8").read(), Loader=_L))
        except Exception:
            pass
    print("duplicate_yaml_keys=%d" % len(dups))
    for p, k in dups[:10]:
        print("  DUP", p, k)
except ImportError:
    print("PyYAML 未安装，跳过重复键检查：pip install pyyaml")
