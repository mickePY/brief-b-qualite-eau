# Rapport de contrôle qualité (Great Expectations 1.x)

- **Date d'exécution** : 2026-12-20 21:21 UTC
- **Test négatif (détection fuite PII simulée)** : VALIDÉ (rejet effectif)
- **Analyses Hub'Eau** : SUCCÈS (5000 lignes)
- **Référentiel Communes** : SUCCÈS (1 lignes)
- **Signalements RGPD** : SUCCÈS (1500 lignes)

## Détail des expectations exécutées

| Jeu de données | Expectation | Colonne | Statut |
|---|---|---|---|
| Analyses Hub'Eau | `expect_table_row_count_to_be_between` | `-` | **PASS** |
| Analyses Hub'Eau | `expect_column_values_to_not_be_null` | `code_commune` | **PASS** |
| Analyses Hub'Eau | `expect_column_values_to_match_regex` | `code_commune` | **PASS** |
| Analyses Hub'Eau | `expect_column_values_to_not_be_null` | `resultat_numerique` | **PASS** |
| Analyses Hub'Eau | `expect_column_values_to_be_between` | `resultat_numerique` | **PASS** |
| Communes | `expect_column_values_to_be_unique` | `code_insee` | **PASS** |
| Communes | `expect_column_values_to_be_between` | `population` | **PASS** |
| Signalements RGPD | `expect_table_columns_to_match_set` | `-` | **PASS** |
| Signalements RGPD | `expect_column_values_to_not_match_regex` | `texte_propre` | **PASS** |
| Signalements RGPD | `expect_column_values_to_not_match_regex` | `texte_propre` | **PASS** |
| Signalements RGPD | `expect_column_values_to_not_match_regex` | `texte_propre` | **PASS** |
| Signalements RGPD | `expect_column_values_to_not_match_regex` | `texte_propre` | **PASS** |