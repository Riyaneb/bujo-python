# Modèle des entrées du Bullet Journal : événements et notes

import logging
import uuid
from abc import ABC, abstractmethod
from datetime import date, datetime, time
from enum import Enum
from typing import Optional

from bujo.exceptions import EmptyNameError, InvalidDateError

logger = logging.getLogger(__name__)


class TaskStatus(Enum):
    # État d'une tâche dans son cycle de vie. Une tâche commence toujours à l'état ``TODO``

    TODO = "à faire"
    DONE = "terminée"
    MIGRATED = "migrée"
    SCHEDULED = "planifiée"
    CANCELLED = "abandonnée"


class Signifier(Enum):
    # Signifiant ajouté devant une entrée pour la mettre en valeur

    PRIORITY = "*"
    IDEA = "!"


# Vérifie que le nom n'est pas vide et le renvoie sans les espaces autour
def validate_name(name: str) -> str:
    if not name or not name.strip():
        logger.error("Nom invalide : %r", name)
        raise EmptyNameError("Le nom de l'entrée ne peut pas être vide.")
    return name.strip()


# Vérifie que la valeur est exactement une date (un datetime est refusé car il ne se compare pas à une date)
def validate_date(value: date) -> date:
    if type(value) is not date:
        logger.error("Date invalide : %r", value)
        raise InvalidDateError(f"Date invalide : {value}.")
    return value


# Vérifie que l'heure est valide
def validate_time(value: Optional[time]) -> Optional[time]:
    if value is not None and type(value) is not time:
        logger.error("Heure invalide : %r", value)
        raise InvalidDateError(f"Heure invalide : {value}.")
    return value


class Entry(ABC):
    # Classe abstraite représentant une entrée du Bullet Journal

    # Initialise l'entrée avec un ID unique, les dates et vérifie que le nom n'est pas vide
    def __init__(self, name: str, description: str, log_date: Optional[date] = None, signifier: Optional[Signifier] = None) -> None:
        self._id = uuid.uuid4().hex
        self._name = validate_name(name)
        self._description = description
        self._created_at = datetime.now()
        self._log_date = validate_date(log_date if log_date else self._created_at.date())
        self.signifier = signifier

    @property
    def id(self) -> str:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        self._name = validate_name(value)

    @property
    def description(self) -> str:
        return self._description

    @description.setter
    def description(self, value: str) -> None:
        self._description = value.strip() if value else ""

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def log_date(self) -> date:
        return self._log_date

    # Oblige chaque classe fille à définir son propre symbole d'affichage
    @property
    @abstractmethod
    def symbol(self) -> str:
        # Retourne le symbole représentant le type d'entrée
        pass

    # Convertit l'entrée en dictionnaire pour la sauvegarde JSON, chaque classe fille y ajoute son type
    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "name": self._name,
            "description": self._description,
            "created_at": self._created_at.isoformat(),
            "log_date": self._log_date.isoformat(),
            "signifier": self.signifier.name if self.signifier else None,
        }

    # Remet l'ID, la date de création et le signifiant d'origine après un from_dict.
    def _load_common(self, data: dict) -> None:
        self._id = data["id"]
        self._created_at = datetime.fromisoformat(data["created_at"])
        self.signifier = Signifier[data["signifier"]] if data["signifier"] else None

    # Définit l'affichage technique de l'objet dans la console
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.name!r}, {self.log_date})"


class Event(Entry):
    # Classe représentant un événement du Bullet Journal

    # Initialise l'événement avec une date obligatoire et une heure optionnelle.
    def __init__(self, name: str, description: str, event_date: date, event_time: Optional[time] = None, signifier: Optional[Signifier] = None) -> None:
        # On vérifie la date avant le super() sinon une date vide deviendrait la date du jour
        validate_date(event_date)
        super().__init__(name, description, event_date, signifier)
        self._event_time = validate_time(event_time)

    @property
    def event_date(self) -> date:
        return self._log_date

    @property
    def event_time(self) -> Optional[time]:
        return self._event_time

    @property
    def symbol(self) -> str:
        return "○"

    # Ajoute le type et l'heure de l'événement au dictionnaire
    def to_dict(self) -> dict:
        data = super().to_dict()
        data["type"] = "event"
        data["event_time"] = self._event_time.isoformat() if self._event_time else None
        return data

    # Reconstruit un événement à partir du dictionnaire produit par to_dict
    @classmethod
    def from_dict(cls, data: dict) -> "Event":
        event_time = time.fromisoformat(data["event_time"]) if data["event_time"] else None
        event = cls(data["name"], data["description"], date.fromisoformat(data["log_date"]), event_time)
        event._load_common(data)
        return event


class Note(Entry):
    # Classe représentant une note du Bullet Journal

    # Initialise la note avec un nom et une description
    def __init__(self, name: str, description: str, log_date: Optional[date] = None, signifier: Optional[Signifier] = None) -> None:
        super().__init__(name, description, log_date, signifier)

    @property
    def symbol(self) -> str:
        return "–"

    # Ajoute le type de l'entrée au dictionnaire
    def to_dict(self) -> dict:
        data = super().to_dict()
        data["type"] = "note"
        return data

    # Reconstruit une note à partir du dictionnaire produit par to_dict
    @classmethod
    def from_dict(cls, data: dict) -> "Note":
        note = cls(data["name"], data["description"], date.fromisoformat(data["log_date"]))
        note._load_common(data)
        return note