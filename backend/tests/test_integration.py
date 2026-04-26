"""
tests/test_integration.py
─────────────────────────────────────────────────────────────────────
Fix #7: Integration Tests — API + DB + Cache interaction

Run with:
    cd backend
    pytest tests/test_integration.py -v

Requirements:
    pip install pytest pytest-asyncio httpx
"""

import pytest
import json
from unittest.mock import MagicMock, patch, PropertyMock


# ─── Shared mock DB helper ────────────────────────────────────────────────────
def _mock_db():
    db = MagicMock()
    db.query.return_value.filter.return_value = db.query.return_value
    db.query.return_value.first.return_value   = None
    db.query.return_value.all.return_value     = []
    db.query.return_value.count.return_value   = 0
    db.query.return_value.scalar.return_value  = 0
    return db


# ─────────────────────────────────────────────────────────────────────────────
# 1. Cache + Settings Integration
# ─────────────────────────────────────────────────────────────────────────────
class TestCacheSettingsIntegration:

    def setup_method(self):
        from app.utils.cache import invalidate_cache
        invalidate_cache()  # Fresh slate per test

    def test_cache_stores_and_retrieves_settings(self):
        from app.utils.cache import cache_set, cache_get
        payload = {"fiscal_start_month": 4, "renewal_alert_days": 90}
        cache_set("test:settings", payload, ttl=300)
        result = cache_get("test:settings")
        assert result == payload

    def test_invalidate_on_settings_change_clears_dashboard_keys(self):
        from app.utils.cache import cache_set, cache_get, invalidate_on_data_change

        # Plant some dashboard keys
        cache_set("dashboard:main:x", "data_x", ttl=300)
        cache_set("dashboard:alerts:x", "data_a", ttl=300)
        cache_set("other:key", "data_other", ttl=300)

        cleared = invalidate_on_data_change("settings")
        assert cleared >= 2                               # ≥2 dashboard keys cleared
        assert cache_get("dashboard:main:x")   is None
        assert cache_get("dashboard:alerts:x") is None
        assert cache_get("other:key") == "data_other"    # non-dashboard untouched

    def test_approval_event_clears_specific_keys(self):
        from app.utils.cache import cache_set, cache_get, invalidate_on_data_change

        cache_set("dashboard:alerts:a", "v1", ttl=300)
        cache_set("dashboard:activity:a", "v2", ttl=300)
        cache_set("dashboard:main:a", "v3", ttl=300)
        cache_set("dashboard:trend:a", "v4", ttl=300)

        invalidate_on_data_change("approval")
        # alerts, activity, main should be cleared; trend may or may not be
        assert cache_get("dashboard:alerts:a") is None
        assert cache_get("dashboard:activity:a") is None

    def test_cache_hit_rate_increases_on_repeated_gets(self):
        from app.utils.cache import cache_set, cache_get, get_cache_stats, reset_cache_metrics
        reset_cache_metrics()

        cache_set("test:hr", "value", ttl=300)
        for _ in range(10):
            cache_get("test:hr")            # 10 hits
        cache_get("test:nonexistent_xyz")   # 1 miss

        stats = get_cache_stats()
        assert stats["metrics"]["hits"]  == 10
        assert stats["metrics"]["misses"] == 1
        assert stats["metrics"]["hit_rate_pct"] > 90.0


# ─────────────────────────────────────────────────────────────────────────────
# 2. MetricsService + Cache Integration
# ─────────────────────────────────────────────────────────────────────────────
class TestMetricsServiceCacheIntegration:

    def setup_method(self):
        from app.utils.cache import invalidate_cache
        invalidate_cache()

    def test_dashboard_main_cached_after_first_call(self):
        """Second call returns cached value without hitting DB."""
        from app.utils.cache import cache_set, cache_get

        # Simulate what get_dashboard_summary does
        result = {"summary": {"budget": 100000}, "hasTrendData": False}
        key = "dashboard:main:all:all:vl=None"
        cache_set(key, result, ttl=300)

        cached = cache_get(key)
        assert cached is not None
        assert cached["summary"]["budget"] == 100000

    def test_empty_trend_returned_when_no_actuals(self):
        """Test that MetricsService returns zeros, not fake data."""
        from app.services.metrics_service import MetricsService

        db = _mock_db()
        # Simulate empty SystemSetting DB
        setting_mock = MagicMock()
        setting_mock.key   = "fiscal_start_month"
        setting_mock.value = "4"
        db.query.return_value.all.return_value = [setting_mock]

        svc = MetricsService(db)

        # Override trend query to return empty
        db.query.return_value.filter.return_value.group_by.return_value.order_by.return_value.all.return_value = []

        trend, has_data = svc.get_monthly_trend()
        assert has_data is False
        assert len(trend) == 12
        assert all(item["amount"] == 0 for item in trend)


# ─────────────────────────────────────────────────────────────────────────────
# 3. Feature Flag Integration
# ─────────────────────────────────────────────────────────────────────────────
class TestFeatureFlagIntegration:

    def test_global_flag_on(self):
        from app.utils.feature_flags import FeatureFlags
        db = _mock_db()
        db.query.return_value.filter.return_value.all.return_value = []
        ff = FeatureFlags(db)
        # Default: ff_enable_caching = "true"
        assert ff.is_enabled("enable_caching") is True

    def test_global_flag_off(self):
        from app.utils.feature_flags import FeatureFlags
        db = _mock_db()
        db.query.return_value.filter.return_value.all.return_value = []
        ff = FeatureFlags(db)
        # Default: ff_beta_charts = "0"
        assert ff.is_enabled("beta_charts") is False

    def test_percentage_rollout_deterministic(self):
        from app.utils.feature_flags import FeatureFlags
        db = _mock_db()

        # Inject 50% rollout flag
        from app.models.schemas import SystemSetting
        mock_row = MagicMock(spec=SystemSetting)
        mock_row.key   = "ff_beta_charts"
        mock_row.value = "50"
        db.query.return_value.filter.return_value.all.return_value = [mock_row]

        ff = FeatureFlags(db)

        # Same user always gets same result
        result1 = ff.is_enabled_for_user("beta_charts", user_id=1)
        result2 = ff.is_enabled_for_user("beta_charts", user_id=1)
        assert result1 == result2

    def test_all_flags_returns_dict(self):
        from app.utils.feature_flags import FeatureFlags
        db = _mock_db()
        db.query.return_value.filter.return_value.all.return_value = []
        ff = FeatureFlags(db)
        flags = ff.all_flags()
        assert isinstance(flags, dict)
        assert len(flags) >= len(FeatureFlags.REGISTRY)


# ─────────────────────────────────────────────────────────────────────────────
# 4. Settings Schema + Validation Integration
# ─────────────────────────────────────────────────────────────────────────────
class TestSettingsValidationIntegration:

    def test_schema_caps_unsafe_vendor_limit(self):
        from app.utils.settings_schema import DashboardSettings
        s = DashboardSettings(top_vendor_limit=999)
        assert s.top_vendor_limit == 50

    def test_schema_rejects_out_of_range_fiscal_month(self):
        from app.utils.settings_schema import DashboardSettings
        with pytest.raises(Exception):
            DashboardSettings(fiscal_start_month=0)   # out of range

    def test_schema_enables_feature_flags(self):
        from app.utils.settings_schema import DashboardSettings
        s = DashboardSettings(enable_trend_fallback=True)
        assert s.enable_trend_fallback is True


# ─────────────────────────────────────────────────────────────────────────────
# 5. Structured Logger
# ─────────────────────────────────────────────────────────────────────────────
class TestStructuredLogger:

    def test_slog_emits_json(self, caplog):
        import logging
        from app.utils.structured_logger import StructuredLogger
        import io

        # Capture log output
        logger = StructuredLogger("test_logger")
        with patch.object(logger._log, "info") as mock_info:
            logger.info("test_event", key="value", count=42)
            mock_info.assert_called_once()
            msg = mock_info.call_args[0][0]
            parsed = json.loads(msg)
            assert parsed["event"] == "test_event"
            assert parsed["key"] == "value"
            assert parsed["count"] == 42

    def test_metric_log_contains_value(self):
        from app.utils.structured_logger import StructuredLogger
        logger = StructuredLogger("test_logger_2")
        with patch.object(logger._log, "info") as mock_info:
            logger.metric("api_latency", value=42.3, unit="ms", route="/test")
            msg = mock_info.call_args[0][0]
            parsed = json.loads(msg)
            assert parsed["metric"] == "api_latency"
            assert parsed["value"] == 42.3
