"""Exceptions personnalisées de la bibliothèque bujo.

Toutes les erreurs du projet héritent de ``BujoError`` : un programme
qui utilise la bibliothèque peut donc toutes les intercepter avec un
seul ``except BujoError``.
"""


class BujoError(Exception):
    """Classe de base de toutes les erreurs de la bibliothèque."""


class EntryNotFoundError(BujoError):
    """Aucune entrée ne correspond à l'identifiant demandé."""


class DuplicateEntryError(BujoError):
    """Une entrée avec le même identifiant existe déjà."""


class ValidationError(BujoError):
    """Une valeur saisie est invalide."""


class EmptyNameError(ValidationError):
    """Le nom d'une entrée ou d'une collection est vide."""


class InvalidDateError(ValidationError):
    """La date ou l'heure fournie est invalide."""


class InvalidTransitionError(BujoError):
    """Le changement d'état demandé est interdit pour cette tâche."""


class CollectionNotFoundError(BujoError):
    """Aucune collection ne porte le nom demandé."""


class DuplicateCollectionError(BujoError):
    """Une collection porte déjà ce nom."""


class StorageError(BujoError):
    """La sauvegarde ou le chargement d'un fichier a échoué."""
