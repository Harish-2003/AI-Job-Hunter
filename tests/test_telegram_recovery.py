import io
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
import main


class TelegramRecoveryTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict('os.environ', {'TELEGRAM_BOT_TOKEN': 'test'})
        env.start()
        self.addCleanup(env.stop)

    @patch('main.time.sleep')
    @patch('main.request')
    def test_connection_reset_retries(self, request, sleep):
        request.side_effect = [URLError(ConnectionResetError()), {'ok': True, 'result': 42}]
        self.assertEqual(main.telegram('sendMessage', {}), 42)
        sleep.assert_called_once_with(1)

    @patch('main.time.sleep')
    @patch('main.request')
    def test_rate_limit(self, request, sleep):
        request.side_effect = [HTTPError('https://example.com', 429, 'rate', {}, io.BytesIO(b'{"parameters":{"retry_after":7}}')), {'ok': True, 'result': 42}]
        self.assertEqual(main.telegram('sendMessage', {}), 42)
        sleep.assert_called_once_with(7)

    @patch('main.time.sleep')
    @patch('main.request')
    def test_exhaustion(self, request, sleep):
        request.side_effect = URLError('offline')
        with self.assertRaisesRegex(RuntimeError, 'retries exhausted'):
            main.telegram('sendMessage', {})
        self.assertEqual(request.call_count, 4)

    @patch('main.time.sleep')
    @patch('main.request')
    def test_auth_not_retried(self, request, sleep):
        request.side_effect = HTTPError('https://example.com', 401, 'auth', {}, None)
        with self.assertRaisesRegex(RuntimeError, 'HTTP 401'):
            main.telegram('sendMessage', {})
        self.assertEqual(request.call_count, 1)
        sleep.assert_not_called()
