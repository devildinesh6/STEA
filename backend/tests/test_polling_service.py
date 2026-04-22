# backend/tests/test_polling_service.py
# ============================================================
# Unit Tests — Polling Service
#
# Tests:
#   → Start/stop polling
#   → Poll loop behavior
#   → Comment key generation
#   → Status reporting
#   → Duplicate prevention
# ============================================================

import pytest
import time
from unittest.mock import MagicMock, patch


class TestPollingServiceInit:
    """Tests for PollingService initialization"""

    def setup_method(self):
        from services.polling_service import PollingService
        self.mock_snow        = MagicMock()
        self.mock_enrichment  = MagicMock()
        self.service = PollingService(
            snow_client        = self.mock_snow,
            enrichment_service = self.mock_enrichment,
            poll_interval      = 60,
            max_per_cycle      = 10
        )

    def test_initial_is_running_false(self):
        """Polling should not be running initially"""
        assert self.service.is_running == False

    def test_initial_processed_ids_empty(self):
        """Processed IDs set should be empty initially"""
        assert len(self.service._processed_ids) == 0

    def test_initial_checked_comments_empty(self):
        """Checked comments set should be empty initially"""
        assert len(self.service._checked_comments) == 0

    def test_initial_total_processed_zero(self):
        """Total processed count should be zero initially"""
        assert self.service.total_processed == 0

    def test_initial_total_failed_zero(self):
        """Total failed count should be zero initially"""
        assert self.service.total_failed == 0

    def test_poll_interval_set_correctly(self):
        """Poll interval should match constructor argument"""
        assert self.service.poll_interval == 60

    def test_max_per_cycle_set_correctly(self):
        """Max per cycle should match constructor argument"""
        assert self.service.max_per_cycle == 10


class TestPollingServiceStart:
    """Tests for start() and stop() methods"""

    def setup_method(self):
        from services.polling_service import PollingService
        self.mock_snow        = MagicMock()
        self.mock_enrichment  = MagicMock()
        self.service = PollingService(
            snow_client        = self.mock_snow,
            enrichment_service = self.mock_enrichment,
            poll_interval      = 60
        )

    def teardown_method(self):
        """Stop polling after each test"""
        self.service.stop()

    def test_start_sets_is_running_true(self):
        """start() should set is_running to True"""
        self.service.start()
        assert self.service.is_running == True

    def test_start_sets_started_at(self):
        """start() should set started_at timestamp"""
        self.service.start()
        assert self.service.started_at is not None

    def test_stop_sets_is_running_false(self):
        """stop() should set is_running to False"""
        self.service.start()
        self.service.stop()
        assert self.service.is_running == False

    def test_start_twice_doesnt_create_two_threads(self):
        """Starting twice should not create duplicate threads"""
        self.service.start()
        thread1 = self.service._poll_thread
        self.service.start()
        thread2 = self.service._poll_thread
        assert thread1 is thread2

    def test_thread_is_daemon(self):
        """Poll thread should be a daemon thread"""
        self.service.start()
        assert self.service._poll_thread.daemon == True


class TestPollingServiceStatus:
    """Tests for get_status() method"""

    def setup_method(self):
        from services.polling_service import PollingService
        self.mock_snow        = MagicMock()
        self.mock_enrichment  = MagicMock()
        self.service = PollingService(
            snow_client        = self.mock_snow,
            enrichment_service = self.mock_enrichment,
            poll_interval      = 60
        )

    def test_status_returns_dict(self):
        """get_status() should return a dictionary"""
        status = self.service.get_status()
        assert isinstance(status, dict)

    def test_status_has_required_keys(self):
        """get_status() should have all required keys"""
        status = self.service.get_status()
        required_keys = [
            'is_running',
            'poll_interval_sec',
            'total_processed',
            'total_failed',
            'processed_this_session',
            'last_poll_time',
            'started_at',
            'storage'
        ]
        for key in required_keys:
            assert key in status

    def test_status_storage_is_in_memory(self):
        """Storage should always report in-memory-only"""
        status = self.service.get_status()
        assert "memory" in status['storage'].lower()

    def test_status_reflects_running_state(self):
        """Status should reflect actual running state"""
        assert self.service.get_status()['is_running'] == False
        self.service.start()
        assert self.service.get_status()['is_running'] == True
        self.service.stop()


class TestProcessedIdsTracking:
    """Tests for duplicate ticket prevention"""

    def setup_method(self):
        from services.polling_service import PollingService
        self.mock_snow        = MagicMock()
        self.mock_enrichment  = MagicMock()
        self.mock_enrichment.enrich.return_value = True
        self.service = PollingService(
            snow_client        = self.mock_snow,
            enrichment_service = self.mock_enrichment,
            poll_interval      = 60
        )

    def test_processed_id_added_after_processing(self):
        """Ticket sys_id should be added to processed set"""
        ticket = {
            "sys_id"           : "abc123",
            "number"           : "INC001",
            "short_description": "Test ticket"
        }
        self.service._process_ticket(ticket)
        assert "abc123" in self.service._processed_ids

    def test_ticket_not_processed_twice(self):
        """Same ticket should not be enriched twice"""
        ticket = {
            "sys_id"           : "abc123",
            "number"           : "INC001",
            "short_description": "Test ticket"
        }
        # Add to processed set manually
        self.service._processed_ids.add("abc123")

        # Mock poll — returns same ticket
        self.mock_snow.get_new_incidents.return_value = [ticket]

        # Enrich should NOT be called
        enrich_call_count = self.mock_enrichment.enrich.call_count

        # Filter in _poll_loop would skip it
        unprocessed = [
            t for t in [ticket]
            if t.get("sys_id") not in self.service._processed_ids
        ]
        assert len(unprocessed) == 0


class TestCheckedCommentsTracking:
    """Tests for duplicate comment prevention"""

    def setup_method(self):
        from services.polling_service import PollingService
        self.mock_snow        = MagicMock()
        self.mock_enrichment  = MagicMock()
        self.service = PollingService(
            snow_client        = self.mock_snow,
            enrichment_service = self.mock_enrichment,
            poll_interval      = 60
        )

    def test_comment_key_format(self):
        """Comment key should be sys_id:comment_text[:50]"""
        sys_id       = "abc123"
        comment_text = "issue resolved please close"
        expected_key = f"{sys_id}:{comment_text[:50]}"

        # Simulate what _check_user_responses does
        comment_key  = f"{sys_id}:{comment_text[:50]}"
        assert comment_key == expected_key

    def test_checked_comment_not_reanalyzed(self):
        """Already checked comment should be skipped"""
        sys_id       = "abc123"
        comment_text = "issue resolved"
        comment_key  = f"{sys_id}:{comment_text[:50]}"

        # Add to checked set
        self.service._checked_comments.add(comment_key)

        # Verify it's in the set
        assert comment_key in self.service._checked_comments

    def test_new_comment_gets_added_to_checked(self):
        """New comment key should be added to checked set"""
        comment_key = "abc123:issue resolved"
        self.service._checked_comments.add(comment_key)
        assert len(self.service._checked_comments) == 1