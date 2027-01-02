import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.components import text_sensor

from . import CONF_ENERGY_ID, SamsungNasaEnergy

DEPENDENCIES = ["samsung_nasa_energy"]

CONF_OPERATING_STATE = "operating_state"

# States: Heating, DHW, Cooling, Defrost, Pump only, Idle. Translate them with a 'map' filter.
CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_ENERGY_ID): cv.use_id(SamsungNasaEnergy),
        cv.Required(CONF_OPERATING_STATE): text_sensor.text_sensor_schema(icon="mdi:state-machine"),
    }
)


async def to_code(config):
    parent = await cg.get_variable(config[CONF_ENERGY_ID])
    cg.add(parent.set_state_text_sensor(await text_sensor.new_text_sensor(config[CONF_OPERATING_STATE])))
