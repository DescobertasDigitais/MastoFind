import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import mastofind

PROFILE = {
    "id": "123",
    "username": "exemplo",
    "acct": "exemplo@mastodon.social",
    "display_name": "Perfil de Exemplo",
    "url": "https://mastodon.social/@exemplo",
    "created_at": "2023-05-11T14:54:33.000Z",
    "last_status_at": "2026-12-01",
    "followers_count": 1234,
    "following_count": 56,
    "statuses_count": 789,
    "bot": False,
    "locked": False,
    "note": "<p>Olá, <strong>mundo</strong>.</p><p>Segunda linha.</p>",
    "fields": [
        {"name": "Site", "value": '<a href="https://example.com">example.com</a>'}
    ],
}


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def read(self):
        return json.dumps(self.payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class ParseAccountTests(unittest.TestCase):
    def test_plain_username_uses_default_instance(self):
        self.assertEqual(
            mastofind.parse_account("exemplo", "mastodon.social"),
            ("exemplo", "mastodon.social"),
        )

    def test_full_account(self):
        self.assertEqual(
            mastofind.parse_account("@exemplo@bolha.one", "mastodon.social"),
            ("exemplo", "bolha.one"),
        )

    def test_profile_url(self):
        self.assertEqual(
            mastofind.parse_account(
                "https://bolha.one/@exemplo", "mastodon.social"
            ),
            ("exemplo", "bolha.one"),
        )

    def test_invalid_instance(self):
        with self.assertRaises(mastofind.MastoFindError):
            mastofind.parse_account("exemplo@sem-ponto", "mastodon.social")


class LookupTests(unittest.TestCase):
    def test_lookup_returns_profile(self):
        with patch.object(
            mastofind.urllib.request,
            "urlopen",
            return_value=FakeResponse(PROFILE),
        ) as urlopen:
            profile = mastofind.lookup_account("exemplo", "mastodon.social", 5)
        self.assertEqual(profile["id"], "123")
        request = urlopen.call_args[0][0]
        self.assertIn("acct=exemplo%40mastodon.social", request.full_url)

    def test_lookup_not_found(self):
        error = urllib.error.HTTPError("url", 404, "not found", None, None)
        with patch.object(
            mastofind.urllib.request, "urlopen", side_effect=error
        ):
            with self.assertRaises(mastofind.MastoFindError):
                mastofind.lookup_account("ninguem", "mastodon.social", 5)


class OutputTests(unittest.TestCase):
    def test_html_to_text(self):
        self.assertEqual(
            mastofind.html_to_text(PROFILE["note"]),
            "Olá, mundo.\nSegunda linha.",
        )

    def test_main_prints_profile_and_saves_json(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "perfil.json")
            output = io.StringIO()
            with patch.object(
                mastofind, "lookup_account", return_value=PROFILE
            ), patch("sys.stdout", output):
                code = mastofind.main(["exemplo", "-o", path, "--no-color"])
            self.assertEqual(code, 0)
            self.assertIn("Perfil de Exemplo", output.getvalue())
            self.assertIn("1.234", output.getvalue())
            with open(path, encoding="utf-8") as file:
                self.assertEqual(json.load(file)["id"], "123")


if __name__ == "__main__":
    unittest.main()
