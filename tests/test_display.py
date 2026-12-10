"""Tests de l'affichage (module bujo.display)."""

from datetime import date, time

from bujo.display import (
    format_dated_entry,
    format_entry,
    render_future_log,
    render_index,
    render_key,
    render_log,
    render_month,
    strike,
)
from bujo.entries import Event, Note, Signifier, Task
from bujo.journal import Journal
from bujo.logs import DailyLog, MonthlyLog

DAY = date(2026, 11, 16)


def test_strike() -> None:
    """Chaque caractère est suivi du trait de barrage."""
    assert strike("ab") == "a\u0336b\u0336"
    assert strike("") == ""


def test_format_tasks() -> None:
    """Puce, croix, ou nom barré selon l'état de la tâche."""
    todo = Task("Réviser", "", DAY)
    done = Task("Courses", "", DAY)
    cancelled = Task("Banque", "", DAY)
    done.complete()
    cancelled.cancel()
    assert format_entry(todo) == "  • Réviser"
    assert format_entry(done) == "  × Courses"
    assert format_entry(cancelled) == f"  • {strike('Banque')}"


def test_format_signifier_and_description() -> None:
    """Le signifiant est en tête, la description entre parenthèses."""
    task = Task("Réviser", "Chapitre 3", DAY, Signifier.PRIORITY)
    assert format_entry(task) == "* • Réviser (Chapitre 3)"


def test_format_events_and_notes() -> None:
    """L'heure d'un événement est affichée, une note a un tiret."""
    assert format_entry(Event("Cours", "", DAY, time(10, 0))) == (
        "  ○ 10:00 Cours"
    )
    assert format_entry(Event("Fête", "", DAY)) == "  ○ Fête"
    assert format_entry(Note("Idée", "", DAY, Signifier.IDEA)) == "! – Idée"


def test_format_dated_entry() -> None:
    """L'entrée est précédée de sa date."""
    assert format_dated_entry(Task("Réviser", "", DAY)) == "16/11   • Réviser"


def test_render_log() -> None:
    """Une page affiche son titre souligné puis ses entrées."""
    log = DailyLog(DAY)
    assert render_log(log).splitlines()[2] == "(page vide)"
    log.add(Task("Réviser", "", DAY))
    assert render_log(log).splitlines() == [
        "Daily Log du 16/11/2026",
        "=======================",
        "  • Réviser",
    ]


def test_render_month() -> None:
    """Le calendrier de novembre 2026 commence un dimanche."""
    log = MonthlyLog(2026, 11)
    lines = render_month(log).splitlines()
    assert " 1 D" in lines  # le 1er novembre 2026 est un dimanche
    assert "30 L" in lines  # le 30 novembre 2026 est un lundi
    assert "(aucune tâche ce mois-ci)" in lines
    log.add(Task("Préparer le rendu", "", date(2026, 11, 1)))
    assert render_month(log).endswith("  • Préparer le rendu")


def test_render_future_log() -> None:
    """L'affichage du Future Log regroupe les entrées par mois."""
    journal = Journal()
    journal.add_event("Concert", date(2027, 1, 15), time(20, 0))
    future = journal.future_log(months=2, today=date(2026, 11, 30))
    assert render_future_log(future).splitlines() == [
        "Future Log 12/2026 – 01/2027",
        "============================",
        "",
        "Décembre 2026",
        "(rien de prévu)",
        "",
        "Janvier 2027",
        "15/01   ○ 20:00 Concert",
    ]


def test_render_index() -> None:
    """L'index numérote les pages et compte leurs entrées."""
    assert "(journal vide)" in render_index([])
    journal = Journal()
    journal.add_task("Réviser", day=date(2026, 11, 14))
    journal.create_collection("Films")
    journal.add_collection_note("Films", "Dune")
    journal.add_collection_note("Films", "Alien")
    assert render_index(journal.pages).splitlines() == [
        "Index",
        "=====",
        "  1. Daily Log du 14/11/2026 (1 entrée)",
        "  2. Collection : Films (2 entrées)",
    ]


def test_render_key() -> None:
    """La clé contient tous les symboles du journal."""
    text = render_key()
    for symbol in ["•", "×", ">", "<", "○", "–", "*", "!"]:
        assert symbol in text


def test_render_month_number_of_days() -> None:
    """Décembre a 31 jours et février 2028 (bissextile) en a 29."""
    december = render_month(MonthlyLog(2026, 12)).splitlines()
    assert "31 J" in december  # le 31 décembre 2026 est un jeudi
    february = render_month(MonthlyLog(2028, 2)).splitlines()
    assert "29 M" in february  # le 29 février 2028 est un mardi
    assert "30 M" not in february  # il n'y a pas de 30 février
