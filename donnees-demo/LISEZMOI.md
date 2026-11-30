# ⚠️ Données de démonstration

Les fichiers GPX de ce dossier sont **fictifs**. Ils servent uniquement à essayer l'application.

- Ce sont des boucles approximatives (ellipses déformées) autour des lacs de Gérardmer,
  Longemer et Retournemer, générées par `scripts/generer_donnees_demo.py`.
- Ils **ne suivent pas les sentiers réels** : ne les utilisez pas pour préparer une randonnée.
- Un bruit GPS volontaire (±2 m en position, ±3 m en altitude) est ajouté pour montrer
  l'intérêt du lissage dans le calcul du dénivelé.

Pour les régénérer : `python3 scripts/generer_donnees_demo.py`
