from pydantic_settings import (BaseSettings,
                               SettingsConfigDict)


class Settings(BaseSettings):

    SQLALCHEMY_DATABASE_URL: str
    ASYNC_SQLALCHEMY_DATABASE_URL: str
    ALEMBIC_SCRIPT_LOCATION: str

    SEAT_PRICE: int
    ALGORITHM: str

    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str

    model_config = SettingsConfigDict(env_file=".env")
