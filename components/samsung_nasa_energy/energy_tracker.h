// Splits the energy meters, run time and starts of the heat pump by operating mode.
// Pure calculation without ESPHome dependencies, so it can be tested on a PC.
//
// The meters (heat 0x4427, electricity 0x8414) arrive about once a minute. Each increase is split by time between the
// modes that were active since the previous reading. Everything is kept in RAM: after a restart the values start at 0,
// Home Assistant continues counting because the sensors are total_increasing. A defrost counts to the mode it happens
// in and is also kept separately.
#pragma once
#include <cmath>
#include <cstdint>

namespace esphome {
namespace samsung_nasa_energy {

enum Mode : uint8_t { HEATING = 0, DHW = 1, COOLING = 2, IDLE = 3, UNKNOWN = 4, MODE_COUNT = 5 };
enum Meter : uint8_t { HEAT = 0, ELECTRICITY = 1, METER_COUNT = 2 };

class EnergyTracker {
 public:
  static bool runs(Mode mode) { return mode == HEATING || mode == DHW || mode == COOLING; }

  // Credit the elapsed time to the previous state, then take over the new one.
  void set_state(uint32_t now_ms, Mode mode, bool defrost) {
    this->advance(now_ms);
    if (this->mode_ == IDLE && runs(mode))
      this->starts_[mode]++;
    this->mode_ = mode;
    this->defrost_ = defrost && (mode == HEATING || mode == DHW);
  }

  void advance(uint32_t now_ms) {
    if (this->has_time_) {
      const double dt = static_cast<uint32_t>(now_ms - this->last_ms_);  // correct across the overflow of millis()
      this->run_ms_[this->mode_] += dt;
      if (this->defrost_)
        this->defrost_run_ms_ += dt;
      for (auto &m : this->meters_) {
        m.mode_ms[this->mode_] += dt;
        if (this->defrost_)
          m.defrost_ms += dt;
      }
    }
    this->last_ms_ = now_ms;
    this->has_time_ = true;
  }

  // New meter reading in kWh. Returns true if an increase was split.
  bool set_reading(Meter meter, float reading, uint32_t now_ms) {
    this->advance(now_ms);
    MeterState &m = this->meters_[meter];
    if (!std::isfinite(reading) || reading <= 0)
      return false;  // not a valid reading
    if (!m.has_reading) {
      m.restart(reading);
      return false;
    }
    const double increase = static_cast<double>(reading) - static_cast<double>(m.reading);
    if (increase == 0)
      return false;
    double sum_ms = 0;
    for (double t : m.mode_ms)
      sum_ms += t;
    if (increase < 0 && increase > -0.05)
      return false;  // small rounding variation, keep the old reading
    // Step back (meter replaced) or implausible jump (more than MAX_KW since the last reading): start again, split nothing
    if (increase < 0 || increase > MAX_KW * sum_ms / MS_PER_HOUR + 0.05) {
      m.restart(reading);
      return false;
    }
    if (sum_ms <= 0) {
      m.kwh[this->mode_] += increase;
      if (this->defrost_)
        m.defrost_kwh += increase;
    } else {
      for (int i = 0; i < MODE_COUNT; i++)
        m.kwh[i] += increase * m.mode_ms[i] / sum_ms;
      m.defrost_kwh += increase * m.defrost_ms / sum_ms;
    }
    m.restart(reading);
    return true;
  }

  float kwh(Meter meter, Mode mode) const { return this->meters_[meter].kwh[mode]; }
  float defrost_kwh(Meter meter) const { return this->meters_[meter].defrost_kwh; }
  float hours(Mode mode) const { return this->run_ms_[mode] / MS_PER_HOUR; }
  float defrost_hours() const { return this->defrost_run_ms_ / MS_PER_HOUR; }
  uint32_t starts(Mode mode) const { return this->starts_[mode]; }
  Mode mode() const { return this->mode_; }
  bool defrost() const { return this->defrost_; }

 protected:
  static constexpr double MS_PER_HOUR = 3.6e6;
  static constexpr double MAX_KW = 30.0;

  struct MeterState {
    bool has_reading{false};
    float reading{0};
    double mode_ms[MODE_COUNT]{};  // time per mode since the last reading
    double defrost_ms{0};
    double kwh[MODE_COUNT]{};
    double defrost_kwh{0};

    void restart(float value) {
      this->has_reading = true;
      this->reading = value;
      for (auto &t : this->mode_ms)
        t = 0;
      this->defrost_ms = 0;
    }
  };

  Mode mode_{UNKNOWN};
  bool defrost_{false};
  bool has_time_{false};
  uint32_t last_ms_{0};
  MeterState meters_[METER_COUNT];
  double run_ms_[MODE_COUNT]{};
  double defrost_run_ms_{0};
  uint32_t starts_[MODE_COUNT]{};
};

}  // namespace samsung_nasa_energy
}  // namespace esphome
