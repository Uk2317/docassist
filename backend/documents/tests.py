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

    @patch("documents.views.requests.post")
    def test_paraphrased_question_uses_full_short_document(self, post):
        c, token = self.signup("frank")
        uploaded = SimpleUploadedFile(
            "policy.txt", b"Employees receive thirty days of annual leave."
        )
        response = c.post("/api/documents", {"file": uploaded}, HTTP_X_CSRFTOKEN=token)
        doc_id = response.json()["id"]
        post.return_value.json.return_value = {
            "choices": [{"message": {"content": "Thirty days. [1]"}}]
        }
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            result = self.post(
                c,
                f"/api/documents/{doc_id}/ask",
                {"question": "How much vacation can workers take?"},
                token,
            )
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.json()["mode"], "generated")
        messages = post.call_args.kwargs["json"]["messages"]
        self.assertIn("thirty days of annual leave", messages[1]["content"])
        self.assertIn("How much vacation", messages[1]["content"])

    @patch("documents.views.requests.post")
    def test_long_document_answer_discloses_partial_context(self, post):
        c, token = self.signup("grace")
        text = (
            "This project contains important details about technology. " * 220
        ).encode()
        response = c.post(
            "/api/documents",
            {"file": SimpleUploadedFile("long.txt", text)},
            HTTP_X_CSRFTOKEN=token,
        )
        doc_id = response.json()["id"]
        post.return_value.json.return_value = {
            "choices": [{"message": {"content": "A technical document. [1]"}}]
        }
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            result = self.post(
                c,
                f"/api/documents/{doc_id}/ask",
                {"question": "What is written?"},
                token,
            )
        self.assertEqual(result.status_code, 201)
        self.assertIn("may omit details", result.json()["answer"])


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
        self.assertEqual([source["page"] for source in result], [1, 2])
        self.assertIn("annual leave", result[1]["excerpt"])

    def test_document_overview_selects_every_short_document_passage(self):
        from types import SimpleNamespace

        from .retrieval import rank_passages

        chunks = [
            SimpleNamespace(content=f"Unique passage {i}", page=i) for i in range(1, 5)
        ]
        for question in (
            "summarize document",
            "what it written tell me",
            "main topics",
        ):
            with self.subTest(question=question):
                self.assertEqual(len(rank_passages(chunks, question)), 4)

    def test_long_document_overview_samples_start_and_end(self):
        from types import SimpleNamespace

        from .retrieval import rank_passages

        chunks = [SimpleNamespace(content=f"Passage {i}", page=i) for i in range(1, 11)]
        sources = rank_passages(chunks, "summarize this document")
        self.assertEqual(len(sources), 8)
        self.assertEqual(sources[0]["page"], 1)
        self.assertEqual(sources[-1]["page"], 10)

    def test_unrelated_specific_question_is_not_treated_as_overview(self):
        from types import SimpleNamespace

        from .retrieval import rank_passages

        chunks = [SimpleNamespace(content="The library closes on Sunday", page=1)]
        sources = rank_passages(chunks, "How much does a ticket cost?")
        self.assertEqual(len(sources), 1)
        self.assertIn("library", sources[0]["excerpt"])
