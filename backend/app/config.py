from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    APP_NAME: str = "MultiTenant CRM"
    APP_ENV: str = "development"
    SECRET_KEY: str = "change-me-in-production"
    DEBUG: bool = True

    DATABASE_URL: str = "postgresql://postgres:password@localhost:5432/crm_db"

    JWT_SECRET_KEY: str = "jwt-secret-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    GOOGLE_CLIENT_ID: Optional[str] = None
    GOOGLE_CLIENT_SECRET: Optional[str] = None
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/google/callback"

    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    ENABLE_EMAIL_NOTIFICATIONS: bool = True
    SMTP_FROM: str = "noreply@yourcrm.com"

    FRONTEND_URL: str = "http://localhost:8000"

    SUPER_ADMIN_EMAIL: str = "admin@yourcrm.com"
    SUPER_ADMIN_PASSWORD: str = "ChangeMe!First-Login-2026"
    SUPER_ADMIN_NAME: str = "Super Admin"

    TRIAL_DAYS: int = 10

    # Set true only in automated tests
    DISABLE_RATE_LIMIT: bool = False
    WHATSAPP_NUMBER: str = ""  # digits with country code, e.g. 919876543210
    WHATSAPP_MESSAGE: str = "Hello Taxly, I would like to know more about PDCN CRM."
    ENABLE_DEMO: bool = True            # public 'Try live demo' workspace
    DEMO_RESET_HOURS: int = 6           # rebuild demo sample data this often

    # Production: comma-separated extra CORS origins
    # e.g. "https://yourcrm.com,https://www.yourcrm.com"
    EXTRA_CORS_ORIGINS_STR: str = ""

    @property
    def SQLALCHEMY_URL(self) -> str:
        """DATABASE_URL with the psycopg2 driver forced (newer SQLAlchemy defaults 'postgresql://' to psycopg3)."""
        url = self.DATABASE_URL.strip()
        if url.startswith("postgres://"):
            url = "postgresql://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):
            url = "postgresql+psycopg2://" + url[len("postgresql://"):]
        return url

    @property
    def EXTRA_CORS_ORIGINS(self) -> list:
        if not self.EXTRA_CORS_ORIGINS_STR:
            return []
        return [o.strip() for o in self.EXTRA_CORS_ORIGINS_STR.split(",") if o.strip()]

    # Upload directory (override in production to persistent path)
    UPLOAD_DIR: str = "uploads"

    # Max upload size in MB
    MAX_UPLOAD_MB: int = 10

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()

_WEAK = {"change-me-in-production", "jwt-secret-change-in-production",
         "your-super-secret-key-change-in-production", "your-jwt-secret-key-change-in-production"}


def assert_production_safe(s: "Settings") -> None:
    """Refuse to boot in production with default/weak secrets."""
    if s.APP_ENV != "production":
        return
    problems = []
    if s.SECRET_KEY in _WEAK or "CHANGE_ME" in s.SECRET_KEY or s.SECRET_KEY.startswith("generate-with") or len(s.SECRET_KEY) < 32:
        problems.append("SECRET_KEY is default/weak (need >= 32 random chars)")
    if s.JWT_SECRET_KEY in _WEAK or "CHANGE_ME" in s.JWT_SECRET_KEY or s.JWT_SECRET_KEY.startswith("generate-with") or len(s.JWT_SECRET_KEY) < 32:
        problems.append("JWT_SECRET_KEY is default/weak (need >= 32 random chars)")
    if s.DEBUG:
        problems.append("DEBUG must be False")
    if "CHANGE_ME" in s.SUPER_ADMIN_PASSWORD or s.SUPER_ADMIN_PASSWORD.startswith("ChangeMe") or len(s.SUPER_ADMIN_PASSWORD) < 12:
        problems.append("SUPER_ADMIN_PASSWORD is default/short (need >= 12 chars)")
    if problems:
        raise RuntimeError("Unsafe production configuration:\n - " + "\n - ".join(problems))
