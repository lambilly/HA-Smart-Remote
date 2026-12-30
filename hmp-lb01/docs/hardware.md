# 硬件说明 · HMP-LB01（HSR 硬件）

> HMP-LB01 = **HA Mobile Panel 2.0.0 UI + HSR 实机硬件**。设备身份、MQTT 主题、HA 侧配套包全部独立，与 HMP（`D:/HA Mobile Panel`，ES3C35P）和 HSR（`D:/HA Smart Remote`）并存互不覆盖。
> 本文件的板级引脚取自 HSR 实机验证配置（[`ha_mobile_panel_lb01/board/board_hmp_lb01.yaml`](../ha_mobile_panel_lb01/board/board_hmp_lb01.yaml)），**不要照搬 HMP 的 ES3C35P 引脚**。

## 1. 硬件清单

| 项 | 型号 / 参数 |
| --- | --- |
| 开发板 | HSR 实机板（ESP32-S3 **N16R8**：16MB Flash / 8MB PSRAM，octal PSRAM 80MHz） |
| 屏幕 | ST7796S，SPI 四线（有 DC / RST），物理 320×480，LVGL 软件旋转 270° 为 480×320 横屏 |
| 触摸 | FT6336U，I2C 地址 `0x38`（SCL=IO6 / SDA=IO7，400kHz；RST=IO5），官方 `ft63x6` 驱动 |
| 背光 | PWM IO15（20kHz，LEDC） |
| 音频 | MAX98357A I2S 数字功放 + 4Ω3W 喇叭（无板载 codec，SD=IO21 空闲自动关） |
| 语音 | **天问 ASR-PRO** 离线语音核心板（串口 GPIO17 / GPIO18，115200 8N1） |
| 电池 | 1S 锂电池，外接 100k/100k 分压送 **IO4 ADC1**（12dB 衰减），约 33s 上报一次电压 |
| 板载其它 | WS2812 @ IO38/IO48（I2S 位流会误点亮，未使用） |

### 引脚速查

| 功能 | 引脚 |
| --- | --- |
| SPI 屏 | CLK=IO12，MOSI=IO11，MISO=IO13，CS=IO10，DC=IO9，RST=IO8 |
| 触摸 I2C | SCL=IO6，SDA=IO7；触摸 RST=IO5；addr=0x38 |
| 背光 | IO15（PWM 20kHz） |
| 音频 I2S（MAX98357A） | BCLK=IO39，LRCLK=IO40，DIN=IO41，SD=IO21 |
| 语音串口（ASR-PRO） | RX=IO17 ← ASR-PRO TX，TX=IO18 → ASR-PRO RX，115200 8N1 |
| 电池采样 | IO4（ADC1，12dB 衰减，100k/100k 分压，×2 还原） |
| 日志口 | USB Serial/JTAG（logger `hardware_uart: USB_SERIAL_JTAG`） |

> 红线：35/36/37 = octal PSRAM；19/20 = USB；0/3/45/46 = strapping；43/44 = UART0；38/48 = 板载 WS2812。

### 与 HMP（ES3C35P）的硬件差异

| 项 | HMP（ES3C35P） | HMP-LB01（HSR 硬件） |
| --- | --- | --- |
| 屏 | ST77922 QSPI 四线，无 DC，双软复位 + ESP-IDF 5.5.6 | ST7796S SPI 四线，DC=IO9 / RST=IO8，ESP-IDF 默认 |
| 触摸 | `st77922_hmp` 自定义 TDDI，I2C 0x55，RST=IO48，30ms | `ft63x6` 官方驱动，I2C 0x38，RST=IO5，10ms |
| 背光 | IO41 / 2kHz | IO15 / 20kHz |
| 音频 | ES8311 DAC（I2C 复用触摸总线）+ GPIO1 功放使能 + 20ms 巡检 | MAX98357A（无 I2C）+ mixer 双管线 + `timeout: 500ms` 自动关功放 |
| ASR-PRO | IO43/IO44（UART0，底板 P2） | IO17/IO18（UART1） |
| 电池 ADC | IO8（板载 1/2 分压） | IO4（外接 100k/100k 分压，滑动平均滤波） |
| LVGL 缓冲 | `25%` / `draw_rounding: 4` | `12%` / `draw_rounding: 8` |

> 触屏驱动差异较大，涉及触摸唤醒 / 校准 / 采样率的改动必须只改本项目的 `board_hmp_lb01.yaml`，不要回写 HMP 的 `st77922_hmp` 驱动。

## 2. 天问 ASR-PRO 语音模块

接线：PB5(串口0 TX) → **GPIO17**，PB6(串口0 RX) ← **GPIO18**，共地 + 5V。
天问 Block 串口输出设为 **115200 8N1**，每条词条输出以 `\r` 结尾（词表沿用 HSR）。

**固件侧链路**

```mermaid
flowchart LR
  A["天问 ASR-PRO<br/>串口 115200，行尾 \\r"] --> B["uart_read_line_sensor<br/>ASR CMD（internal）"]
  B --> C["hmp_asr_dispatch"]
  C --> D["全量上报 MQTT<br/>esphome/ha-mobile-panel-lb01-<mac6>/state/asr"]
  C --> E["本地处理<br/>唤醒 / 切页 / 熄屏"]
  C --> F["非 idle 行响 ding"]
  M["MQTT cmd/asr（远程注入）"] --> C
```

- 配置位置：`ha-mobile-panel-lb01.yaml` 的 `uart: asr_uart`、`text_sensor: hmp_asr_cmd`、`script: hmp_asr_dispatch`
- 串口按行收指令（`uart_read_line_sensor` 本地组件，不过滤），每一行原样上报 `esphome/ha-mobile-panel-lb01-<mac6>/state/asr`（QoS1 + retain）
- 提示音：`idle` 静默；其余行响 `hmp_ding.wav`（受语音提示音开关 `hmp_voice_sound` 控制）；通知 / 告警走专用提示音

**指令表（固件本地处理）**

| 指令 | 动作 |
| --- | --- |
| `LISTEN` 或含 `listening` 的行 | 唤醒点亮屏幕（需开启语音唤醒 `hmp_wake_voice`） |
| `PAGE_HOME` / `PAGE_SCENE` / `PAGE_LIGHT` / `PAGE_CURTAIN` / `PAGE_CLIMATE` / `PAGE_MUSIC` / `PAGE_NOTIFY` | 切到对应页（熄屏/待机时先唤醒） |
| `PAGE_OVERVIEW` / `PAGE_DASH` / `PAGE_NET` / `PAGE_SYS` | 兼容 1.0 词条 → 回到首页 |
| `SCREEN_SLEEP` | 熄屏 |
| 其它文本 | 固件不处理，原样上报 `state/asr`，由 HA / Node-RED 解析为设备控制指令 |

**远程注入**：向 `esphome/ha-mobile-panel-lb01-<mac6>/cmd/asr` 发指令原文（等同串口收到一行）；JSON 载荷带 `"mac"` 时按本机编号过滤。首次配网（adopted）后才执行。

## 3. 电池与电量显示

- 电池：1S 锂电池（标称 3.7V / 满电 4.2V），经外接 100kΩ + 100kΩ 分压送 **GPIO4 ADC1**（12dB 衰减，`multiply: 2.0` 还原，5 点滑动平均）
- 固件配置（`ha-mobile-panel-lb01.yaml`）：

```yaml
sensor:
  - platform: adc
    pin: GPIO4
    id: hmp_battery_v
    name: "Battery Voltage"
    unit_of_measurement: "V"
    device_class: voltage
    state_class: measurement
    update_interval: 33s
    attenuation: 12db
    accuracy_decimals: 2
    filters:
      - multiply: 2.0
      - sliding_window_moving_average: { window_size: 5, send_every: 1 }
```

- 首页顶栏显示与电量百分比算法沿用 HMP 2.0.0（`ui_common.yaml`）：`pct = round((V − 3.3) × 90 / 0.7)`，钳位 `3..100`；≥4.0V 绿 / 3.5–4.0V 白 / 3.3–3.5V 黄 / <3.3V 红
- 已知限制：线性近似，无库仑计；ADC 无校准（±5% 误差），大电流时读数偏低

## 4. 音频

- MAX98357A I2S 48kHz / 16bit 单声道；`speaker` 平台 + `mixer` 分出 `hmp_spk_media_in`（TTS / 媒体）与 `hmp_spk_announce_in`（提示音 / 播报），两条 FLAC 管线合成一路
- 音量设置项（默认 75%）直接写本机 `media_player` 增益（脚本 `hmp_apply_alert_volume`）；「静音」时全部提示音静音
- 提示音沿用 HMP 2.0.0 音源（`ha_mobile_panel_lb01/sounds/hmp_ding.wav` / `hmp_notify.wav` / `hmp_alarm.wav`，已垫 150ms 静音），语音反馈 `ding`、通知 `notify`、告警 `alarm` 三类分离；远程播报入口为 MQTT `cmd/ack`
