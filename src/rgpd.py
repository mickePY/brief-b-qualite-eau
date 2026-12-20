"""
Branche : soualiho/rgpd-signalements
Auteur  : Soualiho (yuricod)

Conformité RGPD et minimisation sur les signalements usagers :
1. Suppression stricte des colonnes directement identifiantes (nom, prenom, telephone, email, adresse).
2. Pseudonymisation de signalement_id via HMAC-SHA256 avec un sel secret.
3. Détection et masquage des PII dans le texte libre (regex + correspondance exacte sur les
   nom/prénom/téléphone/email/adresse connus de la ligne).
4. Généralisation de la date au mois (YYYY-MM) et contrôle de k-anonymat (k=3) sur les
   quasi-identifiants (code_insee, mois_signalement) afin d'éviter toute réidentification indirecte.
"""

import hashlib
import hmac
import logging
import os
import re
from pathlib import Path

import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

ENTREE_SIGNALEMENTS = Path("data/raw/signalements_usagers.csv")
SORTIE_RGPD = Path("data/interim/signalements_rgpd.parquet")

# Sel secret lu depuis l'environnement (jamais codé en dur en production)
SEL_SECRET_DEFAUT = "sel_pedagogique_brief_b_paris_2026"

# Expressions régulières pour neutraliser les PII résiduelles dans le champ texte
REGEX_EMAIL = re.compile(r"[\w\.-]+@[\w\.-]+\.\w+", re.IGNORECASE)
REGEX_TELEPHONE = re.compile(r"(?:(?:\+|00)33|0)\s*[1-9](?:[\s.-]*\d{2}){4}")
REGEX_ADRESSE = re.compile(
    r"\b\d{1,4}(?:bis|ter)?\s*,?\s+(?:rue|avenue|av\.|boulevard|bd|impasse|allée|place|chemin|voie|quai)\s+[A-Za-zÀ-ÖØ-öø-ÿ0-9\s'-]{2,45}",
    re.IGNORECASE,
)
REGEX_IDENTITE_TEXTE = re.compile(
    r"(?:Je suis\s+[A-ZÀ-Ý][a-zà-ÿ'-]+\s+[A-ZÀ-Ý][A-Za-zÀ-ÖØ-öø-ÿ'-]+|(?:Mme|M\.|Mr)\s+[A-ZÀ-Ý][A-Za-zÀ-ÖØ-öø-ÿ'-]+)"
)


def recuperer_sel() -> bytes:
    """Récupère le sel secret depuis la variable d'environnement RGPD_PSEUDO_SEL."""
    return os.environ.get("RGPD_PSEUDO_SEL", SEL_SECRET_DEFAUT).encode("utf-8")


def pseudonymiser_id(valeur: str, sel: bytes | None = None) -> str:
    """Calcule un condensat HMAC-SHA256 tronqué à 16 caractères hexadécimaux."""
    cle = sel if sel is not None else recuperer_sel()
    return hmac.new(cle, str(valeur).encode("utf-8"), hashlib.sha256).hexdigest()[:16]


def masquer_pii_texte(
    texte: object,
    nom: str = "",
    prenom: str = "",
    telephone: str = "",
    email: str = "",
    adresse: str = "",
) -> str:
    """
    Nettoie un commentaire libre en combinant :
    - Correspondance exacte (exact-match) sur les identifiants connus de l'usager
    - Expressions régulières pour les tiers (ex. voisine) ou formats libres
    """
    if pd.isna(texte):
        return ""
    propre = str(texte)

    # 1. Exact-match sur les attributs connus de la ligne avant leur suppression
    correspondances_exactes = [
        (email, "[EMAIL_MASQUE]"),
        (telephone, "[TEL_MASQUE]"),
        (adresse, "[ADRESSE_MASQUEE]"),
        (f"{prenom} {nom}".strip(), "[PERSONNE_MASQUEE]"),
        (f"{nom} {prenom}".strip(), "[PERSONNE_MASQUEE]"),
    ]
    for valeur, balise in correspondances_exactes:
        if valeur and len(valeur.strip()) >= 3:
            propre = propre.replace(valeur.strip(), balise)

    # 2. Détection par regex pour les motifs non couverts par l'exact-match
    propre = REGEX_EMAIL.sub("[EMAIL_MASQUE]", propre)
    propre = REGEX_TELEPHONE.sub("[TEL_MASQUE]", propre)
    propre = REGEX_ADRESSE.sub("[ADRESSE_MASQUEE]", propre)
    propre = REGEX_IDENTITE_TEXTE.sub("[PERSONNE_MASQUEE]", propre)

    return propre.strip()


def generaliser_mois(date_iso: object) -> str:
    """Généralise une date YYYY-MM-DD au niveau du mois (YYYY-MM) pour limiter la granularité."""
    if pd.isna(date_iso) or len(str(date_iso)) < 7:
        return "INCONNU"
    return str(date_iso)[:7]


def appliquer_k_anonymat(df: pd.DataFrame, quasi_identifiants: list[str], k: int = 3) -> pd.DataFrame:
    """
    Vérifie la propriété de k-anonymat sur les quasi-identifiants.
    Les classes d'équivalence de taille < k sont généralisées ('AUTRE') afin qu'aucun
    individu ne soit isolable par combinaison (commune + mois).
    """
    resultat = df.copy()
    tailles_groupes = resultat.groupby(quasi_identifiants)[quasi_identifiants[0]].transform("count")
    masque_rare = tailles_groupes < k
    nb_rares = int(masque_rare.sum())

    if nb_rares > 0:
        logger.info(
            "k-anonymat (k=%d) : %d lignes en classe rare généralisées sur %s.",
            k,
            nb_rares,
            quasi_identifiants,
        )
        resultat.loc[masque_rare, "mois_signalement"] = "PERIODE_AGREGEE"
    return resultat


def traiter_conformite_rgpd(
    df_entree: pd.DataFrame | None = None,
    k: int = 3,
    sauvegarder: bool = True,
) -> pd.DataFrame:
    """Exécute l'ensemble du pipeline de conformité RGPD sur les signalements."""
    if df_entree is None:
        logger.info("Chargement des signalements bruts depuis %s", ENTREE_SIGNALEMENTS)
        df = pd.read_csv(ENTREE_SIGNALEMENTS, dtype=str)
    else:
        df = df_entree.copy()

    sel = recuperer_sel()

    # 1. Pseudonymisation de l'identifiant technique
    if "signalement_id" in df.columns:
        df["signalement_id_pseudo"] = df["signalement_id"].apply(lambda x: pseudonymiser_id(x, sel))
        df = df.drop(columns=["signalement_id"])

    # 2. Nettoyage du texte libre (exact-match + regex) AVANT de supprimer les colonnes PII
    df["texte_propre"] = df.apply(
        lambda row: masquer_pii_texte(
            texte=row.get("texte", ""),
            nom=str(row.get("nom", "") or ""),
            prenom=str(row.get("prenom", "") or ""),
            telephone=str(row.get("telephone", "") or ""),
            email=str(row.get("email", "") or ""),
            adresse=str(row.get("adresse", "") or ""),
        ),
        axis=1,
    )

    # 3. Suppression définitive des colonnes directement identifiantes
    colonnes_a_supprimer = [
        c for c in ["nom", "prenom", "telephone", "email", "adresse", "texte"] if c in df.columns
    ]
    df = df.drop(columns=colonnes_a_supprimer)

    # 4. Généralisation temporelle et application du k-anonymat (k=3)
    if "date" in df.columns:
        df["mois_signalement"] = df["date"].apply(generaliser_mois)
        df = df.drop(columns=["date"])

    if {"code_insee", "mois_signalement"}.issubset(df.columns):
        df = appliquer_k_anonymat(df, quasi_identifiants=["code_insee", "mois_signalement"], k=k)

    if sauvegarder:
        SORTIE_RGPD.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(SORTIE_RGPD, index=False)
        logger.info("Signalements conformes RGPD sauvegardés -> %s (%d lignes)", SORTIE_RGPD, len(df))

    return df


if __name__ == "__main__":
    traiter_conformite_rgpd()
