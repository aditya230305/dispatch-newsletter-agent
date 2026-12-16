import json
import os
import unittest
from unittest.mock import patch, Mock
from app import app
from agent import GOAL, run_newsletter_agent


def response(payload):
    reply = Mock(status_code=200)
    reply.json.return_value = {"candidates": [{"content": {"parts": [{"text": json.dumps(payload)}]}}]}
    return reply


def articles():
    return [dict(title=f"AI agent {i}", url=f"https://example.org/{i}", date="2026-12-15",
                 excerpt="An agent completes a controlled task with human oversight.", age=1)
            for i in range(6)]


@patch.dict(os.environ, {"GEMINI_API_KEY": "test-only"})
@patch("agent.fetch", return_value=articles())
class TestAgent(unittest.TestCase):
    @patch("agent.requests.post")
    @patch("agent.Path.write_text")
    def test_review_and_approval(self, save, post, fetch):
        stories = [dict(id=i, summary=row["excerpt"]) for i,row in enumerate(articles())]
        post.side_effect = [
            response(dict(topic="AI agents", terms=["agent"])),
            response(dict(subject="Draft", stories=stories)),
            response(dict(subject="Revised", stories=stories, critique="Updated subject.")),
        ]
        client = app.test_client()
        draft = client.post("/run", json=dict(goal=GOAL, human=True)).get_json()
        self.assertEqual(draft["subject"], "Revised")
        self.assertEqual(draft["html"].count("href="), 6)
        self.assertEqual(post.call_count, 3)
        self.assertIn("generativelanguage.googleapis.com", post.call_args.args[0])
        self.assertEqual(client.post("/approve", json={"ticket":"fake"}).status_code, 400)
        save.assert_not_called()
        approved = client.post("/approve", json={"ticket":draft["ticket"]})
        self.assertEqual(approved.json["status"], "Simulated send")
        self.assertEqual(len(draft["stories"]), 6)
        self.assertEqual(approved.json["stories"], draft["stories"])
        save.assert_called_once_with(draft["html"], encoding="utf8")

    @patch("agent.Path.write_text")
    def test_autonomous(self, save, fetch):
        result = run_newsletter_agent(GOAL, ai=False)
        self.assertEqual(result["status"], "Simulated send")
        save.assert_called_once()

    @patch("agent.requests.post", return_value=Mock(status_code=429))
    def test_quota(self, post, fetch):
        result = run_newsletter_agent(GOAL, human=True)
        self.assertIn("quota reached", result["log"][0])
        self.assertEqual(post.call_count, 1)
        self.assertEqual(result["status"], "Awaiting approval")
        self.assertEqual(result["html"].count("href="), 6)

    @patch("agent.requests.post")
    def test_review_timeout_preserves_draft(self, post, fetch):
        import requests
        post.side_effect = [
            response(dict(topic="AI agents", terms=["agent"])),
            response(dict(subject="Original", stories=[dict(id=i, summary=a["excerpt"]) for i,a in enumerate(articles())])),
            requests.Timeout(),
        ]
        result = run_newsletter_agent(GOAL, human=True)
        self.assertEqual(result["subject"], "Original")
        self.assertIn("Gemini timeout", " ".join(result["log"]))

    @patch("agent.requests.post")
    def test_secondary_model(self, post, fetch):
        import requests
        from agent import plan
        post.side_effect = [
            requests.HTTPError(response=Mock(status_code=503)),
            response(dict(topic="AI agents", terms=["agent"])),
        ]
        result = plan(dict(goal=GOAL, ai=True))
        self.assertIn("gemini-3.1-flash-lite", post.call_args.args[0])
        self.assertIn("503", result["log"][0])

    def test_insufficient_sources(self, fetch):
        fetch.return_value = articles()[:4]
        with self.assertRaisesRegex(ValueError, "Found 4"):
            run_newsletter_agent(GOAL, ai=False)


class TestCoverage(unittest.TestCase):
    @patch("agent.fetch")
    def test_crypto_goal(self, fetch):
        from sources import CRYPTO
        goal = "Create a weekly newsletter on latest crypto trends and bitcoin"
        fetch.side_effect = lambda url: [
            dict(row, title=f"Bitcoin report {i}") for i, row in enumerate(articles())
        ] if url in CRYPTO else []
        issue = run_newsletter_agent(goal, human=True, ai=False)
        self.assertEqual(len(issue["stories"]), 6)
        self.assertTrue(all("Bitcoin" in item["title"] for item in issue["stories"]))
        self.assertNotIn("trends", issue["terms"])

    @patch("agent.fetch")
    def test_unlisted_topic(self, fetch):
        from urllib.parse import parse_qs, urlsplit

        def search(url):
            if not url.startswith("https://news.google.com/"):
                return []
            query = parse_qs(urlsplit(url).query)["q"][0]
            if query != "Ceramic Glazing when:7d":
                return []
            return [dict(row, title=f"Ceramic glazing exhibit {i}") for i,row in enumerate(articles())]

        fetch.side_effect = search
        issue = run_newsletter_agent("Create a weekly newsletter on ceramic glazing", human=True, ai=False)
        self.assertEqual(len(issue["stories"]), 6)
