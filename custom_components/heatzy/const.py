"""Constants for the Heatzy component."""

API_TIMEOUT = 30
ATTR_BOOST = "boost"
ATTR_VACATION = "vacation"
CFT_TEMP_H = "cft_tempH"
CFT_TEMP_L = "cft_tempL"
CONF_ALIAS = "dev_alias"
CONF_ATTRS = "attrs"
CONF_CFT_TEMP = "cft_temp"
CONF_COM_TEMP = "com_temp"
CONF_CUR_MODE = "cur_mode"
CONF_CUR_TEMP = "cur_temp"
CONF_CUR_SIGNAL = "cur_signal"
CONF_DEROG_MODE = "derog_mode"
CONF_DEROG_TIME = "derog_time"
CONF_ECO_TEMP = "eco_temp"
CONF_HEATING_STATE = "heating_state"
CONF_HUMIDITY = "cur_humi"
CONF_IS_ONLINE = "is_online"
CONF_LOCK = "lock_switch"
CONF_LOCK_OTHER = "LOCK_C"
CONF_MODE = "mode"
CONF_MODEL = "product_name"
CONF_ON_OFF = "on_off"
CONF_PRODUCT_KEY = "product_key"
CONF_TIMER_SWITCH = "timer_switch"
CONF_VERSION = "wifi_soft_version"
CONF_WINDOW = "window_switch"
CUR_TEMP_H = "cur_tempH"
CUR_TEMP_L = "cur_tempL"
DEBOUNCE_COOLDOWN = 10
DOMAIN = "heatzy"
DEFAULT_BOOST = 60
DEFAULT_VACATION = 30
ECO_TEMP_H = "eco_tempH"
ECO_TEMP_L = "eco_tempL"
FROST_TEMP = 7
PLATFORMS = ["binary_sensor", "climate", "number", "switch"]
PRESET_COMFORT_1 = "Comfort 1"
PRESET_COMFORT_2 = "Comfort 2"
PRESET_VACATION = "Vacation"

PILOTE_V1 = ["9420ae048da545c88fc6274d204dd25f"]
PILOTE_V2 = [
    "51d16c22a5f74280bc3cfe9ebcdc6402",  # PILOTE2
    "4fc968a21e7243b390e9ede6f1c6465d",  # PILOTE2_ELEC_PRO
]
PILOTE_V3 = [
    "b9a67b6ce24b437d9794103fd317e627",  # PILOTE_SOC
    "b8c6657b66c34148b4dee64d615cefc7",  # ELEC_PRO_SOC
]
PILOTE_V4 = [
    "9dacde7ef459421eaf8dc4bea9385634",  # ELEC_PRO_BLE
    "46409c7f29d4411c85a3a46e5ee3703e",  # Sauter PILOTE_SOC_C3
]
PILOTE_PRO_V1 = [
    "a77a929fcf0d4631bc4f669080376891",  # Pilote Pro
]
# Glow BLU and Shine BLU share the same datapoints (Heatzy heatzy-local codec).
GLOW_BLU = [
    "cffa0df68a52449085c5d1e72c2f6bb0",  # GLOW BLU (Glow_Simple_ble)
    "2884feb88e0b4f30b75ea5572276a102",  # SHINE BLU
]
GLOW = [
    "2fd622e45283470f9e27e8e6167d7533",  # GLOW_SIMPLE
    "bb10d064f8de409db633b750faa22a52",  # ONYX
    "fc89066ee74c4149a9beb37d4ea93604",  # INEA
    *GLOW_BLU,
]
BLOOM = ["480253852d574f11b2d7fbf4460d7a41"]  # BLOOM

ALL_WO_V1 = PILOTE_V2 + PILOTE_V3 + PILOTE_V4 + GLOW + BLOOM + PILOTE_PRO_V1
ALL = PILOTE_V1 + ALL_WO_V1

# Devices with a room temperature sensor; expose com_temp sensor calibration.
# Glow family stores com_temp 0..10 (whole degrees, centred at 5): offset = raw - 5.
CALIBRATION_PRODUCTS = GLOW
# Pilote Pro stores com_temp 0..100 in tenths of a degree, centred at 50
# (Heatzy product documentation): offset = (raw - 50) / 10.
# Bloom uses an unknown scale and needs separate verification.
CALIBRATION_TENTHS_PRODUCTS = PILOTE_PRO_V1

# -- Not integrated --
# FLAM "f71ee820660f4f358db8b8a474689726"
# GLOW 51c35c204f854cebbc780bf9785db409
# ROCKET d60c58d724b845068bf4652a10883c92
# SOCKET 0a000341206048a0be23e2cbf9d8f29a
# VULCANE e5d5766484db4b4d9b9fa7c08cd65481
