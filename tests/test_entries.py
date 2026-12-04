# Tests des entrées de base : Entry, Event et Note.

from datetime import date, time

import pytest

from bujo.entries import Entry, Event, Note
from bujo.exceptions import InvalidDateError

DAY = date(2026,11,14)


# Sans date, une entrée appartient au log du jour
def test_log_date_defaults_to_today() -> None:
    assert Note("Idée","").log_date == date.today()


# On ne peut pas créer une Entry directement car elle est abstraite.
def test_entry_is_abstract() -> None:
    with pytest.raises(TypeError):
        Entry("Courses", "")


# Un événement a une date et éventuellement une heure
def test_event() -> None:
    event = Event("Cours", "Salle B12", DAY, time(14, 0))
    assert event.event_date == DAY
    assert event.event_time == time(14, 0)
    assert Event("Fête","", DAY).event_time is None


# Un événement sans vraie date ou avec une heure invalide est refusé
def test_event_rejects_invalid_date_or_time() -> None:
    with pytest.raises(InvalidDateError):
        Event("Cours","", None)
    with pytest.raises(InvalidDateError):
        Event("Cours","", DAY, "14h")


# Un événement garde son ID, sa date et son heure après to_dict puis from_dict
def test_event_round_trip() -> None:
    event = Event("Cours", "Salle 4", DAY, time(10, 30))
    restored = Event.from_dict(event.to_dict())
    assert restored.id == event.id
    assert restored.event_date == DAY
    assert restored.event_time == time(10, 30)
    without_time = Event("Fête","", DAY)
    assert Event.from_dict(without_time.to_dict()).event_time is None