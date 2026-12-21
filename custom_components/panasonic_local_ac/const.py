"""Constants for Panasonic Local AC (TaiSEIA 101)."""

from __future__ import annotations

DOMAIN = "panasonic_local_ac"
DEFAULT_PORT = 57223
DEFAULT_NAME = "冷氣機"
DEFAULT_SCAN_INTERVAL = 20

CONF_SCAN_INTERVAL = "scan_interval"

# TaiSEIA device types
TYPE_REGISTER = 0x00
TYPE_AC = 0x01

# System register services
REG_TYPE_ID = 0x04
REG_MODEL = 0x06
REG_ALL_STATES = 0x08

# Air Conditioner TaiSEIA service IDs
SVC_POWER = 0x00
SVC_MODE = 0x01
SVC_FAN = 0x02
SVC_TEMP_SET = 0x03
SVC_TEMP_IN = 0x04
SVC_SLEEP = 0x05
SVC_NANOE = 0x08
SVC_TIMER_ON = 0x0B
SVC_TIMER_OFF = 0x0C
SVC_SWING_UD = 0x0F
SVC_SWING_LR = 0x11
SVC_FILTER_ALERT = 0x12
SVC_MOLD = 0x17
SVC_SELF_CLEAN = 0x18
SVC_MOTION = 0x19
SVC_TURBO = 0x1A
SVC_ECONAVI = 0x1B
SVC_BUZZER = 0x1E
SVC_INDICATOR = 0x1F
SVC_TEMP_OUT = 0x21
SVC_POWER_WATTS = 0x27
SVC_ENERGY_COUNTER = 0x28
SVC_ERROR_CODE = 0x29
SVC_PM25 = 0x37
SVC_MOLD_ALT = 0x56

# Modes (0x01)
MODE_COOL = 0
MODE_DRY = 1
MODE_FAN_ONLY = 2  # 清淨
MODE_AUTO = 3
MODE_HEAT = 4
MODE_COMFORT_COOL = 5  # 舒適冷房

FAN_MODES = ["自動", "1 檔", "2 檔", "3 檔", "4 檔", "5 檔"]
SWING_UD_MODES = ["自動", "1", "2", "3", "4", "5"]
SWING_LR_MODES = ["自動", "1", "2", "3", "4", "5", "6", "7"]

MOTION_OPTIONS = {
    0: "關",
    1: "對人",
    2: "不對人",
    3: "自動",
}

INDICATOR_OPTIONS = {
    0: "亮",
    1: "暗",
    2: "ECO 燈滅",
}

PLATFORMS = ["climate", "switch", "select", "sensor", "binary_sensor", "number"]
