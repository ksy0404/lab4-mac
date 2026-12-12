from contextlib import asynccontextmanager
import jwt
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from .audit import audit
from .config import Settings
from .models import Resource, User, can_read
from .schemas import Credentials, Registration
from .security import COOKIE, issue_token, make_hasher, token_user_id, verify_password


def create_app(settings: Settings, engine=None):
    own_engine = engine is None
    if own_engine:
        engine = create_engine(settings.database_url, pool_pre_ping=True, hide_parameters=True)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    hasher = make_hasher(settings)
    dummy_hash = hasher.hash('Dummy password only for timing!123')

    @asynccontextmanager
    async def lifespan(_app):
        yield
        if own_engine:
            engine.dispose()

    app = FastAPI(title='Лабораторная № 4 — MAC', version='1.0.0', lifespan=lifespan)

    def db_session():
        with session_factory() as db:
            yield db

    def current_user(request: Request, db: Session = Depends(db_session)):
        token = request.cookies.get(COOKIE)
        if not token:
            raise HTTPException(401, 'Необходимо войти в систему')
        try:
            uid = token_user_id(token, settings)
        except (jwt.PyJWTError, ValueError, TypeError):
            raise HTTPException(401, 'Сессия недействительна или истекла') from None
        user = db.get(User, uid)
        if user is None:
            raise HTTPException(401, 'Пользователь не найден')
        return user

    @app.middleware('http')
    async def no_cache(request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith('/api/'):
            response.headers['Cache-Control'] = 'no-store'
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        # Never serialize exc.errors(): Pydantic may include the raw password in input.
        fields = {e['loc'][-1] for e in exc.errors() if e.get('loc')}
        messages = []
        if 'login' in fields:
            messages.append('Логин: 3–32 символа, латиница, цифры, точка, дефис или подчёркивание')
        if 'password' in fields:
            messages.append('Пароль: 8–128 символов, верхний и нижний регистр, цифра и спецсимвол')
        if not messages:
            messages.append('Некорректный запрос или недопустимые поля')
        audit('registration_validation_failed' if request.url.path == '/api/register' else 'validation_failed', error=True, status=422)
        return JSONResponse(status_code=422, content={'detail': '; '.join(messages)})

    @app.exception_handler(SQLAlchemyError)
    async def database_error(_request, _exc):
        audit('database_error', error=True, status=500)
        return JSONResponse(status_code=500, content={'detail': 'Ошибка базы данных'})

    @app.get('/api/health')
    def health(db: Session = Depends(db_session)):
        db.execute(text('SELECT 1'))
        return {'status': 'ok'}

    @app.post('/api/register', status_code=201)
    def register(data: Registration, db: Session = Depends(db_session)):
        if db.scalar(select(User.id).where(User.login == data.login)) is not None:
            audit('registration_duplicate', error=True, status=409)
            raise HTTPException(409, 'Логин уже занят')
        user = User(login=data.login, password_hash=hasher.hash(data.password), clearance='public')
        db.add(user)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            if db.scalar(select(User.id).where(User.login == data.login)) is not None:
                audit('registration_duplicate', error=True, status=409)
                raise HTTPException(409, 'Логин уже занят') from None
            raise
        audit('registration_success', user_id=user.id, status=201)
        return {'message': 'Пользователь создан', 'id': user.id, 'clearance': user.clearance}

    @app.post('/api/login')
    def login(data: Credentials, response: Response, db: Session = Depends(db_session)):
        user = db.scalar(select(User).where(User.login == data.login))
        valid = verify_password(hasher, user.password_hash if user else dummy_hash, data.password)
        if user is None or not valid:
            audit('login_failed', error=True, status=401)
            raise HTTPException(401, 'Неверный логин или пароль')
        if hasher.check_needs_rehash(user.password_hash):
            user.password_hash = hasher.hash(data.password)
            db.commit()
        response.set_cookie(COOKIE, issue_token(user.id, settings), max_age=settings.session_minutes * 60,
                            httponly=True, secure=settings.session_secure, samesite='strict', path=settings.cookie_path)
        audit('login_success', user_id=user.id, status=200)
        return {'id': user.id, 'login': user.login, 'clearance': user.clearance}

    @app.post('/api/logout')
    def logout(response: Response):
        response.delete_cookie(COOKIE, path=settings.cookie_path, secure=settings.session_secure, httponly=True, samesite='strict')
        return {'message': 'Вы вышли из системы'}

    @app.get('/api/me')
    def me(user: User = Depends(current_user)):
        return {'id': user.id, 'login': user.login, 'clearance': user.clearance}

    @app.get('/api/resources')
    def list_resources(user: User = Depends(current_user), db: Session = Depends(db_session)):
        rows = db.execute(select(Resource.id, Resource.title, Resource.classification).order_by(Resource.id)).all()
        return [{'id': row.id, 'title': row.title, 'classification': row.classification,
                 'allowed': can_read(user.clearance, row.classification)} for row in rows]

    @app.get('/api/resources/{resource_id}')
    def read_resource(resource_id: int, user: User = Depends(current_user), db: Session = Depends(db_session)):
        # Check only metadata before retrieving the protected content.
        row = db.execute(select(Resource.id, Resource.title, Resource.classification).where(Resource.id == resource_id)).one_or_none()
        if row is None:
            raise HTTPException(404, 'Ресурс не найден')
        if not can_read(user.clearance, row.classification):
            audit('mac_access_denied', error=True, user_id=user.id, resource_id=resource_id, status=403)
            raise HTTPException(403, 'Отказано: недостаточный уровень допуска')
        content = db.scalar(select(Resource.content).where(Resource.id == resource_id))
        audit('mac_access_granted', user_id=user.id, resource_id=resource_id, status=200)
        return {'id': row.id, 'title': row.title, 'classification': row.classification, 'content': content}

    return app


def production_app():
    return create_app(Settings.from_env())
