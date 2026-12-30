# -*- coding: utf-8 -*-
"""
生成《HA Smart Remote 硬件接线总图》独立文档（HTML，可直接打印为 PDF）
数据源：board/hardware.yaml、ha-smart-remote.yaml 实际引脚定义
用法：python case/scripts/gen_wiring_doc.py
输出：hardware/HSR硬件接线总图.html
"""
import os
import datetime

_HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(_HERE, '..', '..', 'hardware', 'HSR硬件接线总图.html')

# 线色：电源 / 地 / SPI / I2C / I2S / UART / ADC
C_PWR = '#d94a4a'
C_GND = '#3d3d3d'
C_SPI = '#2563eb'
C_I2C = '#7c3aed'
C_I2S = '#0f9d58'
C_UART = '#ea8600'
C_ADC = '#0e7490'
C_OFF = '#9aa5b1'


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def row_panel(title, subtitle, left_hdr, right_hdr, rows, width=920):
    """左右两列连线图。rows: (左标签, 右标签, 线名, 颜色, 备注)"""
    n = len(rows)
    top = 92
    step = 46
    h = top + n * step + 26
    parts = []
    parts.append('<svg viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg">' % (width, h))
    parts.append('<text x="30" y="30" font-size="17" font-weight="700" fill="#0f172a">%s</text>' % esc(title))
    if subtitle:
        parts.append('<text x="30" y="53" font-size="12.5" fill="#64748b">%s</text>' % esc(subtitle))
    # 列头
    parts.append('<rect x="30" y="64" width="250" height="26" rx="6" fill="#eef2f7"/>')
    parts.append('<text x="155" y="82" font-size="12.5" font-weight="600" fill="#475569" text-anchor="middle">%s</text>' % esc(left_hdr))
    parts.append('<rect x="640" y="64" width="250" height="26" rx="6" fill="#eef2f7"/>')
    parts.append('<text x="765" y="82" font-size="12.5" font-weight="600" fill="#475569" text-anchor="middle">%s</text>' % esc(right_hdr))

    for i, (lp, rp, wire, color, note) in enumerate(rows):
        y = top + i * step
        cy = y + 17
        dashed = ' stroke-dasharray="6 5"' if color == C_OFF else ''
        # 线
        parts.append('<line x1="284" y1="%d" x2="636" y2="%d" stroke="%s" stroke-width="2.4"%s/>'
                     % (cy, cy, color, dashed))
        parts.append('<circle cx="284" cy="%d" r="4" fill="%s"/>' % (cy, color))
        parts.append('<circle cx="636" cy="%d" r="4" fill="%s"/>' % (cy, color))
        # 线名
        parts.append('<text x="460" y="%d" font-size="12" fill="%s" text-anchor="middle">%s</text>'
                     % (cy - 7, color if color != C_OFF else '#7b8794', esc(wire)))
        if note:
            parts.append('<text x="460" y="%d" font-size="10.5" fill="#94a3b8" text-anchor="middle">%s</text>'
                         % (cy + 14, esc(note)))
        # 左盒
        parts.append('<rect x="30" y="%d" width="250" height="34" rx="7" fill="#ffffff" stroke="#cfd8e3"/>' % y)
        parts.append('<text x="155" y="%d" font-size="13" fill="#0f172a" text-anchor="middle">%s</text>'
                     % (cy + 5, esc(lp)))
        # 右盒
        parts.append('<rect x="640" y="%d" width="250" height="34" rx="7" fill="#ffffff" stroke="#cfd8e3"/>' % y)
        parts.append('<text x="765" y="%d" font-size="13" fill="#0f172a" text-anchor="middle">%s</text>'
                     % (cy + 5, esc(rp)))
    parts.append('</svg>')
    return '\n'.join(parts)


# ==========================================================
# 1. 系统框图
# ==========================================================
BLOCK_DIAGRAM = '''
<svg viewBox="0 0 960 580" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <marker id="ar" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto">
      <path d="M0,0 L9,4.5 L0,9 z" fill="#64748b"/>
    </marker>
    <marker id="arr" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto">
      <path d="M0,0 L9,4.5 L0,9 z" fill="#d94a4a"/>
    </marker>
    <marker id="arg" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto">
      <path d="M0,0 L9,4.5 L0,9 z" fill="#0f9d58"/>
    </marker>
    <marker id="arb" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto">
      <path d="M0,0 L9,4.5 L0,9 z" fill="#2563eb"/>
    </marker>
    <marker id="arp" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto">
      <path d="M0,0 L9,4.5 L0,9 z" fill="#7c3aed"/>
    </marker>
    <marker id="aro" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto">
      <path d="M0,0 L9,4.5 L0,9 z" fill="#ea8600"/>
    </marker>
    <marker id="art" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto">
      <path d="M0,0 L9,4.5 L0,9 z" fill="#0e7490"/>
    </marker>
  </defs>

  <!-- ===== 左侧：供电与采样 ===== -->
  <rect x="30" y="120" width="170" height="92" rx="10" fill="#ecfeff" stroke="#67e8f9"/>
  <text x="115" y="146" font-size="13" font-weight="700" fill="#155e75" text-anchor="middle">电阻分压采样</text>
  <text x="115" y="166" font-size="11" fill="#0e7490" text-anchor="middle">BAT+ → 100k/100k → GPIO4</text>
  <text x="115" y="184" font-size="11" fill="#0e7490" text-anchor="middle">USB 5V → 100k/100k → GPIO3</text>
  <text x="115" y="202" font-size="10.5" fill="#0e7490" text-anchor="middle">漏电约 21µA</text>

  <rect x="30" y="252" width="170" height="128" rx="10" fill="#fef2f2" stroke="#fca5a5"/>
  <text x="115" y="278" font-size="13.5" font-weight="700" fill="#991b1b" text-anchor="middle">IP5407 电源模块</text>
  <text x="115" y="298" font-size="11" fill="#b91c1c" text-anchor="middle">B+ / B− ← 电池</text>
  <text x="115" y="315" font-size="11" fill="#b91c1c" text-anchor="middle">VIN ← Type-C 5V</text>
  <text x="115" y="332" font-size="11" fill="#b91c1c" text-anchor="middle">VOUT → 5V 母线</text>
  <text x="115" y="349" font-size="11" fill="#b91c1c" text-anchor="middle">边充边放</text>
  <text x="115" y="367" font-size="11" fill="#dc2626" text-anchor="middle">无 I2C，读不到电量</text>

  <rect x="30" y="420" width="170" height="86" rx="10" fill="#fff7ed" stroke="#fdba74"/>
  <text x="115" y="447" font-size="13" font-weight="700" fill="#9a3412" text-anchor="middle">锂电池组</text>
  <text x="115" y="467" font-size="11" fill="#c2410c" text-anchor="middle">3.7V 2000mAh</text>
  <text x="115" y="485" font-size="11" fill="#c2410c" text-anchor="middle">带保护板 · 满充 4.2V</text>

  <!-- 5V 母线 -->
  <rect x="246" y="200" width="12" height="270" rx="6" fill="#d94a4a"/>
  <text x="252" y="192" font-size="11" font-weight="700" fill="#b91c1c" text-anchor="middle">5V 母线</text>

  <!-- ESP32 -->
  <rect x="330" y="150" width="270" height="240" rx="12" fill="#eff6ff" stroke="#93c5fd" stroke-width="1.6"/>
  <text x="465" y="180" font-size="15" font-weight="700" fill="#1e3a8a" text-anchor="middle">ESP32-S3 N16R8</text>
  <text x="465" y="200" font-size="11" fill="#1d4ed8" text-anchor="middle">16MB Flash / 8MB octal PSRAM</text>
  <text x="465" y="218" font-size="11" fill="#1d4ed8" text-anchor="middle">WiFi + MQTT · LVGL 界面</text>
  <text x="465" y="246" font-size="11" fill="#3b82f6" text-anchor="middle">SPI2　GPIO 12 / 11 / 13</text>
  <text x="465" y="265" font-size="11" fill="#3b82f6" text-anchor="middle">I2C0　GPIO 6 / 7</text>
  <text x="465" y="284" font-size="11" fill="#3b82f6" text-anchor="middle">I2S　GPIO 39 / 40 / 41</text>
  <text x="465" y="303" font-size="11" fill="#3b82f6" text-anchor="middle">UART1　GPIO 17 / 18</text>
  <text x="465" y="322" font-size="11" fill="#3b82f6" text-anchor="middle">ADC1　GPIO 4 / 3</text>
  <text x="465" y="341" font-size="11" fill="#3b82f6" text-anchor="middle">背光 PWM　GPIO 15</text>
  <text x="465" y="366" font-size="10.5" fill="#64748b" text-anchor="middle">5V 供电由母线直接引入</text>

  <!-- 右侧外设 -->
  <rect x="720" y="60" width="220" height="90" rx="10" fill="#f8fafc" stroke="#cbd5e1"/>
  <text x="830" y="86" font-size="13.5" font-weight="700" fill="#0f172a" text-anchor="middle">3.5" ST7796S 屏</text>
  <text x="830" y="105" font-size="11" fill="#475569" text-anchor="middle">320×480 SPI · 5V 供电</text>
  <text x="830" y="123" font-size="11" fill="#475569" text-anchor="middle">横装 480×320</text>

  <rect x="720" y="170" width="220" height="70" rx="10" fill="#f8fafc" stroke="#cbd5e1"/>
  <text x="830" y="196" font-size="13.5" font-weight="700" fill="#0f172a" text-anchor="middle">FT6336U 触摸</text>
  <text x="830" y="216" font-size="11" fill="#475569" text-anchor="middle">I2C 0x38 · 100Hz 轮询</text>

  <rect x="720" y="260" width="220" height="80" rx="10" fill="#f0fdf4" stroke="#86efac"/>
  <text x="830" y="286" font-size="13.5" font-weight="700" fill="#14532d" text-anchor="middle">MAX98357A 功放</text>
  <text x="830" y="306" font-size="11" fill="#15803d" text-anchor="middle">I2S DAC + D 类 3.2W</text>
  <text x="830" y="324" font-size="11" fill="#15803d" text-anchor="middle">SD 使能受固件控制</text>

  <rect x="720" y="360" width="220" height="60" rx="10" fill="#f0fdf4" stroke="#86efac"/>
  <text x="830" y="387" font-size="13" font-weight="700" fill="#14532d" text-anchor="middle">4Ω 3W 喇叭</text>
  <text x="830" y="405" font-size="10.5" fill="#15803d" text-anchor="middle">差分直推，勿接地</text>

  <rect x="330" y="470" width="270" height="78" rx="10" fill="#fff7ed" stroke="#fdba74"/>
  <text x="465" y="496" font-size="13.5" font-weight="700" fill="#9a3412" text-anchor="middle">天问 ASR-PRO</text>
  <text x="465" y="516" font-size="11" fill="#c2410c" text-anchor="middle">串口 115200 8N1</text>
  <text x="465" y="534" font-size="11" fill="#c2410c" text-anchor="middle">PA0 唤醒脉冲（可选）</text>

  <!-- ===== 连线 ===== -->
  <!-- 电池 → 电源模块 -->
  <line x1="115" y1="420" x2="115" y2="380" stroke="#d94a4a" stroke-width="2.6"/>
  <text x="125" y="404" font-size="10.5" fill="#b91c1c">B+ / B−</text>

  <!-- 电池 → 分压（走左侧窄通道，避开模块方框；与 5V 支路交叉但不相连） -->
  <path d="M200,470 L216,470 L216,166 L200,166" fill="none" stroke="#0e7490" stroke-width="2"/>

  <!-- 电源模块 → 5V 母线 -->
  <line x1="200" y1="316" x2="246" y2="316" stroke="#d94a4a" stroke-width="3" marker-end="url(#arr)"/>

  <!-- 5V 母线 → ESP32 -->
  <line x1="258" y1="270" x2="326" y2="270" stroke="#d94a4a" stroke-width="3" marker-end="url(#arr)"/>
  <text x="292" y="262" font-size="10.5" font-weight="700" fill="#b91c1c" text-anchor="middle">5V</text>


  <!-- 分压 → ESP32 GPIO4 -->
  <line x1="200" y1="166" x2="326" y2="166" stroke="#0e7490" stroke-width="2.4" marker-end="url(#art)"/>
  <text x="263" y="158" font-size="10.5" fill="#0e7490" text-anchor="middle">GPIO4</text>

  <!-- ESP32 → 屏 SPI -->
  <line x1="600" y1="200" x2="716" y2="112" stroke="#2563eb" stroke-width="2.6" marker-end="url(#arb)"/>
  <text x="684" y="128" font-size="10.5" font-weight="700" fill="#2563eb" text-anchor="middle">SPI</text>

  <!-- ESP32 ↔ 触摸 I2C -->
  <line x1="600" y1="230" x2="716" y2="210" stroke="#7c3aed" stroke-width="2.6" marker-end="url(#arp)"/>
  <text x="666" y="207" font-size="10.5" font-weight="700" fill="#7c3aed" text-anchor="middle">I2C</text>

  <!-- ESP32 → 功放 I2S -->
  <line x1="600" y1="260" x2="716" y2="298" stroke="#0f9d58" stroke-width="2.6" marker-end="url(#arg)"/>
  <text x="702" y="314" font-size="10.5" font-weight="700" fill="#0f9d58" text-anchor="end">I2S + SD</text>

  <!-- 功放 → 喇叭 -->
  <line x1="830" y1="340" x2="830" y2="356" stroke="#0f9d58" stroke-width="2.6" marker-end="url(#arg)"/>

  <!-- ESP32 ↔ ASR -->
  <line x1="465" y1="390" x2="465" y2="466" stroke="#ea8600" stroke-width="2.6" marker-end="url(#aro)"/>
  <text x="474" y="432" font-size="10.5" font-weight="700" fill="#ea8600">UART + GPIO16</text>
</svg>
'''

# ==========================================================
# 2. 电源树
# ==========================================================
POWER_TREE = '''
<svg viewBox="0 0 900 430" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <marker id="ar2" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto">
      <path d="M0,0 L9,4.5 L0,9 z" fill="#d94a4a"/>
    </marker>
  </defs>
  <rect x="20" y="150" width="150" height="80" rx="10" fill="#fff7ed" stroke="#fdba74"/>
  <text x="95" y="180" font-size="13" font-weight="700" fill="#9a3412" text-anchor="middle">锂电池组</text>
  <text x="95" y="199" font-size="11.5" fill="#c2410c" text-anchor="middle">3.7V / 2000mAh</text>
  <text x="95" y="216" font-size="11.5" fill="#c2410c" text-anchor="middle">带保护板</text>

  <rect x="222" y="128" width="180" height="124" rx="10" fill="#fef2f2" stroke="#fca5a5"/>
  <text x="312" y="156" font-size="13.5" font-weight="700" fill="#991b1b" text-anchor="middle">IP5407 模块</text>
  <text x="312" y="176" font-size="11.5" fill="#b91c1c" text-anchor="middle">B+ / B− ← 电池</text>
  <text x="312" y="194" font-size="11.5" fill="#b91c1c" text-anchor="middle">VIN ← Type-C 5V</text>
  <text x="312" y="212" font-size="11.5" fill="#b91c1c" text-anchor="middle">VOUT → 5V 母线</text>
  <text x="312" y="232" font-size="11.5" fill="#dc2626" text-anchor="middle">边充边放 · 固定 5V</text>

  <line x1="170" y1="190" x2="222" y2="190" stroke="#d94a4a" stroke-width="2.8"/>
  <text x="196" y="182" font-size="10.5" fill="#b91c1c" text-anchor="middle">B+</text>

  <line x1="402" y1="190" x2="560" y2="190" stroke="#d94a4a" stroke-width="3.2" marker-end="url(#ar2)"/>
  <text x="480" y="182" font-size="11" font-weight="600" fill="#d94a4a" text-anchor="middle">5V 母线</text>

  <line x1="560" y1="60" x2="560" y2="380" stroke="#d94a4a" stroke-width="3"/>
  <line x1="560" y1="60" x2="620" y2="60" stroke="#d94a4a" stroke-width="2.4" marker-end="url(#ar2)"/>
  <line x1="560" y1="140" x2="620" y2="140" stroke="#d94a4a" stroke-width="2.4" marker-end="url(#ar2)"/>
  <line x1="560" y1="220" x2="620" y2="220" stroke="#d94a4a" stroke-width="2.4" marker-end="url(#ar2)"/>
  <line x1="560" y1="300" x2="620" y2="300" stroke="#d94a4a" stroke-width="2.4" marker-end="url(#ar2)"/>
  <line x1="560" y1="380" x2="620" y2="380" stroke="#d94a4a" stroke-width="2.4" marker-end="url(#ar2)"/>

  <rect x="620" y="36" width="256" height="48" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>
  <text x="748" y="56" font-size="12.5" font-weight="700" fill="#0f172a" text-anchor="middle">ESP32-S3 开发板 5V 脚</text>
  <text x="748" y="74" font-size="11" fill="#64748b" text-anchor="middle">约 150~200mA（WiFi + 屏刷新）</text>

  <rect x="620" y="116" width="256" height="48" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>
  <text x="748" y="136" font-size="12.5" font-weight="700" fill="#0f172a" text-anchor="middle">屏幕 VCC（第 1 针）</text>
  <text x="748" y="154" font-size="11" fill="#64748b" text-anchor="middle">必须 5V，3.3V 会偏暗/花屏</text>

  <rect x="620" y="196" width="256" height="48" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>
  <text x="748" y="216" font-size="12.5" font-weight="700" fill="#0f172a" text-anchor="middle">MAX98357A VIN</text>
  <text x="748" y="234" font-size="11" fill="#64748b" text-anchor="middle">大音量峰值可达 500mA+</text>

  <rect x="620" y="276" width="256" height="48" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>
  <text x="748" y="296" font-size="12.5" font-weight="700" fill="#0f172a" text-anchor="middle">ASR-PRO 5V</text>
  <text x="748" y="314" font-size="11" fill="#64748b" text-anchor="middle">不要从 ESP32 的 5V 脚借电</text>

  <rect x="620" y="356" width="256" height="48" rx="8" fill="#ecfeff" stroke="#67e8f9"/>
  <text x="748" y="376" font-size="12.5" font-weight="700" fill="#155e75" text-anchor="middle">分压采样电路</text>
  <text x="748" y="394" font-size="11" fill="#0e7490" text-anchor="middle">BAT+ 与 USB VIN 各一路（漏电 µA 级）</text>
</svg>
'''

# ==========================================================
# 3. 分压采样
# ==========================================================
DIVIDER = '''
<svg viewBox="0 0 900 470" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <marker id="art2" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto">
      <path d="M0,0 L9,4.5 L0,9 z" fill="#0e7490"/>
    </marker>
  </defs>

  <!-- BAT+ 输入 -->
  <text x="150" y="28" font-size="12.5" font-weight="700" fill="#b91c1c" text-anchor="middle">BAT+</text>
  <text x="150" y="46" font-size="10.5" fill="#b91c1c" text-anchor="middle">电池正极，最高 4.2V</text>
  <line x1="150" y1="54" x2="150" y2="86" stroke="#d94a4a" stroke-width="3"/>

  <!-- R1 -->
  <rect x="122" y="86" width="56" height="62" rx="4" fill="#fff" stroke="#334155" stroke-width="2"/>
  <text x="150" y="122" font-size="12" fill="#0f172a" text-anchor="middle">100k</text>
  <text x="106" y="112" font-size="10.5" fill="#64748b" text-anchor="end">R1</text>
  <text x="106" y="128" font-size="10.5" fill="#64748b" text-anchor="end">1% 金属膜</text>

  <!-- 采样中点 -->
  <line x1="150" y1="148" x2="150" y2="190" stroke="#0e7490" stroke-width="3"/>
  <circle cx="150" cy="190" r="6" fill="#0e7490"/>
  <text x="160" y="180" font-size="10.5" font-weight="700" fill="#0e7490">采样中点</text>

  <!-- R2 -->
  <rect x="122" y="190" width="56" height="62" rx="4" fill="#fff" stroke="#334155" stroke-width="2"/>
  <text x="150" y="226" font-size="12" fill="#0f172a" text-anchor="middle">100k</text>
  <text x="106" y="216" font-size="10.5" fill="#64748b" text-anchor="end">R2</text>
  <text x="106" y="232" font-size="10.5" fill="#64748b" text-anchor="end">1% 金属膜</text>

  <!-- R2 下端 GND -->
  <line x1="150" y1="252" x2="150" y2="300" stroke="#3d3d3d" stroke-width="3"/>
  <line x1="118" y1="300" x2="182" y2="300" stroke="#3d3d3d" stroke-width="3"/>
  <line x1="130" y1="309" x2="170" y2="309" stroke="#3d3d3d" stroke-width="2.4"/>
  <line x1="140" y1="317" x2="160" y2="317" stroke="#3d3d3d" stroke-width="2"/>
  <text x="192" y="304" font-size="10.5" fill="#3d3d3d">GND</text>

  <!-- 采样点 → 电容分支 -->
  <line x1="150" y1="190" x2="300" y2="190" stroke="#0e7490" stroke-width="2.4"/>
  <line x1="300" y1="190" x2="300" y2="228" stroke="#0e7490" stroke-width="2.4"/>
  <line x1="272" y1="228" x2="328" y2="228" stroke="#0f172a" stroke-width="2.8"/>
  <line x1="272" y1="238" x2="328" y2="238" stroke="#0f172a" stroke-width="2.8"/>
  <text x="340" y="226" font-size="11" fill="#0f172a">100nF（104）</text>
  <text x="340" y="242" font-size="10" fill="#64748b">无极性陶瓷，紧贴 GPIO 焊</text>

  <line x1="300" y1="238" x2="300" y2="300" stroke="#3d3d3d" stroke-width="2.4"/>
  <line x1="268" y1="300" x2="332" y2="300" stroke="#3d3d3d" stroke-width="3"/>
  <line x1="280" y1="309" x2="320" y2="309" stroke="#3d3d3d" stroke-width="2.4"/>
  <line x1="290" y1="317" x2="310" y2="317" stroke="#3d3d3d" stroke-width="2"/>
  <text x="342" y="304" font-size="10.5" fill="#3d3d3d">GND</text>

  <!-- 采样点 → GPIO4 -->
  <line x1="150" y1="190" x2="620" y2="190" stroke="#0e7490" stroke-width="2.8" marker-end="url(#art2)"/>
  <rect x="620" y="160" width="250" height="60" rx="9" fill="#ecfeff" stroke="#67e8f9"/>
  <text x="745" y="184" font-size="12.5" font-weight="700" fill="#155e75" text-anchor="middle">ESP32-S3 GPIO4（ADC1）</text>
  <text x="745" y="203" font-size="10.5" fill="#0e7490" text-anchor="middle">固件 ×2 还原 → 电池电压实体</text>

  <!-- 第二路说明 -->
  <rect x="620" y="300" width="250" height="104" rx="9" fill="#fff7ed" stroke="#fdba74" stroke-dasharray="6 4"/>
  <text x="745" y="326" font-size="12" font-weight="700" fill="#9a3412" text-anchor="middle">USB 5V 分压 → GPIO3</text>
  <text x="745" y="347" font-size="10.5" fill="#c2410c" text-anchor="middle">同样 100k + 100k，分压到 5V÷2</text>
  <text x="745" y="365" font-size="10.5" fill="#c2410c" text-anchor="middle">只判断“插没插充电线”，可不加电容</text>
  <text x="745" y="383" font-size="10.5" fill="#c2410c" text-anchor="middle">当前已接线，固件暂未启用</text>
</svg>
'''

# ==========================================================
# 4. I2S 音频链路
# ==========================================================
I2S_CHAIN = '''
<svg viewBox="0 0 900 300" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <marker id="ar3" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto">
      <path d="M0,0 L9,4.5 L0,9 z" fill="#0f9d58"/>
    </marker>
  </defs>
  <rect x="24" y="70" width="210" height="160" rx="10" fill="#eff6ff" stroke="#93c5fd"/>
  <text x="129" y="100" font-size="13.5" font-weight="700" fill="#1e3a8a" text-anchor="middle">ESP32-S3</text>
  <text x="129" y="124" font-size="12" fill="#1d4ed8" text-anchor="middle">BCLK → GPIO39</text>
  <text x="129" y="146" font-size="12" fill="#1d4ed8" text-anchor="middle">LRC  → GPIO40</text>
  <text x="129" y="168" font-size="12" fill="#1d4ed8" text-anchor="middle">DIN  → GPIO41</text>
  <text x="129" y="190" font-size="12" fill="#1d4ed8" text-anchor="middle">SD   → GPIO21</text>
  <text x="129" y="212" font-size="11" fill="#3b82f6" text-anchor="middle">5V / GND</text>

  <rect x="340" y="70" width="230" height="160" rx="10" fill="#f0fdf4" stroke="#86efac"/>
  <text x="455" y="100" font-size="13.5" font-weight="700" fill="#14532d" text-anchor="middle">MAX98357A</text>
  <text x="455" y="124" font-size="12" fill="#15803d" text-anchor="middle">BCLK（位时钟）</text>
  <text x="455" y="146" font-size="12" fill="#15803d" text-anchor="middle">LRC（左右声道）</text>
  <text x="455" y="168" font-size="12" fill="#15803d" text-anchor="middle">DIN（数据）</text>
  <text x="455" y="190" font-size="12" fill="#15803d" text-anchor="middle">SD（使能，拉高开）</text>
  <text x="455" y="212" font-size="11" fill="#16a34a" text-anchor="middle">VIN 5V / GND</text>

  <line x1="234" y1="118" x2="340" y2="118" stroke="#0f9d58" stroke-width="2.2"/>
  <line x1="234" y1="140" x2="340" y2="140" stroke="#0f9d58" stroke-width="2.2"/>
  <line x1="234" y1="162" x2="340" y2="162" stroke="#0f9d58" stroke-width="2.2"/>
  <line x1="234" y1="184" x2="340" y2="184" stroke="#0f9d58" stroke-width="2.2" stroke-dasharray="5 4"/>
  <text x="287" y="110" font-size="10" fill="#0f9d58" text-anchor="middle">I2S</text>

  <rect x="660" y="96" width="200" height="90" rx="10" fill="#f0fdf4" stroke="#86efac"/>
  <text x="760" y="126" font-size="13.5" font-weight="700" fill="#14532d" text-anchor="middle">4Ω 3W 喇叭</text>
  <text x="760" y="148" font-size="11.5" fill="#15803d" text-anchor="middle">SPK+ / SPK−</text>
  <text x="760" y="168" font-size="11.5" fill="#15803d" text-anchor="middle">差分直推，勿接地</text>

  <line x1="570" y1="140" x2="660" y2="140" stroke="#0f9d58" stroke-width="2.6" marker-end="url(#ar3)"/>
</svg>
'''

# ==========================================================
# 各子系统逐线图数据
# ==========================================================
SCREEN_ROWS = [
    ('5V（开发板 5V 脚）', 'VCC（1）', '电源 5V', C_PWR, '3.3V 会偏暗甚至花屏'),
    ('GND', 'GND（2）', '共地', C_GND, '与开发板同一供地域'),
    ('GPIO10', 'LCD_CS（3）', '片选', C_SPI, ''),
    ('GPIO8', 'LCD_RST（4）', '复位', C_SPI, ''),
    ('GPIO9', 'LCD_RS / DC（5）', '命令/数据', C_SPI, ''),
    ('GPIO11', 'SDI / MOSI（6）', 'SPI 数据出', C_SPI, '线长 <10cm'),
    ('GPIO12', 'SCK（7）', 'SPI 时钟', C_SPI, '40MHz，最怕线长'),
    ('GPIO15', 'LED（8）', '背光 PWM', C_PWR, '20kHz，可调光/熄屏'),
    ('GPIO13', 'SDO / MISO（9）', 'SPI 数据入', C_SPI, ''),
    ('GPIO6', 'CTP_SCL（10）', 'I2C 时钟', C_I2C, '400kHz'),
    ('GPIO5', 'CTP_RST（11）', '触摸复位', C_I2C, ''),
    ('GPIO7', 'CTP_SDA（12）', 'I2C 数据', C_I2C, ''),
    ('不接（悬空）', 'CTP_INT（13）', '触摸中断', C_OFF, '固件用轮询，不需要'),
    ('不接（10k 上拉到 3.3V）', 'SD_CS（14）', 'TF 卡片选', C_OFF, '必须上拉，否则偶发白屏'),
]

AUDIO_ROWS = [
    ('5V（开发板 5V 脚）', 'VIN', '电源 5V', C_PWR, '大音量峰值电流大'),
    ('GND', 'GND', '共地', C_GND, ''),
    ('GPIO39', 'BCLK', 'I2S 位时钟', C_I2S, ''),
    ('GPIO40', 'LRC', 'I2S 帧时钟', C_I2S, '左右声道选择'),
    ('GPIO41', 'DIN', 'I2S 数据', C_I2S, ''),
    ('GPIO21', 'SD', '功放使能', C_I2S, '高=开；空闲 3s 由固件拉低'),
    ('喇叭 SPK+', 'SPK+', '差分输出 +', C_I2S, '4Ω3W，直接接喇叭'),
    ('喇叭 SPK−', 'SPK−', '差分输出 −', C_I2S, '不要接地、不要接 GND'),
]

ASR_ROWS = [
    ('5V 母线（IP5407 VOUT）', '5V', '供电 5V', C_PWR, '不要从 ESP32 5V 脚借电'),
    ('GND', 'GND', '共地', C_GND, '必接，否则串口乱码'),
    ('GPIO17（RX）', 'PB5（串口0 TX）', '指令 → 屏', C_UART, '3.3V 电平直连，115200 8N1'),
    ('GPIO18（TX）', 'PB6（串口0 RX）', '屏 → 模块', C_UART, '可只接单发也能用'),
    ('GPIO16', 'PA0（事件输出）', '唤醒脉冲', C_UART, '可选；INPUT_PULLDOWN'),
]

EXTRA_ROWS = [
    ('BAT+', '分压 R1', '电池电压采样', C_ADC, '100k 串 100k，中点进 GPIO4'),
    ('USB VIN', '分压 R3', '充电检测（预留）', C_ADC, '100k 串 100k，中点进 GPIO3'),
]

# ==========================================================
# 引脚总表
# ==========================================================
PIN_ROWS = [
    ('GPIO5', '触摸复位 CTP_RST', '输出', '屏幕 11 针', '低有效'),
    ('GPIO6', '触摸 I2C SCL', 'I2C', '屏幕 10 针', '400kHz'),
    ('GPIO7', '触摸 I2C SDA', 'I2C', '屏幕 12 针', ''),
    ('GPIO8', '屏幕复位 LCD_RST', '输出', '屏幕 4 针', ''),
    ('GPIO9', '屏幕 DC（RS）', '输出', '屏幕 5 针', '命令/数据选择'),
    ('GPIO10', '屏幕片选 LCD_CS', '输出', '屏幕 3 针', ''),
    ('GPIO11', 'SPI MOSI', 'SPI', '屏幕 6 针', ''),
    ('GPIO12', 'SPI SCK', 'SPI', '屏幕 7 针', '40MHz 时钟'),
    ('GPIO13', 'SPI MISO', 'SPI', '屏幕 9 针', ''),
    ('GPIO15', '背光 PWM', 'LEDC 20kHz', '屏幕 8 针', '可调光/熄屏'),
    ('GPIO16', 'ASR 唤醒输入', '输入下拉', 'ASR PA0', '可选'),
    ('GPIO17', 'ASR 串口 RX', 'UART', 'ASR PB5', '115200 8N1'),
    ('GPIO18', 'ASR 串口 TX', 'UART', 'ASR PB6', ''),
    ('GPIO21', '功放使能 SD', '输出', 'MAX98357A SD', '空闲 3s 自动关'),
    ('GPIO39', 'I2S BCLK', 'I2S', '功放 BCLK', ''),
    ('GPIO40', 'I2S LRC', 'I2S', '功放 LRC', ''),
    ('GPIO41', 'I2S DIN', 'I2S', '功放 DIN', ''),
    ('GPIO4', '电池电压 ADC', 'ADC1', '分压中点', '已启用，104 电容在位'),
    ('GPIO3', 'USB 电压 ADC', 'ADC1', '分压中点', '已接线但固件未启用'),
]

RED_LINES = [
    ('GPIO35 / 36 / 37', '被 octal PSRAM 占用，绝对不可用'),
    ('GPIO19 / 20', '板载 USB（Type-C 数据），占用会抢 USB'),
    ('GPIO43 / 44', 'UART0 日志串口，接了会失去日志输出'),
    ('GPIO0 / 3 / 45 / 46', 'strapping 脚，上电电平被采样（GPIO3 已用作 ADC 输入，仅模拟采样无影响）'),
    ('GPIO38 / 48', '板载 WS2812 灯珠，I2S 位流会误点亮'),
]

FREE_PINS = 'GPIO1 / GPIO2 / GPIO14 / GPIO47（以及 GPIO3 若放弃充电检测）'

CHECK_STEPS = [
    ('第 1 步', '只插 USB、不接屏幕', '能进系统，串口日志正常输出'),
    ('第 2 步', '接屏幕 VCC / GND', '背光可能不亮（LED 脚还没接），属正常'),
    ('第 3 步', '接 SPI 5 根 + CS/RST/DC', '屏幕点亮，能显示界面'),
    ('第 4 步', '接触摸 SCL/SDA/RST', '触摸响应，坐标正确'),
    ('第 5 步', '接功放 I2S + SD + 喇叭', '播放提示音有声音'),
    ('第 6 步', '接 ASR-PRO 5V/GND/串口', '说唤醒词有文字上报、屏幕有反应'),
    ('第 7 步', '接电池分压', 'HA 里 Battery Voltage 读数≈万用表值'),
]

TROUBLE = [
    ('白屏 / 不亮', '屏幕 VCC 接了 3.3V；或 RST / DC 接反'),
    ('花屏、雪花条', 'SCK（GPIO12）线太长或接触不良'),
    ('显示正常但触摸无反应', 'SCL / SDA 接反，或 CTP_RST 没接'),
    ('触摸坐标反向/错位', '正常现象，固件已校正；方向不对改 mirror_x / mirror_y'),
    ('喇叭无声但播放器显示播放中', 'SD（GPIO21）没接或没拉高'),
    ('显示偶发白屏、开机不亮', 'SD_CS（14 针）悬空，需 10k 上拉到 3.3V'),
    ('ASR 串口乱码', '没共地，或 TX/RX 没交叉'),
    ('电池电压读数偏低', '分压电阻用了 5% 碳膜；换 1% 金属膜或改 multiply 系数'),
]

BOM = [
    ('ESP32-S3 开发板', 'N16R8，16MB Flash + 8MB octal PSRAM', '1'),
    ('3.5" SPI 屏模组', 'ST7796S + FT6336U，320×480，14 针', '1'),
    ('MAX98357A 功放板', 'I2S 数字功放，3.2W', '1'),
    ('喇叭', '4Ω 3W，直径按外壳选', '1'),
    ('天问 ASR-PRO 模块', '串口输出，带麦克风', '1'),
    ('IP5407 电源模块', 'Type-C 输入，5V 常开输出，边充边放', '1'),
    ('锂电池组', '3.7V 2000mAh，带保护板', '1'),
    ('电阻 100kΩ', '1% 金属膜，分压用', '4'),
    ('电容 100nF（104）', '陶瓷，电池分压点滤波', '1'),
    ('电阻 10kΩ', 'TF 卡 CS 上拉（若接了 14 针）', '1'),
]

CSS = '''
:root{
  --ink:#0f172a; --ink2:#334155; --muted:#64748b; --line:#e2e8f0;
  --bg:#f4f6fa; --card:#ffffff; --brand:#1d4ed8; --brand-soft:#eef4ff;
  --warn:#b45309; --warn-bg:#fff8ec; --danger:#b91c1c; --danger-bg:#fef2f2;
}
*{box-sizing:border-box}
body{
  margin:0; padding:32px 20px 72px; background:var(--bg); color:var(--ink);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei","PingFang SC",sans-serif;
  font-size:15px; line-height:1.72;
}
.wrap{max-width:1040px;margin:0 auto}
header.hero{
  background:linear-gradient(135deg,#12294d 0%,#1d4ed8 100%);
  color:#fff;border-radius:16px;padding:30px 34px;margin-bottom:26px;
  box-shadow:0 8px 28px rgba(29,78,216,.22);
}
header.hero h1{margin:0 0 8px;font-size:27px;letter-spacing:.4px}
header.hero .sub{opacity:.9;font-size:14px}
header.hero .meta{margin-top:16px;display:flex;flex-wrap:wrap;gap:10px}
header.hero .meta span{
  background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.28);
  padding:4px 12px;border-radius:999px;font-size:12.5px;
}
section.card{
  background:var(--card);border:1px solid var(--line);border-radius:14px;
  padding:24px 28px 26px;margin-bottom:22px;box-shadow:0 1px 3px rgba(15,23,42,.04);
}
h2{
  margin:0 0 16px;font-size:19px;padding-left:12px;border-left:4px solid var(--brand);
  line-height:1.3;
}
h2 small{display:block;font-size:12.5px;font-weight:400;color:var(--muted);margin-top:4px;padding-left:1px}
h3{font-size:15px;margin:22px 0 10px;color:var(--ink2)}
p{margin:10px 0}
.lead{color:var(--ink2)}
table{width:100%;border-collapse:collapse;margin:12px 0;font-size:13.5px}
th,td{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
th{background:#f1f5f9;font-weight:600;color:var(--ink2);font-size:13px}
tbody tr:nth-child(even){background:#fafbfd}
code{
  font-family:"JetBrains Mono",Consolas,"Courier New",monospace;font-size:12.5px;
  background:#f1f5f9;border:1px solid #e2e8f0;border-radius:5px;padding:1px 6px;color:#0f172a;
}
.badge{display:inline-block;padding:1px 9px;border-radius:999px;font-size:11.5px;font-weight:600}
.b-pwr{background:#fdecec;color:#b91c1c}
.b-off{background:#f1f5f9;color:#64748b}
.flow{
  display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:14px 0 4px;
  font-size:13px;color:var(--ink2)
}
.flow i{
  font-style:normal;background:var(--brand-soft);border:1px solid #dbe6ff;
  color:#1e40af;padding:5px 12px;border-radius:8px;font-weight:600;
}
.flow b{color:#94a3b8;font-weight:400}
svg{width:100%;height:auto;display:block;margin:6px 0 4px}
.note{
  border-left:3px solid #f59e0b;background:var(--warn-bg);color:#7c2d12;
  padding:10px 14px;border-radius:0 8px 8px 0;margin:14px 0;font-size:13.5px;
}
.danger{
  border-left:3px solid #dc2626;background:var(--danger-bg);color:#7f1d1d;
  padding:10px 14px;border-radius:0 8px 8px 0;margin:14px 0;font-size:13.5px;
}
ul.clean{margin:10px 0;padding-left:20px}
ul.clean li{margin:5px 0}
footer{color:var(--muted);font-size:12.5px;text-align:center;margin-top:28px;line-height:1.9}
@media print{
  body{background:#fff;padding:0;font-size:12px}
  section.card,header.hero{box-shadow:none;break-inside:avoid;page-break-inside:avoid}
  section.card{border-color:#cbd5e1}
  header.hero{background:#12294d !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}
}
'''


def tbody(rows):
    out = []
    for r in rows:
        out.append('<tr>' + ''.join('<td>%s</td>' % c for c in r) + '</tr>')
    return '\n'.join(out)


def build():
    today = datetime.date.today().strftime('%Y-%m-%d')
    parts = []
    parts.append('<!DOCTYPE html>')
    parts.append('<html lang="zh-CN"><head><meta charset="utf-8">')
    parts.append('<meta name="viewport" content="width=device-width,initial-scale=1">')
    parts.append('<title>HA Smart Remote 硬件接线总图</title>')
    parts.append('<style>%s</style></head><body><div class="wrap">' % CSS)

    # Hero
    parts.append('''
<header class="hero">
  <h1>HA Smart Remote 硬件接线总图</h1>
  <div class="sub">以 ESP32-S3 为核心的可移动全屋简控屏 · 全部物理接线一页看完</div>
  <div class="meta">
    <span>主控 ESP32-S3 N16R8</span>
    <span>3.5" ST7796S + FT6336U</span>
    <span>MAX98357A + 4Ω3W</span>
    <span>天问 ASR-PRO</span>
    <span>IP5407 + 2000mAh</span>
    <span>版本 %s</span>
  </div>
</header>''' % today)

    # 1 总览
    parts.append('<section class="card">')
    parts.append('<h2>一、系统总览<small>先看骨架：5V 从电源模块分发，ESP32 用四条总线连接四个外设</small></h2>')
    parts.append('<p class="lead">整机只有一颗 MCU（ESP32-S3），外设全部挂在它下面：屏幕走 SPI，触摸走 I2C，'
                 '功放走 I2S，语音模块走 UART，电池电压走 ADC。电源由 IP5407 模块统一从电池升压成 5V 供给所有模块。</p>')
    parts.append(BLOCK_DIAGRAM)
    parts.append('<div class="flow"><i>电池 3.7V</i><b>→</b><i>IP5407</i><b>→</b><i>5V 母线</i>'
                 '<b>→</b><i>ESP32 / 屏 / 功放 / ASR</i><b>＋</b><i>ADC 采样</i><b>→</b><i>ESP32</i></div>')
    parts.append('</section>')

    # 2 引脚总表
    parts.append('<section class="card">')
    parts.append('<h2>二、引脚占用总表<small>共 19 个脚，全部来自 board/hardware.yaml 与 ha-smart-remote.yaml 的实际配置</small></h2>')
    parts.append('<table><thead><tr><th style="width:110px">ESP32 引脚</th><th style="width:170px">功能</th>'
                 '<th style="width:110px">方向 / 类型</th><th style="width:170px">接到哪里</th><th>备注</th></tr></thead><tbody>')
    parts.append(tbody(PIN_ROWS))
    parts.append('</tbody></table>')
    parts.append('<div class="note">GPIO3 的分压电路已经焊好，但固件目前只启用了 GPIO4 的电池电压实体；'
                 'GPIO3 用于“插没插充电线”判断，属于预留。</div>')
    parts.append('</section>')

    # 3 电源
    parts.append('<section class="card">')
    parts.append('<h2>三、电源接线<small>一颗 IP5407 管充电、升压、边充边放</small></h2>')
    parts.append(POWER_TREE)
    parts.append('<h3>接线要点</h3>')
    parts.append('<ul class="clean">'
                 '<li><b>电池</b>：红线接模块 <code>B+</code>，黑线接 <code>B−</code>，带保护板的电池组直接接即可。</li>'
                 '<li><b>充电</b>：模块自带 Type-C 口接 5V 适配器，充电与供电可同时进行（边充边放）。</li>'
                 '<li><b>输出</b>：<code>VOUT</code> 恒定 5V 且常开，直接分给 ESP32 的 5V 脚、屏幕 VCC、功放 VIN、ASR 5V。</li>'
                 '<li><b>共地</b>：所有模块的 GND 必须回到同一点（推荐星形接到模块 GND 焊盘），否则触摸漂移、串口乱码。</li>'
                 '<li><b>不要从 VOUT 读电量</b>：5V 是稳压输出，与电池电量无关，电量只能从 BAT+ 分压采样。</li>'
                 '</ul>')
    parts.append('<div class="note">电流预算：亮屏 + WiFi 约 150~200mA，功放满音量瞬时 500mA 以上，'
                 'ASR 模块约 80mA。IP5407 标称输出能力足够，但若大音量时出现重启，优先检查电池是否亏电与线径。</div>')
    parts.append('</section>')

    # 4 屏幕
    parts.append('<section class="card">')
    parts.append('<h2>四、屏幕接线（14 针排针）<small>SPI 显示 + I2C 触摸同一条排针引出</small></h2>')
    parts.append(row_panel('屏幕与触摸：14 针逐线对照', '左列=ESP32-S3，右列=屏模组丝印（括号为排针序号）',
                           'ESP32-S3 侧', '屏模组侧', SCREEN_ROWS))
    parts.append('<h3>三个必须注意的点</h3>')
    parts.append('<ul class="clean">'
                 '<li><b>VCC 一定接 5V</b>：模组板载电平转换，接 3.3V 背光明显偏暗，部分批次还会花屏。</li>'
                 '<li><b>SPI 四根线尽量短</b>（&lt;10cm）：SCK 跑 40MHz，线一长就白屏或出雪花条。</li>'
                 '<li><b>14 针 SD_CS 必须 10k 上拉到 3.3V</b>：悬空时 TF 卡可能误判被选中、抢 MISO 总线，'
                 '表现为偶发白屏，且极难定位。</li>'
                 '</ul>')
    parts.append('<div class="note">13 针 CTP_INT 不接。固件用 <code>update_interval: 10ms</code> 轮询触摸，'
                 '100Hz 采样已经跟手；以后要做深度省电再考虑接中断。</div>')
    parts.append('</section>')

    # 5 音频
    parts.append('<section class="card">')
    parts.append('<h2>五、音频接线（MAX98357A）<small>I2S 数字直入，省掉模拟走线</small></h2>')
    parts.append(I2S_CHAIN)
    parts.append(row_panel('功放与喇叭：逐线对照', 'I2S 三根信号 + 一根使能 + 电源地 + 喇叭差分两线',
                           'ESP32-S3 / 喇叭', 'MAX98357A', AUDIO_ROWS))
    parts.append('<div class="warn"></div>')
    parts.append('<div class="danger"><b>最常见的“没声音”原因</b>：MAX98357A 的 <code>SD</code>（使能）脚没接或没拉高。'
                 'ESPHome 的 i2s_audio speaker 不会自动管这个脚，本固件用 <code>GPIO21</code> 显式控制：'
                 '播放前拉高、停播 3 秒后拉低省电。表现是“播放器显示正在播放，但喇叭完全没声”。</div>')
    parts.append('<div class="note">喇叭必须接 <code>SPK+</code> / <code>SPK−</code> 两个脚，差分输出，'
                 '<b>任何一脚都不能接地</b>（接地会导致功放保护或失真）。GAIN 脚保持悬空即为默认增益。</div>')
    parts.append('</section>')

    # 6 ASR
    parts.append('<section class="card">')
    parts.append('<h2>六、语音模块接线（天问 ASR-PRO）<small>串口按行收发，TX/RX 必须交叉</small></h2>')
    parts.append(row_panel('ASR-PRO：逐线对照', '波特率 115200 / 8N1 / 无校验；模块串口0 为 PB5、PB6',
                           'ESP32-S3 侧', 'ASR-PRO 侧', ASR_ROWS))
    parts.append('<ul class="clean">'
                 '<li><b>TX/RX 交叉</b>：模块 <code>PB5</code>(TX) → ESP32 <code>GPIO17</code>(RX)；'
                 '模块 <code>PB6</code>(RX) ← ESP32 <code>GPIO18</code>(TX)。</li>'
                 '<li><b>共地必接</b>：不共地时串口必然乱码，这是排障第一检查项。</li>'
                 '<li><b>PA0 唤醒</b>可选：识别到唤醒词时输出高脉冲，固件用它点亮背光；不接也不影响语音指令。</li>'
                 '<li><b>供电独立</b>：从 5V 母线取电，不要从 ESP32 的 5V 引脚借电（模块上电瞬间电流较大）。</li>'
                 '</ul>')
    parts.append('</section>')

    # 7 电池采样
    parts.append('<section class="card">')
    parts.append('<h2>七、电池电压采样<small>两个 100kΩ 分压，把 4.2V 压到 2.1V 再进 ADC</small></h2>')
    parts.append(DIVIDER)
    parts.append('<h3>元件取值与理由</h3>')
    parts.append('<table><thead><tr><th style="width:150px">元件</th><th style="width:110px">参数</th><th>作用</th></tr></thead><tbody>'
                 '<tr><td>R1 / R2</td><td>100kΩ 1%</td><td>分压比 1/2，4.2V → 2.1V 落在 ADC 量程内；'
                 '100k 时漏电仅约 21µA，可忽略。必须用 1% 金属膜，5% 碳膜读数会偏。</td></tr>'
                 '<tr><td>C1</td><td>100nF（104）</td><td>并在采样中点与 GND 之间。ADC 采样瞬间需要电流，'
                 '50kΩ 等效源阻抗供不上，电容相当于小水桶；同时滤掉 WiFi / 屏刷新带来的纹波。</td></tr>'
                 '<tr><td>R3 / R4</td><td>100kΩ</td><td>USB 5V 同样分压到 2.5V 进 GPIO3，只判断“插没插电”，不需要电容。</td></tr>'
                 '</tbody></table>')
    parts.append('<div class="note">固件里 <code>multiply: 2.0</code> 把读数乘回去还原真实电压，'
                 '并加了 5 点滑动平均。若实测与万用表差得多，先确认电阻精度，再调这个系数。</div>')
    parts.append('</section>')

    # 8 红线
    parts.append('<section class="card">')
    parts.append('<h2>八、禁用引脚与可用余量<small>踩了这些脚会白屏、掉 USB、丢日志或直接起不来</small></h2>')
    parts.append('<table><thead><tr><th style="width:200px">引脚</th><th>原因</th></tr></thead><tbody>')
    parts.append(tbody(RED_LINES))
    parts.append('</tbody></table>')
    parts.append('<p>仍空闲可用：<code>%s</code></p>' % FREE_PINS)
    parts.append('</section>')

    # 9 自检
    parts.append('<section class="card">')
    parts.append('<h2>九、上电自检顺序<small>按这个顺序焊一根测一根，出问题最容易定位</small></h2>')
    parts.append('<table><thead><tr><th style="width:90px">步骤</th><th style="width:260px">做什么</th><th>预期现象</th></tr></thead><tbody>')
    parts.append(tbody(CHECK_STEPS))
    parts.append('</tbody></table>')
    parts.append('<h3>故障速查</h3>')
    parts.append('<table><thead><tr><th style="width:280px">现象</th><th>大概率原因</th></tr></thead><tbody>')
    parts.append(tbody(TROUBLE))
    parts.append('</tbody></table>')
    parts.append('</section>')

    # 10 固件对照
    parts.append('<section class="card">')
    parts.append('<h2>十、固件对应关系<small>接线与配置必须一一对应，改线务必同步改配置</small></h2>')
    parts.append('''<table><thead><tr><th style="width:150px">配置项</th><th style="width:190px">文件</th><th>关键字段</th></tr></thead><tbody>
<tr><td>SPI 总线</td><td>board/hardware.yaml</td><td><code>clk_pin: GPIO12</code> / <code>mosi_pin: GPIO11</code> / <code>miso_pin: GPIO13</code></td></tr>
<tr><td>屏幕</td><td>board/hardware.yaml</td><td><code>cs_pin: GPIO10</code> / <code>dc_pin: GPIO9</code> / <code>reset_pin: GPIO8</code> / <code>data_rate: 40MHz</code></td></tr>
<tr><td>背光</td><td>board/hardware.yaml</td><td><code>ledc pin: GPIO15</code> / <code>frequency: 20kHz</code></td></tr>
<tr><td>触摸</td><td>board/hardware.yaml</td><td><code>i2c scl: GPIO6</code> / <code>sda: GPIO7</code> / <code>address: 0x38</code> / <code>reset_pin: GPIO5</code></td></tr>
<tr><td>I2S</td><td>board/hardware.yaml</td><td><code>i2s_bclk_pin: GPIO39</code> / <code>i2s_lrclk_pin: GPIO40</code> / <code>i2s_dout_pin: GPIO41</code></td></tr>
<tr><td>功放使能</td><td>ha-smart-remote.yaml</td><td><code>switch gpio hsr_amp_sd pin: GPIO21</code>（<code>restore_mode: ALWAYS_OFF</code>）</td></tr>
<tr><td>语音串口</td><td>ha-smart-remote.yaml</td><td><code>uart rx_pin: GPIO17</code> / <code>tx_pin: GPIO18</code> / <code>baud_rate: 115200</code></td></tr>
<tr><td>语音唤醒</td><td>ha-smart-remote.yaml</td><td><code>binary_sensor gpio asr_wake pin: GPIO16</code>（<code>INPUT_PULLDOWN</code>）</td></tr>
<tr><td>电池电压</td><td>board/hardware.yaml</td><td><code>sensor adc pin: GPIO4</code> / <code>attenuation: 12db</code> / <code>multiply: 2.0</code></td></tr>
</tbody></table>''')
    parts.append('</section>')

    # 11 BOM
    parts.append('<section class="card">')
    parts.append('<h2>十一、物料清单<small>除屏幕与开发板外，其余都是通用件</small></h2>')
    parts.append('<table><thead><tr><th style="width:200px">物料</th><th>规格</th><th style="width:70px">数量</th></tr></thead><tbody>')
    parts.append(tbody(BOM))
    parts.append('</tbody></table>')
    parts.append('</section>')

    # 12 维护
    parts.append('<section class="card">')
    parts.append('<h2>十二、文档维护<small>本文档由脚本生成，改线后重新跑一次即可</small></h2>')
    parts.append('<ul class="clean">'
                 '<li>生成脚本：<code>case/scripts/gen_wiring_doc.py</code></li>'
                 '<li>数据来源：<code>board/hardware.yaml</code>（SPI/I2C/I2S/ADC）、'
                 '<code>ha-smart-remote.yaml</code>（UART/功放使能/唤醒）</li>'
                 '<li>相关文档：<code>hardware/硬件焊接接线指南.md</code>（焊接细节）、'
                 '<code>hardware/天问ASR-PRO接入方案.md</code>（指令集）、'
                 '<code>hardware/3.5寸屏幕规格要点（PCB设计用）.md</code>（结构尺寸）</li>'
                 '<li>本文档只描述“怎么接”，不描述“为什么这么设计”；设计取舍见上述文档。</li>'
                 '</ul>')
    parts.append('<div class="note">历史文档里电源模块写作 IP5306 / IP5406，'
                 '为早期版本；当前实物使用 <b>IP5407</b>，接线方式相同（B+/B−/VIN/VOUT）。</div>')
    parts.append('</section>')

    parts.append('<footer>HA Smart Remote · 硬件接线总图 · 生成于 %s<br>'
                 '以 <code>board/hardware.yaml</code> 与 <code>ha-smart-remote.yaml</code> 的引脚定义为唯一依据</footer>' % today)
    parts.append('</div></body></html>')

    html = '\n'.join(parts)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(html)
    print('written:', OUT, len(html), 'chars')


if __name__ == '__main__':
    build()
