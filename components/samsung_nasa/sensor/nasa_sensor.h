#pragma once

#include "../nasa_base.h"
#include "../nasa_controller.h"
#include "esphome/components/sensor/sensor.h"

namespace esphome {
namespace samsung_nasa {

class NASA_Sensor : public sensor::Sensor, public NASA_Base {
 public:
  inline NASA_Sensor(const std::string label, const uint16_t message, const ControllerMode nasa_mode,
                     const NASA_Device *device)
      : NASA_Base(label, message, nasa_mode, device) {};
  void on_receive(long value) override;
  void on_receive_structure(const uint8_t *data, uint8_t size) override;
  // FSV without a message of its own: read with the structure message FSV_INFO
  void set_fsv_info(uint16_t fsv) { this->fsv_info_ = fsv; }
  std::vector<uint8_t> get_read_payload() const override;
  void set_parent(NASA_Controller *controller);

 protected:
  NASA_Controller *controller_{nullptr};
  uint16_t fsv_info_{0};
};

}  // namespace samsung_nasa
}  // namespace esphome