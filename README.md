# Bank CSV Cleaner (Python · Automatisation · Contrôle de données)

Script Python d'automatisation conçu pour nettoyer, contrôler et synthétiser des fichiers CSV d'opérations bancaires.

## Fonctionnalités

- **Normalisation automatique** : formats de dates (`JJ/MM/AAAA` → ISO `AAAA-MM-JJ`), espaces superflus et montants avec virgules (`-42,80` → `-42.8`).
- **Détection de doublons** : élimination automatique des lignes identiques.
- **Contrôle d'anomalies** : signalement des dates manquantes, montants invalides et dépenses dépassant un seuil configurable.
- **Catégorisation par règles** : classement automatique (Alimentation, Transport, Abonnements, Revenus, Autre).
- **Exports prêts à l'emploi** : fichier CSV nettoyé (`output/operations_propres.csv`) et rapport structuré (`output/rapport_synthese.json`).

## Prérequis

Python 3.10+ (bibliothèque standard uniquement).

## Utilisation

```bash
# Traiter le fichier d'exemple fourni
python cleaner.py

# Personnaliser le fichier source et le seuil d'alerte
python cleaner.py --input data/operations_brutes.csv --seuil 300

# Lancer les tests unitaires
python -m unittest test_cleaner.py -v
```

## Structure du projet

```text
bank-csv-cleaner/
├── cleaner.py                  # Script principal (nettoyage, contrôle, exports)
├── test_cleaner.py             # Tests unitaires
├── data/
│   └── operations_brutes.csv   # Jeu de données d'exemple avec doublons et erreurs
├── requirements.txt
├── .gitignore
└── README.md
```
