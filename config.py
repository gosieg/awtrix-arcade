import os
from dataclasses import dataclass


@dataclass
class Config:
    mqtt_host: str = os.getenv("AWTRIX_MQTT_HOST", "localhost")
    mqtt_port: int = int(os.getenv("AWTRIX_MQTT_PORT", "1883"))
    mqtt_user: str = os.getenv("AWTRIX_MQTT_USER", "")
    mqtt_pass: str = os.getenv("AWTRIX_MQTT_PASS", "")
    awtrix_prefix: str = os.getenv("AWTRIX_PREFIX", "awtrix")
    app_name: str = os.getenv("AWTRIX_APP_NAME", "arcade")
    input_topic: str = os.getenv("ARCADE_INPUT_TOPIC", "awtrix_arcade/input")
    sound_enabled: bool = os.getenv("ARCADE_SOUND", "true").lower() in ("1", "true", "yes")
    fps: int = int(os.getenv("ARCADE_FPS", "15"))
    evdev_match: str = os.getenv("ARCADE_EVDEV_MATCH", "8bitdo,flirc,gamepad,controller")
