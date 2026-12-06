"""Pages du journal : Daily Logs, Monthly Logs, Future Log et collections.

Toutes les pages héritent de la classe abstraite ``Log``, qui gère la
liste des entrées. Chaque page définit son propre titre
(polymorphisme).
"""

from abc import ABC, abstractmethod
from datetime import date

from bujo.entries import Entry, Task, validate_name
from bujo.exceptions import ValidationError


def next_month(year: int, month: int) -> tuple[int, int]:
    """Renvoie le mois qui suit, sous la forme (année, mois).

    Par exemple, le mois qui suit décembre 2026 est janvier 2027.
    """
    if month == 12:
        return year + 1, 1
    return year, month + 1


class Log(ABC):
    """Classe abstraite commune à toutes les pages du journal."""

    def __init__(self) -> None:
        """Crée une page vide."""
        self._entries: list[Entry] = []

    def add(self, entry: Entry) -> None:
        """Ajoute une entrée à la page."""
        self._entries.append(entry)

    def remove(self, entry: Entry) -> None:
        """Retire une entrée de la page."""
        self._entries.remove(entry)

    @property
    def entries(self) -> list[Entry]:
        """Copie de la liste des entrées de la page."""
        return self._entries.copy()

    @property
    def tasks(self) -> list[Task]:
        """Les tâches de la page."""
        tasks = []
        for entry in self._entries:
            if isinstance(entry, Task):
                tasks.append(entry)
        return tasks

    @property
    def pending_tasks(self) -> list[Task]:
        """Les tâches encore à faire."""
        pending = []
        for task in self.tasks:
            if task.is_pending():
                pending.append(task)
        return pending

    @property
    @abstractmethod
    def title(self) -> str:
        """Titre de la page."""


class DailyLog(Log):
    """Daily Log : la page d'un jour."""

    def __init__(self, day: date) -> None:
        """Crée le Daily Log d'un jour."""
        super().__init__()
        self.day = day

    @property
    def title(self) -> str:
        """Titre de la forme « Daily Log du JJ/MM/AAAA »."""
        return f"Daily Log du {self.day.strftime('%d/%m/%Y')}"


class MonthlyLog(Log):
    """Monthly Log : la page d'un mois."""

    def __init__(self, year: int, month: int) -> None:
        """Crée le Monthly Log d'un mois."""
        super().__init__()
        self.year = year
        self.month = month

    @property
    def title(self) -> str:
        """Titre de la forme « Monthly Log MM/AAAA »."""
        return f"Monthly Log {self.month:02d}/{self.year}"


class Collection(Log):
    """Collection : une page thématique, sans date (« Livres à lire »)."""

    def __init__(self, name: str) -> None:
        """Crée une collection vide.

        Raises:
            EmptyNameError: Si le nom est vide.
        """
        super().__init__()
        self._name = validate_name(name)

    @property
    def name(self) -> str:
        """Nom de la collection."""
        return self._name

    @property
    def title(self) -> str:
        """Titre de la forme « Collection : nom »."""
        return f"Collection : {self._name}"


class FutureLog(Log):
    """Future Log : vue d'ensemble des mois à venir.

    Il ne stocke rien lui-même : le journal le remplit à la demande
    avec les entrées des mois concernés.
    """

    def __init__(
        self, start_year: int, start_month: int, months: int
    ) -> None:
        """Crée un Future Log vide.

        Args:
            start_year: L'année du premier mois couvert.
            start_month: Le premier mois couvert (de 1 à 12).
            months: Le nombre de mois couverts (au moins 1).

        Raises:
            ValidationError: Si le nombre de mois est inférieur à 1.
        """
        super().__init__()
        if months < 1:
            raise ValidationError("Le Future Log doit couvrir un mois.")
        self.start_year = start_year
        self.start_month = start_month
        self.months = months

    def months_covered(self) -> list[tuple[int, int]]:
        """Renvoie les mois couverts, sous la forme (année, mois)."""
        year = self.start_year
        month = self.start_month
        result = []
        for _ in range(self.months):
            result.append((year, month))
            year, month = next_month(year, month)
        return result

    def add(self, entry: Entry) -> None:
        """Ajoute l'entrée seulement si elle tombe dans un mois couvert.

        Cette méthode redéfinit ``Log.add`` (redéfinition de méthode).
        """
        entry_month = (entry.log_date.year, entry.log_date.month)
        if entry_month in self.months_covered():
            super().add(entry)

    def entries_for(self, year: int, month: int) -> list[Entry]:
        """Renvoie les entrées d'un mois donné."""
        found = []
        for entry in self._entries:
            if entry.log_date.year == year and entry.log_date.month == month:
                found.append(entry)
        return found

    @property
    def title(self) -> str:
        """Titre avec le premier et le dernier mois couverts."""
        last_year, last_month = self.months_covered()[-1]
        return (
            f"Future Log {self.start_month:02d}/{self.start_year}"
            f" – {last_month:02d}/{last_year}"
        )
