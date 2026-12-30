#include "nasa_binary_sensor.h"
#include "esphome/core/log.h"

namespace esphome {
namespace samsung_nasa {

void NASA_BinarySensor::on_receive(long value) {
  this->publish_state(value != 0);
}

void NASA_BinarySensor::on_receive_structure(const uint8_t *data, uint8_t size) {
  float value;
  if (this->parse_fsv_info_(data, size, value) && !std::isnan(value))
    this->on_receive((long) value);
}

void NASA_BinarySensor::set_parent(NASA_Controller *controller) { this->controller_ = controller; }

}  // namespace samsung_nasa
}  // namespace esphome