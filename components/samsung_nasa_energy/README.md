# samsung_nasa_energy

Calculates COP, energy per mode, run times and compressor starts from sensors you already have. It only reads: nothing is sent on the bus and no extra NASA sensors are created. Optional, `samsung_nasa` works without it.

```yaml
external_components:
  - source: github://Beormund/esphome-samsung-nasa
    components: [samsung_nasa, samsung_nasa_energy]

samsung_nasa_energy:
  compressor_frequency: compressor_frequency  # sensor 0x8238
  valve_dhw: three_way_valve                  # 0x4067, on = hot water
  heat_total: heat_total                      # sensor 0x4427
  energy_total: energy_total                  # sensor 0x8414 or the sensor of your own electricity meter
  # optional
  heat_power: heat_power                      # sensor 0x4426, needed for the current COP
  electric_power: electric_power              # sensor 0x8413 or your own power meter, needed for the current COP
  defrost: defrost_active                     # 0x402E
  operation_mode: operation_mode              # sensor 0x4002, recognises cooling
  pump: water_pump                            # 0x4089, for the operating state
  booster_heater: booster_heater              # 0x4087, for the operating state
  backup_heater: backup_heater                # 0x406C, for the operating state

sensor:
  - platform: samsung_nasa_energy
    cop_current: {name: COP Current}
    cop_total: {name: COP Total}
    energy_heating: {name: Energy Heating}
    energy_dhw: {name: Energy DHW}

text_sensor:
  - platform: samsung_nasa_energy
    operating_state: {name: Operating State}
```

The values are ids of your sensors. On/off values can be a `binary_sensor` or a `sensor` with the code. The units are read from the sensors (Wh, kWh, MWh and W, kW), another unit stops the build with a message.

## Sensors

All are optional and take the usual sensor options.

| Option | Meaning |
|---|---|
| `cop_current` | heat output / power consumption, each time both values have arrived. Unknown while the compressor is off or below 100 W |
| `cop_total` | `heat_total` / `energy_total`. Only correct if both meters have counted since the same day |
| `cop_heating`, `cop_dhw`, `cop_cooling` | COP per mode since the last restart of the ESP, from 1 kWh of electricity |
| `heat_heating`, `heat_dhw`, `heat_cooling`, `heat_idle`, `heat_unknown`, `heat_defrost` | heat per mode in kWh |
| `energy_heating`, `energy_dhw`, `energy_cooling`, `energy_idle`, `energy_unknown`, `energy_defrost` | electricity per mode in kWh |
| `runtime_heating`, `runtime_dhw`, `runtime_cooling`, `runtime_idle`, `runtime_defrost` | hours per mode |
| `starts_heating`, `starts_dhw`, `starts_cooling` | compressor starts, counted for the mode the compressor starts in |

`operating_state` is one of `Heating`, `DHW`, `Cooling`, `Defrost`, `Pump only`, `Idle`. Use a `map` filter for other texts.

## How it works

- Each increase of a meter is split by time between the modes that were active since the previous reading. The mode comes from the compressor frequency and the 3-way valve. Without a valid frequency or valve position it is `unknown`.
- A defrost counts to the mode it happens in and is also listed separately.
- The values are kept in RAM and start at 0 after a restart. Home Assistant continues counting because the sensors are `total_increasing`.
- A step back or an implausible jump of a meter, for example after the meter was replaced, starts the counting again and is not split.
- Cooling is recognised by the codes 1 and 11 of `0x4002`. It has not been tested on a unit that cools.
