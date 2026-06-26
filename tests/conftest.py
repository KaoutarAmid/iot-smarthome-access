"""Configuration pytest : rend le paquet `src` importable depuis les tests."""

import os
import sys

# Ajoute la racine du projet au chemin d'import (parent du dossier tests/).
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
