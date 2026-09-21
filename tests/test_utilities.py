"""Unit tests for utilities.py - DEFAULT_COMMANDS and handshake configuration."""

import pytest
from utilities import DEFAULT_COMMANDS


class TestDefaultCommandsStructure:
    """Test DEFAULT_COMMANDS data structure and handshake entry."""

    def test_default_commands_exists(self):
        """Verify DEFAULT_COMMANDS list is defined."""
        assert DEFAULT_COMMANDS is not None
        assert isinstance(DEFAULT_COMMANDS, list)

    def test_default_commands_has_six_entries(self):
        """Verify DEFAULT_COMMANDS has exactly 6 entries."""
        assert len(DEFAULT_COMMANDS) == 6

    def test_handshake_exists_in_default_commands(self):
        """Verify 'Handshake' entry exists in DEFAULT_COMMANDS."""
        command_names = [cmd["name"] for cmd in DEFAULT_COMMANDS]
        assert "Handshake" in command_names

    def test_handshake_is_sixth_command(self):
        """Verify handshake is at the correct position (6th command, index 5)."""
        assert DEFAULT_COMMANDS[5]["name"] == "Handshake"

    def test_handshake_entry_structure(self):
        """Verify handshake entry has required structure."""
        handshake_cmd = DEFAULT_COMMANDS[5]
        assert "name" in handshake_cmd
        assert "payload" in handshake_cmd

    def test_handshake_payload_has_action(self):
        """Verify handshake payload has 'action' field."""
        payload = DEFAULT_COMMANDS[5]["payload"]
        assert "action" in payload
        assert payload["action"] == "handshake"

    def test_handshake_payload_has_client_id(self):
        """Verify handshake payload has 'client_id' field."""
        payload = DEFAULT_COMMANDS[5]["payload"]
        assert "client_id" in payload
        assert payload["client_id"] == "tkinter-client-v1"

    def test_handshake_payload_has_protocol_version(self):
        """Verify handshake payload has 'protocol_version' field."""
        payload = DEFAULT_COMMANDS[5]["payload"]
        assert "protocol_version" in payload
        assert payload["protocol_version"] == "1.0"

    def test_handshake_payload_has_capabilities(self):
        """Verify handshake payload has 'capabilities' field."""
        payload = DEFAULT_COMMANDS[5]["payload"]
        assert "capabilities" in payload
        assert isinstance(payload["capabilities"], list)

    def test_handshake_capabilities_content(self):
        """Verify handshake capabilities include required actions."""
        payload = DEFAULT_COMMANDS[5]["payload"]
        capabilities = payload["capabilities"]
        required_capabilities = ["subscribe", "ping", "echo", "login", "http"]
        for cap in required_capabilities:
            assert cap in capabilities

    def test_handshake_payload_has_timestamp(self):
        """Verify handshake payload has 'timestamp' field."""
        payload = DEFAULT_COMMANDS[5]["payload"]
        assert "timestamp" in payload
        # Timestamp should be a string in ISO format
        assert isinstance(payload["timestamp"], str)

    def test_all_commands_have_name_and_payload(self):
        """Verify all commands have 'name' and 'payload' fields."""
        for cmd in DEFAULT_COMMANDS:
            assert "name" in cmd, f"Command {cmd} missing 'name'"
            assert "payload" in cmd, f"Command {cmd} missing 'payload'"

    def test_all_commands_have_action_in_payload(self):
        """Verify all WebSocket commands have 'action' in payload."""
        # HTTP POST sample is HTTP request, not WebSocket command, so skip it
        for idx, cmd in enumerate(DEFAULT_COMMANDS):
            if cmd["name"] == "HTTP POST sample":
                # HTTP requests have method/path, not action at top level
                assert "method" in cmd["payload"]
                continue
            assert "action" in cmd["payload"], f"Command {idx} ({cmd['name']}) missing 'action'"

    def test_handshake_command_index_by_name(self):
        """Verify handshake can be found by searching command names."""
        handshake_index = None
        for idx, cmd in enumerate(DEFAULT_COMMANDS):
            if cmd["name"] == "Handshake":
                handshake_index = idx
                break
        assert handshake_index == 5, "Handshake not found at expected index 5"


class TestHandshakePayloadIntegrity:
    """Test handshake payload integrity and correctness."""

    def test_handshake_payload_json_serializable(self):
        """Verify handshake payload is JSON serializable."""
        import json
        payload = DEFAULT_COMMANDS[5]["payload"]
        try:
            json_str = json.dumps(payload)
            assert json_str is not None
        except (TypeError, ValueError):
            pytest.fail("Handshake payload is not JSON serializable")

    def test_handshake_no_extra_invalid_fields(self):
        """Verify handshake payload only has valid fields."""
        payload = DEFAULT_COMMANDS[5]["payload"]
        valid_fields = {"action", "client_id", "protocol_version", "capabilities", "timestamp"}
        payload_fields = set(payload.keys())
        assert payload_fields == valid_fields, f"Unexpected fields: {payload_fields - valid_fields}"

    def test_all_required_handshake_fields_present(self):
        """Verify all required handshake fields are present."""
        payload = DEFAULT_COMMANDS[5]["payload"]
        required_fields = ["action", "client_id", "protocol_version", "capabilities", "timestamp"]
        for field in required_fields:
            assert field in payload, f"Missing required field: {field}"

    def test_handshake_field_types(self):
        """Verify handshake payload field types are correct."""
        payload = DEFAULT_COMMANDS[5]["payload"]
        assert isinstance(payload["action"], str)
        assert isinstance(payload["client_id"], str)
        assert isinstance(payload["protocol_version"], str)
        assert isinstance(payload["capabilities"], list)
        assert isinstance(payload["timestamp"], str)

    def test_handshake_action_value_is_handshake(self):
        """Verify action value is exactly 'handshake'."""
        payload = DEFAULT_COMMANDS[5]["payload"]
        assert payload["action"] == "handshake"

    def test_handshake_client_id_follows_format(self):
        """Verify client_id follows expected format."""
        payload = DEFAULT_COMMANDS[5]["payload"]
        client_id = payload["client_id"]
        assert client_id.startswith("tkinter-client")
        assert "v" in client_id  # Should contain version indicator

    def test_handshake_protocol_version_format(self):
        """Verify protocol_version follows semantic versioning."""
        payload = DEFAULT_COMMANDS[5]["payload"]
        version = payload["protocol_version"]
        assert version == "1.0"
        parts = version.split(".")
        assert len(parts) == 2
        assert parts[0].isdigit()
        assert parts[1].isdigit()


class TestCommandOrder:
    """Test that commands are in expected order."""

    def test_commands_order(self):
        """Verify commands are in expected order."""
        expected_order = ["Ping", "Login", "Subscribe", "Echo", "HTTP POST sample", "Handshake"]
        actual_order = [cmd["name"] for cmd in DEFAULT_COMMANDS]
        assert actual_order == expected_order
