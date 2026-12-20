"""
Branche : yves/nettoyage-dvc
Auteur  : Yves (mickePY)

Nettoyage, normalisation et croisement des trois sources validées
pour construire le jeu de données final prêt pour la détection d'anomalies.
"""

import logging
from pathlib import Path

import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

FICHIER_ANALYSES = Path("data/raw/analyses_hubeau_latest.parquet")
FICHIER_COMMUNES = Path("data/raw/communes_75.parquet")
FICHIER_SIGNALEMENTS = Path("data/interim/signalements_rgpd.parquet")
SORTIE_DATASET = Path("data/processed/dataset_qualite_eau_ia.parquet")


def construire_dataset() -> Path:
    logger.info("Chargement des données brutes et anonymisées...")
    df_analyses = pd.read_parquet(FICHIER_ANALYSES)
    df_communes = pd.read_parquet(FICHIER_COMMUNES)
    df_signalements = pd.read_parquet(FICHIER_SIGNALEMENTS)

    # Agrégation des signalements par commune pour éviter tout produit cartésien
    agg_signalements = (
        df_signalements.groupby("code_insee", as_index=False)
        .agg(
            nb_signalements=("texte_propre", "count"),
            nb_signalements_sante=("motif_declare", lambda s: (s == "santé").sum()),
            exemple_signalement_propre=("texte_propre", "first"),
        )
    )

    # Normalisation des clés de jointure INSEE
    df_analyses["code_commune"] = df_analyses["code_commune"].astype(str).str.strip()
    df_communes["code_insee"] = df_communes["code_insee"].astype(str).str.strip()
    agg_signalements["code_insee"] = agg_signalements["code_insee"].astype(str).str.strip()

    # Jointure 1 : Analyses + Référentiel Communes
    dataset = df_analyses.merge(
        df_communes[["code_insee", "population", "departement"]],
        left_on="code_commune",
        right_on="code_insee",
        how="left",
    )

    # Jointure 2 : Enrichissement avec les indicateurs de signalements usagers
    dataset = dataset.merge(agg_signalements, on="code_insee", how="left")
    dataset["nb_signalements"] = dataset["nb_signalements"].fillna(0).astype(int)
    dataset["nb_signalements_sante"] = dataset["nb_signalements_sante"].fillna(0).astype(int)

    colonnes_finales = [
        c
        for c in [
            "code_prelevement",
            "code_insee",
            "nom_commune",
            "departement",
            "population",
            "date_prelevement",
            "code_parametre",
            "libelle_parametre",
            "resultat_numerique",
            "libelle_unite",
            "limite_qualite_parametre",
            "conformite_limites_bact_prelevement",
            "conformite_limites_pc_prelevement",
            "nb_signalements",
            "nb_signalements_sante",
            "exemple_signalement_propre",
        ]
        if c in dataset.columns
    ]
    dataset = dataset[colonnes_finales].drop_duplicates()

    SORTIE_DATASET.parent.mkdir(parents=True, exist_ok=True)
    dataset.to_parquet(SORTIE_DATASET, index=False)
    logger.info("Dataset final écrit -> %s (%d lignes, %d colonnes)", SORTIE_DATASET, len(dataset), len(dataset.columns))
    return SORTIE_DATASET


if __name__ == "__main__":
    construire_dataset()
