"""Unit tests for ws_client.py - WebSocket client and handshake functionality."""

import json
from datetime import datetime
from unittest.mock import Mock, MagicMock, patch, call
import pytest
from ws_client import WebSocketManager


class TestWebSocketManagerInit:
    """Test WebSocketManager initialization."""

    def test_initialization(self, mock_logger):
        """Verify WebSocketManager initializes with correct default values."""
        manager = WebSocketManager(mock_logger)
        assert manager.logger == mock_logger
        assert manager.connected is False
        assert manager.handshake_sent is False
        assert manager.ws_app is None
        assert manager.ws_thread is None

    def test_initialization_with_callbacks(self, mock_logger, mock_message_callback, mock_status_change_callback):
        """Verify WebSocketManager initializes with callbacks."""
        manager = WebSocketManager(
            mock_logger,
            on_message=mock_message_callback,
            on_status_change=mock_status_change_callback
        )
        assert manager.on_message == mock_message_callback
        assert manager.on_status_change == mock_status_change_callback


class TestSendHandshake:
    """Test send_handshake() method."""

    def test_send_handshake_when_connected(self, mock_logger):
        """Verify handshake is sent when connection is established."""
        manager = WebSocketManager(mock_logger)
        manager.connected = True
        manager.ws_app = MagicMock()

        with patch.object(manager, 'send_json') as mock_send:
            manager.send_handshake()
            assert mock_send.called
            assert manager.handshake_sent is True

    def test_send_handshake_sets_flag(self, mock_logger):
        """Verify handshake_sent flag is set to True."""
        manager = WebSocketManager(mock_logger)
        manager.connected = True
        manager.ws_app = MagicMock()

        with patch.object(manager, 'send_json'):
            assert manager.handshake_sent is False
            manager.send_handshake()
            assert manager.handshake_sent is True

    def test_send_handshake_not_sent_twice(self, mock_logger):
        """Verify handshake is only sent once per connection."""
        manager = WebSocketManager(mock_logger)
        manager.connected = True
        manager.handshake_sent = True  # Already sent
        manager.ws_app = MagicMock()

        with patch.object(manager, 'send_json') as mock_send:
            manager.send_handshake()
            assert not mock_send.called

    def test_send_handshake_when_not_connected(self, mock_logger):
        """Verify handshake is not sent when not connected."""
        manager = WebSocketManager(mock_logger)
        manager.connected = False
        manager.handshake_sent = False

        with patch.object(manager, 'send_json') as mock_send:
            manager.send_handshake()
            assert not mock_send.called
            assert manager.handshake_sent is False

    def test_handshake_payload_structure(self, mock_logger, expected_handshake_payload):
        """Verify handshake payload has correct structure."""
        manager = WebSocketManager(mock_logger)
        manager.connected = True
        manager.ws_app = MagicMock()

        with patch.object(manager, 'send_json') as mock_send:
            manager.send_handshake()
            
            # Verify send_json was called
            assert mock_send.called
            payload = mock_send.call_args[0][0]
            
            # Check required fields
            assert payload["action"] == "handshake"
            assert payload["client_id"] == "tkinter-client-v1"
            assert payload["protocol_version"] == "1.0"
            assert "capabilities" in payload
            assert "timestamp" in payload

    def test_handshake_payload_capabilities(self, mock_logger):
        """Verify handshake payload includes all required capabilities."""
        manager = WebSocketManager(mock_logger)
        manager.connected = True
        manager.ws_app = MagicMock()

        with patch.object(manager, 'send_json') as mock_send:
            manager.send_handshake()
            payload = mock_send.call_args[0][0]
            
            expected_capabilities = ["subscribe", "ping", "echo", "login", "http"]
            assert set(payload["capabilities"]) == set(expected_capabilities)

    def test_handshake_timestamp_format(self, mock_logger):
        """Verify handshake timestamp is in ISO format with Z suffix."""
        manager = WebSocketManager(mock_logger)
        manager.connected = True
        manager.ws_app = MagicMock()

        with patch.object(manager, 'send_json') as mock_send:
            manager.send_handshake()
            payload = mock_send.call_args[0][0]
            timestamp = payload["timestamp"]
            
            # Should end with Z
            assert timestamp.endswith("Z")
            # Should be valid ISO format (basic check)
            assert "T" in timestamp
            assert "-" in timestamp

    def test_handshake_logged(self, mock_logger):
        """Verify handshake dispatch is logged."""
        manager = WebSocketManager(mock_logger)
        manager.connected = True
        manager.ws_app = MagicMock()

        with patch.object(manager, 'send_json'):
            manager.send_handshake()
            
            # Check logger was called with handshake dispatch message
            log_calls = [call[0][0] for call in mock_logger.log.call_args_list]
            assert any("Handshake message dispatched" in str(call) for call in log_calls)

    def test_send_json_called_with_handshake_payload(self, mock_logger):
        """Verify send_json is called with handshake payload."""
        manager = WebSocketManager(mock_logger)
        manager.connected = True
        manager.ws_app = MagicMock()

        with patch.object(manager, 'send_json') as mock_send:
            manager.send_handshake()
            
            assert mock_send.call_count == 1
            args, kwargs = mock_send.call_args
            payload = args[0]
            
            assert isinstance(payload, dict)
            assert payload["action"] == "handshake"


class TestOnOpen:
    """Test _on_open() callback."""

    def test_on_open_calls_send_handshake(self, mock_logger):
        """Verify _on_open calls send_handshake automatically."""
        manager = WebSocketManager(mock_logger)
        
        with patch.object(manager, 'send_handshake') as mock_send_hs:
            manager._on_open(None)
            assert mock_send_hs.called

    def test_on_open_sets_connected(self, mock_logger):
        """Verify _on_open sets connected flag to True."""
        manager = WebSocketManager(mock_logger)
        
        with patch.object(manager, 'send_handshake'):
            manager._on_open(None)
            assert manager.connected is True

    def test_on_open_calls_status_change_callback(self, mock_logger, mock_status_change_callback):
        """Verify _on_open triggers status change callback."""
        manager = WebSocketManager(mock_logger, on_status_change=mock_status_change_callback)
        
        with patch.object(manager, 'send_handshake'):
            manager._on_open(None)
            assert mock_status_change_callback.called
            mock_status_change_callback.assert_called_with(True)

    def test_on_open_logs_connection(self, mock_logger):
        """Verify _on_open logs connection message."""
        manager = WebSocketManager(mock_logger)
        
        with patch.object(manager, 'send_handshake'):
            manager._on_open(None)
            
            log_calls = [call[0][0] for call in mock_logger.log.call_args_list]
            assert any("WebSocket connected" in str(call) for call in log_calls)


class TestOnMessage:
    """Test _on_message() callback."""

    def test_on_message_detects_handshake_response(self, mock_logger, sample_handshake_response):
        """Verify handshake responses are detected."""
        manager = WebSocketManager(mock_logger)
        
        manager._on_message(None, sample_handshake_response)
        
        log_calls = [call[0][0] for call in mock_logger.log.call_args_list]
        assert any("Handshake response received" in str(call) for call in log_calls)

    def test_on_message_logs_handshake_response(self, mock_logger, sample_handshake_response):
        """Verify handshake response is logged with message content."""
        manager = WebSocketManager(mock_logger)
        
        manager._on_message(None, sample_handshake_response)
        
        # Check that logger was called with the response message
        assert mock_logger.log.called

    def test_on_message_ignores_non_handshake(self, mock_logger, sample_non_handshake_message):
        """Verify non-handshake messages are not logged as handshake."""
        manager = WebSocketManager(mock_logger)
        
        manager._on_message(None, sample_non_handshake_message)
        
        log_calls = [call[0][0] for call in mock_logger.log.call_args_list]
        assert not any("Handshake response received" in str(call) for call in log_calls)

    def test_on_message_calls_message_callback(self, mock_logger, mock_message_callback):
        """Verify message callback is called when provided."""
        manager = WebSocketManager(mock_logger, on_message=mock_message_callback)
        test_message = '{"action":"ping"}'
        
        manager._on_message(None, test_message)
        
        assert mock_message_callback.called
        mock_message_callback.assert_called_with(test_message)

    def test_on_message_logs_generic_message_without_callback(self, mock_logger):
        """Verify generic message is logged when no callback provided."""
        manager = WebSocketManager(mock_logger)
        test_message = '{"action":"ping"}'
        
        manager._on_message(None, test_message)
        
        log_calls = [call[0][0] for call in mock_logger.log.call_args_list]
        # Should log received message
        assert any("received" in str(call).lower() for call in log_calls)

    def test_on_message_handles_invalid_json(self, mock_logger):
        """Verify invalid JSON messages are handled gracefully."""
        manager = WebSocketManager(mock_logger)
        invalid_json = "not valid json{"
        
        # Should not raise exception
        try:
            manager._on_message(None, invalid_json)
        except json.JSONDecodeError:
            pytest.fail("Invalid JSON should be handled gracefully")

    def test_on_message_with_handshake_and_callback(self, mock_logger, mock_message_callback, sample_handshake_response):
        """Verify handshake response triggers both logging and callback."""
        manager = WebSocketManager(mock_logger, on_message=mock_message_callback)
        
        manager._on_message(None, sample_handshake_response)
        
        # Both should be called
        assert mock_logger.log.called
        assert mock_message_callback.called


class TestOnClose:
    """Test _on_close() callback."""

    def test_on_close_resets_handshake_sent_flag(self, mock_logger):
        """Verify handshake_sent flag is reset on disconnect."""
        manager = WebSocketManager(mock_logger)
        manager.handshake_sent = True
        manager.connected = True
        
        manager._on_close(None, 1000, "Normal closure")
        
        assert manager.handshake_sent is False

    def test_on_close_sets_disconnected(self, mock_logger):
        """Verify connected flag is set to False."""
        manager = WebSocketManager(mock_logger)
        manager.connected = True
        
        manager._on_close(None, 1000, "Normal closure")
        
        assert manager.connected is False

    def test_on_close_calls_status_change_callback(self, mock_logger, mock_status_change_callback):
        """Verify status change callback is triggered on close."""
        manager = WebSocketManager(mock_logger, on_status_change=mock_status_change_callback)
        manager.connected = True
        
        manager._on_close(None, 1000, "Normal closure")
        
        assert mock_status_change_callback.called
        mock_status_change_callback.assert_called_with(False)

    def test_on_close_logs_closure(self, mock_logger):
        """Verify close event is logged."""
        manager = WebSocketManager(mock_logger)
        
        manager._on_close(None, 1000, "Normal closure")
        
        log_calls = [call[0][0] for call in mock_logger.log.call_args_list]
        assert any("WebSocket closed" in str(call) for call in log_calls)

    def test_on_close_with_different_codes(self, mock_logger):
        """Verify close works with different status codes."""
        manager = WebSocketManager(mock_logger)
        manager.handshake_sent = True
        
        # Test with various close codes
        for code in [1000, 1001, 1006, 4000]:
            manager.handshake_sent = True
            manager._on_close(None, code, "test")
            assert manager.handshake_sent is False


class TestMultipleConnections:
    """Test handshake behavior across multiple connections."""

    def test_handshake_resends_on_reconnect(self, mock_logger):
        """Verify handshake resends after disconnect-reconnect."""
        manager = WebSocketManager(mock_logger)
        
        # First connection
        manager.connected = True
        with patch.object(manager, 'send_json') as mock_send:
            manager.send_handshake()
            assert manager.handshake_sent is True
            assert mock_send.called
        
        # Disconnect
        manager._on_close(None, 1000, "Normal closure")
        assert manager.handshake_sent is False
        
        # Reconnect - handshake should send again
        manager.connected = True
        with patch.object(manager, 'send_json') as mock_send:
            manager.send_handshake()
            assert manager.handshake_sent is True
            assert mock_send.called

    def test_repeated_disconnections_reset_flag(self, mock_logger):
        """Verify flag resets on each disconnection."""
        manager = WebSocketManager(mock_logger)
        
        for _ in range(3):
            manager.handshake_sent = True
            manager._on_close(None, 1000, "Normal closure")
            assert manager.handshake_sent is False


class TestOnError:
    """Test _on_error() callback."""

    def test_on_error_logs_error(self, mock_logger):
        """Verify error is logged."""
        manager = WebSocketManager(mock_logger)
        test_error = "Connection refused"
        
        manager._on_error(None, test_error)
        
        assert mock_logger.log.called
        log_calls = [call[0][0] for call in mock_logger.log.call_args_list]
        assert any("error" in str(call).lower() for call in log_calls)
