# HA Smart Remote 1.0（HSR 经典版固件）

> 本目录 `hsr/` 收纳 **固件 1.0** 的全部内容（主配置、板级、UI、HA 包、硬件接线、外壳、工具与完整说明）。
> 想找 **固件 2.0（HMP-LB01）** 或两版对照，请回到 [仓库总 README](../README.md)。

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Platform](https://img.shields.io/badge/MCU-ESP32--S3%20N16R8-red.svg)
![Framework](https://img.shields.io/badge/framework-ESPHome-1f8a70.svg)
![UI](https://img.shields.io/badge/UI-LVGL%209-2b6cb0.svg)
![Display](https://img.shields.io/badge/display-ST7796S%203.5%22-orange.svg)

一台自己攒的**可移动全屋中控屏**：3.5 英寸 SPI 触摸屏 + ESP32-S3，跑 ESPHome + LVGL 9，
本地直连 Home Assistant，出门走 MQTT，支持离线语音指令、电池供电与 3D 打印外壳。

不是开发板套壳——屏幕、触摸、功放、语音模块、电源全部按需选型自己接线，
所有引脚、初始化序列、分压参数与踩坑都写在这份仓库里。

> 界面架构参考 [HA Home Portal](https://github.com/lambilly/HA-Home-Portal)（微雪成品板方案），
> 本项目的硬件设计、屏幕驱动、语音链路与电源方案均为重做，差异见 [下文](#与-ha-home-portal-的关系)。

---

## 目录

- [特性](#特性)
- [与 HA Home Portal 的关系](#与-ha-home-portal-的关系)
- [系统架构](#系统架构)
- [硬件](#硬件)
- [快速开始](#快速开始)
- [MQTT 协议](#mqtt-协议)
- [UI 与交互](#ui-与交互)
- [通知系统](#通知系统)
- [电池与电源](#电池与电源)
- [外壳](#外壳)
- [项目结构](#项目结构)
- [开发指南](#开发指南)
- [FAQ](#faq)
- [已知限制](#已知限制)
- [安全须知](#安全须知)
- [致谢与许可](#致谢与许可)

---

## 特性

| | |
|---|---|
| **常亮常驻** | 锂电池 + IP5407 充放一体，拔线可用；背光 PWM 调光，支持熄屏与触摸唤醒 |
| **多页交互** | 16 个在用 LVGL 页面（另 1 个环境页预留）：2×3 六宫格首页 → 二级功能页 → 三级设备详情，页间无卡顿切换 |
| **双通道控制** | 局域网 Native API（低延迟，无客户端不强制重启）+ MQTT（出门在外可用），断网不影响本地触控 |
| **离线语音** | 天问 ASR-PRO 本地识别，唤醒词与指令词不出模块，识别结果经 UART 进屏再上行 HA；每条指令本地「嘀」一声反馈 |
| **通知中心** | 8 槽环形缓冲，逐条翻看才消未读，未读按实际未读槽位重算；UTF-8 安全截断，不切半个汉字 |
| **电量显示** | BAT+ 电阻分压进 ADC1，固件换算百分比并按电压分四档配色 |
| **全开源外壳** | 对扣式结构，STL + Python 参数化生成脚本，MJF PA12 可直接下单 |
| **零硬编码** | HA 侧实体全部走通用占位符，换一套家居环境只改一张表 |

---

## 与 HA Home Portal 的关系

两者面向同一件事——把一块小屏挂在墙上当全屋简控入口——但实现路线完全不同：

| 维度 | HA Home Portal | 本项目（HA Smart Remote） |
|---|---|---|
| 硬件形态 | 微雪（Waveshare）ESP32-S3 显示开发板，屏 / 触摸 / 电源一体，开箱即用 | **自组模块**：ESP32-S3 N16R8 核心板 + ST7796S 屏 + FT6336U 触摸 + MAX98357A 功放 + 天问 ASR-PRO + IP5407 电源，逐件选型、可单独换件 |
| 屏幕驱动 | 板载屏配厂商现成驱动 | **ST7796S SPI 屏**，320×480 竖装经 `rotation: 270` 横用；40MHz SPI、手写 20 条初始化序列、GPIO15 背光 PWM、`invert_colors` 与 `color_order` 按实际屏批次调校 |
| 触摸 | 板载触摸，参数固定 | FT6336U 独立 I2C 挂载（0x38），400kHz 采样 100Hz，`mirror_x` 与屏幕方向对齐 |
| 语音 | 无，纯触屏 | **新增天问 ASR-PRO 离线语音**：UART 收行文本，唤醒/切页/熄屏本地处理，设备控制指令转发 HA，固件不写死实体 ID |
| 电源 | USB 供电 | **IP5407 锂电充放一体**，边充边放电源路径管理；BAT+ 经 100k/100k 分压 + 104 电容进 GPIO4 |
| 电量 | 无采样 | ADC1 采样 + 滑动平均，电压→百分比换算，四档图标配色 |
| 通知 | 单一最新消息 | 8 槽环形缓冲 + 已读标记 + 逐条翻看消未读 |
| 外壳 | 官方件 | 自绘对扣式外壳，STL 与生成脚本开源 |

因为屏和触摸都是自己接的，**换屏只需改 `board/board_hsr.yaml` 的引脚与初始化序列**，UI 层不用动；
因为多了 ASR，语音走独立 MQTT 主题（`cmd/asr`、`asr`），不占用触摸交互链路。

---

## 系统架构

```
                    ┌──────────────────────────────┐
   手机 / 平板 ────▶ │  Home Assistant              │
   （Lovelace）      │  ├ packages/hsr_*.yaml       │
                    │  ├ automation / script / TTS │
                    │  └ Node-RED（语音 / 场景反馈） │
                    └───────┬──────────────┬───────┘
                    Native  │              │  MQTT (QoS1)
                     API    │              │  esphome/ha-smart-remote/{cmd,state}
                            ▼              ▼
                    ┌──────────────────────────────┐
                    │  ESP32-S3 N16R8              │
                    │  ESPHome + LVGL 9            │
                    │  ├ 16 个在用页面 / 状态签名闸门│
                    │  ├ 8 槽通知环形缓冲           │
                    │  └ 1s 巡检（时钟/电池/熄屏）  │
                    └──┬────────┬────────┬─────────┘
              SPI 40MHz│   I2C  │  I2S   │ UART 115200
                       ▼        ▼        ▼         ▼
                  ST7796S   FT6336U  MAX98357A  ASR-PRO
                   3.5"      触摸     功放+喇叭   离线语音
                       │
                  GPIO4 ADC1 ← BAT+ 100k/100k 分压
```

分层职责：

| 层 | 位置 | 职责 |
|---|---|---|
| 入口 | `ha-smart-remote.yaml` | substitutions、packages 组装、MQTT 通道、globals、脚本、传感器 |
| 硬件 | `board/board_hsr.yaml` | ESP32 / PSRAM / SPI / I2C / 显示 / 触摸 / 音频 / LVGL 全局 |
| 语音 | 主配置 `uart` + `asr_*` | 串口按行收指令、唤醒点屏、切页、转发 |
| UI | `ui_ha_smart_remote/page_*.yaml` | 16 个在用页面（+1 预留）；`ui_common.yaml` 承担 1s 巡检 |
| 数据 | `include/*.h` | 通知环形缓冲、全量中文字形码表 |
| HA 侧 | `ha/*.yaml` | 数据帧推送、控制桥、通知桥、在线监测、TTS、手机卡片 |

设计取舍：

- **单一数据帧**：所有页面字段压进 `cmd/frame` 一个平铺 JSON，5s 一推，避免每页一个主题带来的订阅爆炸
- **状态签名闸门**：刷新前先算值签名，未变化不写 LVGL——否则每秒重绘会和触摸抢 SPI，表现为点击迟滞
- **离屏复用**：`hsr_current_page` 标记当前页，各页 interval 只在可见时刷新
- **熄屏只关背光**：不进 light-sleep，触摸立即唤醒，避免唤醒延迟与 WiFi 重连
- **PSRAM 缓冲**：LVGL `buffer_size: 12%`，单次 flush 从 ~15ms 降到 ~7ms
- **传感器错峰**：WiFi / 内存 / 循环耗时等慢变量分散到不同周期，避免同帧上报尖峰

---

## 硬件

### 规格

| 项目 | 型号 / 参数 |
|---|---|
| MCU | ESP32-S3 N16R8（16MB Flash + 8MB octal PSRAM @80MHz） |
| 屏幕 | 3.5″ ST7796S，320×480，SPI 40MHz，横用 480×320 |
| 触摸 | FT6336U 电容触摸，I2C 0x38，100Hz 采样 |
| 音频 | MAX98357A I2S 数字功放 + 4Ω 3W 喇叭，48kHz / 16bit / mono |
| 语音 | 天问 ASR-PRO 离线语音模块，UART 115200 |
| 电源 | IP5407 充电 + 升压一体模块，锂电供电，边充边放 |
| 背光 | GPIO15 LEDC PWM 20kHz |
| 外壳 | 对扣式 60.1 × 102.6 × 33.0 mm，M2×9.5 自攻 ×4 |

### 引脚分配

| 功能 | 引脚 | 备注 |
|---|---|---|
| SPI CLK / MOSI / MISO | GPIO12 / GPIO11 / GPIO13 | 40MHz |
| 屏 CS / DC / RST | GPIO10 / GPIO9 / GPIO8 | — |
| 背光 | GPIO15 | 20kHz PWM，低电平亮 |
| 触摸 SCL / SDA / RST | GPIO6 / GPIO7 / GPIO5 | 400kHz，地址 0x38 |
| I2S BCLK / LRC / DIN | GPIO39 / GPIO40 / GPIO41 | 功放 SD 接 GPIO21 |
| ASR RX / TX | GPIO17 / GPIO18 | 交叉接模块 PB5/PB6 |
| ASR 唤醒 | GPIO16 | 可选，不接不影响 |
| 电池采样 | GPIO4 | ADC1，12dB 衰减 |
| USB 插入检测 | GPIO3 | 预留，当前未启用 |

### 引脚红线（勿改）

- **GPIO35 / 36 / 37**：octal PSRAM 专用，占用即无法启动
- **GPIO19 / 20**：USB D-/D+，接外设会掉枚举
- **GPIO0 / 3 / 45 / 46**：strapping 脚，上电电平决定启动模式
- **GPIO43 / 44**：UART0 日志口
- **GPIO38 / 48**：板载 WS2812，I2S 位流会把它误点亮
- **ADC 只能用 GPIO1–4**：ADC2 与 WiFi 共用，联网后读数不可用

完整物理接线（系统框图 / 电源树 / 屏幕 14 针 / 音频 / ASR / 电池分压 / 自检 / BOM）：

**[`hardware/HSR硬件接线总图.html`](hardware/HSR硬件接线总图.html)** —— 单文件无外部依赖，浏览器打开即可，直接打印成 PDF。

ASR-PRO 接线见 [`hardware/天问ASR-PRO接线图.svg`](hardware/天问ASR-PRO接线图.svg)。

**KiCad 工程**：[`hardware/kicad/`](hardware/kicad/) —— 模块级原理图（`HSR.kicad_sch`）与底板布局（`HSR.kicad_pcb`），网表与实机引脚表一致；不想装 KiCad 可直接看 [原理图 PDF](hardware/kicad/HSR_schematic.pdf) / [PCB 预览 SVG](hardware/kicad/HSR_pcb_preview.svg)。工程由 `case/scripts/gen_kicad.py` 生成——改引脚先改生成器再重新生成，PCB 只放了元件没有布铜线，在 KiCad 里按飞线自布。

---

## 快速开始

### 前置条件

- Home Assistant 已装 **ESPHome** 与 **Mosquitto broker** 集成
- 一块 ESP32-S3 **N16R8**（16MB Flash + 8MB octal PSRAM）；N8R2 装不下字库与 LVGL 缓冲
- 硬件按接线图焊好，首次烧录需 USB 数据线

### 1. 配置凭据

```bash
cp secrets.yaml.example secrets.yaml
```

| 键 | 用途 |
|---|---|
| `wifi_ssid` / `wifi_password` | 2.4GHz WiFi（ESP32 不支持 5GHz） |
| `api_key` | Native API 加密密钥，`openssl rand -base64 32` 生成 |
| `ota_password` | OTA 升级密码 |
| `mqtt_broker` | broker 地址，`192.168.x.x` 或域名 |
| `mqtt_username` / `mqtt_password` | broker 凭据 |

`secrets.yaml` 已在 `.gitignore` 中，不会入库。

### 2. 编译烧录

**HA 应用内**：设置 → 应用 → ESPHome → 新建设备 → 粘贴 `ha-smart-remote.yaml` 内容 → 安装（首次 USB，之后 OTA）。

**命令行**：

```bash
esphome run ha-smart-remote.yaml          # 编译 + 烧录
esphome compile ha-smart-remote.yaml      # 只验证编译
```

首次编译约 8–12 分钟（工具链 + 字库），之后增量 1–2 分钟。

### 3. 部署 HA 侧

把 `ha/` 下的 package 复制到 HA 的 `packages/`，并在 `configuration.yaml` 启用：

```yaml
homeassistant:
  packages: !include_dir_named packages
```

| 文件 | 用途 | 需改 |
|---|---|---|
| `hsr_display_push.yaml` | 每 5s 组装数据帧发 MQTT | **必改** SLOT 表实体 |
| `hsr_control_bridge.yaml` | 屏上行控制 → HA 服务（服务 + 实体双白名单） | **必改** `allowed_entities` |
| `hsr_display_control.yaml` | 屏幕自身设置：开关 / 亮度 / 熄屏超时 / 自动熄屏 | 否 |
| `hsr_display_notify_bridge.yaml` | HA → 屏通知（脚本 / 事件桥 / notify 三条入口） | 否 |
| `hsr_display_online.yaml` | 在线状态与心跳 | 否 |
| `hsr_tts.yaml` | TTS 播报 | 可选，可换引擎 |
| `lovelace_hsr_control_card.yaml` | 手机端控制卡片 | 放 `www/`，手动加仪表盘 |

> **场景页按键链路**：回家 / 休息 / 离家三个键直接 `button.press` 调用 `button.quick_home` / `button.quick_rest` / `button.quick_leave`，由按钮触发的自动化或 Node-RED 流统一控制全屋设备并更新 `sensor.home_mode`；电视键为 `switch.tv_power` 本地 toggle；语音 / 感应为 `switch.voice_auto` / `switch.motion` 本地 toggle。场景页不直接操作灯光窗帘，避免与 NR 流程重复；控制桥白名单需包含上述实体。

### 4. 实体占位符与回填

仓库里所有环境相关实体都是**通用占位符**（`light.lg00`…`light.lg23`、`climate.ac_01`…），
`ha/` 与固件 UI 两侧同步替换，语义见 [`ha/ENTITIES.md`](ha/ENTITIES.md)。

三种落地方式：

1. **软件里直接改**：全局搜索替换 `light.lg00` 等，改完重启 HA 与重刷固件
2. **脚本回填**：本地维护一张映射表，一键生成部署目录

   ```bash
   python tools/fill_entities.py --dry-run    # 预览影响范围
   python tools/fill_entities.py              # 输出到 deploy/
   ```

3. **不替换**：缺的实体只会让对应字段显示 `--` 或按钮无响应，屏幕本身正常启动，可先跑起来再逐步接

> **重要**：`ha/` 与 `ui_ha_smart_remote/` 里的实体必须保持一致。只改一边会出现「屏上显示正常但点按钮没反应」。

### 5. 语音（可选）

1. 天问 ASR-PRO 按 [`hardware/天问ASR-PRO接线图.svg`](hardware/天问ASR-PRO接线图.svg) 接线与烧词条
2. 指令到实体的映射在 HA 自动化 / Node-RED 里维护（固件只做本地切页与转发，不写死实体）

语音反馈音由固件本地播放：ASR-PRO 每条非 idle 指令行（唤醒词、切页、控制指令）都会响一声 ding.wav，
全链路不依赖 Wi-Fi / MQTT / Node-RED，带出门一样有反馈；`cmd/ack` MQTT 主题保留为可选远程提示音入口
（payload 含 `notify` / `alarm` 时播对应音效，其余播 ding）。

指令集：`LISTEN`（唤醒）、`PAGE_HOME/NET/SYS/NOTIFY`（切页）、`SCREEN_SLEEP`（熄屏）由固件本地处理；
`LIGHT_ON/OFF`、`CURTAIN_OPEN/CLOSE/STOP`、`AC_ON/OFF`、`QUERY_WEATHER`、`QUERY_BATTERY` 转发 HA 执行。

### 6. 首次上电自检

| 现象 | 说明 |
|---|---|
| 背光不亮 | 检查 GPIO15 与 IP5407 5V 输出；`restore_mode: ALWAYS_OFF` 时由 LVGL 启动后点亮 |
| 白屏 / 花屏 | 多半是 `init_sequence` 或 `invert_colors` / `color_order` 与本批屏不符 |
| 触摸位置偏移 | 调 `transform.mirror_x` 与 `lvgl.rotation`，两者需匹配 |
| 屏上全 `--` | MQTT 未连上或 SLOT 表实体没替换，先在 HA 看 `sensor.ha_smart_remote_remote_heartbeat` |

---

## MQTT 协议

统一根 `esphome/ha-smart-remote`，方向由路径语义区分：`cmd/` 下行（HA → 屏），`state/` 上行（屏 → HA）。
完整字段以 `ha/hsr_display_push.yaml` 的 SLOT 表 + 主配置 `on_json_message` 为准。

| 主题 | 方向 | QoS / retain | 说明 |
|---|---|---|---|
| `cmd/frame` | ↓ | 1 / 是 | 数据帧，5s 一推，涵盖全部页面字段 |
| `cmd/notify` | ↓ | 1 / 否 | 通知，JSON `{title,message,ts}` 或纯文本 |
| `cmd/asr` | ↓ | 1 / 否 | 远程注入一条 ASR 指令文本（等同串口收到，便于测试与联动） |
| `cmd/ack` | ↓ | 1 / 否 | 远程提示音：`ding` / `notify` / `alarm`（其余值按 ding） |
| `cmd/light` | ↓ | 1 / 是 | `ON` / `OFF` 屏幕开关 |
| `cmd/bright` | ↓ | 1 / 是 | `10..100` 亮度百分比 |
| `cmd/sleep` | ↓ | 1 / 是 | `15..900` 熄屏超时（秒） |
| `cmd/autosleep` | ↓ | 1 / 是 | `ON` / `OFF` 自动熄屏总开关 |
| `state/status` | ↑ | 1 / 是 | `{"light":true,"bright":80,"sleep":60,"autosleep":true}` |
| `state/set` | ↑ | 1 / 否 | 控制请求 `{"entity","service","data"}`，经白名单校验后执行 |
| `state/heartbeat` | ↑ | 1 / 否 | 45s 心跳，HA 据此判在线 |
| `state/logs` | ↑ | 0 / 否 | 日志隧道 |
| `asr` | ↑ | 1 / 否 | ASR 识别文本原样转发 |

**数据约定**

- 数值字段发 JSON 数字；实体不可用发 `null`，屏上显示 `--`
- 三态开关：`1` 开 / `0` 关 / `null` 无此实体
- 文本字段不可用发空串或 `null`
- 新增字段必须两侧同步：`ha/hsr_display_push.yaml` 的 SLOT 表与 payload，以及主配置 `on_json_message` 里的 global

---

## UI 与交互

```
首页 home_page（2×3 六宫格，480×320）
├── 概览 overview_page ── 四键二级菜单
│                   ├── 家居 dashboard_page   家庭状态总览（成员 / 车辆 / 设备 / 能耗，文件 page_info.yaml）
│                   ├── 网络 network_page     网络 · NAS · 路由器 · 风扇
│                   ├── 系统 system_page      系统参数 · 亮度 · 语音播报
│                   └── 通知 notify_page      8 槽通知中心（上一条 / 下一条）
├── 场景 scene_page    3×2 六键：回家 / 休息 / 离家 / 电视 / 语音 / 感应
├── 音乐 music_menu_page ── 二级菜单（两个竖形键）
│                   ├── 客厅音乐 music_page   播放控制 + 音量 + 播报（绿色系）
│                   └── 书房音响 audio_page   播放控制 + 音量 + 播报（粉色系）
├── 空调 climate_page  → climate_detail_page（客厅 / 主卧 / 次卧 / 书房四台复用一页）
├── 灯光 light_page    → light_detail_page（六房间主灯 + 24 盏独立灯）
└── 窗帘 curtain_page  → curtain_detail_page（六路窗帘 + 晾衣架）
```

> `page_env.yaml`（温湿度 / PM2.5 / 能耗）页面已实现但当前**未挂入口**，需要时可从概览或首页加一个按键接入。

### 设计规范

| 项 | 值 |
|---|---|
| 画布 | 480×320（屏 320×480 + `rotation: 270`） |
| 首页卡片 | 146×126，列 x = 10 / 167 / 324，行 y = 52 / 186 |
| 卡片顶线 | 116×4 圆角 2，颜色随功能 |
| 图标 | MDI 44px，卡片 center y = −6；名称 16px，center y = 34 |
| 概览四键 | 109×248 竖向长条，顶部 4px 色线 + 图标 + 居中文字 |
| 字体 | `hsr_font_small` 12 / `medium` 16 / `large` 20 / `notify` 12；数字另有 20/32/48/64/120 |
| 页面标题 | 返回箭头右侧 x=68 y=14，颜色与该页主色一致 |

**页面主色**：概览黄 `FFD54F` / 场景绿 `59D98B` / 客厅音乐绿 `59D98B` / 书房音响粉 `FF7EB3` / 空调蓝 `4FC3F7` / 灯光橙 `FFA726` / 窗帘紫 `B39DFF`。

**概览内四键**：家居粉 `FF7EB3` / 网络绿 `59D98B` / 系统紫 `B39DFF` / 通知橙 `FFA726`。

**场景六键**：回家橙 `FFA726` / 感应黄 `FFD54F` / 语音青 `4FD8FA` / 电视绿 `59D98B` / 休息紫 `B39DFF` / 离家红 `FF5252`。

三级页返回箭头与标题同色联动。

### 交互细节

- 每次触摸刷新无操作计时基准，避免「按返回立刻被超时弹回」
- 无操作超时自动回首页；熄屏状态下任意触摸先亮屏，不触发按键
- 按键按下用 palette 变色反馈，不用动画，省 SPI 带宽
- 离线设备图标置灰，数据位显示 `--`
- **空调三级页**：模式 / 温度 / 风速（静音 `silent`、低、中、高）/ 提示音开关 / 屏显开关；选中的卡片与两级页仅图标与横线随模式变色，卡片背景与边框保持静态，避免整卡闪烁
- **音乐二级菜单**：客厅音乐（绿色 0x59D98B）与书房音响（粉色 0xFF7EB3）两个竖形键，封面块图标与二级键一致

---

## 通知系统

`include/hsr_notify_store.h` 实现 8 槽环形缓冲，设计目标是「不丢、不重、不乱码、不抢主线程」：

| 机制 | 实现 |
|---|---|
| 存储 | 8 个固定槽位，`head` 指向下一个写入位置，满了覆盖最旧 |
| 去重 | 标题 + 正文 + 时间戳哈希比对，重复推送不占新槽 |
| 截断 | 按 UTF-8 字节边界回退，绝不切出半个汉字；单条正文上限 3500B（MQTT 缓冲 4096） |
| 未读 | 每条带 `read` 标记；**翻到该条才置已读**，进页不清零；`recalc_unread()` 按实际未读槽位重算（上限 8） |
| 刷新 | `rev` 内容版本号，页面只在变化时重绘 label，避免每秒 12 次 `lv_label_set_text` |
| 线程 | 写入（MQTT 回调）与读取（1s 巡检）都在主线程，无锁 |

```cpp
// 概览页未读数 = 实际未读条数，翻页调用 mark_read(i) 后 recalc_unread()
struct Slot { std::string title, msg; uint32_t ts; bool read = false; };
```

空态显示 `0 / 0  未读 0`，不会出现 `1 / 0`。

---

## 电池与电源

IP5407 是充放一体模块，**没有 I2C 电量计**（这点和 IP5306 不同），因此只能从 BAT+ 取模拟电压：

```
BAT+ ──[100k 1%]──┬──[100k 1%]── GND
                  │
                  ├──[104 电容]── GND
                  │
               GPIO4 (ADC1, 12dB 衰减)
```

**为什么是 100k/100k**：分压比 2:1，4.2V 满电落到 2.1V，落在 12dB 衰减的线性区中段；
阻值取 100k 而不是 10k，是为了把常态漏电流压到 ~21µA（10k 方案约 210µA，长期待机不可接受）。
代价是源阻抗升到 50k，配 104 电容（0.1µF）时间常数约 5ms，足够滤掉采样瞬间的开关噪声。

| 项 | 值 |
|---|---|
| 换算 | `pct = clamp(round((V − 3.3) × 90 / 0.7), 3, 100)`，3.3V→0%，4.0V→90% |
| 滤波 | `sliding_window_moving_average` 窗口 5，30s 采样一次 |
| 图标分档 | ≥4.0V 绿 / ≥3.5V 白 / ≥3.3V 黄 / 更低 红 |
| 实体 | `sensor.ha_smart_remote_remote_battery_voltage`（V） |

**精度说明**：电阻 1% 公差 + ADC 无出厂校准 + 大电流时电池内阻压降，实测误差约 ±5%。
百分比是线性近似，不对应真实放电曲线——想看准确 SOC 应换 INA226 这类专用电量计（本项目未采用，见 [已知限制](#已知限制)）。

**满电判断**：锂电满电不是「电压到 4.2V」，而是 CV 阶段电流降到截止值；静置后回落到 4.15–4.18V 属正常。
所以电量不会长期停在 100%。

---

## 外壳

对扣式结构，前后壳四角 M2×9.5 自攻螺丝固定，尺寸 60.1 × 102.6 × 33.0 mm。

- **成品 STL**：[`case/02_v2_fixes/`](case/02_v2_fixes/) —— `front_v2.stl` + `rear_v2.stl`，下单直接给这两份
- **剖面预览**：同目录三张 PNG（天线让位槽 / 窗口沿口 / 螺丝通道）
- **参数化生成器**：[`case/scripts/build_v5.py`](case/scripts/build_v5.py)（Python + trimesh + shapely）

v2 相对已打印回货的 v1 改动：窗口沿口加厚（消除翘边）、Type-C 孔位下移修正、ESP32-S3 天线让位槽。
生成器需要 v1 作为几何源（体积大未随仓库提供），脚本头部有说明；只想打印不必跑生成器。

---

## 项目结构

以下为 `hsr/` 目录内部（与固件 2.0 的 `hmp-lb01/` 互不覆盖；硬件资料两版共用）：

```
hsr/
  README.md                 本文件（固件 1.0 完整说明）
ha-smart-remote.yaml      主配置（ESPHome 入口：MQTT / globals / 脚本 / ASR）
secrets.yaml.example      凭据模板
board/board_hsr.yaml      板级：ESP32 / PSRAM / SPI / I2C / 显示 / 触摸 / 音频 / LVGL
ui_ha_smart_remote/
  fonts.yaml              字体与 MDI 图标字形表
  ui_common.yaml          1s 巡检：时钟 / 天气 / 电池 / 音量 / 高亮 / 熄屏 / 无操作归位
  page_home.yaml          首页六宫格 + 顶栏
  page_overview.yaml      概览四键
  page_scene.yaml         场景 3×2 六键（回家 / 休息 / 离家 / 电视 / 语音 / 感应）
  page_music_menu.yaml    音乐二级菜单（客厅音乐 / 书房音响）
  page_music.yaml         客厅音乐三级页（绿色系）
  page_audio.yaml         书房音响三级页（粉色系）
  page_light|curtain|climate.yaml                    二级功能页 + 三级详情页
  page_env.yaml                                      环境页（已实现，暂未挂入口）
  page_info|network|system|notify.yaml               信息类页面（page_info 内为 dashboard_page）
include/
  hsr_notify_store.h      8 槽通知环形缓冲
  hsr_charset.h           全量中文字形码表
ha/                       HA packages（占位符版）+ 实体语义说明
hardware/                 接线总图 HTML、ASR-PRO 接线图 SVG、KiCad 工程
case/                     3D 外壳：STL / 剖面图 / 生成脚本
sounds/                   提示音：ding（唤醒/默认反馈）/ notify（通知）/ alarm（告警）
fonts/                    中文字体与 MDI 图标字体
tools/                    脱密扫描、id/页面静态校验、实体回填
```

---

## 开发指南

### 命名约定

| 范围 | 前缀 | 示例 |
|---|---|---|
| 设备名 / MQTT 根 | `ha-smart-remote` | `esphome/ha-smart-remote` |
| 内部标识（全局变量 / 脚本 / 传感器 / HA 包） | `hsr_` | `hsr_current_page`、`hsr_notify_store.h` |
| 页面 id | 功能名 + `_page` | `light_page`、`light_detail_page` |
| 字体 | `hsr_font_*` | `hsr_font_medium`（16px） |
| MDI 图标 | `mdi_icons_*` | `mdi_icons_20` / `_36` / `_44` |

### 新增一个数据字段

1. `ha/hsr_display_push.yaml`：SLOT 表加键 → payload dict 加同名键
2. `ha-smart-remote.yaml`：`globals` 声明同名 global → `on_json_message` lambda 解析
3. 目标页面 lambda 里读该 global 并写入 label
4. 跑 `python tools/check_ids.py` 确认 `id()` 都有定义

### 新增一个页面

1. 新建 `ui_ha_smart_remote/page_xxx.yaml`，定义 `lvgl: pages: - id: xxx_page`
2. 主配置 `packages` 里 `!include` 进来
3. 入口按钮 `on_click: lvgl.page.show: xxx_page`；返回按钮指回上级页
4. 加页面标题 label（align `TOP_LEFT`，x=68 y=14）与同色返回箭头
5. 跑 `python tools/check_pages.py` 确认跳转目标都存在

### 静态校验工具

项目不在本机编译（Windows 下耗时长且不可靠），改动后先跑静态检查，再在 HA 侧编译：

```bash
# 以下命令在 hsr/ 目录下执行（check_sensitive.py 从仓库根扫描两版）
python tools/check_ids.py         # id() 引用是否都有定义 + 重复 YAML 键
python tools/check_pages.py       # 页面定义与 lvgl.page.show 目标是否对得上
python tools/check_sensitive.py   # 提交前扫描：IP / 凭据 / 设备序列号 / 本地路径
python tools/fill_entities.py     # 占位符回填成真实实体，输出到 deploy/
```

`check_*.py` 只做静态分析，不连设备；`fill_entities.py --dry-run` 可先看影响范围。

---

## FAQ

**Q：屏亮但全白，或颜色反相。**
ST7796S 不同批次面板的 `invert_colors` 与 `color_order` 不一致。先试 `invert_colors: true/false`，
再试 `color_order: bgr/rgb`，四组组合必有一组正确；改完需重新编译（显示配置不进 OTA 缓存）。

**Q：触摸能用但位置偏一格或反方向。**
`display.transform.mirror_x` 与 `lvgl.rotation` 必须匹配。横用（480×320）时 rotation 270 + mirror_x true 是本项目验证过的组合。

**Q：通知页显示 `1 / 0`。**
已在 `page_notify.yaml` 修复：`count == 0` 时直接输出 `0 / 0  未读 0`，不再走 `1 / count` 的取模。

**Q：翻过通知了，未读数还是不消。**
设计如此。未读只在**翻到那一条**时置已读，进入页面不清零——否则「看了一眼没读完」会全部标成已读。

**Q：电量百分比不准 / 一直不变。**
分压电阻用 1% 精度；ADC 无校准，误差 ±5%；大电流时内阻压降会让读数偏低。
30s 采样 + 5 点平均已经滤掉瞬时抖动，若长期偏差可用万用表实测两点做线性修正。

**Q：编译报内存不足 / 启动后反复重启。**
必须 N16R8（16MB Flash + 8MB octal PSRAM）。检查 `psram.mode: octal`、`flash_size: 16MB`，
以及 I2S mixer 的 `task_stack_in_psram: true`。

**Q：屏上全是 `--`，MQTT 主题也收到了。**
SLOT 表实体没替换或实体名拼错。占位符 `light.lg00` 在真实 HA 里不存在，模板求值为 `null`，屏上就显示 `--`。

**Q：按键有反馈但设备不动。**
`hsr_control_bridge.yaml` 的双白名单拦截了。把目标实体加进 `allowed_entities`，服务不用改。

**Q：语音没反应。**
依次查：模块 5V 与共地、波特率 115200、串口交叉（PB5→GPIO17 / PB6→GPIO18）、
词条行尾必须是 `\r`。串口日志里能看到 `ASR CMD: xxx` 说明链路通了。

**Q：空调三级页静音风速点了没反应。**
Midea 集成里静音风速的取值是 `silent`（不是 `quiet`），固件已按 `silent` 下发；若换其它品牌空调，改 `page_climate.yaml` 的 `FMS` 表即可。

**Q：为什么语音每条指令都有「嘀」声？**
这是刻意设计：ASR-PRO 每条非 idle 指令行（含唤醒、切页、设备控制）都在固件本地播 `ding.wav`，
不依赖网络与后端；远程提示音走 `cmd/ack`，可播 `notify` / `alarm`。

---

## 已知限制

- **电量是线性近似**，不贴合真实放电曲线；没有库仑计，深度放电时百分比会提前掉到低位
- **通知不持久化**，重启即清空（8 槽全在 RAM，写 flash 会磨损且拖慢启动）
- **无断网缓存**：HA 掉线时界面保留最后一帧数据，不显示「离线」角标（仅设备级图标置灰）
- **仅中文界面**，字库是预生成码表，换语言需重新生成 `hsr_charset.h`
- **语音指令集固定**：改词条要在 ASR-PRO 侧重新烧录，固件只认约定字符串
- **亮度手动**：无环境光传感器，不自动调节
- **单屏单实例**：MQTT 根写死在 substitutions，同网多屏需各自改根与设备名

## 路线图

- [ ] 电池电压 → 百分比改为分段曲线校准，替代线性近似
- [ ] 通知落盘（NVS 环形区），重启保留最近 8 条
- [ ] HA 离线角标 + 自动重连提示
- [ ] 环境光自动亮度（I2C 光照传感器接入）
- [ ] 屏幕旋转/横竖切换的运行时配置

---

## 安全须知

- 涉及 **220V 取电、锂电池与长期充电**：接线与外壳开孔务必断电操作；分压电阻与电容焊牢，避免 ADC 悬空误判电量
- **不要让 1883 端口裸奔公网**：MQTT 开用户名密码 + ACL，只允许屏的账号读写 `esphome/ha-smart-remote/#`
- `hsr_control_bridge.yaml` 的「服务 + 实体」双白名单是最后一道闸，不要为图省事改成通配
- `secrets.yaml`、`ha/ENTITIES.local.md`、`deploy/` 都在 `.gitignore` 内，提交前跑一次 `python tools/check_sensitive.py --strict`
- 锂电池长期满电存放会加速衰减；长期不用建议放电到 50% 左右并断电

---

## 致谢与许可

- 界面架构与交互思路参考 [HA Home Portal](https://github.com/lambilly/HA-Home-Portal)，致谢原作者
- 字库与图标依赖 [LVGL](https://lvgl.io/) 与 [Material Design Icons](https://pictogrammers.com/library/mdi/)
- 串口按行读取组件：[ESPHome-UART-Read-Line-Sensor](https://github.com/MexHigh/ESPHome-UART-Read-Line-Sensor)
- 语音模块：天问 ASR-PRO

本项目以 **MIT** 许可发布，见 [LICENSE](../LICENSE)。硬件接线、外壳与固件可自由用于个人与商业项目，保留版权声明即可。

> 如果你照着做了一台，欢迎开 issue 说说你的改动——尤其是换屏型号或换了电源方案的部分。
