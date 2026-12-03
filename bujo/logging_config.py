"""Configuration des fichiers de logs techniques.

Les modules de bujo écrivent leurs messages avec ``logging``. La
fonction ``setup_logging`` les envoie dans deux fichiers :
``debug.log`` (tous les messages) et ``errors.log`` (les erreurs).
"""

import logging
import os

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"


def setup_logging(log_dir: str = "logs") -> logging.Logger:
    """Envoie les messages du paquet bujo dans deux fichiers.

    ``debug.log`` reçoit tous les messages (DEBUG et plus) et
    ``errors.log`` seulement les erreurs (ERROR et CRITICAL).

    Args:
        log_dir: Dossier des fichiers de logs, créé s'il n'existe pas.

    Returns:
        Le logger du paquet ``bujo``.
    """
    os.makedirs(log_dir, exist_ok=True)
    logger = logging.getLogger("bujo")
    logger.setLevel(logging.DEBUG)

    # Si la fonction est appelée deux fois, on retire les anciens
    # fichiers pour ne pas écrire chaque message en double.
    for handler in logger.handlers.copy():
        if isinstance(handler, logging.FileHandler):
            logger.removeHandler(handler)
            handler.close()

    formatter = logging.Formatter(LOG_FORMAT)

    debug_file = os.path.join(log_dir, "debug.log")
    debug_handler = logging.FileHandler(debug_file, encoding="utf-8")
    debug_handler.setLevel(logging.DEBUG)
    debug_handler.setFormatter(formatter)
    logger.addHandler(debug_handler)

    error_file = os.path.join(log_dir, "errors.log")
    error_handler = logging.FileHandler(error_file, encoding="utf-8")
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)
    logger.addHandler(error_handler)
    return logger
