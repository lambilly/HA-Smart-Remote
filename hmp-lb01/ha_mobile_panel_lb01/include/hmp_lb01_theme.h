#pragma once
#include <stdint.h>

// HMP 六主题统一色板：固件状态巡检与主题/卡片脚本共用，
// 避免 1s 巡检把已应用的主题底色与边框色硬编码覆写回深蓝。
namespace hmp_pal {
  inline int idx(int th) { return (th < 0 || th > 5) ? 0 : th; }
  inline uint32_t card(int th)  { static const uint32_t C[6] = {0x16345C, 0x2B313B, 0x1B3B2E, 0x33244D, 0x3A2A14, 0x3A1C28}; return C[idx(th)]; }
  inline uint32_t edge(int th)  { static const uint32_t C[6] = {0x25476F, 0x363D48, 0x2C5040, 0x4E3868, 0x6B4E22, 0x6E3348}; return C[idx(th)]; }
  inline uint32_t icon(int th)  { static const uint32_t C[6] = {0x204A78, 0x424B59, 0x2E5E48, 0x513A73, 0x523A1A, 0x52283A}; return C[idx(th)]; }
  inline uint32_t sel(int th)   { static const uint32_t C[6] = {0x2A5A8C, 0x3D4552, 0x2C5A44, 0x5B3E86, 0x6B4A1E, 0x6E2E45}; return C[idx(th)]; }
  inline uint32_t unsel(int th) { static const uint32_t C[6] = {0x0F2038, 0x1B2026, 0x142B21, 0x211632, 0x241809, 0x251017}; return C[idx(th)]; }
  inline uint32_t acc(int th)   { static const uint32_t C[6] = {0x4FC3F7, 0xAEB8C4, 0x59D98B, 0xB89CFF, 0xFFB74D, 0xFF7E9C}; return C[idx(th)]; }
  // 灯光开启态底色（参考 HCP 暖橙深底 0x33270F，全不透明）；琥珀/酒红底色本身偏暖，加亮一档保证开关态可辨
  inline uint32_t lit(int th)   { static const uint32_t C[6] = {0x33270F, 0x33270F, 0x33270F, 0x33270F, 0x4E3714, 0x4A2A12}; return C[idx(th)]; }
  inline uint32_t togg(int th)  { static const uint32_t C[6] = {0x33445E, 0x3D4552, 0x2F4A3D, 0x46365E, 0x4E3A1F, 0x4D2635}; return C[idx(th)]; }
  inline uint8_t opa(int copa)  { if (copa < 0) copa = 0; if (copa > 100) copa = 100; return (uint8_t) (255 * copa / 100); }
}  // namespace hmp_pal
