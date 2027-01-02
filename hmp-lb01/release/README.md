# HMP-LB01 成品固件交付说明

> ⚠️ **本仓库不提交 `factory.bin` / `ota.bin`**：成品固件**内嵌编译机的 MQTT broker 地址、用户名和密码**（WiFi 账号密码是配网时写入 NVS 的，不在固件里），公开仓库不能放。需要成品固件请按下方「自行编译」；下表只记录实编译成品的版本、大小与 MD5 供核对。

## 自行编译

1. 密钥直接共用 HA 侧 `/config/esphome/secrets.yaml`，**不要另建 `secrets.yaml`**；仅在脱离 HA 环境本地编译时，才复制密钥模板并填自己的值（放在与 `ha-mobile-panel-lb01.yaml` 同级）：
   ```bash
   cp ha_mobile_panel_lb01/secrets.yaml.example secrets.yaml
   ```
   模板见 [`../ha_mobile_panel_lb01/secrets.yaml.example`](../ha_mobile_panel_lb01/secrets.yaml.example)。
2. ESPHome Dashboard 打开 [`../ha-mobile-panel-lb01.yaml`](../ha-mobile-panel-lb01.yaml) 编译（或命令行 `esphome compile ha-mobile-panel-lb01.yaml`），产物在 `.esphome/build/ha-mobile-panel-lb01/.pioenvs/ha-mobile-panel-lb01/firmware.factory.bin`。
3. 源码基线 **v2.0.0**（`project.version` 见 [`../ha-mobile-panel-lb01.yaml`](../ha-mobile-panel-lb01.yaml)；一份固件通刷所有 HMP-LB01 面板，`name_add_mac_suffix: true` 按 MAC 后 6 位自动区分设备）。

## 成品包校验（本机自编译记录）

| 项 | 值 |
| --- | --- |
| 源码版本 | `v2.0.0-R5`（`20270101-R5`，当前 `project.version`） |
| 当前成品版本 | `v2.0.0-R5`（`20270101-R5`，2027-01-02 实编译；factory = 全量（USB 线刷 / 首次烧录）、OTA = 仅升级分区（WiFi OTA）） |
| factory 成品 | `ha-mobile-panel-lb01-firmware.factory.bin`，5,861,712 字节，MD5 `cc44aceb34c7aeceb56e2e463af86a5d` |
| OTA 成品 | `ha-mobile-panel-lb01-firmware.ota.bin`，5,796,176 字节，MD5 `76369a674135b23d4544b6f3271eca7b` |
| 硬件 | HSR 实机板（ESP32-S3，480×320，ST7796S SPI + FT6336U + MAX98357A + ASR-PRO + IO4 电池 ADC） |
| 说明 | 成品含与 HMP 同号的 R0~R5 全部通用修复：通知 mac 校验、MQTT 日志按 mac6 分离、通知容量 30、首页车位空闲灰、LVGL 暂停守护/语音唤醒清抑制标志/反馈音错峰/串口单行投递；适配 LB01 硬件（MAX98357A SD 开关控制、FT6336U 触屏、ST7796S 背光 PWM）；已移除 Loop Time 与 WiFi BSSID 实体 |

## 刷机

1. Type-C 线接电脑，浏览器打开 <https://web.esphome.io> → **Connect**（选串口）→ **Install** → 选编译出的 `firmware.factory.bin`（分区方式选 **Factory**）。USB 线刷最稳，首次刷入不建议 WiFi OTA。
2. 刷完自动重启进首次接入引导页。

## 配网与接入

1. **热点配网**：首次开机面板开热点 **`HMP-LB01 Hotspot <mac6>`**（`<mac6>` = 设备 MAC 后 6 位，小写十六进制），密码 **`hmp12345`**。手机连上热点后打开 `192.168.4.1`（或自动弹出的配网页）填自家 **2.4G** WiFi，无需账号密码。也支持蓝牙 Improv / USB 串口 Improv 配网。
2. **设备编号**：开机自动把硬件 MAC 后 6 位写入 NVS，决定热点名、MQTT 设备名 `HMP-LB01 MQTT <mac6>` 与 MQTT 主题根 `esphome/ha-mobile-panel-lb01-<mac6>`，无需手输。
3. **HA / MQTT**：固件所有下行数据走 MQTT（`esphome/ha-mobile-panel-lb01-<mac6>/cmd/*`），HA 侧配套包在 [`../ha_mobile_panel_lb01/ha/`](../ha_mobile_panel_lb01/ha/)：
   - `hmp_lb01_display_notify_bridge.yaml`：通知推屏（`script.hmp_lb01_notify_to_screen` + `hmp_lb01_notify` 事件转发）
   - `hmp_lb01_control_bridge.yaml`：控制回传白名单
   - 其余 `hmp_lb01_display_push.yaml` / `hmp_lb01_tts.yaml` / `hmp_lb01_notify_latest_sensor.yaml` 按需选用
4. **通知推屏链路**（persistent_notification → 模板传感器 → Node-RED → MQTT → 屏幕）见 [`../docs/notification-pipeline.md`](../docs/notification-pipeline.md)。

## 版本记录（只列成品包；历史版本号统一大写 R，与屏幕显示一致）

| 版本 | 日期 | 要点 |
| --- | --- | --- |
| v2.0.0-R5 | 2027-01-02 | **当前定版（已出成品）**：显示冻结修复（LVGL 暂停守护 2s 兜底 resume + 清唤醒抑制标志、串口一次只投递一行）、语音唤醒分支先清 `hmp_wake_suppress`（首唤不刷新）、唤醒反馈音错峰、删除 Loop Time / WiFi BSSID 实体；factory 与 OTA 两个成品同批编译；与 HMP 同号 |
| v2.0.0-R4 | 2027-01-01 | 与 HMP 同号并同步全部通用修复（动态 MQTT 主题、内存看门狗、熄屏巡检早退、屏保亮度 75%、micro-opus 编译警告精准消除、回滚 PSRAM 迁移），并排除 HMP 控制桥对 LB01 的串扰 |
| v2.0.0-R3 | 2026-12-31 | 与 HMP 统一版本号 v2.0.0-R3；UI 与 HMP 对齐、MQTT 日志按 mac6 分离、通知容量 30、首页车位图标且空闲改灰 |
| v2.0.0-lb01-R1 | 2026-12-30 | 移植 HMP v2.0.0-R2 完整 UI；适配 HSR 硬件（ST7796S/FT6336U/MAX98357A/ASR-PRO/IO4 电池）；新建 HMP-LB01 设备身份与独立 HA 侧包 |

## 更新约定

每次重新编译后：更新上面的版本 / 大小 / MD5 与版本记录；bin 不进仓库（含内嵌凭据），只保留在本地 `hmp_lb01_firmware/release/`。
