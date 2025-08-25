from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    JWT_SECRET: str = "devsecret"
    JWT_ALGORITHM: str = "HS256"

    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "voting_db"

    MAX_VOTES_PER_USER: int = 10
    ALLOW_SELF_SIGNUP: bool = True

settings = Settings()