"""
Branche : soualiho/rgpd-signalements
Auteur  : Soualiho (yuricod)

Suite de 10 tests unitaires couvrant :
- La pseudonymisation HMAC-SHA256 (déterminisme, sensibilité au sel, longueur)
- Le masquage par exact-match et expressions régulières dans le texte libre
- La suppression des colonnes directement identifiantes
- La généralisation temporelle et le k-anonymat (k=3)
"""

import pandas as pd
import pytest

from src.rgpd import (
    appliquer_k_anonymat,
    generaliser_mois,
    masquer_pii_texte,
    pseudonymiser_id,
    traiter_conformite_rgpd,
)


def test_01_pseudonymisation_deterministe():
    sel = b"mon_sel_secret"
    assert pseudonymiser_id("SIG-00001", sel) == pseudonymiser_id("SIG-00001", sel)


def test_02_pseudonymisation_sensible_au_sel():
    h1 = pseudonymiser_id("SIG-00001", b"sel_A")
    h2 = pseudonymiser_id("SIG-00001", b"sel_B")
    assert h1 != h2
    assert len(h1) == 16


def test_03_masquage_telephone_francais():
    texte = "Eau trouble ce matin. Rappelez-moi au 06 12 34 56 78."
    propre = masquer_pii_texte(texte)
    assert "06 12 34 56 78" not in propre
    assert "[TEL_MASQUE]" in propre


def test_04_masquage_email():
    texte = "Odeur forte, écrivez-moi à jean.dupont@exemple.fr rapidement."
    propre = masquer_pii_texte(texte)
    assert "jean.dupont@exemple.fr" not in propre
    assert "[EMAIL_MASQUE]" in propre


def test_05_masquage_adresse_postale():
    texte = "Mon adresse : 14 rue de Rivoli."
    propre = masquer_pii_texte(texte)
    assert "14 rue de Rivoli" not in propre
    assert "[ADRESSE_MASQUEE]" in propre
    # Format produit par Faker : virgule après le numéro (ex. "18, rue de Auger")
    propre_virgule = masquer_pii_texte("Mon adresse : 18, rue de Auger.")
    assert "rue de Auger" not in propre_virgule
    assert "[ADRESSE_MASQUEE]" in propre_virgule


def test_06_masquage_identite_nominative():
    texte = "Je suis Claire Martin, et ma voisine Mme Bernard a le même souci."
    propre = masquer_pii_texte(texte)
    assert "Claire Martin" not in propre
    assert "Mme Bernard" not in propre
    assert "[PERSONNE_MASQUEE]" in propre


def test_07_masquage_exact_match_attributs_ligne():
    texte = "Contactez-moi (Dupont Jean) sur mon poste."
    propre = masquer_pii_texte(texte, nom="Dupont", prenom="Jean")
    assert "Dupont Jean" not in propre
    assert "[PERSONNE_MASQUEE]" in propre


def test_08_generalisation_mois():
    assert generaliser_mois("2025-04-18") == "2025-04"
    assert generaliser_mois(None) == "INCONNU"


def test_09_k_anonymat_generalise_classes_rares():
    df = pd.DataFrame([
        {"code_insee": "75056", "mois_signalement": "2025-01"},
        {"code_insee": "75056", "mois_signalement": "2025-01"},
        {"code_insee": "75056", "mois_signalement": "2025-01"},
        {"code_insee": "75056", "mois_signalement": "2025-02"},  # classe de taille 1 (< 3)
    ])
    res = appliquer_k_anonymat(df, ["code_insee", "mois_signalement"], k=3)
    assert (res.loc[0:2, "mois_signalement"] == "2025-01").all()
    assert res.loc[3, "mois_signalement"] == "PERIODE_AGREGEE"


def test_10_pipeline_rgpd_complet_supprime_colonnes_pii():
    df_brut = pd.DataFrame([
        {
            "signalement_id": "SIG-00001",
            "date": "2025-03-12",
            "nom": "Durand",
            "prenom": "Alice",
            "telephone": "06 98 76 54 32",
            "email": "alice@test.fr",
            "adresse": "8 avenue Victor Hugo",
            "code_insee": "75056",
            "commune": "Paris",
            "motif_declare": "goût",
            "texte": "Goût bizarre. Rappelez-moi au 06 98 76 54 32.",
        }
    ])
    df_propre = traiter_conformite_rgpd(df_entree=df_brut, k=1, sauvegarder=False)
    for col_interdite in ["nom", "prenom", "telephone", "email", "adresse", "signalement_id", "texte"]:
        assert col_interdite not in df_propre.columns
    assert "signalement_id_pseudo" in df_propre.columns
    assert "06 98 76 54 32" not in df_propre.loc[0, "texte_propre"]
