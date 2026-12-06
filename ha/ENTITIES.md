# HA 实体占位符说明

`ha/` 下的 package 是**可直接套用的模板**，所有与具体环境相关的实体都用了通用占位符。
固件不写死任何实体 ID——屏幕只发 `{"entity": "...", "service": "..."}`，由
`hsr_control_bridge.yaml` 白名单校验后调用 HA 服务，因此**你只需要改 HA 侧这 9 个文件，
不用重新编译固件**。

替换方式二选一：

1. 手工改：按下面的表把占位符换成你自己 HA 的 `entity_id`（推荐用 `开发者工具 → 状态` 搜索确认）。
2. 批量改：`python tools/fill_entities.py --out ./deploy/ha` 生成一份回填后的副本（需要本地有
   `ha/ENTITIES.local.md` 映射表，开源仓库里不含该文件）。

> 占位符本身也能跑：缺失的实体会让对应字段显示 `--` 或按钮无响应，不影响屏幕启动与其它功能。

## 屏幕自身实体（无需替换）

这几个由本固件通过 MQTT 自动生成，名字固定，前提是设备名保持 `HA Smart Remote`：

| 实体 | 用途 |
|---|---|
| `light.ha_smart_remote_remote_screen_power` | 屏幕开关（MQTT，远程可控） |
| `number.ha_smart_remote_remote_brightness` | 背光亮度 10–100 |
| `number.ha_smart_remote_remote_sleep_timeout` | 熄屏超时 15–900s |
| `switch.ha_smart_remote_remote_auto_sleep` | 无操作自动熄屏 |
| `sensor.ha_smart_remote_remote_heartbeat` | 心跳（判断在线） |
| `binary_sensor.ha_smart_remote_remote_screen_online` | 在线状态 |
| `binary_sensor.ha_smart_remote_remote_battery_voltage` / `sensor.ha_smart_remote_remote_battery_voltage` | 电池电压（GPIO4 分压） |

## 灯光

| 占位符 | 语义 |
|---|---|
| `light.livingroom_main` / `light.dining_main` / `light.master_main` / `light.guest_main` / `light.study_main` / `light.balcony_main` | 六个房间的「主灯组」（灯光页首页六卡） |
| `light.all_lights_group` | 全屋灯光分组（场景用） |
| `light.lg00` … `light.lg23` | 三级页 24 盏独立灯，索引顺序：客厅 0–6 / 餐厅 7–10 / 主卧 11–15 / 次卧 16–18 / 书房 19–21 / 阳台 22–23，必须与固件 `hsr_light_fill_room` 表一致 |
| `light.master_bedside` | 主卧床头灯（休息场景） |

## 窗帘

| 占位符 | 语义 |
|---|---|
| `cover.guest_curtain` / `cover.study_curtain` | 次卧 / 书房独立窗帘 |
| `cover.curtain_01` … `cover.curtain_04` | 窗帘页六卡对应帘（配合 `cover.airer` 类晾衣架） |
| `cover.all_curtains_group` | 全屋窗帘分组 |
| `cover.airer` / `cover.airer_01` / `cover.airer_02` | 晾衣架 |

> 六卡的顺序在 `hsr_display_push.yaml` 的 `dev_c1..dev_c6`，与固件 `hsr_cover_room` 表一一对应，改顺序要两边一起改。

## 空调

| 占位符 | 语义 |
|---|---|
| `climate.ac_01` … `climate.ac_04` | 四台空调（客厅 / 主卧 / 次卧 / 书房） |
| `sensor.ac_01_indoor_temperature` … `ac_04` | 各台空调自带室温，顺序必须与上面一致 |
| `switch.ac_01_prompt_tone` … `ac_04` | 各台空调「提示音」开关（Midea 自带，三级页可开关） |
| `switch.ac_01_screen_display` … `ac_04` | 各台空调「屏显」开关（Midea 自带，三级页可开关） |

## 环境与能耗

| 占位符 | 语义 |
|---|---|
| `sensor.indoor_temperature` / `sensor.indoor_temperature_2` | 室内主温度 / 备用室内温度 |
| `sensor.cabinet_temperature` | 弱电箱温度（机箱风扇联动） |
| `weather.home` | 天气实体（顶栏取 `temperature` 属性） |
| `sensor.energy_today` / `sensor.mains_voltage` | 今日用电 / 市电电压 |
| `sensor.water_usage` / `sensor.gas_usage` | 用水 / 用气 |
| `sensor.stock_index` | 概览页行情字段（可接任意数值型 sensor） |

## 家庭状态

| 占位符 | 语义 |
|---|---|
| `sensor.home_mode` | 居家模式（在家/离家/睡眠…） |
| `sensor.activity_log` | 活动轨迹 |
| `sensor.parking_status` | 车位状态 |
| `sensor.car_01_distance` / `sensor.car_02_distance` | 两辆车距离 |
| `binary_sensor.phone_01_online` / `phone_02_online` | 两台手机在线（概览页设备 A/B） |
| `sensor.family_home_count` / `sensor.guest_visit_count` / `sensor.phone_online_count` / `sensor.terminal_online_count` | 四格在线数 |
| `sensor.light_on_count` / `sensor.curtain_closed_count` / `sensor.climate_on_count` / `sensor.equipment_on_count` / `sensor.device_control_count` / `sensor.low_battery_count` | 各类计数（需自建 template sensor） |

## 开关与感应

| 占位符 | 语义 |
|---|---|
| `switch.motion` | 全屋感应总开关（场景页「感应」高亮：on=点亮） |
| `switch.tv_power` | 电视开关 |
| `switch.curtain_auto` | 窗帘自动模式 |
| `switch.voice_auto` | 语音播报总开关 |
| `switch.weakbox_fan_1` / `switch.weakbox_fan_2` | 弱电箱风扇两路 |

## 网络 / NAS / 风扇

| 占位符 | 语义 |
|---|---|
| `sensor.router_download_speed` / `router_upload_speed` / `router_uptime` / `router_external_ip` | 主路由状态 |
| `binary_sensor.router_wan_status` | WAN 连通 |
| `sensor.net_ap_online_count` / `net_asr_online_count` / `net_gateway_online_count` / `net_router_online_count` / `net_server_online_count` | 网络页在线数，五项之和即设备总数 |
| `sensor.proxy_latency` / `binary_sensor.proxy_reachable` | 代理延迟 / 可达 |
| `sensor.nas_cpu_utilization` / `nas_memory_usage` / `nas_download_throughput` / `nas_upload_throughput` | NAS 负载与吞吐 |
| `fan.fan_controller_fan_1` / `fan.fan_controller_fan_2` | 机箱风扇转速档 |
| `sensor.fan_controller_fan_1_speed` / `fan_controller_fan_2_speed` / `fan_controller_temperature` | 机箱风扇实测与箱温 |

## 媒体与语音

| 占位符 | 语义 |
|---|---|
| `media_player.tv_speaker` | 音乐页控制的播放器 |
| `media_player.ha_smart_remote_speaker` | 屏幕本地喇叭（ESPHome media_player，无需替换） |
| `tts.edge_tts` | TTS 引擎（`hsr_tts.yaml`），可换 `tts.google_translate_say` 等 |
