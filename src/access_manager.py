"""Gestion des codes d'accès pour le système de contrôle d'accès domotique.

Ce module implémente une logique pure (sans dépendance matérielle ni réseau)
permettant d'ajouter, vérifier, révoquer et lister des codes d'accès.

Points clés :
- Les codes sont stockés sous forme de hash (SHA-256 + sel) : jamais en clair.
- L'horloge (« now ») est injectable pour rendre la logique testable.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Callable, Optional


class AccessResult(str, Enum):
    """Résultat d'une vérification de code d'accès."""

    GRANTED = "granted"          # Accès autorisé
    INVALID = "invalid"          # Code inconnu ou révoqué
    EXPIRED = "expired"          # Fenêtre de validité dépassée
    NOT_YET_VALID = "not_yet"    # Fenêtre de validité pas encore commencée


@dataclass
class AccessDecision:
    """Décision retournée lors de la vérification d'un code."""

    granted: bool
    reason: AccessResult
    label: Optional[str] = None  # Libellé du code concerné (si trouvé)


@dataclass
class _StoredCode:
    """Représentation interne d'un code d'accès (jamais exposée telle quelle)."""

    label: str
    salt: bytes
    code_hash: str
    valid_from: datetime
    valid_to: datetime
    revoked: bool = field(default=False)


def _hash_code(code: str, salt: bytes) -> str:
    """Calcule le hash SHA-256 d'un code combiné à un sel.

    Le sel empêche les attaques par table précalculée (rainbow tables).
    """
    digest = hashlib.sha256(salt + code.encode("utf-8"))
    return digest.hexdigest()


# Type d'une fonction fournissant l'heure courante (injectable pour les tests).
NowProvider = Callable[[], datetime]


class AccessManager:
    """Gère un ensemble de codes d'accès et leurs fenêtres de validité."""

    def __init__(self, now_provider: Optional[NowProvider] = None) -> None:
        # Si aucune horloge n'est fournie, on utilise l'heure système réelle.
        self._now: NowProvider = now_provider or datetime.now
        # Index des codes par libellé.
        self._codes: dict[str, _StoredCode] = {}

    def add_code(
        self,
        label: str,
        code: str,
        valid_from: datetime,
        valid_to: datetime,
    ) -> None:
        """Ajoute un code d'accès avec une fenêtre de validité [from, to].

        Le code est immédiatement haché ; la valeur en clair n'est pas conservée.
        """
        if valid_to < valid_from:
            raise ValueError("valid_to doit être postérieur à valid_from")
        salt = os.urandom(16)
        self._codes[label] = _StoredCode(
            label=label,
            salt=salt,
            code_hash=_hash_code(code, salt),
            valid_from=valid_from,
            valid_to=valid_to,
        )

    def verify(self, code: str) -> AccessDecision:
        """Vérifie un code et retourne la décision d'accès.

        On parcourt les codes connus pour trouver celui dont le hash correspond,
        puis on contrôle la fenêtre de validité par rapport à l'heure courante.
        """
        now = self._now()
        for stored in self._codes.values():
            if stored.revoked:
                continue
            if _hash_code(code, stored.salt) == stored.code_hash:
                # Le code correspond : on vérifie la fenêtre temporelle.
                if now < stored.valid_from:
                    return AccessDecision(False, AccessResult.NOT_YET_VALID, stored.label)
                if now > stored.valid_to:
                    return AccessDecision(False, AccessResult.EXPIRED, stored.label)
                return AccessDecision(True, AccessResult.GRANTED, stored.label)
        # Aucun code ne correspond.
        return AccessDecision(False, AccessResult.INVALID, None)

    def revoke(self, label: str) -> bool:
        """Révoque un code par son libellé. Retourne True si le code existait."""
        stored = self._codes.get(label)
        if stored is None:
            return False
        stored.revoked = True
        return True

    def list_codes(self) -> list[dict]:
        """Liste les codes (métadonnées uniquement, jamais le code en clair)."""
        return [
            {
                "label": s.label,
                "valid_from": s.valid_from,
                "valid_to": s.valid_to,
                "revoked": s.revoked,
            }
            for s in self._codes.values()
        ]

    def get_hash(self, label: str) -> Optional[str]:
        """Retourne le hash stocké d'un code (utile pour vérifier l'absence de clair)."""
        stored = self._codes.get(label)
        return stored.code_hash if stored else None
