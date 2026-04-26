"""
app/services/metrics_service.py
─────────────────────────────────────────────────────────────────────
Fix #5: Normalize All Calculations in One Service Layer

All financial metric calculations are centralized here.
- Reusable across multiple API routes
- Independently testable
- No business logic in route handlers

Usage:
    from app.services.metrics_service import MetricsService
    svc = MetricsService(db)
    result = svc.get_summary(entity_name="01 - JPM Corporate", fy="FY26")
"""

from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from app.models.schemas import FYFinancials, ServiceMaster, ActualApproval, SystemSetting
from app.utils.settings_schema import DashboardSettings
from app.utils.cache import cache_result, invalidate_cache
from calendar import month_name
from datetime import datetime, timedelta
import re


class MetricsService:
    """
    Central service for all dashboard financial calculations.
    All methods are pure functions of DB state — no side effects.
    """

    def __init__(self, db: Session):
        self.db = db
        self.settings = self._load_settings()

    # ─── Settings loader ─────────────────────────────────────────────────────
    def _load_settings(self) -> DashboardSettings:
        rows = self.db.query(SystemSetting).all()
        raw = {r.key: r.value for r in rows}
        return DashboardSettings(
            fiscal_start_month=int(raw.get("fiscal_start_month", 4)),
            renewal_alert_days=int(raw.get("renewal_alert_days", 90)),
            top_vendor_limit=int(raw.get("top_vendor_limit", 10)),
            recent_activity_limit=int(raw.get("recent_activity_limit", 10)),
            enable_trend_fallback=raw.get("enable_trend_fallback", "false").lower() == "true",
            enable_caching=raw.get("enable_caching", "true").lower() == "true",
            cache_ttl_seconds=int(raw.get("cache_ttl_seconds", 300)),
        )

    # ─── Fiscal calendar helpers ──────────────────────────────────────────────
    def get_fy_months(self) -> list[int]:
        start = self.settings.fiscal_start_month
        return [(start - 1 + i) % 12 + 1 for i in range(12)]

    def get_elapsed_months(self, current_month: int) -> int:
        fy_months = self.get_fy_months()
        for i, m in enumerate(fy_months):
            if m == current_month:
                return i + 1
        return 1

    def _base_financials(self, entity_name: str | None, fy: str | None):
        q = self.db.query(FYFinancials).join(ServiceMaster)
        if entity_name:
            q = q.filter(ServiceMaster.po_entity == entity_name)
        if fy:
            q = q.filter(FYFinancials.fy == fy)
        return q

    def get_summary(self, entity_name: str | None = None, fy: str | None = None) -> dict:
        # 1. Main FY Data
        base = self._base_financials(entity_name, fy)
        row = base.with_entities(
            func.sum(FYFinancials.budget).label("b"),
            func.sum(FYFinancials.actuals).label("a"),
        ).first()

        total_budget  = float(row.b or 0)
        total_actuals = float(row.a or 0)
        
        # 2. Dynamic Comparative Data
        # Extract year from current FY string (e.g. "FY2027" -> 2027)
        try:
            current_year_num = int(re.search(r'\d+', fy).group())
            prev_fy = f"FY{current_year_num - 1}"
            prior_fy = f"FY{current_year_num - 2}"
        except:
            prev_fy = "FY2026"
            prior_fy = "FY2025"

        def _get_annual_sum(target_fy):
            r = self._base_financials(entity_name, target_fy).with_entities(
                func.sum(FYFinancials.budget).label("b"),
                func.sum(FYFinancials.actuals).label("a"),
            ).first()
            return float(r.b or 0), float(r.a or 0)

        prev_b, prev_a = _get_annual_sum(prev_fy)
        prior_b, prior_a = _get_annual_sum(prior_fy)

        now     = datetime.now()
        elapsed = self.get_elapsed_months(now.month)

        ytd_budget       = (total_budget / 12) * elapsed
        projected_budget = (total_actuals / elapsed) * 12 if elapsed else 0
        utilization      = round((total_actuals / total_budget * 100), 1) if total_budget else 0

        # Total Contracts count
        contract_count = self.db.query(func.count(ServiceMaster.id)).filter(ServiceMaster.deleted_at == None).scalar() or 0
        new_inits = self.db.query(func.count(ServiceMaster.id)).filter(
            ServiceMaster.deleted_at == None, 
            ServiceMaster.initiative_type.ilike('%NEW%')
        ).scalar() or 0

        return {
            "budget":          total_budget,
            "actuals":         total_actuals,
            "ytdBudget":       ytd_budget,
            "ytdActuals":      total_actuals,
            "projectedBudget": projected_budget,
            "variance":        total_budget - total_actuals,
            "utilization":     utilization,
            # Comparison fields for Dashboard.jsx (Dynamic)
            "prev_fy_budget":  prev_b,
            "prev_fy_actuals": prev_a,
            "prior_fy_actuals": prior_a,
            "prev_fy_label":   prev_fy,
            "prior_fy_label":  prior_fy,
            "total_contracts": contract_count,
            "new_initiative_count": new_inits
        }

    # ─── Utilization ─────────────────────────────────────────────────────────
    def get_utilization(self, entity_name: str | None = None, fy: str | None = None) -> float:
        base = self._base_financials(entity_name, fy)
        row = base.with_entities(
            func.sum(FYFinancials.budget).label("b"),
            func.sum(FYFinancials.actuals).label("a"),
        ).first()
        b = float(row.b or 0)
        a = float(row.a or 0)
        return round((a / b * 100), 1) if b else 0.0

    # ─── Tower Distribution ───────────────────────────────────────────────────
    def get_tower_distribution(self, entity_name: str | None = None, fy: str | None = None) -> list[dict]:
        base = self._base_financials(entity_name, fy)
        rows = base.with_entities(
            ServiceMaster.tower,
            func.sum(FYFinancials.budget).label("budget"),
            func.sum(FYFinancials.actuals).label("actuals"),
        ).group_by(ServiceMaster.tower).all()
        return [{"tower": r.tower or "Unassigned", "budget": float(r.budget or 0), "actuals": float(r.actuals or 0)} for r in rows]

    # ─── Budget Head Distribution ─────────────────────────────────────────────
    def get_budget_head_distribution(self, entity_name: str | None = None, fy: str | None = None) -> list[dict]:
        base = self._base_financials(entity_name, fy)
        rows = base.with_entities(
            ServiceMaster.budget_head,
            func.sum(FYFinancials.budget).label("budget"),
            func.sum(FYFinancials.actuals).label("actuals"),
        ).group_by(ServiceMaster.budget_head)\
         .order_by(func.sum(FYFinancials.budget).desc()).all()
        return [{"budgetHead": r.budget_head or "Unassigned", "budget": float(r.budget or 0), "actuals": float(r.actuals or 0)} for r in rows]

    # ─── Top Vendors ──────────────────────────────────────────────────────────
    def get_top_vendors(self, entity_name: str | None = None, fy: str | None = None, limit: int | None = None) -> list[dict]:
        effective_limit = min(limit or self.settings.top_vendor_limit, 50)  # #3 cap
        base = self._base_financials(entity_name, fy)
        rows = base.with_entities(
            ServiceMaster.vendor,
            func.sum(FYFinancials.actuals).label("spend"),
        ).group_by(ServiceMaster.vendor)\
         .order_by(func.sum(FYFinancials.actuals).desc())\
         .limit(effective_limit).all()
        return [{"vendor": r.vendor or "Unknown", "actuals": float(r.spend or 0)} for r in rows]

    # ─── Monthly Trend ────────────────────────────────────────────────────────
    def get_monthly_trend(self, entity_name: str | None = None, fy: str | None = None) -> tuple[list[dict], bool]:
        """Returns (monthly_trend_data, has_real_data)."""
        q = self.db.query(
            func.strftime('%m', ActualApproval.requested_at).label('month'),
            func.sum(ActualApproval.requested_actual).label('amount')
        ).filter(ActualApproval.status == 'APPROVED')

        if entity_name or fy:
            q = q.join(ServiceMaster)
            if entity_name:
                q = q.filter(ServiceMaster.po_entity == entity_name)
            if fy:
                # Optimized join for trend filtering
                q = q.join(FYFinancials, ServiceMaster.id == FYFinancials.service_id).filter(FYFinancials.fy == fy)

        results = q.group_by('month').order_by('month').all()
        fy_months = self.get_fy_months()

        if results:
            month_map = {int(r.month): float(r.amount) for r in results}
            return (
                [{"month": month_name[m][:3], "amount": month_map.get(m, 0)} for m in fy_months],
                True
            )
        # Honest empty state — no fake data (Fix #2 removal)
        return (
            [{"month": month_name[m][:3], "amount": 0} for m in fy_months],
            False
        )

    # ─── Growth Percentage ────────────────────────────────────────────────────
    def get_growth_pct(self, monthly_trend: list[dict]) -> float:
        now = datetime.now()
        fy_months = self.get_fy_months()
        curr_idx  = fy_months.index(now.month) if now.month in fy_months else 0
        prev_idx  = curr_idx - 1 if curr_idx > 0 else 0
        prev_m    = fy_months[prev_idx]

        curr = next((x["amount"] for x in monthly_trend if x["month"] == month_name[now.month][:3]), 0)
        prev = next((x["amount"] for x in monthly_trend if x["month"] == month_name[prev_m][:3]), 0)

        if prev > 0:
            return round(((curr - prev) / prev) * 100, 2)
        return 100.0 if curr > 0 else 0.0

    # ─── Operational Alerts ───────────────────────────────────────────────────
    def get_operational_alerts(self, entity_name: str | None = None, fy: str | None = None) -> dict:
        def _count(status):
            q = self.db.query(func.count(ActualApproval.id)).join(ServiceMaster)\
                       .filter(ActualApproval.status == status)
            if entity_name:
                q = q.filter(ServiceMaster.po_entity == entity_name)
            if fy:
                q = q.filter(ServiceMaster.uid.like(f"%{fy}%"))
            return q.scalar() or 0

        overrun_q = self.db.query(func.count(FYFinancials.id)).join(ServiceMaster)\
                           .filter(FYFinancials.actuals > FYFinancials.budget)
        if entity_name:
            overrun_q = overrun_q.filter(ServiceMaster.po_entity == entity_name)
        if fy:
            overrun_q = overrun_q.filter(ServiceMaster.uid.like(f"%{fy}%"))

        return {
            "approved":       _count("APPROVED"),
            "pending":        _count("PENDING_APPROVAL"),
            "rejected":       _count("REJECTED"),
            "budget_overruns": overrun_q.scalar() or 0,
            "utilization":    self.get_utilization(entity_name, fy),
        }

    # ─── Recent Activity ──────────────────────────────────────────────────────
    def get_recent_activity(self, entity_name: str | None = None, fy: str | None = None, limit: int | None = None) -> list[dict]:
        effective_limit = min(limit or self.settings.recent_activity_limit, 100)
        STATUS_COLOR = {
            "APPROVED":         "#1cc88a",
            "PENDING_APPROVAL": "#f6c23e",
            "REJECTED":         "#e74a3b",
        }
        q = self.db.query(ActualApproval).join(ServiceMaster)\
                   .filter(ActualApproval.status.in_(["APPROVED", "PENDING_APPROVAL", "REJECTED"]))
        if entity_name:
            q = q.filter(ServiceMaster.po_entity == entity_name)
        if fy:
            q = q.filter(ServiceMaster.uid.like(f"%{fy}%"))

        rows = q.order_by(desc(ActualApproval.requested_at)).limit(effective_limit).all()
        result = []
        for r in rows:
            s = r.service
            result.append({
                "id":     r.id,
                "name":   (s.service or s.description or s.uid) if s else "N/A",
                "entity": s.po_entity if s else "N/A",
                "vendor": s.vendor if s else "N/A",
                "date":   r.requested_at.strftime("%d/%m/%Y") if r.requested_at else "N/A",
                "amount": r.requested_actual or 0,
                "status": r.status.replace("_", " ").title(),
                "color":  STATUS_COLOR.get(r.status, "#64748b"),
            })
        return result

    # ─── Pending Renewals ─────────────────────────────────────────────────────
    def get_pending_renewals(self, entity_name: str | None = None, fy: str | None = None) -> list[dict]:
        now    = datetime.now()
        cutoff = now + timedelta(days=self.settings.renewal_alert_days)
        q = self.db.query(ServiceMaster).filter(
            ServiceMaster.archived == False,
            ServiceMaster.end_date >= now,
            ServiceMaster.end_date <= cutoff,
        )
        if entity_name:
            q = q.filter(ServiceMaster.po_entity == entity_name)
        if fy:
            q = q.filter(ServiceMaster.uid.like(f"%{fy}%"))

        limit = min(self.settings.top_vendor_limit, 50)
        rows = q.order_by(ServiceMaster.end_date.asc()).limit(limit).all()
        return [{
            "id":       r.id,
            "service":  r.service or r.description or r.uid,
            "vendor":   r.vendor,
            "po_entity": r.po_entity,
            "end_date": r.end_date.strftime("%Y-%m-%d") if r.end_date else None,
            "uid":      r.uid,
        } for r in rows]

    # ─── Cache invalidation ───────────────────────────────────────────────────
    @staticmethod
    def bust_cache():
        """Call when settings change to force fresh data."""
        return invalidate_cache(prefix="dashboard")
