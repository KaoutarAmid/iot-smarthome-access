"""Tests de la gestion des codes d'accès."""

from datetime import datetime, timedelta

from src.access_manager import AccessManager, AccessResult


# Horloge fixe pour des tests déterministes.
NOW = datetime(2026, 6, 26, 12, 0, 0)


def _manager() -> AccessManager:
    return AccessManager(now_provider=lambda: NOW)


def test_valid_code_granted() -> None:
    mgr = _manager()
    mgr.add_code("loc1", "1234", NOW - timedelta(hours=1), NOW + timedelta(hours=1))
    decision = mgr.verify("1234")
    assert decision.granted is True
    assert decision.reason == AccessResult.GRANTED
    assert decision.label == "loc1"


def test_expired_code_denied() -> None:
    mgr = _manager()
    mgr.add_code("loc1", "1234", NOW - timedelta(hours=5), NOW - timedelta(hours=1))
    decision = mgr.verify("1234")
    assert decision.granted is False
    assert decision.reason == AccessResult.EXPIRED


def test_not_yet_valid_code_denied() -> None:
    mgr = _manager()
    mgr.add_code("loc1", "1234", NOW + timedelta(hours=1), NOW + timedelta(hours=5))
    decision = mgr.verify("1234")
    assert decision.granted is False
    assert decision.reason == AccessResult.NOT_YET_VALID


def test_invalid_code_denied() -> None:
    mgr = _manager()
    mgr.add_code("loc1", "1234", NOW - timedelta(hours=1), NOW + timedelta(hours=1))
    decision = mgr.verify("9999")
    assert decision.granted is False
    assert decision.reason == AccessResult.INVALID
    assert decision.label is None


def test_revoke_code() -> None:
    mgr = _manager()
    mgr.add_code("loc1", "1234", NOW - timedelta(hours=1), NOW + timedelta(hours=1))
    assert mgr.revoke("loc1") is True
    decision = mgr.verify("1234")
    assert decision.granted is False
    assert decision.reason == AccessResult.INVALID


def test_revoke_unknown_returns_false() -> None:
    mgr = _manager()
    assert mgr.revoke("inconnu") is False


def test_code_stored_hashed_not_plaintext() -> None:
    mgr = _manager()
    mgr.add_code("loc1", "secret-code", NOW - timedelta(hours=1), NOW + timedelta(hours=1))
    stored_hash = mgr.get_hash("loc1")
    # Le code en clair ne doit jamais apparaître dans le hash.
    assert stored_hash is not None
    assert "secret-code" not in stored_hash
    # Un hash SHA-256 fait 64 caractères hexadécimaux.
    assert len(stored_hash) == 64


def test_different_salts_produce_different_hashes() -> None:
    mgr = _manager()
    mgr.add_code("a", "1234", NOW - timedelta(hours=1), NOW + timedelta(hours=1))
    mgr.add_code("b", "1234", NOW - timedelta(hours=1), NOW + timedelta(hours=1))
    # Même code mais sels différents => hash différents.
    assert mgr.get_hash("a") != mgr.get_hash("b")


def test_list_codes_metadata() -> None:
    mgr = _manager()
    mgr.add_code("loc1", "1234", NOW, NOW + timedelta(hours=1))
    codes = mgr.list_codes()
    assert len(codes) == 1
    assert codes[0]["label"] == "loc1"
    assert codes[0]["revoked"] is False


def test_add_code_invalid_window_raises() -> None:
    mgr = _manager()
    import pytest

    with pytest.raises(ValueError):
        mgr.add_code("loc1", "1234", NOW + timedelta(hours=1), NOW)
