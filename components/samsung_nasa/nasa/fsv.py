fsv = {

    #########################################
    # Remoite Controller Range Setting 10** #
    #########################################

    # Cooling
    1011: 0x424A,
    1012: 0x424B,
    1021: 0x424C,
    1022: 0x424D,
    # Heating
    1031: 0x424E,
    1032: 0x424F,
    1041: 0x4250,
    1042: 0x4251,
    # DHW
    1051: 0x4252,
    1052: 0x4253,

    ##################
    # Water Law 20** #
    ##################

    # Heating
    2011: 0x4254,
    2012: 0x4255,
    2021: 0x4256,
    2022: 0x4257,
    2031: 0x4258,
    2032: 0x4259,
    2041: 0x4093,
    # Cooling
    2051: 0x425A,
    2052: 0x425B,
    2061: 0x425C,
    2062: 0x425D,
    2071: 0x425E,
    2072: 0x425F,
    2081: 0x4094,
    # External Control
    2091: 0x4095,
    2092: 0x4096,
    # Remote Controller
    2093: 0x4127,

    ################################
    # Domestic Hot Water Tank 30** #
    ################################

    # DHW mode activate
    3011: 0x4097,
    # Heat Pump
    3021: 0x4260,
    3022: 0x4261,
    3023: 0x4262,
    3024: 0x4263,
    3025: 0x4264,
    3026: 0x4265,
    # Booster Heater
    3031: 0x4098,
    3032: 0x4266,
    3033: 0x4267,
    3034: 0x4268, # meaning not documented
    # Disinfection
    3041: 0x4099,
    3042: 0x409A,
    3043: 0x4269,
    3044: 0x426A,
    3045: 0x426B,
    3046: 0x42CE,
    # Force DHW Operation
    3051: 0x409B,
    3052: 0x426C,
    # Solar Panel DHW Thermostat
    3061: 0x409C,
    3071: 0x409D,
    # Energy Metering
    3081: 0x42ED,
    3082: 0x42EE,
    3083: 0x42EF,

    ################
    # Heating 40** #
    ################

    # Heat Pump
    4011: 0x409E,
    4012: 0x426D,
    4013: 0x426E,
    4014: 0x426F, # meaning not documented
    # Backup Heater
    4021: 0x409F,
    4022: 0x40A0,
    4023: 0x40A1,
    4024: 0x4270,
    4025: 0x4271,
    # Backup Boiler
    4031: 0x40A2,
    4032: 0x40A3,
    4033: 0x4272,
    # Mixing Valve
    4041: 0x40C0,
    4042: 0x4286,
    4043: 0x4287,
    4044: 0x40C1,
    4045: 0x4288,
    4046: 0x4289,
    # Inverter Pump
    4051: 0x40C2,
    4052: 0x428A,
    4053: 0x40C3,
    # Zone Control
    4061: 0x411A,

    #############################
    # Additional Functions 50** #
    #############################

    # Outing Mode
    5011: 0x4273,
    5012: 0x4274,
    5013: 0x4275,
    5014: 0x4276,
    5015: 0x4277,
    5016: 0x4278,
    5017: 0x4279,
    5018: 0x427A,
    5019: 0x427B,
    # DHW Saving
    5021: 0x427C,
    5022: 0x4128,
    5023: 0x42F0,
    # TDM Variables (TDM products only)
    5031: 0x427D,
    5032: 0x427E,
    # Power Peak Control
    5041: 0x40A4,
    5042: 0x40A5,
    5043: 0x40A6,
    # Frequency Ratio Control
    5051: 0x40A7,
    # Ratio of hot water supply compared to heating
    5061: 0x40B4,
    # PV Control
    5081: 0x411B,
    5082: 0x42DB,
    5083: 0x42DC,
    # Smart Grid Control
    5091: 0x411C,
    5092: 0x42DD,
    5093: 0x42DE,
    5094: 0x411D
}