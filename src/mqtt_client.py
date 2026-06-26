"""Couche MQTT légère pour piloter les services via des commandes textuelles.

Le transport est abstrait derrière le protocole `Transport`. Une implémentation
`FakeTransport` permet d'exécuter et de tester la logique sans broker MQTT ni
dépendance à `paho-mqtt`.

Format des commandes : ``service/<SERVICE>/<action>`` — ex. ``service/AC/on``.
"""

from __future__ import annotations

from typing import Callable, Dict, List, Optional, Protocol, Tuple

from .services import Service, ServiceController

# Type d'un gestionnaire de message : (topic, payload) -> None
MessageHandler = Callable[[str, str], None]


class Transport(Protocol):
    """Contrat minimal d'un transport de messages (type MQTT)."""

    def publish(self, topic: str, payload: str) -> None:
        """Publie un message sur un topic."""
        ...

    def subscribe(self, topic: str, handler: MessageHandler) -> None:
        """S'abonne à un topic et enregistre un gestionnaire."""
        ...


class FakeTransport:
    """Transport en mémoire pour les tests : pas de réseau, pas de broker.

    Les messages publiés sont conservés et, si un abonnement correspond au
    topic, le gestionnaire associé est appelé immédiatement (livraison locale).
    """

    def __init__(self) -> None:
        # Historique des publications : utile pour les assertions de test.
        self.published: List[Tuple[str, str]] = []
        # Abonnements : topic -> liste de gestionnaires.
        self._subscriptions: Dict[str, List[MessageHandler]] = {}

    def publish(self, topic: str, payload: str) -> None:
        self.published.append((topic, payload))
        # Livraison locale immédiate aux abonnés du topic exact.
        for handler in self._subscriptions.get(topic, []):
            handler(topic, payload)

    def subscribe(self, topic: str, handler: MessageHandler) -> None:
        self._subscriptions.setdefault(topic, []).append(handler)


def create_paho_transport(host: str, port: int = 1883):  # pragma: no cover
    """Crée un transport basé sur paho-mqtt (import optionnel, à l'exécution).

    Cette fonction n'est PAS importée au chargement du module : paho-mqtt n'est
    requis que si l'on veut un vrai broker. Les tests utilisent FakeTransport.
    """
    try:
        import paho.mqtt.client as mqtt  # noqa: F401
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "paho-mqtt n'est pas installé. Installez-le avec `pip install paho-mqtt` "
            "ou utilisez FakeTransport pour les tests."
        ) from exc

    raise NotImplementedError(
        "Transport paho-mqtt réel non implémenté dans cette version de démonstration."
    )


class MqttClient:
    """Relie un transport de messages au contrôleur de services.

    Les commandes reçues au format ``service/<SERVICE>/<action>`` sont traduites
    en appels sur le `ServiceController`.
    """

    COMMAND_PREFIX = "service"

    def __init__(self, transport: Transport, controller: ServiceController) -> None:
        self._transport = transport
        self._controller = controller

    def listen(self, topic: str = "service/#") -> None:
        """S'abonne au topic de commandes et enregistre le dispatcher."""
        self._transport.subscribe(topic, self._on_message)

    def _on_message(self, topic: str, payload: str) -> None:
        """Traite un message entrant et applique la commande correspondante."""
        self.handle_command(topic)

    def handle_command(self, topic: str) -> Optional[bool]:
        """Interprète un topic de commande et agit sur le service.

        Retourne le nouvel état du service (True/False), ou None si la commande
        est invalide. Topic attendu : ``service/<SERVICE>/<on|off>``.
        """
        parts = topic.split("/")
        if len(parts) != 3 or parts[0] != self.COMMAND_PREFIX:
            return None

        _, raw_service, raw_action = parts
        try:
            service = Service(raw_service.upper())
        except ValueError:
            return None

        action = raw_action.lower()
        if action == "on":
            self._controller.turn_on(service)
            return True
        if action == "off":
            self._controller.turn_off(service)
            return False
        return None

    def send_command(self, service: Service, on: bool) -> None:
        """Publie une commande de pilotage d'un service sur le transport."""
        action = "on" if on else "off"
        topic = f"{self.COMMAND_PREFIX}/{service.value}/{action}"
        self._transport.publish(topic, action)
