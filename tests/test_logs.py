"""Tests des pages du journal (Daily, Monthly, Future Log, collections)."""

from datetime import date

import pytest

from bujo.entries import Note, Task
from bujo.exceptions import EmptyNameError, ValidationError
from bujo.logs import Collection, DailyLog, FutureLog, MonthlyLog, next_month

DAY = date(2026, 11, 14)


# Daily et Monthly Logs


def test_daily_log() -> None:
    """Un Daily Log a un jour, un titre et aucune entrée au départ."""
    log = DailyLog(DAY)
    assert log.day == DAY
    assert log.title == "Daily Log du 14/11/2026"
    assert log.entries == []


def test_add_and_remove_entry() -> None:
    """On ajoute puis on retire une entrée d'une page."""
    log = DailyLog(DAY)
    task = Task("Tâche", "", DAY)
    log.add(task)
    assert log.entries == [task]
    log.remove(task)
    assert log.entries == []


def test_entries_returns_a_copy() -> None:
    """Modifier la liste renvoyée ne modifie pas la page."""
    log = DailyLog(DAY)
    log.entries.append(Task("Tâche", "", DAY))
    assert log.entries == []


def test_monthly_log() -> None:
    """Un Monthly Log a une année, un mois et un titre."""
    log = MonthlyLog(2026, 11)
    assert log.year == 2026
    assert log.month == 11
    assert log.title == "Monthly Log 11/2026"


def test_tasks_and_pending_tasks() -> None:
    """Les tâches de la page, puis seulement celles qui sont à faire."""
    log = DailyLog(DAY)
    done = Task("Tâche 1", "", DAY)
    todo = Task("Tâche 2", "", DAY)
    log.add(done)
    log.add(todo)
    log.add(Note("Note", ""))
    done.complete()
    assert log.tasks == [done, todo]
    assert log.pending_tasks == [todo]


def test_next_month() -> None:
    """Le mois suivant de décembre est janvier de l'année suivante."""
    assert next_month(2026, 11) == (2026, 12)
    assert next_month(2026, 12) == (2027, 1)


# Collections


def test_collection() -> None:
    """Une collection a un nom, un titre et des entrées."""
    collection = Collection("Livres à lire")
    note = Note("Dune", "Frank Herbert")
    collection.add(note)
    assert collection.name == "Livres à lire"
    assert collection.title == "Collection : Livres à lire"
    assert collection.entries == [note]


def test_collection_with_empty_name_fails() -> None:
    """Une collection doit avoir un nom."""
    with pytest.raises(EmptyNameError):
        Collection("")


# Future Log


def test_future_log_months_and_title() -> None:
    """Le Future Log couvre le nombre de mois demandé."""
    log = FutureLog(2026, 12, 3)
    assert log.months_covered() == [(2026, 12), (2027, 1), (2027, 2)]
    assert log.title == "Future Log 12/2026 – 02/2027"


def test_future_log_needs_at_least_one_month() -> None:
    """Un Future Log doit couvrir au moins un mois."""
    with pytest.raises(ValidationError):
        FutureLog(2026, 12, 0)
