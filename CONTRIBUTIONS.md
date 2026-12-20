# Contributions au projet — Brief B (Qualité de l'eau potable)

## Répartition des rôles et branches Git

### Yves (`mickePY`) — Propriétaire du dépôt, ossature du pipeline, relecture et merge sans squash
* **`yves/squelette-collecte`** :
  * `src/collecte.py` : collecte API Hub'Eau (pagination, retries exponentiels, extraction incrémentale via `watermark_hubeau.json`), référentiel API Géo (`75056`) et exécution de `generer_brief_B_signalements.py`.
* **`yves/nettoyage-dvc`** :
  * `src/dataset.py` : agrégation des signalements par commune, normalisation des clés INSEE et construction de `data/processed/dataset_qualite_eau_ia.parquet`.
  * `dvc.yaml` : définition des stages DVC reproductibles.
* **`yves/dag-airflow`** :
  * `dags/dag_qualite_eau.py` : orchestration quotidienne (`pipeline_qualite_eau_paris`).

### Soualiho (`yuricod`) — Conformité RGPD, qualité Great Expectations et CI
* **`soualiho/rgpd-signalements`** :
  * `src/rgpd.py` : suppression des colonnes identifiantes, pseudonymisation HMAC-SHA256 avec sel secret, masquage `exact-match` + regex du texte libre, généralisation au mois et k-anonymat ($k=3$).
  * `rapports/inventaire_rgpd.md` : inventaire détaillé des colonnes et justifications RGPD.
  * `tests/test_rgpd.py` : 10 tests unitaires couvrant l'ensemble des transformations RGPD.
* **`soualiho/qualite-gx`** :
  * `src/qualite.py` : suites de validation Great Expectations 1.x, démonstration d'échec/succès et génération automatique de `rapports/rapport_qualite.md`.
* **`soualiho/registre-llm-ci`** :
  * `rapports/registre_rgpd.md` : registre minimal des traitements RGPD.
  * `.github/workflows/ci.yml` : workflow GitHub Actions exécutant automatiquement `pytest`.
