"""Démonstration complète de la bibliothèque bujo.

Lancer ``python demo.py`` depuis la racine du projet. Le script
affiche un journal dans le terminal, puis écrit :

- ``logs/debug.log`` et ``logs/errors.log`` (logs techniques) ;
- ``exemples/journal.json`` (sauvegarde, dossier créé si besoin) ;
- ``exemples/journal.md`` (export Markdown).
"""

import os
from datetime import date, time, timedelta

from bujo import (
    BujoError,
    Entry,
    Journal,
    Signifier,
    TaskStatus,
    load_journal,
    save_journal,
    setup_logging,
)
from bujo.display import (
    format_dated_entry,
    render_future_log,
    render_index,
    render_key,
    render_log,
    render_month,
)
from bujo.export import export_month_markdown, save_markdown
from bujo.logs import next_month

BOOKS = "Livres à lire"


def section(text: str) -> None:
    """Affiche un titre de section."""
    print()
    print(f"##### {text} #####")
    print()


def show_entries(entries: list[Entry]) -> None:
    """Affiche une entrée par ligne, précédée de sa date."""
    if len(entries) == 0:
        print("(aucun résultat)")
    for entry in entries:
        print(format_dated_entry(entry))


def first_day_of_next_month(day: date) -> date:
    """Renvoie le 1er du mois qui suit ``day``."""
    year, month = next_month(day.year, day.month)
    return date(year, month, 1)


def fill_journal(journal: Journal, today: date) -> None:
    """Remplit le journal avec des tâches, des événements et des notes."""
    in_one_month = first_day_of_next_month(today)
    in_two_months = first_day_of_next_month(in_one_month)
    journal.add_task(
        "Réviser Python", "Chapitre POO", signifier=Signifier.PRIORITY
    )
    journal.add_task("Faire les courses")
    journal.add_task("Appeler la banque")
    journal.add_task("Rendre le rapport")
    journal.add_task("Tâche notée en double")
    journal.add_event("Cours de Python", today, time(10, 0))
    journal.add_event("Réunion de projet", today, time(14, 30))
    idea = journal.add_note("Une version en ligne de commande")
    journal.set_signifier(idea.id, Signifier.IDEA)
    journal.add_monthly_task("Préparer le rendu du projet")
    journal.add_event("Concert", in_one_month.replace(day=10), time(20, 0))
    journal.add_event("Soutenance", in_two_months.replace(day=15))
    journal.create_collection(BOOKS)
    journal.add_collection_note(BOOKS, "Dune", "Frank Herbert")
    journal.add_collection_task(
        BOOKS, "Acheter Fondation", signifier=Signifier.PRIORITY
    )


def update_tasks(journal: Journal, today: date) -> None:
    """Fait vivre les tâches : terminer, abandonner, planifier, migrer."""
    # search renvoie une liste : on prend la première (et seule) entrée.
    shopping = journal.search("Faire les courses")[0]
    bank = journal.search("Appeler la banque")[0]
    report = journal.search("Rendre le rapport")[0]
    duplicate = journal.search("Tâche notée en double")[0]
    journal.complete_task(shopping.id)
    journal.cancel_task(bank.id)
    journal.delete_entry(duplicate.id)
    journal.schedule_task(report.id, first_day_of_next_month(today))
    # Fin de journée, puis fin de mois : les tâches à faire sont migrées.
    journal.migrate_day(today, today + timedelta(days=1))
    journal.migrate_month(today.year, today.month)


def show_pages(journal: Journal, today: date) -> None:
    """Affiche la clé, les pages, le Future Log et l'index."""
    section("Clé des symboles")
    print(render_key())
    section("Daily Log d'aujourd'hui")
    print(render_log(journal.daily_log(today)))
    section("Daily Log de demain (après migration)")
    print(render_log(journal.daily_log(today + timedelta(days=1))))
    section("Monthly Log du mois en cours (après migration)")
    print(render_month(journal.monthly_log(today.year, today.month)))
    section("Collection")
    print(render_log(journal.collection(BOOKS)))
    section("Future Log (3 mois)")
    print(render_future_log(journal.future_log(months=3, today=today)))
    section("Index")
    print(render_index(journal.pages))
    section("Tâches encore à faire")
    show_entries(journal.pending_tasks)


def show_searches(journal: Journal, today: date) -> None:
    """Montre les différents critères de recherche."""
    section("Recherche : « python »")
    show_entries(journal.search("python"))
    section("Recherche : tâches terminées")
    show_entries(journal.search(status=TaskStatus.DONE))
    section("Recherche : événements")
    show_entries(journal.search(entry_type="event"))
    section("Recherche : entrées prioritaires")
    show_entries(journal.search(signifier=Signifier.PRIORITY))
    section("Recherche : entrées des 7 prochains jours")
    show_entries(journal.search(start=today, end=today + timedelta(days=7)))


def save_and_export(journal: Journal, today: date) -> None:
    """Sauvegarde le journal en JSON, le recharge et l'exporte."""
    section("Sauvegarde JSON et export Markdown")
    os.makedirs("exemples", exist_ok=True)  # dossier non suivi par Git
    save_journal(journal, "exemples/journal.json")
    reloaded = load_journal("exemples/journal.json")
    print(
        f"{len(reloaded.entries)} entrées relues "
        f"sur {len(journal.entries)} sauvegardées."
    )
    save_markdown(journal, "exemples/journal.md", "Journal de démonstration")
    print("Fichiers écrits dans le dossier exemples/.")
    section("Export Markdown du mois en cours")
    print(export_month_markdown(journal, today.year, today.month), end="")


def show_errors(journal: Journal, today: date) -> None:
    """Provoque quatre erreurs volontaires, pour remplir errors.log."""
    section("Erreurs volontaires (voir logs/errors.log)")
    revise = journal.search("Réviser Python", status=TaskStatus.MIGRATED)[0]
    idea = journal.search(entry_type="note", signifier=Signifier.IDEA)[0]
    try:
        journal.complete_task(revise.id)  # déjà migrée : interdit
    except BujoError as error:
        print(f"Erreur attendue : {error}")
    try:
        journal.migrate_task(idea.id, today)  # une note : interdit
    except BujoError as error:
        print(f"Erreur attendue : {error}")
    try:
        journal.add_event("Fête", "demain")  # pas une vraie date
    except BujoError as error:
        print(f"Erreur attendue : {error}")
    try:
        load_journal("exemples/absent.json")  # fichier inexistant
    except BujoError as error:
        print(f"Erreur attendue : {error}")


def main() -> None:
    """Déroule un scénario complet d'utilisation du journal."""
    setup_logging("logs")
    journal = Journal()
    today = date.today()
    fill_journal(journal, today)
    update_tasks(journal, today)
    show_pages(journal, today)
    show_searches(journal, today)
    save_and_export(journal, today)
    show_errors(journal, today)


if __name__ == "__main__":
    main()
