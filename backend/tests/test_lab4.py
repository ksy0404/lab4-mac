import json
from io import StringIO
import logging
import pytest
from argon2 import PasswordHasher
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.audit import JsonFormatter, logger
from app.models import User, can_read, LEVELS

CREDS = {'login': 'student_01', 'password': 'Study!Pass123'}


def sign_in(client):
    assert client.post('/api/register', json=CREDS).status_code == 201
    assert client.post('/api/login', json=CREDS).status_code == 200


def test_registration(client, engine):
    r = client.post('/api/register', json=CREDS)
    assert r.status_code == 201 and r.json()['clearance'] == 'public'
    with Session(engine) as db:
        user = db.scalar(select(User).where(User.login == CREDS['login']))
        assert user.created_at and user.password_hash.startswith('$argon2id$')
        assert user.password_hash != CREDS['password']
        assert PasswordHasher().verify(user.password_hash, CREDS['password'])
    assert 'password' not in r.text


def test_duplicate_login(client):
    assert client.post('/api/register', json=CREDS).status_code == 201
    assert client.post('/api/register', json=CREDS).status_code == 409


def test_weak_password(client):
    weak = 'weak-plaintext'
    r = client.post('/api/register', json={**CREDS, 'password': weak})
    assert r.status_code == 422 and weak not in r.text


def test_invalid_login(client):
    assert client.post('/api/register', json={**CREDS, 'login': 'a!'}).status_code == 422


def test_mac_allowed(client, grant):
    sign_in(client)
    grant(CREDS['login'], 'internal')
    for i in [1, 2]:
        r = client.get(f'/api/resources/{i}')
        assert r.status_code == 200 and r.json()['content']


def test_mac_denied(client, grant):
    sign_in(client)
    grant(CREDS['login'], 'internal')
    for i in [3, 4]:
        r = client.get(f'/api/resources/{i}')
        assert r.status_code == 403 and 'content' not in r.json()
    items = client.get('/api/resources').json()
    assert [i['allowed'] for i in items] == [True, True, False, False]
    assert all('content' not in i for i in items)


def test_unauthenticated(client):
    assert client.get('/api/resources').status_code == 401
    assert client.get('/api/resources/1').status_code == 401


def test_no_self_escalation(client):
    assert client.post('/api/register', json={**CREDS, 'clearance': 'secret'}).status_code == 422
    sign_in(client)
    assert client.get('/api/resources/4?clearance=secret', headers={'X-Clearance': 'secret'}).status_code == 403


def test_cookie_and_logout(client):
    assert client.post('/api/register', json=CREDS).status_code == 201
    r = client.post('/api/login', json=CREDS)
    assert 'httponly' in r.headers['set-cookie'].lower() and 'samesite=strict' in r.headers['set-cookie'].lower()
    assert client.get('/api/me').status_code == 200
    assert client.post('/api/logout').status_code == 200
    assert client.get('/api/me').status_code == 401


def test_tampered_session(client):
    sign_in(client)
    client.cookies.clear()
    client.cookies.set('lab4_session', 'forged.token.value')
    assert client.get('/api/resources/4').status_code == 401


def test_logs_without_raw_password(client):
    stream = StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    weak = 'weak-plaintext'
    try:
        client.post('/api/register', json=CREDS)
        client.post('/api/register', json=CREDS)
        client.post('/api/register', json={**CREDS, 'password': weak})
    finally:
        logger.removeHandler(handler)
    raw = stream.getvalue()
    assert CREDS['password'] not in raw and weak not in raw
    events = [json.loads(line) for line in raw.splitlines()]
    assert [event['event'] for event in events] == ['registration_success','registration_duplicate','registration_validation_failed']
    assert [event['level'] for event in events] == ['INFO','ERROR','ERROR']


def test_mac_matrix():
    for i, subject in enumerate(LEVELS):
        for j, resource in enumerate(LEVELS):
            assert can_read(subject, resource) == (i >= j)
    assert not can_read('unknown', 'public')
