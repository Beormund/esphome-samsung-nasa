import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.components import sensor
from esphome.const import (
    DEVICE_CLASS_DURATION,
    DEVICE_CLASS_ENERGY,
    ICON_COUNTER,
    STATE_CLASS_MEASUREMENT,
    STATE_CLASS_TOTAL_INCREASING,
    UNIT_HOUR,
    UNIT_KILOWATT_HOURS,
)

from . import (
    CONF_ELECTRIC_POWER,
    CONF_ENERGY_ID,
    ELECTRICITY,
    HEAT,
    Mode,
    SamsungNasaEnergy,
)
import esphome.final_validate as fv

DEPENDENCIES = ["samsung_nasa_energy"]

COP = sensor.sensor_schema(icon="mdi:heat-pump-outline", accuracy_decimals=2, state_class=STATE_CLASS_MEASUREMENT)
ENERGY = sensor.sensor_schema(
    unit_of_measurement=UNIT_KILOWATT_HOURS,
    device_class=DEVICE_CLASS_ENERGY,
    state_class=STATE_CLASS_TOTAL_INCREASING,
    accuracy_decimals=3,
)
RUNTIME = sensor.sensor_schema(
    unit_of_measurement=UNIT_HOUR,
    device_class=DEVICE_CLASS_DURATION,
    state_class=STATE_CLASS_TOTAL_INCREASING,
    accuracy_decimals=2,
)
STARTS = sensor.sensor_schema(icon=ICON_COUNTER, state_class=STATE_CLASS_TOTAL_INCREASING, accuracy_decimals=0)

CONF_COP_CURRENT = "cop_current"
MODES = {
    "heating": Mode.HEATING,
    "dhw": Mode.DHW,
    "cooling": Mode.COOLING,
    "idle": Mode.IDLE,
    "unknown": Mode.UNKNOWN,
}
RUNNING = ("heating", "dhw", "cooling")

# option: (schema, setter, arguments before the sensor)
OUTPUTS = {
    CONF_COP_CURRENT: (COP, "set_cop_current_sensor", ()),
    "cop_total": (COP, "set_cop_total_sensor", ()),
    **{f"cop_{m}": (COP, "set_cop_mode_sensor", (MODES[m],)) for m in RUNNING},
    **{f"heat_{m}": (ENERGY, "set_energy_sensor", (HEAT, mode)) for m, mode in MODES.items()},
    "heat_defrost": (ENERGY, "set_energy_defrost_sensor", (HEAT,)),
    **{f"energy_{m}": (ENERGY, "set_energy_sensor", (ELECTRICITY, mode)) for m, mode in MODES.items()},
    "energy_defrost": (ENERGY, "set_energy_defrost_sensor", (ELECTRICITY,)),
    **{f"runtime_{m}": (RUNTIME, "set_runtime_sensor", (MODES[m],)) for m in (*RUNNING, "idle")},
    "runtime_defrost": (RUNTIME, "set_runtime_defrost_sensor", ()),
    **{f"starts_{m}": (STARTS, "set_starts_sensor", (MODES[m],)) for m in RUNNING},
}

CONFIG_SCHEMA = cv.All(
    cv.Schema(
        {
            cv.GenerateID(CONF_ENERGY_ID): cv.use_id(SamsungNasaEnergy),
            **{cv.Optional(key): schema for key, (schema, _, _) in OUTPUTS.items()},
        }
    ),
    cv.has_at_least_one_key(*OUTPUTS),
)


def final_validate(config):
    hub = fv.get_declaring_config(config[CONF_ENERGY_ID])
    if CONF_COP_CURRENT in config and CONF_ELECTRIC_POWER not in hub:
        raise cv.Invalid(
            "Needs 'heat_power' and 'electric_power' under samsung_nasa_energy", path=[CONF_COP_CURRENT]
        )
    return config


FINAL_VALIDATE_SCHEMA = final_validate


async def to_code(config):
    parent = await cg.get_variable(config[CONF_ENERGY_ID])
    for key, (_, setter, args) in OUTPUTS.items():
        if key in config:
            cg.add(getattr(parent, setter)(*args, await sensor.new_sensor(config[key])))
