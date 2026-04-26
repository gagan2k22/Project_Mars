"""
app/utils/feature_flags.py
─────────────────────────────────────────────────────────────────────
Fix #9: Feature flag system with:
  - Global on/off flags
  - Percentage rollout (A/B testing)
  - User-based targeting
  - All flags stored in system_settings table (DB-driven)

Usage:
    from app.utils.feature_flags import FeatureFlags
    ff = FeatureFlags(db)

    # Simple on/off
    if ff.is_enabled("enable_new_dashboard"):
        ...

    # % rollout — enabled for X% of users
    if ff.is_enabled_for_user("beta_charts", user_id=42):
        ...
"""

import hashlib
from sqlalchemy.orm import Session
from app.models.schemas import SystemSetting


class FeatureFlags:
    """
    DB-backed feature flag evaluator.
    Flag keys follow convention: ff_<name>

    Flag values in DB:
      "true"       → always on
      "false"      → always off
      "50"         → 50% rollout (integer = percentage)
    """

    # Default flags and their default values
    REGISTRY = {
        "ff_enable_new_dashboard":   "true",
        "ff_enable_trend_fallback":  "false",
        "ff_enable_caching":         "true",
        "ff_enable_exports":         "true",
        "ff_beta_charts":            "0",       # disabled by default
        "ff_precomputed_metrics":    "0",       # disabled — future feature
        "ff_background_jobs":        "false",
    }

    def __init__(self, db: Session):
        self.db    = db
        self._raw  = self._load()

    def _load(self) -> dict[str, str]:
        """Load all ff_ keys from system_settings."""
        rows = self.db.query(SystemSetting)\
                      .filter(SystemSetting.key.like("ff_%")).all()
        base = dict(self.REGISTRY)           # defaults
        for r in rows:
            base[r.key] = r.value            # DB overrides
        return base

    def is_enabled(self, flag: str) -> bool:
        """Return True if flag is globally enabled."""
        val = self._raw.get(f"ff_{flag}",
              self._raw.get(flag, "false")).strip().lower()
        if val in ("true", "1", "yes"):
            return True
        if val in ("false", "0", "no"):
            return False
        # Treat as percentage — enabled globally if 100
        try:
            return int(val) >= 100
        except ValueError:
            return False

    def is_enabled_for_user(self, flag: str, user_id: int) -> bool:
        """
        % rollout: deterministically assign user to on/off bucket.
        Same user always gets the same result for a given flag.
        """
        val = self._raw.get(f"ff_{flag}",
              self._raw.get(flag, "false")).strip().lower()

        if val in ("true", "1", "yes"):
            return True
        if val in ("false", "0", "no"):
            return False

        try:
            pct = int(val)
        except ValueError:
            return False

        # Deterministic hash (no randomness — user always same bucket)
        digest = int(hashlib.sha256(f"{flag}:{user_id}".encode()).hexdigest(), 16)
        bucket = digest % 100   # 0-99
        return bucket < pct

    def all_flags(self) -> dict[str, str]:
        """Return all flag names and their current raw values."""
        return dict(self._raw)

    @staticmethod
    def seed_defaults(db: Session) -> None:
        """Insert default feature flags into DB if not present."""
        for key, default_val in FeatureFlags.REGISTRY.items():
            exists = db.query(SystemSetting).filter(SystemSetting.key == key).first()
            if not exists:
                db.add(SystemSetting(
                    key=key,
                    value=default_val,
                    description=f"Feature flag: {key.replace('ff_', '').replace('_', ' ')}"
                ))
        db.commit()
