# bujo : une bibliothèque Python de Bullet Journal

Projet du cours de Python (cycle ingénieur, 1re année).

`bujo` permet de tenir un Bullet Journal en Python : tâches,
événements et notes, rangés dans des Daily Logs, des Monthly Logs, un
Future Log et des collections, avec migration des tâches, sauvegarde
JSON, export Markdown et recherche.

## Équipe

- Ethan Gnassounou-Boulay
- Riyane Bouakaz
- Antoine Renaud

## Installation

Prérequis : Anaconda (ou Miniconda) et Git.

Cloner le dépôt (bouton vert « Code » sur GitHub), puis entrer dans le
dossier créé et installer l'environnement :

```bash
conda create -n bujo python=3.12 -y
conda activate bujo
pip install -r requirements.txt
```

## Utilisation

```python
from datetime import date, timedelta

from bujo import Journal, Signifier, load_journal, save_journal
from bujo.display import render_log
from bujo.export import export_month_markdown, save_markdown

journal = Journal()
journal.add_task("Réviser Python", "Chapitre POO", signifier=Signifier.PRIORITY)
journal.add_note("Idée", "Une appli de BuJo en ligne de commande")
journal.migrate_day(date.today(), date.today() + timedelta(days=1))
print(render_log(journal.daily_log()))

save_journal(journal, "journal.json")      # sauvegarde JSON
journal = load_journal("journal.json")     # rechargement
save_markdown(journal, "journal.md")       # export Markdown du journal
print(export_month_markdown(journal, 2026, 12))  # export d'un mois
print(journal.search("python"))            # recherche par mot-clé
print(journal.search(signifier=Signifier.PRIORITY,
                     start=date(2026, 12, 1)))  # par signifiant et période
```

Démonstration complète :

```bash
python demo.py
```

Le script affiche un journal dans le terminal et écrit :

- `logs/debug.log` : tous les messages techniques ;
- `logs/errors.log` : les erreurs seulement (niveaux ERROR et CRITICAL) ;
- `exemples/journal.json` et `exemples/journal.md` : une sauvegarde et un
  export d'exemple. Le dossier `exemples/` est créé par `demo.py` à
  chaque lancement ; il n'est pas suivi par Git.

## Fonctionnalités

Niveau 1 :

- ajouter, terminer, abandonner, supprimer et lister des tâches ;
- cycle de vie : à faire, terminée, migrée, planifiée, abandonnée ;
- trois types d'entrées : tâches, événements (date et heure), notes ;
- identifiant unique pour chaque entrée.

Niveau 2 :

- Daily Logs et Monthly Logs ;
- migration d'un jour vers un autre et d'un mois vers le suivant ;
- signifiants (priorité, idée) ;
- affichage avec les symboles du rapid logging ;
- fichiers de logs techniques (`debug.log` et `errors.log`).

Niveau 3 :

- Future Log (vue des mois à venir) ;
- collections thématiques et index ;
- sauvegarde et chargement en JSON (sans `pickle`) ;
- export Markdown du journal entier, d'une page ou d'un mois ;
- recherche par mot-clé, type d'entrée, état de la tâche, signifiant et
  période.

## Tests et qualité

```bash
pytest --cov=bujo --cov-report=term-missing   # tests et couverture
flake8 .                                      # respect de PEP 8
pydocstyle .                                  # présence des docstrings
```

Les 97 tests sont regroupés par module (un fichier par
module) et la couverture est de 100 %. Ces vérifications sont aussi
lancées automatiquement par GitHub Actions à chaque push
(`.github/workflows/ci.yml`), ainsi que la construction de la
documentation.

## Documentation

```bash
sphinx-build -b html docs docs/_build/html
```

Ouvrir ensuite `docs/_build/html/index.html` dans un navigateur. La
conception (diagrammes de classes et d'états, choix techniques) est
décrite plus bas, dans la section « Conception ».

## Structure du projet

```text
./
├── bujo/                  # code de la bibliothèque
│   ├── __init__.py        # API publique du paquet
│   ├── exceptions.py      # exceptions personnalisées
│   ├── entries.py         # états, signifiants, validation, Entry, Task, Event, Note
│   ├── logs.py            # Log, DailyLog, MonthlyLog, Collection, FutureLog
│   ├── journal.py         # Journal (point d'entrée, recherche)
│   ├── display.py         # affichage avec les symboles
│   ├── storage.py         # sauvegarde et chargement JSON
│   ├── export.py          # export Markdown
│   └── logging_config.py  # fichiers de logs techniques
├── tests/                 # tests unitaires (pytest)
├── docs/                  # documentation Sphinx
├── logs/                  # fichiers de logs produits par la démo
├── demo.py                # script de démonstration
└── requirements.txt       # dépendances
```

## Conception

### Les entrées

Il y a trois types d'entrées : les tâches, les événements et les notes. Elles héritent toutes de la classe abstraite `Entry`, qui contient ce qu'elles ont en commun : l'identifiant, le nom, la description, la date de création, la date du log et le signifiant.

```
Entry (classe abstraite)
├── Task   : avec un état (à faire, terminée, migrée, planifiée, abandonnée)
├── Event  : avec une date et une heure facultative
└── Note
```

### Les pages et le journal

Les pages héritent de la classe abstraite `Log`.

```
Log (classe abstraite)
├── DailyLog    : les entrées d'un jour
├── MonthlyLog  : les tâches d'un mois
├── Collection  : une page à thème (livres, courses, etc...)
└── FutureLog   : les mois à venir
```

La classe `Journal` crée les pages et y range les entrées. Le Future Log n'est pas stocké, il est recalculé à chaque fois qu'on le demande.

### Cycle de vie d'une tâche

Une tâche commence avec l'état "à faire". Depuis cet état, on peut la terminer, l'abandonner, la migrer ou la planifier. Une fois sortie de l'état "à faire", elle ne peut plus changer, sinon on a une `InvalidTransitionError`.

```
À faire -> Terminée     (complete)
        -> Abandonnée   (cancel)
        -> Migrée       (migrate)
        -> Planifiée    (schedule)
```

### Les exceptions

Toutes nos exceptions héritent de `BujoError`, ce qui permet de toutes les attraper avec un seul `except`.

### Choix de conception

- Chaque entrée a un identifiant unique `uuid4`, car deux tâches peuvent avoir le même nom.
- Les attributs sont privés et l'état d'une tâche ne change qu'avec ses méthodes.
- Quand on migre une tâche, l'originale reste marquée `>` et une copie "à faire" est créée à la nouvelle date.
- La sauvegarde se fait en JSON pour plus de sécurité.
- Les messages techniques passent par `logging`, dans `debug.log` et `errors.log`.

## Organisation du travail

Chaque fonctionnalité a été développée sur sa propre branche, puis fusionnée dans `main` avec une Pull Request relue par un autre membre du groupe. Les tags `v0.1.0`, `v0.2.0` et `v1.0.0` marquent les versions stables.
