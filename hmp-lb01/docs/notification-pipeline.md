# 通知推屏链路（persistent_notification → HA 模板传感器 → Node-RED → MQTT → 屏幕）

这篇说明 HMP-LB01 屏幕上「通知」是怎么从 Home Assistant 的一条原生通知，一步步变成 480×320 屏幕里那页可翻页的通知的。
照着它可以复刻整条链路，也可以用来排查「为什么收不到 / 为什么显示乱码」。

## 0. 全景

```mermaid
flowchart LR
  A["persistent_notification.create<br/>(NR / 自动化 / UI)"] --> B["HA 事件总线<br/>call_service"]
  B --> C["模板触发器传感器<br/>sensor.zui_xin_tong_zhi"]
  C --> D["Node-RED<br/>events:state 触发"]
  D --> E["属性获取<br/>归一化 + 15s 去抖"]
  E --> F["拼装与清洗<br/>字符集 / 图标 / 折行 / 截断"]
  F --> G1["补 mac · <mac6>"]
  G1 --> H1["MQTT out<br/>esphome/ha-mobile-panel-lb01-<mac6>/cmd/notify"]
  H1 --> I["ESPHome on_message<br/>esphome/+/cmd/notify"]
  I --> J["mac 校验 → ns_notify::push<br/>30 槽环形缓冲"]
  J --> K["首页铃铛角标 + 通知页"]
```

为什么绕这一圈：

| 环节 | 作用 |
| --- | --- |
| HA 原生通知 | 所有来源（Node-RED、HA 自动化、界面手动创建）统一走 `persistent_notification.create`，一条不漏，手机 App 上也看得到 |
| 模板传感器 | 把「创建通知」这个**服务调用事件**变成**实体状态变化**，Node-RED 的 `events:state` 节点才能监听 |
| Node-RED 清洗 | 屏幕只有 12px 字库（GB2312 + ASCII + 53 个 MDI 图标字形）和 480px 宽；HTML、emoji、超长行、生僻字都要在推之前处理掉 |
| 按面板补 mac | 固件校验载荷里的 `mac`，与面板编号不一致直接丢弃；一台一主题、一台一 mac，互不干扰 |
| 固件入库 | 再做一遍归一化 / 断条 / 硬折行 / 去重，放进 30 槽环形缓冲，供通知页翻看 |

---

## 1. HA 侧

### 1.1 触发源

任何地方调用一次：

```yaml
action: persistent_notification.create
data:
  title: "门铃"
  message: "有人按门铃<br>门口摄像头已抓拍"
  notification_id: "doorbell_20261230"
```

`<br>` 是允许的，HA App 会把它渲染成换行。

### 1.2 模板触发器传感器

放在 `template.yaml` 的 `template:`（或任意 `template:` 包）下，示例文件见
[`ha_mobile_panel_lb01/ha/hmp_lb01_notify_latest_sensor.yaml`](../ha_mobile_panel_lb01/ha/hmp_lb01_notify_latest_sensor.yaml)：

```yaml
- trigger:
    - trigger: event
      event_type: call_service
      event_data:
        domain: persistent_notification
        service: create
  sensor:
    - name: "最新通知"                 # 中文名被 HA 转拼音 → sensor.zui_xin_tong_zhi
      unique_id: notice_latest_20261208
      icon: mdi:bell-badge-outline
      state: "{{ now().strftime('%Y-%m-%d %H:%M:%S') }}"
      attributes:
        title: "{{ (trigger.event.data.service_data | default({})).title | default('通知') }}"
        message: >-
          ...（把 <br> 还原成换行、去 HTML 标签、压空行；首行若是【🕗时间】…则剥掉）
        notify_id: "{{ ...notification_id | default('') }}"
        time: "{{ now().strftime('%H:%M') }}"
        notice_time: >-
          ...（从首行【🕗时间】里抠出时间串）
        updated_at: "{{ now().isoformat() }}"
```

几个关键设计：

- **state 是时间戳而不是固定文本**：实体每次变更 state，Node-RED 的 `events:state` 才一定会触发；若 state 固定成「最新通知」，第二条起就不会再触发。
- **`message` 属性已经做了第一道清洗**：`<br>` → `\n`、去 HTML 标签、`&nbsp;` 还原、连续空行压缩。
- **`【🕗时间】12:34:56` 这种首行**被单独抠到 `notice_time` 属性里，`message` 只留正文（这样屏幕上不用显示那行时间标记）。
- 覆盖范围：Node-RED 的「系统通知」节点、HA 自动化、开发者工具/界面手动创建——只要最终走 `persistent_notification.create` 就会触发。

---

## 2. Node-RED 侧

流节点组成（从左到右）：

```
通知推屏(events:state) → 属性获取(function) → 拼装与清洗(function) → 补 mac · <mac6>(function) → MQTT → HMP-LB01(mqtt out)
```

### 2.1 通知推屏（events:state）

- 实体：`sensor.zui_xin_tong_zhi`
- 忽略 `unknown` / `unavailable`，只在状态变化时输出
- 输出：`msg.payload` = 状态字符串，`msg.data` = 完整事件数据（含 `new_state.attributes`）

### 2.2 属性获取（function）

从 `msg.data.new_state.attributes` 取 `title / message / notify_id`，并做归一化：

- **换行归一**：HA 模板里的 `'\n'` 在部分版本会被原样输出成「反斜杠 + n」两个字符，屏幕会把反斜杠过滤掉 → 正文挤成一行。这里把字面量 `\r\n` / `\n` / `\r` 和 `<br>` 统一还原成真换行。
- **15 秒去抖**：用 `notify_id + '|' + title + '|' + body` 作为签名，15 秒内同一签名只放行一次（HA 重启重渲染、同一通知重复触发时不刷屏）。
- 输出 `msg.title / msg.notify / msg.notify_id` 交给下一级。

### 2.3 拼装与清洗（function）——整条链路的核心

屏幕的约束：正文 12px、可用宽 450px；字库是 GB2312 + ASCII + 53 个 MDI 图标字形；正文支持 LVGL 的内联着色语法 `#RRGGBB 文字#`。不在字库里的字符会变方框，`#` 会破坏着色语法，超长行会被 LVGL 挤成一行顶到边。所以推送前按下面顺序处理：

| 步骤 | 做什么 | 为什么 |
| --- | --- | --- |
| 1 | 递归取值（`notify / message / text / content / payload / data`），`notify` 优先 | 兼容三种接线方式；`notify` 是进 HA 原生通知的那份正文，保证屏幕与手机一致 |
| 2 | `<br>` → 真换行；块级标签结束/开头 → 换行；`&nbsp; &lt; …` 还原；Markdown 图片/链接、HTML `<img>/<a>` 去壳留字；其余标签删掉；裸 URL 删掉 | 上游常用 `<br>` 拼正文，手机能渲染，屏不能 |
| 3 | `#` → 空格 | 屏幕用 `#RRGGBB 文本#` 做内联着色，正文裸 `#` 会把着色语法截断 |
| 4 | 连续 `━ ─ ═`（≥2）→ `—` | 字库没有 box-drawing 制表符，白名单会把它们删光，只剩空行；破折号能保住分隔效果 |
| 5 | 图标层（见下） | 屏幕画不了彩色 emoji |
| 6 | 字形白名单 `scrub`：逐字符只保留字库表 `CHARSET` 内的字符，以及完整的 `#RRGGBB 字形#` 标记 | 防止方框 / 怪符号；与固件 `hmp_lb01_charset.h` 用同一张字表 |
| 7 | 多空格压单空格、逐行 trim、3 连换行压 2 | 清理上游碎格式 |
| 8 | 条目断行 `splitItems`：「空格 + 1~2 位数字 + `.` 或 `、`」前断行 | 上游正文常是一段到底的流水（`…0Klx  1.【天气】…  2.【室内】…`），序号落在行中间像一堵墙；同时排除 `PM2.5`（前面不是空格）、`3.33km`（点后是数字）、`2026年`（没点） |
| 9 | 硬折行 `wrapLine`：每行 ≤ 425px | 正文可用宽 450px，右留 25px 留白；LVGL 的 `LV_LABEL_LONG_WRAP` 在宽度被文本重算时靠不住，直接插真换行 |
| 10 | 图标不许独占一行 `glueIconLines` | 避免出现「一行只有一个 ★」 |
| 11 | 标题 ≤ 24 字，正文 ≤ 3400 字节（UTF-8 安全截断 + `…`） | 设备端限制：标题 72 字节、正文 3500 字节；MQTT 接收缓冲 4096 字节 |
| 12 | 输出 `{"title":…,"message":…,"ts":秒级时间}` | 交给分支补 mac |

**折行细则**（NR 与固件同口径，双保险）：

- 宽度：汉字/全角/图标 12px，ASCII 7px，空格 3px。
- `#RRGGBB 字形#` 整段当原子，不拆开、不占宽（hex 不上屏）。
- 英文/数字词整段不拆：`PM2.5`、`1006hPa`、`3.33km/h`、`27°C` 不会被行宽劈开；超长词（>425px）才退化为逐字符。
- 禁则标点（`，。！？、；：）」』】》”’`）宁可挤在本行行尾，不落到下一行行首；折行处的空格吞掉。
- 行尾若孤零零挂着一个图标标记，连图标一起挪到下一行开头。

**图标层（emoji 过滤与映射）**：

- 只处理 `【…】` 段里的 emoji：按 A 层映射表（约 150 条，覆盖时钟/日期、信息、人物、状态、家居、设备/数值、天气、植物等）换成带色的 MDI 标记 `#RRGGBB 字形#`；没命中的统一换成 `★`（`F04CE`，琥珀 `FFD54F`）；段内一个图标都没有时补一个 `★`，保住「【图标 标签】」的版式。
- 正文其余 emoji（句中 `🌡️ 💧` 这类装饰）一律清掉。
- 标题里的 emoji 全部清掉：屏幕标题栏是固定的黄铃铛图标，标题只留纯文字。
- 一个 `【】` 里只保留一个图标（`capBrkIcon`），防止上游连写两个 emoji 挤爆标题。
- 新增可映射的 emoji：在 A 层映射表里加一行 `[emoji 码位, MDI 码位, "RRGGBB"]`，并确认该 MDI 码位已在屏幕字库（`hmp_lb01_charset.h`）里。

### 2.4 分支：补 mac + MQTT 出

清洗结果同时进两条分支，每条一个 function 把 `mac` 写进载荷，再接一个 MQTT out 节点：

```js
// 补 mac · <mac6>（每台 LB01 一条分支，各填本机 MAC 后 6 位）
const o = JSON.parse(msg.payload);
o.mac = "<mac6>";
msg.payload = JSON.stringify(o);
return msg;
```

| 节点 | 主题 | QoS | Retain |
| --- | --- | --- | --- |
| MQTT → HMP-LB01 | `esphome/ha-mobile-panel-lb01-<mac6>/cmd/notify` | 1 | false |

- **为什么 payload 必须带 mac**：固件订阅的是通配主题 `esphome/+/cmd/notify`（所有面板都能收到 broker 的这一层），靠载荷里的 `"mac"` 与自身编号（NVS 存的 MAC 后 6 位）比对来决定收不接收。只改主题不加 mac 会被静默丢弃。
- **为什么主题也要按设备分开**：固件同时按自身编号发布状态/日志到 `esphome/ha-mobile-panel-lb01-<mac6>/…`，主题分设备互不串；QoS 1 且不 retain（通知是瞬时事件，不需要 broker 回放）。
- **通配符提醒**：MQTT 的 `+` 必须独占一整层。`esphome/ha-mobile-panel-lb01-+/cmd/notify` 是**非法**写法（broker 会断连 / HA 触发器校验失败），只能写 `esphome/+/cmd/notify` 再用条件过滤前缀。
- **加一台新面板**：在「拼装与清洗」后面复制一条分支，改 mac 和主题后缀即可，固件不用动；HA 侧模板传感器也不用动。

---

## 3. MQTT 契约

- **Topic**：`esphome/ha-mobile-panel-lb01-<mac6>/cmd/notify`（`<mac6>` = 设备 MAC 后 6 位小写十六进制）
- **QoS**：1；**retain**：false
- **Payload**：JSON

| 字段 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- |
| `mac` | 是 | string | 6 位小写十六进制，与主题后缀一致、与面板 NVS 编号一致，否则丢弃 |
| `title` | 否 | string | 标题；屏端上限 72 字节（约 24 汉字），缺省「通知」 |
| `message` | 是 | string | 正文；可含 `\n`，可含 `#RRGGBB 文字#` 内联着色标记；上限 3500 字节（建议 ≤3400） |
| `ts` | 否 | number | Unix 时间戳，秒或毫秒都认（毫秒自动 /1000）；缺省用面板本地时间 |

纯文本载荷也能收：不是 JSON 时整段当 `message`——但**没有 mac 会被丢**，所以实际上还是要 JSON。

手测一条（不经过 HA/NR）：

```bash
mosquitto_pub -h <broker> -p 1883 -q 1 \
  -t "esphome/ha-mobile-panel-lb01-<mac6>/cmd/notify" \
  -m '{"mac":"<mac6>","title":"测试通知","message":"来自命令行的测试","ts":1798599241}'
```

---

## 4. 固件侧

### 4.1 接收与校验（`ha-mobile-panel-lb01.yaml` → `mqtt.on_message`）

```yaml
- topic: esphome/+/cmd/notify
  qos: 1
  then:
    - lambda: |-
        // 解析 JSON：mac / title / message / ts（毫秒→秒）
        // 载荷未带 mac、或 mac != hmp::mac6() → 直接 return（静默丢弃）
        // 非 JSON 或 title+message 都空 → 整段当 plain text
        ns_notify::push(nt, nm, nts);
        ESP_LOGI("hmp_notify", "入列 共%d条 未读%d条", ns_notify::count, ns_notify::unread);
    - script.execute: hmp_notify_refresh
    - if:  # 唤醒方式里勾了「通知」且当前熄屏/待机 → 唤醒并直接打开通知页
        condition: 'id(hmp_adopted) && id(hmp_wake_notify) && (id(hmp_screen_off) || id(hmp_standby))'
        then: [wake_screen, lvgl.page.show: notify_page]
```

### 4.2 入库 `ns_notify::push`（`ha_mobile_panel_lb01/include/hmp_lb01_notify_store.h`）

1. `normalize`：去 BOM、CRLF→LF、字面量 `\n`/`\t` 反转义、tab→空格、逐行 trim、连续空行压成 1 个。
2. `filter_known`：对照 `hmp_lb01_charset.h` 字库表剔除没字形的字符（和 NR 白名单同一思路，方框保险）。
3. 标题 `clip(…, 72B)`；正文先截 3300B（给折行插入的 `\n` 留余量）。
4. `split_items` → `wrap_hard`（≤425px）→ `clip(…, 3500B)`。
5. **去重**：遍历全部有效槽，标题 + 正文完全相同直接丢弃（QoS 1 重投、NR 重复推送都不会把未读数刷高；因为上方 `ts` 每次都变，所以只比标题和正文）。
6. 写入 30 槽环形缓冲：`head` 前移、`count` 饱和、新槽清 `read`、重算 `unread`、`rev++`。
7. 其它操作：`mark_read(i)`（翻到即已读）、`remove_at(i)`、`clear_all()`。

### 4.3 显示

- **首页铃铛角标**：`home_status_refresh.yaml` 每轮刷新取 `ns_notify::unread`，有未读就显示数字。
- **通知页**（`page_notify.yaml`）：
  - 标题行：固定黄铃铛 + 通知标题；右上角 `MM-DD HH:MM`（来自 `ts`）
  - 正文：12px 可滚动文本；换行与折行已在入库时插好
  - 底部页码：`当前 / 总数  未读 N`，左右翻页；进页把当前条标已读；支持全部删除
- **内联着色**：正文里 `#5AA9FF #` 这种写法由 LVGL 的 recolor 语法渲染成「蓝色图标」，NR 的图标映射就是靠它上色的。
- **字库**：`ui_font_notify` 是 GB2312 全量字库；53 个 MDI 字形码位在 `hmp_lb01_charset.h`。

---

## 5. 测试与排错

### 5.1 分段验证

1. **HA**：开发者工具 → 动作 → `persistent_notification.create`，`title=测试`、`message=第一行<br>第二行`。看 `sensor.zui_xin_tong_zhi` 的 state 是否变了、attributes 里 `message` 是否已变两行。
2. **NR**：在「属性获取」和「拼装与清洗」后面各挂一个 debug 节点，发一条通知，看最终 `msg.payload`（`title/message/ts`）是否正常。
3. **broker**：`mosquitto_sub -v -t 'esphome/+/cmd/notify'`，看 NR 实际发出的主题与载荷是否带 `mac`。
4. **固件**：串口日志里找 `hmp_notify: 入列 共N条 未读M条`；没看到说明被丢弃或未收到。
5. **屏幕**：首页铃铛角标、通知页内容与翻页。

### 5.2 常见症状对照

| 症状 | 可能原因 | 处理 |
| --- | --- | --- |
| 手机有通知、屏没反应 | 传感器没触发（不是走 `persistent_notification.create`）；NR 改了没点「部署」；载荷缺 `mac` 或 mac 写错；主题不一致 | 看传感器状态 → 抓 broker 报文 → 核对 mac |
| 屏上全是方框 / 缺字 | 字符不在字库（未清洗或字库没这个字） | 走 NR 清洗；要让新字符入屏则扩充 `hmp_lb01_charset.h` 重新生成并编译 |
| 图标变成 ★ | emoji 不在 A 层映射表里 | 在映射表加一行并确认 MDI 码位在字库里 |
| 整段挤成一行、没有换行 | 上游把换行转义成字面量 `\n`；或 `<br>` 没转真换行 | 确认走 `normNL` / `normalize`（NR 与固件都有，两边都要正常） |
| 同样一条通知显示两遍 / 未读数虚高 | 去重失效：清洗结果不稳定（ts 变化不影响去重，但标题正文有差异就会当成新条） | 看 NR 去抖 + 固件按标题+正文去重；确认重复投递内容逐字节一致 |
| 右端顶到边框 | 折行宽度没生效（没走清洗，或改了字号没同步 425px 口径） | 用 NR 清洗后的 `message`，别直接推原始长文本 |
| broker 断连 / HA 自动化校验失败 | MQTT 通配符 `+` 没独占一层（如 `...-+/cmd/notify`） | 只写 `esphome/+/cmd/notify` |
| 旧通知反复出现 | broker 上残留了 retained 消息 | 对旧主题发 retain=1 空载荷清除；通知发布一律 retain=false |
| 改了没生效 | NR 没部署 / 固件没重烧 / HA 自动化没重载 | 逐段确认 |

---

## 6. 各环节文件对照

| 环节 | 位置 |
| --- | --- |
| HA 模板传感器 | `template.yaml` → `template:` 下（示例副本：`ha_mobile_panel_lb01/ha/hmp_lb01_notify_latest_sensor.yaml`） |
| HA 主动推屏（可选，不经 NR） | `ha_mobile_panel_lb01/ha/hmp_display_notify_bridge.yaml`（`script.hmp_notify_to_screen` + 事件转发） |
| Node-RED 通知流 | Node-RED 编辑器（节点：通知推屏 / 属性获取 / 拼装与清洗 / 补 mac / MQTT 出） |
| 固件 MQTT 接收 | `ha-mobile-panel-lb01.yaml` → `mqtt.on_message` → `esphome/+/cmd/notify` |
| 通知存储与折行 | `ha_mobile_panel_lb01/include/hmp_lb01_notify_store.h`、`ha_mobile_panel_lb01/include/hmp_lb01_charset.h` |
| 通知页 UI | `ha_mobile_panel_lb01/ui_ha_mobile_panel_lb01/page_notify.yaml` |
| 首页未读角标 | `ha_mobile_panel_lb01/ui_ha_mobile_panel_lb01/home_status_refresh.yaml` |
