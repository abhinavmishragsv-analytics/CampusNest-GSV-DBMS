from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "CampusNest API"
    database_url: str = "mysql+pymysql://campusnest:campusnest_dev_password@db:3306/campusnest"
    jwt_secret: str
    jwt_exp_minutes: int = 60 * 8
    cors_origins: str = "http://localhost:5173,http://localhost:4173"
    bootstrap_admin_email: str = ""
    bootstrap_admin_password: str = ""
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
