from time import sleep

import structlog
from prometheus_client import Counter, Histogram
from psycopg import Error
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict
from structlog.processors import JSONRenderer, TimeStamper, add_log_level

REQUESTS = Counter(
    "http_requests_total",
    "In total HTTP-requests",
    ["method", "path", "status"],
)

LATENCY = Histogram(
    "http_request_duration_seconds",
    "Request time is seconds",
    ["method", "path"]
)

DB_ERRORS = Counter(
    "db_errors_total",
    "In total database errors"
)


structlog.configure(
    processors=[
        add_log_level,
        TimeStamper(fmt='iso', utc=False),
        JSONRenderer()
    ]
)

logger = structlog.get_logger()

class Alert(BaseModel):
    status: str
    labels: dict[str, str]
    annotations: dict[str, str] = {}


class AlertmanagerWebHook(BaseModel):
    status: str
    alerts: list[Alert]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    postgres_host: str
    postgres_port: int = 5432
    postgres_user: str
    postgres_password: str
    postgres_db: str

    redis_url: str = "redis://localhost:6379/0"
    app_env: str = "dev"
    greeting: str

    @property
    def database_url(self) -> str:
        return f"postgresql://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"

settings = Settings()

def call_with_retry(func, attempts=3, base_delay=0.2):
    for attempt in range(1, attempts + 1):
        try:
            return func()
        except Error:
            if attempt == attempts:
                raise
            delay = base_delay * (2 ** (attempt - 1))
            logger.warning("retry", attempt=attempt, delay=delay)
            sleep(delay)