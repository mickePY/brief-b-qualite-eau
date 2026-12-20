# Registre minimal des traitements RGPD — Brief B (Qualité de l'eau potable)

Auteur : **Soualiho (yuricod)** — Branche `soualiho/registre-llm-ci`

| Rubrique | Description |
|---|---|
| **Intitulé du traitement** | Préparation d'un jeu de données pour la détection d'anomalies sur la qualité de l'eau potable à Paris (`75`). |
| **Responsable du traitement** | Binôme Data Engineering M2 — Yves (`mickePY`) & Soualiho (`yuricod`). |
| **Finalité** | Croiser les analyses physico-chimiques/bactériologiques officielles (Hub'Eau) avec les signalements d'usagers afin d'entraîner un modèle de détection d'anomalies sanitaires. |
| **Base légale** | Mission d'intérêt public / Intérêt légitime lié à la surveillance de la qualité sanitaire de l'eau distribuée (Art. 6.1.e / 6.1.f du RGPD). |
| **Catégories de données** | • **Données publiques** : résultats d'analyses Hub'Eau, population et codes INSEE des communes.<br>• **Données personnelles (brutes)** : nom, prénom, téléphone, email, adresse et commentaires libres des usagers. |
| **Mesures techniques de sécurité** | 1. Suppression définitive des 5 colonnes directement identifiantes.<br>2. Pseudonymisation HMAC-SHA256 avec sel secret externe (`RGPD_PSEUDO_SEL`).<br>3. Assainissement du texte libre par `exact-match` et expressions régulières.<br>4. Généralisation au mois et contrôle de **k-anonymat ($k=3$)**.<br>5. Vérification bloquante automatique via **Great Expectations 1.x**. |
| **Durée de conservation** | • Zone brute (`data/raw/`) : purge sous 30 jours après ingestion.<br>• Zone traitée (`data/processed/`) : données anonymisées et agrégées conservées 12 mois pour l'entraînement IA. |
| **Contrôle d'accès** | Accès à `data/raw/` restreint au processus d'ingestion (principe du moindre privilège). Seul le jeu de données validé est exposé en aval. |
