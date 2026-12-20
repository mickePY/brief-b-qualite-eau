# Pipeline Data Engineering — Qualité de l'eau potable (Brief B)

Pipeline de collecte, mise en conformité RGPD, contrôle qualité et préparation d'un jeu de données pour la détection d'anomalies sur la qualité de l'eau potable à Paris (`75`).

**Binôme :** Yves (`mickePY`) & Soualiho (`yuricod`)

## Structure du projet

```text
├── .github/workflows/ci.yml       # Intégration continue GitHub Actions (pytest)
├── dags/dag_qualite_eau.py        # DAG Airflow (yves/dag-airflow)
├── src/
│   ├── collecte.py                # Collecte multi-sources & watermark (yves/squelette-collecte)
│   ├── rgpd.py                    # Conformité RGPD & k-anonymat k=3 (soualiho/rgpd-signalements)
│   ├── qualite.py                 # Contrôles Great Expectations 1.x (soualiho/qualite-gx)
│   └── dataset.py                 # Nettoyage & jointure finale (yves/nettoyage-dvc)
├── tests/
│   └── test_rgpd.py               # 10 tests unitaires sur le module RGPD
├── rapports/
│   ├── inventaire_rgpd.md         # Classification RGPD colonne par colonne
│   ├── registre_rgpd.md           # Registre minimal des traitements
│   ├── rapport_qualite.md         # Généré automatiquement par Great Expectations
│   └── rapport_projet.md          # Rapport complet du projet
├── generer_brief_B_signalements.py
├── dvc.yaml
└── requirements.txt
```

## Installation et exécution

```bash
python -m venv .venv
# Windows PowerShell :
.\.venv\Scripts\Activate.ps1
# Linux / macOS :
source .venv/bin/activate

pip install -r requirements.txt
```

### Lancer les tests unitaires (10 tests)
```bash
pytest -v
```

### Exécuter le pipeline complet
```bash
python src/collecte.py
python src/rgpd.py
python src/qualite.py
python src/dataset.py
```
Ou via DVC :
```bash
dvc init
dvc repro
```
