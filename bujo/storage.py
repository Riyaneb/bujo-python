"""Sauvegarde et chargement du journal dans un fichier JSON.

On utilise JSON plutôt que ``pickle`` : le fichier est lisible dans
n'importe quel éditeur, et le charger ne peut pas exécuter de code.
"""

import json
import logging

from bujo.exceptions import BujoError, StorageError
from bujo.journal import Journal

logger = logging.getLogger(__name__)


def save_journal(journal: Journal, path: str) -> None:
    """Enregistre le journal dans un fichier JSON.

    Args:
        journal: Le journal à enregistrer.
        path: Le chemin du fichier.

    Raises:
        StorageError: Si le fichier ne peut pas être écrit.
    """
    try:
        with open(path, "w", encoding="utf-8") as file:
            # ensure_ascii=False garde les accents lisibles dans le fichier.
            json.dump(journal.to_dict(), file, ensure_ascii=False, indent=2)
    except OSError as error:
        logger.error("Sauvegarde impossible dans %s : %s", path, error)
        raise StorageError(f"Impossible d'écrire {path}.") from error
    logger.info("Journal enregistré dans %s", path)


def load_journal(path: str) -> Journal:
    """Charge un journal depuis un fichier JSON.

    Args:
        path: Le chemin du fichier à lire.

    Returns:
        Le journal reconstruit.

    Raises:
        StorageError: Si le fichier est introuvable, n'est pas du JSON
            valide ou contient des données incohérentes.
    """
    try:
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
        journal = Journal.from_dict(data)
    except (OSError, ValueError, KeyError, TypeError, BujoError) as error:
        # OSError : fichier introuvable ; ValueError : JSON invalide ;
        # KeyError, TypeError, BujoError : contenu incohérent.
        logger.error("Chargement impossible de %s : %s", path, error)
        raise StorageError(f"Impossible de charger {path}.") from error
    logger.info("Journal chargé depuis %s", path)
    return journal
