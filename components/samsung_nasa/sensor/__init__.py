import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.components import sensor
from esphome.const import (
    CONF_DEFAULTS,
    CONF_DELTA,
    CONF_FILTERS,
    CONF_OR,
    CONF_TYPE_ID,
)
from esphome.core import CORE
from ..nasa.nasa import NASA_Sensor
from ..nasa.nasa_labels import nasa_labels
from ..nasa.const import (
    NASA_FSV,
    NASA_LABEL,
    NASA_MESSAGE,
    NASA_MODE,
)
from .. import (
    nasa_item_base_schema,
    validate_delta,
    NASA_CONTROLLER_ID,
    NASA_DEVICE_ID
)
from ..nasa.fsv_sensors import FSV_INFO_MESSAGE, FSV_NUMBER, fsv_preset
from ..nasa.sensors import sensors


AUTO_LOAD = ["samsung_nasa"]
DEPENDENCIES = ["samsung_nasa"]

CONF_DELTA_FILTER_ID = "delta_filter_id"

def validate(config):
    if NASA_FSV in config:
        nasa_sensor = fsv_preset(config, "sensor")
    elif NASA_MESSAGE in config:
        nasa_sensor = sensors.get(config[NASA_MESSAGE])
    else:
        return config

    nasa_message = config[NASA_MESSAGE]

    # --- Sensor found → Auto-Config
    if nasa_sensor is not None:
        # Required sensor values
        config[NASA_LABEL] = nasa_sensor.get(NASA_LABEL)
        config[NASA_MODE] = nasa_sensor.get(NASA_MODE)

        # Load preset values (if available)
        defaults_fn = nasa_sensor.get(CONF_DEFAULTS)
        if callable(defaults_fn):
            defaults = defaults_fn() or {}

            # --- FILTERS: merge filters safely ---
            default_filters = defaults.get(CONF_FILTERS, [])
            user_filters = config.get(CONF_FILTERS, [])
            if CONF_DELTA in config:  # replaces a delta filter of the preset
                default_filters = [f for f in default_filters if CONF_DELTA not in f]

            # use defensive copies
            filters = list(default_filters) + list(user_filters)

            # Merge defaults into config (excluding filters) and
            # apply defaults only if the user did not define a value ---            
            for key, value in defaults.items():
                if key != CONF_FILTERS:
                    config.setdefault(key, value)
                    
            # Explicitly set result
            config[CONF_FILTERS] = filters

    #--- Unknown sensor ---
    else:
        config.setdefault(
            NASA_LABEL,
            nasa_labels.get(nasa_message, "NASA_UNKNOWN_LABEL")
        )
    # --- Logging ---
    label = "Auto" if nasa_sensor else "User"
    cv._LOGGER.log(
        cv.logging.INFO,
        "{} configured NASA message {} as sensor component"
        .format(label, nasa_message)
    )
    return config

nasa_schema = cv.All(
    cv.Schema(
        {
            cv.Optional(NASA_MESSAGE): cv.hex_int,
            cv.Optional(NASA_FSV): FSV_NUMBER,
        },
        extra=cv.ALLOW_EXTRA
    ),
    validate
)

def has_delta(filters):
    return any(CONF_DELTA in f or has_delta(f.get(CONF_OR, [])) for f in filters)

def validate_one_delta(config):
    if CONF_DELTA in config and has_delta(config.get(CONF_FILTERS, [])):
        raise cv.Invalid(f"Use either '{CONF_DELTA}' or a delta filter")
    return config

CONFIG_SCHEMA = cv.All(
    nasa_schema,
    sensor.sensor_schema(NASA_Sensor)
    .extend(
        {
            cv.GenerateID(): cv.declare_id(NASA_Sensor),
            cv.Required(NASA_MESSAGE): cv.hex_int,
            cv.Optional(NASA_FSV): FSV_NUMBER,
            cv.Optional(CONF_FILTERS): sensor.validate_filters,
            cv.Optional(CONF_DELTA): validate_delta,
            cv.GenerateID(CONF_DELTA_FILTER_ID): cv.declare_id(sensor.DeltaFilter)
        }
    )
    .extend(nasa_item_base_schema),
    validate_one_delta
)

def with_delta(config):
    """Add the delta filter as the last one: 'delta' of the sensor, else the one of samsung_nasa."""
    filters = config.get(CONF_FILTERS, [])
    if CONF_DELTA in config:
        delta = config[CONF_DELTA]
    elif has_delta(filters):
        return config
    else:
        delta = CORE.config["samsung_nasa"].get(CONF_DELTA)
    if delta is None:
        return config
    delta_filter = {CONF_DELTA: delta, CONF_TYPE_ID: config[CONF_DELTA_FILTER_ID]}
    return {**config, CONF_FILTERS: [*filters, delta_filter]}

async def to_code(config):
    config = with_delta(config)
    device = await cg.get_variable(config[NASA_DEVICE_ID])
    controller = await cg.get_variable(config[NASA_CONTROLLER_ID])
    var_sensor = await sensor.new_sensor(
        config,
        config[NASA_LABEL],
        config[NASA_MESSAGE],
        config[NASA_MODE],
        device
    )
    if NASA_FSV in config and config[NASA_MESSAGE] == FSV_INFO_MESSAGE:
        cg.add(var_sensor.set_fsv_info(config[NASA_FSV]))
    cg.add(var_sensor.set_parent(controller))
    cg.add(controller.register_component(var_sensor))
