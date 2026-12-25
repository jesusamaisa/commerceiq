"""Settings read from environment variables or a local `.env` file."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Database connection and folder layout."""

    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5433
    postgres_db: str = "commerceiq"
    postgres_user: str = "commerceiq"
    postgres_password: str = "commerceiq"

    data_dir: Path = ROOT / "data"
    model_dir: Path = ROOT / "models"
    report_dir: Path = ROOT / "reports"
    sql_dir: Path = ROOT / "sql"
    mlflow_uri: str = f"sqlite:///{(ROOT / 'mlflow.db').as_posix()}"

    @property
    def dsn(self) -> str:
        """Return a libpq connection string for psycopg."""
        return (
            f"host={self.postgres_host} port={self.postgres_port} dbname={self.postgres_db} "
            f"user={self.postgres_user} password={self.postgres_password}"
        )

    @property
    def sqlalchemy_url(self) -> str:
        """Return a SQLAlchemy URL for pandas."""
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    """Return the cached settings instance."""
    return Settings()
