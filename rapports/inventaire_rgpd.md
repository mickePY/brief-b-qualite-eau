# Inventaire RGPD des colonnes — Signalements Usagers (Brief B)

Auteur : **Soualiho (yuricod)** — Branche `soualiho/rgpd-signalements`

| Colonne source | Type de donnée | Sensibilité RGPD | Action appliquée dans `src/rgpd.py` | Justification technique et juridique |
|---|---|---|---|---|
| `signalement_id` | Identifiant technique | Indirectement identifiant | **Pseudonymiser** (HMAC-SHA256 + sel) | Permet la traçabilité interne sans exposer la séquence brute (`SIG-00001`). |
| `nom` | Identité civile | Directement identifiant | **Supprimer** | Aucune utilité pour la détection d'anomalies sanitaires (minimisation Art. 5.1.c). |
| `prenom` | Identité civile | Directement identifiant | **Supprimer** | Aucune utilité analytique. |
| `telephone` | Coordonnée personnelle | Directement identifiant | **Supprimer** | Donnée de contact inutile au modèle IA. |
| `email` | Coordonnée électronique | Directement identifiant | **Supprimer** | Donnée de contact inutile au modèle IA. |
| `adresse` | Localisation précise | Directement identifiant | **Supprimer** | Risque élevé de réidentification du foyer. |
| `date` | Horodatage précis | Quasi-identifiant | **Généraliser** (`YYYY-MM`) + **k-anonymat (k=3)** | Réduit la finesse temporelle et regroupe les périodes rares (`PERIODE_AGREGEE`). |
| `code_insee` | Code commune | Quasi-identifiant | **Conserver** (couplé au k-anonymat) | Clé de jointure indispensable avec les analyses officielles Hub'Eau. |
| `commune` | Libellé commune | Non personnel | **Conserver** | Information géographique publique. |
| `motif_declare` | Catégorie (`goût`, `santé`...) | Non personnel | **Conserver** | Variable explicative métier pour le modèle de détection d'anomalies. |
| `texte` | Commentaire libre | Mixte (contient ~36 % de PII) | **Nettoyer** (`exact-match` + `regex`) | Neutralise téléphones, emails, adresses et noms propres avant export (`texte_propre`). |
