"""Tests du contrôle des services via relais simulé."""

from src.services import MockRelay, Service, ServiceController


def _controller() -> ServiceController:
    return ServiceController(MockRelay())


def test_services_off_by_default() -> None:
    ctrl = _controller()
    assert ctrl.is_on(Service.AC) is False
    assert ctrl.is_on(Service.TV) is False
    assert ctrl.is_on(Service.LIGHT) is False


def test_turn_on_service() -> None:
    ctrl = _controller()
    ctrl.turn_on(Service.AC)
    assert ctrl.is_on(Service.AC) is True


def test_turn_off_service() -> None:
    ctrl = _controller()
    ctrl.turn_on(Service.TV)
    ctrl.turn_off(Service.TV)
    assert ctrl.is_on(Service.TV) is False


def test_toggle_service() -> None:
    ctrl = _controller()
    assert ctrl.toggle(Service.LIGHT) is True
    assert ctrl.is_on(Service.LIGHT) is True
    assert ctrl.toggle(Service.LIGHT) is False
    assert ctrl.is_on(Service.LIGHT) is False


def test_status_reports_all_services() -> None:
    ctrl = _controller()
    ctrl.turn_on(Service.AC)
    status = ctrl.status()
    assert status == {"LIGHT": False, "AC": True, "TV": False}


def test_relay_state_isolated_per_service() -> None:
    relay = MockRelay()
    ctrl = ServiceController(relay)
    ctrl.turn_on(Service.AC)
    # Activer l'AC ne doit pas activer la TV.
    assert relay.get_state(Service.AC) is True
    assert relay.get_state(Service.TV) is False
