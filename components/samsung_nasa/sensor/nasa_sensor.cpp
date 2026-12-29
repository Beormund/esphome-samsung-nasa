#include "nasa_sensor.h"
#include <cmath>

namespace esphome {
namespace samsung_nasa {

void NASA_Sensor::on_receive(long value) {
  auto new_value = static_cast<float>(value);
  this->publish_state(new_value);
}

std::vector<uint8_t> NASA_Sensor::get_read_payload() const {
  if (this->fsv_info_ == 0)
    return {};
  std::vector<uint8_t> payload(15, 0);
  payload[0] = this->fsv_info_ >> 8;
  payload[1] = this->fsv_info_ & 0xFF;
  return payload;
}

// [FSV 2B] 01 [type] 01 [min 2B] [max 2B] [value 2B] 01 00 00 00; the answers for all FSVs share one message number
void NASA_Sensor::on_receive_structure(const uint8_t *data, uint8_t size) {
  if (this->fsv_info_ == 0 || size < 11 || ((data[0] << 8) | data[1]) != this->fsv_info_)
    return;
  const auto word = [data](uint8_t i) { return (int16_t) ((data[i] << 8) | data[i + 1]); };
  const int16_t min = word(5), max = word(7), value = word(9);
  // FFFF = not available, unless -1 is a valid setting of this FSV
  if (value == -1 && !(min < max && min <= -1 && max >= -1)) {
    this->publish_state(NAN);
    return;
  }
  // type 0x0A and the hysteresis settings 1061-1064 are in 0.1
  const bool tenths = data[3] == 0x0A || (this->fsv_info_ >= 1061 && this->fsv_info_ <= 1064);
  this->publish_state(tenths ? value / 10.0f : (float) value);
}

void NASA_Sensor::set_parent(NASA_Controller *controller) { this->controller_ = controller; }

}  // namespace samsung_nasa
}  // namespace esphome