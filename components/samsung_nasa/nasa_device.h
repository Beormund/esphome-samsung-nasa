#pragma once

#include "nasa.h"
#include "nasa_address.h"
#include <string>

namespace esphome {
namespace samsung_nasa {

// Every device answers a read sent to this address with its own address as the source
static const char *const AUTO_ADDRESS = "b0.ff.ff";

class NASA_Device {
 public:
  NASA_Device(const std::string address, const AddressClass address_class)
      : address_{address}, address_class_{address_class}, auto_address_{address == AUTO_ADDRESS} {};
  // Auto address (Wi-Fi kit, 62.xx.xx in the config): AUTO_ADDRESS until the device is heard, then its real address.
  const std::string get_address() const { return this->address_; };
  AddressClass get_address_class() const { return this->address_class_; };
  bool is_auto_address() const { return this->auto_address_; }
  // Take over the address the device currently uses. Returns true if it changed.
  bool update_address(const std::string &source) {
    if (!this->auto_address_ || source == this->address_)
      return false;
    const Address address = Address::parse(source);
    // channel != 0, 00 and ff are only used while the device registers on the bus
    if (address.klass != this->address_class_ || address.channel != 0x00 || address.address == 0x00 ||
        address.address == 0xFF)
      return false;
    this->address_ = source;
    return true;
  }

 protected:
  std::string address_;               // E.g. "20.00.00"
  const AddressClass address_class_;  // E.g. 0x20
  const bool auto_address_;
};

}  // namespace samsung_nasa
}  // namespace esphome