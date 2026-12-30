from esphome import automation
import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.core import CORE
from esphome.components import uart
from esphome.components.sensor import FILTER_REGISTRY
from esphome import pins
from esphome.cpp_helpers import gpio_pin_expression
from .nasa.const import (
    ADDRESS_CLASS_UNDEFINED,
    FSV_LANGUAGES,
    MODELS,
    NASA_FSV_LANGUAGE,
    NASA_MODEL
)
from esphome.const import (
    CONF_DELTA,
    CONF_ID, 
    CONF_FLOW_CONTROL_PIN
)
import re
from .nasa.const import (
    NASA_LABEL,
    NASA_MODE,
    NASA_TYPE
)
from .nasa.nasa import (
    samsung_nasa_ns, 
    controller_mode,
    address_class,
    CONTROLLER_MODE_STATUS, 
    ADDRESS_CLASS_LABELS,
    NASA_Base,
    NASA_Write
)


MULTI_CONF = False
CODEOWNERS = ["Beormund"]
DEPENDENCIES = ["uart"]
MODEL_REGISTRY = {}

NASA_Controller = samsung_nasa_ns.class_("NASA_Controller", cg.PollingComponent)
NASA_Request_Read_Action = samsung_nasa_ns.class_("NASA_Request_Read_Action")
NASA_Request_Write_Action = samsung_nasa_ns.class_("NASA_Request_Write_Action")
NASA_Send_Structure_Action = samsung_nasa_ns.class_("NASA_Send_Structure_Action")
NASA_Request_Write_As_Action = samsung_nasa_ns.class_("NASA_Request_Write_As_Action")
NASA_Client = samsung_nasa_ns.class_("NASA_Client", cg.PollingComponent, uart.UARTDevice)
NASA_Device = samsung_nasa_ns.class_("NASA_Device")
NASA_CONTROLLER_ID = "nasa_controller_id"
NASA_CLIENT = "nasa_client"
NASA_CLIENT_ID =  "nasa_client_id"
NASA_SILENCE_INTERVAL = "silence_interval"
NASA_RETRY_INTERVAL = "retry_interval"
NASA_MIN_RETRIES = "min_retries"
NASA_SEND_TIMEOUT = "send_timeout"
NASA_DEVICE_ID = "nasa_device_id"
NASA_DEVICE_ADDRESS = "address"
NASA_DEVICE_CLASS = "class"
NASA_DEVICES = "devices"
NASA_DEBUG_LOG_MESSAGES = "debug_log_messages"
NASA_DEBUG_LOG_MESSAGES_RAW = "debug_log_messages_raw"
NASA_DEBUG_LOG_UNDEFINED_MESSAGES = "debug_log_undefined_messages"
NASA_ADDRESSED_READS = "addressed_reads"
NASA_STRUCTURE_READS = "structure_reads"
NASA_SOURCE_ADDRESS = "source_address"
# The Wi-Fi kit can change its bus address: 62.xx.xx takes the address from the bus
NASA_AUTO_ADDRESS = "b0.ff.ff"
auto_address_pattern = re.compile("62\\.xx\\.xx", re.IGNORECASE)
address_pattern = re.compile("([0-9a-f]{2})(?:\\.[0-9a-f]{2}){2}", re.IGNORECASE)

def validate_delta(value):
    """Value of a delta filter; null = no delta filter."""
    return None if value is None else FILTER_REGISTRY[CONF_DELTA].schema(value)

def validate_source_address(value):
    value = cv.string_strict(value)
    if re.fullmatch(r"80\.[0-9a-f]{2}\.[0-9a-f]{2}", value, re.IGNORECASE) is None:
        raise cv.Invalid("Source address must be in class 80 (e.g. 80.ff.00 or 80.ff.02)")
    return value.lower()

def device_validator(config):
    if auto_address_pattern.fullmatch(config[NASA_DEVICE_ADDRESS]):
        config[NASA_DEVICE_ADDRESS] = NASA_AUTO_ADDRESS
        config[NASA_DEVICE_CLASS] = address_class(cv.hex_int(0x62))
        cv._LOGGER.info("Auto configured NASA device 62.xx.xx as WIFI Kit unit, address detected on the bus")
        return config
    if (m := address_pattern.match(config[NASA_DEVICE_ADDRESS])) is not None:
        group = m.group(1)
        address_class_hex = cv.hex_int(int(group,16))
        address_label = ADDRESS_CLASS_LABELS.get(
            address_class_hex,
            ADDRESS_CLASS_LABELS[ADDRESS_CLASS_UNDEFINED])
        config[NASA_DEVICE_CLASS] = address_class(address_class_hex)
        cv._LOGGER.log(
            cv.logging.INFO, 
            "Auto configured NASA device {} as {} unit ({})".format(
                config[NASA_DEVICE_ADDRESS], address_label, address_class_hex
            )
        )
    else:
        raise cv.Invalid("Device address invalid. Valid example: 20.00.00")
    return config

device_schema = cv.All(    
    cv.Schema(
        {        
            cv.GenerateID(): cv.declare_id(NASA_Device),
            cv.Required(NASA_DEVICE_ADDRESS):cv.string_strict
        }
    ),
    device_validator
)

client_schema = cv.Schema(
    {
        cv.GenerateID(NASA_CLIENT_ID): cv.declare_id(NASA_Client),
        cv.Optional(CONF_FLOW_CONTROL_PIN): pins.gpio_output_pin_schema,
        cv.Optional(NASA_SILENCE_INTERVAL, default=100): cv.int_range(50, 1000),
        cv.Optional(NASA_RETRY_INTERVAL, default=500): cv.int_range(200, 5000),
        cv.Optional(NASA_MIN_RETRIES, default= 1): cv.int_range(1, 10),
        cv.Optional(NASA_SEND_TIMEOUT, default=4000): cv.int_range(1000, 10000)                    
    }
).extend(cv.polling_component_schema("10s"))

CONFIG_SCHEMA = cv.Schema(
        {
            cv.GenerateID(NASA_CONTROLLER_ID): cv.declare_id(NASA_Controller),
            cv.Required(NASA_CLIENT): client_schema,
            cv.Optional(NASA_DEBUG_LOG_MESSAGES, default=False): cv.boolean,
            cv.Optional(NASA_DEBUG_LOG_MESSAGES_RAW, default=False): cv.boolean,
            cv.Optional(NASA_DEBUG_LOG_UNDEFINED_MESSAGES, default=False): cv.boolean,
            cv.Optional(NASA_ADDRESSED_READS, default=False): cv.boolean,
            cv.Optional(NASA_STRUCTURE_READS, default=False): cv.boolean,
            cv.Optional(NASA_SOURCE_ADDRESS, default="80.ff.00"): validate_source_address,
            # delta filter for all sensors of the component that have none of their own
            cv.Optional(CONF_DELTA): validate_delta,
            cv.Required(NASA_DEVICES): cv.ensure_list(device_schema),
            cv.Optional(NASA_MODEL, default="STANDARD"): cv.one_of(*MODELS, upper=True),
            # Texts of the FSV options, without it the short texts used so far
            cv.Optional(NASA_FSV_LANGUAGE): cv.one_of(*FSV_LANGUAGES, lower=True)
        }
    ).extend(uart.UART_DEVICE_SCHEMA).extend(cv.polling_component_schema("30s"))

nasa_item_base_schema = cv.Schema( 
    {
        cv.GenerateID(NASA_CONTROLLER_ID): cv.use_id(NASA_Controller),
        cv.Required(NASA_DEVICE_ID): cv.use_id(NASA_Device),
        cv.Required(NASA_LABEL): cv.string_strict,
        cv.Optional(NASA_MODE, default=CONTROLLER_MODE_STATUS): controller_mode
    }    
)

@automation.register_action(
    "samsung_nasa.request_read",
    NASA_Request_Read_Action,
    cv.Schema({
        cv.GenerateID(NASA_CONTROLLER_ID): cv.use_id(NASA_Controller),
        cv.Required(CONF_ID): cv.ensure_list(cv.use_id(NASA_Base)),
        cv.Optional("addressed", default=False): cv.boolean,
    }),
    synchronous=False
)
async def request_read_to_code(config, action_id, template_arg, args):
    parent = await cg.get_variable(config[NASA_CONTROLLER_ID])
    comps = []
    for ID in config[CONF_ID]:
        comp = await cg.get_variable(ID)
        comps.append(comp)
    var = cg.new_Pvariable(action_id, template_arg, parent)
    cg.add(var.request_read(comps))
    if config["addressed"]:
        cg.add(var.set_addressed(True))
    return var

@automation.register_action(
    "samsung_nasa.request_write",
    NASA_Request_Write_Action,
    cv.Schema({
        cv.GenerateID(NASA_CONTROLLER_ID): cv.use_id(NASA_Controller),
        cv.Required("writes"): cv.ensure_list(
            cv.Schema({
                cv.Required(CONF_ID): cv.use_id(NASA_Write),
                cv.Required("value"): cv.templatable(cv.Any(cv.float_, cv.boolean, cv.string_strict)),
            })
        ),
    }),
    synchronous=False
)
async def request_write_to_code(config, action_id, template_arg, args):
    parent = await cg.get_variable(config[NASA_CONTROLLER_ID])
    var = cg.new_Pvariable(action_id, template_arg, parent)
    
    for write_conf in config["writes"]:
        id_obj = write_conf[CONF_ID]
        
        actual_comp_config = None
        for domain in ["select", "number", "switch"]:
            if domain in CORE.config:
                for item in CORE.config[domain]:
                    if item.get(CONF_ID) == id_obj:
                        actual_comp_config = item
                        break
        
        nasa_type = actual_comp_config.get(NASA_TYPE) if actual_comp_config else "number"
        
        if nasa_type == "select":
            res_type = cg.std_string
        elif nasa_type == "switch":
            res_type = cg.bool_
        else:
            res_type = cg.float_

        comp = await cg.get_variable(id_obj)
        template_val = await cg.templatable(write_conf["value"], args, res_type)
        cg.add(var.add_write(comp, template_val))
            
    return var

WRITE_AS_DATA_TYPES = {"write": 2, "request": 3}

@automation.register_action(
    "samsung_nasa.request_write_as",
    NASA_Request_Write_As_Action,
    cv.Schema({
        cv.GenerateID(NASA_CONTROLLER_ID): cv.use_id(NASA_Controller),
        cv.Required(NASA_DEVICE_ID): cv.use_id(NASA_Device),
        cv.Required("message"): cv.hex_uint16_t,
        cv.Required("value"): cv.templatable(cv.int_),
        cv.Optional("data_type", default="write"): cv.one_of(*WRITE_AS_DATA_TYPES, lower=True),
    }),
    synchronous=False
)
async def request_write_as_to_code(config, action_id, template_arg, args):
    parent = await cg.get_variable(config[NASA_CONTROLLER_ID])
    device = await cg.get_variable(config[NASA_DEVICE_ID])
    var = cg.new_Pvariable(action_id, template_arg, parent)
    cg.add(var.set_device(device))
    cg.add(var.set_message(config["message"]))
    cg.add(var.set_data_type(WRITE_AS_DATA_TYPES[config["data_type"]]))
    template_val = await cg.templatable(config["value"], args, cg.int32)
    cg.add(var.set_value(template_val))
    return var

STRUCTURE_DATA_TYPES = {"read": 1, "write": 2}

@automation.register_action(
    "samsung_nasa.send_structure",
    NASA_Send_Structure_Action,
    cv.Schema({
        cv.GenerateID(NASA_CONTROLLER_ID): cv.use_id(NASA_Controller),
        cv.Required(NASA_DEVICE_ID): cv.use_id(NASA_Device),
        cv.Required("message"): cv.hex_uint16_t,
        cv.Optional("data_type", default="read"): cv.one_of(*STRUCTURE_DATA_TYPES, lower=True),
        cv.Optional("payload", default=[]): cv.All(cv.ensure_list(cv.hex_uint8_t), cv.Length(max=255)),
    }),
    synchronous=False
)
async def send_structure_to_code(config, action_id, template_arg, args):
    parent = await cg.get_variable(config[NASA_CONTROLLER_ID])
    device = await cg.get_variable(config[NASA_DEVICE_ID])
    var = cg.new_Pvariable(action_id, template_arg, parent)
    cg.add(var.set_device(device))
    cg.add(var.set_message(config["message"]))
    cg.add(var.set_data_type(STRUCTURE_DATA_TYPES[config["data_type"]]))
    cg.add(var.set_payload(config["payload"]))
    return var

async def to_code(config):
    conf_client = config[NASA_CLIENT]
    # Extract the client's specific interval from its nested schema map
    client_interval = conf_client["update_interval"]
    # Pass the interval into the updated C++ class constructor
    client_var = cg.new_Pvariable(conf_client[NASA_CLIENT_ID], client_interval)
    if (conf_pin:= conf_client.get(CONF_FLOW_CONTROL_PIN)) is not None:
        pin = await gpio_pin_expression(conf_pin)
        cg.add(client_var.set_flow_control_pin(pin))
    if (silence_interval := conf_client.get(NASA_SILENCE_INTERVAL)) is not None:
        cg.add(client_var.set_silence_interval(silence_interval))
    if (retry_interval := conf_client.get(NASA_RETRY_INTERVAL)) is not None:
        cg.add(client_var.set_retry_interval(retry_interval))
    if (min_retries := conf_client.get(NASA_MIN_RETRIES)) is not None:
        cg.add(client_var.set_min_retries(min_retries))
    if (send_timeout := conf_client.get(NASA_SEND_TIMEOUT)) is not None:
        cg.add(client_var.set_send_timeout(send_timeout))

    # Store the model for other platforms to find
    controller_id = str(config[NASA_CONTROLLER_ID])
    MODEL_REGISTRY[controller_id] = config.get(NASA_MODEL, "STANDARD")
    
    controller = cg.new_Pvariable(config[NASA_CONTROLLER_ID], client_var)
    cg.add(controller.set_debug_log_messages(config[NASA_DEBUG_LOG_MESSAGES]))
    cg.add(controller.set_debug_log_messages_raw(config[NASA_DEBUG_LOG_MESSAGES_RAW]))
    cg.add(controller.set_debug_log_undefined_messages(config[NASA_DEBUG_LOG_UNDEFINED_MESSAGES]))
    cg.add(controller.set_addressed_reads(config[NASA_ADDRESSED_READS]))
    cg.add(controller.set_structure_reads(config[NASA_STRUCTURE_READS]))
    cg.add(controller.set_source_address(config[NASA_SOURCE_ADDRESS]))
    for device in config[NASA_DEVICES]:
        var_device = cg.new_Pvariable(
            device[CONF_ID], 
            device[NASA_DEVICE_ADDRESS],
            device[NASA_DEVICE_CLASS]
        )
        cg.add(controller.register_device(var_device))
    await cg.register_component(controller, config)
    await cg.register_component(client_var, conf_client)
    await uart.register_uart_device(client_var, config)