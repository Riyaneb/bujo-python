"""bujo : une bibliothèque Python pour tenir un Bullet Journal.

Les classes principales s'importent directement depuis le paquet, par
exemple ``from bujo import Journal, Signifier``. Les autres outils sont
dans leur module : ``bujo.display`` (affichage), ``bujo.export``
(export Markdown) et ``bujo.exceptions`` (toutes les exceptions).
"""

import logging

from bujo.entries import Entry, Event, Note, Signifier, Task, TaskStatus
from bujo.exceptions import BujoError
from bujo.journal import Journal
from bujo.logging_config import setup_logging
from bujo.storage import load_journal, save_journal

# Liste des noms disponibles avec « from bujo import ... ».
__all__ = [
    "BujoError",
    "Entry",
    "Event",
    "Journal",
    "Note",
    "Signifier",
    "Task",
    "TaskStatus",
    "load_journal",
    "save_journal",
    "setup_logging",
]

# Par défaut, la bibliothèque n'affiche aucun message de log : c'est
# l'utilisateur qui choisit où les écrire, avec setup_logging.
logging.getLogger(__name__).addHandler(logging.NullHandler())
