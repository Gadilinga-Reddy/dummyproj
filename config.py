import os
from datetime import timedelta

class Config:
    # Secret key for session and security
    SECRET_KEY = os.environ.get('SECRET_KEY', 'adoptlink-secret-key-2024')

    # MySQL configuration
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD') or 'Karna-07'
  # empty password for local dev
    MYSQL_DB = os.environ.get('MYSQL_DB', 'adoptlink_db')
    MYSQL_PORT = int(os.environ.get('MYSQL_PORT', 3306))

    # JWT configuration
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'jwt-secret-key-2024')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)

    # File upload configuration
    UPLOAD_FOLDER = 'static/uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max file size


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


# Dictionary for selecting configuration mode
config = {
    'development': DevelopmentConfig(),
    'production': ProductionConfig(),
    'default': DevelopmentConfig()
}
