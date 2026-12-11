"""Tests de l'export du journal au format Markdown."""

from datetime import date, time
from pathlib import Path
import pytest
from bujo.entries import Event, Note, Signifier, Task
from bujo.exceptions import StorageError, ValidationError
from bujo.export import (
    export_log_markdown,
    export_markdown,
    export_month_markdown,
    format_entry_markdown,
    save_markdown,
    write_markdown,
)
from bujo.journal import Journal

DAY = date(2026, 11, 14)


def test_task_lines_depend_on_status() -> None:
    """Case vide, case cochée, nom barré ou état entre parenthèses."""
    todo = Task("A", "", DAY)
    done = Task("B", "", DAY)
    cancelled = Task("C", "", DAY)
    migrated = Task("D", "", DAY)
    scheduled = Task("E", "", DAY)
    done.complete()
    cancelled.cancel()
    migrated.migrate(date(2026, 11, 15))
    scheduled.schedule(date(2026, 12, 3))
    assert format_entry_markdown(todo) == "- [ ] A"
    assert format_entry_markdown(done) == "- [x] B"
    assert format_entry_markdown(cancelled) == "- ~~C~~ (abandonnée)"
    assert format_entry_markdown(migrated) == "- D (migrée >)"
    assert format_entry_markdown(scheduled) == "- E (planifiée <)"


def test_event_and_note_lines() -> None:
    """Un événement montre son heure, une note son symbole."""
    event = Event("Cours", "", DAY, time(10, 0))
    assert format_entry_markdown(event) == "- ○ 10:00 Cours"
    assert format_entry_markdown(Event("Fête", "", DAY)) == "- ○ Fête"
    assert format_entry_markdown(Note("Idée", "", DAY)) == "- – Idée"


def test_signifier_and_description() -> None:
    """Le signifiant puis la description terminent la ligne."""
    task = Task("Réviser", "Chapitre 3", DAY, Signifier.PRIORITY)
    assert format_entry_markdown(task) == (
        "- [ ] Réviser *(priorité)* : Chapitre 3"
    )
    idea = Note("Appli", "", DAY, Signifier.IDEA)
    assert format_entry_markdown(idea) == "- – Appli *(idée)*"


def test_export_markdown(journal: Journal) -> None:
    """L'export contient l'index puis une section par page."""
    journal.add_task("Réviser", day=DAY)
    journal.add_event("Cours", DAY, time(10, 0))
    journal.create_collection("Films")
    assert export_markdown(journal, "Mon journal").splitlines() == [
        "# Mon journal",
        "",
        "## Index",
        "",
        "1. Daily Log du 14/11/2026 (2 entrées)",
        "2. Collection : Films (0 entrée)",
        "",
        "## Daily Log du 14/11/2026",
        "",
        "- [ ] Réviser",
        "- ○ 10:00 Cours",
        "",
        "## Collection : Films",
        "",
        "*(page vide)*",
    ]


def test_export_empty_journal(journal: Journal) -> None:
    """Un journal vide l'indique."""
    assert "*(journal vide)*" in export_markdown(journal)


def test_save_markdown(tmp_path: Path, full_journal: Journal) -> None:
    """Le fichier contient exactement le texte exporté."""
    path = tmp_path / "journal.md"
    save_markdown(full_journal, str(path))
    assert path.read_text(encoding="utf-8") == export_markdown(full_journal)


def test_save_markdown_in_missing_folder_fails(
    tmp_path: Path, journal: Journal
) -> None:
    """Une erreur d'écriture devient une StorageError."""
    with pytest.raises(StorageError):
        save_markdown(journal, str(tmp_path / "absent" / "journal.md"))


def test_export_log_markdown(journal: Journal) -> None:
    """Une seule page avec son titre en titre principal, puis ses entrées."""
    journal.add_task("Réviser", day=DAY)
    journal.add_task("Courses", day=date(2026, 11, 15))
    assert export_log_markdown(journal.daily_log(DAY)).splitlines() == [
        "# Daily Log du 14/11/2026",
        "",
        "- [ ] Réviser",
    ]


def test_export_empty_log(journal: Journal) -> None:
    """Une page vide l'indique."""
    collection = journal.create_collection("Films")
    assert "*(page vide)*" in export_log_markdown(collection)


def test_export_month_markdown(full_journal: Journal) -> None:
    """Le mois contient son Monthly Log puis ses Daily Log."""
    lines = export_month_markdown(full_journal, 2026, 11).splitlines()
    assert lines[0] == "# Mois 11/2026"
    assert "## Daily Log du 14/11/2026" in lines
    assert "## Daily Log du 15/11/2026" in lines
    assert "## Collection : Livres" not in lines
    assert "## Monthly Log 12/2026" not in lines
    december = export_month_markdown(full_journal, 2026, 12).splitlines()
    assert december == [
        "# Mois 12/2026",
        "",
        "## Monthly Log 12/2026",
        "",
        "- [ ] Rendu",
        "- [ ] Rapport",
    ]


def test_export_month_without_pages(journal: Journal) -> None:
    """Un mois sans page l'indique."""
    text = export_month_markdown(journal, 2027, 3)
    assert "*(aucune page pour ce mois)*" in text
    assert journal.pages == []


def test_export_invalid_month_fails(journal: Journal) -> None:
    """Un mois en dehors de 1 à 12 enclenche une ValidationError."""
    with pytest.raises(ValidationError):
        export_month_markdown(journal, 2026, 13)
    with pytest.raises(ValidationError):
        export_month_markdown(journal, 2026, 0)


def test_write_markdown(tmp_path: Path, journal: Journal) -> None:
    """write_markdown enregistre l'export d'une page ou d'un mois."""
    journal.add_task("Réviser", day=DAY)
    path = tmp_path / "novembre.md"
    text = export_month_markdown(journal, 2026, 11)
    write_markdown(text, str(path))
    assert path.read_text(encoding="utf-8") == text
