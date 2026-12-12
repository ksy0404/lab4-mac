import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    secret_key: str
    hash_scheme: str = 'argon2id'
    app_env: str = 'development'
    port: int = 8000
    argon2_time_cost: int = 3
    argon2_memory_cost: int = 65536
    argon2_parallelism: int = 4
    session_secure: bool = False
    session_minutes: int = 30
    cookie_path: str = '/api'

    def __post_init__(self):
        if len(self.secret_key.encode()) < 32:
            raise ValueError('SECRET_KEY must be at least 32 bytes')
        if self.hash_scheme != 'argon2id':
            raise ValueError('Only argon2id is supported')
        if self.app_env == 'production' and not self.session_secure:
            raise ValueError('Production requires secure cookies and HTTPS')
        if self.argon2_time_cost < 2 or self.argon2_memory_cost < 19456 or self.argon2_parallelism < 1:
            raise ValueError('Argon2 settings are too weak')
        if self.session_minutes < 1:
            raise ValueError('SESSION_MINUTES must be positive')

    @classmethod
    def from_env(cls):
        return cls(
            database_url=os.environ['DATABASE_URL'], secret_key=os.environ['SECRET_KEY'],
            hash_scheme=os.getenv('HASH_SCHEME', 'argon2id'), app_env=os.getenv('APP_ENV', 'development'),
            port=int(os.getenv('PORT', '8000')), argon2_time_cost=int(os.getenv('ARGON2_TIME_COST', '3')),
            argon2_memory_cost=int(os.getenv('ARGON2_MEMORY_COST', '65536')),
            argon2_parallelism=int(os.getenv('ARGON2_PARALLELISM', '4')),
            session_secure=os.getenv('SESSION_SECURE', 'false').lower() == 'true',
            session_minutes=int(os.getenv('SESSION_MINUTES', '30')),
            cookie_path=os.getenv('COOKIE_PATH', '/api'),
        )
