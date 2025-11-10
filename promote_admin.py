import sys
from database import DatabaseManager, User


def promote_user_to_admin(email: str) -> None:
    db = DatabaseManager('sqlite:///voting_system.db')
    session = db.get_session()
    try:
        user = session.query(User).filter_by(email=email).first()
        if not user:
            print(f'User not found: {email}')
            return
        user.role = 'admin'
        session.commit()
        print(f'User {email} promoted to admin.')
    finally:
        session.close()


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('Usage: python promote_admin.py <email>')
        sys.exit(1)
    promote_user_to_admin(sys.argv[1])



