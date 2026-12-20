"""
Branche : soualiho/qualite-gx
Auteur  : Soualiho (yuricod)

Contrôles qualité automatisés avec Great Expectations (API 1.x) :
- Vérification des analyses Hub'Eau et du référentiel communes
- Vérification de l'absence stricte de données personnelles dans les signalements nettoyés
- Démonstration explicite d'un scénario d'échec (fuite PII) vs succès
- Génération d'un rapport de qualité Markdown
"""

import logging
from datetime import datetime, timezone
from pathlib import Path

import great_expectations as gx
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
RAPPORT_MD = Path("rapports/rapport_qualite.md")

COLONNES_SIGNALEMENTS_AUTORISEES = [
    "signalement_id_pseudo",
    "code_insee",
    "commune",
    "motif_declare",
    "texte_propre",
    "mois_signalement",
]


def obtenir_regles_signalements_rgpd() -> list:
    """Retourne les expectations Great Expectations prouvant la conformité RGPD."""
    return [
        # GX 1.x n'a pas d'expectation "colonne absente" : on impose l'ensemble exact des colonnes
        # autorisées, ce qui garantit l'absence de nom, prenom, telephone, email, adresse.
        gx.expectations.ExpectTableColumnsToMatchSet(
            column_set=COLONNES_SIGNALEMENTS_AUTORISEES, exact_match=True
        ),
        gx.expectations.ExpectColumnValuesToNotMatchRegex(
            column="texte_propre", regex=r"[\w\.-]+@[\w\.-]+\.\w+"
        ),
        gx.expectations.ExpectColumnValuesToNotMatchRegex(
            column="texte_propre", regex=r"(?:(?:\+|00)33|0)\s*[1-9](?:[\s.-]*\d{2}){4}"
        ),
        gx.expectations.ExpectColumnValuesToNotMatchRegex(
            column="texte_propre",
            regex=r"\d{1,4}(?:bis|ter)?\s*,?\s+(?:rue|avenue|av\.|boulevard|bd|impasse|allée|place|chemin|voie|quai)\s",
        ),
        gx.expectations.ExpectColumnValuesToNotMatchRegex(
            column="texte_propre", regex=r"(?:Je suis\s+|Mme\s+|M\.\s+)[A-ZÀ-Ý]"
        ),
    ]


def valider_dataframe(context, nom_source: str, df: pd.DataFrame, expectations: list):
    """Exécute une suite d'expectations GX 1.x sur un DataFrame pandas."""
    datasource = context.data_sources.add_pandas(name=f"src_{nom_source}")
    asset = datasource.add_dataframe_asset(name=f"asset_{nom_source}")
    batch_def = asset.add_batch_definition_whole_dataframe(name=f"batch_{nom_source}")

    suite = context.suites.add(gx.ExpectationSuite(name=f"suite_{nom_source}"))
    for exp in expectations:
        suite.add_expectation(exp)

    validation_def = context.validation_definitions.add(
        gx.ValidationDefinition(name=f"val_{nom_source}", data=batch_def, suite=suite)
    )
    return validation_def.run(batch_parameters={"dataframe": df})


def demonstrer_echec_rgpd() -> bool:
    """
    Démontre qu'un DataFrame contenant une fuite de numéro de téléphone dans texte_propre
    est immédiatement rejeté par Great Expectations (retourne True si l'échec est bien détecté).
    """
    context_demo = gx.get_context(mode="ephemeral")
    df_corrompu = pd.DataFrame([
        {
            "signalement_id_pseudo": "a1b2c3d4e5f60718",
            "code_insee": "75056",
            "commune": "Paris",
            "motif_declare": "goût",
            "mois_signalement": "2025-02",
            "texte_propre": "Eau trouble, appelez-moi au 06 12 34 56 78 svp.",
        }
    ])
    res_demo = valider_dataframe(
        context_demo,
        "demo_echec_pii",
        df_corrompu,
        obtenir_regles_signalements_rgpd(),
    )
    logger.info("Démo contrôle échec PII -> success=%s (attendu: False)", res_demo.success)
    return not res_demo.success


def executer_controles() -> None:
    logger.info("Démarrage des contrôles qualité Great Expectations 1.x...")
    demo_ok = demonstrer_echec_rgpd()

    context = gx.get_context(mode="ephemeral")
    df_analyses = pd.read_parquet(FICHIER_ANALYSES)
    df_communes = pd.read_parquet(FICHIER_COMMUNES)
    df_signalements = pd.read_parquet(FICHIER_SIGNALEMENTS)

    regles_analyses = [
        gx.expectations.ExpectTableRowCountToBeBetween(min_value=1),
        gx.expectations.ExpectColumnValuesToNotBeNull(column="code_commune"),
        gx.expectations.ExpectColumnValuesToMatchRegex(column="code_commune", regex=r"^\d{5}$"),
        gx.expectations.ExpectColumnValuesToNotBeNull(column="resultat_numerique", mostly=0.80),
        gx.expectations.ExpectColumnValuesToBeBetween(column="resultat_numerique", min_value=0, mostly=0.99),
    ]

    regles_communes = [
        gx.expectations.ExpectColumnValuesToBeUnique(column="code_insee"),
        gx.expectations.ExpectColumnValuesToBeBetween(column="population", min_value=1),
    ]

    regles_signalements = obtenir_regles_signalements_rgpd()

    res_analyses = valider_dataframe(context, "analyses", df_analyses, regles_analyses)
    res_communes = valider_dataframe(context, "communes", df_communes, regles_communes)
    res_signalements = valider_dataframe(context, "signalements", df_signalements, regles_signalements)

    RAPPORT_MD.parent.mkdir(parents=True, exist_ok=True)
    lignes = [
        "# Rapport de contrôle qualité (Great Expectations 1.x)",
        "",
        f"- **Date d'exécution** : {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        f"- **Test négatif (détection fuite PII simulée)** : {'VALIDÉ (rejet effectif)' if demo_ok else 'ÉCHEC'}",
        f"- **Analyses Hub'Eau** : {'SUCCÈS' if res_analyses.success else 'ÉCHEC'} ({len(df_analyses)} lignes)",
        f"- **Référentiel Communes** : {'SUCCÈS' if res_communes.success else 'ÉCHEC'} ({len(df_communes)} lignes)",
        f"- **Signalements RGPD** : {'SUCCÈS' if res_signalements.success else 'ÉCHEC'} ({len(df_signalements)} lignes)",
        "",
        "## Détail des expectations exécutées",
        "",
        "| Jeu de données | Expectation | Colonne | Statut |",
        "|---|---|---|---|",
    ]
    for nom, res in [
        ("Analyses Hub'Eau", res_analyses),
        ("Communes", res_communes),
        ("Signalements RGPD", res_signalements),
    ]:
        for item in res.results:
            type_exp = item.expectation_config.type
            col = item.expectation_config.kwargs.get("column", "-")
            statut = "PASS" if item.success else "FAIL"
            lignes.append(f"| {nom} | `{type_exp}` | `{col}` | **{statut}** |")

    RAPPORT_MD.write_text("\n".join(lignes), encoding="utf-8")
    logger.info("Rapport qualité généré -> %s", RAPPORT_MD)

    if not (res_analyses.success and res_communes.success and res_signalements.success):
        raise RuntimeError("Échec des contrôles qualité : arrêt bloquant du pipeline.")


if __name__ == "__main__":
    executer_controles()
