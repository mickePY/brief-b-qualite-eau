"""
Branche : yves/dag-airflow
Auteur  : Yves (mickePY)

DAG Airflow orchestrant le pipeline quotidien de préparation des données
sur la qualité de l'eau potable (Brief B - Paris).
"""

from datetime import datetime, timedelta
from pathlib import Path

from airflow import DAG
from airflow.operators.bash import BashOperator

RACINE_PROJET = Path(__file__).resolve().parents[1]

default_args = {
    "owner": "mickePY_yuricod",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="pipeline_qualite_eau_paris",
    description="Collecte Hub'Eau/Communes/Signalements, RGPD, Great Expectations et dataset IA",
    default_args=default_args,
    start_date=datetime(2026, 12, 1),
    schedule="@daily",
    catchup=False,
    tags=["data-engineering", "brief-b", "eau-potable"],
) as dag:

    tache_collecte = BashOperator(
        task_id="collecte_multi_sources",
        bash_command=f"cd {RACINE_PROJET} && python src/collecte.py",
    )

    tache_rgpd = BashOperator(
        task_id="conformite_rgpd_signalements",
        bash_command=f"cd {RACINE_PROJET} && python src/rgpd.py",
    )

    tache_qualite = BashOperator(
        task_id="controle_qualite_great_expectations",
        bash_command=f"cd {RACINE_PROJET} && python src/qualite.py",
    )

    tache_dataset = BashOperator(
        task_id="construction_dataset_final",
        bash_command=f"cd {RACINE_PROJET} && python src/dataset.py",
    )

    tache_collecte >> tache_rgpd >> tache_qualite >> tache_dataset
