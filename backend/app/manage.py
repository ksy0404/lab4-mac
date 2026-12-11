import argparse
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from .config import Settings
from .models import LEVELS, User
from .audit import audit


def main():
    parser = argparse.ArgumentParser(description='Локальное администрирование уровней допуска (доверенный оператор Docker)')
    sub = parser.add_subparsers(dest='command', required=True)
    change = sub.add_parser('set-clearance')
    change.add_argument('login')
    change.add_argument('level', choices=LEVELS)
    args = parser.parse_args()
    engine = create_engine(Settings.from_env().database_url, hide_parameters=True)
    with Session(engine) as db:
        user = db.scalar(select(User).where(User.login == args.login))
        if user is None:
            parser.error('Пользователь не найден')
        old = user.clearance
        user.clearance = args.level
        db.commit()
        audit('clearance_changed', user_id=user.id, old_level=old, new_level=args.level)
        print(f'{args.login}: {old} -> {args.level}')
    engine.dispose()


if __name__ == '__main__':
    main()
