"""Tests de la classe Journal (pages, collections, migration, sauvegarde)."""

from datetime import date, time, timedelta

import pytest

from bujo.entries import Signifier, TaskStatus
from bujo.exceptions import (
    EntryNotFoundError,
    InvalidTransitionError,
)
from bujo.journal import Journal

DAY = date(2026, 11, 14)
NEXT_DAY = date(2026, 11, 15)
TODAY = date(2026, 11, 30)


# Ajout d'entrées


def test_add_task(journal: Journal) -> None:
    """La tâche va dans le Daily Log du jour (aujourd'hui par défaut)."""
    today_task = journal.add_task("Tâche", "Desc")
    task = journal.add_task("Autre", day=DAY, signifier=Signifier.PRIORITY)
    assert today_task in journal.daily_log().entries
    assert task in journal.daily_log(DAY).entries
    assert task.signifier == Signifier.PRIORITY


def test_add_monthly_task(journal: Journal) -> None:
    """La tâche va dans le Monthly Log, datée du 1er du mois."""
    task = journal.add_monthly_task("Tâche", year=2026, month=12)
    assert task.log_date == date(2026, 12, 1)
    assert task in journal.monthly_log(2026, 12).entries
    assert journal.monthly_log().month == date.today().month


def test_add_event_and_note(journal: Journal) -> None:
    """L'événement va dans son jour, la note dans celui d'aujourd'hui."""
    event = journal.add_event("Réunion", DAY)
    note = journal.add_note("Idée", "C'est intéressant")
    assert event in journal.daily_log(DAY).entries
    assert note in journal.daily_log().entries


# Consultation


def test_get_entry_and_task(journal: Journal) -> None:
    """On retrouve une entrée ou une tâche grâce à son identifiant."""
    task = journal.add_task("Tâche", day=DAY)
    assert journal.get_entry(task.id) is task
    assert journal.get_task(task.id) is task


def test_get_unknown_entry_fails(journal: Journal) -> None:
    """Un identifiant inconnu lève EntryNotFoundError."""
    with pytest.raises(EntryNotFoundError):
        journal.get_entry("identifiant-inconnu")
    with pytest.raises(EntryNotFoundError):
        journal.delete_entry("identifiant-inconnu")


def test_complete_an_event_is_forbidden(journal: Journal) -> None:
    """Un événement n'a pas d'état : on ne peut pas le terminer."""
    event = journal.add_event("Cours", DAY)
    with pytest.raises(InvalidTransitionError):
        journal.complete_task(event.id)


def test_pending_tasks(journal: Journal) -> None:
    """Seules les tâches à faire sont renvoyées."""
    task1 = journal.add_task("Tâche 1", day=NEXT_DAY)
    task2 = journal.add_task("Tâche 2", day=DAY)
    journal.complete_task(task1.id)
    assert journal.pending_tasks == [task2]


# Modification


def test_complete_and_cancel_task(journal: Journal) -> None:
    """Terminer ou abandonner une tâche change son état."""
    done = journal.add_task("Tâche 1", day=DAY)
    cancelled = journal.add_task("Tâche 2", day=DAY)
    journal.complete_task(done.id)
    journal.cancel_task(cancelled.id)
    assert done.status == TaskStatus.DONE
    assert cancelled.status == TaskStatus.CANCELLED


def test_delete_entry(journal: Journal) -> None:
    """Une entrée supprimée disparaît du journal et de sa page."""
    task = journal.add_task("Tâche", day=DAY)
    journal.delete_entry(task.id)
    assert journal.daily_log(DAY).entries == []
    with pytest.raises(EntryNotFoundError):
        journal.get_entry(task.id)


def test_set_signifier(journal: Journal) -> None:
    """On peut ajouter un signifiant à une entrée existante."""
    task = journal.add_task("Tâche", day=DAY)
    journal.set_signifier(task.id, Signifier.IDEA)
    assert task.signifier == Signifier.IDEA
