"""Contrôle des services électriques (lumière, climatisation, TV) via relais.

L'accès au matériel est abstrait derrière `RelayInterface`. Une implémentation
`MockRelay` permet de tester la logique sans matériel réel.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum


class Service(str, Enum):
    """Services pilotables de l'appartement connecté."""

    LIGHT = "LIGHT"  # Éclairage
    AC = "AC"        # Climatisation
    TV = "TV"        # Télévision


class RelayInterface(ABC):
    """Interface d'un relais physique (ou simulé).

    Un relais traduit une commande logique (on/off) en action matérielle.
    """

    @abstractmethod
    def set_state(self, service: Service, on: bool) -> None:
        """Active (on=True) ou désactive (on=False) le relais d'un service."""
        raise NotImplementedError

    @abstractmethod
    def get_state(self, service: Service) -> bool:
        """Retourne l'état courant du relais d'un service."""
        raise NotImplementedError


class MockRelay(RelayInterface):
    """Relais simulé : mémorise l'état en mémoire (pour tests et démos)."""

    def __init__(self) -> None:
        # Par défaut, tous les services sont éteints.
        self._states: dict[Service, bool] = {s: False for s in Service}

    def set_state(self, service: Service, on: bool) -> None:
        self._states[service] = on

    def get_state(self, service: Service) -> bool:
        return self._states[service]


class ServiceController:
    """Pilote l'état des services en s'appuyant sur un relais injecté."""

    def __init__(self, relay: RelayInterface) -> None:
        self._relay = relay

    def turn_on(self, service: Service) -> None:
        """Allume un service."""
        self._relay.set_state(service, True)

    def turn_off(self, service: Service) -> None:
        """Éteint un service."""
        self._relay.set_state(service, False)

    def toggle(self, service: Service) -> bool:
        """Inverse l'état d'un service et retourne le nouvel état."""
        new_state = not self._relay.get_state(service)
        self._relay.set_state(service, new_state)
        return new_state

    def is_on(self, service: Service) -> bool:
        """Indique si un service est actuellement allumé."""
        return self._relay.get_state(service)

    def status(self) -> dict[str, bool]:
        """Retourne l'état de tous les services sous forme de dictionnaire."""
        return {s.value: self._relay.get_state(s) for s in Service}
