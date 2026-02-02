import smtplib
from typing import List
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from app.env_config import SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, EMAIL_TO
from datetime import datetime
import pendulum

def list_of_dict_to_html_table(data: List[dict]) -> str:
    if not data:
        return "<p>No data available.</p>"
    
    headers = data[0].keys()
    html = "<table border='1' cellpadding='5' cellspacing='0'>"
    html += "<tr>" + "".join(f"<th>{header}</th>" for header in headers) + "</tr>"
    
    for row in data:
        html += "<tr>" + "".join(f"<td>{row[header]}</td>" for header in headers) + "</tr>"
    
    html += "</table>"
    return html

def send_email_smtp(ipos: List[dict], to_email: str):
    smtp_host = SMTP_HOST
    smtp_port = SMTP_PORT
    smtp_user = SMTP_USER
    smtp_pass = SMTP_PASS
    day_str = pendulum.now("Asia/Dubai").strftime("%m-%b-%Y %H:%M")
    
    if not ipos:
        subject = f"No IPOs matched your criteria {day_str}"
        body = "There were no IPOs that matched your specified criteria."
    else:
        subject = f"{len(ipos)} IPOs matched your criteria {day_str}"
        body = "The following IPOs matched your criteria:\n\n"
        body += list_of_dict_to_html_table(ipos)
    

    msg = MIMEMultipart()
    msg['From'] = smtp_user
    msg['To'] = to_email
    msg['Subject'] = subject

    msg.attach(MIMEText(body, 'html', "utf-8"))

    server = smtplib.SMTP(smtp_host, smtp_port)
    server.starttls()
    server.login(smtp_user, smtp_pass)
    text = msg.as_string()
    server.sendmail(smtp_user, to_email, text)
    server.quit()