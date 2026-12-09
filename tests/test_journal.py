"""Tests de la classe Journal (pages, collections, migration, sauvegarde)."""

import json
from datetime import date, time, timedelta

import pytest

from bujo.entries import Signifier, TaskStatus
from bujo.exceptions import (
    CollectionNotFoundError,
    DuplicateCollectionError,
    DuplicateEntryError,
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


def test_migrate_a_note_is_forbidden(journal: Journal) -> None:
    """Migrer une note est une transition interdite : rien ne change."""
    note = journal.add_note("Idée")
    with pytest.raises(InvalidTransitionError):
        journal.migrate_task(note.id, date.today() + timedelta(days=1))
    assert journal.entries == [note]


def test_complete_an_event_is_forbidden(journal: Journal) -> None:
    """Un événement n'a pas d'état : on ne peut pas le terminer."""
    event = journal.add_event("Cours", DAY)
    with pytest.raises(InvalidTransitionError):
        journal.complete_task(event.id)


def test_pages_are_sorted(journal: Journal) -> None:
    """Les pages : mois triés, puis jours triés, puis collections."""
    journal.create_collection("Voyages")
    journal.create_collection("Films")
    journal.add_task("Plus tard", day=NEXT_DAY)
    journal.add_task("Plus tôt", day=DAY)
    journal.add_monthly_task("Plus tard", year=2027, month=1)
    journal.add_monthly_task("Plus tôt", year=2026, month=12)
    titles = [page.title for page in journal.pages]
    assert titles == [
        "Monthly Log 12/2026",
        "Monthly Log 01/2027",
        "Daily Log du 14/11/2026",
        "Daily Log du 15/11/2026",
        "Collection : Films",
        "Collection : Voyages",
    ]


def test_pending_tasks(journal: Journal) -> None:
    """Seules les tâches à faire sont renvoyées."""
    task1 = journal.add_task("Tâche 1", day=NEXT_DAY)
    task2 = journal.add_task("Tâche 2", day=DAY)
    journal.complete_task(task1.id)
    assert journal.pending_tasks == [task2]


def test_search_text(journal: Journal) -> None:
    """Le texte est cherché dans le nom et la description, sans casse."""
    task = journal.add_task("Réviser Python", day=DAY)
    note = journal.add_note("Idée", "Un cours de PYTHON")
    journal.add_task("Faire un exercice", day=DAY)
    assert journal.search("python") == [task, note]
    assert journal.search("cuisine") == []
    assert len(journal.search()) == 3


def test_search_type_and_status(journal: Journal) -> None:
    """On peut filtrer par type d'entrée et par état de tâche."""
    done = journal.add_task("Courses", day=DAY)
    todo = journal.add_task("Réviser", day=DAY)
    event = journal.add_event("Cours", DAY)
    note = journal.add_note("Idée")
    journal.complete_task(done.id)
    assert journal.search(entry_type="task") == [done, todo]
    assert journal.search(entry_type="event") == [event]
    assert journal.search(entry_type="note") == [note]
    assert journal.search(status=TaskStatus.DONE) == [done]
    assert journal.search("cours", entry_type="event") == [event]


def test_search_signifier(journal: Journal) -> None:
    """On peut ne garder que les entrées qui portent un signifiant."""
    urgent = journal.add_task("Rapport", day=DAY, signifier=Signifier.PRIORITY)
    idea = journal.add_task("Appli", day=DAY, signifier=Signifier.IDEA)
    journal.add_task("Courses", day=DAY)
    assert journal.search(signifier=Signifier.PRIORITY) == [urgent]
    assert journal.search(signifier=Signifier.IDEA) == [idea]


def test_search_period(journal: Journal) -> None:
    """La période compare la date du log, bornes incluses."""
    first = journal.add_task("Lundi", day=date(2026, 11, 2))
    middle = journal.add_event("Mercredi", date(2026, 11, 4))
    last = journal.add_task("Vendredi", day=date(2026, 11, 6))
    assert journal.search(start=date(2026, 11, 4)) == [middle, last]
    assert journal.search(end=date(2026, 11, 4)) == [first, middle]
    assert journal.search(
        start=date(2026, 11, 3), end=date(2026, 11, 5)
    ) == [middle]
    assert journal.search(
        "vendredi", entry_type="task", start=date(2026, 11, 1)
    ) == [last]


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


# Collections


def test_create_and_find_collection(journal: Journal) -> None:
    """On retrouve une collection sans tenir compte des majuscules."""
    collection = journal.create_collection("Livres")
    assert journal.collections == [collection]
    assert journal.collection("LIVRES") is collection


def test_duplicate_collection_fails(journal: Journal) -> None:
    """Deux collections ne peuvent pas avoir le même nom."""
    journal.create_collection("Livres")
    with pytest.raises(DuplicateCollectionError):
        journal.create_collection("livres")


def test_unknown_collection_fails(journal: Journal) -> None:
    """Une collection inconnue lève CollectionNotFoundError."""
    with pytest.raises(CollectionNotFoundError):
        journal.add_collection_note("Films", "Dune")


def test_collection_entries(journal: Journal) -> None:
    """Notes et tâches de collection se gèrent comme les autres."""
    collection = journal.create_collection("Livres")
    note = journal.add_collection_note("Livres", "Dune", "Frank Herbert")
    task = journal.add_collection_task("Livres", "Acheter Fondation")
    assert collection.entries == [note, task]
    journal.complete_task(task.id)
    assert task.status == TaskStatus.DONE
    journal.delete_entry(note.id)
    assert collection.entries == [task]


# Migration et planification


def test_migrate_task(journal: Journal) -> None:
    """L'originale reste en place, une copie va dans le jour visé."""
    task = journal.add_task("Tâche", day=DAY)
    copy = journal.migrate_task(task.id, NEXT_DAY)
    assert task.status == TaskStatus.MIGRATED
    assert task in journal.daily_log(DAY).entries
    assert journal.daily_log(NEXT_DAY).entries == [copy]


def test_migrate_day(journal: Journal) -> None:
    """Seules les tâches à faire sont migrées."""
    done = journal.add_task("Tâche 1", day=DAY)
    todo = journal.add_task("Tâche 2", day=DAY)
    journal.complete_task(done.id)
    copies = journal.migrate_day(DAY, NEXT_DAY)
    assert todo.status == TaskStatus.MIGRATED
    assert len(copies) == 1
    assert journal.migrate_day(date(2026, 1, 1), NEXT_DAY) == []


def test_migrate_month(journal: Journal) -> None:
    """Décembre migre vers le Monthly Log de janvier suivant."""
    done = journal.add_monthly_task("Faite", year=2026, month=12)
    todo = journal.add_monthly_task("À faire", year=2026, month=12)
    journal.complete_task(done.id)
    copies = journal.migrate_month(2026, 12)
    assert todo.status == TaskStatus.MIGRATED
    assert journal.monthly_log(2027, 1).entries == copies
    assert copies[0].log_date == date(2027, 1, 1)
    assert journal.migrate_month(2026, 5) == []


def test_schedule_task(journal: Journal) -> None:
    """La copie planifiée va dans le Monthly Log du mois visé."""
    task = journal.add_task("Tâche", day=DAY)
    copy = journal.schedule_task(task.id, date(2026, 12, 5))
    assert task.status == TaskStatus.SCHEDULED
    assert copy in journal.monthly_log(2026, 12).entries


# Future Log


def test_future_log_default(journal: Journal) -> None:
    """Par défaut, le Future Log couvre les 6 mois qui suivent."""
    months = journal.future_log(today=TODAY).months_covered()
    assert months[0] == (2026, 12)
    assert months[-1] == (2027, 5)
    assert len(journal.future_log().months_covered()) == 6


def test_future_log_content(journal: Journal) -> None:
    """Le Future Log reprend les tâches et événements des mois couverts."""
    current = journal.add_monthly_task("Ce mois-ci", year=2026, month=11)
    monthly = journal.add_monthly_task("Vacances", year=2027, month=1)
    event = journal.add_event("Concert", date(2027, 1, 15), time(20, 0))
    task = journal.add_task("Billets", day=date(2026, 12, 3))
    future = journal.future_log(months=3, today=TODAY)
    assert future.entries_for(2026, 12) == [task]
    assert future.entries_for(2027, 1) == [monthly, event]
    assert current not in future.entries


def test_future_log_creates_no_page(journal: Journal) -> None:
    """Construire le Future Log ne crée aucune page dans le journal."""
    journal.future_log(today=TODAY)
    assert journal.pages == []


# Conversion en dictionnaire


def test_round_trip(full_journal: Journal) -> None:
    """Un journal reconstruit contient les mêmes pages et entrées."""
    data = full_journal.to_dict()
    assert json.loads(json.dumps(data)) == data
    restored = Journal.from_dict(data)
    assert len(restored.pages) == len(full_journal.pages)
    for entry in full_journal.entries:
        other = restored.get_entry(entry.id)
        assert other.name == entry.name
        assert other.symbol == entry.symbol


def test_duplicate_entry_ids_are_refused(full_journal: Journal) -> None:
    """Deux entrées avec le même identifiant sont refusées."""
    data = full_journal.to_dict()
    entries = data["daily_logs"][0]["entries"]
    entries.append(entries[0])
    with pytest.raises(DuplicateEntryError):
        Journal.from_dict(data)
