import os

from dotenv import load_dotenv
from sqlalchemy.engine import URL


load_dotenv()

MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "device_service")
MYSQL_USER = os.getenv("MYSQL_USER", "device_service")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
DEVICE_REPOSITORY = os.getenv("DEVICE_REPOSITORY", "memory").lower()

if DEVICE_REPOSITORY not in {"memory", "mysql"}:
    raise ValueError("DEVICE_REPOSITORY must be either 'memory' or 'mysql'")

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    URL.create(
        drivername="mysql+pymysql",
        username=MYSQL_USER,
        password=MYSQL_PASSWORD,
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        database=MYSQL_DATABASE,
    ).render_as_string(hide_password=False),
)
