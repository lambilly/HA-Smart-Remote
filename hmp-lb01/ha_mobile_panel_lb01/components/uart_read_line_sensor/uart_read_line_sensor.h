#pragma once

#include "esphome/core/component.h"
#include "esphome/components/uart/uart.h"
#include "esphome/components/text_sensor/text_sensor.h"

namespace esphome {
namespace uart_read_line_sensor {

// 2026-12-24 HCP 适配：ESPHome 2026.12 移除了 UARTDevice::readline()，
// 改为逐字节 read() + 本机行缓冲，\r 或 \n 均可作为行尾（兼容 ASRPRO 的 \r / \r\n）。
class UartReadLineTextSensor : public Component, public uart::UARTDevice, public text_sensor::TextSensor {
 public:
  explicit UartReadLineTextSensor(uart::UARTComponent *parent) : uart::UARTDevice(parent) {}

  void loop() override {
    while (this->available()) {
      int c = this->read();
      if (c < 0)
        break;
      if (c == '\r' || c == '\n') {
        if (this->pos_ > 0) {
          this->buffer_[this->pos_] = '\0';
          this->publish_state(std::string(this->buffer_));
          this->pos_ = 0;
          // publish_state 会同步触发 ASR 调度脚本（MQTT 上报 / 提示音 / 唤醒亮屏 /
          // LVGL 切页）。ASR-PRO 在 listening 期间可能连发多行，若在同一个 loop()
          // 里串行跑完所有重活，主循环会被长时间占用（实测 loop_time 冲到 3250ms，
          // 触发 task watchdog）。一次 loop 只投递一行，剩余字节下一轮继续。
          break;
        }
      } else if (c >= 0x20 || c == '\t') {
        if (this->pos_ < sizeof(this->buffer_) - 1)
          this->buffer_[this->pos_++] = static_cast<char>(c);
      }
    }
  }

 protected:
  char buffer_[81]{};
  size_t pos_{0};
};

}  // namespace uart_read_line_sensor
}  // namespace esphome
