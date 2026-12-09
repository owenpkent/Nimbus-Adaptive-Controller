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
            "https://github.com/owenpkent/Nimbus-Adaptive-Controller/releases",
            "https://github.com/owenpkent/Nimbus-Adaptive-Controller/releases/download/v1.4.3/Nimbus-Setup.exe",
            "https://nimbus.app:443/download?from=app#latest",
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
            # Under the repository but outside its releases pages: raw files at
            # any commit (a fork's commit included) and issue attachments.
            "https://github.com/owenpkent/Nimbus-Adaptive-Controller",
            "https://github.com/owenpkent/Nimbus-Adaptive-Controller/raw/0123abc/Setup.exe",
            "https://github.com/owenpkent/Nimbus-Adaptive-Controller/files/123/Setup.zip",
            "https://github.com/owenpkent/Nimbus-Adaptive-Controller/releases-evil/x",
            "https://github.com/owenpkent/Nimbus-Adaptive-Controller/releases;x/../../raw/x",
            "https://github.com/owenpkent/Nimbus-Adaptive-Controller;-evil/releases/latest",
            "https://github.com/owenpkent/Nimbus-Adaptive-Controller/releases/..%2f..%2fraw/x",
            # Control characters, spaces and anything outside ASCII.
            "https://nimbus.app/a\x00b",
            "\x01https://nimbus.app/",
            "https://nimbus.app/\x7f",
            " https://nimbus.app/download",
            "https://nimbus.app/download\n",
            "https://nimbus.app/a b",
            "https://nіmbus.app/download",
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
