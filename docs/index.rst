Documentation de bujo
=====================

**bujo** est une bibliothèque Python pour tenir un Bullet Journal.

Niveau 1 :

- ajouter, terminer, abandonner, supprimer et lister des tâches ;
- cycle de vie : à faire, terminée, migrée, planifiée, abandonnée ;
- trois types d'entrées : tâches, événements et notes.

Niveau 2 :

- Daily Logs et Monthly Logs ;
- migration des tâches non terminées ;
- signifiants (priorité, idée) ;
- affichage avec les symboles du rapid logging.

Niveau 3 :

- Future Log (vue des mois à venir) ;
- collections thématiques et index ;
- sauvegarde et chargement en JSON ;
- export Markdown ;
- recherche par mot-clé, type, état, signifiant et période.

Exemple
-------

.. code-block:: python

   from datetime import date, timedelta

   from bujo import Journal, Signifier
   from bujo.display import render_log

   journal = Journal()
   journal.add_task("Réviser Python", "Chapitre POO",
                    signifier=Signifier.PRIORITY)
   journal.add_note("Idée", "Une appli de BuJo en ligne de commande")
   journal.migrate_day(date.today(), date.today() + timedelta(days=1))
   print(render_log(journal.daily_log()))

.. toctree::
   :maxdepth: 2
   :caption: Contenu

   api
