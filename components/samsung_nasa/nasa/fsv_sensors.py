"""Read-only FSVs: presets for sensor, text_sensor and binary_sensor, taken from the
tables of the writable components (numbers, selects, switches) and from fsv_info."""
import esphome.config_validation as cv
from esphome.core import Lambda
from esphome.const import (
    CONF_ACCURACY_DECIMALS,
    CONF_DATA,
    CONF_DEFAULTS,
    CONF_DEVICE_CLASS,
    CONF_ENTITY_CATEGORY,
    CONF_FILTERS,
    CONF_ICON,
    CONF_LAMBDA,
    CONF_OPTIONS,
    CONF_STEP,
    CONF_UNIT_OF_MEASUREMENT,
    ENTITY_CATEGORY_DIAGNOSTIC,
)
from .const import *
from .fsv import fsv
from .fsv_info import info_numbers, info_selects, info_switches
from .nasa_labels import nasa_labels
from .numbers import numbers
from .selects import selects
from .switches import switches

# Structure message that answers with range and value of the FSV given in the request
FSV_INFO_MESSAGE = 0x4612

FSV_NUMBER = cv.int_range(1000, 9999)

def preset(entry, defaults, **extra):
    defaults = {CONF_ENTITY_CATEGORY: ENTITY_CATEGORY_DIAGNOSTIC, **defaults}
    return {
        NASA_LABEL: entry[NASA_LABEL],
        NASA_MODE: entry[NASA_MODE],
        CONF_DEFAULTS: lambda: defaults,
        **extra
    }

def number_preset(entry):
    values = entry[CONF_DEFAULTS]() | entry[CONF_DATA]()
    unit = values[CONF_UNIT_OF_MEASUREMENT]
    defaults = {
        CONF_ICON: values[CONF_ICON],
        # one decimal if the scaling (* 0.1, / 60.0) or the step allows values in between
        CONF_ACCURACY_DECIMALS: 1 if "." in values[NASA_LAMBDA_FROM] or values[CONF_STEP] % 1 else 0,
    }
    if values[NASA_LAMBDA_FROM] != "return x;":
        defaults[CONF_FILTERS] = [{CONF_LAMBDA: Lambda(values[NASA_LAMBDA_FROM])}]
    if unit:  # a sensor with a device class needs a unit
        defaults[CONF_UNIT_OF_MEASUREMENT] = unit
        defaults[CONF_DEVICE_CLASS] = values[CONF_DEVICE_CLASS]
    return preset(entry, defaults)

def select_preset(entry):
    values = entry[CONF_DEFAULTS]()
    options = entry[CONF_DATA]()[CONF_OPTIONS]
    mapping = {index + values[NASA_OFFSET]: option for index, option in enumerate(options)}
    return preset(entry, {CONF_ICON: values[CONF_ICON]}, **{NASA_MAPPING: mapping})

def switch_preset(entry):
    return preset(entry, {CONF_ICON: entry[CONF_DEFAULTS]()[CONF_ICON]})

# Tables for each read-only component: FSVs with a message (key: message) and without (key: FSV)
SOURCES = {
    "sensor": (numbers, info_numbers, number_preset),
    "text_sensor": (selects, info_selects, select_preset),
    "binary_sensor": (switches, info_switches, switch_preset),
}

def fsv_preset(config, component):
    """Set the message for the FSV in config, return the preset in the format of the component's table."""
    if NASA_MESSAGE in config:
        raise cv.Invalid(f"Use either '{NASA_MESSAGE}' or '{NASA_FSV}'")
    code = config[NASA_FSV] = FSV_NUMBER(config[NASA_FSV])
    message = fsv.get(code)
    table, key = (0, message) if message is not None else (1, code)
    # FSVs without a definition are only available as sensor with the raw value
    expected = next((name for name, source in SOURCES.items() if key in source[table]), "sensor")
    # 0x4612 always contains the number as well
    if component != expected and not (component == "sensor" and message is None):
        raise cv.Invalid(f"Wrong component for FSV {code}. Re-implement as {expected}")
    config[NASA_MESSAGE] = FSV_INFO_MESSAGE if message is None else message
    if component != expected or key not in SOURCES[expected][table]:
        label = f"FSV_INFO_{code}" if message is None else nasa_labels[message]
        return preset({NASA_LABEL: label, NASA_MODE: CONTROLLER_MODE_FSV}, {})
    return SOURCES[component][2](SOURCES[component][table][key])
