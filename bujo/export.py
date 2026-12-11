"""Export du journal au format Markdown : le journal, une page ou un mois."""

import logging

from bujo.entries import Entry, Event, Signifier, Task, TaskStatus
from bujo.exceptions import StorageError, ValidationError
from bujo.journal import Journal
from bujo.logs import Log

logger = logging.getLogger(__name__)


def format_entry_markdown(entry: Entry) -> str:
    """Met une entrée sur une ligne de liste Markdown."""
    # Une tâche affiche son état avec case vide, case cochée ou nom barré
    if (isinstance(entry, Task)):
        if (entry.status == TaskStatus.TODO):
            line = f"- [ ] {entry.name}"
        elif (entry.status == TaskStatus.DONE):
            line = f"- [x] {entry.name}"
        elif (entry.status == TaskStatus.CANCELLED):
            line = f"- ~~{entry.name}~~ (abandonnée)"
        elif (entry.status == TaskStatus.MIGRATED):
            line = f"- {entry.name} (migrée >)"
        else:
            line = f"- {entry.name} (planifiée <)"
    # Un événement avec une heure l'affiche avant son nom
    elif (isinstance(entry, Event) and entry.event_time is not None):
        hour = entry.event_time.strftime("%H:%M")
        line = f"- {entry.symbol} {hour} {entry.name}"
    else:
        line = f"- {entry.symbol} {entry.name}"

    # Le signifiant puis la description terminent la ligne
    if (entry.signifier == Signifier.PRIORITY):
        line += " *(priorité)*"
    elif (entry.signifier == Signifier.IDEA):
        line += " *(idée)*"
    if (entry.description):
        line += f" : {entry.description}"
    return line


def export_markdown(
        journal: Journal, title: str = "Mon Bullet Journal"
        ) -> str:
    """Exporte le journal : un titre, un index puis une section par page."""
    lines = [f"# {title}", "", "## Index", ""]
    pages = journal.pages
    if (len(pages) == 0):
        lines.append("*(journal vide)*")

    # L'index représente une ligne numérotée par page avec son nombre d'entrées
    number = 1
    for page in pages:
        count = len(page.entries)
        word = "entrées" if count > 1 else "entrée"
        lines.append(f"{number}. {page.title} ({count} {word})")
        number += 1

    for page in pages:
        lines.append("")
        lines.extend(_page_lines(page, "##"))
    return "\n".join(lines) + "\n"


def export_log_markdown(log: Log) -> str:
    """Exporte un log ou une collection."""
    return "\n".join(_page_lines(log, "#")) + "\n"


def export_month_markdown(journal: Journal, year: int, month: int) -> str:
    """Exporte un mois avec son Monthly Log puis ses Daily Logs.

    Raises:
        ValidationError: Si le mois n'est pas compris entre 1 et 12.
    """
    if (month < 1 or month > 12):
        logger.error("Mois invalide pour l'export : %s", month)
        raise ValidationError(f"Le mois {month} n'existe pas.")

    # On ne prend que les pages qui existent déjà
    pages = []
    for monthly in journal.monthly_logs:
        if (monthly.year == year and monthly.month == month):
            pages.append(monthly)
    for daily in journal.daily_logs:
        if (daily.day.year == year and daily.day.month == month):
            pages.append(daily)

    lines = [f"# Mois {month:02d}/{year}"]
    if (len(pages) == 0):
        lines.append("")
        lines.append("*(aucune page pour ce mois)*")
    for page in pages:
        lines.append("")
        lines.extend(_page_lines(page, "##"))
    return "\n".join(lines) + "\n"


def save_markdown(
    journal: Journal, path: str, title: str = "Mon Bullet Journal"
) -> None:
    """Exporte tout le journal dans un fichier Markdown.

    Raises:
        StorageError: Si le fichier ne peut pas être écrit.
    """
    write_markdown(export_markdown(journal, title), path)


def write_markdown(text: str, path: str) -> None:
    """Écrit un texte Markdown dans un fichier.

    Raises:
        StorageError: Si le fichier ne peut pas être écrit.
    """
    # Une erreur d'écriture devient une StorageError
    try:
        with open(path, "w", encoding="utf-8") as file:
            file.write(text)
    except OSError as error:
        logger.error("Export impossible dans %s : %s", path, error)
        raise StorageError(f"Impossible d'écrire {path}.") from error
    logger.info("Markdown exporté dans %s", path)


def _page_lines(page: Log, heading: str) -> list[str]:
    """Renvoie les lignes d'une page avec son titre puis ses entrées."""
    lines = [f"{heading} {page.title}", ""]
    if (len(page.entries) == 0):
        lines.append("*(page vide)*")
    for entry in page.entries:
        lines.append(format_entry_markdown(entry))
    return lines
