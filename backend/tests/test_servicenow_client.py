# backend/tests/test_servicenow_client.py
# ============================================================
# Unit Tests — ServiceNow Client
#
# Tests:
#   → URL building
#   → Get incidents
#   → Create incident
#   → Update incident
#   → Add enrichment checklist
#   → Resolve incident
#   → Get comments
# ============================================================

import pytest
from unittest.mock import MagicMock, patch


class TestBuildUrl:
    """Tests for _build_url() method"""

    def setup_method(self):
        """Setup with mocked env vars"""
        with patch.dict('os.environ', {
            'SNOW_INSTANCE': 'https://dev123.service-now.com',
            'SNOW_USERNAME': 'admin',
            'SNOW_PASSWORD': 'password'
        }):
            from connectors.servicenow_client import ServiceNowClient
            self.client = ServiceNowClient()

    def test_build_url_without_sys_id(self):
        """URL without sys_id should point to table"""
        url = self.client._build_url("incident")
        assert url == "https://dev123.service-now.com/api/now/table/incident"

    def test_build_url_with_sys_id(self):
        """URL with sys_id should include record ID"""
        url = self.client._build_url("incident", "abc123")
        assert url == "https://dev123.service-now.com/api/now/table/incident/abc123"

    def test_build_url_different_table(self):
        """URL should work for any table name"""
        url = self.client._build_url("kb_knowledge")
        assert "kb_knowledge" in url

    def test_build_url_includes_instance(self):
        """URL must include the instance URL"""
        url = self.client._build_url("incident")
        assert "dev123.service-now.com" in url


class TestGetIncidents:
    """Tests for get_incidents() method"""

    def setup_method(self):
        with patch.dict('os.environ', {
            'SNOW_INSTANCE': 'https://dev123.service-now.com',
            'SNOW_USERNAME': 'admin',
            'SNOW_PASSWORD': 'password'
        }):
            from connectors.servicenow_client import ServiceNowClient
            self.client = ServiceNowClient()

    def test_get_incidents_calls_api(self):
        """get_incidents should make GET request"""
        mock_response = MagicMock()
        mock_response.json.return_value = {"result": []}
        mock_response.raise_for_status = MagicMock()

        with patch('requests.get', return_value=mock_response) as mock_get:
            self.client.get_incidents()
            assert mock_get.called

    def test_get_incidents_returns_list(self):
        """get_incidents should return a list"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "result": [
                {"sys_id": "123", "number": "INC001",
                 "short_description": "Test"}
            ]
        }
        mock_response.raise_for_status = MagicMock()

        with patch('requests.get', return_value=mock_response):
            result = self.client.get_incidents()
            assert isinstance(result, list)
            assert len(result) == 1

    def test_get_new_incidents_uses_state_1(self):
        """get_new_incidents should filter by state=1"""
        mock_response = MagicMock()
        mock_response.json.return_value = {"result": []}
        mock_response.raise_for_status = MagicMock()

        with patch('requests.get', return_value=mock_response) as mock_get:
            self.client.get_new_incidents()
            call_kwargs = mock_get.call_args[1]
            query = call_kwargs['params']['sysparm_query']
            assert "state=1" in query

    def test_get_incidents_respects_limit(self):
        """get_incidents should pass limit to API"""
        mock_response = MagicMock()
        mock_response.json.return_value = {"result": []}
        mock_response.raise_for_status = MagicMock()

        with patch('requests.get', return_value=mock_response) as mock_get:
            self.client.get_incidents(limit=5)
            call_kwargs = mock_get.call_args[1]
            assert call_kwargs['params']['sysparm_limit'] == 5


class TestCreateIncident:
    """Tests for create_incident() method"""

    def setup_method(self):
        with patch.dict('os.environ', {
            'SNOW_INSTANCE': 'https://dev123.service-now.com',
            'SNOW_USERNAME': 'admin',
            'SNOW_PASSWORD': 'password'
        }):
            from connectors.servicenow_client import ServiceNowClient
            self.client = ServiceNowClient()

    def test_create_incident_calls_post(self):
        """create_incident should make POST request"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "result": {"sys_id": "abc123", "number": "INC001"}
        }
        mock_response.raise_for_status = MagicMock()

        with patch('requests.post', return_value=mock_response) as mock_post:
            self.client.create_incident(
                title       = "Test ticket",
                description = "Test description"
            )
            assert mock_post.called

    def test_create_incident_returns_result(self):
        """create_incident should return result dict"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "result": {"sys_id": "abc123", "number": "INC001"}
        }
        mock_response.raise_for_status = MagicMock()

        with patch('requests.post', return_value=mock_response):
            result = self.client.create_incident(
                title       = "Test",
                description = "Test desc"
            )
            assert result["sys_id"]  == "abc123"
            assert result["number"]  == "INC001"

    def test_create_incident_sets_state_new(self):
        """create_incident should set state=1 (New)"""
        mock_response = MagicMock()
        mock_response.json.return_value = {"result": {}}
        mock_response.raise_for_status = MagicMock()

        with patch('requests.post', return_value=mock_response) as mock_post:
            self.client.create_incident(
                title       = "Test",
                description = "Test desc"
            )
            payload = mock_post.call_args[1]['json']
            assert payload['state'] == "1"


class TestUpdateIncident:
    """Tests for update_incident() method"""

    def setup_method(self):
        with patch.dict('os.environ', {
            'SNOW_INSTANCE': 'https://dev123.service-now.com',
            'SNOW_USERNAME': 'admin',
            'SNOW_PASSWORD': 'password'
        }):
            from connectors.servicenow_client import ServiceNowClient
            self.client = ServiceNowClient()

    def test_update_incident_calls_patch(self):
        """update_incident should make PATCH request"""
        mock_response = MagicMock()
        mock_response.json.return_value = {"result": {}}
        mock_response.raise_for_status = MagicMock()

        with patch('requests.patch', return_value=mock_response) as mock_patch:
            self.client.update_incident("abc123", {"state": "2"})
            assert mock_patch.called

    def test_update_incident_includes_sys_id_in_url(self):
        """update_incident URL must include sys_id"""
        mock_response = MagicMock()
        mock_response.json.return_value = {"result": {}}
        mock_response.raise_for_status = MagicMock()

        with patch('requests.patch', return_value=mock_response) as mock_patch:
            self.client.update_incident("abc123", {"state": "2"})
            url = mock_patch.call_args[0][0]
            assert "abc123" in url


class TestAddEnrichmentChecklist:
    """Tests for add_enrichment_checklist() method"""

    def setup_method(self):
        with patch.dict('os.environ', {
            'SNOW_INSTANCE': 'https://dev123.service-now.com',
            'SNOW_USERNAME': 'admin',
            'SNOW_PASSWORD': 'password'
        }):
            from connectors.servicenow_client import ServiceNowClient
            self.client = ServiceNowClient()

    def test_checklist_sets_state_on_hold(self):
        """add_enrichment_checklist should set state=3 (On Hold)"""
        mock_response = MagicMock()
        mock_response.json.return_value = {"result": {}}
        mock_response.raise_for_status = MagicMock()

        with patch('requests.patch', return_value=mock_response) as mock_patch:
            self.client.add_enrichment_checklist(
                sys_id            = "abc123",
                checklist_message = "Please provide more info"
            )
            payload = mock_patch.call_args[1]['json']
            assert payload['state'] == "3"

    def test_checklist_includes_message(self):
        """add_enrichment_checklist should include message in work_notes"""
        mock_response = MagicMock()
        mock_response.json.return_value = {"result": {}}
        mock_response.raise_for_status = MagicMock()

        with patch('requests.patch', return_value=mock_response) as mock_patch:
            self.client.add_enrichment_checklist(
                sys_id            = "abc123",
                checklist_message = "Please provide more info"
            )
            payload = mock_patch.call_args[1]['json']
            assert "Please provide more info" in payload['work_notes']


class TestResolveIncident:
    """Tests for resolve_incident() method"""

    def setup_method(self):
        with patch.dict('os.environ', {
            'SNOW_INSTANCE': 'https://dev123.service-now.com',
            'SNOW_USERNAME': 'admin',
            'SNOW_PASSWORD': 'password'
        }):
            from connectors.servicenow_client import ServiceNowClient
            self.client = ServiceNowClient()

    def test_resolve_sets_state_6(self):
        """resolve_incident should set state=6 (Resolved)"""
        mock_response = MagicMock()
        mock_response.json.return_value = {"result": {}}
        mock_response.raise_for_status = MagicMock()

        with patch('requests.patch', return_value=mock_response) as mock_patch:
            self.client.resolve_incident("abc123", "Issue fixed")
            payload = mock_patch.call_args[1]['json']
            assert payload['state'] == "6"

    def test_resolve_includes_resolution_note(self):
        """resolve_incident should include user's note"""
        mock_response = MagicMock()
        mock_response.json.return_value = {"result": {}}
        mock_response.raise_for_status = MagicMock()

        with patch('requests.patch', return_value=mock_response) as mock_patch:
            self.client.resolve_incident("abc123", "Issue fixed by user")
            payload = mock_patch.call_args[1]['json']
            assert "Issue fixed by user" in payload['close_notes']

    def test_resolve_sets_close_code(self):
        """resolve_incident should set valid close_code"""
        mock_response = MagicMock()
        mock_response.json.return_value = {"result": {}}
        mock_response.raise_for_status = MagicMock()

        with patch('requests.patch', return_value=mock_response) as mock_patch:
            self.client.resolve_incident("abc123")
            payload = mock_patch.call_args[1]['json']
            assert 'close_code' in payload
            assert len(payload['close_code']) > 0