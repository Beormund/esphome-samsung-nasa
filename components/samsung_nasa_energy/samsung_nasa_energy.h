#pragma once
#include "esphome/core/component.h"
#include "esphome/core/defines.h"
#include "esphome/components/sensor/sensor.h"
#include "esphome/components/binary_sensor/binary_sensor.h"
#ifdef USE_TEXT_SENSOR
#include "esphome/components/text_sensor/text_sensor.h"
#endif
#include "energy_tracker.h"

namespace esphome {
namespace samsung_nasa_energy {

// On/off value of the heat pump, either from a binary sensor or from a sensor with the code (0 = off)
class OnOffInput {
 public:
  void set(binary_sensor::BinarySensor *s) { this->binary_ = s; }
  void set(sensor::Sensor *s) { this->code_ = s; }
  bool configured() const { return this->binary_ != nullptr || this->code_ != nullptr; }
  bool known() const {
    if (this->binary_ != nullptr)
      return this->binary_->has_state();
    return this->code_ != nullptr && this->code_->has_state() && std::isfinite(this->code_->state);
  }
  bool on() const {
    return this->known() && (this->binary_ != nullptr ? this->binary_->state : this->code_->state != 0);
  }
  template<typename F> void add_on_change(F callback) {
    if (this->binary_ != nullptr)
      this->binary_->add_on_state_callback([callback](bool) { callback(); });
    if (this->code_ != nullptr)
      this->code_->add_on_state_callback([callback](float) { callback(); });
  }

 protected:
  binary_sensor::BinarySensor *binary_{nullptr};
  sensor::Sensor *code_{nullptr};
};

// Calculates COP, energy per mode, run times and starts from existing sensors. Reads only, sends nothing on the bus.
class SamsungNasaEnergy : public PollingComponent {
 public:
  void setup() override;
  void update() override;
  void dump_config() override;
  float get_setup_priority() const override { return setup_priority::DATA; }

  // Inputs. The factor converts the unit of the sensor to kWh or W.
  void set_compressor_frequency(sensor::Sensor *s) { this->frequency_ = s; }
  void set_operation_mode(sensor::Sensor *s) { this->operation_mode_ = s; }
  template<typename T> void set_valve_dhw(T *s) { this->valve_dhw_.set(s); }
  template<typename T> void set_defrost(T *s) { this->defrost_.set(s); }
  template<typename T> void set_pump(T *s) { this->pump_.set(s); }
  template<typename T> void set_booster_heater(T *s) { this->booster_heater_.set(s); }
  template<typename T> void set_backup_heater(T *s) { this->backup_heater_.set(s); }
  void set_meter(Meter meter, sensor::Sensor *s, float factor) {
    this->meter_[meter] = s;
    this->meter_factor_[meter] = factor;
  }
  void set_power(Meter meter, sensor::Sensor *s, float factor) {
    this->power_[meter] = s;
    this->power_factor_[meter] = factor;
  }

  // Outputs, all optional
  void set_cop_current_sensor(sensor::Sensor *s) { this->cop_current_ = s; }
  void set_cop_total_sensor(sensor::Sensor *s) { this->cop_total_ = s; }
  void set_cop_mode_sensor(Mode mode, sensor::Sensor *s) { this->cop_mode_[mode] = s; }
  void set_energy_sensor(Meter meter, Mode mode, sensor::Sensor *s) { this->energy_[meter][mode] = s; }
  void set_energy_defrost_sensor(Meter meter, sensor::Sensor *s) { this->energy_defrost_[meter] = s; }
  void set_runtime_sensor(Mode mode, sensor::Sensor *s) { this->runtime_[mode] = s; }
  void set_runtime_defrost_sensor(sensor::Sensor *s) { this->runtime_defrost_ = s; }
  void set_starts_sensor(Mode mode, sensor::Sensor *s) { this->starts_[mode] = s; }
#ifdef USE_TEXT_SENSOR
  void set_state_text_sensor(text_sensor::TextSensor *s) { this->state_ = s; }
#endif

 protected:
  bool cooling_() const;
  void state_changed_();
  void reading_received_(Meter meter);
  void power_received_(Meter meter);
  void publish_();
  void publish_cop_current_();
  void publish_state_();

  EnergyTracker tracker_;

  sensor::Sensor *frequency_{nullptr};
  sensor::Sensor *operation_mode_{nullptr};
  OnOffInput valve_dhw_;
  OnOffInput defrost_;
  OnOffInput pump_;
  OnOffInput booster_heater_;
  OnOffInput backup_heater_;
  sensor::Sensor *meter_[METER_COUNT]{};
  sensor::Sensor *power_[METER_COUNT]{};
  float meter_factor_[METER_COUNT]{1, 1};
  float power_factor_[METER_COUNT]{1, 1};
  bool power_fresh_[METER_COUNT]{};

  sensor::Sensor *cop_current_{nullptr};
  sensor::Sensor *cop_total_{nullptr};
  sensor::Sensor *cop_mode_[MODE_COUNT]{};
  sensor::Sensor *energy_[METER_COUNT][MODE_COUNT]{};
  sensor::Sensor *energy_defrost_[METER_COUNT]{};
  sensor::Sensor *runtime_[MODE_COUNT]{};
  sensor::Sensor *runtime_defrost_{nullptr};
  sensor::Sensor *starts_[MODE_COUNT]{};
#ifdef USE_TEXT_SENSOR
  text_sensor::TextSensor *state_{nullptr};
#endif
};

}  // namespace samsung_nasa_energy
}  // namespace esphome
