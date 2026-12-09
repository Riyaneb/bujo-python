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
    TaskStatus,
    entry_from_dict,
)
from bujo.exceptions import (
    CollectionNotFoundError,
    DuplicateCollectionError,
    DuplicateEntryError,
    EntryNotFoundError,
    InvalidTransitionError,
)
from bujo.logs import (
    Collection,
    DailyLog,
    FutureLog,
    Log,
    MonthlyLog,
    next_month,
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

    def future_log(
        self, months: int = 6, today: Optional[date] = None
    ) -> FutureLog:
        """Construit le Future Log des mois qui suivent ``today``.

        Il reprend les entrées des Monthly Logs et les tâches et
        événements des Daily Logs. Aucune page n'est créée.

        Args:
            months: Le nombre de mois couverts (6 par défaut).
            today: La date de référence (aujourd'hui par défaut).

        Returns:
            Le Future Log construit.
        """
        if today is None:
            today = date.today()
        start_year, start_month = next_month(today.year, today.month)
        future = FutureLog(start_year, start_month, months)
        # Le Future Log ne garde que les entrées des mois couverts.
        for monthly in self.monthly_logs:
            for entry in monthly.entries:
                future.add(entry)
        for daily in self.daily_logs:
            for entry in daily.entries:
                if not isinstance(entry, Note):
                    future.add(entry)
        return future

    # Collections

    def create_collection(self, name: str) -> Collection:
        """Crée une nouvelle collection.

        Raises:
            EmptyNameError: Si le nom est vide.
            DuplicateCollectionError: Si une collection porte déjà ce nom.
        """
        collection = Collection(name)
        key = collection.name.lower()
        if key in self._collections:
            logger.error("Collection déjà existante : %s", name)
            raise DuplicateCollectionError(f"La collection {name} existe.")
        self._collections[key] = collection
        logger.info("Collection créée : %s", collection.name)
        return collection

    def collection(self, name: str) -> Collection:
        """Renvoie une collection à partir de son nom (sans la casse).

        Raises:
            CollectionNotFoundError: Si aucune collection ne porte ce nom.
        """
        key = name.strip().lower()
        if key not in self._collections:
            logger.error("Collection introuvable : %s", name)
            raise CollectionNotFoundError(f"Pas de collection {name}.")
        return self._collections[key]

    def add_collection_task(
        self,
        collection_name: str,
        name: str,
        description: str = "",
        signifier: Optional[Signifier] = None,
    ) -> Task:
        """Ajoute une tâche dans une collection et la renvoie."""
        task = Task(name, description, signifier=signifier)
        self._store(self.collection(collection_name), task)
        return task

    def add_collection_note(
        self, collection_name: str, name: str, description: str = ""
    ) -> Note:
        """Ajoute une note dans une collection et la renvoie."""
        note = Note(name, description)
        self._store(self.collection(collection_name), note)
        return note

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

    def search(
        self,
        text: str = "",
        entry_type: Optional[str] = None,
        status: Optional[TaskStatus] = None,
        signifier: Optional[Signifier] = None,
        start: Optional[date] = None,
        end: Optional[date] = None,
    ) -> list[Entry]:
        """Cherche des entrées dans tout le journal.

        Tous les critères sont facultatifs et se combinent.

        Args:
            text: Texte cherché dans le nom ou la description, sans
                tenir compte des majuscules.
            entry_type: ``"task"``, ``"event"`` ou ``"note"`` pour ne
                garder qu'un type d'entrée.
            status: Un état de tâche : seules les tâches dans cet état
                sont gardées.
            signifier: Un signifiant : seules les entrées qui le portent
                sont gardées.
            start: Première date de la période (incluse), comparée à la
                date du log de l'entrée.
            end: Dernière date de la période (incluse).

        Returns:
            Les entrées trouvées, page par page.
        """
        found = []
        for entry in self.entries:
            # On passe à l'entrée suivante (continue) dès qu'un critère
            # n'est pas respecté.
            in_name = text.lower() in entry.name.lower()
            in_description = text.lower() in entry.description.lower()
            if not in_name and not in_description:
                continue
            if entry_type == "task" and not isinstance(entry, Task):
                continue
            if entry_type == "event" and not isinstance(entry, Event):
                continue
            if entry_type == "note" and not isinstance(entry, Note):
                continue
            if status is not None:
                if not isinstance(entry, Task) or entry.status != status:
                    continue
            if signifier is not None and entry.signifier != signifier:
                continue
            if start is not None and entry.log_date < start:
                continue
            if end is not None and entry.log_date > end:
                continue
            found.append(entry)
        return found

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

    # Migration et planification

    def migrate_task(self, entry_id: str, target_day: date) -> Task:
        """Migre une tâche vers un autre jour et renvoie la copie.

        La tâche d'origine reste dans sa page avec le symbole « > ».
        """
        copy = self.get_task(entry_id).migrate(target_day)
        self._store(self.daily_log(target_day), copy)
        return copy

    def migrate_day(self, source_day: date, target_day: date) -> list[Task]:
        """Migre toutes les tâches à faire d'un jour vers un autre.

        Returns:
            Les nouvelles tâches (liste vide si rien à migrer).
        """
        copies = []
        if source_day in self._daily_logs:
            for task in self._daily_logs[source_day].pending_tasks:
                copies.append(self.migrate_task(task.id, target_day))
        return copies

    def migrate_month(self, year: int, month: int) -> list[Task]:
        """Migre les tâches à faire d'un mois vers le mois suivant.

        Returns:
            Les nouvelles tâches (liste vide si rien à migrer).
        """
        copies = []
        if (year, month) not in self._monthly_logs:
            return copies
        source = self._monthly_logs[(year, month)]
        target_year, target_month = next_month(year, month)
        target = self.monthly_log(target_year, target_month)
        for task in source.pending_tasks:
            copy = task.migrate(date(target_year, target_month, 1))
            self._store(target, copy)
            copies.append(copy)
        return copies

    def schedule_task(self, entry_id: str, target_date: date) -> Task:
        """Planifie une tâche dans un mois futur et renvoie la copie.

        La tâche d'origine reste dans sa page avec le symbole « < ».
        La copie est rangée dans le Monthly Log du mois visé.
        """
        copy = self.get_task(entry_id).schedule(target_date)
        target = self.monthly_log(target_date.year, target_date.month)
        self._store(target, copy)
        return copy

    # Conversion en dictionnaire (pour la sauvegarde JSON)

    def to_dict(self) -> dict:
        """Convertit tout le journal en dictionnaire compatible avec JSON."""
        daily_logs = []
        for log in self.daily_logs:
            daily_logs.append({
                "day": log.day.isoformat(),
                "entries": self._entries_to_dicts(log),
            })
        monthly_logs = []
        for log in self.monthly_logs:
            monthly_logs.append({
                "year": log.year,
                "month": log.month,
                "entries": self._entries_to_dicts(log),
            })
        collections = []
        for collection in self.collections:
            collections.append({
                "name": collection.name,
                "entries": self._entries_to_dicts(collection),
            })
        return {
            "daily_logs": daily_logs,
            "monthly_logs": monthly_logs,
            "collections": collections,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Journal":
        """Reconstruit un journal à partir d'un dictionnaire.

        Raises:
            KeyError: Si une information manque.
            ValueError: Si une valeur est invalide.
            DuplicateEntryError: Si deux entrées ont le même identifiant.
            DuplicateCollectionError: Si deux collections ont le même nom.
        """
        journal = cls()
        for item in data["daily_logs"]:
            log = journal.daily_log(date.fromisoformat(item["day"]))
            journal._load_entries(log, item["entries"])
        for item in data["monthly_logs"]:
            log = journal.monthly_log(item["year"], item["month"])
            journal._load_entries(log, item["entries"])
        for item in data["collections"]:
            log = journal.create_collection(item["name"])
            journal._load_entries(log, item["entries"])
        return journal

    # Méthodes internes

    def _store(self, log: Log, entry: Entry) -> None:
        """Range une entrée dans une page."""
        log.add(entry)
        logger.debug("%r ajoutée dans « %s »", entry, log.title)

    def _entries_to_dicts(self, log: Log) -> list[dict]:
        """Convertit les entrées d'une page en liste de dictionnaires."""
        result = []
        for entry in log.entries:
            result.append(entry.to_dict())
        return result

    def _load_entries(self, log: Log, items: list[dict]) -> None:
        """Reconstruit des entrées et les range dans une page.

        Raises:
            DuplicateEntryError: Si un identifiant existe déjà.
        """
        existing_ids = []
        for entry in self.entries:
            existing_ids.append(entry.id)
        for item in items:
            entry = entry_from_dict(item)
            if entry.id in existing_ids:
                logger.error("Identifiant en double : %s", entry.id)
                raise DuplicateEntryError(f"{entry.id} est en double.")
            existing_ids.append(entry.id)
            self._store(log, entry)
