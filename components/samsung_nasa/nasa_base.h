#pragma once

#include <cmath>
#include <string>
#include <vector>
#include "nasa.h"
#include "nasa_device.h"

namespace esphome {
namespace samsung_nasa {

enum class ControllerMode : uint8_t;

// Answers with range and value of the FSV given in the request (indoor unit)
static const uint16_t FSV_INFO = 0x4612;

class NASA_Base {
 public:
  inline NASA_Base(const std::string label, const uint16_t message, const ControllerMode nasa_mode,
                   const NASA_Device *device)
      : label_{label}, message_{message}, nasa_mode_{nasa_mode}, device_{device} {};
  virtual ~NASA_Base() {};
  uint16_t get_message() const { return this->message_; }
  const std::string get_label() const { return this->label_; }
  ControllerMode get_mode() const { return this->nasa_mode_; }
  const std::string get_address() const { return this->device_->get_address(); }
  // Must implement in each component type
  virtual void on_receive(long value) = 0;
  // Structure messages (NASA type 3): payload without message number. Ignored unless a component overrides it.
  virtual void on_receive_structure(const uint8_t *data, uint8_t size) {}
  // Payload of the read for a structure message, empty if the message is not read
  virtual std::vector<uint8_t> get_read_payload() const {
    if (this->fsv_info_ == 0)
      return {};
    std::vector<uint8_t> payload(15, 0);
    payload[0] = this->fsv_info_ >> 8;
    payload[1] = this->fsv_info_ & 0xFF;
    return payload;
  }
  // FSV without a message of its own: read with the structure message FSV_INFO
  void set_fsv_info(uint16_t fsv) { this->fsv_info_ = fsv; }

 protected:
  // Answer of FSV_INFO: [FSV 2B] [available] [step] [unit] [min 2B] [max 2B] [value 2B] 01 00 00 00
  // The answers for all FSVs share one message number: false if this one is for another FSV
  bool parse_fsv_info_(const uint8_t *data, uint8_t size, float &result) const {
    if (this->fsv_info_ == 0 || size < 11 || ((data[0] << 8) | data[1]) != this->fsv_info_)
      return false;
    const auto word = [data](uint8_t i) { return (int16_t) ((data[i] << 8) | data[i + 1]); };
    const int16_t min = word(5), max = word(7), value = word(9);
    if (value == -1 && !(min < max && min <= -1 && max >= -1)) {
      result = NAN;  // FFFF = not available, unless -1 is a valid setting of this FSV
    } else {
      result = data[4] == 1 ? value / 10.0f : (float) value;  // unit 1 = temperature in 0.1
    }
    return true;
  }

  uint16_t fsv_info_{0};
  const std::string label_;
  const uint16_t message_;
  const ControllerMode nasa_mode_;
  const NASA_Device *const device_;
};

class NASA_Write : public NASA_Base {
 public:
  NASA_Write(const std::string label, const uint16_t message, const ControllerMode nasa_mode,
              const NASA_Device *device)
      : NASA_Base(label, message, nasa_mode, device) {};
  // Must implement in reach component type
  virtual void write(long value) = 0;
};

}  // namespace samsung_nasa
}  // namespace esphome