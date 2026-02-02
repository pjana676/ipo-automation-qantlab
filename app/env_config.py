import os
from dotenv import load_dotenv
load_dotenv()

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "pjana676@gmail.com")
SMTP_PASS = os.getenv("SMTP_PASS", "")
EMAIL_TO = os.getenv("EMAIL_TO", "pjana676@gmail.com")
AIRFLOW_URL = os.getenv("AIRFLOW_URL", "https://airflow.pritamjana.org")
AIRFLOW_USERNAME = os.getenv("AIRFLOW_USERNAME", "airflow")
AIRFLOW_PASSWORD = os.getenv("AIRFLOW_PASSWORD", "airflow")
DUBAI_TZ = os.getenv("DUBAI_TZ", "Asia/Dubai")
DAG_FOLDER = os.getenv("DAG_FOLDER", "./app/dags")