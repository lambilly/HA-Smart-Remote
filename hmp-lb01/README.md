# HMP-LB01 2.0 固件（安装在 HSR 硬件上）

> **一句话**：硬件一字不改，把 [HA Mobile Panel v2.0.0](https://github.com/lambilly/HA-Mobile-Panel) 的全套界面搬到 HSR 这块 3.5 寸屏上，并新建一个独立设备身份，与旧 HSR 1.0 互不冲突。

- 固件版本：`v2.0.0-R5`
- 主配置：[`ha-mobile-panel-lb01.yaml`](ha-mobile-panel-lb01.yaml)
- 板级配置：[`ha_mobile_panel_lb01/board/board_hmp_lb01.yaml`](ha_mobile_panel_lb01/board/board_hmp_lb01.yaml)
- 浏览器预览：双击 [`preview/index.html`](preview/index.html)（不用焊板即可看全部页面）

仓库总入口与版本对比见 [顶层 README](../README.md)；旧版 1.0（HSR 经典版）说明见 [`hsr/README.md`](../hsr/README.md)。

---

## 0. 先弄清楚两件事

### ① 硬件完全一样

沿用 HSR 实机板：**ESP32-S3 N16R8 + ST7796S SPI 屏 + FT6336U 触摸 + MAX98357A 功放（SD=GPIO21）+ ASR-PRO + IP5407 锂电**。接线与外壳直接照仓库共用的 [`hsr/hardware/`](../hsr/hardware/) 与 [`hsr/case/`](../hsr/case/)，不需要改任何焊线。

### ② 设备身份是「新建」的，不是覆盖旧 HSR

| 项 | 值 | 怎么来的 |
|---|---|---|
| 设备名 | `ha-mobile-panel-lb01-<mac6>` | 开机自动读本机 MAC 后 6 位并追加 |
| 配网热点 | `HMP-LB01 Hotspot <mac6>`，密码 `hmp12345` | 连上后浏览器打开 `192.168.4.1` |
| MQTT 设备名 | `HMP-LB01 MQTT <mac6>` | 同上 |
| MQTT 根 | `esphome/ha-mobile-panel-lb01-<mac6>` | 下行 `cmd/*`、上行 `state/*` |
| HA 发现前缀 | `hmp_lb01_mqtt_<mac6>_*` / `hmp_lb01_panel_*` | 自动在 HA 生成在线/心跳/音量等实体 |

`<mac6>` = 这块板子 **MAC 地址后 6 位小写十六进制**，例如 `a1b2c3`。查法三选一：
1. 屏上「设置 → 硬件信息」末行直接显示 MAC 与设备编号；
2. 配网热点名 `HMP-LB01 Hotspot xxxxxx` 的 `xxxxxx`；
3. HA → 设置 → 应用 → ESPHome → 对应设备 → 查看日志/MAC。

> 因为每台板子的 MAC 天然不同，**多台 HMP-LB01 可以同时在线互不覆盖**，也可以和旧 HSR 1.0 并存。

---

## 1. 快速开始

### 前置条件

- HA 已装 **ESPHome** 与 **Mosquitto broker** 应用（新版界面叫「应用 / App」）
- 一块按 HSR 接线图焊好的 **ESP32-S3 N16R8**（N8R2 装不下字库与 LVGL 缓冲）
- 首次烧录需要 USB 数据线，之后可 OTA

### 步骤 1：密钥（共用 HA 侧，不另建 secrets.yaml）

编辑 HA 的 `/config/esphome/secrets.yaml`，确保包含以下键（模板见 [`ha_mobile_panel_lb01/secrets.yaml.example`](ha_mobile_panel_lb01/secrets.yaml.example)）：

| 键 | 用途 |
|---|---|
| `api_key` | Native API 加密密钥 |
| `mqtt_broker` | MQTT broker 地址（`192.168.x.x` 或域名） |
| `mqtt_port` | 一般 `1883` |
| `mqtt_username` / `mqtt_password` | broker 凭据 |

> 本项目**不需要**在项目目录里放 `secrets.yaml`，直接复用 `/config/esphome/secrets.yaml` 即可。

### 步骤 2：编译烧录

**HA 应用内（推荐给初学者）**：设置 → 应用 → ESPHome → 新建设备 → 粘贴 [`ha-mobile-panel-lb01.yaml`](ha-mobile-panel-lb01.yaml) 全文 → 保存 → 安装 → 首次选「USB 串口」，之后选「OTA」。

**命令行**：

```bash
esphome compile ha-mobile-panel-lb01.yaml   # 只验证编译
esphome run ha-mobile-panel-lb01.yaml       # 编译并烧录
```

首次编译约 8–12 分钟（工具链 + 字库），之后增量 1–2 分钟。

### 步骤 3：首次配网

上电后屏幕进入配网引导页，手机连热点 `HMP-LB01 Hotspot <mac6>`（密码 `hmp12345`），浏览器打开 `192.168.4.1`，填家里 **2.4GHz** WiFi（ESP32 不支持 5GHz）。WiFi 凭据写入 NVS，重启后自动连回。

### 步骤 4：部署 HA 侧包

把下面 **4 个必需文件**从 [`ha_mobile_panel_lb01/ha/`](ha_mobile_panel_lb01/ha/) 复制到 HA 的 `/config/packages/`：

| 文件 | 作用 | 是否需要改 |
|---|---|---|
| `hmp_lb01_display_push.yaml` | 每 5s 组装 70 字段数据帧推 MQTT | **必改**：SLOT 表的实体名 |
| `hmp_lb01_control_bridge.yaml` | 屏上按键 → HA 服务（服务 + 实体双白名单） | **必改**：`allowed_entities` |
| `hmp_lb01_display_notify_bridge.yaml` | HA → 屏通知（脚本 / 事件桥） | 一般不用改 |
| `hmp_lb01_tts.yaml` | TTS 播报入口 | 把 `<mac6>` 换成实机 mac6 |

另有 2 个可选文件：**不要**直接放进 `packages/`：
- `hmp_lb01_notify_latest_sensor.yaml`：通知模板传感器（若 `template.yaml` 已有 `sensor.zui_xin_tong_zhi` 可直接复用）
- `lovelace_hmp_lb01_control_card.yaml`：手机端控制卡片，放 `www/` 后手动加仪表盘，并把 `<mac6>` 换成实机 mac6

确认 `configuration.yaml` 已启用 packages：

```yaml
homeassistant:
  packages: !include_dir_named packages
```

改完在 开发者工具 → YAML → 重载，或重启 HA（按你自己的节奏）。

### 步骤 5：替换成你自己的实体

仓库里的 HA 包使用**通用占位符**（`light.lg00`…`light.lg13`、`cover.curtain_01`…、`climate.ac_01`…、`sensor.ac_01_temperature`…），同时 UI 页面里也有同名的实体列表。

> **重要**：`ha_mobile_panel_lb01/ha/` 与 `ha_mobile_panel_lb01/ui_ha_mobile_panel_lb01/` 两侧的实体必须**同步一致**。只改一边会出现「屏上显示正常但点按钮没反应」。

做法：在 HA 的「开发者工具 → 状态」里找到你自己的实体 ID，全局搜索替换占位符即可；缺的实体显示 `--`，不影响屏幕启动，可以先跑起来再慢慢接。

### 步骤 6：打开声音

固件默认 `hmp_voice_sound=true`（语音识别提示音开），`hmp_touch_sound=false`、`hmp_notify_sound=false`（触摸反馈音与通知提示音默认关）。到屏上 **设置 → 声音** 把需要的开关打开，系统音量默认 75%，与 HA 实体 `media_player.ha_mobile_panel_lb01_<mac6>_speaker` **双向同步**（在 HA 改音量，屏上滑块跟着动；拖屏上滑块，HA 实体也跟着变）。

---

## 2. MQTT 主题速查

根主题 `esphome/ha-mobile-panel-lb01-<mac6>`，方向由路径语义区分：

| 主题 | 方向 | QoS / retain | 说明 |
|---|---|---|---|
| `cmd/frame` | ↓ | 1 / 是 | 70 字段数据帧，5s 一推 |
| `cmd/notify` | ↓ | 1 / 否 | 通知 JSON，**必须带 `"mac":"<mac6>"`**，固件校验不符则丢弃 |
| `cmd/ack` | ↓ | 1 / 否 | 远程提示音：`notify` / `alarm` / 其他按 ding |
| `cmd/asr` | ↓ | 1 / 否 | 远程注入一条 ASR 指令文本 |
| `state/set` | ↑ | 1 / 否 | 屏上控制请求，经 HA 包双白名单校验后执行 |
| `state/heartbeat` | ↑ | 1 / 否 | 30s 心跳，HA 据此判在线 |
| `state/logs` | ↑ | 0 / 否 | 日志隧道 |
| `asr` | ↑ | 1 / 否 | ASR 识别文本原样转发 |

**推荐发通知的方式**：不要手拼 MQTT 主题，直接调用已部署的 `script.hmp_lb01_notify_to_screen`（字段 `title` / `message`），或触发事件 `hmp_lb01_notify` / `hmp_lb01_screen_notify`。包内会自动枚举在线设备的 mac6 并补上 `mac` 字段，多台屏也能一次推到位。

命令行测试（把 `<mac6>` 换成实机值）：

```bash
mosquitto_pub -h <broker> -u <user> -P <pass> -q 1 \
  -t "esphome/ha-mobile-panel-lb01-<mac6>/cmd/notify" \
  -m '{"mac":"<mac6>","title":"测试通知","message":"来自命令行的测试"}'
```

---

## 3. 声音链路（常见问题）

MAX98357A 的 **SD = GPIO21 低电平关断**。固件新增 `switch.hmp_amp_sd` 与 1s 巡检：播放时拉高 SD、停播 3s 后拉低，短提示音主动开功放，避免漏响或长期静态噪声。

| 声音 | 对应开关 | 说明 |
|---|---|---|
| 触摸反馈音 | `hmp_touch_sound`（默认关） | 点按键的「嘀」声 |
| 语音识别提示音 | `hmp_voice_sound`（默认开） | ASR-PRO 收到指令时的「嘀」声 |
| 通知提示音 | `hmp_notify_sound`（默认关） | 通知 / 警报到达时响 |
| TTS / 语音播报 | — | HA 调 `script.hmp_lb01_tts_speak`，默认播到 `media_player.ha_mobile_panel_lb01_<mac6>_speaker` |

**全无声排查顺序**：
1. 屏上「设置 → 声音」三个开关是否打开、音量是否 > 0；
2. HA 里 `media_player.ha_mobile_panel_lb01_<mac6>_speaker` 是否存在、音量是否 > 0；
3. 查 GPIO21 接线（SD 脚）与喇叭；
4. `hmp_lb01_tts.yaml` 的默认 `media_player` 是否填入了正确的 `<mac6>`。

---

## 4. 目录结构

```
hmp-lb01/
  ha-mobile-panel-lb01.yaml          ESPHome 入口：身份 / MQTT / globals / 脚本 / 音频 / ASR / 电池
  ha_mobile_panel_lb01/
    board/board_hmp_lb01.yaml        板级硬件：SPI / 显示 / 触摸 / 背光 / LVGL 缓冲
    ui_ha_mobile_panel_lb01/         17 个 UI YAML：首页、设置、通知、配网、待机、各功能页
    include/                         hmp_lb01_*.h：通知缓冲、字形码表、主题、热点、状态图标
    ha/                              HA 侧 packages（占位符版）+ 可选 Lovelace 卡片
    assets/ fonts/ sounds/           图片 / 字体 / 提示音
    components/uart_read_line_sensor/ ASR 串口按行读取组件
    secrets.yaml.example             密钥模板
  docs/                              硬件说明、通知链路、页面截图
  preview/index.html                 1:1 浏览器 UI 模拟器
  release/README.md                  成品固件版本 / 大小 / MD5 记录与刷机说明（bin 含内嵌凭据，不入库）
```

UI 与全局 ID 沿用 `hmp_*` 命名以与 HMP 2.0.0 同源；硬件差异全部收敛在 `board_hmp_lb01.yaml` 与主配置；HA 包 ID / 事件名统一 `hmp_lb01_` 前缀。

---

## 5. FAQ

**Q：和旧 HSR 1.0 刷在同一块板上，会不会冲突？**
不会同时运行在一块板上（固件二选一），但两块板分别刷两版可以同时在线：设备名、MQTT 主题、HA 实体前缀全部隔离。想回退，重新烧 [`hsr/ha-smart-remote.yaml`](../hsr/ha-smart-remote.yaml) 即可；旧 HA 包在 [`hsr/ha/`](../hsr/ha/)，完整说明见 [`hsr/README.md`](../hsr/README.md)。

**Q：屏亮但全白 / 花屏，或触摸偏移？**
先查 `board_hmp_lb01.yaml` 的 `invert_colors`、`color_order` 与 `transform.mirror_x`。HSR 实机验证组合：rotation 270 + mirror_x true；SPI 40MHz、CS=IO10 / DC=IO9 / RST=IO8、触摸 I2C 0x38（IO6/7）。

**Q：屏上全是 `--`？**
MQTT 未连上，或 `hmp_lb01_display_push.yaml` 的 SLOT 表实体没替换成你 HA 里真实存在的实体。先确认 `binary_sensor.hmp_lb01_mqtt_<mac6>_online` 为「开」。

**Q：按键有反馈但设备不动？**
`hmp_lb01_control_bridge.yaml` 的「服务 + 实体」双白名单拦了，把目标实体加进 `allowed_entities` 即可，不要改成通配。

**Q：通知发过去没反应？**
载荷必须带与本机一致的 `"mac":"<mac6>"`。直接用 `script.hmp_lb01_notify_to_screen` 最省事，包内会自动补 mac。

**Q：编译报 `hmp_charset.h: No such file or directory`？**
头文件均已改为 `hmp_lb01_` 前缀且内部 `#include` 已同步；若自行改名请一并检查 `esphome.includes` 列表与 `hmp_lb01_notify_store.h` 第 20 行。

**Q：触摸驱动能直接套用 HMP 2.0.0 吗？**
不能。HMP 原版用 ST77922 TDDI 驱动（`st77922_hmp`），HSR 硬件是 ST7796S + FT6336U 官方 `ft63x6` 驱动，本固件已按 HSR 实机板适配，请勿混用。

---

## 致谢

UI 基线来自 [HA Mobile Panel](https://github.com/lambilly/HA-Mobile-Panel) v2.0.0；硬件与接线沿用 HA Smart Remote 1.0 实机方案。MIT 许可，见 [LICENSE](../LICENSE)。
