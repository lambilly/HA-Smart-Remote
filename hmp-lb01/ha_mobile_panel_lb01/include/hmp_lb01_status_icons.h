#pragma once
// R86：首页 / 待机页三状态图标配色（通知铃铛 / 手机在线 / 车位）
//   首页与待机同一套语义色：
//     通知：有未读 黄 0xFFD54F / 无 灰 0x93A9C4（仅颜色，不再显示数字）
//     手机：无在线 灰 / Nova13 橙 / Nova12 粉 / 都在线 绿
//     车位：空闲 绿 / 轩逸 橙 / 比亚迪 粉 / 其它(未知) 灰
//   数据来源（HA 数据帧）：ov_dev_a_online（binary_sensor.lam_nova13 = Nova13）、
//     ov_dev_b_online（binary_sensor.su_nova12 = Nova12）、ov_parking（sensor.parking_status）
#include <cmath>
#include <string>

namespace hmp_status {

inline bool dev_online(float v) { return std::isfinite(v) && v > 0.5f; }

inline uint32_t notify_color(int unread) { return unread > 0 ? 0xFFD54F : 0x93A9C4; }

inline uint32_t phone_color(float dev_a, float dev_b) {
  const bool a = dev_online(dev_a);
  const bool b = dev_online(dev_b);
  if (a && b) return 0x59D98B;   // 都在线 绿
  if (a) return 0xFFA726;        // Nova13 橙
  if (b) return 0xFF7EB3;        // Nova12 粉
  return 0x93A9C4;               // 无在线手机 灰
}

inline uint32_t parking_color(const std::string &st) {
  if (st.find("空闲") != std::string::npos) return 0x59D98B;   // 空闲 绿
  if (st.find("轩逸") != std::string::npos) return 0xFFA726;   // 轩逸 橙
  if (st.find("比亚") != std::string::npos) return 0xFF7EB3;   // 比亚迪 粉
  return 0x93A9C4;                                             // 未知 / 其它 灰
}

}  // namespace hmp_status
