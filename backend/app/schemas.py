import re
import string
from pydantic import BaseModel, ConfigDict, Field, field_validator

LOGIN = re.compile(r'[A-Za-z0-9._-]{3,32}')


class Credentials(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    login: str = Field(max_length=32)
    password: str = Field(min_length=1, max_length=128, repr=False)


class Registration(Credentials):
    @field_validator('login')
    @classmethod
    def valid_login(cls, v):
        if not LOGIN.fullmatch(v):
            raise ValueError('Логин: 3–32 символа, латиница, цифры, точка, дефис или подчёркивание')
        return v

    @field_validator('password')
    @classmethod
    def valid_password(cls, v):
        if not (len(v) >= 8 and any(c.isupper() for c in v) and any(c.islower() for c in v)
                and any(c.isdecimal() for c in v) and any(c in string.punctuation for c in v)):
            raise ValueError('Пароль: минимум 8 символов, верхний и нижний регистр, цифра и спецсимвол')
        return v
