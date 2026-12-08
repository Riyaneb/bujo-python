"""Fixtures partagées par les tests."""

from datetime import date, time

import pytest

from bujo.entries import Signifier
from bujo.journal import Journal


@pytest.fixture
def journal() -> Journal:
    """Crée un journal vide pour chaque test."""
    return Journal()


@pytest.fixture
def full_journal() -> Journal:
    """Crée un journal qui contient tous les types de pages et d'entrées."""
    day = date(2026, 11, 14)
    next_day = date(2026, 11, 15)
    journal = Journal()
    review = journal.add_task(
        "Réviser", "Chapitre 3", day, Signifier.PRIORITY
    )
    shopping = journal.add_task("Courses", day=day)
    report = journal.add_task("Rapport", day=day)
    abandoned = journal.add_task("Inutile", day=day)
    journal.add_event("Cours", day, time(10, 0))
    journal.add_event("Fête", next_day)
    journal.add_monthly_task("Rendu", year=2026, month=12)
    journal.create_collection("Livres")
    journal.add_collection_note("Livres", "Dune", "Frank Herbert")
    journal.add_collection_task("Livres", "Acheter Fondation")
    journal.complete_task(shopping.id)
    journal.cancel_task(abandoned.id)
    journal.schedule_task(report.id, date(2026, 12, 10))
    journal.migrate_task(review.id, next_day)
    return journal
