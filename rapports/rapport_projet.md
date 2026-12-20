# Rapport de Projet — Pipeline Data Engineering : Qualité de l'eau potable (Brief B)

**Binôme :** Yves (`mickePY`) & Soualiho (`yuricod`)  
**Module :** Data Engineering — Mastère 2 Data & IA (NEXA)

---

## 1. Contexte, compréhension et cadrage du projet

L'objectif est de construire un pipeline de données complet et reproductible permettant de préparer un jeu de données fiable pour la **détection d'anomalies sur la qualité de l'eau potable** à Paris (`75`). Le pipeline ne produit pas de modèle de Machine Learning, mais livre la table nettoyée, contrôlée et conforme au RGPD prête pour l'entraînement.

### Sources intégrées
1. **API Hub'Eau (`resultats_dis`)** : prélèvements officiels, paramètres mesurés, valeurs numériques et limites de qualité.
2. **API Géo (`geo.api.gouv.fr`)** : référentiel des communes (`code_insee`, population, département).
3. **Signalements d'usagers (`generer_brief_B_signalements.py`)** : remontées terrain synthétiques (graine fixe `42`) contenant des motifs déclarés et un champ de texte libre pouvant exposer des données personnelles.

### Répartition des rôles et workflow Git
Le dépôt est structuré autour de branches dédiées relues et mergées sans squash sur `main` par Yves (`mickePY`) :
* **Yves (`mickePY`)** :
  * `yves/squelette-collecte` : ossature du projet, collecte multi-sources (`src/collecte.py`), gestion des erreurs HTTP et filigrane incrémental.
  * `yves/nettoyage-dvc` : nettoyage, agrégation et fusion des sources (`src/dataset.py`), reproductibilité via `dvc.yaml`.
  * `yves/dag-airflow` : orchestration quotidienne via Apache Airflow (`dags/dag_qualite_eau.py`).
* **Soualiho (`yuricod`)** :
  * `soualiho/rgpd-signalements` : inventaire RGPD (`rapports/inventaire_rgpd.md`), pseudonymisation HMAC-SHA256, masquage `exact-match` + regex, k-anonymat ($k=3$) dans `src/rgpd.py` et 10 tests unitaires (`tests/test_rgpd.py`).
  * `soualiho/qualite-gx` : contrôles qualité Great Expectations 1.x, démonstration échec/succès et rapport (`src/qualite.py`).
  * `soualiho/registre-llm-ci` : registre des traitements RGPD (`rapports/registre_rgpd.md`) et intégration continue GitHub Actions (`.github/workflows/ci.yml`).

---

## 2. Déroulé technique du pipeline

1. **Collecte incrémentale (`src/collecte.py`)** : utilisation d'une session HTTP avec retries exponentiels (`429`, `5xx`), consolidation du code INSEE global `75056` de Paris pour la jointure Hub'Eau, et mise à jour du fichier `watermark_hubeau.json` **uniquement après** l'écriture disque des fichiers Parquet.
2. **Conformité RGPD (`src/rgpd.py`)** : suppression des colonnes `nom`, `prenom`, `telephone`, `email`, `adresse` ; hachage HMAC-SHA256 de `signalement_id` ; neutralisation des PII dans `texte` par correspondance exacte puis regex ; généralisation temporelle au mois et application du k-anonymat ($k=3$).
3. **Contrôles qualité bloquants (`src/qualite.py`)** : validation via Great Expectations 1.x incluant un test négatif démontrant le rejet immédiat d'une fuite de téléphone, suivi des suites de validation sur les trois jeux de données.
4. **Jointure et orchestration (`src/dataset.py`, `dvc.yaml`, `dags/dag_qualite_eau.py`)** : agrégation préalable des signalements par commune pour éviter tout produit cartésien, fusion avec les analyses et la population, puis automatisation via DVC et Airflow.

---

## 3. Avantages, limites et bilan critique

* **Avantages** : séparation claire des responsabilités via Git Flow, preuves automatisées de non-fuite PII (tests unitaires + Great Expectations), reprise sur panne garantie par l'ordre d'écriture du filigrane.
* **Limites** :
  * Hub'Eau rattache les analyses parisiennes au code global `75056`, limitant le croisement fin par arrondissement.
  * Les expressions régulières couvrent les formats standards et les noms connus de la ligne, mais un nom propre isolé sans civilité dans le texte libre peut nécessiter un modèle NER dédié.

---

## 4. Usage de l'IA générative, esprit critique et Tip appliqué

L'assistant IA a été utilisé pour accélérer la structuration du code, la rédaction des tests `pytest` et la configuration de Great Expectations 1.x. Chaque sortie a été relue et corrigée :
* **Correction d'API obsolètes** : remplacement de l'ancienne méthode `ge.from_pandas()` (GX 0.x) par l'architecture moderne GX 1.x (`gx.get_context(mode="ephemeral")`, `ValidationDefinition`).
* **Adaptation aux données réelles** : inspection du script `generer_brief_B_signalements.py` pour cibler les 4 motifs exacts injectés dans le texte libre (téléphone, adresse, `Je suis Prénom Nom`, `Mme Nom`) et aligner le code INSEE `75056` de Paris.

> **Tip IA appliqué au projet :**  
> *« Toujours coupler la génération de code de nettoyage par IA à un test négatif bloquant (scénario d'échec simulé dans Great Expectations) et à des tests unitaires automatisés dans la CI. »*
