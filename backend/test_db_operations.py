from backend.app.db.database import SessionLocal
from backend.app.db.models.user import User

import uuid


def test_database_operations():

    db = SessionLocal()

    test_email = f"test_{uuid.uuid4().hex[:8]}@cashflow.ai"

    try:

        # 1. INSERT
        user = User(
            name="Cashflow Test User",
            email=test_email,
            password_hash="dummy_test_hash"
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        print("\n1. INSERT SUCCESSFUL")
        print(user)

        user_id = user.id

        # 2. SELECT
        fetched_user = db.query(User).filter(
            User.id == user_id
        ).first()

        assert fetched_user is not None
        assert fetched_user.email == test_email

        print("\n2. SELECT SUCCESSFUL")
        print(fetched_user)

        # 3. UPDATE
        fetched_user.name = "Updated Test User"

        db.commit()
        db.refresh(fetched_user)

        assert fetched_user.name == "Updated Test User"

        print("\n3. UPDATE SUCCESSFUL")
        print(fetched_user.name)

        # 4. DELETE
        db.delete(fetched_user)
        db.commit()

        deleted_user = db.query(User).filter(
            User.id == user_id
        ).first()

        assert deleted_user is None

        print("\n4. DELETE SUCCESSFUL")

        print("\nALL DATABASE OPERATIONS PASSED!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    test_database_operations()