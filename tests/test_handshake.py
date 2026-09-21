import unittest
from unittest.mock import MagicMock, patch
from ws_client import WebSocketManager
from ui import AppUI
from utilities import DEFAULT_COMMANDS

class TestHandshake(unittest.TestCase):

    def setUp(self):
        self.logger = MagicMock()
        self.ws_manager = WebSocketManager(logger=self.logger)
        self.app_ui = AppUI()
        self.app_ui.ws_manager = self.ws_manager

    def test_handshake_in_default_commands(self):
        handshake_command = next((cmd for cmd in DEFAULT_COMMANDS if cmd['name'] == 'Handshake'), None)
        self.assertIsNotNone(handshake_command, "Handshake command not found in DEFAULT_COMMANDS")
        self.assertIn('clientId', handshake_command['payload'])
        self.assertIn('token', handshake_command['payload'])

    @patch('ws_client.WebSocketApp')
    def test_automatic_handshake_on_connect(self, MockWebSocketApp):
        mock_ws_app = MockWebSocketApp.return_value
        self.ws_manager.connect("ws://test")
        self.ws_manager._on_open(mock_ws_app)
        self.logger.log.assert_any_call("WebSocket connected.")
        self.logger.log.assert_any_call("Sent WebSocket message: {\"action\": \"handshake\", \"clientId\": \"replace-client-id\", \"token\": \"replace-token\", \"capabilities\": [\"feature1\", \"feature2\"]}")

    @patch('ws_client.WebSocketApp')
    def test_logging_handshake_response(self, MockWebSocketApp):
        mock_ws_app = MockWebSocketApp.return_value
        self.ws_manager.connect("ws://test")
        self.ws_manager._on_message(mock_ws_app, '{"action": "handshake_response"}')
        self.logger.log.assert_any_call("Handshake response received.")

    def test_manual_handshake_trigger(self):
        with patch.object(self.ws_manager, 'send_json') as mock_send_json:
            self.app_ui.send_handshake()
            mock_send_json.assert_called_once_with({
                "action": "handshake",
                "clientId": "replace-client-id",
                "token": "replace-token",
                "capabilities": ["feature1", "feature2"]
            })

    def test_dynamic_field_configuration(self):
        handshake_command = next((cmd for cmd in DEFAULT_COMMANDS if cmd['name'] == 'Handshake'), None)
        self.assertEqual(handshake_command['payload']['clientId'], "replace-client-id")
        self.assertEqual(handshake_command['payload']['token'], "replace-token")

if __name__ == "__main__":
    unittest.main()