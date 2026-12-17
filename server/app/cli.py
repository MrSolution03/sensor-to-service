"""Owner tasks:  python -m app.cli users | reset-password EMAIL"""

import argparse
import getpass

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.db import get_engine
from app.models import AuthSession, ProgressItem, User
from app.security import hash_password


def users(db: Session) -> None:
    count = select(func.count()).where(ProgressItem.user_id == User.id).scalar_subquery()
    for user, items in db.execute(select(User, count).order_by(User.created_at)):
        print(f"{user.created_at:%Y-%m-%d}  {user.email}  {items} items")


def reset_password(db: Session, email: str) -> None:
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None:
        raise SystemExit("No account has that email.")
    password = getpass.getpass("New password (12 characters or more): ")
    if len(password) < 12:
        raise SystemExit("Too short. Nothing was changed.")
    user.password_hash = hash_password(password)
    db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
    db.commit()
    print("Password changed. The account is signed out on every device.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("users", help="list accounts")
    commands.add_parser("reset-password", help="set a new password").add_argument("email")
    args = parser.parse_args()
    with Session(get_engine()) as session:
        users(session) if args.command == "users" else reset_password(session, args.email)
