"""Entrées du journal : tâches, événements et notes.

Ce module contient :

- les énumérations ``TaskStatus`` (états d'une tâche) et ``Signifier``
  (signifiants) ;
- les fonctions de validation des saisies (nom, date, heure) ;
- la classe abstraite ``Entry`` et ses trois classes filles ``Task``,
  ``Event`` et ``Note``.

Chaque entrée sait se convertir en dictionnaire (``to_dict``) et se
reconstruire à partir d'un dictionnaire (``from_dict``) : c'est la
base de la sauvegarde JSON.
"""

import logging
import uuid
from abc import ABC, abstractmethod
from datetime import date, datetime, time
from enum import Enum
from typing import Optional

from bujo.exceptions import (
    EmptyNameError,
    InvalidDateError,
    InvalidTransitionError,
)

logger = logging.getLogger(__name__)


# Énumérations


class TaskStatus(Enum):
    """État d'une tâche dans son cycle de vie.

    Une tâche commence toujours à l'état ``TODO``. Les quatre autres
    états sont définitifs (voir la classe ``Task``).
    """

    TODO = "à faire"
    DONE = "terminée"
    MIGRATED = "migrée"
    SCHEDULED = "planifiée"
    CANCELLED = "abandonnée"


class Signifier(Enum):
    """Signifiant ajouté devant une entrée pour la mettre en valeur.

    La valeur de chaque membre est le symbole affiché.
    """

    PRIORITY = "*"
    IDEA = "!"


# Validation des saisies


def validate_name(name: str) -> str:
    """Vérifie qu'un nom n'est pas vide.

    Args:
        name: Le nom à vérifier.

    Returns:
        Le nom, sans les espaces au début et à la fin.

    Raises:
        EmptyNameError: Si le nom est vide ou n'est pas un texte.
    """
    if not isinstance(name, str) or name.strip() == "":
        logger.error("Nom invalide : %r", name)
        raise EmptyNameError("Le nom ne peut pas être vide.")
    return name.strip()


def validate_date(value: date) -> date:
    """Vérifie qu'une valeur est une date (sans heure).

    Un ``datetime`` est refusé : Python ne sait pas le comparer avec
    une ``date``, ce qui ferait planter la migration.

    Args:
        value: La valeur à vérifier.

    Returns:
        La date, inchangée.

    Raises:
        InvalidDateError: Si la valeur n'est pas une date.
    """
    if isinstance(value, datetime) or not isinstance(value, date):
        logger.error("Date invalide : %r", value)
        raise InvalidDateError(f"Date invalide : {value}.")
    return value


def validate_time(value: Optional[time]) -> Optional[time]:
    """Vérifie qu'une heure est valide (ou absente).

    Args:
        value: L'heure à vérifier, ou ``None``.

    Returns:
        L'heure, inchangée.

    Raises:
        InvalidDateError: Si la valeur n'est ni une heure ni ``None``.
    """
    if value is not None and not isinstance(value, time):
        logger.error("Heure invalide : %r", value)
        raise InvalidDateError(f"Heure invalide : {value}.")
    return value


# Entrées


class Entry(ABC):
    """Classe abstraite commune à toutes les entrées du journal.

    Les attributs sont privés (préfixe ``_``) et lus à travers des
    propriétés : c'est l'encapsulation.
    """

    def __init__(
        self,
        name: str,
        description: str,
        log_date: Optional[date] = None,
        signifier: Optional[Signifier] = None,
    ) -> None:
        """Crée une entrée.

        Args:
            name: Nom de l'entrée (non vide).
            description: Description de l'entrée (peut être vide).
            log_date: Date du log de l'entrée (aujourd'hui par défaut).
            signifier: Signifiant facultatif (priorité ou idée).

        Raises:
            EmptyNameError: Si le nom est vide.
            InvalidDateError: Si ``log_date`` n'est pas une date.
        """
        if log_date is None:
            log_date = date.today()
        self._id = uuid.uuid4().hex
        self._name = validate_name(name)
        self._description = description
        self._created_at = datetime.now()
        self._log_date = validate_date(log_date)
        self._signifier = signifier

    @property
    def id(self) -> str:
        """Identifiant unique de l'entrée (lecture seule)."""
        return self._id

    @property
    def name(self) -> str:
        """Nom de l'entrée (lecture seule)."""
        return self._name

    @property
    def description(self) -> str:
        """Description de l'entrée (lecture seule)."""
        return self._description

    @property
    def created_at(self) -> datetime:
        """Date et heure de création (lecture seule)."""
        return self._created_at

    @property
    def log_date(self) -> date:
        """Date du log de l'entrée (lecture seule)."""
        return self._log_date

    @property
    def signifier(self) -> Optional[Signifier]:
        """Signifiant de l'entrée, ou ``None``."""
        return self._signifier

    @signifier.setter
    def signifier(self, value: Optional[Signifier]) -> None:
        """Modifie le signifiant (``None`` pour le retirer)."""
        self._signifier = value

    @property
    @abstractmethod
    def symbol(self) -> str:
        """Symbole du rapid logging qui représente l'entrée."""

    def to_dict(self) -> dict:
        """Convertit l'entrée en dictionnaire compatible avec JSON.

        Chaque classe fille complète ce dictionnaire, au moins avec
        son type (``"task"``, ``"event"`` ou ``"note"``).

        Returns:
            Le dictionnaire qui décrit l'entrée.
        """
        signifier_name = None
        if self._signifier is not None:
            signifier_name = self._signifier.name  # par exemple "IDEA"
        return {
            "id": self._id,
            "name": self._name,
            "description": self._description,
            "created_at": self._created_at.isoformat(),
            "log_date": self._log_date.isoformat(),
            "signifier": signifier_name,
        }

    def _load_common(self, data: dict) -> None:
        """Rétablit l'identifiant, la date de création et le signifiant.

        Args:
            data: Le dictionnaire produit par ``to_dict``.
        """
        self._id = data["id"]
        self._created_at = datetime.fromisoformat(data["created_at"])
        if data["signifier"] is not None:
            self._signifier = Signifier[data["signifier"]]

    def __repr__(self) -> str:
        """Renvoie une représentation lisible, utile pour déboguer."""
        return f"{type(self).__name__}('{self._name}', {self._log_date})"


class Task(Entry):
    """Tâche : une chose à faire, avec un état qui évolue.

    Une tâche est créée à l'état « à faire ». Elle ne peut changer
    d'état que si elle est encore à faire : les autres états sont
    définitifs.
    """

    def __init__(
        self,
        name: str,
        description: str,
        log_date: Optional[date] = None,
        signifier: Optional[Signifier] = None,
        migrated_from: Optional[str] = None,
    ) -> None:
        """Crée une tâche à faire.

        Args:
            name: Nom de la tâche (non vide).
            description: Description de la tâche (peut être vide).
            log_date: Date du log de la tâche (aujourd'hui par défaut).
            signifier: Signifiant facultatif (priorité ou idée).
            migrated_from: Identifiant de la tâche d'origine si la
                tâche vient d'une migration ou d'une planification.
        """
        super().__init__(name, description, log_date, signifier)
        self._status = TaskStatus.TODO
        self._migrated_from = migrated_from

    @property
    def status(self) -> TaskStatus:
        """État de la tâche (modifié seulement par les méthodes)."""
        return self._status

    @property
    def migrated_from(self) -> Optional[str]:
        """Identifiant de la tâche d'origine, ou ``None``."""
        return self._migrated_from

    @property
    def symbol(self) -> str:
        """Symbole de la tâche, qui dépend de son état.

        Une tâche abandonnée garde sa puce « • » : c'est son nom qui
        est barré à l'affichage.
        """
        if self._status == TaskStatus.DONE:
            return "×"
        elif self._status == TaskStatus.MIGRATED:
            return ">"
        elif self._status == TaskStatus.SCHEDULED:
            return "<"
        else:
            return "•"

    def is_pending(self) -> bool:
        """Indique si la tâche est encore à faire."""
        return self._status == TaskStatus.TODO

    def complete(self) -> None:
        """Marque la tâche comme terminée.

        Raises:
            InvalidTransitionError: Si la tâche n'est pas à faire.
        """
        self._check_pending()
        self._status = TaskStatus.DONE
        logger.info("Tâche terminée : %r", self)

    def cancel(self) -> None:
        """Abandonne la tâche.

        Raises:
            InvalidTransitionError: Si la tâche n'est pas à faire.
        """
        self._check_pending()
        self._status = TaskStatus.CANCELLED
        logger.info("Tâche abandonnée : %r", self)

    def migrate(self, target_date: date) -> "Task":
        """Reporte la tâche vers un jour postérieur.

        La tâche d'origine reste dans son log avec l'état « migrée ».
        Une copie à faire est créée pour la date cible.

        Args:
            target_date: Le jour vers lequel reporter la tâche.

        Returns:
            La nouvelle tâche.

        Raises:
            InvalidTransitionError: Si la tâche n'est pas à faire.
            InvalidDateError: Si la date n'est pas postérieure.
        """
        # On vérifie tout avant de modifier l'état de la tâche.
        self._check_pending()
        validate_date(target_date)
        if target_date <= self._log_date:
            logger.error("Migration de %r vers %s", self, target_date)
            raise InvalidDateError(
                "La date de migration doit être après le "
                f"{self._log_date}."
            )
        self._status = TaskStatus.MIGRATED
        logger.info("Tâche migrée au %s : %r", target_date, self)
        return self._copy_to(target_date)

    def schedule(self, target_date: date) -> "Task":
        """Planifie la tâche dans un mois futur.

        Args:
            target_date: Une date dans un mois postérieur.

        Returns:
            La nouvelle tâche.

        Raises:
            InvalidTransitionError: Si la tâche n'est pas à faire.
            InvalidDateError: Si la date n'est pas dans un mois futur.
        """
        self._check_pending()
        validate_date(target_date)
        year = self._log_date.year
        month = self._log_date.month
        if target_date.year < year or (
            target_date.year == year and target_date.month <= month
        ):
            logger.error("Planification de %r en %s", self, target_date)
            raise InvalidDateError(
                "La planification doit viser un mois postérieur."
            )
        self._status = TaskStatus.SCHEDULED
        logger.info("Tâche planifiée au %s : %r", target_date, self)
        return self._copy_to(target_date)

    def to_dict(self) -> dict:
        """Convertit la tâche en dictionnaire (avec son état)."""
        data = super().to_dict()
        data["type"] = "task"
        data["status"] = self._status.name
        data["migrated_from"] = self._migrated_from
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        """Reconstruit une tâche à partir d'un dictionnaire.

        Args:
            data: Le dictionnaire produit par ``to_dict``.

        Returns:
            La tâche reconstruite, avec son identifiant et son état.
        """
        task = cls(
            data["name"],
            data["description"],
            date.fromisoformat(data["log_date"]),
            migrated_from=data["migrated_from"],
        )
        task._load_common(data)
        task._status = TaskStatus[data["status"]]
        return task

    def _check_pending(self) -> None:
        """Lève une erreur si la tâche n'est plus à faire.

        Raises:
            InvalidTransitionError: Si la tâche n'est pas à faire.
        """
        if self._status != TaskStatus.TODO:
            logger.error("Transition interdite pour %r", self)
            raise InvalidTransitionError(
                f"La tâche '{self._name}' est déjà "
                f"« {self._status.value} » : elle ne peut plus changer."
            )

    def _copy_to(self, target_date: date) -> "Task":
        """Crée une copie à faire de la tâche, à une autre date."""
        return Task(
            self._name,
            self._description,
            target_date,
            self._signifier,
            migrated_from=self._id,
        )


class Event(Entry):
    """Événement : quelque chose qui a lieu à une date donnée."""

    def __init__(
        self,
        name: str,
        description: str,
        event_date: date,
        event_time: Optional[time] = None,
        signifier: Optional[Signifier] = None,
    ) -> None:
        """Crée un événement.

        Args:
            name: Nom de l'événement (non vide).
            description: Description de l'événement (peut être vide).
            event_date: Date de l'événement (obligatoire).
            event_time: Heure de l'événement (facultative).
            signifier: Signifiant facultatif (priorité ou idée).

        Raises:
            InvalidDateError: Si la date ou l'heure est invalide.
        """
        # La date est obligatoire : on la vérifie avant de l'utiliser.
        validate_date(event_date)
        super().__init__(name, description, event_date, signifier)
        self._event_time = validate_time(event_time)

    @property
    def event_date(self) -> date:
        """Date de l'événement (la même que la date du log)."""
        return self._log_date

    @property
    def event_time(self) -> Optional[time]:
        """Heure de l'événement, ou ``None``."""
        return self._event_time

    @property
    def symbol(self) -> str:
        """Symbole d'un événement : « ○ »."""
        return "○"

    def to_dict(self) -> dict:
        """Convertit l'événement en dictionnaire (avec son heure)."""
        data = super().to_dict()
        data["type"] = "event"
        if self._event_time is None:
            data["event_time"] = None
        else:
            data["event_time"] = self._event_time.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Event":
        """Reconstruit un événement à partir d'un dictionnaire.

        Args:
            data: Le dictionnaire produit par ``to_dict``.

        Returns:
            L'événement reconstruit, avec son identifiant.
        """
        event_time = None
        if data["event_time"] is not None:
            event_time = time.fromisoformat(data["event_time"])
        event = cls(
            data["name"],
            data["description"],
            date.fromisoformat(data["log_date"]),
            event_time,
        )
        event._load_common(data)
        return event


class Note(Entry):
    """Note : une information à retenir, sans état."""

    @property
    def symbol(self) -> str:
        """Symbole d'une note : « – »."""
        return "–"

    def to_dict(self) -> dict:
        """Convertit la note en dictionnaire."""
        data = super().to_dict()
        data["type"] = "note"
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Note":
        """Reconstruit une note à partir d'un dictionnaire.

        Args:
            data: Le dictionnaire produit par ``to_dict``.

        Returns:
            La note reconstruite, avec son identifiant.
        """
        note = cls(
            data["name"],
            data["description"],
            date.fromisoformat(data["log_date"]),
        )
        note._load_common(data)
        return note


def entry_from_dict(data: dict) -> Entry:
    """Reconstruit une entrée en choisissant la classe d'après son type.

    Args:
        data: Le dictionnaire produit par ``to_dict``.

    Returns:
        Une ``Task``, un ``Event`` ou une ``Note``.

    Raises:
        ValueError: Si le type d'entrée est inconnu.
    """
    entry_type = data["type"]
    if entry_type == "task":
        return Task.from_dict(data)
    elif entry_type == "event":
        return Event.from_dict(data)
    elif entry_type == "note":
        return Note.from_dict(data)
    else:
        raise ValueError(f"Type d'entrée inconnu : {entry_type}.")
