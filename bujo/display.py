"""Affichage du journal avec les symboles du rapid logging.

Ce module ne modifie jamais le journal : il transforme les entrées et
les pages en texte, prêt à être affiché dans un terminal.
"""

from datetime import date, timedelta

from bujo.entries import Entry, Event, Task, TaskStatus
from bujo.logs import FutureLog, Log, MonthlyLog, next_month

# Caractère Unicode qui barre le caractère placé juste avant lui.
STRIKE = "\u0336"

# Initiales des jours, du lundi (0) au dimanche (6).
WEEKDAY_INITIALS = ["L", "M", "M", "J", "V", "S", "D"]

MONTH_NAMES = [
    "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
    "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre",
]

# Clé des symboles : chaque ligne est (symbole, signification).
KEY = [
    ("•", "tâche à faire"),
    ("×", "tâche terminée"),
    (">", "tâche migrée"),
    ("<", "tâche planifiée"),
    ("•", "tâche abandonnée (nom barré)"),
    ("○", "événement"),
    ("–", "note"),
    ("*", "priorité"),
    ("!", "idée"),
]


def strike(text: str) -> str:
    """Barre un texte en ajoutant le caractère U+0336 après chaque lettre."""
    result = ""
    for char in text:
        result += char + STRIKE
    return result


def underline(title: str) -> list[str]:
    """Renvoie le titre suivi d'une ligne de « = » de même longueur."""
    return [title, "=" * len(title)]


def format_entry(entry: Entry) -> str:
    """Met une entrée en forme sur une seule ligne.

    La ligne contient le signifiant (ou un espace), le symbole, l'heure
    pour un événement, le nom, puis la description entre parenthèses.
    Le nom d'une tâche abandonnée est barré.

    Args:
        entry: L'entrée à afficher.

    Returns:
        La ligne de texte, par exemple « * • Réviser (Chapitre 3) ».
    """
    signifier = " "
    if entry.signifier is not None:
        signifier = entry.signifier.value
    name = entry.name
    if isinstance(entry, Task) and entry.status == TaskStatus.CANCELLED:
        name = strike(name)
    if isinstance(entry, Event) and entry.event_time is not None:
        name = entry.event_time.strftime("%H:%M") + " " + name
    line = f"{signifier} {entry.symbol} {name}"
    if entry.description:
        line += f" ({entry.description})"
    return line


def format_dated_entry(entry: Entry) -> str:
    """Met une entrée en forme, précédée de sa date (« JJ/MM »)."""
    return entry.log_date.strftime("%d/%m") + " " + format_entry(entry)


def render_log(log: Log) -> str:
    """Affiche une page du journal : son titre puis ses entrées."""
    lines = underline(log.title)
    if len(log.entries) == 0:
        lines.append("(page vide)")
    for entry in log.entries:
        lines.append(format_entry(entry))
    return "\n".join(lines)


def render_month(log: MonthlyLog) -> str:
    """Affiche un Monthly Log : le calendrier du mois puis ses tâches.

    Chaque jour du mois occupe une ligne avec l'initiale du jour de la
    semaine, comme sur papier.
    """
    lines = underline(log.title)
    # Le dernier jour du mois est la veille du 1er du mois suivant.
    following_year, following_month = next_month(log.year, log.month)
    last_day = date(following_year, following_month, 1) - timedelta(days=1)
    for day in range(1, last_day.day + 1):
        # weekday() renvoie 0 pour lundi, ..., 6 pour dimanche.
        weekday = date(log.year, log.month, day).weekday()
        lines.append(f"{day:2d} {WEEKDAY_INITIALS[weekday]}")
    lines.append("")
    lines.append("Tâches du mois")
    if len(log.entries) == 0:
        lines.append("(aucune tâche ce mois-ci)")
    for entry in log.entries:
        lines.append(format_entry(entry))
    return "\n".join(lines)


def render_future_log(log: FutureLog) -> str:
    """Affiche un Future Log, mois par mois."""
    lines = underline(log.title)
    for year, month in log.months_covered():
        lines.append("")
        lines.append(f"{MONTH_NAMES[month - 1]} {year}")
        entries = log.entries_for(year, month)
        if len(entries) == 0:
            lines.append("(rien de prévu)")
        for entry in entries:
            lines.append(format_dated_entry(entry))
    return "\n".join(lines)


def render_index(pages: list[Log]) -> str:
    """Affiche l'index du journal : une ligne numérotée par page."""
    lines = underline("Index")
    if len(pages) == 0:
        lines.append("(journal vide)")
    number = 1
    for page in pages:
        count = len(page.entries)
        if count > 1:
            lines.append(f"{number:3d}. {page.title} ({count} entrées)")
        else:
            lines.append(f"{number:3d}. {page.title} ({count} entrée)")
        number += 1
    return "\n".join(lines)


def render_key() -> str:
    """Affiche la clé des symboles utilisés dans le journal."""
    lines = underline("Clé des symboles")
    for symbol, meaning in KEY:
        lines.append(f"{symbol}  {meaning}")
    return "\n".join(lines)
