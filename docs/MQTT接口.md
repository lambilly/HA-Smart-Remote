# MQTT 接口

统一根：`esphome/ha-smart-remote`。方向由路径语义区分：`cmd/` = HA → 屏，`state/` = 屏 → HA。

## 下行 `cmd/frame`

数据帧，5s 一推，retain + QoS1。由 `ha/hsr_display_push.yaml` 生成。字段按用途分组：

| 分组 | 字段 | 说明 |
|---|---|---|
| 环境 | `temp_in` `temp_out` `humidity` `pm25` `weather` `weather_temp` `energy_today` | 环境页与顶栏 |
| 概览 | `ov_family` `ov_guest` `ov_phone` `ov_voice` `ov_stock` `ov_stock_chg` `ov_mode` `ov_activity` `ov_parking` `ov_car_a/b` `ov_dev_a/b_online` `ov_dev_a/b_name` | 概览数据卡 |
| 设备 | `ov_light_on/all` `ov_curtain_closed/all` `ov_climate_on/all` `ov_appliance_on/all` | 电器动态 "开/总数" |
| 能耗 | `ov_voltage` `ov_water` `ov_gas` | 今日能耗 |
| 快捷 | `scene` `sc_tv` `sc_cau` `motion_on` `mo1..mo4` | 场景页按键高亮 |
| 灯光 | `lg0..lg23` `light_state` | 24 盏灯状态 |
| 窗帘/空调 | `cover_pos` `climate_temp` `climate_mode` `dev_l1..6` `dev_c1..6` `dev_a1..4` `am1..4` `at1..4` | 二三级页状态 |
| 音乐 | `media_state` `media_title` `media_vol` | 播放状态与音量 |
| 家居页 | `fan1/2_rpm` `fan1/2_speed` `temp_front/back` | 家庭状态总览 |
| 网络页 | `external_ip` `wan_uptime` `wan_status` `net_upload` `net_download` `proxy_online` `github_latency` `server_count` `gateway_count` `ap_count` `router_count` `asr_count` `device_ctrl` `terminal_count` `low_battery` `nas_cpu` `nas_mem` `nas_download` `nas_upload` | 网络行2 五格 / 网络运行四行 / NAS / 风扇 |
| 系统页 | `screen_bright` `voice_broadcast` `fan_in/out_switch` | 系统参数 |
| 状态 | `home_mode` `activity_log` `parking_status` `mode_volume` `time_text` | 文本类 |

约定：
- 数值字段用 JSON 数字；实体不可用发 `null`，屏上显示 `--`
- 三态开关：`1` = 开，`0` = 关，`null` = 无此实体
- 文本字段：实体不可用发空串或 `null`（屏上都显示 `--`）；`net_upload` / `net_download` 是 KiB/s 数值，屏上按 KB/s 保留 1 位小数显示
- 新增字段必须两侧同步：SLOT 表 / payload dict（`ha/hsr_display_push.yaml`）与 `ha-smart-remote.yaml` 的 `on_json_message` lambda

## 下行 `cmd/notify`

通知，QoS1，不 retain。支持两种载荷：

- JSON：`{"title":"...","message":"...","ts":1730000000000}`，`ts` 为毫秒或秒，自动归一成秒
- 纯文本：整段作为正文

收到后走 `ns_notify` 8 槽环形缓冲（UTF-8 安全截断 + 去重），概览页「通知」键显示未读数。

## 下行设置类（均 retain）

| 主题 | 载荷 | 说明 |
|---|---|---|
| `cmd/light` | `ON`/`OFF` | 屏幕开关 |
| `cmd/bright` | `10..100` | 亮度百分比 |
| `cmd/sleep` | `15..900` | 熄屏超时（秒） |
| `cmd/autosleep` | `ON`/`OFF` | 自动休眠总开关 |

重启后这些 retain 值会重放，以 HA 侧为准。

## 上行 `state/status`

`{"light":true,"bright":80,"sleep":60,"autosleep":true}`，retain + QoS1。当前设置值，HA 面板实时跟随。

## 上行 `state/set`

控制请求：`{"entity":"light.ke_ting","service":"light/toggle","data":{}}`。由 `ha/hsr_control_bridge.yaml` 订阅并做实体/服务白名单校验后执行。

## 上行 `state/heartbeat`

45s 心跳，(payload 为固定值 1（在线探针）)。HA 侧据此判断屏幕在线。

## 上行 `esphome/ha-smart-remote/asr`

ASR-PRO 语音指令原样转发（QoS1），由 HA 侧自动化映射到具体实体，固件不写死实体 ID。指令集：

- `LISTEN` 唤醒词（固件本地处理，点亮背光）
- `PAGE_HOME` / `PAGE_NET` / `PAGE_SYS` / `PAGE_NOTIFY` 切到概览下四个内容页（固件本地处理）
- `SCREEN_SLEEP` 熄屏（固件本地处理）
- `LIGHT_ON` / `LIGHT_OFF` / `CURTAIN_OPEN` / `CURTAIN_CLOSE` / `CURTAIN_STOP` / `AC_ON` / `AC_OFF` / `QUERY_WEATHER` / `QUERY_BATTERY` 转发给 HA，由 HA 侧订阅执行

前四类由固件直接处理不发 MQTT；后一类只转发，需要 HA 侧建订阅自动化。
