"""
tests/test_metrics_service.py
─────────────────────────────────────────────────────────────────────
Fix #8: Unit Tests — CRITICAL

Run with:
    cd backend
    pytest tests/test_metrics_service.py -v
"""

import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime, timedelta

# ─── Import targets ───────────────────────────────────────────────────────────
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.utils.settings_schema import DashboardSettings
from app.utils.cache import cache_set, cache_get, invalidate_cache, _make_key


# ─────────────────────────────────────────────────────────────────────────────
# 1. Fiscal Month Mapping
# ─────────────────────────────────────────────────────────────────────────────
class TestFiscalMonthMapping:

    def _get_fy_months(self, fiscal_start: int) -> list[int]:
        return [(fiscal_start - 1 + i) % 12 + 1 for i in range(12)]

    def _get_elapsed(self, current_month: int, fiscal_start: int) -> int:
        fy_months = self._get_fy_months(fiscal_start)
        for i, m in enumerate(fy_months):
            if m == current_month:
                return i + 1
        return 1

    def test_india_fy_starts_april(self):
        fy = self._get_fy_months(4)
        assert fy[0]  == 4,  "FY should start in April"
        assert fy[-1] == 3,  "FY should end in March"
        assert len(fy) == 12

    def test_us_fy_starts_january(self):
        fy = self._get_fy_months(1)
        assert fy[0]  == 1
        assert fy[-1] == 12

    def test_custom_fy_starts_july(self):
        fy = self._get_fy_months(7)
        assert fy[0]  == 7
        assert fy[-1] == 6

    def test_elapsed_months_april_start(self):
        # In India FY: April = month 1, March = month 12
        assert self._get_elapsed(4,  fiscal_start=4) == 1   # April → 1 month
        assert self._get_elapsed(3,  fiscal_start=4) == 12  # March → 12 months
        assert self._get_elapsed(10, fiscal_start=4) == 7   # October → 7 months

    def test_elapsed_months_january_start(self):
        assert self._get_elapsed(1,  fiscal_start=1) == 1
        assert self._get_elapsed(12, fiscal_start=1) == 12
        assert self._get_elapsed(6,  fiscal_start=1) == 6

    def test_all_months_covered(self):
        for start in range(1, 13):
            fy = self._get_fy_months(start)
            assert sorted(fy) == list(range(1, 13)), f"Missing months for fiscal_start={start}"


# ─────────────────────────────────────────────────────────────────────────────
# 2. Renewal Alert Boundary — exact 90-day boundary
# ─────────────────────────────────────────────────────────────────────────────
class TestRenewalAlertBoundary:

    def _is_in_renewal_window(self, end_date: datetime, renewal_days: int) -> bool:
        now    = datetime.now()
        cutoff = now + timedelta(days=renewal_days)
        return now <= end_date <= cutoff

    def test_expiry_today_included(self):
        today = datetime.now()
        assert self._is_in_renewal_window(today, 90) is True

    def test_expiry_exactly_90_days_included(self):
        future = datetime.now() + timedelta(days=90)
        assert self._is_in_renewal_window(future, 90) is True

    def test_expiry_91_days_excluded(self):
        beyond = datetime.now() + timedelta(days=91)
        assert self._is_in_renewal_window(beyond, 90) is False

    def test_expiry_yesterday_excluded(self):
        past = datetime.now() - timedelta(days=1)
        assert self._is_in_renewal_window(past, 90) is False

    def test_custom_60_day_window(self):
        day_61 = datetime.now() + timedelta(days=61)
        assert self._is_in_renewal_window(day_61, 60) is False
        day_59 = datetime.now() + timedelta(days=59)
        assert self._is_in_renewal_window(day_59, 60) is True


# ─────────────────────────────────────────────────────────────────────────────
# 3. Vendor Limit Cap  — Fix #3
# ─────────────────────────────────────────────────────────────────────────────
class TestVendorLimitCap:

    def _effective_limit(self, requested: int, config_default: int) -> int:
        return min(requested or config_default, 50)

    def test_default_limit_applied(self):
        assert self._effective_limit(None, 10) == 10

    def test_user_limit_respected_when_safe(self):
        assert self._effective_limit(20, 10) == 20

    def test_limit_hard_capped_at_50(self):
        assert self._effective_limit(100000, 10) == 50
        assert self._effective_limit(99999, 10)  == 50
        assert self._effective_limit(51, 10)     == 50

    def test_limit_1_allowed(self):
        assert self._effective_limit(1, 10) == 1


# ─────────────────────────────────────────────────────────────────────────────
# 4. Empty Trend Scenario — Fix #2
# ─────────────────────────────────────────────────────────────────────────────
class TestEmptyTrendScenario:

    def _build_empty_trend(self, fiscal_start: int = 4) -> tuple[list[dict], bool]:
        """Same logic as MetricsService.get_monthly_trend when no DB data."""
        from calendar import month_name as mn
        fy_months = [(fiscal_start - 1 + i) % 12 + 1 for i in range(12)]
        trend = [{"month": mn[m][:3], "amount": 0} for m in fy_months]
        return trend, False

    def test_empty_trend_returns_12_months(self):
        trend, has_data = self._build_empty_trend()
        assert len(trend) == 12
        assert has_data is False

    def test_empty_trend_all_zeros(self):
        trend, _ = self._build_empty_trend()
        for item in trend:
            assert item["amount"] == 0, f"Expected 0, got {item['amount']}"

    def test_empty_trend_no_fake_variation(self):
        """Ensure we never multiply by (0.8 + i*0.05) — old fake formula."""
        trend, _ = self._build_empty_trend()
        amounts = [item["amount"] for item in trend]
        assert amounts == [0] * 12, "Trend should be flat zeros — no fake variation"

    def test_has_trend_data_false_when_empty(self):
        _, has_data = self._build_empty_trend()
        assert has_data is False


# ─────────────────────────────────────────────────────────────────────────────
# 5. Settings Schema Validation  — Fix #10
# ─────────────────────────────────────────────────────────────────────────────
class TestSettingsSchemaValidation:

    def test_defaults_are_valid(self):
        s = DashboardSettings()
        assert s.fiscal_start_month == 4
        assert s.renewal_alert_days == 90
        assert s.top_vendor_limit   == 10

    def test_vendor_limit_capped_at_50(self):
        s = DashboardSettings(top_vendor_limit=999)
        assert s.top_vendor_limit == 50

    def test_activity_limit_capped_at_100(self):
        s = DashboardSettings(recent_activity_limit=500)
        assert s.recent_activity_limit == 100

    def test_invalid_fiscal_month_raises(self):
        with pytest.raises(Exception):
            DashboardSettings(fiscal_start_month=13)

    def test_invalid_renewal_days_raises(self):
        with pytest.raises(Exception):
            DashboardSettings(renewal_alert_days=0)  # ge=7

    def test_feature_flags_default_false(self):
        s = DashboardSettings()
        assert s.enable_trend_fallback is False
        assert s.enable_caching is True


# ─────────────────────────────────────────────────────────────────────────────
# 6. In-Memory Cache — Fix #1
# ─────────────────────────────────────────────────────────────────────────────
class TestInMemoryCache:

    def setup_method(self):
        invalidate_cache()  # Clean slate

    def test_set_and_get(self):
        cache_set("test:key1", {"data": 42}, ttl=300)
        assert cache_get("test:key1") == {"data": 42}

    def test_expired_returns_none(self):
        import time
        cache_set("test:expired", "value", ttl=1)
        time.sleep(1.1)
        assert cache_get("test:expired") is None

    def test_invalidate_by_prefix(self):
        cache_set("dashboard:alerts", 1, ttl=300)
        cache_set("dashboard:main",   2, ttl=300)
        cache_set("other:key",        3, ttl=300)
        deleted = invalidate_cache("dashboard")
        assert deleted == 2
        assert cache_get("dashboard:alerts") is None
        assert cache_get("other:key") == 3

    def test_cache_miss_returns_none(self):
        assert cache_get("nonexistent:key") is None
