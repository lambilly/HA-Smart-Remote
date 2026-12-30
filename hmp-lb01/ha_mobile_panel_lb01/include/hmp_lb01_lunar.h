// ==========================================================
// HMP 农历换算（2026-12-24 R14 首页大时钟下的农历日期，如「冬月十六」）
//   纯整数查表，无外部依赖，不占 HA 资源：
//   - 表覆盖 2020-2055 年（含闰月），编码同通行的 lunarInfo：
//       低 4 位 = 闰月月份(0=无)；bit15..bit4 = 十二个月大小(1=30天)；
//       bit16 = 闰月大小(1=30天)。
//   - 基准：2020 年春节 = 2020-01-25。
//   - 由 tools/gen_lunar_table.py 用 lunardate 生成并逐日校验通过，勿手改表。
// ==========================================================
#pragma once

#include <cstdint>
#include <cstdio>
#include <string>

namespace hmp_lunar {

static const int   kBaseYear   = 2020;
static const int   kBaseMonth  = 1;
static const int   kBaseDay    = 25;  // 2020 年春节公历日期
static const int   kYears      = 36;  // 2020..2055

// 每年一项（顺序对应 2020..2055）
static const uint32_t kInfo[kYears] = {
  0x07954, 0x06AA0, 0x0AD50, 0x05B52, 0x04B60, 0x0A6E6,  // 2020-2025
  0x0A4E0, 0x0D260, 0x0EA65, 0x0D530, 0x05AA0, 0x076A3,  // 2026-2031
  0x096D0, 0x04AFB, 0x04AD0, 0x0A4D0, 0x1D0B6, 0x0D250,  // 2032-2037
  0x0D520, 0x0DD45, 0x0B5A0, 0x056D0, 0x055B2, 0x049B0,  // 2038-2043
  0x0A577, 0x0A4B0, 0x0AA50, 0x1B255, 0x06D20, 0x0ADA0,  // 2044-2049
  0x14B63, 0x09370, 0x049F8, 0x04970, 0x064B0, 0x168A6,  // 2050-2055
};

inline int leap_month(uint32_t info) { return (int) (info & 0xF); }
inline int leap_days(uint32_t info) { return (info & 0x10000) ? 30 : 29; }
inline int month_days(uint32_t info, int m) { return (info & (0x10000 >> m)) ? 30 : 29; }

inline int year_days(uint32_t info) {
  int s = 0;
  for (int m = 1; m <= 12; m++) s += month_days(info, m);
  if (leap_month(info) != 0) s += leap_days(info);
  return s;
}

inline long days_from_civil(int y, int m, int d) {
  y -= (m <= 2);
  const long era = (y >= 0 ? y : y - 399) / 400;
  const unsigned yoe = (unsigned) (y - era * 400);
  const unsigned doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + (unsigned) d - 1;
  const unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
  return era * 146097 + (long) doe - 719468;
}

inline const char *month_name(int m, bool leap) {
  static const char *N[13] = {"", "正月", "二月", "三月", "四月", "五月", "六月",
                              "七月", "八月", "九月", "十月", "冬月", "腊月"};
  static char buf[16];
  if (leap) snprintf(buf, sizeof(buf), "闰%s", N[m]);
  return leap ? buf : N[m];
}

inline const char *day_name(int d) {
  static const char *N[31] = {"", "初一", "初二", "初三", "初四", "初五", "初六", "初七", "初八", "初九", "初十",
                              "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十",
                              "廿一", "廿二", "廿三", "廿四", "廿五", "廿六", "廿七", "廿八", "廿九", "三十"};
  if (d < 1 || d > 30) return "";
  return N[d];
}

// 公历 → 农历月/日；返回 false 表示超出表范围
inline bool solar_to_lunar(int y, int m, int d, int &lm, int &ld, bool &leap) {
  long off = days_from_civil(y, m, d) - days_from_civil(kBaseYear, kBaseMonth, kBaseDay);
  if (off < 0) return false;
  int idx = 0;
  while (idx < kYears) {
    int yd = year_days(kInfo[idx]);
    if (off < yd) break;
    off -= yd;
    idx++;
  }
  if (idx >= kYears) return false;
  uint32_t info = kInfo[idx];
  int mon = 1;
  bool is_leap = false;
  int md = month_days(info, mon);
  for (;;) {
    if (off < md) break;
    off -= md;
    if (!is_leap && leap_month(info) == mon) {
      is_leap = true;
      md = leap_days(info);
    } else {
      is_leap = false;
      mon++;
      if (mon > 12) return false;
      md = month_days(info, mon);
    }
  }
  lm = mon;
  ld = (int) off + 1;
  leap = is_leap;
  return true;
}

// 公历 → 「冬月十六」「正月初一」「闰六月初五」；超范围返回空串
inline std::string text(int y, int m, int d) {
  int lm = 0, ld = 0;
  bool leap = false;
  if (!solar_to_lunar(y, m, d, lm, ld, leap)) return std::string();
  char buf[40];
  snprintf(buf, sizeof(buf), "%s%s", month_name(lm, leap), day_name(ld));
  return std::string(buf);
}

}  // namespace hmp_lunar
