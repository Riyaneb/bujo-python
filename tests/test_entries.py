"""Tests des entrées : création, cycle de vie des tâches, sauvegarde."""

from datetime import date, datetime, time

import pytest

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
    EmptyNameError,
    InvalidDateError,
    InvalidTransitionError,
)

DAY = date(2026, 11, 14)
NEXT_DAY = date(2026, 11, 15)
NEXT_MONTH = date(2026, 12, 3)


def make_task() -> Task:
    """Crée une tâche à faire, datée du 14/11/2026."""
    return Task("Réviser", "Chapitre 3", DAY, Signifier.PRIORITY)


# Création et propriétés


def test_new_task_has_default_values() -> None:
    """Une tâche neuve est à faire, sans origine."""
    task = make_task()
    assert task.name == "Réviser"
    assert task.description == "Chapitre 3"
    assert task.log_date == DAY
    assert task.status == TaskStatus.TODO
    assert task.signifier == Signifier.PRIORITY
    assert task.migrated_from is None
    assert isinstance(task.created_at, datetime)


def test_log_date_defaults_to_today() -> None:
    """Sans date, une entrée appartient au log du jour."""
    assert Note("Idée", "").log_date == date.today()


def test_each_entry_has_a_unique_id() -> None:
    """Deux entrées de même nom ont des identifiants différents."""
    assert Task("Courses", "", DAY).id != Task("Courses", "", DAY).id


def test_name_is_stripped() -> None:
    """Les espaces autour du nom sont retirés."""
    assert Task("  Courses  ", "", DAY).name == "Courses"


def test_invalid_name_is_rejected() -> None:
    """Un nom vide (ou qui n'est pas un texte) est refusé."""
    for bad_name in ["", "   ", None]:
        with pytest.raises(EmptyNameError):
            Task(bad_name, "", DAY)


def test_signifier_can_change() -> None:
    """Le signifiant se modifie ou se retire (None)."""
    task = Task("Courses", "", DAY)
    task.signifier = Signifier.IDEA
    assert task.signifier == Signifier.IDEA
    task.signifier = None
    assert task.signifier is None


def test_invalid_log_date_is_rejected() -> None:
    """Seuls les objets date (sans heure) sont acceptés."""
    for bad_date in ["2026-11-14", datetime(2026, 11, 14)]:
        with pytest.raises(InvalidDateError):
            Task("Courses", "", bad_date)


def test_symbols_depend_on_entry_type() -> None:
    """Chaque type d'entrée a son propre symbole (polymorphisme)."""
    assert Task("Courses", "", DAY).symbol == "•"
    assert Event("Cours", "", DAY).symbol == "○"
    assert Note("Idée", "", DAY).symbol == "–"


def test_entry_is_abstract() -> None:
    """On ne peut pas créer une Entry directement."""
    with pytest.raises(TypeError):
        Entry("Courses", "")


def test_repr() -> None:
    """La représentation contient la classe et le nom de l'entrée."""
    assert repr(Task("Courses", "", DAY)) == "Task('Courses', 2026-11-14)"


def test_event() -> None:
    """Un événement a une date et éventuellement une heure."""
    event = Event("Cours", "Salle B12", DAY, time(14, 0))
    assert event.event_date == DAY
    assert event.event_time == time(14, 0)
    assert Event("Fête", "", DAY).event_time is None


def test_event_rejects_invalid_date_or_time() -> None:
    """Un événement sans vraie date ou avec une heure invalide est refusé."""
    with pytest.raises(InvalidDateError):
        Event("Cours", "", None)
    with pytest.raises(InvalidDateError):
        Event("Cours", "", DAY, "14h")


# Cycle de vie des tâches


def test_complete() -> None:
    """Terminer une tâche change son état et son symbole."""
    task = make_task()
    task.complete()
    assert task.status == TaskStatus.DONE
    assert task.symbol == "×"
    assert not task.is_pending()


def test_cancel() -> None:
    """Abandonner une tâche change son état, pas sa puce."""
    task = make_task()
    task.cancel()
    assert task.status == TaskStatus.CANCELLED
    assert task.symbol == "•"


def test_migrate_creates_a_linked_copy() -> None:
    """La migration marque l'originale et crée une copie à faire."""
    task = make_task()
    copy = task.migrate(NEXT_DAY)
    assert task.status == TaskStatus.MIGRATED
    assert task.symbol == ">"
    assert copy.status == TaskStatus.TODO
    assert copy.log_date == NEXT_DAY
    assert copy.id != task.id
    assert copy.migrated_from == task.id
    assert copy.name == task.name
    assert copy.signifier == task.signifier


def test_migrate_needs_a_later_day() -> None:
    """On ne peut migrer que vers un jour postérieur."""
    task = make_task()
    for target in [DAY, date(2026, 11, 1), "demain"]:
        with pytest.raises(InvalidDateError):
            task.migrate(target)
        assert task.status == TaskStatus.TODO


def test_schedule_to_a_future_month() -> None:
    """Planifier une tâche crée une copie dans le mois visé."""
    task = make_task()
    copy = task.schedule(NEXT_MONTH)
    assert task.status == TaskStatus.SCHEDULED
    assert task.symbol == "<"
    assert copy.log_date == NEXT_MONTH
    assert copy.migrated_from == task.id


def test_schedule_needs_a_later_month() -> None:
    """La planification doit viser un mois postérieur."""
    task = make_task()
    for target in [date(2026, 11, 30), date(2026, 10, 5), date(2025, 12, 1)]:
        with pytest.raises(InvalidDateError):
            task.schedule(target)
        assert task.status == TaskStatus.TODO


def test_done_task_cannot_change() -> None:
    """Une tâche terminée ne peut plus changer d'état."""
    task = make_task()
    task.complete()
    with pytest.raises(InvalidTransitionError):
        task.cancel()
    with pytest.raises(InvalidTransitionError):
        task.migrate(NEXT_DAY)
    with pytest.raises(InvalidTransitionError):
        task.schedule(NEXT_MONTH)
    assert task.status == TaskStatus.DONE


def test_migrated_task_cannot_be_completed() -> None:
    """Une tâche migrée ne peut plus être terminée."""
    task = make_task()
    task.migrate(NEXT_DAY)
    with pytest.raises(InvalidTransitionError):
        task.complete()
    assert task.status == TaskStatus.MIGRATED


# Conversion en dictionnaire


def test_task_round_trip() -> None:
    """Une tâche reconstruite garde son identifiant et son état."""
    task = make_task()
    copy = task.migrate(NEXT_DAY)
    restored = Task.from_dict(task.to_dict())
    assert restored.id == task.id
    assert restored.name == task.name
    assert restored.created_at == task.created_at
    assert restored.signifier == Signifier.PRIORITY
    assert restored.status == TaskStatus.MIGRATED
    assert Task.from_dict(copy.to_dict()).migrated_from == task.id


def test_event_round_trip() -> None:
    """Un événement garde sa date et son heure (ou son absence)."""
    event = Event("Cours", "Salle 4", DAY, time(10, 30))
    restored = Event.from_dict(event.to_dict())
    assert restored.id == event.id
    assert restored.event_date == DAY
    assert restored.event_time == time(10, 30)
    without_time = Event("Fête", "", DAY)
    assert Event.from_dict(without_time.to_dict()).event_time is None


def test_entry_from_dict_picks_the_right_class() -> None:
    """entry_from_dict choisit la classe d'après le type sauvegardé."""
    entries = [Task("T", "", DAY), Event("E", "", DAY), Note("N", "", DAY)]
    for entry in entries:
        restored = entry_from_dict(entry.to_dict())
        assert type(restored) is type(entry)
        assert restored.id == entry.id


def test_unknown_entry_type_fails() -> None:
    """Un type d'entrée inconnu est refusé."""
    data = Note("Note", "", DAY).to_dict()
    data["type"] = "dessin"
    with pytest.raises(ValueError):
        entry_from_dict(data)
