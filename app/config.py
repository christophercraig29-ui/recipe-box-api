import os

class Config:
    DATABASE = os.environ.get("DATABASE", "recipes.db")
    JWT_SECRET = os.environ.get("JWT_SECRET")
    DEBUG = os.environ.get("DEBUG", "false").lower() == "true"
class DevelopmentConfig(Config):
    pass

class TestingConfig(Config):
    pass

class ProductionConfig(Config):
    pass