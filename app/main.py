from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import List
from fastapi.middleware.cors import CORSMiddleware
from app.services.scraper import NasdaqScraper
from app.services.session_worker import SessionWorker
from app.models import ScraperRequest, TaskFilter, TaskRequest
from app.services.email import send_email_smtp
from app.services.airflow_client import AirflowClient
from datetime import datetime
import pytz

DUBAI_TZ = pytz.timezone("Asia/Dubai")


def _make_session():
    scraper = NasdaqScraper()
    return scraper
session_worker = SessionWorker(_make_session)


app = FastAPI(title="IPOs automate", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.get("/")
async def root():
    return {"message": "Welcome to the IPOs automate API!"}

@app.post("/scraper")
async def get_scraper(scraper_reequest: ScraperRequest):
    ipos = session_worker.submit(lambda s: s.get_ipos())
    filtered_ipos = [
        ipo for ipo in ipos
        if ipo["offer_amount"] >= scraper_reequest.min_amount and ipo["ipo_date"] == scraper_reequest.date_to_check
    ] 
    send_email_smtp(filtered_ipos, scraper_reequest.to_email)
    return { "ipos": filtered_ipos, "filtered_ipos": len(filtered_ipos), "total_ipos": len(ipos), "message": "Email sent successfully." }

@app.post("/schedule-task")
async def schedule_task(task_schedule_request: TaskRequest, airflow_client: AirflowClient = Depends(lambda: AirflowClient())):
    cron_schedule = _dubai_cron_schedule(task_schedule_request.schedule_time)
    dag_id = f"ipo_monitor_{int(datetime.now().timestamp())}"
    dag_content = airflow_client.create_dag_content(
        dag_id=dag_id,
        schedule_time=cron_schedule,
        email=task_schedule_request.email,
        min_amount=task_schedule_request.min_amount,
        date_to_start=task_schedule_request.date_to_start
    )
    airflow_client.write_dag_file(dag_id, dag_content)
    dag_conf = {
        "schedule_time": task_schedule_request.schedule_time,
        "email": task_schedule_request.email,
        "cron_schedule": cron_schedule
    }
    dag_res = airflow_client.trigger_dag(dag_id, dag_conf)
    airflow_client.unpause_dag(dag_id)
    return dag_res

@app.get("/tasks")
async def get_tasks(
    filter: TaskFilter = Depends(),
    airflow_client: AirflowClient = Depends(lambda: AirflowClient())
):
    return airflow_client.list_dags(filter.status)


def _dubai_cron_schedule(schedule_time: str) -> str:
    dt = datetime.strptime(schedule_time, "%H:%M").replace(year=datetime.now().year, month=datetime.now().month, day=datetime.now().day)
    dubai_dt = DUBAI_TZ.localize(dt)
    return f"{dubai_dt.minute} {dubai_dt.hour} * * *"