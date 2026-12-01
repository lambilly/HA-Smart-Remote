# HA Smart Remote

一块 3.5 寸 SPI 触摸屏做的全屋简控屏：ESP32-S3 自组硬件 + ESPHome + LVGL，本地 UI 直连 HA，出门后走 MQTT 远程控制，支持离线语音指令与电池供电。

UI 架构（六宫格 + 二级菜单）与交互逻辑沿用 **Home Portal HA** 的设计思路；**硬件、屏幕驱动、语音与电源部分为本项目重做**，见下节。

## 与 Home Portal HA 的区别

| 维度 | Home Portal HA | 本项目 |
|---|---|---|
| 硬件形态 | 微雪（Waveshare）现成 ESP32-S3 显示开发板，屏 / 触摸 / 电源一体，拿来即用 | **自组模块**：ESP32-S3 N16R8 核心板 + ST7796S 3.5″ 屏 + FT6336U 触摸 + MAX98357A 功放 + 天问 ASR-PRO + IP5407 电源，按需选壳、可换件 |
| 屏幕驱动 | 板载屏配官方现成驱动 | **ST7796S SPI 屏**，480×320 横装（LVGL rotation 270），40MHz SPI + 手写初始化序列 + GPIO15 背光 PWM，接线与参数全部公开 |
| 语音 | 无，纯触屏 | **新增天问 ASR-PRO 离线语音**：本地识别 → UART 文本指令 → ESP32 → MQTT 上行 HA，唤醒词与指令词在模块内识别，不依赖云端 |
| 电量 | 无电池采样 | **BAT+ 100k/100k 分压进 GPIO4**（ADC1，避开与 WiFi 冲突的 ADC2），固件内建电压 → 百分比换算与图标 |
| 通知 | — | 8 槽环形缓冲，翻页才消未读，未读数与最新一条同屏 |
| 外壳 | 官方件 | 自绘对扣式外壳，STL + 生成脚本 + 设计笔记全套开源 |

因为屏和触摸都是自己接的，**换屏只需改 `board/hardware.yaml` 的 SPI 引脚与初始化序列**；因为多了 ASR，语音指令走独立 MQTT 主题，不占用触摸交互链路。

## 硬件

| 项目 | 规格 |
|---|---|
| MCU | ESP32-S3 N16R8（16MB Flash + 8MB octal PSRAM） |
| 屏幕 | 3.5 寸 ST7796S，320×480 SPI，横装 480×320（LVGL rotation 270） |
| 触摸 | FT6336U，I2C 地址 0x38 |
| 音频 | MAX98357A I2S 数字功放 + 4Ω3W 喇叭 |
| 语音 | 天问 ASR-PRO（UART GPIO17/18，唤醒 GPIO16） |
| 背光 | GPIO15，20kHz PWM |
| 供电 | IP5407 电源模块（锂电充放一体 + 5V 升压）；BAT+ 经 100k/100k 分压 + 104 电容进 GPIO4 采样电量 |

**完整物理接线图**：[`hardware/HSR硬件接线总图.html`](hardware/HSR硬件接线总图.html) —— 系统框图 + 电源树 + 屏幕/触摸/音频/语音/电池逐线对照，一页看完，可直接打印为 PDF。

引脚定义、接线与屏幕初始化序列见 [`board/hardware.yaml`](board/hardware.yaml) 与 [`hardware/硬件焊接接线指南.md`](hardware/硬件焊接接线指南.md)。ASR-PRO 的接线与指令表见 [`hardware/天问ASR-PRO接入方案.md`](hardware/天问ASR-PRO接入方案.md)。

**引脚红线**：35/36/37 = octal PSRAM；19/20 = USB；0/3/45/46 = strapping；43/44 = UART0；38/48 = 板载 WS2812（I2S 位流会误点亮）。ADC 只能用 GPIO1–4，GPIO3 留给 USB 插入检测。

### 外壳（3D 打印）

对扣式，60.1 × 102.6 × 33.0 mm，M2×9.5 自攻四角固定：

- **当前版 v2**：[`case/02_v2_fixes/`](case/02_v2_fixes/)（front/rear STL，含窗口沿口加厚、Type-C 孔位修正、ESP32-S3 天线让位槽）
- 下单副本：`case/print_order/`；版本对比图：`case/previews/`
- 生成器与建模脚本：`case/scripts/build_v5.py`、`preview_v5.py`（Python + trimesh/shapely）
- 设计参数、版本演进、改壳约束与工艺建议（MJF PA12）：[`case/NOTES.md`](case/NOTES.md)

## 快速开始

### 1. 配置凭据

```bash
cp secrets.yaml.example secrets.yaml
```

填 `wifi_ssid` / `wifi_password` / `api_key`（ESPHome 加密密钥）/ `ota_password` / `mqtt_broker` / `mqtt_username` / `mqtt_password` 等。`secrets.yaml` 已在 `.gitignore` 中，不会被提交。

`api_key` 可用 ESPHome 生成的 32 字节 base64：

```bash
openssl rand -base64 32
```

### 2. 编译烧录

在 HA 的 ESPHome 应用里新建设备 → 选 `ha-smart-remote.yaml` → 安装（首次 USB，之后 OTA）。也可用 CLI：

```bash
esphome run ha-smart-remote.yaml
```

### 3. 部署 HA 侧

把 `ha/` 里的 package 复制到 HA 的 `packages/` 目录，并在 `configuration.yaml` 启用：

```yaml
homeassistant:
  packages: !include_dir_named packages
```

| 文件 | 用途 | 是否需改 |
|---|---|---|
| `hsr_display_push.yaml` | 每 5s 组装数据帧发 MQTT | **必改** SLOT 表实体 |
| `hsr_control_bridge.yaml` | 屏上行控制请求 → HA 服务（服务 + 实体双白名单） | **必改** `allowed_entities` |
| `hsr_display_control.yaml` | 屏幕自身设置（开关 / 亮度 / 熄屏超时 / 自动熄屏） | 否 |
| `hsr_display_notify_bridge.yaml` | HA 通知 → 屏 | 否 |
| `hsr_display_online.yaml` | 在线状态 | 否 |
| `hsr_scenes.yaml` / `hsr_scripts.yaml` | 场景与脚本（回家/离家/睡眠等） | 可选 |
| `hsr_tts.yaml` | TTS 播报 | 可选，可换 TTS 引擎 |
| `lovelace_hsr_control_card.yaml` | 手机端控制卡片 | 放到 `www/`，手动加入仪表盘 |

`ha/` 里所有环境相关实体都用了**通用占位符**（`light.lg00`、`climate.ac_01`…），语义见
[`ha/ENTITIES.md`](ha/ENTITIES.md)。屏幕自身实体（`light.ha_smart_remote_remote_screen_power` 等）由固件自动生成，无需替换。

> 占位符不替换也能跑：缺的实体只会让对应字段显示 `--` 或按钮无响应，不影响屏幕启动。

### 4. 语音（可选）

导入 [`nr_flows/hsr_voice_feedback.json`](nr_flows/hsr_voice_feedback.json) 到 Node-RED 并部署，用于语音指令反馈与状态过滤；ASR 指令映射在 `hsr_scripts.yaml` / HA 自动化里改。

## 菜单结构

```
首页（2×3 六宫格）
├── 概览 ── 二级菜单（4 键，竖向长条）
│          ├── 家居 → 家庭状态总览
│          ├── 网络 → 网络 / NAS / 风扇
│          ├── 系统 → 设备信息 / 负载 / 网络参数
│          └── 通知 → 8 槽通知中心
├── 快捷（场景）
├── 音乐
├── 空调
├── 灯光
└── 窗帘
```

概览下的四个按键为横向并排的竖向长条（109×248）：顶部 4px 色线 + 图标 + 居中文字。色线/图标配色：家居粉 `FF7EB3` / 网络绿 `59D98B` / 系统紫 `B39DFF` / 通知橙 `FFA726`。

四个内容页左上角是返回箭头（点回概览），右侧同色页面标题；无操作超时后自动回家居页。

## 数据通道

统一 MQTT 根 `esphome/ha-smart-remote`：

- `cmd/frame`：HA 每 5s 推送的数据帧（retain + QoS1），涵盖全部页面字段
- `cmd/notify`：通知（QoS1，不 retain），JSON `{title,message,ts}` 或纯文本
- `cmd/light|bright|sleep|autosleep`：屏幕自身设置（retain）
- `state/status|set|heartbeat`：屏 → HA 的状态、控制请求与心跳
- `asr`：ASR-PRO 识别到的文本指令

帧字段表与实体映射见 [`ha/hsr_display_push.yaml`](ha/hsr_display_push.yaml) 顶部 SLOT 表，完整协议见 [`docs/MQTT接口.md`](docs/MQTT接口.md)。

## 目录

```
ha-smart-remote.yaml      主配置（ESPHome 入口）
secrets.yaml.example      凭据模板（复制为 secrets.yaml）
board/hardware.yaml       硬件板级配置（显示/触摸/音频/背光/ADC）
ui_ha_smart_remote/       UI 页面与公共逻辑
  fonts.yaml              字体与图标字形表
  ui_common.yaml          1s 巡检：时钟/天气/电池/音量/高亮/熄屏/无操作回家居
  page_*.yaml             14 个页面（首页/概览/快捷/音乐/空调/灯光/窗帘/环境/通知/信息…）
include/                  通知环形缓冲与字库头文件
ha/                       HA 侧 packages + 占位符说明
docs/                     架构说明、MQTT 接口
hardware/                 接线图、焊接指南、ASR 方案、屏幕规格
case/                     3D 外壳（STL / 生成脚本 / 设计笔记）
sounds/                   提示音 wav（含候选样本 trial/）
nr_flows/                 Node-RED 语音反馈流程
tools/                    脱密检查、id/页面校验、实体回填
```

## 工具

```bash
python tools/check_sensitive.py   # 提交前扫一遍：IP / 密钥 / 设备序列号 / 本地路径
python tools/check_ids.py         # id() 引用是否都有定义 + 重复 YAML 键
python tools/check_pages.py       # 页面定义与 lvgl.page.show 目标是否对得上
python tools/fill_entities.py     # 用本地映射表把占位符回填成真实实体（需 ha/ENTITIES.local.md）
```

`check_ids.py` / `check_pages.py` 只做静态校验，不连设备；`fill_entities.py` 输出到 `deploy/`（已 gitignore），不会改动仓库文件。

## 安全提示

- 本项目涉及 220V 取电、锂电池与常开充电，**接线与外壳开孔请断电操作**；电池分压电阻与电容必须焊牢，避免 ADC 引脚浮空误判。
- `ha/` 的 `hsr_control_bridge.yaml` 用「服务 + 实体」双白名单限制 MQTT 可触达的范围，不要为了省事改成通配。
- MQTT 建议启用用户名密码并限制 ACL，不要把 1883 直接暴露到公网。

## 许可

MIT，见 [LICENSE](LICENSE)。硬件接线、外壳与固件可自由用于个人与商业项目，保留版权声明即可。UI 架构参考 Home Portal HA，致谢原作者。
