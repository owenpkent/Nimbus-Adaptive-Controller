"""Browser login ``state`` binding in CloudClient, with no network, keyring or browser."""
import unittest
from unittest import mock
from urllib.parse import parse_qs, urlparse

from PySide6.QtCore import QCoreApplication

from src import cloud_client
from src.cloud_client import CloudClient


class OAuthStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def setUp(self):
        patches = [
            mock.patch.object(cloud_client, "_get_cache_dir", return_value=mock.MagicMock()),
            mock.patch.object(CloudClient, "_restore_session"),
            mock.patch.object(CloudClient, "_fetch_user"),
            mock.patch.object(CloudClient, "_store_tokens"),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.client = CloudClient(mock.Mock())
        self.addCleanup(self.client.shutdown)
        self.opened = []
        p = mock.patch("webbrowser.open", side_effect=lambda url: self.opened.append(url) or True)
        p.start()
        self.addCleanup(p.stop)

    def _login(self) -> str:
        self.client.login_with_browser("google")
        return parse_qs(urlparse(self.opened[-1]).query)["state"][0]

    @staticmethod
    def _callback(state=None) -> str:
        q = "access_token=AT&refresh_token=RT"
        if state is not None:
            q += "&state=" + state
        return "nimbus://auth/callback?" + q

    def _assert_untouched(self):
        self.assertIsNone(self.client._access_token)
        self.assertIsNone(self.client._refresh_token)
        self.client._store_tokens.assert_not_called()

    def test_url_carries_state_and_it_is_fresh(self):
        first = self._login()
        self.assertGreaterEqual(len(first), 32)
        self.assertNotEqual(first, self._login())

    def test_matching_state_accepted(self):
        state = self._login()
        self.assertTrue(self.client.handle_oauth_callback(self._callback(state)))
        self.assertEqual(self.client._access_token, "AT")
        self.assertEqual(self.client._refresh_token, "RT")
        self.client._store_tokens.assert_called_once()

    def test_missing_state_rejected(self):
        self._login()
        self.assertFalse(self.client.handle_oauth_callback(self._callback()))
        self._assert_untouched()

    def test_wrong_state_rejected(self):
        self._login()
        self.assertFalse(self.client.handle_oauth_callback(self._callback("not-the-state")))
        self._assert_untouched()

    def test_forged_callback_does_not_cancel_the_pending_login(self):
        state = self._login()
        self.assertFalse(self.client.handle_oauth_callback(self._callback("wrong")))
        self.assertFalse(self.client.handle_oauth_callback(self._callback()))
        self._assert_untouched()
        # The real callback still works after the forged ones.
        self.assertTrue(self.client.handle_oauth_callback(self._callback(state)))
        self.assertEqual(self.client._access_token, "AT")

    def test_state_in_query_and_tokens_in_fragment(self):
        # What an implicit-flow provider sends when the state rides on redirect_to.
        state = self._login()
        url = "nimbus://auth/callback?state=" + state + "#access_token=AT&refresh_token=RT"
        self.assertTrue(self.client.handle_oauth_callback(url))
        self.assertEqual(self.client._access_token, "AT")
        self.assertEqual(self.client._refresh_token, "RT")

    def test_everything_in_the_fragment(self):
        state = self._login()
        url = "nimbus://auth/callback#access_token=AT&refresh_token=RT&state=" + state
        self.assertTrue(self.client.handle_oauth_callback(url))
        self.assertEqual(self.client._access_token, "AT")

    def test_matching_state_without_tokens_keeps_the_login_pending(self):
        state = self._login()
        self.assertFalse(self.client.handle_oauth_callback("nimbus://auth/callback?state=" + state))
        self._assert_untouched()
        # The state was not spent on the incomplete callback.
        self.assertTrue(self.client.handle_oauth_callback(self._callback(state)))

    def test_reused_state_rejected(self):
        state = self._login()
        self.assertTrue(self.client.handle_oauth_callback(self._callback(state)))
        self.client._access_token = None
        self.client._refresh_token = None
        self.client._store_tokens.reset_mock()
        self.assertFalse(self.client.handle_oauth_callback(self._callback(state)))
        self._assert_untouched()

    def test_new_login_replaces_pending_state(self):
        old = self._login()
        self._login()
        self.assertFalse(self.client.handle_oauth_callback(self._callback(old)))
        self._assert_untouched()

    def test_expired_state_rejected(self):
        state = self._login()
        issued_at = self.client._oauth_state[1]
        with mock.patch("time.monotonic",
                        return_value=issued_at + cloud_client.OAUTH_STATE_TTL_S + 1):
            self.assertFalse(self.client.handle_oauth_callback(self._callback(state)))
        self._assert_untouched()

    def test_no_login_started_rejected(self):
        self.assertFalse(self.client.handle_oauth_callback(self._callback("anything")))
        self._assert_untouched()

    def test_state_not_logged(self):
        with self.assertLogs("src.cloud_client", level="DEBUG") as logs:
            state = self._login()
            self.client.handle_oauth_callback(self._callback("wrong"))
        self.assertNotIn(state, "\n".join(logs.output))
        self.assertNotIn("wrong", "\n".join(logs.output))

    def test_email_paths_do_not_use_state(self):
        resp = mock.Mock(status_code=401, text="no")
        fake_httpx = mock.Mock()
        fake_httpx.post.return_value = resp
        with mock.patch.dict("sys.modules", {"httpx": fake_httpx}):
            self.assertFalse(self.client.login_with_email("a@b.c", "pw"))
            self.assertFalse(self.client.signup_with_email("a@b.c", "pw"))
        self.assertIsNone(self.client._oauth_state)


if __name__ == "__main__":
    unittest.main()
