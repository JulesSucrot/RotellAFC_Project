from db.database import init_db
from pipeline.ingest_sales import run_sales_ingestion
from pipeline.ingest_feedback import run_feedback_ingestion
from pipeline.nlp_analysis import run_nlp_analysis

if __name__ == "__main__":
    print("=== RotellAFC Pipeline ===")

    print("\n[1/4] Initialisation de la base de données...")
    init_db()

    print("\n[2/4] Ingestion des ventes (CSV)...")
    run_sales_ingestion("sales_data.csv")

    print("\n[3/4] Ingestion des feedbacks (JSON)...")
    run_feedback_ingestion("feedback_data.json")

    print("\n[4/4] Analyse NLP des feedbacks (DistilBERT)...")
    run_nlp_analysis()

    print("\n✅ Pipeline terminé !")
    print("   Lancer le dashboard : streamlit run dashboard/app.py")
