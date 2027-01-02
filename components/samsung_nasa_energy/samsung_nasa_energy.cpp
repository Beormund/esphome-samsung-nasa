#include "samsung_nasa_energy.h"
#include "esphome/core/hal.h"
#include "esphome/core/log.h"

namespace esphome {
namespace samsung_nasa_energy {

static const char *const TAG = "samsung_nasa_energy";
static const float MIN_ELECTRIC_POWER = 100.0f;  // W, below this a COP says nothing

static bool valid(const sensor::Sensor *s) { return s != nullptr && s->has_state() && std::isfinite(s->state); }

// Publish real changes only. NAN is sent once.
static void publish(sensor::Sensor *s, float value) {
  if (s == nullptr)
    return;
  if (s->has_state() && (s->get_raw_state() == value || (std::isnan(s->get_raw_state()) && std::isnan(value))))
    return;
  s->publish_state(value);
}

static float round2(float value) { return std::round(value * 100.0f) / 100.0f; }

void SamsungNasaEnergy::setup() {
  this->frequency_->add_on_state_callback([this](float) { this->state_changed_(); });
  if (this->operation_mode_ != nullptr)
    this->operation_mode_->add_on_state_callback([this](float) { this->state_changed_(); });
  for (auto *input : {&this->valve_dhw_, &this->defrost_, &this->pump_, &this->booster_heater_, &this->backup_heater_})
    input->add_on_change([this]() { this->state_changed_(); });
  for (Meter meter : {HEAT, ELECTRICITY}) {
    if (this->meter_[meter] != nullptr)
      this->meter_[meter]->add_on_state_callback([this, meter](float) { this->reading_received_(meter); });
    // Every reception counts, also an unchanged value that a delta filter does not pass on
    if (this->power_[meter] != nullptr)
      this->power_[meter]->add_on_raw_state_callback([this, meter](float) { this->power_received_(meter); });
  }
}

void SamsungNasaEnergy::update() {
  this->tracker_.advance(millis());
  this->publish_();
}

// Modes of 0x4002: 1 cooling, 11 automatic, cooling at the moment
bool SamsungNasaEnergy::cooling_() const {
  return valid(this->operation_mode_) && (this->operation_mode_->state == 1 || this->operation_mode_->state == 11);
}

void SamsungNasaEnergy::state_changed_() {
  Mode mode = UNKNOWN;
  if (valid(this->frequency_)) {
    if (this->frequency_->state <= 0) {
      mode = IDLE;
    } else if (this->valve_dhw_.known()) {
      mode = this->valve_dhw_.on() ? DHW : (this->cooling_() ? COOLING : HEATING);
    }
  }
  this->tracker_.set_state(millis(), mode, this->defrost_.on());
  this->publish_state_();
  this->publish_();
}

void SamsungNasaEnergy::reading_received_(Meter meter) {
  this->tracker_.set_reading(meter, this->meter_[meter]->state * this->meter_factor_[meter], millis());
  this->publish_();
}

// Heat output and power consumption arrive at different times, each about once a minute.
// A COP is calculated when both have been received since the last one.
void SamsungNasaEnergy::power_received_(Meter meter) {
  this->power_fresh_[meter] = true;
  if (!this->power_fresh_[HEAT] || !this->power_fresh_[ELECTRICITY])
    return;
  this->power_fresh_[HEAT] = this->power_fresh_[ELECTRICITY] = false;
  // The raw value comes before the filters of the sensor: wait for the filtered one
  this->defer("cop", [this]() { this->publish_cop_current_(); });
}

void SamsungNasaEnergy::publish_cop_current_() {
  float cop = NAN;
  if (valid(this->frequency_) && this->frequency_->state > 0 && valid(this->power_[HEAT]) &&
      valid(this->power_[ELECTRICITY])) {
    const float heat = this->power_[HEAT]->state * this->power_factor_[HEAT];
    const float electric = this->power_[ELECTRICITY]->state * this->power_factor_[ELECTRICITY];
    if (electric >= MIN_ELECTRIC_POWER)
      cop = heat / electric;
  }
  publish(this->cop_current_, cop);
}

void SamsungNasaEnergy::publish_() {
  for (Meter meter : {HEAT, ELECTRICITY}) {
    for (int i = 0; i < MODE_COUNT; i++)
      publish(this->energy_[meter][i], this->tracker_.kwh(meter, static_cast<Mode>(i)));
    publish(this->energy_defrost_[meter], this->tracker_.defrost_kwh(meter));
  }
  for (int i = 0; i < MODE_COUNT; i++) {
    const Mode mode = static_cast<Mode>(i);
    publish(this->runtime_[i], this->tracker_.hours(mode));
    publish(this->starts_[i], this->tracker_.starts(mode));
    // COP per mode since the start of the ESP, as soon as 1 kWh of electricity has been counted
    const float electric = this->tracker_.kwh(ELECTRICITY, mode);
    if (electric >= 1.0f)
      publish(this->cop_mode_[i], round2(this->tracker_.kwh(HEAT, mode) / electric));
  }
  publish(this->runtime_defrost_, this->tracker_.defrost_hours());
  if (valid(this->meter_[HEAT]) && valid(this->meter_[ELECTRICITY]) && this->meter_[ELECTRICITY]->state > 0) {
    publish(this->cop_total_, round2(this->meter_[HEAT]->state * this->meter_factor_[HEAT] /
                                     (this->meter_[ELECTRICITY]->state * this->meter_factor_[ELECTRICITY])));
  }
}

void SamsungNasaEnergy::publish_state_() {
#ifdef USE_TEXT_SENSOR
  if (this->state_ == nullptr || !valid(this->frequency_) || !this->valve_dhw_.known())
    return;
  if (this->pump_.configured() && !this->pump_.known())
    return;
  const bool compressor = this->frequency_->state > 0;
  const bool dhw = this->valve_dhw_.on();
  const char *state = "Idle";
  if (this->defrost_.on()) {
    state = "Defrost";
  } else if (compressor || this->backup_heater_.on()) {
    state = dhw ? "DHW" : (compressor && this->cooling_() ? "Cooling" : "Heating");
  } else if (this->booster_heater_.on()) {
    state = "DHW";
  } else if (this->pump_.on()) {
    state = "Pump only";  // before and after the compressor, or frost protection
  }
  if (!this->state_->has_state() || this->state_->get_raw_state() != state)
    this->state_->publish_state(state);
#endif
}

void SamsungNasaEnergy::dump_config() {
  ESP_LOGCONFIG(TAG, "Samsung NASA Energy:");
  LOG_SENSOR("  ", "Compressor frequency", this->frequency_);
  LOG_SENSOR("  ", "Heat meter", this->meter_[HEAT]);
  LOG_SENSOR("  ", "Electricity meter", this->meter_[ELECTRICITY]);
  LOG_SENSOR("  ", "Heat output", this->power_[HEAT]);
  LOG_SENSOR("  ", "Power consumption", this->power_[ELECTRICITY]);
  LOG_UPDATE_INTERVAL(this);
}

}  // namespace samsung_nasa_energy
}  // namespace esphome
