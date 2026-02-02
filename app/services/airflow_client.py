from pathlib import Path
from app.env_config import AIRFLOW_URL, AIRFLOW_USERNAME, AIRFLOW_PASSWORD, DAG_FOLDER, DUBAI_TZ
import requests
from datetime import datetime
import time
import pendulum

DAG_FOLDER = Path("./app/dags")


class AirflowClient:
    def __init__(self):
        print("AIRFLOW_URL, AIRFLOW_USERNAME, AIRFLOW_PASSWORD, DAG_FOLDER, DUBAI_TZ, AIRFLOW_URL")
        print(AIRFLOW_URL, AIRFLOW_USERNAME, AIRFLOW_PASSWORD, DAG_FOLDER, DUBAI_TZ)
        self.dag_folder = DAG_FOLDER
        self.base_url = AIRFLOW_URL
        self.dag_folder.mkdir(parents=True, exist_ok=True)

    def get_auth_token(self, username=AIRFLOW_USERNAME, password=AIRFLOW_PASSWORD):
        response = requests.post(
            f"{self.base_url}/auth/token",
            json={"username": username, "password": password}
        )
        response.raise_for_status()
        return response.json().get("access_token")
    
    def create_dag_content(self, dag_id: str, schedule_time: str, email: str, min_amount: str, date_to_start: str = datetime.now().strftime("%Y-%m-%d")) -> str:
        # cron_schedule = self.dubai_cron_schedule(schedule_time)
        cron_schedule = schedule_time
        to_email = email
        min_amount = min_amount
        date_to_check = datetime.now().strftime("%-m/%d/%Y")
        start_year, start_month, start_day = None, None, None
        try:
            dd  = datetime.strptime(date_to_start, "%Y-%m-%d").strftime("%Y, %-m, %-d")
            start_year, start_month, start_day = dd.year, dd.month, dd.day
        except:
            pass
        start_year = datetime.now().year if not start_year else start_year
        start_month = datetime.now().month if not start_month else start_month
        start_day = datetime.now().day if not start_day else start_day
        dag_content = f"""from datetime import datetime
from airflow import DAG
from airflow.operators.python import PythonOperator
import requests
import pendulum

dubai_tz = pendulum.timezone("Asia/Dubai")
dag = DAG(
    dag_id="{dag_id}",
    description="DAG to scrape NASDAQ IPOs and send email alerts",
    schedule="{cron_schedule}",
    start_date=datetime({start_year}, {start_month}, {start_day}, tzinfo=dubai_tz),
    catchup=False,
)
def scrape_and_send_email():
    to_email = "{to_email}"
    min_amount = {min_amount}
    date_to_check = "{date_to_check}"
    payload = {{
        "min_amount": min_amount,
        "to_email": to_email,
        "date_to_check": date_to_check
    }}
    headers = {{"Content-Type": "application/json", "Accept": "application/json"}}
    response = requests.post("https://assignment.pritamjana.org/scraper", json=payload, headers=headers)
    response.raise_for_status()
    print("Email sent successfully.")
    
task = PythonOperator(
    task_id="scrape_and_send_email",
    python_callable=scrape_and_send_email,
    dag=dag,
)
"""
        return dag_content

    def write_dag_file(self, dag_id: str, content: str):
        dag_file_path = self.dag_folder / f"{dag_id}.py"
        with open(dag_file_path, "w") as dag_file:
            dag_file.write(content)
        
        try:
            import subprocess
            result = subprocess.run(["sudo", "docker", "ps", "--filter", "name=airflow", "--format", "{{.Names}}"], capture_output=True, text=True)
            container_name = result.stdout.strip().split("\n")[0]
            if container_name:
                subprocess.run(["sudo", "docker", "cp", str(dag_file_path), f"{container_name}:/opt/airflow/dags/{dag_id}.py"], check=True)
        except Exception as e:
            print(f"Error copying DAG file to Airflow container: {e}")
        return dag_file_path
 
    def trigger_dag(self, dag_id: str, conf: dict = None, max_waits: int = 300):
        token = self.get_auth_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        past_date = pendulum.parse("2025-01-15T00:00:00+04:00")
        for i in range(max_waits):
            try:
                print(f"Checking if DAG '{dag_id}' is available... (Attempt {i+1}/{max_waits})")
                response = self.get_dag_info(dag_id)
                break
            except requests.HTTPError as e:
                if e.response.status_code != 404:
                    raise ValueError(f"DAG '{dag_id}' not found")
                time.sleep(1)
                
        payload = {
            # "logical_date": pendulum.now("Asia/Dubai").isoformat(),
            "logical_date": past_date.isoformat(),
            "conf": conf or {},
            "note": f"Triggered via AirflowClient at {datetime.now().isoformat()}"
        }
        response = requests.post(
            f"{self.base_url}/api/v2/dags/{dag_id}/dagRuns",
            json=payload,
            headers=headers
        )
        print(  f"Triggered DAG '{dag_id}' with response status: {response.status_code}" )
        print(  f"Response content: {response.text}" )
        response.raise_for_status()
        return response.json()
    
    def unpause_dag(self, dag_id: str):
        token = self.get_auth_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        response = requests.patch(
            f"{self.base_url}/api/v2/dags/{dag_id}",
            headers=headers,
            json={"is_paused": False}
        )
        response.raise_for_status()
        return response.json()
    
    def get_dag_info(self, dag_id: str):
        token = self.get_auth_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        response = requests.get(
            f"{self.base_url}/api/v2/dags/{dag_id}",
            headers=headers
        )
        response.raise_for_status()
        return response.json()
    
    def list_dags(self, status: str):
        token = self.get_auth_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        response = requests.get(
            f"{self.base_url}/api/v2/dags?limit=5000&offset=0&exclude_stale=true&last_dag_run_state={status.value}",
            headers=headers
        )
        response.raise_for_status()
        return response.json()
    
    def dubai_cron_schedule(self, schedule_time: str) -> str:
        from datetime import datetime
        dt = datetime.strptime(schedule_time, "%H:%M")
        return f"{dt.minute} {dt.hour} * * *"