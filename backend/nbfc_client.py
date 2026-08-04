import json
import os
import socket

from backend.config import Config


class NBFCConnectionError(Exception):
    """Raised when the NBFC Unix socket cannot be reached."""


class NBFCCommandError(Exception):
    """Raised when an NBFC command fails or returns an invalid response."""


class NBFCClient:
    _END_MARKER = b"\nEND"
    _BUFFER_SIZE = 4096

    def __init__(self, socket_path: str | None = None, timeout_sec: float = 3.0) -> None:
        self.socket_path = socket_path or Config.NBFC_SOCKET_PATH
        self.timeout_sec = timeout_sec
        self._connected = False

    def connect(self) -> bool:
        try:
            if not os.path.exists(self.socket_path):
                self._connected = False
                raise NBFCConnectionError(
                    f"NBFC socket not found at '{self.socket_path}'. "
                    "Make sure nbfc_service is running."
                )

            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client_socket:
                client_socket.settimeout(self.timeout_sec)
                client_socket.connect(self.socket_path)

            self._connected = True
            return True
        except NBFCConnectionError:
            raise
        except (socket.timeout, TimeoutError) as exc:
            self._connected = False
            raise NBFCConnectionError("Timed out while connecting to NBFC socket.") from exc
        except OSError as exc:
            self._connected = False
            raise NBFCConnectionError(f"Failed to connect to NBFC socket: {exc}") from exc
        except Exception as exc:
            self._connected = False
            raise NBFCConnectionError(f"Unexpected connection error: {exc}") from exc

    def disconnect(self) -> None:
        try:
            self._connected = False
        except Exception:
            self._connected = False

    def get_status(self) -> dict:
        try:
            if not self._connected:
                self.connect()

            response = self._send_command({"Command": "status"})
            raw_fans = response.get("Fans", [])

            fans = []
            for index, fan in enumerate(raw_fans):
                fans.append(
                    {
                        "index": index,
                        "name": fan.get("Name", f"Fan {index}"),
                        "current_speed": float(fan.get("CurrentSpeed", 0.0)),
                        "target_speed": float(fan.get("TargetSpeed", 0.0)),
                        "auto_mode": bool(fan.get("AutoMode", False)),
                    }
                )

            return {
                "service_status": "Running",
                "fan_count": len(fans),
                "fans": fans,
            }
        except (NBFCConnectionError, NBFCCommandError):
            raise
        except Exception as exc:
            raise NBFCCommandError(f"Failed to get NBFC status: {exc}") from exc

    def set_fan_speed(self, fan_index: int, speed: float) -> bool:
        try:
            if speed < 0.0 or speed > 100.0:
                raise ValueError("speed must be in range 0.0 to 100.0")

            if fan_index < 0:
                raise ValueError("fan_index must be >= 0")

            if not self._connected:
                self.connect()

            response = self._send_command(
                {
                    "Command": "set-fan-speed",
                    "Fan": int(fan_index),
                    "Speed": float(speed),
                }
            )

            return response.get("Status") == "OK"
        except ValueError:
            raise
        except (NBFCConnectionError, NBFCCommandError):
            raise
        except Exception as exc:
            raise NBFCCommandError(f"Failed to set fan speed: {exc}") from exc

    def set_fan_auto(self, fan_index: int) -> bool:
        try:
            if fan_index < 0:
                raise ValueError("fan_index must be >= 0")

            if not self._connected:
                self.connect()

            response = self._send_command(
                {
                    "Command": "set-fan-speed",
                    "Fan": int(fan_index),
                    "Speed": "auto",
                }
            )

            return response.get("Status") == "OK"
        except ValueError:
            raise
        except (NBFCConnectionError, NBFCCommandError):
            raise
        except Exception as exc:
            raise NBFCCommandError(f"Failed to set fan auto mode: {exc}") from exc

    def is_connected(self) -> bool:
        try:
            return self._connected
        except Exception:
            return False

    def _send_command(self, payload: dict) -> dict:
        try:
            if not os.path.exists(self.socket_path):
                self._connected = False
                raise NBFCConnectionError(
                    f"NBFC socket not found at '{self.socket_path}'. "
                    "Make sure nbfc_service is running."
                )

            encoded_message = json.dumps(payload).encode("utf-8") + self._END_MARKER

            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client_socket:
                client_socket.settimeout(self.timeout_sec)
                client_socket.connect(self.socket_path)
                client_socket.sendall(encoded_message)

                response_bytes = b""
                while self._END_MARKER not in response_bytes:
                    chunk = client_socket.recv(self._BUFFER_SIZE)
                    if not chunk:
                        break
                    response_bytes += chunk

            if self._END_MARKER not in response_bytes:
                raise NBFCCommandError("No complete response from NBFC socket within 3 seconds.")

            response_text = response_bytes.split(self._END_MARKER, 1)[0].decode("utf-8")
            response_data = json.loads(response_text)

            if not isinstance(response_data, dict):
                raise NBFCCommandError("NBFC response is not a JSON object.")

            if "Error" in response_data:
                raise NBFCCommandError(str(response_data["Error"]))

            self._connected = True
            return response_data
        except NBFCConnectionError:
            raise
        except json.JSONDecodeError as exc:
            raise NBFCCommandError(f"Invalid JSON response from NBFC: {exc}") from exc
        except (socket.timeout, TimeoutError) as exc:
            raise NBFCCommandError("No response from NBFC within 3 seconds.") from exc
        except OSError as exc:
            self._connected = False
            raise NBFCCommandError(f"NBFC socket communication failed: {exc}") from exc
        except NBFCCommandError:
            raise
        except Exception as exc:
            raise NBFCCommandError(f"Unexpected NBFC command error: {exc}") from exc