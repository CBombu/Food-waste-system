"""Unit and API tests for store owner authentication and scrypt password hashing."""

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from backend.app import app
from backend.auth import hash_password, verify_password
from backend.database import Base, get_db
from backend.models import OwnerAccount
from backend.seed_db import seed_default_owner


class TestOwnerAuthentication(unittest.TestCase):
    """Verify salted scrypt password storage, token issuance, and protected owner routes."""

    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.db_path = Path(self.tmpdir.name) / "test_auth.db"
        self.engine = create_engine(
            f"sqlite:///{self.db_path}",
            connect_args={"check_same_thread": False},
        )
        self.addCleanup(self.engine.dispose)

        @event.listens_for(self.engine, "connect")
        def _fk_on(dbapi_conn, _rec):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)

        with self.SessionLocal() as db:
            seed_default_owner(db)

        def override_get_db():
            db = self.SessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.addCleanup(app.dependency_overrides.clear)

    def test_password_hash_is_salted_scrypt_and_never_plaintext(self) -> None:
        h1 = hash_password("supersecret")
        h2 = hash_password("supersecret")
        self.assertTrue(h1.startswith("scrypt$"))
        self.assertNotIn("supersecret", h1)
        self.assertNotEqual(h1, h2)
        self.assertTrue(verify_password("supersecret", h1))
        self.assertFalse(verify_password("wrongpassword", h1))

        with self.SessionLocal() as db:
            owner = db.query(OwnerAccount).filter(OwnerAccount.username == "owner").first()
            self.assertIsNotNone(owner)
            self.assertTrue(owner.password_hash.startswith("scrypt$"))
            self.assertNotEqual(owner.password_hash, "owner123")

    def test_login_register_me_and_protected_owner_summary(self) -> None:
        with TestClient(app) as client:
            # Protected route must reject unauthenticated calls
            unauth = client.get("/auth/me")
            self.assertEqual(unauth.status_code, 401)
            unauth_summary = client.get("/owner/summary")
            self.assertEqual(unauth_summary.status_code, 401)

            # Wrong password fails cleanly with 401
            bad_login = client.post(
                "/auth/login",
                json={"username": "owner", "password": "wrong-password"},
            )
            self.assertEqual(bad_login.status_code, 401)

            # Seeded owner login succeeds and returns signed bearer token
            good_login = client.post(
                "/auth/login",
                json={"username": "owner", "password": "owner123"},
            )
            self.assertEqual(good_login.status_code, 200)
            body = good_login.json()
            self.assertEqual(body["token_type"], "bearer")
            self.assertEqual(body["owner"]["username"], "owner")
            self.assertNotIn("password_hash", body["owner"])
            headers = {"Authorization": f"Bearer {body['access_token']}"}

            # /auth/me and /owner/summary succeed with token
            me_resp = client.get("/auth/me", headers=headers)
            self.assertEqual(me_resp.status_code, 200)
            self.assertEqual(me_resp.json()["username"], "owner")

            summary_resp = client.get("/owner/summary", headers=headers)
            self.assertEqual(summary_resp.status_code, 200)
            self.assertEqual(summary_resp.json()["owner"], "owner")

            # Authenticated owner can register a second owner account, hashed on save
            reg_resp = client.post(
                "/auth/register",
                headers=headers,
                json={
                    "username": "manager2",
                    "full_name": "Kandy Store Manager [SIMULATED]",
                    "password": "kandy_secure_pw",
                },
            )
            self.assertEqual(reg_resp.status_code, 201)
            login2 = client.post(
                "/auth/login",
                json={"username": "manager2", "password": "kandy_secure_pw"},
            )
            self.assertEqual(login2.status_code, 200)


if __name__ == "__main__":
    unittest.main()
