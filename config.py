from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseConfig(BaseSettings):
    host: str
    port: int
    name: str
    user: str
    password: str


    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="RAG_DATABASE_",
        extra="ignore",
    )

    @computed_field
    @property
    def url(self) -> str:
        return (
            f"postgresql+psycopg://{self.user}:{self.password}"
            f"@{self.host}:{self.port}/{self.name}"
        )


class CohereConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="COHERE_",
        extra="ignore",
    )

    api_key: str
    model: str = "command-r-08-2024"


db_config = DatabaseConfig()
cohere_config = CohereConfig()
