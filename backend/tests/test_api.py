"""
Basic API test suite.

Run with:
    cd backend
    python -m unittest discover -s tests -v
(or `pytest tests` if you have pytest installed)

Each test gets a fresh temp SQLite database so tests never touch your real
instance/portfolio.db and can run in any order.
"""
import os
import sys
import json
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

os.environ.setdefault("SECRET_KEY", "test-secret")
os.environ.setdefault("JWT_SECRET", "test-jwt-secret")
os.environ.setdefault("ADMIN_EMAIL", "admin@test.local")
os.environ.setdefault("ADMIN_PASSWORD", "TestPass123!")
os.environ.setdefault("CORS_ORIGINS", "*")

from app import create_app
from app.db import get_db
from app.config import Config
from app.utils.security import reset_rate_limits


class ApiTestCase(unittest.TestCase):
    def setUp(self):
        reset_rate_limits()
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")
        self.upload_dir = tempfile.mkdtemp()
        self.log_dir = tempfile.mkdtemp()

        db_path, upload_dir, log_dir = self.db_path, self.upload_dir, self.log_dir

        class TestConfig(Config):
            DATABASE_PATH = db_path
            UPLOAD_DIR = upload_dir
            LOG_DIR = log_dir
            TESTING = True

        self.app = create_app(config_class=TestConfig)
        self.client = self.app.test_client()

        with self.app.app_context():
            db = get_db()
            from werkzeug.security import generate_password_hash
            db.execute(
                "INSERT INTO admin_users (email, password_hash, name) VALUES (?, ?, ?)",
                ("admin@test.local", generate_password_hash("TestPass123!"), "Test Admin"),
            )
            db.commit()

    def tearDown(self):
        os.close(self.db_fd)
        os.unlink(self.db_path)

    def _login(self):
        resp = self.client.post(
            "/api/auth/login",
            json={"email": "admin@test.local", "password": "TestPass123!"},
        )
        self.assertEqual(resp.status_code, 200)
        return resp.get_json()["token"]

    def auth_headers(self):
        token = self._login()
        return {"Authorization": f"Bearer {token}"}

    # ---- health ----
    def test_health(self):
        resp = self.client.get("/api/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json()["status"], "ok")

    # ---- auth ----
    def test_login_success(self):
        resp = self.client.post(
            "/api/auth/login",
            json={"email": "admin@test.local", "password": "TestPass123!"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("token", resp.get_json())

    def test_login_wrong_password(self):
        resp = self.client.post(
            "/api/auth/login",
            json={"email": "admin@test.local", "password": "wrong"},
        )
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.get_json()["error"], "unauthorized")

    def test_login_missing_fields(self):
        resp = self.client.post("/api/auth/login", json={"email": "admin@test.local"})
        self.assertEqual(resp.status_code, 422)

    def test_login_rate_limited(self):
        for _ in range(8):
            self.client.post("/api/auth/login", json={"email": "x@x.com", "password": "wrong"})
        resp = self.client.post("/api/auth/login", json={"email": "x@x.com", "password": "wrong"})
        self.assertEqual(resp.status_code, 429)

    def test_me_requires_token(self):
        resp = self.client.get("/api/auth/me")
        self.assertEqual(resp.status_code, 401)

    def test_me_with_token(self):
        resp = self.client.get("/api/auth/me", headers=self.auth_headers())
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json()["user"]["email"], "admin@test.local")

    # ---- projects CRUD ----
    def test_project_crud_lifecycle(self):
        headers = self.auth_headers()

        # create requires auth
        resp = self.client.post("/api/projects", json={"title": "Demo", "summary": "A demo project"})
        self.assertEqual(resp.status_code, 401)

        # create
        resp = self.client.post(
            "/api/projects",
            json={"title": "Demo Project", "summary": "A demo project", "tech_stack": ["Flask", "SQLite"]},
            headers=headers,
        )
        self.assertEqual(resp.status_code, 201)
        created = resp.get_json()
        self.assertEqual(created["slug"], "demo-project")
        self.assertEqual(created["tech_stack"], ["Flask", "SQLite"])

        # duplicate slug -> conflict
        resp = self.client.post(
            "/api/projects", json={"title": "Demo Project", "summary": "dupe"}, headers=headers
        )
        self.assertEqual(resp.status_code, 409)

        # public list includes it
        resp = self.client.get("/api/projects")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.get_json()), 1)

        # update
        resp = self.client.put(
            f"/api/projects/{created['id']}", json={"summary": "Updated summary"}, headers=headers
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json()["summary"], "Updated summary")

        # delete
        resp = self.client.delete(f"/api/projects/{created['id']}", headers=headers)
        self.assertEqual(resp.status_code, 200)
        resp = self.client.get("/api/projects")
        self.assertEqual(len(resp.get_json()), 0)

    def test_project_validation_error(self):
        headers = self.auth_headers()
        resp = self.client.post("/api/projects", json={"title": ""}, headers=headers)
        self.assertEqual(resp.status_code, 422)

    def test_project_not_found(self):
        resp = self.client.get("/api/projects/does-not-exist")
        self.assertEqual(resp.status_code, 404)

    # ---- skills CRUD ----
    def test_skill_crud(self):
        headers = self.auth_headers()
        resp = self.client.post(
            "/api/skills", json={"category": "Backend", "name": "Python", "proficiency": 80}, headers=headers
        )
        self.assertEqual(resp.status_code, 201)
        skill_id = resp.get_json()["id"]

        resp = self.client.get("/api/skills")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("Backend", resp.get_json()["categories"])

        resp = self.client.put(
            f"/api/skills/{skill_id}",
            json={"category": "Backend", "name": "Python", "proficiency": 95},
            headers=headers,
        )
        self.assertEqual(resp.get_json()["proficiency"], 95)

        resp = self.client.delete(f"/api/skills/{skill_id}", headers=headers)
        self.assertEqual(resp.status_code, 200)

    def test_skill_invalid_proficiency(self):
        headers = self.auth_headers()
        resp = self.client.post(
            "/api/skills", json={"category": "Backend", "name": "Python", "proficiency": 150}, headers=headers
        )
        self.assertEqual(resp.status_code, 422)

    # ---- contact form ----
    def test_contact_submit_and_list(self):
        resp = self.client.post(
            "/api/contact",
            json={"name": "Jane Doe", "email": "jane@example.com", "message": "Hello, interested in working together."},
        )
        self.assertEqual(resp.status_code, 201)

        # public cannot list messages
        resp = self.client.get("/api/contact")
        self.assertEqual(resp.status_code, 401)

        # admin can
        resp = self.client.get("/api/contact", headers=self.auth_headers())
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.get_json()), 1)

    def test_contact_invalid_email(self):
        resp = self.client.post(
            "/api/contact",
            json={"name": "Jane", "email": "not-an-email", "message": "Hello there!"},
        )
        self.assertEqual(resp.status_code, 422)

    def test_contact_honeypot_silently_drops(self):
        resp = self.client.post(
            "/api/contact",
            json={"name": "Bot", "email": "bot@spam.com", "message": "buy now", "website": "http://spam.com"},
        )
        self.assertEqual(resp.status_code, 201)
        resp = self.client.get("/api/contact", headers=self.auth_headers())
        self.assertEqual(len(resp.get_json()), 0)

    def test_contact_rate_limited(self):
        for _ in range(5):
            self.client.post(
                "/api/contact",
                json={"name": "A", "email": "a@a.com", "message": "hello there testing"},
            )
        resp = self.client.post(
            "/api/contact",
            json={"name": "A", "email": "a@a.com", "message": "hello there testing"},
        )
        self.assertEqual(resp.status_code, 429)

    # ---- profile ----
    def test_profile_not_found_then_create(self):
        resp = self.client.get("/api/profile")
        self.assertEqual(resp.status_code, 404)

        headers = self.auth_headers()
        resp = self.client.put(
            "/api/profile",
            json={"full_name": "Test User", "role_title": "Developer"},
            headers=headers,
        )
        self.assertEqual(resp.status_code, 200)

        resp = self.client.get("/api/profile")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json()["full_name"], "Test User")

    # ---- uploads ----
    def test_upload_requires_auth(self):
        resp = self.client.post("/api/uploads", data={}, content_type="multipart/form-data")
        self.assertEqual(resp.status_code, 401)

    def test_upload_rejects_bad_extension(self):
        headers = self.auth_headers()
        data = {"file": (tempfile.NamedTemporaryFile(suffix=".exe"), "malware.exe")}
        resp = self.client.post("/api/uploads", data=data, headers=headers, content_type="multipart/form-data")
        self.assertEqual(resp.status_code, 422)

    def test_upload_accepts_image(self):
        headers = self.auth_headers()
        tmp = tempfile.NamedTemporaryFile(suffix=".jpg")
        tmp.write(b"fake-image-bytes")
        tmp.seek(0)
        data = {"file": (tmp, "photo.jpg")}
        resp = self.client.post("/api/uploads", data=data, headers=headers, content_type="multipart/form-data")
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(resp.get_json()["url"].startswith("/assets/uploads/"))

    # ---- security headers ----
    def test_security_headers_present(self):
        resp = self.client.get("/api/health")
        self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(resp.headers.get("X-Frame-Options"), "DENY")

    # ---- password change ----
    def test_change_password_success_and_relogin(self):
        headers = self.auth_headers()
        resp = self.client.patch(
            "/api/auth/password",
            json={"current_password": "TestPass123!", "new_password": "NewPass456!"},
            headers=headers,
        )
        self.assertEqual(resp.status_code, 200)

        # old password no longer works
        resp = self.client.post("/api/auth/login", json={"email": "admin@test.local", "password": "TestPass123!"})
        self.assertEqual(resp.status_code, 401)

        # new password works
        resp = self.client.post("/api/auth/login", json={"email": "admin@test.local", "password": "NewPass456!"})
        self.assertEqual(resp.status_code, 200)

    def test_change_password_wrong_current(self):
        headers = self.auth_headers()
        resp = self.client.patch(
            "/api/auth/password",
            json={"current_password": "wrong", "new_password": "NewPass456!"},
            headers=headers,
        )
        self.assertEqual(resp.status_code, 401)

    def test_change_password_too_short(self):
        headers = self.auth_headers()
        resp = self.client.patch(
            "/api/auth/password",
            json={"current_password": "TestPass123!", "new_password": "short"},
            headers=headers,
        )
        self.assertEqual(resp.status_code, 422)

    def test_change_password_requires_auth(self):
        resp = self.client.patch(
            "/api/auth/password", json={"current_password": "a", "new_password": "NewPass456!"}
        )
        self.assertEqual(resp.status_code, 401)

    # ---- draft / published projects ----
    def test_draft_project_hidden_from_public_visible_to_admin(self):
        headers = self.auth_headers()
        resp = self.client.post(
            "/api/projects",
            json={"title": "Secret WIP", "summary": "not ready yet", "is_published": False},
            headers=headers,
        )
        self.assertEqual(resp.status_code, 201)
        created = resp.get_json()
        self.assertFalse(created["is_published"])

        # public list excludes it
        resp = self.client.get("/api/projects")
        titles = [p["title"] for p in resp.get_json()]
        self.assertNotIn("Secret WIP", titles)

        # public detail 404s
        resp = self.client.get(f"/api/projects/{created['slug']}")
        self.assertEqual(resp.status_code, 404)

        # admin (with token) sees it in the list and detail
        resp = self.client.get("/api/projects", headers=headers)
        titles = [p["title"] for p in resp.get_json()]
        self.assertIn("Secret WIP", titles)
        resp = self.client.get(f"/api/projects/{created['slug']}", headers=headers)
        self.assertEqual(resp.status_code, 200)

    def test_partial_update_does_not_reset_featured_or_published(self):
        headers = self.auth_headers()
        resp = self.client.post(
            "/api/projects",
            json={"title": "Flagship", "summary": "s", "featured": True, "is_published": True},
            headers=headers,
        )
        created = resp.get_json()
        self.assertTrue(created["featured"])
        self.assertTrue(created["is_published"])

        # partial update touching only summary should NOT reset featured/is_published
        resp = self.client.put(
            f"/api/projects/{created['id']}", json={"summary": "updated only"}, headers=headers
        )
        self.assertEqual(resp.status_code, 200)
        updated = resp.get_json()
        self.assertTrue(updated["featured"])
        self.assertTrue(updated["is_published"])
        self.assertEqual(updated["summary"], "updated only")

    def test_partial_update_can_unpublish(self):
        headers = self.auth_headers()
        resp = self.client.post("/api/projects", json={"title": "Toggle Me", "summary": "s"}, headers=headers)
        created = resp.get_json()
        self.assertTrue(created["is_published"])

        resp = self.client.put(f"/api/projects/{created['id']}", json={"is_published": False}, headers=headers)
        self.assertFalse(resp.get_json()["is_published"])


if __name__ == "__main__":
    unittest.main()
