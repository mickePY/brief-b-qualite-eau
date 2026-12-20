"""
Branche : yves/squelette-collecte
Auteur  : Yves (mickePY)

Collecte multi-sources pour le suivi de la qualité de l'eau potable (Paris - 75) :
1. Référentiel des communes via l'API Géo (code INSEE, population, département).
2. Résultats d'analyses physico-chimiques et bactériologiques via l'API Hub'Eau
   avec pagination, gestion des erreurs HTTP (retries + backoff) et extraction incrémentale (watermark).
3. Génération des signalements d'usagers synthétiques via le script du brief.
"""

import json
import logging
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

DOSSIER_RAW = Path("data/raw")
FICHIER_WATERMARK = DOSSIER_RAW / "watermark_hubeau.json"
DEPARTEMENT_CIBLE = "75"


def creer_session_robuste() -> requests.Session:
    """Configure une session HTTP avec relance automatique sur erreurs transitoires."""
    session = requests.Session()
    strategie_retry = Retry(
        total=4,
        backoff_factor=1.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        respect_retry_after_header=True,
    )
    adaptateur = HTTPAdapter(max_retries=strategie_retry)
    session.mount("https://", adaptateur)
    session.mount("http://", adaptateur)
    return session


def lire_watermark() -> str:
    """Lit la dernière date de prélèvement enregistrée dans le fichier d'état."""
    if FICHIER_WATERMARK.exists():
        contenu = json.loads(FICHIER_WATERMARK.read_text(encoding="utf-8"))
        return contenu.get("derniere_date_prelevement", "2025-01-01")
    return "2025-01-01"


def ecrire_watermark(nouvelle_date: str) -> None:
    """Met à jour le filigrane uniquement après la sauvegarde réussie du fichier Parquet."""
    FICHIER_WATERMARK.write_text(
        json.dumps(
            {
                "derniere_date_prelevement": nouvelle_date,
                "mis_a_jour_le": datetime.now(timezone.utc).isoformat(),
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def collecter_communes(session: requests.Session) -> Path:
    """Télécharge le référentiel des communes pour Paris (75)."""
    logger.info("Collecte du référentiel des communes via API Géo (département %s)...", DEPARTEMENT_CIBLE)
    url = f"https://geo.api.gouv.fr/departements/{DEPARTEMENT_CIBLE}/communes"
    params = {"fields": "nom,code,population,codeDepartement", "format": "json"}

    reponse = session.get(url, params=params, timeout=15)
    reponse.raise_for_status()

    df = pd.DataFrame(reponse.json())
    df = df.rename(columns={"code": "code_insee", "codeDepartement": "departement"})
    df["_source"] = "api_geo_gouv"
    df["_collecte_le"] = datetime.now(timezone.utc).isoformat()

    # Hub'Eau rattache les prélèvements parisiens au code commune global 75056
    if "75056" not in df["code_insee"].values:
        paris_global = pd.DataFrame([{
            "nom": "Paris",
            "code_insee": "75056",
            "population": int(df["population"].sum()),
            "departement": "75",
            "_source": "api_geo_gouv",
            "_collecte_le": datetime.now(timezone.utc).isoformat(),
        }])
        df = pd.concat([df, paris_global], ignore_index=True)

    chemin_parquet = DOSSIER_RAW / "communes_75.parquet"
    chemin_csv = DOSSIER_RAW / "communes_75.csv"
    df.to_parquet(chemin_parquet, index=False)
    df[["code_insee", "nom", "population", "departement"]].to_csv(chemin_csv, index=False)

    logger.info("Communes sauvegardées (%d lignes) -> %s", len(df), chemin_parquet)
    return chemin_csv


def collecter_analyses_hubeau(session: requests.Session) -> Path:
    """Récupère les analyses d'eau potable depuis Hub'Eau en mode incrémental."""
    date_min = lire_watermark()
    logger.info("Collecte des analyses Hub'Eau depuis le %s...", date_min)

    url = "https://hubeau.eaufrance.fr/api/v1/qualite_eau_potable/resultats_dis"
    params = {
        "code_departement": DEPARTEMENT_CIBLE,
        "date_min_prelevement": date_min,
        "size": 1000,
    }

    toutes_lignes = []
    page = 1
    while page <= 5:
        params["page"] = page
        reponse = session.get(url, params=params, timeout=20)
        reponse.raise_for_status()
        payload = reponse.json()

        lignes = payload.get("data", [])
        if not lignes:
            break

        toutes_lignes.extend(lignes)
        logger.info("Page %d récupérée (%d résultats)", page, len(lignes))
        if not payload.get("next"):
            break
        page += 1

    fichier_courant = DOSSIER_RAW / "analyses_hubeau_latest.parquet"
    if not toutes_lignes:
        logger.warning("Aucune nouvelle analyse trouvée depuis %s.", date_min)
        return fichier_courant

    df = pd.DataFrame(toutes_lignes)
    colonnes_utiles = [
        "code_prelevement",
        "code_commune",
        "nom_commune",
        "date_prelevement",
        "code_parametre",
        "libelle_parametre",
        "resultat_numerique",
        "libelle_unite",
        "limite_qualite_parametre",
        "conformite_limites_bact_prelevement",
        "conformite_limites_pc_prelevement",
    ]
    df = df[[c for c in colonnes_utiles if c in df.columns]].copy()

    horodatage = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    df["_source"] = "api_hubeau_resultats_dis"
    df["_collecte_le"] = datetime.now(timezone.utc).isoformat()

    # Écriture en zone brute (ajout seul + copie courante) AVANT mise à jour du watermark
    df.to_parquet(DOSSIER_RAW / f"analyses_hubeau_{horodatage}.parquet", index=False)
    df.to_parquet(fichier_courant, index=False)

    max_date = str(df["date_prelevement"].max())[:10]
    ecrire_watermark(max_date)
    logger.info("Analyses sauvegardées (%d lignes), watermark -> %s", len(df), max_date)
    return fichier_courant


def collecter_signalements(chemin_communes_csv: Path, graine: int = 42, nb_lignes: int = 1500) -> Path:
    """Exécute le script générateur de signalements synthétiques avec graine fixe."""
    script_prof = Path("generer_brief_B_signalements.py")
    chemin_sortie = DOSSIER_RAW / "signalements_usagers.csv"

    if not script_prof.exists():
        raise FileNotFoundError("Le fichier generer_brief_B_signalements.py est introuvable à la racine.")

    logger.info("Génération des signalements synthétiques (n=%d, graine=%d)...", nb_lignes, graine)
    subprocess.run(
        [
            sys.executable,
            str(script_prof),
            "--n", str(nb_lignes),
            "--graine", str(graine),
            "--communes", str(chemin_communes_csv),
            "--sortie", str(chemin_sortie),
        ],
        check=True,
    )
    logger.info("Signalements bruts écrits -> %s", chemin_sortie)
    return chemin_sortie


def main() -> None:
    DOSSIER_RAW.mkdir(parents=True, exist_ok=True)
    session = creer_session_robuste()
    chemin_communes_csv = collecter_communes(session)
    collecter_analyses_hubeau(session)
    collecter_signalements(chemin_communes_csv)
    logger.info("Collecte multi-sources terminée avec succès.")


if __name__ == "__main__":
    main()
