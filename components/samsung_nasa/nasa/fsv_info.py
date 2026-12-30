"""FSVs without a message of their own: read with 0x4612 (FSV info), therefore read-only.
Same format as numbers, selects and switches, but the key is the FSV. The unit scales the
value in its answer, so there are no lambdas. Texts and ranges: MIM-E03EN user manual and
the answers of an EHS Mono."""
from esphome.const import (
    CONF_DATA,
    CONF_DEFAULTS,
    DEVICE_CLASS_DURATION,
    DEVICE_CLASS_EMPTY,
    ICON_THERMOMETER,
    ICON_TIMELAPSE,
    UNIT_KELVIN,
    UNIT_MINUTE,
)
from .const import *
from .numbers import fsv_numeric_data, number_defaults
from .selects import fsv_select_data, select_defaults
from .switches import bool_defaults, fsv_switch_data

def fsv_info(code, data, defaults):
    return {
        NASA_LABEL: f"FSV_INFO_{code}",
        NASA_MODE: CONTROLLER_MODE_FSV,
        CONF_DATA: data,
        CONF_DEFAULTS: defaults
    }

def hysteresis(code, min_val):
    return fsv_info(
        code,
        fsv_numeric_data(code, min_val, 7, 0.5),
        number_defaults(DEVICE_CLASS_EMPTY, UNIT_KELVIN, ICON_THERMOMETER)
    )

def pump_at_thermo_off(code):
    return fsv_info(code, fsv_select_data(
        code,
        ["Pump off", "Pump on", "Pump 7 min off / 3 min on"],
        de=["Pumpe aus", "Pumpe ein", "Pumpe 7 min aus / 3 min ein"]
    ), select_defaults())

info_numbers = {
    1061: hysteresis(1061, 0),  # water outlet, heating
    1062: hysteresis(1062, 1),  # water outlet, cooling
    1063: hysteresis(1063, 0),  # room, heating
    1064: hysteresis(1064, 1),  # room, cooling
    # Minimum operating time after thermo-on
    6022: fsv_info(
        6022,
        fsv_numeric_data(6022, 5, 30),
        number_defaults(DEVICE_CLASS_DURATION, UNIT_MINUTE, ICON_TIMELAPSE)
    ),
}

info_selects = {
    # Inverter pump, minimum PWM output
    4054: fsv_info(4054, fsv_select_data(4054, ["25 %", "35 %", "45 %", "55 %"]), select_defaults()),
    4062: pump_at_thermo_off(4062),  # zone 1
    4063: pump_at_thermo_off(4063),  # zone 2
    # TDM products only
    5033: fsv_info(5033, fsv_select_data(
        5033,
        ["Air to air (A2A)", "Domestic hot water (DHW)"],
        de=["Klimagerät (Luft-Luft)", "Warmwasser"]
    ), select_defaults()),
    # Output for a valve or a pump, see 2091, 2092 and 4061
    6041: fsv_info(6041, fsv_select_data(
        6041,
        ["2-way valve", "Secondary pump"],
        de=["2-Wege-Ventil", "Sekundärpumpe"]
    ), select_defaults()),
}

info_switches = {
    # Optional thermo-on/off in heating
    6031: fsv_info(6031, fsv_switch_data(6031), bool_defaults()),
}
