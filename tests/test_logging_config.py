"""Tests de la configuration des fichiers de logs."""

import logging
from pathlib import Path
from typing import Iterator

import pytest

from bujo.logging_config import setup_logging


@pytest.fixture(autouse=True)
def close_log_files() -> Iterator[None]:
    """Ferme les fichiers de logs ouverts pendant chaque test."""
    yield  # le test s'exécute ici
    logger = logging.getLogger("bujo")
    for handler in logger.handlers.copy():
        if isinstance(handler, logging.FileHandler):
            logger.removeHandler(handler)
            handler.close()


def read(path: Path) -> str:
    """Renvoie le contenu d'un fichier texte."""
    return path.read_text(encoding="utf-8")


def test_creates_the_log_directory(tmp_path: Path) -> None:
    """Le dossier des logs est créé s'il n'existe pas."""
    setup_logging(str(tmp_path / "logs"))
    assert (tmp_path / "logs").is_dir()


def test_debug_file_receives_everything(tmp_path: Path) -> None:
    """Le fichier de debug reçoit tous les niveaux de messages."""
    logger = setup_logging(str(tmp_path))
    logger.debug("message de debug")
    logger.error("message d'erreur")
    content = read(tmp_path / "debug.log")
    assert "message de debug" in content
    assert "message d'erreur" in content


def test_error_file_receives_only_errors(tmp_path: Path) -> None:
    """Le fichier d'erreurs ne reçoit que ERROR et CRITICAL."""
    logger = setup_logging(str(tmp_path))
    logger.info("message d'information")
    logging.getLogger("bujo.entries").error("erreur dans entries")
    logger.critical("message critique")
    content = read(tmp_path / "errors.log")
    assert "message d'information" not in content
    assert "| ERROR    | bujo.entries | erreur dans entries" in content
    assert "message critique" in content


def test_no_duplicates_when_called_twice(tmp_path: Path) -> None:
    """Appeler setup_logging deux fois n'écrit pas en double."""
    setup_logging(str(tmp_path))
    logger = setup_logging(str(tmp_path))
    logger.error("une seule fois")
    assert read(tmp_path / "errors.log").count("une seule fois") == 1
