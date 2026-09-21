"""Shared fixtures and configuration for tests."""

import json
from unittest.mock import Mock, MagicMock
import pytest


@pytest.fixture
def mock_logger():
    """Create a mock logger for testing."""
    logger = Mock()
    logger.log = Mock()
    return logger


@pytest.fixture
def mock_callback():
    """Create a mock callback for testing."""
    return Mock()


@pytest.fixture
def mock_status_change_callback():
    """Create a mock status change callback."""
    return Mock()


@pytest.fixture
def mock_message_callback():
    """Create a mock message callback."""
    return Mock()


@pytest.fixture
def mock_websocket_app():
    """Create a mock WebSocketApp."""
    ws = MagicMock()
    ws.send = Mock()
    ws.close = Mock()
    return ws


@pytest.fixture
def sample_handshake_response():
    """Sample handshake response from server."""
    return json.dumps({
        "action": "handshake",
        "server_id": "server-v1",
        "status": "ok",
        "timestamp": "2026-05-05T12:00:00Z"
    })


@pytest.fixture
def sample_non_handshake_message():
    """Sample non-handshake message from server."""
    return json.dumps({
        "action": "ping",
        "timestamp": "2026-05-05T12:00:00Z"
    })


@pytest.fixture
def expected_handshake_payload():
    """Expected handshake payload structure."""
    return {
        "action": "handshake",
        "client_id": "tkinter-client-v1",
        "protocol_version": "1.0",
        "capabilities": ["subscribe", "ping", "echo", "login", "http"],
        # timestamp will be dynamic
    }
