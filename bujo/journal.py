"""Journal : point d'entrée principal pour gérer le Bullet Journal.

La classe ``Journal`` crée les pages (Daily Logs, Monthly Logs,
collections) et y range les entrées. Pour retrouver une entrée à
partir de son identifiant, elle parcourt simplement toutes les pages.
"""

import logging
from datetime import date, time
from typing import Optional

from bujo.entries import (
    Entry,
    Event,
    Note,
    Signifier,
    Task,
)
from bujo.exceptions import (
    EntryNotFoundError,
    InvalidTransitionError,
)
from bujo.logs import (
    Collection,
    DailyLog,
    Log,
    MonthlyLog,
)

logger = logging.getLogger(__name__)


class Journal:
    """Gestionnaire principal du Bullet Journal."""

    def __init__(self) -> None:
        """Crée un journal vide."""
        # Clé : le jour.
        self._daily_logs: dict[date, DailyLog] = {}
        # Clé : le couple (année, mois).
        self._monthly_logs: dict[tuple[int, int], MonthlyLog] = {}
        # Clé : le nom de la collection en minuscules.
        self._collections: dict[str, Collection] = {}

    # Pages du journal

    def daily_log(self, day: Optional[date] = None) -> DailyLog:
        """Renvoie le Daily Log d'un jour (aujourd'hui par défaut).

        La page est créée si elle n'existe pas encore.
        """
        if day is None:
            day = date.today()
        if day not in self._daily_logs:
            self._daily_logs[day] = DailyLog(day)
        return self._daily_logs[day]

    def monthly_log(
        self, year: Optional[int] = None, month: Optional[int] = None
    ) -> MonthlyLog:
        """Renvoie le Monthly Log d'un mois (le mois en cours par défaut).

        La page est créée si elle n'existe pas encore.
        """
        if year is None:
            year = date.today().year
        if month is None:
            month = date.today().month
        if (year, month) not in self._monthly_logs:
            self._monthly_logs[(year, month)] = MonthlyLog(year, month)
        return self._monthly_logs[(year, month)]

    @property
    def daily_logs(self) -> list[DailyLog]:
        """Les Daily Logs, du plus ancien au plus récent."""
        result = []
        for day in sorted(self._daily_logs):
            result.append(self._daily_logs[day])
        return result

    @property
    def monthly_logs(self) -> list[MonthlyLog]:
        """Les Monthly Logs, du plus ancien au plus récent."""
        result = []
        for key in sorted(self._monthly_logs):
            result.append(self._monthly_logs[key])
        return result

    @property
    def collections(self) -> list[Collection]:
        """Les collections, triées par nom."""
        result = []
        for key in sorted(self._collections):
            result.append(self._collections[key])
        return result

    @property
    def pages(self) -> list[Log]:
        """Toutes les pages : mois, puis jours, puis collections."""
        return self.monthly_logs + self.daily_logs + self.collections

    # Ajout d'entrées

    def add_task(
        self,
        name: str,
        description: str = "",
        day: Optional[date] = None,
        signifier: Optional[Signifier] = None,
    ) -> Task:
        """Ajoute une tâche au Daily Log d'un jour et la renvoie."""
        log = self.daily_log(day)
        task = Task(name, description, log.day, signifier)
        self._store(log, task)
        return task

    def add_monthly_task(
        self,
        name: str,
        description: str = "",
        year: Optional[int] = None,
        month: Optional[int] = None,
    ) -> Task:
        """Ajoute une tâche au Monthly Log d'un mois et la renvoie.

        La tâche est datée du premier jour du mois.
        """
        log = self.monthly_log(year, month)
        task = Task(name, description, date(log.year, log.month, 1))
        self._store(log, task)
        return task

    def add_event(
        self,
        name: str,
        day: date,
        event_time: Optional[time] = None,
        description: str = "",
    ) -> Event:
        """Ajoute un événement au Daily Log de son jour et le renvoie."""
        event = Event(name, description, day, event_time)
        self._store(self.daily_log(day), event)
        return event

    def add_note(self, name: str, description: str = "") -> Note:
        """Ajoute une note au Daily Log d'aujourd'hui et la renvoie."""
        note = Note(name, description)
        self._store(self.daily_log(note.log_date), note)
        return note

    # Consultation

    @property
    def entries(self) -> list[Entry]:
        """Toutes les entrées du journal, page par page."""
        result = []
        for page in self.pages:
            result.extend(page.entries)
        return result

    @property
    def pending_tasks(self) -> list[Task]:
        """Les tâches encore à faire, page par page."""
        result = []
        for page in self.pages:
            result.extend(page.pending_tasks)
        return result

    def get_entry(self, entry_id: str) -> Entry:
        """Renvoie une entrée à partir de son identifiant.

        Raises:
            EntryNotFoundError: Si aucune entrée n'a cet identifiant.
        """
        for page in self.pages:
            for entry in page.entries:
                if entry.id == entry_id:
                    return entry
        logger.error("Entrée introuvable : %s", entry_id)
        raise EntryNotFoundError(f"Aucune entrée {entry_id}.")

    def get_task(self, entry_id: str) -> Task:
        """Renvoie une tâche à partir de son identifiant.

        Raises:
            EntryNotFoundError: Si aucune entrée n'a cet identifiant.
            InvalidTransitionError: Si l'entrée n'est pas une tâche : un
                événement ou une note n'a pas d'état, on ne peut donc
                ni le terminer, ni l'abandonner, ni le migrer.
        """
        entry = self.get_entry(entry_id)
        if not isinstance(entry, Task):
            logger.error("L'entrée %r n'est pas une tâche", entry)
            raise InvalidTransitionError(
                f"'{entry.name}' n'est pas une tâche : "
                "elle n'a pas d'état à changer."
            )
        return entry

    # Modification

    def complete_task(self, entry_id: str) -> None:
        """Marque une tâche comme terminée."""
        self.get_task(entry_id).complete()

    def cancel_task(self, entry_id: str) -> None:
        """Marque une tâche comme abandonnée."""
        self.get_task(entry_id).cancel()

    def set_signifier(
        self, entry_id: str, signifier: Optional[Signifier]
    ) -> None:
        """Ajoute, change ou retire (``None``) le signifiant d'une entrée."""
        self.get_entry(entry_id).signifier = signifier

    def delete_entry(self, entry_id: str) -> None:
        """Supprime définitivement une entrée du journal.

        Raises:
            EntryNotFoundError: Si aucune entrée n'a cet identifiant.
        """
        entry = self.get_entry(entry_id)
        for page in self.pages:
            if entry in page.entries:
                page.remove(entry)
        logger.info("Entrée supprimée : %s", entry_id)

    # Méthodes internes

    def _store(self, log: Log, entry: Entry) -> None:
        """Range une entrée dans une page."""
        log.add(entry)
        logger.debug("%r ajoutée dans « %s »", entry, log.title)
