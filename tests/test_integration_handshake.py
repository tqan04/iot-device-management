"""Integration tests for handshake feature - auto-send and manual trigger."""

import json
import time
from unittest.mock import Mock, MagicMock, patch, ANY
import pytest
from ws_client import WebSocketManager
from utilities import DEFAULT_COMMANDS


class TestAutoHandshakeOnConnection:
    """Test automatic handshake on WebSocket connection."""

    def test_handshake_auto_sent_on_connection(self, mock_logger):
        """Verify handshake is automatically sent when connection opens."""
        manager = WebSocketManager(mock_logger)
        
        # Simulate connection opening
        with patch.object(manager, 'send_json') as mock_send:
            manager._on_open(None)
            
            # send_handshake should be called from _on_open
            assert manager.handshake_sent is True

    def test_handshake_payload_sent_immediately(self, mock_logger):
        """Verify handshake payload is sent immediately on connection."""
        manager = WebSocketManager(mock_logger)
        
        with patch.object(manager, 'send_json') as mock_send:
            manager.connected = True
            manager.send_handshake()
            
            # Verify send_json was called with correct payload
            assert mock_send.called
            payload = mock_send.call_args[0][0]
            assert payload["action"] == "handshake"

    def test_connection_sequence(self, mock_logger):
        """Verify complete connection sequence triggers handshake."""
        manager = WebSocketManager(mock_logger)
        
        # Before connection
        assert manager.connected is False
        assert manager.handshake_sent is False
        
        # Simulate connection
        with patch.object(manager, 'send_json'):
            manager._on_open(None)
            
            # After connection
            assert manager.connected is True
            assert manager.handshake_sent is True


class TestManualHandshakeTrigger:
    """Test manual handshake trigger via DEFAULT_COMMANDS selection."""

    def test_handshake_in_default_commands(self):
        """Verify handshake is available in DEFAULT_COMMANDS."""
        handshake_cmd = DEFAULT_COMMANDS[5]
        assert handshake_cmd["name"] == "Handshake"

    def test_manual_handshake_payload_structure(self):
        """Verify manually triggered handshake has correct payload structure."""
        handshake_cmd = DEFAULT_COMMANDS[5]
        payload = handshake_cmd["payload"]
        
        required_fields = ["action", "client_id", "protocol_version", "capabilities", "timestamp"]
        for field in required_fields:
            assert field in payload

    def test_manual_handshake_can_be_parsed(self):
        """Verify manually triggered handshake payload is valid JSON."""
        handshake_cmd = DEFAULT_COMMANDS[5]
        payload = handshake_cmd["payload"]
        
        # Should be JSON serializable
        json_str = json.dumps(payload)
        parsed = json.loads(json_str)
        assert parsed["action"] == "handshake"

    def test_manual_trigger_via_send_json(self, mock_logger):
        """Verify manual handshake can be sent via send_json."""
        manager = WebSocketManager(mock_logger)
        manager.connected = True
        manager.ws_app = MagicMock()
        
        # Get handshake payload from DEFAULT_COMMANDS
        handshake_payload = DEFAULT_COMMANDS[5]["payload"]
        
        with patch.object(manager.ws_app, 'send'):
            manager.send_json(handshake_payload)
            assert manager.ws_app.send.called


class TestHandshakeResponseHandling:
    """Test server handshake response handling."""

    def test_handshake_response_detected(self, mock_logger):
        """Verify handshake responses are detected and logged."""
        manager = WebSocketManager(mock_logger)
        
        response = json.dumps({
            "action": "handshake",
            "server_id": "server-v1",
            "status": "ok"
        })
        
        manager._on_message(None, response)
        
        log_calls = [call[0][0] for call in mock_logger.log.call_args_list]
        assert any("Handshake response received" in str(call) for call in log_calls)

    def test_handshake_response_with_data(self, mock_logger):
        """Verify handshake response with additional server data is handled."""
        manager = WebSocketManager(mock_logger)
        
        response = json.dumps({
            "action": "handshake",
            "server_id": "server-v1",
            "version": "2.0",
            "features": ["auth", "pubsub"],
            "timestamp": "2026-05-05T12:00:00Z"
        })
        
        manager._on_message(None, response)
        
        assert mock_logger.log.called

    def test_non_handshake_response_not_logged_as_handshake(self, mock_logger):
        """Verify non-handshake responses are not logged as handshake."""
        manager = WebSocketManager(mock_logger)
        
        response = json.dumps({
            "action": "ping",
            "timestamp": "2026-05-05T12:00:00Z"
        })
        
        manager._on_message(None, response)
        
        log_calls = [call[0][0] for call in mock_logger.log.call_args_list]
        assert not any("Handshake response received" in str(call) for call in log_calls)

    def test_malformed_handshake_response_handled(self, mock_logger):
        """Verify malformed handshake response is handled gracefully."""
        manager = WebSocketManager(mock_logger)
        
        # Malformed JSON that has handshake action as string
        response = 'not valid json at all'
        
        # Should not raise exception
        try:
            manager._on_message(None, response)
        except Exception:
            pytest.fail("Malformed response should be handled gracefully")


class TestEdgeCases:
    """Test edge cases and corner scenarios."""

    def test_disconnect_before_handshake_completes(self, mock_logger):
        """Verify graceful handling of disconnect before handshake completes."""
        manager = WebSocketManager(mock_logger)
        manager.connected = True
        
        # Start handshake
        with patch.object(manager, 'send_json'):
            manager.send_handshake()
            assert manager.handshake_sent is True
        
        # Disconnect before response
        manager._on_close(None, 1006, "Abnormal closure")
        assert manager.handshake_sent is False

    def test_server_sends_non_json_response(self, mock_logger):
        """Verify non-JSON responses are handled gracefully."""
        manager = WebSocketManager(mock_logger)
        
        non_json_response = "HTTP 200 OK\nContent-Type: text/plain\nHello World"
        
        # Should not raise
        try:
            manager._on_message(None, non_json_response)
        except Exception:
            pytest.fail("Non-JSON response should be handled gracefully")

    def test_empty_server_response(self, mock_logger):
        """Verify empty server response is handled gracefully."""
        manager = WebSocketManager(mock_logger)
        
        # Should not raise
        try:
            manager._on_message(None, "")
        except Exception:
            pytest.fail("Empty response should be handled gracefully")

    def test_handshake_with_null_action(self, mock_logger):
        """Verify message with null action is handled gracefully."""
        manager = WebSocketManager(mock_logger)
        
        response = json.dumps({"action": None})
        
        try:
            manager._on_message(None, response)
        except Exception:
            pytest.fail("Message with null action should be handled")

    def test_handshake_response_without_action_field(self, mock_logger):
        """Verify response without action field is handled gracefully."""
        manager = WebSocketManager(mock_logger)
        
        response = json.dumps({"data": "something"})
        
        try:
            manager._on_message(None, response)
        except Exception:
            pytest.fail("Response without action should be handled")

    def test_multiple_handshakes_in_sequence(self, mock_logger):
        """Verify multiple handshakes in sequence don't duplicate."""
        manager = WebSocketManager(mock_logger)
        manager.connected = True
        
        with patch.object(manager, 'send_json') as mock_send:
            # First handshake
            manager.send_handshake()
            assert mock_send.call_count == 1
            
            # Second handshake attempt (should be blocked)
            manager.send_handshake()
            assert mock_send.call_count == 1  # Still 1, not 2


class TestHandshakeIntegrationWithCallbacks:
    """Test handshake integration with status and message callbacks."""

    def test_connection_status_callback_called(self, mock_logger, mock_status_change_callback):
        """Verify status callback is called during handshake sequence."""
        manager = WebSocketManager(
            mock_logger,
            on_status_change=mock_status_change_callback
        )
        
        with patch.object(manager, 'send_json'):
            manager._on_open(None)
            
            # Callback should be called with True
            mock_status_change_callback.assert_called_with(True)

    def test_disconnect_status_callback_called(self, mock_logger, mock_status_change_callback):
        """Verify status callback is called on disconnect."""
        manager = WebSocketManager(
            mock_logger,
            on_status_change=mock_status_change_callback
        )
        manager.connected = True
        
        manager._on_close(None, 1000, "Normal closure")
        
        # Callback should be called with False
        mock_status_change_callback.assert_called_with(False)

    def test_handshake_response_message_callback(self, mock_logger, mock_message_callback):
        """Verify message callback receives handshake responses."""
        manager = WebSocketManager(
            mock_logger,
            on_message=mock_message_callback
        )
        
        response = json.dumps({
            "action": "handshake",
            "server_id": "server-v1"
        })
        
        manager._on_message(None, response)
        
        # Callback should be called with the response
        mock_message_callback.assert_called_with(response)


class TestHandshakeTimingAndSequence:
    """Test timing and sequencing of handshake operations."""

    def test_handshake_only_sent_once_per_connection(self, mock_logger):
        """Verify handshake is sent only once per connection."""
        manager = WebSocketManager(mock_logger)
        manager.connected = True
        
        with patch.object(manager, 'send_json') as mock_send:
            # Multiple calls to send_handshake
            manager.send_handshake()
            manager.send_handshake()
            manager.send_handshake()
            
            # Should only send once
            assert mock_send.call_count == 1

    def test_handshake_flag_persists_until_disconnect(self, mock_logger):
        """Verify handshake_sent flag persists until disconnect."""
        manager = WebSocketManager(mock_logger)
        manager.connected = True
        
        with patch.object(manager, 'send_json'):
            manager.send_handshake()
            assert manager.handshake_sent is True
            
            # Flag persists while connected
            assert manager.handshake_sent is True
        
        # Disconnect resets flag
        manager._on_close(None, 1000, "Normal closure")
        assert manager.handshake_sent is False

    def test_connection_open_immediately_sends_handshake(self, mock_logger):
        """Verify handshake is sent immediately on connection open."""
        manager = WebSocketManager(mock_logger)
        
        with patch.object(manager, 'send_handshake') as mock_send_hs:
            manager._on_open(None)
            # send_handshake should be called from _on_open
            assert mock_send_hs.called
