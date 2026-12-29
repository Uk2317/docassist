import json
import os
from unittest.mock import patch

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings


@override_settings(
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
)
class ApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(enforce_csrf_checks=True)

    def csrf(self, c):
        r = c.get("/api/status")
        self.assertEqual(r.status_code, 200)
        return r.json()["csrf_token"]

    def post(self, c, path, data, token):
        return c.post(
            path,
            json.dumps(data),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )

    def signup(self, name):
        c = Client(enforce_csrf_checks=True)
        token = self.csrf(c)
        r = self.post(
            c,
            "/api/register",
            {"username": name, "password": "Violet-river-forest-319"},
            token,
        )
        self.assertEqual(r.status_code, 201, r.content)
        return c, r.json()["csrf_token"]

    def test_csrf_auth_and_isolation(self):
        self.assertEqual(self.client.get("/api/documents").status_code, 401)
        self.assertEqual(self.post(self.client, "/api/login", {}, "").status_code, 403)
        c, token = self.signup("alice")
        f = SimpleUploadedFile(
            "note.txt",
            b"The maintenance window runs every Tuesday at nine PM.",
            content_type="text/plain",
        )
        r = c.post("/api/documents", {"file": f}, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(r.status_code, 201, r.content)
        doc = r.json()["id"]
        r = self.post(
            c, f"/api/documents/{doc}/ask", {"question": "When is maintenance?"}, token
        )
        self.assertEqual(r.status_code, 201, r.content)
        self.assertTrue(r.json()["sources"])
        self.assertEqual(r.json()["mode"], "retrieval")
        other, _ = self.signup("bob")
        self.assertEqual(other.get(f"/api/documents/{doc}").status_code, 404)
        self.assertEqual(
            c.delete(f"/api/documents/{doc}", HTTP_X_CSRFTOKEN=token).status_code, 200
        )

    def test_registration_and_validation(self):
        token = self.csrf(self.client)
        r = self.post(
            self.client,
            "/api/register",
            {"username": "alice", "password": "123"},
            token,
        )
        self.assertEqual(r.status_code, 400)
        c, token = self.signup("charlie")
        f = SimpleUploadedFile("bad.exe", b"text")
        self.assertEqual(
            c.post("/api/documents", {"file": f}, HTTP_X_CSRFTOKEN=token).status_code,
            400,
        )

    @patch("documents.views.requests.post")
    def test_llm_call_is_server_side(self, post):
        c, token = self.signup("dana")
        f = SimpleUploadedFile("test.txt", b"The project uses Django and Python.")
        doc = c.post("/api/documents", {"file": f}, HTTP_X_CSRFTOKEN=token).json()["id"]
        post.return_value.json.return_value = {
            "choices": [{"message": {"content": "It uses Django. [1]"}}]
        }
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            r = self.post(
                c,
                f"/api/documents/{doc}/ask",
                {"question": "What framework does the project use?"},
                token,
            )
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["mode"], "generated")
        self.assertNotIn("test-key", r.content.decode())

    @patch("documents.views.requests.post")
    def test_daily_generation_limit(self, post):
        c, token = self.signup("eve")
        f = SimpleUploadedFile("test.txt", b"The project uses Django and Python.")
        doc = c.post("/api/documents", {"file": f}, HTTP_X_CSRFTOKEN=token).json()["id"]
        post.return_value.json.return_value = {
            "choices": [{"message": {"content": "It uses Django. [1]"}}]
        }
        with patch.dict(
            os.environ,
            {
                "OPENAI_API_KEY": "test-key",
                "LLM_DAILY_USER_LIMIT": "1",
                "LLM_DAILY_GLOBAL_LIMIT": "3",
            },
        ):
            first = self.post(
                c,
                f"/api/documents/{doc}/ask",
                {"question": "Which framework does the project use?"},
                token,
            )
            second = self.post(
                c,
                f"/api/documents/{doc}/ask",
                {"question": "Which framework does the project use?"},
                token,
            )
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 429)
        self.assertEqual(post.call_count, 1)


class RetrievalTests(TestCase):
    def test_chunks_overlap_and_normalize_whitespace(self):
        from .retrieval import split_text

        self.assertEqual(
            split_text("abc  def\nghi", size=7, overlap=3), ["abc def", "def ghi"]
        )

    def test_invalid_chunk_settings_are_rejected(self):
        from .retrieval import split_text

        with self.assertRaises(ValueError):
            split_text("sample", size=5, overlap=5)

    def test_ranking_finds_relevant_passage(self):
        from types import SimpleNamespace

        from .retrieval import rank_passages

        chunks = [
            SimpleNamespace(content="The team meets on Tuesday morning.", page=1),
            SimpleNamespace(
                content="Employees receive thirty days annual leave.", page=2
            ),
        ]
        result = rank_passages(chunks, "How many days of annual leave?")
        self.assertEqual(result[0]["page"], 2)
        self.assertIn("annual leave", result[0]["excerpt"])
