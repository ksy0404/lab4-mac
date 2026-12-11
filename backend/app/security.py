from datetime import datetime, timedelta, timezone
import jwt
from argon2 import PasswordHasher, Type
from argon2.exceptions import VerificationError, InvalidHashError
from .config import Settings

COOKIE = 'lab4_session'


def make_hasher(settings: Settings):
    return PasswordHasher(time_cost=settings.argon2_time_cost, memory_cost=settings.argon2_memory_cost,
                          parallelism=settings.argon2_parallelism, type=Type.ID)


def verify_password(hasher, stored_hash: str, password: str) -> bool:
    try:
        return hasher.verify(stored_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def issue_token(user_id: int, settings: Settings):
    now = datetime.now(timezone.utc)
    return jwt.encode({'sub': str(user_id), 'iat': now, 'exp': now + timedelta(minutes=settings.session_minutes),
                       'iss': 'lab4-mac', 'aud': 'lab4-web'}, settings.secret_key, algorithm='HS256')


def token_user_id(token: str, settings: Settings):
    claims = jwt.decode(token, settings.secret_key, algorithms=['HS256'], issuer='lab4-mac', audience='lab4-web',
                        options={'require': ['sub', 'iat', 'exp', 'iss', 'aud']})
    return int(claims['sub'])
