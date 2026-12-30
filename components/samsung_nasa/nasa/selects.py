from esphome.core import CORE
from esphome.const import (
    CONF_ENTITY_CATEGORY,
    ENTITY_CATEGORY_CONFIG,
    ENTITY_CATEGORY_NONE,
    CONF_DATA,
    CONF_DEFAULTS,
    CONF_OPTIONS,
    CONF_ICON
)
from .const import *

ICON_FORM_DROPDOWN = "mdi:form-dropdown"

def select_defaults(
    offset:int = 0
): 
    return lambda: {
        CONF_ICON: ICON_FORM_DROPDOWN,
        NASA_OFFSET: offset,
        NASA_LAMBDA_FROM: "return {};".format("x-"+str(offset) if offset > 0 else "x"),
        NASA_LAMBDA_TO: "return {};".format("x+"+str(offset) if offset > 0 else "x")
    }

def fsv_language():
    # the platforms are validated before the config of the hub is available
    hub = (CORE.raw_config or {}).get("samsung_nasa") or {}
    return str(hub.get(NASA_FSV_LANGUAGE)).lower()

def fsv_select_data(code:int, options:list, **texts:list):
    """options: default texts, texts: more detailed texts for each language (FSV_LANGUAGES)"""
    return lambda: {
        NASA_FSV: code,
        CONF_OPTIONS: texts.get(fsv_language(), options),
        CONF_ENTITY_CATEGORY: ENTITY_CATEGORY_CONFIG,
    }

def cmd_select_data(options:list):
    return lambda: {
        CONF_OPTIONS: options,
        CONF_ENTITY_CATEGORY: ENTITY_CATEGORY_NONE
    }

# FSV 2091 and 2092
THERMOSTAT_EN = [
    "No thermostat",
    "Thermostat only",
    "Thermostat or water law, pump off",
    "Thermostat or water law, pump on",
    "Thermostat or water law, pump 7 min off / 3 min on",
]
THERMOSTAT_DE = [
    "Kein Thermostat",
    "Nur Thermostat",
    "Thermostat oder Heizkurve, Pumpe aus",
    "Thermostat oder Heizkurve, Pumpe ein",
    "Thermostat oder Heizkurve, Pumpe 7 min aus / 3 min ein",
]
# FSV 2093
ROOM_SENSOR_EN = [
    "Room sensor only",
    "Room sensor or water law, pump off",
    "Room sensor or water law, pump on",
    "Room sensor or water law, pump 7 min off / 3 min on",
]
ROOM_SENSOR_DE = [
    "Nur Raumfühler",
    "Raumfühler oder Heizkurve, Pumpe aus",
    "Raumfühler oder Heizkurve, Pumpe ein",
    "Raumfühler oder Heizkurve, Pumpe 7 min aus / 3 min ein",
]

selects = {
    0x4001: {
        NASA_LABEL: "ENUM_IN_OPERATION_MODE",
        NASA_MODE: CONTROLLER_MODE_CONTROL,
        CONF_DATA: cmd_select_data(["Auto", "Cool", "Dry", "Fan", "Heat"]),
        CONF_DEFAULTS: select_defaults()
    },
    0x4066: {
        NASA_LABEL: "ENUM_IN_WATER_HEATER_MODE",
        NASA_MODE: CONTROLLER_MODE_CONTROL,
        CONF_DATA: cmd_select_data(["Economy", "Standard", "Power", "Force"]),
        CONF_DEFAULTS: select_defaults()
    },
    0x406F: {
        NASA_LABEL: "ENUM_IN_REFERENCE_EHS_TEMP",
        NASA_MODE: CONTROLLER_MODE_CONTROL,
        CONF_DATA: cmd_select_data(["Indoor Temp", "Water Out"]),
        CONF_DEFAULTS: select_defaults()
    },
    0x4093: {
        NASA_LABEL: "VAR_IN_FSV_2041",
        NASA_MODE: CONTROLLER_MODE_FSV,
        CONF_DATA: fsv_select_data(2041, ["WL1", "WL2"],
            en=[
                "WL1 (floor)",
                "WL2 (fan coil or radiator)",
            ],
            de=[
                "WL1 (Fußbodenheizung)",
                "WL2 (Gebläsekonvektor oder Heizkörper)",
            ]),
        CONF_DEFAULTS: select_defaults(offset=1)
    },
    0x4094: {
        NASA_LABEL: "VAR_IN_FSV_2081",
        NASA_MODE: CONTROLLER_MODE_FSV,
        CONF_DATA: fsv_select_data(2081, ["WL1", "WL2"],
            en=[
                "WL1 (floor)",
                "WL2 (fan coil or radiator)",
            ],
            de=[
                "WL1 (Fußbodenkühlung)",
                "WL2 (Gebläsekonvektor oder Heizkörper)",
            ]),
        CONF_DEFAULTS: select_defaults(offset=1)
    },
    0x4095: {
        NASA_LABEL: "VAR_IN_FSV_2091",
        NASA_MODE: CONTROLLER_MODE_FSV,
        CONF_DATA: fsv_select_data(2091, [
            "None", 
            "Thermostat On/Off Only", 
            "Thermostat On/Off + WL #1", 
            "Thermostat On/Off + WL #2", 
            "Thermostat On/Off + WL #3"], en=THERMOSTAT_EN, de=THERMOSTAT_DE),
        CONF_DEFAULTS: select_defaults()
    },
    0x4096: {
        NASA_LABEL: "VAR_IN_FSV_2092",
        NASA_MODE: CONTROLLER_MODE_FSV,
        CONF_DATA: fsv_select_data(2092, [
            "None", 
            "Thermostat On/Off Only", 
            "Thermostat On/Off + WL #1", 
            "Thermostat On/Off + WL #2", 
            "Thermostat On/Off + WL #3"], en=THERMOSTAT_EN, de=THERMOSTAT_DE),
        CONF_DEFAULTS: select_defaults()
    },
    0x4127: {
        NASA_LABEL: "VAR_IN_FSV_2093",
        NASA_MODE: CONTROLLER_MODE_FSV,
        CONF_DATA: fsv_select_data(2093, [
            "Thermostat On/Off Only", 
            "Thermostat On/Off + WL #1", 
            "Thermostat On/Off + WL #2", 
            "Thermostat On/Off + WL #3"], en=ROOM_SENSOR_EN, de=ROOM_SENSOR_DE),
        CONF_DEFAULTS: select_defaults(offset=1)
    },
    0x4097: {
        NASA_LABEL: "VAR_IN_FSV_3011",
        NASA_MODE: CONTROLLER_MODE_FSV,
        CONF_DATA: fsv_select_data(3011, ["Off", "Thermo (On) #1", "Thermo (Off) #2"],
            en=[
                "Off",
                "On, starts at thermo-on temperature",
                "On, starts at thermo-off temperature",
            ],
            de=[
                "Aus",
                "Ein, Start ab Thermo-Ein-Temperatur",
                "Ein, Start ab Thermo-Aus-Temperatur",
            ]),
        CONF_DEFAULTS: select_defaults()        
    },
    0x409A: {
        NASA_LABEL: "VAR_IN_FSV_3042",
        NASA_MODE: CONTROLLER_MODE_FSV,
        CONF_DATA: fsv_select_data(3042, [
            "Sunday", 'Monday', "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "All"
        ],
            en=[
                "Sunday",
                "Monday",
                "Tuesday",
                "Wednesday",
                "Thursday",
                "Friday",
                "Saturday",
                "Every day",
            ],
            de=[
                "Sonntag",
                "Montag",
                "Dienstag",
                "Mittwoch",
                "Donnerstag",
                "Freitag",
                "Samstag",
                "Täglich",
            ]),
        CONF_DEFAULTS: select_defaults()           
    },
    0x409C: {
        NASA_LABEL: "VAR_IN_FSV_3061",
        NASA_MODE: CONTROLLER_MODE_FSV,
        CONF_DATA: fsv_select_data(3061, [
            "No", "Solar + DHW", "DHW Thermostat"
        ],
            en=[
                "Off",
                "Solar panel and heat pump",
                "DHW thermostat",
            ],
            de=[
                "Aus",
                "Solarthermie und Wärmepumpe",
                "Warmwasserthermostat",
            ]),
        CONF_DEFAULTS: select_defaults()  
    },
    0x409D: {
        NASA_LABEL: "VAR_IN_FSV_3071",
        NASA_MODE: CONTROLLER_MODE_FSV,
        CONF_DATA: fsv_select_data(3071, [
            "Room", "Tank"
        ],
            en=[
                "Room (space heating)",
                "DHW tank",
            ],
            de=[
                "Raum (Heizkreis)",
                "Warmwasserspeicher",
            ]),
        CONF_DEFAULTS: select_defaults()  
    },
    0x409E: {
        NASA_LABEL: "VAR_IN_FSV_4011",
        NASA_MODE: CONTROLLER_MODE_FSV,
        CONF_DATA: fsv_select_data(4011, [
            "DHW", "Heating"
        ],
            en=[
                "Domestic hot water",
                "Space heating",
            ],
            de=[
                "Warmwasser",
                "Raumheizung",
            ]),
        CONF_DEFAULTS: select_defaults()          
    },
    0x409F: {
        NASA_LABEL: "VAR_IN_FSV_4021",
        NASA_MODE: CONTROLLER_MODE_FSV,
        CONF_DATA: fsv_select_data(4021, [
            "No", "2 stage backup heater", "1 stage backup heater"
        ],
            en=[
                "Off",
                "2-stage backup heater",
                "1-stage backup heater",
            ],
            de=[
                "Aus",
                "Zweistufige Zusatzheizung (BUH)",
                "Einstufige Zusatzheizung (BUH)",
            ]),
        CONF_DEFAULTS: select_defaults()          
    },
    0x40A0: {
        NASA_LABEL: "VAR_IN_FSV_4022",
        NASA_MODE: CONTROLLER_MODE_FSV,
        CONF_DATA: fsv_select_data(4022, [
            "Both", "BUH", "BSH"
        ],
            en=[
                "Backup and booster heater",
                "Backup heater (BUH)",
                "Booster heater (BSH)",
            ],
            de=[
                "Beide Heizstäbe",
                "Zusatzheizung (BUH)",
                "Warmwasser-Heizstab (BSH)",
            ]),
        CONF_DEFAULTS: select_defaults()          
    },
    0x40C0: {
        NASA_LABEL: "VAR_IN_FSV_4041",
        NASA_MODE: CONTROLLER_MODE_FSV,
        CONF_DATA: fsv_select_data(4041, [
            "No", "Temp Difference", "WL"
        ],
            en=[
                "Off",
                "Control by temperature difference",
                "Control by water law",
            ],
            de=[
                "Aus",
                "Regelung nach Temperaturdifferenz",
                "Regelung nach Heizkurve",
            ]),
        CONF_DEFAULTS: select_defaults()          
    },
    0x40C2: {
        NASA_LABEL: "VAR_IN_FSV_4051",
        NASA_MODE: CONTROLLER_MODE_FSV,
        CONF_DATA: fsv_select_data(4051, [
            "Not use", "Output 100%", "Output 70%"
        ],
            en=[
                "Off",
                "On, output 100 %",
                "On, output 70 %",
            ],
            de=[
                "Aus",
                "Ein, Ausgang 100 %",
                "Ein, Ausgang 70 %",
            ]),
        CONF_DEFAULTS: select_defaults()          
    },
    0x40A5: {
        NASA_LABEL: "ENUM_IN_FSV_5042",
        NASA_MODE: CONTROLLER_MODE_FSV,
        CONF_DATA: fsv_select_data(5042, [
            "Compressor + Booster Permitted", "Compressor Only Permitted", "Booster Only Permitted", "None Permitted"
        ],
            en=[
                "Compressor and booster heater permitted",
                "Only compressor permitted",
                "Only booster heater permitted",
                "Nothing permitted",
            ],
            de=[
                "Verdichter und Warmwasser-Heizstab erlaubt",
                "Nur Verdichter erlaubt",
                "Nur Warmwasser-Heizstab erlaubt",
                "Nichts erlaubt",
            ]),
        CONF_DEFAULTS: select_defaults()          
    },
    0x40A6: {
        NASA_LABEL: "ENUM_IN_FSV_5043",
        NASA_MODE: CONTROLLER_MODE_FSV,
        CONF_DATA: fsv_select_data(5043, [
            "Low", "High"
        ],
            en=[
                "Active at low input voltage",
                "Active at high input voltage",
            ],
            de=[
                "Aktiv bei niedriger Eingangsspannung",
                "Aktiv bei hoher Eingangsspannung",
            ]),
        CONF_DEFAULTS: select_defaults()          
    },
    0x8003: {
        NASA_LABEL: "ENUM_OUT_OPERATION_HEATCOOL",
        NASA_MODE: CONTROLLER_MODE_CONTROL,
        CONF_DATA: cmd_select_data(["Cool", "Heat", "CoolMain", "HeatMain"]),
        CONF_DEFAULTS: select_defaults(offset=1)
    }
}