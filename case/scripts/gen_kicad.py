# -*- coding: utf-8 -*-
"""
HSR KiCad 工程生成器
====================
生成 hardware/kicad/ 下的 KiCad 工程：
  HSR.kicad_pro / HSR.kicad_sch / HSR.kicad_pcb

原理图：模块级（核心板 / 3.5" 屏 14P / MAX98357A / ASR-PRO / IP5407 /
        电池分压 R1R2C1 / USB 分压 R3R4C2(DNP) / 喇叭 / 电池），
        全部网络用 global_label，无手工导线，便于 KiCad 里自行整理。
PCB：80x56 底板布局（排母 + 0805 分压件），只放元件不布铜线，
     KiCad 打开后按飞线自行布线。

数据源：case/scripts/gen_wiring_doc.py 的 PIN_ROWS（实机接线）
运行：python case/scripts/gen_kicad.py
验证：kicad-cli sch export netlist / pcb export svg
"""
import os
import uuid as _uuid
import textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'hardware', 'kicad')

GEN = 'hsr-genkicad'


def uid():
    return str(_uuid.uuid4())


# ============================================================
# 网络与元件定义（与 hardware/硬件焊接接线指南.md 的 14 针表一致）
# ============================================================
NETS = [
    '+5V', 'GND', '+3V3', 'BAT+',
    'SPI_MOSI', 'SPI_SCK', 'SPI_MISO',
    'LCD_CS', 'LCD_DC', 'LCD_RST', 'LCD_BL',
    'CTP_SCL', 'CTP_SDA', 'CTP_RST', 'CTP_INT',
    'SD_CS',
    'AMP_SD', 'I2S_BCLK', 'I2S_LRC', 'I2S_DIN',
    'ASR_TX', 'ASR_RX', 'ASR_WAKE',
    'BAT_ADC', 'USB_ADC', 'SPK_P', 'SPK_N',
]

# 屏幕 14 针（丝印序号从 VCC 起）
LCD_PINS = [
    ('1',  '+5V',      'VCC'),
    ('2',  'GND',      'GND'),
    ('3',  'LCD_CS',   'LCD_CS'),
    ('4',  'LCD_RST',  'LCD_RST'),
    ('5',  'LCD_DC',   'LCD_RS/DC'),
    ('6',  'SPI_MOSI', 'SDI/MOSI'),
    ('7',  'SPI_SCK',  'SCK'),
    ('8',  'LCD_BL',   'LED'),
    ('9',  'SPI_MISO', 'SDO/MISO'),
    ('10', 'CTP_SCL',  'CTP_SCL'),
    ('11', 'CTP_RST',  'CTP_RST'),
    ('12', 'CTP_SDA',  'CTP_SDA'),
    ('13', 'CTP_INT',  'CTP_INT'),
    ('14', 'SD_CS',    'SD_CS'),
]

# ESP32-S3 与外部网络的对应（核心板符号右侧引脚）
ESP_PINS = [
    ('5V',   '+5V',      'P1'),
    ('GND',  'GND',      'P2'),
    ('3V3',  '+3V3',     'P3'),
    ('IO4',  'BAT_ADC',  'P4'),
    ('IO5',  'CTP_RST',  'P5'),
    ('IO6',  'CTP_SCL',  'P6'),
    ('IO7',  'CTP_SDA',  'P7'),
    ('IO8',  'LCD_RST',  'P8'),
    ('IO9',  'LCD_DC',   'P9'),
    ('IO10', 'LCD_CS',   'P10'),
    ('IO11', 'SPI_MOSI', 'P11'),
    ('IO12', 'SPI_SCK',  'P12'),
    ('IO13', 'SPI_MISO', 'P13'),
    ('IO15', 'LCD_BL',   'P15'),
    ('IO16', 'ASR_WAKE', 'P16'),
    ('IO17', 'ASR_TX',   'P17'),
    ('IO18', 'ASR_RX',   'P18'),
    ('IO21', 'AMP_SD',   'P21'),
    ('IO39', 'I2S_BCLK', 'P39'),
    ('IO40', 'I2S_LRC',  'P40'),
    ('IO41', 'I2S_DIN',  'P41'),
]

AMP_PINS = [
    ('1', '+5V', 'VIN'),
    ('2', 'GND',      'GND'),
    ('3', 'AMP_SD',   'SD'),
    ('4', '+3V3',     'GAIN'),      # 接 3V3 = 9dB（也可悬空）
    ('5', 'I2S_DIN',  'DIN'),
    ('6', 'I2S_BCLK', 'BCLK'),
    ('7', 'I2S_LRC',  'LRC'),
]

ASR_PINS = [
    ('1', '+5V',    '5V'),
    ('2', 'GND',    'GND'),
    ('3', 'ASR_RX', 'PB6(RX)'),
    ('4', 'ASR_TX', 'PB5(TX)'),
    ('5', 'ASR_WAKE', 'PA0'),
]

PWR_PINS = [
    ('1', '+5V', 'VOUT+'),
    ('2', 'GND', 'VOUT-'),
    ('3', 'BAT+', 'B+'),
    ('4', 'GND', 'B-'),
    ('5', '+5V', 'VIN+'),
    ('6', 'GND', 'VIN-'),
]

BAT_PINS = [('1', 'BAT+', 'BAT+'), ('2', 'GND', 'BAT-')]
SPK_PINS = [('1', 'SPK_P', '+'), ('2', 'SPK_N', '-')]


# ============================================================
# s-expression 基础
# ============================================================
def esc(s):
    return s.replace('\\', '\\\\').replace('"', '\\"')


def _fmt(v):
    if isinstance(v, float):
        return ('%.4f' % v).rstrip('0').rstrip('.')
    if isinstance(v, int):
        return str(v)
    return v


def sx(*items):
    out = ['(']
    first = True
    for it in items:
        if not first:
            out.append(' ')
        out.append(_fmt(it))
        first = False
    out.append(')')
    return ''.join(out)


def s(name, *args):
    return sx(name, *args)


def q(s_):
    return '"%s"' % esc(str(s_))


# ============================================================
# 原理图符号（矩形 + 左右引脚）
# ============================================================
PIN_LEN = 2.54
PITCH = 2.54


def build_symbol_def(lib_id, ref_prefix, value, left_nets, right_nets,
                     w=25.4, description=''):
    """矩形符号：left_nets/right_nets = [(pin_number, pin_name, net)]，自上而下。"""
    nl, nr = len(left_nets), len(right_nets)
    n = max(nl, nr, 2)
    h = (n + 1) * PITCH
    x0, x1 = -w / 2.0, w / 2.0
    y0, y1 = -h / 2.0, h / 2.0

    pins = []
    for idx, (num, pname, net) in enumerate(left_nets):
        y = y1 - PITCH * (idx + 1)   # 符号库 Y 向上：1 号脚在顶部
        # angle 0 = 引脚从体向 +X（右）；要向左伸 → 放在 x0，angle 180
        pins.append(s('pin', 'passive', 'line',
                      s('at', x0 - PIN_LEN, y, 180),
                      s('length', PIN_LEN),
                      s('name', q(pname), s('effects', s('font', s('size', 1.016, 1.016)))),
                      s('number', q(num), s('effects', s('font', s('size', 1.016, 1.016))))))
    for idx, (num, pname, net) in enumerate(right_nets):
        y = y1 - PITCH * (idx + 1)   # 与左侧同向
        pins.append(s('pin', 'passive', 'line',
                      s('at', x1 + PIN_LEN, y, 0),
                      s('length', PIN_LEN),
                      s('name', q(pname), s('effects', s('font', s('size', 1.016, 1.016)))),
                      s('number', q(num), s('effects', s('font', s('size', 1.016, 1.016))))))

    body = [
        s('rectangle',
          s('start', x0, y0), s('end', x1, y1),
          s('stroke', s('width', 0.254), s('type', 'default')),
          s('fill', s('type', 'background'))),
    ] + pins

    lib = s('symbol', q(lib_id),
            s('pin_names', s('offset', 0.508)),
            s('in_bom', 'yes'), s('on_board', 'yes'),
            s('property', q('Reference'), q(ref_prefix),
              s('at', 0, y1 + 2.0, 0),
              s('effects', s('font', s('size', 1.27, 1.27)))),
            s('property', q('Value'), q(value),
              s('at', 0, y1 + 4.0, 0),
              s('effects', s('font', s('size', 1.27, 1.27)))),
            s('property', q('Footprint'), q(''),
              s('at', 0, 0, 0),
              s('effects', s('font', s('size', 1.27, 1.27)), s('hide', 'yes'))),
            s('property', q('Datasheet'), q(''),
              s('at', 0, 0, 0),
              s('effects', s('font', s('size', 1.27, 1.27)), s('hide', 'yes'))),
            s('property', q('Description'), q(description),
              s('at', 0, 0, 0),
              s('effects', s('font', s('size', 1.27, 1.27)), s('hide', 'yes'))),
            s('symbol', q('%s_0_1' % value), *body))
    return lib


def label_text(net):
    """电源类网络用 power 输入形状，其余普通。"""
    return '+5V' if net == '+5V' else net


def place_symbol(inst, at, ref, value, pin_uuids, sheet_path, footprint=''):
    x, y = at
    lib_id, ref_prefix, value0 = inst
    props = [
        s('property', q('Reference'), q(ref),
          s('at', x - 12.7, y - 14.0, 0),
          s('effects', s('font', s('size', 1.27, 1.27)))),
        s('property', q('Value'), q(value),
          s('at', x - 12.7, y - 11.5, 0),
          s('effects', s('font', s('size', 1.27, 1.27)))),
    ]
    if footprint:
        props.append(s('property', q('Footprint'), q(footprint),
                       s('at', x, y, 0),
                       s('effects', s('font', s('size', 1.27, 1.27)), s('hide', 'yes'))))
    pins = [s('pin', q(num), s('uuid', pin_uuids[num])) for num in pin_uuids]
    return s('symbol',
             s('lib_id', q(lib_id)),
             s('at', x, y, 0),
             s('unit', 1),
             s('exclude_from_sim', 'no'), s('in_bom', 'yes'), s('on_board', 'yes'),
             s('dnp', 'no'),
             s('uuid', uid()),
             *props,
             *pins,
             s('instances',
               s('project', q('HSR'),
                 s('path', q('/%s' % sheet_path),
                   s('reference', q(ref)), s('unit', 1)))))


def glabel(net, at, angle=0, shape='input'):
    x, y = at
    return s('global_label', q(label_text(net)),
             s('shape', shape),
             s('at', x, y, angle),
             s('effects', s('font', s('size', 1.27, 1.27)),
               s('justify', 'left' if angle in (0, 90) else 'right')),
             s('uuid', uid()),
             s('property', q('Intersheetrefs'), q('${INTERSHEET_REFS}'),
               s('at', x, y, 0),
               s('effects', s('font', s('size', 1.27, 1.27)), s('hide', 'yes'))))


# ============================================================
# 原理图组装
# ============================================================
def gen_schematic():
    sheet_uuid = uid()
    parts = []

    # ---------- lib_symbols ----------
    # 左右引脚：net -> (number, 显示名)
    def mkpins(defs):
        left, right = [], []
        for num, net, name in defs:
            (left if net in ('+5V', 'GND', '+3V3', 'BAT+', 'VIN') else right).append(
                (num, name, net))
        return left, right

    lib_defs = []

    lib_defs.append(build_symbol_def('HSR:ESP32-S3-Core', 'U', 'ESP32-S3-Core',
                                     [('P1', '+5V', '5V'), ('P2', 'GND', 'GND'), ('P3', '+3V3', '3V3')],
                                     [(p[2], p[0], p[1]) for p in ESP_PINS[3:]],
                                     w=30.48, description='ESP32-S3 N16R8 模组'))
    lib_defs.append(build_symbol_def('HSR:LCD-14P', 'J', 'LCD-14P',
                                     [(p[0], p[1], p[2]) for p in LCD_PINS], [],
                                     w=25.4, description='3.5" ST7796S + FT6336U 14P 排针'))
    lib_defs.append(build_symbol_def('HSR:MAX98357A', 'U', 'MAX98357A',
                                     [(p[0], p[1], p[2]) for p in AMP_PINS], [],
                                     w=25.4, description='I2S 数字功放模块'))
    lib_defs.append(build_symbol_def('HSR:ASR-PRO', 'U', 'ASR-PRO',
                                     [(p[0], p[1], p[2]) for p in ASR_PINS], [],
                                     w=25.4, description='天问离线语音模块'))
    lib_defs.append(build_symbol_def('HSR:IP5407', 'U', 'IP5407',
                                     [(p[0], p[1], p[2]) for p in PWR_PINS], [],
                                     w=25.4, description='锂电充放一体电源模块'))
    lib_defs.append(build_symbol_def('HSR:BAT-2P', 'BT', 'BAT-2P',
                                     [(p[0], p[1], p[2]) for p in BAT_PINS], [],
                                     w=15.24, description='3.7V 锂电池组（带保护板）'))
    lib_defs.append(build_symbol_def('HSR:SPK-2P', 'LS', 'SPK-2P',
                                     [(p[0], p[1], p[2]) for p in SPK_PINS], [],
                                     w=15.24, description='4Ω 3W 喇叭'))
    # 电阻 / 电容：竖直两引脚
    lib_defs.append(build_symbol_def('HSR:R-2P', 'R', 'R-2P',
                                     [('1', '+5V', 'P1')], [('2', 'GND', 'P2')],
                                     w=10.16, description='电阻'))
    lib_defs.append(build_symbol_def('HSR:C-2P', 'C', 'C-2P',
                                     [('1', '+5V', 'P1')], [('2', 'GND', 'P2')],
                                     w=10.16, description='电容'))

    parts.append(s('lib_symbols', *lib_defs))

    # ---------- 元件实例与标签 ----------
    # 符号内部引脚绝对坐标 = at + pin 相对坐标
    def pin_abs(inst_xy, def_xy, angle_mirror=False):
        return (inst_xy[0] + def_xy[0], inst_xy[1] + def_xy[1])

    labels = []
    symbols = []

    # U1 ESP32-S3（左电源 3 引脚在左，GPIO 在右）
    u1_xy = (60, 160)
    esp_left = [('P1', '+5V', '5V'), ('P2', 'GND', 'GND'), ('P3', '+3V3', '3V3')]
    esp_right = [(p[2], p[0], p[1]) for p in ESP_PINS[3:]]
    W_ESP = 30.48
    # 左引脚：pin at (x0 - PIN_LEN, y) angle180 → 尖端再往左 PIN_LEN
    h = (max(3, len(esp_right)) + 1) * PITCH
    y0 = -h / 2.0
    for idx, (num, net, _) in enumerate(esp_left):
        labels.append(glabel(net, (u1_xy[0] - W_ESP / 2 - PIN_LEN,
                                   u1_xy[1] + y0 + PITCH * (idx + 1)), angle=180))
    for idx, (num, _pname, net) in enumerate(esp_right):
        labels.append(glabel(net, (u1_xy[0] + W_ESP / 2 + PIN_LEN,
                                   u1_xy[1] + y0 + PITCH * (idx + 1)), angle=0))
    symbols.append(('HSR:ESP32-S3-Core', u1_xy, 'U1', 'ESP32-S3-Core', 'ESP32-S3 N16R8'))

    # J1 LCD 14P（左引脚）
    j1_xy = (230, 130)
    h14 = (14 + 1) * PITCH
    yj0 = -h14 / 2.0
    for idx, (num, net, name) in enumerate(LCD_PINS):
        labels.append(glabel(net, (j1_xy[0] - 12.7 - PIN_LEN,
                                   j1_xy[1] + yj0 + PITCH * (idx + 1)), angle=180))
    symbols.append(('HSR:LCD-14P', j1_xy, 'J1', 'LCD-14P', '3.5寸 ST7796S+FT6336U'))

    # U2 MAX98357A
    u2_xy = (230, 205)
    h7 = (7 + 1) * PITCH
    yu2 = -h7 / 2.0
    for idx, (num, net, name) in enumerate(AMP_PINS):
        labels.append(glabel(net, (u2_xy[0] - 12.7 - PIN_LEN,
                                   u2_xy[1] + yu2 + PITCH * (idx + 1)), angle=180))
    symbols.append(('HSR:MAX98357A', u2_xy, 'U2', 'MAX98357A', 'I2S 功放模块'))

    # U3 ASR-PRO
    u3_xy = (230, 262)
    h5 = (5 + 1) * PITCH
    yu3 = -h5 / 2.0
    for idx, (num, net, name) in enumerate(ASR_PINS):
        labels.append(glabel(net, (u2_xy[0] - 12.7 - PIN_LEN,
                                   u3_xy[1] + yu3 + PITCH * (idx + 1)), angle=180))
    symbols.append(('HSR:ASR-PRO', u3_xy, 'U3', 'ASR-PRO', '天问离线语音'))

    # U4 IP5407
    u4_xy = (60, 235)
    h6 = (6 + 1) * PITCH
    yu4 = -h6 / 2.0
    for idx, (num, net, name) in enumerate(PWR_PINS):
        labels.append(glabel(net, (u4_xy[0] - 12.7 - PIN_LEN,
                                   u4_xy[1] + yu4 + PITCH * (idx + 1)), angle=180))
    symbols.append(('HSR:IP5407', u4_xy, 'U4', 'IP5407', '锂电充放一体'))

    # BT1 电池
    bt_xy = (60, 280)
    for idx, (num, net, name) in enumerate(BAT_PINS):
        labels.append(glabel(net, (bt_xy[0] - 7.62 - PIN_LEN,
                                   bt_xy[1] - 3.81 + PITCH * (idx + 1)), angle=180))
    symbols.append(('HSR:BAT-2P', bt_xy, 'BT1', 'BAT-2P', '3.7V 2000mAh'))

    # LS1 喇叭
    ls_xy = (150, 280)
    for idx, (num, net, name) in enumerate(SPK_PINS):
        labels.append(glabel(net, (ls_xy[0] - 7.62 - PIN_LEN,
                                   ls_xy[1] - 3.81 + PITCH * (idx + 1)), angle=180))
    symbols.append(('HSR:SPK-2P', ls_xy, 'LS1', 'SPK-2P', '4Ω 3W 喇叭'))

    # R1/R2/C1 电池分压：BAT+ --R1-- [BAT_ADC] --R2-- GND，C1 并在 BAT_ADC-GND
    # 每个引脚直接打网络标签（无导线），电气点 = 符号中心 x±7.62 / y-1.27
    r1_xy = (95, 262); r2_xy = (125, 262); c1_xy = (125, 242)
    labels.append(glabel('BAT+',    (r1_xy[0] - 7.62, r1_xy[1] - 1.27), angle=180))
    labels.append(glabel('BAT_ADC', (r1_xy[0] + 7.62, r1_xy[1] - 1.27), angle=0))
    labels.append(glabel('BAT_ADC', (r2_xy[0] - 7.62, r2_xy[1] - 1.27), angle=180))
    labels.append(glabel('GND',     (r2_xy[0] + 7.62, r2_xy[1] - 1.27), angle=0))
    labels.append(glabel('BAT_ADC', (c1_xy[0] - 7.62, c1_xy[1] - 1.27), angle=180))
    labels.append(glabel('GND',     (c1_xy[0] + 7.62, c1_xy[1] - 1.27), angle=0))
    symbols.append(('HSR:R-2P', r1_xy, 'R1', '100k', '电池分压上'))
    symbols.append(('HSR:R-2P', r2_xy, 'R2', '100k', '电池分压下'))
    symbols.append(('HSR:C-2P', c1_xy, 'C1', '100nF', '104 滤波'))

    # R3/R4/C2 USB 分压（DNP，固件未启用 GPIO3）
    r3_xy = (95, 292); r4_xy = (125, 292); c2_xy = (155, 292)
    labels.append(glabel('+5V',     (r3_xy[0] - 7.62, r3_xy[1] - 1.27), angle=180))
    labels.append(glabel('USB_ADC', (r3_xy[0] + 7.62, r3_xy[1] - 1.27), angle=0))
    labels.append(glabel('USB_ADC', (r4_xy[0] - 7.62, r4_xy[1] - 1.27), angle=180))
    labels.append(glabel('GND',     (r4_xy[0] + 7.62, r4_xy[1] - 1.27), angle=0))
    labels.append(glabel('USB_ADC', (c2_xy[0] - 7.62, c2_xy[1] - 1.27), angle=180))
    labels.append(glabel('GND',     (c2_xy[0] + 7.62, c2_xy[1] - 1.27), angle=0))
    symbols.append(('HSR:R-2P', r3_xy, 'R3', '100k', 'USB 检测分压上'))
    symbols.append(('HSR:R-2P', r4_xy, 'R4', '100k', 'USB 检测分压下'))
    symbols.append(('HSR:C-2P', c2_xy, 'C2', '100nF', '104 滤波'))

    # 放置实例（含每个引脚 uuid）
    for lib_id, at, ref, value, desc in symbols:
        # 计算该符号引脚数与 uuid
        def pin_count(lib_id):
            return {'HSR:ESP32-S3-Core': len(esp_left) + len(esp_right),
                    'HSR:LCD-14P': 14, 'HSR:MAX98357A': 7, 'HSR:ASR-PRO': 5,
                    'HSR:IP5407': 6, 'HSR:BAT-2P': 2, 'HSR:SPK-2P': 2,
                    'HSR:R-2P': 2, 'HSR:C-2P': 2}[lib_id]
        n = pin_count(lib_id)
        nums = {str(i + 1) for i in range(n)} if lib_id != 'HSR:ESP32-S3-Core' else \
               {p[2] for p in ESP_PINS} | {'P3'}
        pin_uuids = {num: uid() for num in nums}
        parts.append(place_symbol((lib_id, ref[0], value), at, ref, value,
                                  pin_uuids, sheet_uuid))

    sch = s('kicad_sch',
            s('version', '20241209'),
            s('generator', q(GEN)),
            s('generator_version', q('9.0')),
            s('uuid', sheet_uuid),
            s('paper', q('A3')),
            s('title_block',
              s('title', q('HA Smart Remote — 模块级原理图')),
              s('date', q('2026-12-02')),
              s('rev', q('v2')),
              s('comment', 1, q('引脚以 board/hardware.yaml 为准')),
              s('comment', 2, q('R3/R4/C2 为 USB 检测分压，固件未启用')),
              s('comment', 3, q('SD_CS（屏 14 针）不接；若接 TF 卡需 10k 上拉'))),
            s('nodes',),  # 占位（KiCad 忽略未知段落？——实际上没有 nodes 段，删掉）
            )
    # 上面误加了 nodes 段，重新组装
    sch = s('kicad_sch',
            s('version', '20241209'),
            s('generator', q(GEN)),
            s('generator_version', q('9.0')),
            s('uuid', sheet_uuid),
            s('paper', q('A3')),
            s('title_block',
              s('title', q('HA Smart Remote — 模块级原理图')),
              s('date', q('2026-12-02')),
              s('rev', q('v2')),
              s('comment', 1, q('引脚以 board/hardware.yaml 为准')),
              s('comment', 2, q('R3/R4/C2 为 USB 检测分压（DNP），固件未启用')),
              s('comment', 3, q('SD_CS（屏 14 针）不接；若接 TF 卡需 10k 上拉')),
              s('comment', 4, q('GAIN 接 3V3 = 9dB 增益')),
              s('comment', 5, q('全部网络用全局标签连接')),
              s('comment', 6, q('数据源 = case/scripts/gen_wiring_doc.py PIN_ROWS')),
              s('comment', 7, q('屏 5V 供电（3.3V 背光偏暗）')),
              s('comment', 8, q('ASR 与 ESP32 串口交叉：PB5->IO17 / PB6<-IO18')),
              s('comment', 9, q('由 case/scripts/gen_kicad.py 生成，勿手改')),
              ),
            *parts,
            *labels,
            )
    return sch


# ============================================================
# PCB
# ============================================================
FP_PITCH = 2.54


def fp_header_pinheaders(fpname, ref, value, npins, at, nets, desc):
    """Conn_01xNN 直排母，1 号在左。nets: [net_name...]"""
    x, y = at
    pads = []
    for i, net in enumerate(nets):
        px = x + i * FP_PITCH
        if net:
            net_sexp = s('net', NETS.index(net) + 1, q(net))
        else:
            net_sexp = s('net', 0, q(''))
        pads.append(s('pad', q(str(i + 1)), 'thru_hole', 'oval',
                      s('at', i * FP_PITCH, 0),
                      s('size', 1.7, 1.7), s('drill', 1.0),
                      s('layers', '*.Cu', '*.Mask'),
                      s('remove_unused_layers', 'no'),
                      net_sexp,
                      s('pinfunction', q(net or '')),
                      s('pintype', q('passive')),
                      s('uuid', uid())))
    n = npins
    w = n * FP_PITCH
    return s('footprint', q('HSR:%s' % fpname),
             s('layer', 'F.Cu'),
             s('uuid', uid()),
             s('at', x, y),
             s('attr', 'through_hole'),
             s('property', q('Reference'), q(ref),
               s('at', w / 2.0, -3.0, 0),
               s('layer', 'F.SilkS'),
               s('effects', s('font', s('size', 1.0, 1.0)))),
             s('property', q('Value'), q(value),
               s('at', w / 2.0, 3.0, 0),
               s('layer', 'F.Fab'),
               s('effects', s('font', s('size', 1.0, 1.0)))),
             s('property', q('Description'), q(desc),
               s('at', 0, 0, 0), s('layer', 'F.Fab'),
               s('effects', s('font', s('size', 1.0, 1.0)), s('hide', 'yes'))),
             s('fp_line', s('start', -1.27, -1.27), s('end', w + 1.27, -1.27),
               s('stroke', s('width', 0.12), s('type', 'solid')), s('layer', 'F.SilkS'), s('uuid', uid())),
             s('fp_line', s('start', w + 1.27, -1.27), s('end', w + 1.27, 1.27),
               s('stroke', s('width', 0.12), s('type', 'solid')), s('layer', 'F.SilkS'), s('uuid', uid())),
             s('fp_line', s('start', w + 1.27, 1.27), s('end', -1.27, 1.27),
               s('stroke', s('width', 0.12), s('type', 'solid')), s('layer', 'F.SilkS'), s('uuid', uid())),
             s('fp_line', s('start', -1.27, 1.27), s('end', -1.27, -1.27),
               s('stroke', s('width', 0.12), s('type', 'solid')), s('layer', 'F.SilkS'), s('uuid', uid())),
             *pads)


def fp_smd_2pad(fpname, ref, value, at, nets, desc):
    """0805 两焊盘，左右各一。"""
    x, y = at
    return s('footprint', q('HSR:%s' % fpname),
             s('layer', 'F.Cu'),
             s('uuid', uid()),
             s('at', x, y),
             s('attr', 'smd'),
             s('property', q('Reference'), q(ref),
               s('at', 0, -2.2, 0), s('layer', 'F.SilkS'),
               s('effects', s('font', s('size', 1.0, 1.0)))),
             s('property', q('Value'), q(value),
               s('at', 0, 2.2, 0), s('layer', 'F.Fab'),
               s('effects', s('font', s('size', 1.0, 1.0)))),
             s('property', q('Description'), q(desc),
               s('at', 0, 0, 0), s('layer', 'F.Fab'),
               s('effects', s('font', s('size', 1.0, 1.0)), s('hide', 'yes'))),
             s('fp_line', s('start', -1.6, -0.9), s('end', 1.6, -0.9),
               s('stroke', s('width', 0.12), s('type', 'solid')), s('layer', 'F.SilkS'), s('uuid', uid())),
             s('fp_line', s('start', 1.6, 0.9), s('end', -1.6, 0.9),
               s('stroke', s('width', 0.12), s('type', 'solid')), s('layer', 'F.SilkS'), s('uuid', uid())),
             s('pad', '1', 'smd', 'rect',
               s('at', -0.9, 0),
               s('size', 1.0, 1.5),
               s('layers', 'F.Cu', 'F.Paste', 'F.Mask'),
               s('net', NETS.index(nets[0]) + 1, q(nets[0])),
               s('pintype', q('passive')), s('uuid', uid())),
             s('pad', '2', 'smd', 'rect',
               s('at', 0.9, 0),
               s('size', 1.0, 1.5),
               s('layers', 'F.Cu', 'F.Paste', 'F.Mask'),
               s('net', NETS.index(nets[1]) + 1, q(nets[1])),
               s('pintype', q('passive')), s('uuid', uid())))


def fp_mounting_hole(ref, at):
    x, y = at
    return s('footprint', q('HSR:M2.5'),
             s('layer', 'F.Cu'),
             s('uuid', uid()),
             s('at', x, y),
             s('attr', 'exclude_from_pos_files', 'exclude_from_bom'),
             s('property', q('Reference'), q(ref),
               s('at', 0, -3.0, 0), s('layer', 'F.SilkS'),
               s('effects', s('font', s('size', 1.0, 1.0)))),
             s('pad', q(''), 'np_thru_hole', 'circle',
               s('at', 0, 0),
               s('size', 3.0, 3.0), s('drill', 2.7),
               s('layers', '*.Cu', '*.Mask'),
               s('uuid', uid())))


def gen_pcb():
    W, H = 80.0, 56.0
    x0, y0 = 0.0, 0.0          # 板左上角
    x1, y1 = W, H

    nets_decl = [s('net', 0, q(''))] + [
        s('net', i + 1, q(n)) for i, n in enumerate(NETS)]

    footprints = []
    # U1 核心板：两排 1x19 排母（S3 devkit 19 针每排），左排 net 按本项目接线映射，
    # 其余脚不定义 net（悬空）
    ROW_DIST = 22.86          # 两排间距（与 devkit 一致）
    ux, uy = 40.0, 30.0
    # 核心板右排（从板中心看：x+ 方向）实际走线网络
    # 左排 J_U1L：GND/5V/3V3/EN 等，仅标我们用到的三个
    left_nets = ['+3V3', 'GND', '+5V', 'GND', 'GND', 'GND', 'GND', 'GND',
                 'GND', 'GND', 'GND', 'GND', 'GND', 'GND', 'GND', 'GND',
                 'GND', 'GND', 'GND']
    right_nets = ['GND', 'GND', 'IO47', 'IO21', 'IO20', 'IO19', 'GND', 'IO18',
                  'IO17', 'IO16', 'IO15', 'IO14', 'IO13', 'IO12', 'IO11',
                  'IO10', 'IO9', 'IO8', 'IO7']
    # 简化：右排只给有意义的 net，其余无 net
    def net_of(gpio):
        for num, net, name in ESP_PINS:
            if num == gpio:
                return net
        return None
    right_pin_names = ['IO7', 'IO8', 'IO9', 'IO10', 'IO11', 'IO12', 'IO13',
                       'IO15', 'IO16', 'IO17', 'IO18', 'IO21', 'IO39', 'IO40', 'IO41']
    # 排母 pad 序号 1..19；右排取 5..19 放上述 GPIO（随意示例布局），
    # 实际引脚对位由用户按 devkit 丝印微调 —— 底板以飞线为准
    r_pads = []
    for i in range(19):
        if 4 <= i < 4 + len(right_pin_names):
            net = net_of(right_pin_names[i - 4])
        else:
            net = 'GND' if i in (0, 1) else None
        r_pads.append(net)
    l_pads = ['+5V', 'GND'] + [None] * 17
    l_pads[2] = '+3V3'

    footprints.append(fp_header_pinheaders('Conn_01x19', 'J_U1L', 'ESP32-Core-L',
                                           19, (ux - ROW_DIST / 2 - 9 * FP_PITCH, uy),
                                           [(n if n else '') for n in l_pads],
                                           '核心板左排（对位按 devkit 丝印）'))
    footprints.append(fp_header_pinheaders('Conn_01x19', 'J_U1R', 'ESP32-Core-R',
                                           19, (ux + ROW_DIST / 2, uy),
                                           [(n if n else '') for n in r_pads],
                                           '核心板右排'))

    # net 为空的 pad 需要 (net 0 "")？fp_header_pinheaders 里 nets 里空串 → NETS.index 会崩
    # 重新生成：把空串处理成无 net —— 在上面调用前修正
    footprints = [f for f in footprints]  # 保留占位

    # J1 LCD 14P（板顶）
    footprints.append(fp_header_pinheaders('Conn_01x14', 'J1', 'LCD-14P',
                                           14, (26.0, 6.0),
                                           [p[1] for p in LCD_PINS],
                                           '3.5寸屏排针座'))
    # U2 AMP 7P
    footprints.append(fp_header_pinheaders('Conn_01x07', 'U2', 'MAX98357A',
                                           7, (62.0, 8.0),
                                           [p[1] for p in AMP_PINS],
                                           'I2S 功放'))
    # U3 ASR 5P
    footprints.append(fp_header_pinheaders('Conn_01x05', 'U3', 'ASR-PRO',
                                           5, (62.0, 24.0),
                                           [p[1] for p in ASR_PINS],
                                           '离线语音'))
    # U4 电源 6P
    footprints.append(fp_header_pinheaders('Conn_01x06', 'U4', 'IP5407',
                                           6, (8.0, 40.0),
                                           [p[1] for p in PWR_PINS],
                                           '充放一体电源'))
    # J2 电池 / J3 喇叭
    footprints.append(fp_header_pinheaders('Conn_01x02', 'J2', 'BAT',
                                           2, (8.0, 14.0), ['BAT+', 'GND'], '锂电池'))
    footprints.append(fp_header_pinheaders('Conn_01x02', 'J3', 'SPK',
                                           2, (30.0, 48.0), ['SPK_P', 'SPK_N'], '喇叭'))
    # 分压件
    footprints.append(fp_smd_2pad('R-0805', 'R1', '100k', (22.0, 44.0), ['BAT+', 'BAT_ADC'], '分压上'))
    footprints.append(fp_smd_2pad('R-0805', 'R2', '100k', (22.0, 48.0), ['BAT_ADC', 'GND'], '分压下'))
    footprints.append(fp_smd_2pad('C-0805', 'C1', '100nF', (27.0, 46.0), ['BAT_ADC', 'GND'], '104'))
    footprints.append(fp_smd_2pad('R-0805', 'R3', '100k', (44.0, 44.0), ['+5V', 'USB_ADC'], 'USB 分压上'))
    footprints.append(fp_smd_2pad('R-0805', 'R4', '100k', (44.0, 48.0), ['USB_ADC', 'GND'], 'USB 分压下'))
    footprints.append(fp_smd_2pad('C-0805', 'C2', '100nF', (49.0, 46.0), ['USB_ADC', 'GND'], '104'))
    # 安装孔
    for i, (hx, hy) in enumerate([(3.0, 3.0), (77.0, 3.0), (3.0, 53.0), (77.0, 53.0)]):
        footprints.append(fp_mounting_hole('H%d' % (i + 1), (hx, hy)))

    # Edge.Cuts 板框
    edge = s('gr_rect',
             s('start', x0, y0), s('end', x1, y1),
             s('stroke', s('width', 0.1), s('type', 'solid')),
             s('fill', 'none'),
             s('uuid', uid()),
             s('layer', 'Edge.Cuts'))

    pcb = s('kicad_pcb',
            s('version', '20241229'),
            s('generator', q(GEN)),
            s('generator_version', q('9.0')),
            s('general', s('thickness', 1.6)),
            s('paper', q('A4')),
            s('layers',
              s('0', q('F.Cu'), 'signal'),
              s('31', q('B.Cu'), 'signal'),
              s('34', q('B.CrtYd'), 'user'),
              s('35', q('F.CrtYd'), 'user'),
              s('36', q('B.SilkS'), 'user'),
              s('37', q('F.SilkS'), 'user'),
              s('38', q('B.Fab'), 'user'),
              s('39', q('F.Fab'), 'user'),
              s('44', q('Edge.Cuts'), 'user'),
              ),
            s('setup',),
            *nets_decl,
            edge,
            *footprints,
            )
    return pcb


# ============================================================
def main():
    os.makedirs(OUT, exist_ok=True)
    pro = textwrap.dedent('''\
        {
          "board": { "design_settings": {}, "layer_presets": [], "viewports": [] },
          "boards": [],
          "cvpcb": { "equivalence_files": [] },
          "libraries": { "pinned_footprint_libs": [], "pinned_symbol_libs": [] },
          "meta": { "filename": "HSR.kicad_pro", "version": 3 },
          "net_settings": { "classes": [ { "bus_width": 12.0, "clearance": 0.2,
              "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2,
              "line_style": 0, "microvia_size": 0.3, "pcb_color": "rgba(34, 139, 87, 0.9)",
              "schematic_color": "rgba(194, 210, 43, 0.9)", "track_width": 0.25,
              "via_diameter": 0.6, "via_drill": 0.3, "wire_width": 6.0 } ],
            "meta": { "version": 3 }, "net_colors": null, "net_assignments": {} },
          "pcbnew": { "last_paths": { "gencad": "", "step": "", "vrml": [] },
            "page_layout_descr_file": "" },
          "schematic": { "annotate_start_num": 0, "legacy_lib_dir": "",
            "legacy_lib_list": [] },
          "sheets": [ [ "%s", "Root" ] ],
          "text_variables": {}
        }
        ''' % ('HSR.kicad_sch'))

    sch = gen_schematic()
    with open(os.path.join(OUT, 'HSR.kicad_sch'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(sch + '\n')

    pcb = gen_pcb()
    with open(os.path.join(OUT, 'HSR.kicad_pcb'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(pcb + '\n')

    with open(os.path.join(OUT, 'HSR.kicad_pro'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(pro)

    print('生成完成 →', OUT)


if __name__ == '__main__':
    main()
