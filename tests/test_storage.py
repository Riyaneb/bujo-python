"""Tests de la sauvegarde et du chargement au format JSON."""

import json
from pathlib import Path

import pytest

from bujo.exceptions import StorageError
from bujo.journal import Journal
from bujo.storage import load_journal, save_journal


def test_save_and_load(tmp_path: Path, full_journal: Journal) -> None:
    """Un journal rechargé contient les mêmes entrées."""
    path = str(tmp_path / "journal.json")
    save_journal(full_journal, path)
    restored = load_journal(path)
    for entry in full_journal.entries:
        assert restored.get_entry(entry.id).name == entry.name
    assert len(restored.entries) == len(full_journal.entries)


def test_file_is_readable_json(tmp_path: Path, full_journal: Journal) -> None:
    """Le fichier est du JSON lisible, avec les accents conservés."""
    path = tmp_path / "journal.json"
    save_journal(full_journal, str(path))
    text = path.read_text(encoding="utf-8")
    assert "Réviser" in text
    assert "daily_logs" in json.loads(text)


def test_save_in_missing_folder_fails(tmp_path: Path) -> None:
    """Une erreur d'écriture devient une StorageError."""
    with pytest.raises(StorageError):
        save_journal(Journal(), str(tmp_path / "absent" / "journal.json"))


def test_load_missing_file_fails(tmp_path: Path) -> None:
    """Un fichier introuvable lève StorageError."""
    with pytest.raises(StorageError):
        load_journal(str(tmp_path / "absent.json"))


def test_load_invalid_content_fails(tmp_path: Path) -> None:
    """Un fichier invalide ou incohérent lève StorageError."""
    path = tmp_path / "journal.json"
    for content in ["{ pas du json", "[]", "{}", '{"daily_logs": 5}']:
        path.write_text(content, encoding="utf-8")
        with pytest.raises(StorageError):
            load_journal(str(path))


def test_load_invalid_entry_fails(
    tmp_path: Path, full_journal: Journal
) -> None:
    """Une entrée au nom vide lève StorageError."""
    data = full_journal.to_dict()
    data["daily_logs"][0]["entries"][0]["name"] = ""
    path = tmp_path / "journal.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(StorageError):
        load_journal(str(path))
