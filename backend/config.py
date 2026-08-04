import os


class Config:
    NBFC_SOCKET_PATH: str = os.environ.get("NBFC_SOCKET_PATH", "/run/nbfc_service.socket")
    BATTERY_PATH: str = os.environ.get("BATTERY_PATH", "/sys/class/power_supply/BAT1")
    CPU_TEMP_SOURCE: str = os.environ.get("CPU_TEMP_SOURCE", "/sys/class/hwmon/hwmon5/temp1_input")
    KEYBOARD_DEVICE_PATH: str = os.environ.get("KEYBOARD_DEVICE_PATH", "/dev/acer-gkbbl-0")
    KEYBOARD_WMI_PATH: str = os.environ.get(
        "KEYBOARD_WMI_PATH",
        "/sys/bus/wmi/devices/7A4DDFE7-5B5D-40B4-8595-4408E0CC7F56/",
    )
    POLL_INTERVAL_SEC: float = float(os.environ.get("POLL_INTERVAL_SEC", "1.2"))
    LOG_LEVEL: str = os.environ.get("LOG_LEVEL", "INFO")
    APP_NAME: str = os.environ.get("APP_NAME", "SysCORE")
    APP_VERSION: str = os.environ.get("APP_VERSION", "1.0.0")
    API_HOST: str = os.environ.get("API_HOST", "127.0.0.1")
    API_PORT: int = int(os.environ.get("API_PORT", "8765"))