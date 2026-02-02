from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional
from enum import Enum

class ScraperRequest(BaseModel):
    min_amount: float = 200_000_000
    to_email: str = "pjana676@gmail.com"
    date_to_check: str = datetime.now().strftime("%-m/%d/%Y")
    
class TaskStatus(Enum):
    queued = "queued"
    running = "running"
    success = "success"
    failed = "failed"
    
class TaskFilter(BaseModel):
    status: Optional[TaskStatus] = Field(None, description="Filter tasks by status")
    
class TaskRequest(BaseModel):
    schedule_time: str = Field("09:00", description="Cron expression for scheduling the task")
    email: str = Field("pjana676@gmail.com", description="Email to send the IPO report to")
    min_amount: float = Field(200_000_000, description="Minimum offer amount to filter IPOs")
    date_to_start: Optional[str] = Field(datetime.now().strftime("%-m/%d/%Y"), description="Date to start the DAG in YYYY-MM-DD format")