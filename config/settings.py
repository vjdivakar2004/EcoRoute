import os
from dotenv import load_dotenv
load_dotenv()
DB_CONFIG={"host":os.getenv("DB_HOST","localhost"),"port":int(os.getenv("DB_PORT","3306")),"database":os.getenv("DB_NAME","sustainable_delivery"),"user":os.getenv("DB_USER","root"),"password":os.getenv("DB_PASSWORD","")}

# Applicant email notifications (optional until SMTP is configured)
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL", SMTP_USERNAME)
SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "true").lower() in ("1", "true", "yes")
