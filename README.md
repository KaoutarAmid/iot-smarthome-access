# IoT Smart Home Access Control

![Python](https://img.shields.io/badge/Python-3.9%2B-blue?logo=python&logoColor=white)
![MQTT](https://img.shields.io/badge/Protocol-MQTT-660066?logo=eclipsemosquitto&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-pytest-0A9EDC?logo=pytest&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Status](https://img.shields.io/badge/Status-Démo-orange)

> Système de contrôle d'accès connecté pour appartements en location : déverrouillage par **code d'accès** à durée limitée, **activation à distance** de services (lumière, climatisation, TV) via des relais simulés, le tout sur une **architecture MQTT**.

---

## Présentation

Ce projet propose une brique logicielle de **contrôle d'accès domotique** pensée pour la location courte ou longue durée. Le locataire reçoit un code valable sur une fenêtre de temps précise ; une fois entré, il peut piloter à distance les équipements de l'appartement. Chaque tentative d'accès est journalisée.

L'implémentation Python est **entièrement testable sans matériel ni broker MQTT** : la couche réseau et les relais sont abstraits derrière des interfaces, avec des implémentations factices (`FakeTransport`, `MockRelay`).

---

## Technologies

- **Python 3.9+** — logique du contrôleur / device.
- **MQTT** — protocole de messagerie publish/subscribe (broker type Mosquitto), abstrait via un protocole `Transport`.
- **ESP32 / STM32** — microcontrôleurs cibles pour l'implémentation embarquée (lecture du clavier, pilotage des relais).
- **Capteurs / relais** — détection d'événements (porte) et commutation des services électriques.
- **pytest** — tests unitaires déterministes.

---

## Objectif

Fournir un cœur logiciel **propre, typé et testable** pour un système d'accès locatif, en isolant la logique métier (codes, services) des dépendances matérielles et réseau. Le code sert de base réutilisable, aussi bien pour une démo logicielle que pour un portage embarqué.

---

## Architecture

```
   ┌──────────────┐     publish/subscribe     ┌──────────────┐
   │ Application   │ ───────────────────────▶ │  Broker MQTT  │
   │ mobile / web  │   service/AC/on           │  (Mosquitto)  │
   └──────────────┘                            └──────┬───────┘
                                                       │  service/#
                                                       ▼
                                              ┌──────────────────┐
                                              │   Contrôleur      │
                                              │ (ESP32 / Python)  │
                                              │                   │
                                              │  AccessManager    │  ← vérification code + fenêtre
                                              │  ServiceController│  ← pilotage services
                                              │  Journal d'accès  │  ← journalisation
                                              └────────┬─────────┘
                                                       │  set_state(on/off)
                                                       ▼
                                       ┌───────────────────────────────┐
                                       │   Relais / Services            │
                                       │   LIGHT • AC • TV              │
                                       └───────────────────────────────┘
```

- **Gestion des codes d'accès** : `AccessManager` stocke des codes hachés avec une fenêtre de validité ; il accorde ou refuse l'accès.
- **Pilotage des services** : `ServiceController` agit sur un `RelayInterface` (réel ou simulé).
- **Couche MQTT** : `MqttClient` traduit les messages `service/<SERVICE>/<action>` en commandes.
- **Journalisation** : chaque décision d'accès est tracée (voir `examples/demo.py`).

---

## Fonctionnalités

- ✅ **Vérification de code d'accès avec expiration** — fenêtre `[valid_from, valid_to]`, motifs de refus explicites : `invalid`, `expired`, `not_yet`.
- ✅ **Commande de services** — électricité (lumière), climatisation, TV : `on` / `off` / `toggle`.
- ✅ **Journal d'accès** — historisation horodatée des accès accordés / refusés.
- ✅ **Détection d'événements** — commandes reçues et dispatchées via MQTT simulé.
- ✅ **Codes hachés** — SHA-256 + sel ; aucun code n'est stocké en clair.
- ✅ **Révocation** — un code peut être invalidé à tout moment.

---

## Installation

```bash
git clone https://github.com/KaoutarAmid/iot-smarthome-access.git
cd iot-smarthome-access

# (optionnel) environnement virtuel
python -m venv .venv
source .venv/bin/activate   # Windows : .venv\Scripts\activate

pip install -r requirements.txt
```

> `paho-mqtt` est **optionnel** : il n'est nécessaire que pour se connecter à un vrai broker. La démo et les tests fonctionnent sans.

---

## Utilisation

Lancer la démonstration :

```bash
python examples/demo.py
```

Exemple de sortie :

```
Code d'accès ajouté pour 'locataire-101'.
Stocké sous forme de hash : 3f2a9c1b...
Accès accordé : ouverture de la porte.
Activation des services à distance...
Etat des services : {'LIGHT': False, 'AC': True, 'TV': True}
--- Journal d'accès ---
2026-06-26T10:00:00 | ACCES ACCORDE | locataire-101
2026-06-26T10:00:00 | ACCES REFUSE (invalid)
```

---

## Tests

La suite de tests fonctionne **sans broker, sans `paho-mqtt`, sans matériel** :

```bash
pip install pytest
python -m pytest tests/ -q
```

L'horloge (`now`) et le transport sont injectés, garantissant des tests **déterministes** : codes valides / expirés / pas-encore-valides / invalides, révocation, on/off des services via relais simulé, dispatch des commandes MQTT, et vérification que les codes sont stockés **hachés (jamais en clair)**.

---

## Sécurité

- Les codes d'accès sont stockés sous forme de **hash SHA-256 combiné à un sel aléatoire** (`hashlib`), ce qui empêche la lecture des codes en clair et les attaques par table précalculée (rainbow tables).
- Un même code donne des hash différents selon le sel : pas de corrélation possible.
- Les fenêtres de validité limitent la durée d'exposition d'un code.

> Note : pour une mise en production, on ajouterait un dérivateur de clé lent (PBKDF2 / bcrypt / argon2), un chiffrement TLS du transport MQTT et une authentification du broker.

---

## Structure du projet

```
iot-smarthome-access/
├── README.md
├── LICENSE
├── requirements.txt
├── .gitignore
├── src/
│   ├── __init__.py
│   ├── access_manager.py    # Gestion des codes d'accès (hachage + validité)
│   ├── services.py          # Pilotage des services via relais
│   └── mqtt_client.py       # Couche MQTT (Transport + FakeTransport)
├── examples/
│   └── demo.py              # Scénario de démonstration
└── tests/
    ├── conftest.py
    ├── test_access_manager.py
    ├── test_services.py
    └── test_mqtt_client.py
```

---

## Améliorations futures

- 🔐 Dérivation de clé robuste (PBKDF2 / argon2) et TLS sur MQTT.
- 📱 Application mobile pour la génération et l'envoi de codes.
- 🗄️ Persistance des codes et du journal en base de données.
- 🚪 Capteurs réels (porte, présence) et intégration ESP32/STM32.
- 📊 Tableau de bord temps réel et notifications.
- ⏱️ Planification horaire des services (scénarios).

---

## Auteur

**Kaoutar Amid**

- LinkedIn : [https://www.linkedin.com/in/kaoutar-amid/](https://www.linkedin.com/in/kaoutar-amid/)
- GitHub : [https://github.com/KaoutarAmid](https://github.com/KaoutarAmid)

---

## Licence

Distribué sous licence **MIT**. Voir le fichier [LICENSE](LICENSE) pour plus de détails.
