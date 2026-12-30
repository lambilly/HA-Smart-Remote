# -*- coding: utf-8 -*-
"""检查 LVGL 页面定义与 lvgl.page.show 目标是否对得上。

用法：python tools/check_pages.py
"""
import os
import re
import glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ui = os.path.join(ROOT, "ui_ha_smart_remote")
files = glob.glob(os.path.join(ui, "*.yaml"))
main = [os.path.join(ROOT, "ha-smart-remote.yaml"), os.path.join(ROOT, "board", "hardware.yaml")]

pages = set()
for f in files:
    for line in open(f, encoding="utf-8"):
        m = re.search(r"-\s*id:\s*(\w+_page)\s*$", line.strip())
        if m:
            pages.add(m.group(1))

refs = set()
for f in files + main:
    s = open(f, encoding="utf-8").read()
    refs |= set(re.findall(r"lvgl\.page\.show:\s*(\w+)", s))

print("PAGES:", sorted(pages))
print("SHOW targets:", sorted(refs))
print("MISSING:", sorted(refs - pages))
