# HMP-LB01 成品固件交付说明

> ⚠️ **本目录不提交 `factory.bin` / `ota.bin`**：成品固件**内嵌编译机的 MQTT broker 地址、用户名和密码**（WiFi 账号密码是配网时写入 NVS 的，不在固件里），公开仓库不能放。需要成品固件请按下方「自行编译」；下表只记录实编译成品的版本、大小与 MD5 供核对。

## 自行编译

1. 密钥直接共用 HA 侧 `/config/esphome/secrets.yaml`，**不要另建 `secrets.yaml`**；仅在脱离 HA 环境本地编译时，才从 [`../ha_mobile_panel_lb01/secrets.yaml.example`](../ha_mobile_panel_lb01/secrets.yaml.example) 复制一份到 `hmp-lb01/` 并填自己的值。
2. ESPHome Dashboard 打开 [`../ha-mobile-panel-lb01.yaml`](../ha-mobile-panel-lb01.yaml) 编译（或命令行 `esphome compile ha-mobile-panel-lb01.yaml`），产物在 `.esphome/build/ha-mobile-panel-lb01/.pioenvs/ha-mobile-panel-lb01/firmware.factory.bin`。
3. 源码基线 **v2.0.0-R5**（与 HMP 同 R 号；`project.version` 见 [`../ha-mobile-panel-lb01.yaml`](../ha-mobile-panel-lb01.yaml)；`name_add_mac_suffix: true` 按 MAC 后 6 位自动区分设备）。

## 成品包校验（2027-01-02 实编译）

| 项 | 值 |
| --- | --- |
| 成品版本 | `v2.0.0-R5`（`20270101-R5`，与 `project.version` 一致） |
| 文件 | `ha-mobile-panel-lb01-firmware.factory.bin` / `ha-mobile-panel-lb01-firmware.ota.bin` |
| 大小 | 5,861,712 字节（factory）/ 5,796,176 字节（OTA） |
| MD5 | `cc44aceb34c7aeceb56e2e463af86a5d`（factory）/ `76369a674135b23d4544b6f3271eca7b`（OTA） |
| 硬件 | HSR 实机板（ESP32-S3，480×320，ST7796S SPI + FT6336U + MAX98357A + ASR-PRO + IO4 电池 ADC） |
| 说明 | factory = 全量（USB 线刷 / 首次烧录）；OTA = 仅升级分区（WiFi OTA）；与 HMP 同 UI、同 R 号 |

## 刷机

1. Type-C 线接电脑，浏览器打开 <https://web.esphome.io> → **Connect**（选串口）→ **Install** → 选编译出的 `firmware.factory.bin`（分区方式选 **Factory**）。USB 线刷最稳，首次刷入不建议 WiFi OTA。
2. 刷完自动重启进首次接入引导页。

## 配网与接入

1. **热点配网**：首次开机面板开热点 **`HMP-LB01 Hotspot <mac6>`**（`<mac6>` = 设备 MAC 后 6 位，小写十六进制），密码 **`hmp12345`**。手机连上热点后打开 `192.168.4.1`（或自动弹出的配网页）填自家 **2.4G** WiFi，无需账号密码。也支持蓝牙 Improv / USB 串口 Improv 配网。
2. **设备编号**：开机自动把硬件 MAC 后 6 位写入 NVS，决定热点名、MQTT 设备名 `HMP-LB01 MQTT <mac6>` 与 MQTT 主题根 `esphome/ha-mobile-panel-lb01-<mac6>`，无需手输。
3. **HA / MQTT**：固件所有下行数据走 MQTT（`esphome/ha-mobile-panel-lb01-<mac6>/cmd/*`），HA 侧配套包在 [`../ha_mobile_panel_lb01/ha/`](../ha_mobile_panel_lb01/ha/)：
   - `hmp_lb01_display_push.yaml`：5s 数据帧推送（70 字段 SLOT 表）
   - `hmp_lb01_control_bridge.yaml`：控制回传白名单
   - `hmp_lb01_display_notify_bridge.yaml`：通知推屏（`script.hmp_lb01_notify_to_screen` + `hmp_lb01_notify` 事件转发）
   - `hmp_lb01_tts.yaml`：TTS 播报脚本
   - `hmp_lb01_notify_latest_sensor.yaml`：可选「最新通知」模板触发器传感器（若已装 HMP 的同名传感器可复用）
4. **通知推屏链路**见 [`../docs/notification-pipeline.md`](../docs/notification-pipeline.md)。

## 版本记录（历史版本号统一大写 R，与屏幕显示一致）

| 版本 | 日期 | 要点 |
| --- | --- | --- |
| v2.0.0-R5 | 2027-01-02 | **当前定版**：与 HMP 同号——显示冻结修复（LVGL 暂停兜底）、语音/远程唤醒先清 `hmp_wake_suppress`、反馈音错峰；移除 debug `loop_time` 与 WiFi BSSID 上报 |
| v2.0.0-R4 | 2027-01-01 | 与 HMP 同号并同步全部通用修复（动态 MQTT 主题、内存看门狗、熄屏巡检早退、屏保 75%、micro-opus 警告消除、回滚 PSRAM 迁移），并排除 HMP 控制桥对 LB01 的串扰 |
| v2.0.0-R3 | 2026-12-31 | 与 HMP 统一版本号 v2.0.0-R3；UI 与 HMP 对齐、MQTT 日志按 mac6 分离、通知容量 30 |
| v2.0.0-lb01-R1 | 2026-12-30 | 移植 HMP v2.0.0-R2 完整 UI；适配 HSR 硬件（ST7796S/FT6336U/MAX98357A/ASR-PRO/IO4 电池）；新建 HMP-LB01 设备身份与独立 HA 侧包 |

## 更新约定

每次重新编译后：更新上面的版本 / 大小 / MD5 与版本记录；bin 不进仓库（含内嵌凭据），只保留在本地 `hmp_lb01_firmware/release/`。
