from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = "local-graduation-project-change-me"
    DATABASE = BASE_DIR / "database" / "learning.db"
    Q_ALPHA = 0.20
    Q_GAMMA = 0.90
    Q_EPSILON = 0.15
    TIMEZONE = "Asia/Shanghai"
    TESTING = False


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret"

