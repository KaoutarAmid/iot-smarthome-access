"""Démonstration du système de contrôle d'accès domotique.

Scénario simulé :
1. Ajout d'un code d'accès valable aujourd'hui.
2. Vérification du code (accès accordé).
3. Pilotage des services AC et TV via MQTT (FakeTransport).
4. Affichage du journal d'accès.

Lancement : python examples/demo.py
"""

from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta

# Permet d'importer le paquet `src` quand on lance le script directement.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.access_manager import AccessManager, AccessResult  # noqa: E402
from src.mqtt_client import FakeTransport, MqttClient  # noqa: E402
from src.services import MockRelay, Service, ServiceController  # noqa: E402


def main() -> None:
    # Journal d'accès (liste d'événements horodatés).
    access_log: list[str] = []

    now = datetime(2026, 6, 26, 10, 0, 0)
    manager = AccessManager(now_provider=lambda: now)

    # 1. Ajout d'un code d'accès valable 24 h.
    manager.add_code(
        label="locataire-101",
        code="4827",
        valid_from=now - timedelta(hours=1),
        valid_to=now + timedelta(hours=23),
    )
    print("Code d'accès ajouté pour 'locataire-101'.")
    print(f"Stocké sous forme de hash : {manager.get_hash('locataire-101')[:16]}...")

    # 2. Vérification du code.
    decision = manager.verify("4827")
    timestamp = now.isoformat()
    if decision.granted:
        access_log.append(f"{timestamp} | ACCES ACCORDE | {decision.label}")
        print("\nAccès accordé : ouverture de la porte.")
    else:
        access_log.append(f"{timestamp} | ACCES REFUSE ({decision.reason.value})")
        print(f"\nAccès refusé : {decision.reason.value}")

    # Tentative avec un mauvais code (pour illustrer le journal).
    bad = manager.verify("0000")
    if not bad.granted:
        access_log.append(f"{timestamp} | ACCES REFUSE ({bad.reason.value})")

    # 3. Pilotage des services via MQTT simulé.
    relay = MockRelay()
    controller = ServiceController(relay)
    transport = FakeTransport()
    client = MqttClient(transport, controller)

    print("\nActivation des services à distance...")
    client.handle_command("service/AC/on")
    client.handle_command("service/TV/on")

    print("Etat des services :", controller.status())

    # 4. Affichage du journal d'accès.
    print("\n--- Journal d'accès ---")
    for entry in access_log:
        print(entry)


if __name__ == "__main__":
    main()
