from __future__ import annotations

import json
import queue
from typing import Any

import paho.mqtt.client as mqtt

from config import Config


BUTTON_TOPIC_MAP = {
    "buttonleft": "BTN_LEFT",
    "left": "BTN_LEFT",
    "buttonselect": "BTN_MID",
    "select": "BTN_MID",
    "middle": "BTN_MID",
    "buttonright": "BTN_RIGHT",
    "right": "BTN_RIGHT",
}

VALID_ACTIONS = {
    "UP", "DOWN", "LEFT", "RIGHT", "A", "B", "MENU", "EXIT",
    "BTN_LEFT", "BTN_MID", "BTN_RIGHT",
}


class AwtrixMQTT:
    def __init__(self, cfg: Config, input_queue: queue.Queue[str]) -> None:
        self.cfg = cfg
        self.input_queue = input_queue
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        if cfg.mqtt_user:
            self.client.username_pw_set(cfg.mqtt_user, cfg.mqtt_pass)
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self._last_snapshot: Any = None

    def connect(self) -> None:
        self.client.connect(self.cfg.mqtt_host, self.cfg.mqtt_port, keepalive=60)
        self.client.loop_start()

    def close(self) -> None:
        self.clear_app()
        self.client.loop_stop()
        self.client.disconnect()

    def _on_connect(self, client: mqtt.Client, _userdata: Any, _flags: Any, rc: Any, _props: Any = None) -> None:
        prefix = self.cfg.awtrix_prefix
        client.subscribe(self.cfg.input_topic)
        client.subscribe(f"{prefix}/stats/+")
        client.subscribe(f"{prefix}/state/buttons/+")

    def _on_message(self, _client: mqtt.Client, _userdata: Any, msg: mqtt.MQTTMessage) -> None:
        topic = msg.topic
        raw = msg.payload.decode("utf-8", errors="ignore").strip()
        if not raw:
            return

        if topic == self.cfg.input_topic:
            action = raw.upper()
            if action.startswith("{"):
                try:
                    action = str(json.loads(action).get("action", "")).upper()
                except json.JSONDecodeError:
                    return
            if action in VALID_ACTIONS:
                self.input_queue.put(action)
            return

        # AWTRIX physical top-3 button topics
        leaf = topic.rsplit("/", 1)[-1].lower()
        btn = BUTTON_TOPIC_MAP.get(leaf)
        if not btn:
            return

        pressed = False
        if raw.lower() in ("1", "true", "pressed", "on"):
            pressed = True
        elif raw.startswith("{"):
            try:
                data = json.loads(raw)
                val = str(data.get("action") or data.get("state") or "").lower()
                pressed = val in ("1", "true", "pressed", "on")
            except json.JSONDecodeError:
                pass

        if pressed:
            self.input_queue.put(btn)

    def switch_to_arcade(self) -> None:
        self.client.publish(
            f"{self.cfg.awtrix_prefix}/switch",
            json.dumps({"name": self.cfg.app_name}),
        )

    def push_frame(self, draw_commands: list[dict], snapshot: Any) -> None:
        if snapshot == self._last_snapshot:
            return
        self._last_snapshot = snapshot
        payload = {
            "duration": 3600,
            "noScroll": True,
            "draw": draw_commands,
        }
        self.client.publish(
            f"{self.cfg.awtrix_prefix}/custom/{self.cfg.app_name}",
            json.dumps(payload),
        )

    def play_rtttl(self, rtttl: str) -> None:
        if not self.cfg.sound_enabled or not rtttl:
            return
        self.client.publish(f"{self.cfg.awtrix_prefix}/rtttl", rtttl)

    def clear_app(self) -> None:
        self.client.publish(f"{self.cfg.awtrix_prefix}/custom/{self.cfg.app_name}", "")
        self._last_snapshot = None
