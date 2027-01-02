"""COP, energy per mode, run times and starts, calculated from sensors that already exist.

Reads only: the component sends nothing on the bus and creates no NASA sensors of its own.
"""
import esphome.codegen as cg
import esphome.config_validation as cv
import esphome.final_validate as fv
# Import the classes, not the modules: sensor.py of this component would replace the name "sensor"
from esphome.components.binary_sensor import BinarySensor
from esphome.components.sensor import Sensor
from esphome.const import CONF_ID, CONF_UNIT_OF_MEASUREMENT
from esphome.core import CORE

CODEOWNERS = ["@mab-wien"]
AUTO_LOAD = ["sensor", "binary_sensor"]
MULTI_CONF = True

CONF_ENERGY_ID = "samsung_nasa_energy_id"
CONF_COMPRESSOR_FREQUENCY = "compressor_frequency"
CONF_VALVE_DHW = "valve_dhw"
CONF_OPERATION_MODE = "operation_mode"
CONF_HEAT_TOTAL = "heat_total"
CONF_ENERGY_TOTAL = "energy_total"
CONF_HEAT_POWER = "heat_power"
CONF_ELECTRIC_POWER = "electric_power"

samsung_nasa_energy_ns = cg.esphome_ns.namespace("samsung_nasa_energy")
SamsungNasaEnergy = samsung_nasa_energy_ns.class_("SamsungNasaEnergy", cg.PollingComponent)
Mode = samsung_nasa_energy_ns.enum("Mode")
Meter = samsung_nasa_energy_ns.enum("Meter")
HEAT = Meter.HEAT
ELECTRICITY = Meter.ELECTRICITY

# Factor to kWh and W. The unit comes from the sensor, so Wh and kWh cannot be mixed up.
METER_UNITS = {"kWh": 1.0, "Wh": 0.001, "MWh": 1000.0}
POWER_UNITS = {"W": 1.0, "kW": 1000.0}

# option: (message of the heat pump, units, meter)
METERS = {
    CONF_HEAT_TOTAL: ("0x4427", METER_UNITS, HEAT),
    CONF_ENERGY_TOTAL: ("0x8414", METER_UNITS, ELECTRICITY),
}
POWERS = {
    CONF_HEAT_POWER: ("0x4426", POWER_UNITS, HEAT),
    CONF_ELECTRIC_POWER: ("0x8413", POWER_UNITS, ELECTRICITY),
}
# Binary sensor or sensor with the code (0 = off)
ON_OFF_INPUTS = {
    CONF_VALVE_DHW: "0x4067",  # on = hot water
    "defrost": "0x402E",
    "pump": "0x4089",
    "booster_heater": "0x4087",
    "backup_heater": "0x406C",
}


def both_or_none(config):
    if (CONF_HEAT_POWER in config) != (CONF_ELECTRIC_POWER in config):
        raise cv.Invalid(
            f"The current COP needs both '{CONF_HEAT_POWER}' (0x4426) and '{CONF_ELECTRIC_POWER}' (0x8413)"
        )
    return config


CONFIG_SCHEMA = cv.All(
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(SamsungNasaEnergy),
            cv.Required(CONF_COMPRESSOR_FREQUENCY): cv.use_id(Sensor),  # 0x8238
            cv.Required(CONF_VALVE_DHW): cv.use_id(cg.EntityBase),
            cv.Required(CONF_HEAT_TOTAL): cv.use_id(Sensor),
            cv.Required(CONF_ENERGY_TOTAL): cv.use_id(Sensor),
            cv.Optional(CONF_HEAT_POWER): cv.use_id(Sensor),
            cv.Optional(CONF_ELECTRIC_POWER): cv.use_id(Sensor),
            cv.Optional(CONF_OPERATION_MODE): cv.use_id(Sensor),  # 0x4002, only to recognise cooling
            **{cv.Optional(key): cv.use_id(cg.EntityBase) for key in ON_OFF_INPUTS if key != CONF_VALVE_DHW},
        }
    ).extend(cv.polling_component_schema("60s")),
    both_or_none,
)


def unit_factor(config, key, units, full_config=None):
    """Factor of the unit the referenced sensor is configured with."""
    unit = fv.get_declaring_config(config[key], full_config).get(CONF_UNIT_OF_MEASUREMENT)
    if unit not in units:
        raise cv.Invalid(
            f"'{config[key]}' needs unit_of_measurement {' or '.join(units)}, found: {unit or 'none'}",
            path=[key],
        )
    return units[unit]


def check_on_off(config, key):
    """use_id accepts one class only, so the type is checked here."""
    declared = fv.get_declaring_config(config[key])[CONF_ID]
    if not any(declared.type.inherits_from(t) for t in (BinarySensor, Sensor)):
        raise cv.Invalid(f"'{config[key]}' is neither a binary sensor nor a sensor", path=[key])


def final_validate(config):
    for key in ON_OFF_INPUTS:
        if key in config:
            check_on_off(config, key)
    for key, (_, units, _) in {**METERS, **POWERS}.items():
        if key in config:
            unit_factor(config, key, units)
    return config


FINAL_VALIDATE_SCHEMA = final_validate


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    for key in (CONF_COMPRESSOR_FREQUENCY, CONF_OPERATION_MODE, *ON_OFF_INPUTS):
        if key in config:
            cg.add(getattr(var, f"set_{key}")(await cg.get_variable(config[key])))
    for setter, inputs in ((var.set_meter, METERS), (var.set_power, POWERS)):
        for key, (_, units, meter) in inputs.items():
            if key in config:
                factor = unit_factor(config, key, units, CORE.config)
                cg.add(setter(meter, await cg.get_variable(config[key]), factor))
