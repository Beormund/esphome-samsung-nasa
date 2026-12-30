#pragma once

#include "esphome/core/component.h"
#include "nasa.h"
#include "nasa_base.h"
#include "nasa_client.h"
#include "nasa_device.h"
#include <map>
#include <set>
#include <vector>

namespace esphome {
namespace samsung_nasa {

class NASA_Controller : public PollingComponent {
 public:
  NASA_Controller(NASA_Client *nasa_client) : nasa_client_{nasa_client} {};
  void setup() override;
  void update() override;
  void loop() override { this->structure_dispatcher_.update(); }
  void write(const std::string &address, const uint16_t &number, long value);
  void read(const std::vector<uint16_t> &numbers);
  // type: NASA data type (2 = Write, 3 = Request); write() always uses Request
  void write_as(const std::string &address, uint16_t number, long value, uint8_t type);
  void read_from(const std::string &address, const std::vector<uint16_t> &numbers);
  // type: NASA data type (1 = Read, 2 = Write), as observed on the bus for this message
  void send_structure(const std::string &address, uint16_t number, uint8_t type, const std::vector<uint8_t> &payload);
  // Queue the read of a structure message (one per second). Returns false if the component has no read payload.
  bool read_structure(NASA_Base *component);
  void register_device(NASA_Device *device);
  void register_component(NASA_Base *component);
  void set_debug_log_messages(bool value) { debug_log_messages = value; }
  void set_debug_log_messages_raw(bool value) { debug_log_raw_bytes = value; }
  void set_debug_log_undefined_messages(bool value) { debug_log_undefined_messages = value; }
  // true: the initial read after boot and the read that confirms a write are sent to the device address
  // instead of the broadcast address
  void set_source_address(const std::string &value) { Address::set_my_address(value); }
  void set_addressed_reads(bool value) {
    this->addressed_reads_ = value;
    this->nasa_client_->set_addressed_reads(value);
  }
  void register_address(const std::string &address);
  // true: known structure messages (e.g. serial number, micom) are read once after boot as well
  void set_structure_reads(bool value) { this->structure_reads_ = value; }

 protected:
  // read after boot: structure messages of the components, each device and message once
  void read_structures_();
  bool reads_structure_(NASA_Base *component) const;
  bool structure_reads_{false};
  // Answers are long and each needs its own request, so one per second
  BatchDispatcher<NASA_Base *> structure_dispatcher_{100, 1, 1000};
  bool addressed_reads_{false};
  // false (and a warning) for a write to a device whose address is not known yet
  bool can_write_(const std::string &address, uint16_t number) const;
  std::map<std::string, NASA_Device *> devices_;
  std::set<std::string> addresses_;
  std::map<uint16_t, std::vector<NASA_Base *>> components_;
  NASA_Client *nasa_client_;
};

}  // namespace samsung_nasa
}  // namespace esphome