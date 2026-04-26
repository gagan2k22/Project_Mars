"""
app/utils/settings_schema.py
─────────────────────────────────────────────────────────────────────
Pydantic typed schema for all dashboard/system settings.
Provides validation, type-coercion, and default values in one place.

Fix #10: Move Settings to Typed Schema
Fix #3:  Validate & Cap Query Params
"""

from pydantic import BaseModel, Field, validator


class DashboardSettings(BaseModel):
    """Typed, validated schema for all configurable dashboard settings."""

    fiscal_start_month: int = Field(
        default=4,
        ge=1, le=12,
        description="Month number that starts the fiscal year (1=Jan, 4=Apr)"
    )
    renewal_alert_days: int = Field(
        default=90,
        ge=7, le=365,
        description="Days ahead to flag impending service renewals"
    )
    top_vendor_limit: int = Field(
        default=10,
        ge=1, le=50,
        description="Max vendors returned in Top Vendors chart — capped at 50"
    )
    recent_activity_limit: int = Field(
        default=10,
        ge=1, le=100,
        description="Max rows in Recent Expenditure Activity panel"
    )

    # Feature flags (Fix #9)
    enable_trend_fallback: bool = Field(
        default=False,
        description="If True, use flat-zero fallback when no trend data exists. If False, return empty state."
    )
    enable_caching: bool = Field(
        default=True,
        description="Enable in-memory result caching for dashboard queries"
    )
    cache_ttl_seconds: int = Field(
        default=300,
        ge=30, le=3600,
        description="Cache time-to-live in seconds"
    )

    @validator("top_vendor_limit")
    def cap_vendor_limit(cls, v):
        """Hard cap to prevent abuse (?vendor_limit=100000)."""
        return min(v, 50)

    @validator("recent_activity_limit")
    def cap_activity_limit(cls, v):
        return min(v, 100)

    class Config:
        # Allow extra fields from DB without breaking
        extra = "ignore"


class SettingsVersion(BaseModel):
    """Track settings changes over time for audit & consistency."""
    key: str
    value: str
    effective_from: str   # ISO date string e.g. "2025-04-01"
    changed_by: int | None = None
    change_reason: str | None = None
