"""Tests de la couche MQTT avec un transport simulé (FakeTransport)."""

from src.mqtt_client import FakeTransport, MqttClient
from src.services import MockRelay, Service, ServiceController


def _client() -> tuple[MqttClient, ServiceController, FakeTransport]:
    controller = ServiceController(MockRelay())
    transport = FakeTransport()
    client = MqttClient(transport, controller)
    return client, controller, transport


def test_handle_command_turns_service_on() -> None:
    client, controller, _ = _client()
    result = client.handle_command("service/AC/on")
    assert result is True
    assert controller.is_on(Service.AC) is True


def test_handle_command_turns_service_off() -> None:
    client, controller, _ = _client()
    controller.turn_on(Service.TV)
    result = client.handle_command("service/TV/off")
    assert result is False
    assert controller.is_on(Service.TV) is False


def test_handle_command_invalid_service() -> None:
    client, _, _ = _client()
    assert client.handle_command("service/HEATER/on") is None


def test_handle_command_invalid_action() -> None:
    client, _, _ = _client()
    assert client.handle_command("service/AC/blink") is None


def test_handle_command_malformed_topic() -> None:
    client, _, _ = _client()
    assert client.handle_command("foo/bar") is None
    assert client.handle_command("service/AC") is None


def test_listen_dispatches_published_command() -> None:
    """Une publication sur un topic abonné doit piloter le service."""
    client, controller, transport = _client()
    client.listen("service/AC/on")
    transport.publish("service/AC/on", "on")
    assert controller.is_on(Service.AC) is True


def test_send_command_publishes_topic() -> None:
    client, _, transport = _client()
    client.send_command(Service.LIGHT, on=True)
    assert ("service/LIGHT/on", "on") in transport.published


def test_fake_transport_records_publications() -> None:
    transport = FakeTransport()
    transport.publish("service/TV/off", "off")
    assert transport.published == [("service/TV/off", "off")]
