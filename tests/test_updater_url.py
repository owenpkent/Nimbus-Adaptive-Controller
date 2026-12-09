"""The update manifest's download URL validator (pure function, no Qt app, no network)."""
import unittest

from src.updater import DEFAULT_DOWNLOAD_URL, is_safe_download_url


class DownloadUrlTests(unittest.TestCase):
    def test_accepts_known_good(self):
        for url in (
            DEFAULT_DOWNLOAD_URL,
            "https://nimbus.app/download",
            "https://www.nimbus.app/",
            "https://NIMBUS.app/download",
            "https://github.com/owenpkent/Nimbus-Adaptive-Controller/releases/tag/v1.2.3",
            "https://github.com/OwenPKent/nimbus-adaptive-controller/releases/latest",
        ):
            self.assertTrue(is_safe_download_url(url), url)

    def test_rejects_bad_urls(self):
        for url in (
            "http://nimbus.app/download",
            "file:///C:/Windows/System32/calc.exe",
            "javascript:alert(1)",
            "nimbus://auth/callback",
            "ms-msdt:/id PCWDiagnostic",
            "https://example.com/download",
            "https://github.com.evil.example/owenpkent/Nimbus-Adaptive-Controller/releases/latest",
            "https://nimbus.app.evil.example/download",
            "https://github.com@evil.example/owenpkent/Nimbus-Adaptive-Controller/releases/latest",
            "https://user:pw@nimbus.app/download",
            "https://github.com/someoneelse/other-repo/releases/latest",
            "https://github.com/owenpkent/Nimbus-Adaptive-Controller-evil/releases/latest",
            "https://github.com/",
            # Dot segments a browser would resolve out of the repository.
            "https://github.com/owenpkent/Nimbus-Adaptive-Controller/../../someoneelse/other-repo/releases",
            "https://github.com/owenpkent/Nimbus-Adaptive-Controller/%2e%2e/%2E%2E/someoneelse/other-repo",
            "https://github.com/owenpkent/Nimbus-Adaptive-Controller/./releases",
            "https://nimbus.app:8443/download",
            "https://nimbus.app\\@evil.example/",
            "",
            "//nimbus.app/download",
        ):
            self.assertFalse(is_safe_download_url(url), url)

    def test_rejects_non_strings(self):
        for value in (None, 0, 1.5, b"https://nimbus.app/", ["https://nimbus.app/"], {}):
            self.assertFalse(is_safe_download_url(value), repr(value))


if __name__ == "__main__":
    unittest.main()
