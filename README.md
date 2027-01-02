<div align="center">

# HA Smart Remote · HSR

**基于 ESPHome + Home Assistant 的 3.5" 可移动全屋中控屏 · 固件 1.0 / 2.0**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![MCU: ESP32-S3 N16R8](https://img.shields.io/badge/MCU-ESP32--S3%20N16R8-red.svg)](https://www.espressif.com/en/products/socs/esp32-s3)
[![Framework: ESPHome](https://img.shields.io/badge/Framework-ESPHome-1f8a70.svg)](https://esphome.io)
[![Display: ST7796S 3.5"](https://img.shields.io/badge/Display-ST7796S%203.5%22-orange.svg)]()

一台自己攒的 **3.5 英寸可移动全屋中控屏**：ESP32-S3 N16R8 + ST7796S SPI 屏 + FT6336U 触摸 + MAX98357A 功放 + 天问 ASR-PRO 离线语音 + IP5407 锂电供电，跑 ESPHome + LVGL 9，直连 Home Assistant。

</div>

> **第一次来？根目录只有两个文件夹：`hsr/` 是固件 1.0，`hmp-lb01/` 是固件 2.0。两版共用同一块硬件，选一个版本照着对应 README 做即可。**

---

## 版本总览（先看这里）

| | ⚪ **固件 1.0：`hsr/`（HSR 经典版）** | 🟢 **固件 2.0：`hmp-lb01/`（推荐）** |
|---|---|---|
| 文件夹 | [`hsr/`](hsr/) | [`hmp-lb01/`](hmp-lb01/) |
| 详细说明 | **[`hsr/README.md`](hsr/README.md)** | **[`hmp-lb01/README.md`](hmp-lb01/README.md)** |
| 主配置 | [`hsr/ha-smart-remote.yaml`](hsr/ha-smart-remote.yaml) | [`hmp-lb01/ha-mobile-panel-lb01.yaml`](hmp-lb01/ha-mobile-panel-lb01.yaml) |
| 界面 | HSR 1.0 自研 UI（16 个在用页面） | HMP 2.0.0 全套 UI（17 个 UI YAML、设置页、待机时钟、配网引导、通知中心） |
| 设备身份 | `ha-smart-remote`（单屏固定名） | `ha-mobile-panel-lb01-<mac6>`（按 MAC 区分，多屏并存） |
| MQTT 根 | `esphome/ha-smart-remote` | `esphome/ha-mobile-panel-lb01-<mac6>` |
| HA 侧包 | `hsr_*.yaml`（6 个） | `hmp_lb01_*.yaml`（4 个必需 + 2 个可选） |
| 数据帧 | 46 字段平铺 JSON | 70 字段平铺 JSON |
| 密钥 | 独立 `hsr/secrets.yaml` | 共用 HA 的 `/config/esphome/secrets.yaml`（不另建） |
| 硬件 | **完全相同**，无需改接线 | **完全相同**，无需改接线 |

**怎么选**：
- 新做一块屏、或想把旧 HSR 升到 2.0 界面 → 用 **`hmp-lb01/`**（固件 2.0，推荐）。
- 只想维持原来的 1.0 界面与原有 HA 自动化 → 用 **`hsr/`**（固件 1.0，经典版归档保留）。
- 两版设备身份与 MQTT 主题完全隔离，**可以同时刷在不同板子上并存**，互不干扰；同一块板子只能二选一，回退直接重刷另一版主配置即可。

---

## 共用硬件资料在哪里？

两版硬件完全一致，接线图、KiCad 工程、3D 外壳、字体、提示音、校验工具随 1.0 原始目录**成建制放在 `hsr/` 下**，两版共用：

- 接线总图 / ASR-PRO 接线 / KiCad：[`hsr/hardware/`](hsr/hardware/)（[接线总图 HTML](hsr/hardware/HSR硬件接线总图.html) 浏览器直接打开）
- 3D 打印外壳（STL / 剖面图 / 生成脚本）：[`hsr/case/`](hsr/case/)，推荐 [`hsr/case/02_v2_fixes/`](hsr/case/02_v2_fixes/)
- 字体、提示音、校验与实体回填工具：[`hsr/fonts/`](hsr/fonts/)、[`hsr/sounds/`](hsr/sounds/)、[`hsr/tools/`](hsr/tools/)
- 固件 2.0 自带一套独立的 `ha_mobile_panel_lb01/fonts/`、`sounds/` 与 `preview/index.html`，不会与 1.0 冲突

---

## 5 步上手（以推荐的固件 2.0 为例）

1. **看硬件**：[`hsr/hardware/HSR硬件接线总图.html`](hsr/hardware/HSR硬件接线总图.html)；外壳去 [`hsr/case/02_v2_fixes/`](hsr/case/02_v2_fixes/)。
2. **先体验界面**：双击 [`hmp-lb01/preview/index.html`](hmp-lb01/preview/index.html) —— 1:1 浏览器模拟器，不用焊板子也能点遍所有页面。
3. **准备密钥**：把 `hmp-lb01/ha_mobile_panel_lb01/secrets.yaml.example` 的内容填进 HA 的 `/config/esphome/secrets.yaml`（本项目不另建 `secrets.yaml`）。
4. **编译烧录**：HA → 设置 → 应用 → ESPHome → 新建设备 → 粘贴 [`hmp-lb01/ha-mobile-panel-lb01.yaml`](hmp-lb01/ha-mobile-panel-lb01.yaml) 内容 → 安装（首次 USB，之后 OTA）。
5. **部署 HA 包**：把 [`hmp-lb01/ha_mobile_panel_lb01/ha/`](hmp-lb01/ha_mobile_panel_lb01/ha/) 下 4 个 `hmp_lb01_*.yaml` 复制到 `/config/packages/`，按 [`hmp-lb01/README.md`](hmp-lb01/README.md) 替换实体后重载 YAML。

> 完整的实体替换、`<mac6>` 含义、通知/语音/音量排错，全部在 **[`hmp-lb01/README.md`](hmp-lb01/README.md)** 里按步骤写清楚了。
> 如果用固件 1.0，请照 **[`hsr/README.md`](hsr/README.md)** 操作。

---

## 仓库目录地图

```
README.md                       ← 你正在看的总入口（版本选择 + 快速上手）
LICENSE                         ← MIT 许可

hsr/                            ← ⚪ 固件 1.0（HSR 经典版，原根目录内容成建制迁入）
  README.md                     ← 1.0 完整说明（原 README-HSR-1.0.md）
  ha-smart-remote.yaml          ← ESPHome 主配置入口
  board/board_hsr.yaml          ← 板级硬件配置
  ui_ha_smart_remote/           ← 1.0 UI 页面 YAML
  include/                      ← 1.0 头文件（通知缓冲、字形码表）
  ha/                           ← 1.0 HA 侧 packages + 实体说明
  hardware/                     ← 两版共用：接线总图、ASR-PRO 接线、KiCad 工程
  case/                         ← 两版共用：3D 外壳 STL、剖面图、生成脚本
  fonts/ sounds/                ← 两版共用：字体与提示音
  tools/                        ← 两版共用：脱敏扫描、ID/页面校验、实体回填
  secrets.yaml.example          ← 1.0 密钥模板

hmp-lb01/                       ← 🟢 固件 2.0（推荐，独立目录）
  README.md                     ← 新手向完整部署指南
  ha-mobile-panel-lb01.yaml     ← ESPHome 主配置入口
  ha_mobile_panel_lb01/
    board/board_hmp_lb01.yaml   ← 板级：ST7796S / FT6336U / MAX98357A / 背光 / LVGL
    ui_ha_mobile_panel_lb01/    ← 17 个 UI YAML（页面、全局、字体、图片）
    include/                    ← 通知缓冲、字形码表、主题、热点、状态图标
    ha/                         ← HA 侧 packages（占位符版）+ Lovelace 卡片
    assets/ fonts/ sounds/      ← 图片 / 字体 / 提示音
    secrets.yaml.example        ← 密钥模板
  docs/                         ← 硬件说明、通知链路、页面截图
  preview/index.html            ← 1:1 浏览器 UI 模拟器（双击即开）
```

---

## 共用硬件速览

| 项目 | 型号 / 参数 |
|---|---|
| MCU | ESP32-S3 N16R8（16MB Flash + 8MB octal PSRAM） |
| 屏幕 | 3.5″ ST7796S，320×480 SPI 40MHz，横用 480×320 |
| 触摸 | FT6336U 电容触摸，I2C 0x38 |
| 音频 | MAX98357A I2S 数字功放 + 4Ω 3W 喇叭，SD=GPIO21 |
| 语音 | 天问 ASR-PRO 离线语音，UART 115200（GPIO17/18） |
| 电源 | IP5407 充放一体 + 锂电，BAT+ 100k/100k 分压 → GPIO4 |
| 背光 | GPIO15 LEDC PWM 20kHz |

**引脚红线（勿改）**：GPIO35/36/37 = octal PSRAM；GPIO19/20 = USB；GPIO0/3/45/46 = strapping；GPIO43/44 = UART0 日志；GPIO38/48 = 板载 WS2812（I2S 位流会误点亮）；ADC 只能用 GPIO1–4。

完整接线、电源树、BOM、KiCad 原理图与 PCB 见 [`hsr/hardware/`](hsr/hardware/)；外壳 STL 与生成脚本见 [`hsr/case/`](hsr/case/)。

---

## 提交前检查

```bash
python hsr/tools/check_sensitive.py --strict   # 脱敏扫描（覆盖 hsr/ 与 hmp-lb01/，IP / 凭据 / 设备序列号 / 本地路径）
cd hsr && python tools/check_ids.py            # 1.0：id() 引用是否都有定义
cd hsr && python tools/check_pages.py          # 1.0：页面跳转目标是否存在
```

`secrets.yaml`、`ha/ENTITIES.local.md`、`deploy/` 已在 `.gitignore` 中，不会入库。HA 术语沿用新版名称：**应用 / App**（旧称加载项）、**Marketplace / 市场**（旧称 HACS）。

---

## 致谢与许可

- 界面架构参考 [HA Home Portal](https://github.com/lambilly/HA-Home-Portal)；HMP-LB01 2.0 UI 基线来自 [HA Mobile Panel](https://github.com/lambilly/HA-Mobile-Panel) v2.0.0，硬件层为 HSR 实机方案。
- 字库与图标依赖 [LVGL](https://lvgl.io/) 与 [Material Design Icons](https://pictogrammers.com/library/mdi/)；串口按行读取组件 [ESPHome-UART-Read-Line-Sensor](https://github.com/MexHigh/ESPHome-UART-Read-Line-Sensor)。
- 本项目以 **MIT** 许可发布，见 [LICENSE](LICENSE)。
