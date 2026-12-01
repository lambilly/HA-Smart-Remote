# 天问 ASR-PRO 接入方案（墙屏 · ESP32-S3 N16R8）

> 图纸：同目录《天问ASR-PRO接线图.svg》（2026-11-28 出图）。
> 引脚核对依据：ASR-PRO v2.0 开发板排针定义（左排：GND / 5V / PB5 / PB6 / PA2 / PA3 / PA5 / PA6；
> 右排：PA4 / GND / 3V3 / PA0 / PA1 / PC4 / SPK− / SPK+）+ 官方数据手册。
> 固件侧 ESPHome 引脚占用以《硬件焊接接线指南.md》为准。

## 一、接线表（共 6 根线 + 喇叭 2 根）

| # | ASR-PRO 侧 | 方向 | ESP32-S3 侧 | 功能 | 备注 |
|--:|---|---|---|---|---|
| 1 | 5V | ← | 电源板 5V（IP5306 VOUT） | 供电 | 不要从 ESP32 的 5V 脚借电 |
| 2 | GND | — | GND | 共地 | 必接 |
| 3 | **PB5（串口0 TX）** | → | **GPIO17**（uart rx） | 识别指令下发 | 3.3V 电平直连；用户现有代码走串口0 |
| 4 | **PB6（串口0 RX）** | ← | **GPIO18**（uart tx） | 反馈/应答 | 可只接单发（先只接 3 号线也能用） |
| 5 | PA0（事件输出） | → | **GPIO16**（gpio 中断） | 唤醒亮屏/切页 | 可选，上电平脉冲 |
| 6 | SPK+ / SPK− | — | 独立小喇叭 4Ω 3W | 回复音 | 板载功放直推 |

## 二、选脚依据（避开占用）

- 已占用：5/6/7/8/9/10/11/12/13（屏）、15（背光）、39/40/41（I2S）、38/48（WS2812）、35/36/37（PSRAM）、19/20（USB）、43/44（UART0）、0/3/45/46（strapping）。
- 预留：GPIO1/2（电池 ADC）、GPIO4（SD_CS 上拉）。
- **本次启用：GPIO16 / 17 / 18**。剩余空闲：14、21、42、47。
- 串口 IO 电平均为 3.3V，与 ESP32-S3 直连，不需要电平转换。
- **改用串口0（PB5/PB6）**：用户原代码即走串口0，PB5/PB6 电平同为 3.3V，直连 ESP32-S3 没问题；
  ESP32 侧选脚不变（GPIO17/18/16）。

## 三、固件侧约定（将来实现时照此写）

```yaml
uart:
  - id: uart_asr
    rx_pin: GPIO17      # ← ASR-PRO PB5（串口0 TX）
    tx_pin: GPIO18      # → ASR-PRO PB6（串口0 RX）
    baud_rate: 115200

binary_sensor:
  - platform: gpio
    pin:
      number: GPIO16    # ← ASR-PRO PA0 唤醒事件
      mode: INPUT_PULLDOWN
    name: ASR Wake Event
    # on_press → 唤醒背光（复用 touchscreen.on_touch 的唤醒逻辑）
```

## 四、注意事项

1. **串口0 与烧录口共用（重要）**：天问Block 经板载 CH340 / USB-TTL 烧录走的就是 PB5/PB6。
   烧录 ASR-PRO 前，**先拔掉 ESP32 GPIO18 → PB6 这根线**（两路输出顶在同一引脚会抢总线）；
   PB5（ASR-PRO 发送）不用拔，只是烧录时日志会混进来，不影响下载。
2. 串口0 上电默认会输出系统日志，ESP32 会收到杂散字符——协议侧要做帧头/校验过滤，
   或在天问Block 里关掉串口日志输出。
3. 天问Block 里只改命令词/回复词要「生成模型」，只改逻辑不用重新生成。
4. **回复音喇叭独立**：MAX98357A 的 I2S 输入无法接收 ASR-PRO 的模拟输出，
   两路功放不可并联同一只喇叭（会互顶），小喇叭单独走。
5. **续航影响**：ASR-PRO 待机监听常开（Mic 常供电），预估整机待机功耗明显上升，
   电池版需评估；可考虑用 GPIO 控 ASR-PRO 供电实现「语音功能开关」。
6. 5V 从电源板取电：语音识别瞬时电流较大，从 ESP32 devkit 的 5V 脚借电可能拉塌。

## 五、ASR CMD 固定指令集（对齐 ESP-ASR-Speaker）

> 参考方案：ESP-ASR-Speaker 项目的 `text_sensor: ASR CMD`
> （`uart_read_line_sensor` 组件按行接收 ASRPRO 串口0 输出的字符串，`\r` 为行尾，
> `on_value` 里做文本比对分发）。
> 墙屏采用同一套**文本指令**方案：天问Block 用「串口0 输出字符串（换行）」积木，
> 每条识别词输出一行固定字符串，串口助手直接可读，调试比十六进制帧直观。

### 5.1 指令格式

- 一行一个指令字符串，`\r\n` 结尾，**115200** 波特率（串口初始化积木里改，默认 9600）。
- 天问Block 侧：每个「识别词」绑一条「串口0 打印字符串(换行)」积木，内容按下表。
- 串口0 的系统日志杂散行不会被任何指令匹配到，**天然被忽略**（文本精确比对的优点）。

### 5.2 固定功能表（ASR-PRO → ESP32）

| 字符串指令 | 语音词条示例 | ESP32 侧动作 |
|---|---|---|
| `LISTEN` | 唤醒词（沿用音箱固件同款字符串） | 唤醒背光/亮屏（复用 touchscreen.on_touch 唤醒逻辑） |
| `PAGE_HOME` | 「打开家居页」 | LVGL 切页 1（同三键导航逻辑） |
| `PAGE_NET` | 「打开网络页」 | LVGL 切页 2 |
| `PAGE_SYS` | 「打开系统页」 | LVGL 切页 3 |
| `PAGE_NOTIFY` | 「打开通知」 | LVGL 切页 4（通知页） |
| `SCREEN_SLEEP` | 「休息一下」 | 关背光（复用休眠逻辑，清 ui_screen_off 守卫同款） |
| `LIGHT_ON` / `LIGHT_OFF` | 「打开/关闭所有灯」 | MQTT 下发 HA（场景/动作） |
| `CURTAIN_OPEN` / `CURTAIN_CLOSE` / `CURTAIN_STOP` | 「打开/关闭/停下窗帘」 | MQTT 下发 |
| `AC_ON` / `AC_OFF` | 「打开/关闭空调」 | MQTT 下发 |
| `QUERY_WEATHER` | 「今天天气怎么样」 | ESP32 用 media_player 播 TTS（走 HA 语音管线，屏幕现成有 MAX98357A） |
| `QUERY_BATTERY` | 「还剩多少电」 | 同上，TTS 播报电池电量 |

> 查询类不用 ASR-PRO 预置话术：墙屏本来就有 media_player（v2.2.x 音频模块），
> 由 ESP32 拿 HA 数据自己播 TTS，比 ASR-PRO 预置话术灵活得多。

### 5.3 ESPHome 侧骨架（与 esp-asr-speaker.yaml 同构）

> **✅ 已落地（2026-11-28）**：`ha-smart-remote.yaml`，
> 版本线 v2.3 ASR。固件实现要点：
> - `external_components` 引 `github://MexHigh/ESPHome-UART-Read-Line-Sensor`（音箱固件同款组件）
> - `uart: asr_uart`：rx=GPIO17 ← PB5，tx=GPIO18 → PB6，115200
> - `text_sensor: asr_cmd`（internal）按行收指令，`on_value` 分发：
>   LISTEN/切页/SCREEN_SLEEP 走本机（wake_screen / lvgl.page.show / sleep_screen）；
>   控制与查询类（LIGHT_*/CURTAIN_*/AC_*/QUERY_*）**原样转发 MQTT
>   `esphome/ha-smart-remote/asr`（QoS1）**，固件不写死实体 ID
> - `binary_sensor: asr_wake`：GPIO16 ← PA0 唤醒事件（可选冗余通道，没配 PA0 也不影响）
>
> **⏳ 待做（HA 侧）**：建一条自动化订阅 `esphome/ha-smart-remote/asr`，
> 把 LIGHT_*/CURTAIN_*/AC_*/QUERY_* 载荷映射到具体实体/场景与 TTS。
>
> （下文骨架保留作参考，与实际实现写法一致：）

```yaml
external_components:
  - source: github://MexHigh/ESPHome-UART-Read-Line-Sensor
    components: [ uart_read_line_sensor ]   # 与 ESP-ASR-Speaker 同一个组件

uart:
  - id: uart_asr
    rx_pin: GPIO17      # ← ASR-PRO PB5（串口0 TX）
    tx_pin: GPIO18      # → ASR-PRO PB6（串口0 RX）
    baud_rate: 115200

script:
  - id: listen_timeout   # 拾音提示超时回收（照搬音箱固件的 mode: restart）
    mode: restart
    then:
      - delay: 3s
      # - lambda: 'update_led_auto();'  → 换成屏幕侧的恢复动作

text_sensor:
  - platform: uart_read_line_sensor
    id: asr_cmd
    name: "ASR CMD"
    internal: true
    uart_id: uart_asr
    on_value:
      then:
        # 唤醒：识别到唤醒词，点亮背光（音箱固件里 LISTEN 点青灯，屏里换成唤醒）
        - if:
            condition:
              lambda: 'return x == "LISTEN" || x.find("LISTEN") != std::string::npos;'
            then:
              # TODO: 调唤醒背光脚本 + script.execute: listen_timeout
        # 页面/休眠
        - if: { condition: { lambda: 'return x == "PAGE_HOME";' },   then: [ /* 切页1 */ ] }
        - if: { condition: { lambda: 'return x == "PAGE_NET";' },    then: [ /* 切页2 */ ] }
        - if: { condition: { lambda: 'return x == "PAGE_SYS";' },    then: [ /* 切页3 */ ] }
        - if: { condition: { lambda: 'return x == "PAGE_NOTIFY";' }, then: [ /* 切页4 */ ] }
        - if: { condition: { lambda: 'return x == "SCREEN_SLEEP";' }, then: [ /* 关背光 */ ] }
        # HA 控制类：mqtt.publish 到对应主题（复用现有 broker）
        - if: { condition: { lambda: 'return x == "LIGHT_ON";' },    then: [ /* mqtt.publish */ ] }
        # ... LIGHT_OFF / CURTAIN_* / AC_* 同构
        # 查询类：media_player 播 TTS
        - if: { condition: { lambda: 'return x == "QUERY_WEATHER";' }, then: [ /* TTS 播天气 */ ] }
```

（骨架里 `if` 链展开后与音箱固件 `ASR CMD` 段写法一致：condition 用 `x` 比对，then 里挂具体动作。）

### 5.4 单模块先验证（推荐顺序）

1. ASR-PRO 不接 ESP32，PB5 接 USB-TTL 的 RX，串口助手 115200 + 文本模式。
2. 逐条念语音词条，核对输出字符串与 5.2 表一致（音箱固件验证时 `LISTEN` 会先出现）。
3. 确认无误后再接 ESP32，出问题能立刻分清是语音端还是屏幕端。
