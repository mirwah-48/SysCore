import json
from unittest.mock import MagicMock, patch

import pytest

from backend.nbfc_client import NBFCClient, NBFCConnectionError


END_MARKER = b"\nEND"


def _configure_socket_context(
    mock_socket_class: MagicMock,
    *,
    recv_chunks: list[bytes] | None = None,
    connect_side_effect: Exception | None = None,
) -> MagicMock:
    """Configure socket.socket mock to behave like a Unix socket context manager."""
    socket_instance = MagicMock()
    if connect_side_effect is not None:
        socket_instance.connect.side_effect = connect_side_effect

    if recv_chunks is not None:
        socket_instance.recv.side_effect = recv_chunks

    # Real socket context manager closes the socket on exit.
    socket_factory = mock_socket_class.return_value
    socket_factory.__enter__.return_value = socket_instance

    def _exit(*_args):
        socket_instance.close()
        return False

    socket_factory.__exit__.side_effect = _exit
    return socket_instance


@patch("backend.nbfc_client.os.path.exists", return_value=True)
@patch("socket.socket")
def test_connect_success(mock_socket_class: MagicMock, _mock_exists: MagicMock) -> None:
    _configure_socket_context(mock_socket_class)
    client = NBFCClient()

    assert client.connect() is True
    assert client.is_connected() is True


@patch("backend.nbfc_client.os.path.exists", return_value=True)
@patch("socket.socket")
def test_connect_failure(mock_socket_class: MagicMock, _mock_exists: MagicMock) -> None:
    _configure_socket_context(mock_socket_class, connect_side_effect=OSError("connect failed"))
    client = NBFCClient()

    with pytest.raises(NBFCConnectionError):
        client.connect()


@patch("backend.nbfc_client.os.path.exists", return_value=True)
@patch("socket.socket")
def test_get_status_schema(mock_socket_class: MagicMock, _mock_exists: MagicMock) -> None:
    response = {
        "Fans": [
            {
                "Name": "CPU Fan",
                "CurrentSpeed": 42.0,
                "TargetSpeed": 50.0,
                "AutoMode": True,
            }
        ]
    }
    response_bytes = json.dumps(response).encode("utf-8") + END_MARKER
    _configure_socket_context(mock_socket_class, recv_chunks=[response_bytes])

    client = NBFCClient()
    client._connected = True

    status = client.get_status()

    assert "service_status" in status
    assert "fan_count" in status
    assert "fans" in status
    assert isinstance(status["fans"], list)


@patch("backend.nbfc_client.os.path.exists", return_value=True)
@patch("socket.socket")
def test_set_fan_speed_valid(mock_socket_class: MagicMock, _mock_exists: MagicMock) -> None:
    response = {"Status": "OK"}
    response_bytes = json.dumps(response).encode("utf-8") + END_MARKER
    _configure_socket_context(mock_socket_class, recv_chunks=[response_bytes])

    client = NBFCClient()
    client._connected = True

    assert client.set_fan_speed(0, 50.0) is True


def test_set_fan_speed_out_of_range() -> None:
    client = NBFCClient()

    with pytest.raises(ValueError):
        client.set_fan_speed(0, 150.0)

    with pytest.raises(ValueError):
        client.set_fan_speed(0, -1.0)


@patch("backend.nbfc_client.os.path.exists", return_value=True)
@patch("socket.socket")
def test_disconnect_closes_socket(mock_socket_class: MagicMock, _mock_exists: MagicMock) -> None:
    socket_instance = _configure_socket_context(mock_socket_class)
    client = NBFCClient()

    client.connect()
    client.disconnect()

    assert socket_instance.close.called


@patch("backend.nbfc_client.os.path.exists", return_value=False)
def test_nbfc_connection_error_message(_mock_exists: MagicMock) -> None:
    client = NBFCClient(socket_path="/does/not/exist")

    with pytest.raises(NBFCConnectionError) as exc_info:
        client.connect()

    error_message = str(exc_info.value)
    assert error_message.strip() != ""
    assert "NBFC socket" in error_message
