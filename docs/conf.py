"""Configuration de Sphinx pour la documentation de bujo."""

import os
import sys

# Permet à Sphinx d'importer le paquet bujo depuis la racine du projet.
sys.path.insert(0, os.path.abspath(".."))

project = "bujo"
author = "Ethan, Riyane, Antoine"
copyright = "2026, Ethan, Riyane, Antoine"
version = "1.0.0"
release = "1.0.0"

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]

language = "fr"
html_theme = "alabaster"
autodoc_member_order = "bysource"
