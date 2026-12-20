"""Brief B : génère le fichier des signalements d'usagers sur l'eau potable.

Chaque signalement est rattaché à une commune par son code INSEE, pour
pouvoir le joindre aux analyses de Hub'Eau. Le texte libre est écrit par
l'usager : il peut contenir des données personnelles.

Usage :
    pip install faker
    python generer_brief_B_signalements.py --n 1500
    # communes tirées de votre propre fichier (colonne code_insee ou code_commune_INSEE) :
    python generer_brief_B_signalements.py --communes communes.csv
"""
import argparse
import csv
import random
from datetime import date, timedelta

from faker import Faker

COMMUNES_DEFAUT = {
    "75056": "Paris", "13055": "Marseille", "69123": "Lyon", "31555": "Toulouse",
    "06088": "Nice", "44109": "Nantes", "67482": "Strasbourg", "34172": "Montpellier",
    "33063": "Bordeaux", "59350": "Lille", "35238": "Rennes", "51454": "Reims",
    "83137": "Toulon", "42218": "Saint-Étienne", "76351": "Le Havre", "38185": "Grenoble",
    "21231": "Dijon", "49007": "Angers", "30189": "Nîmes", "69266": "Villeurbanne",
}

MOTIFS = {
    "goût": ["L'eau a un goût de chlore très fort depuis {jours} jours.",
             "Goût métallique au robinet, même après avoir laissé couler.",
             "L'eau a un goût bizarre, mes enfants refusent de la boire."],
    "couleur": ["L'eau sort jaunâtre le matin.",
                "Eau trouble et marron après les travaux dans la rue.",
                "Dépôts blancs dans la bouilloire, beaucoup plus que d'habitude."],
    "odeur": ["Odeur d'œuf pourri à l'eau chaude comme à l'eau froide.",
              "Forte odeur de javel dans tout l'appartement."],
    "santé": ["Toute la famille a eu des maux de ventre après avoir bu l'eau du robinet.",
              "Mon médecin m'a conseillé de ne plus boire l'eau du robinet, est-ce normal ?"],
    "pression": ["Plus de pression depuis hier soir, puis l'eau est revenue trouble.",
                 "Coupure d'eau sans prévenir, puis eau colorée."],
}


def charger_communes(chemin):
    with open(chemin, encoding="utf-8") as f:
        r = csv.DictReader(f)
        col_code = next(c for c in r.fieldnames if "insee" in c.lower() or c.lower() == "code_commune")
        col_nom = next((c for c in r.fieldnames if "nom" in c.lower()), col_code)
        return {l[col_code]: l[col_nom] for l in r if l[col_code]}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--n", type=int, default=1500)
    p.add_argument("--communes", help="CSV des communes (optionnel)")
    p.add_argument("--debut", default="2024-01-01")
    p.add_argument("--jours", type=int, default=730)
    p.add_argument("--graine", type=int, default=42)
    p.add_argument("--sortie", default="signalements_usagers.csv")
    a = p.parse_args()

    random.seed(a.graine)
    fake = Faker("fr_FR")
    Faker.seed(a.graine)
    communes = charger_communes(a.communes) if a.communes else COMMUNES_DEFAUT
    codes = list(communes)
    debut = date.fromisoformat(a.debut)

    lignes = []
    for i in range(1, a.n + 1):
        nom, prenom = fake.last_name(), fake.first_name()
        tel, email = fake.phone_number(), fake.email()
        motif = random.choice(list(MOTIFS))
        texte = random.choice(MOTIFS[motif]).format(jours=random.randint(2, 10))
        ajout = random.random()
        if ajout < 0.15:
            texte += f" Rappelez-moi au {tel}."
        elif ajout < 0.25:
            texte += f" Mon adresse : {fake.street_address()}."
        elif ajout < 0.32:
            texte += f" Je suis {prenom} {nom}, écrivez-moi à {email}."
        elif ajout < 0.36:
            texte += f" Ma voisine Mme {fake.last_name()} a le même problème."
        code = random.choice(codes)
        lignes.append({
            "signalement_id": f"SIG-{i:05d}",
            "date": (debut + timedelta(days=random.randrange(a.jours))).isoformat(),
            "nom": nom, "prenom": prenom, "telephone": tel, "email": email,
            "adresse": fake.street_address(), "code_insee": code, "commune": communes[code],
            "motif_declare": motif if random.random() > 0.1 else "",
            "texte": texte,
        })

    with open(a.sortie, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0].keys()))
        w.writeheader()
        w.writerows(lignes)
    print(f"{len(lignes)} signalements écrits dans {a.sortie}")


if __name__ == "__main__":
    main()
