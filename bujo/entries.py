# Modèle des entrées du Bullet Journal : tâches, événements et notes.

import uuid
from abc import ABC, abstractmethod
from datetime import date, datetime, time
from typing import Optional

from bujo.enums import Signifier, TaskStatus


class Entry(ABC):
    # Classe abstraite représentant une entrée du Bullet Journal.

    # Initialise l'entrée avec un ID unique, les dates et vérifie que le nom n'est pas vide.
    def __init__(self, name: str, description: str, log_date: Optional[date] = None, signifier: Optional[Signifier] = None) -> None:
        if not name or not name.strip():
            raise ValueError("Le nom de l'entrée ne peut pas être vide.")
        self._id = uuid.uuid4().hex
        self._name = name.strip()
        self._description = description
        self._created_at = datetime.now()
        self._log_date = log_date if log_date else self._created_at.date()
        self.signifier = signifier

    @property
    def id(self) -> str:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        if not value or not value.strip():
            raise ValueError("Le nom de l'entrée ne peut pas être vide.")
        self._name = value.strip()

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

    # Oblige chaque classe fille à définir son propre symbole d'affichage.
    @property
    @abstractmethod
    def symbol(self) -> str:
        # Retourne le symbole représentant le type d'entrée
        pass

    # Définit l'affichage technique de l'objet dans la console
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.name!r}, {self.log_date})"


class Task(Entry):
    # Classe représentant une tâche du Bullet Journal.

    # Initialise la tâche avec un statut (TODO par défaut) et l'ID d'origine si elle est migrée.
    def __init__(self, name: str, description: str, log_date: Optional[date] = None, signifier: Optional[Signifier] = None, status: TaskStatus = TaskStatus.TODO, migrated_from: Optional[str] = None) -> None:
        super().__init__(name, description, log_date, signifier)
        self._status = status
        self._migrated_from = migrated_from

    @property
    def status(self) -> TaskStatus:
        return self._status

    @property
    def migrated_from(self) -> Optional[str]:
        return self._migrated_from

    # Renvoie le symbole Bullet Journal correspondant à l'état actuel de la tâche
    @property
    def symbol(self) -> str:
        if self._status == TaskStatus.TODO:
            return "•"  # Pour une tâche à faire
        elif self._status == TaskStatus.DONE:
            return "×"  # Pour une tâche terminée
        elif self._status == TaskStatus.MIGRATED:
            return ">"  # Pour une tâche migrée vers un autre jour
        elif self._status == TaskStatus.SCHEDULED:
            return "<"  # Pour une tâche planifiée
        return "•"  # Pour une tâche abandonnée

    def is_pending(self) -> bool:
        return self._status == TaskStatus.TODO

    def complete(self) -> None:
        if self._status != TaskStatus.TODO:
            raise ValueError("La tâche n'est plus à faire.")
        self._status = TaskStatus.DONE

    def cancel(self) -> None:
        if self._status != TaskStatus.TODO:
            raise ValueError("La tâche n'est plus à faire.")
        self._status = TaskStatus.CANCELLED

    # Marque cette tâche comme migrée et renvoie une nouvelle copie pour la date cible.
    def migrate(self, new_date: date) -> "Task":
        if self._status != TaskStatus.TODO:
            raise ValueError("La tâche n'est plus à faire.")
        if new_date <= self._log_date:
            raise ValueError("La nouvelle date doit être après la date actuelle de la tâche.")
        self._status = TaskStatus.MIGRATED
        return Task(self.name, self.description, new_date, self.signifier, TaskStatus.TODO, migrated_from=self.id)

    # Marque cette tâche comme planifiée et renvoie une nouvelle copie pour une date future.
    def schedule(self, scheduled_date: date) -> "Task":
        if self._status != TaskStatus.TODO:
            raise ValueError("La tâche n'est plus à faire.")
        if scheduled_date <= self._log_date:
            raise ValueError("La date planifiée doit être après la date actuelle de la tâche.")
        self._status = TaskStatus.SCHEDULED
        return Task(self.name, self.description, scheduled_date, self.signifier, TaskStatus.TODO, migrated_from=self.id)


class Event(Entry):
    # Classe représentant un événement du Bullet Journal

    # Initialise l'événement avec une date et une heure optionnelle.
    def __init__(self, name: str, description: str, event_date: date, event_time: Optional[time] = None, signifier: Optional[Signifier] = None) -> None:
        super().__init__(name, description, event_date, signifier)
        self._event_time = event_time

    @property
    def event_date(self) -> date:
        return self._log_date

    @property
    def event_time(self) -> Optional[time]:
        return self._event_time

    @property
    def symbol(self) -> str:
        return "○"


class Note(Entry):
    # Classe représentant une note du Bullet Journal

    # Initialise la note avec un nom et une description.
    def __init__(self, name: str, description: str, log_date: Optional[date] = None, signifier: Optional[Signifier] = None) -> None:
        super().__init__(name, description, log_date, signifier)

    @property
    def symbol(self) -> str:
        return "–"