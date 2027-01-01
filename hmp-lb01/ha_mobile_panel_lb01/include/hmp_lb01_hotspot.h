#pragma once
// HMP 配网热点名、MQTT 设备名与 MQTT 根主题共用的设备编号工具（R68/R70）
//   一份通用固件刷两台机子：开机自动把本机硬件 MAC 后 6 位与完整 MAC 写入 NVS，
//   之后热点名、MQTT 设备名、MQTT 主题根全部按它运行时生成，无需手动输入。
#include <cstdio>
#include <cstring>
#include <string>
#include "esphome/core/helpers.h"
#ifdef USE_ESP32
#include <esp_wifi.h>
#endif
#ifdef USE_MQTT
#include "esphome/components/mqtt/mqtt_client.h"
#endif

namespace hmp {

// 芯片硬件 MAC 后 6 位（小写十六进制），用作默认值
inline std::string hardware_mac6() {
  std::string m = esphome::get_mac_address_pretty();  // 形如 "XX:XX:XX:XX:XX:XX"
  std::string hex;
  hex.reserve(12);
  for (char c : m) {
    if (c == ':') continue;
    if (c >= 'A' && c <= 'Z') c = char(c + 32);
    hex += c;
  }
  if (hex.size() < 6) return "000000";
  return hex.substr(hex.size() - 6);
}

// 从 NVS 读取的设备编号；为空时回退硬件 MAC 后 6 位
inline std::string &mac6_store() {
  static std::string s_mac6;
  return s_mac6;
}

inline std::string mac6() {
  const std::string &s = mac6_store();
  return s.empty() ? hardware_mac6() : s;
}

// 设置设备编号（由 on_boot 用本机硬件 MAC 后 6 位写入，与 NVS 保持同步）
inline void set_mac6(const std::string &v) { mac6_store() = v; }

// 完整 MAC（形如 "XX:XX:XX:XX:XX:XX"），用于首次接入引导页最后一行展示；
// 优先取 NVS 中用户输入并保存的完整 MAC，否则取芯片硬件 MAC。
inline std::string &mac_full_store() {
  static std::string s_mac_full;
  return s_mac_full;
}

inline std::string mac_full() {
  const std::string &s = mac_full_store();
  return s.empty() ? esphome::get_mac_address_pretty() : s;
}

// 设置完整 MAC（由 on_boot 用 esphome::get_mac_address_pretty() 写入）
inline void set_mac_full(const std::string &v) { mac_full_store() = v; }

inline std::string hotspot_ssid() { return "HMP-LB01 Hotspot " + mac6(); }

inline std::string mqtt_device_name() { return "HMP-LB01 MQTT " + mac6(); }

inline std::string mqtt_root() { return "esphome/ha-mobile-panel-lb01-" + mac6(); }

inline std::string mqtt_topic(const std::string &suffix) { return mqtt_root() + "/" + suffix; }

// 运行时把 ESPHome MQTT 的 topic_prefix / birth / will / log_topic 切换到带本机 <mac6> 的根
//   与 on_boot 及首次接入保存 MAC 后调用；LWT 与日志因此也不会在两台之间互相覆盖
#ifdef USE_MQTT
inline void apply_mqtt_prefix() {
  auto *cli = esphome::mqtt::global_mqtt_client;
  if (cli == nullptr) return;
  const std::string root = mqtt_root();
  cli->set_topic_prefix(root);
  const std::string status = root + "/status";
  esphome::mqtt::MQTTMessage birth;
  birth.topic = status;
  birth.payload = "online";
  birth.qos = 0;
  birth.retain = true;
  cli->set_birth_message(std::move(birth));
  esphome::mqtt::MQTTMessage will;
  will.topic = status;
  will.payload = "offline";
  will.qos = 0;
  will.retain = true;
  cli->set_last_will(std::move(will));
  // R99（同步 HMP）：mqtt.log_topic.topic 只接受编译期固定字符串（非 templatable），
  //   所有 LB01 默认都会写到 esphome/ha-mobile-panel-lb01/state/logs 互相覆盖。
  //   log_message_.topic 是完整主题（publish 不加 topic_prefix），这里随 root 同步切换。
  //   qos/retain 沿用 log_topic 配置默认值（0 / true）。
  esphome::mqtt::MQTTMessage log;
  log.topic = mqtt_topic("state/logs");
  log.payload = "";
  log.qos = 0;
  log.retain = true;
  cli->set_log_message_template(std::move(log));
}
#else
inline void apply_mqtt_prefix() {}
#endif

// wifi.ap.ssid 在 ESPHome 中只接受编译期字符串（非 templatable），
// 因此在 AP 启动后用 ESP-IDF API 把 SSID 改为 "HMP-LB01 Hotspot <mac6>"。
// 幂等：已是目标 SSID 时不调用 esp_wifi_set_config，避免打断已连接客户端。
#ifdef USE_ESP32
inline void apply_hotspot_ssid() {
  wifi_config_t cfg;
  std::memset(&cfg, 0, sizeof(cfg));
  if (esp_wifi_get_config(WIFI_IF_AP, &cfg) != ESP_OK) return;
  const std::string ssid = hotspot_ssid();
  if (ssid.size() >= sizeof(cfg.ap.ssid)) return;
  if (std::strncmp(reinterpret_cast<const char *>(cfg.ap.ssid), ssid.c_str(), ssid.size()) == 0 &&
      cfg.ap.ssid[ssid.size()] == '\0')
    return;
  std::memset(cfg.ap.ssid, 0, sizeof(cfg.ap.ssid));
  std::memcpy(cfg.ap.ssid, ssid.c_str(), ssid.size());
  cfg.ap.ssid_len = 0;  // 0 = 按字符串长度广播 SSID
  esp_wifi_set_config(WIFI_IF_AP, &cfg);
}
#else
inline void apply_hotspot_ssid() {}
#endif

}  // namespace hmp
