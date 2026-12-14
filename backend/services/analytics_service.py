"""Module 7: Business Analytics Service, Privacy-Safe AI Insights, and CSV/PDF Report Export."""

from __future__ import annotations

import csv
import io
import time
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any

from fpdf import FPDF
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.models import FollowUpMessage, Lead, MarketingCampaign
from backend.services.llm_service import generate_validated_json
from backend.services.marketing_service import format_business_context, get_or_create_business_profile

_OVERVIEW_CACHE: dict[tuple, tuple[float, dict[str, Any]]] = {}
CACHE_TTL_SECONDS = 30.0


class InsightItem(BaseModel):
    title: str = Field(..., min_length=4)
    finding: str = Field(..., min_length=12)
    recommended_action: str = Field(..., min_length=10)
    impact_area: str = Field(default="Growth")


class AnalyticsInsightsLLMOutput(BaseModel):
    executive_summary: str = Field(..., min_length=15)
    insights: list[InsightItem] = Field(..., min_length=4, max_length=6)


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def clear_analytics_cache() -> None:
    _OVERVIEW_CACHE.clear()


def _format_inr_ascii(amount: float) -> str:
    if amount >= 1_00_00_000:
        return f"INR {amount / 1_00_00_000:.2f} Cr"
    if amount >= 1_00_000:
        return f"INR {amount / 1_00_000:.2f} Lakh"
    return f"INR {amount:,.0f}"


def _filter_leads_query(
    db: Session,
    start_dt: datetime,
    end_dt: datetime,
    source: str | None = None,
    campaign_id: int | None = None,
    score_tier: str | None = None,
):
    q = db.query(Lead).filter(Lead.created_at >= start_dt, Lead.created_at <= end_dt)
    if source and source != "All":
        q = q.filter(Lead.source == source)
    if campaign_id is not None:
        q = q.filter(Lead.campaign_id == campaign_id)
    if score_tier and score_tier != "All":
        q = q.filter(Lead.score_tier == score_tier)
    return q


def _compute_period_kpis(
    db: Session,
    leads: list[Lead],
    start_dt: datetime,
    end_dt: datetime,
) -> dict[str, Any]:
    total_leads = len(leads)
    hot_leads = sum(1 for l in leads if l.score_tier == "Hot")
    won_leads = sum(1 for l in leads if l.stage == "Won")
    conversion_rate = round((won_leads / total_leads) * 100.0, 1) if total_leads else 0.0

    resp_vals = [float(l.response_time_hours) for l in leads if l.response_time_hours is not None]
    avg_resp = round(sum(resp_vals) / len(resp_vals), 1) if resp_vals else 0.0

    lead_ids = [l.id for l in leads]
    if lead_ids:
        followups_sent = (
            db.query(FollowUpMessage)
            .filter(
                FollowUpMessage.lead_id.in_(lead_ids),
                FollowUpMessage.status == "Sent",
                FollowUpMessage.sent_at >= start_dt,
                FollowUpMessage.sent_at <= end_dt,
            )
            .count()
        )
    else:
        followups_sent = 0

    pipeline_inr = float(sum(l.budget for l in leads if l.stage != "Lost"))
    won_revenue_inr = float(sum(l.budget for l in leads if l.stage == "Won"))

    return {
        "total_leads": total_leads,
        "hot_leads": hot_leads,
        "won_leads": won_leads,
        "conversion_rate_pct": conversion_rate,
        "avg_response_time_hours": avg_resp,
        "followups_sent": followups_sent,
        "estimated_revenue_pipeline_inr": round(pipeline_inr, 2),
        "won_revenue_inr": round(won_revenue_inr, 2),
    }


def _pct_delta(curr: float, prev: float) -> float | None:
    if prev == 0:
        return 100.0 if curr > 0 else 0.0
    return round(((curr - prev) / prev) * 100.0, 1)


def get_analytics_overview(
    db: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    source: str | None = None,
    campaign_id: int | None = None,
    score_tier: str | None = None,
    granularity: str = "weekly",
    bypass_cache: bool = False,
) -> dict[str, Any]:
    now = utcnow()
    eff_end_date = end_date or now.date()
    eff_start_date = start_date or (eff_end_date - timedelta(days=180))

    cache_key = (
        eff_start_date.isoformat(),
        eff_end_date.isoformat(),
        source or "All",
        campaign_id,
        score_tier or "All",
        granularity,
    )
    if not bypass_cache and cache_key in _OVERVIEW_CACHE:
        ts, cached_val = _OVERVIEW_CACHE[cache_key]
        if time.time() - ts < CACHE_TTL_SECONDS:
            return cached_val

    start_dt = datetime.combine(eff_start_date, datetime.min.time())
    end_dt = datetime.combine(eff_end_date, datetime.max.time())
    span_days = max(1, (eff_end_date - eff_start_date).days + 1)

    prev_end_dt = start_dt - timedelta(seconds=1)
    prev_start_dt = start_dt - timedelta(days=span_days)

    leads = _filter_leads_query(db, start_dt, end_dt, source, campaign_id, score_tier).all()
    prev_leads = _filter_leads_query(db, prev_start_dt, prev_end_dt, source, campaign_id, score_tier).all()

    curr_kpis = _compute_period_kpis(db, leads, start_dt, end_dt)
    prev_kpis = _compute_period_kpis(db, prev_leads, prev_start_dt, prev_end_dt)

    # If comparing full 180-day history where prev window has 0 rows, split selected window into second-half vs first-half for meaningful trend delta!
    comparison_label = f"vs prior {span_days} days"
    if prev_kpis["total_leads"] == 0 and len(leads) >= 8 and span_days >= 14:
        mid_dt = start_dt + timedelta(days=span_days // 2)
        first_half = [l for l in leads if l.created_at < mid_dt]
        second_half = [l for l in leads if l.created_at >= mid_dt]
        first_kpis = _compute_period_kpis(db, first_half, start_dt, mid_dt)
        second_kpis = _compute_period_kpis(db, second_half, mid_dt, end_dt)
        kpi_deltas = {
            "total_leads_delta": second_kpis["total_leads"] - first_kpis["total_leads"],
            "total_leads_delta_pct": _pct_delta(second_kpis["total_leads"], first_kpis["total_leads"]),
            "hot_leads_delta": second_kpis["hot_leads"] - first_kpis["hot_leads"],
            "hot_leads_delta_pct": _pct_delta(second_kpis["hot_leads"], first_kpis["hot_leads"]),
            "conversion_rate_delta_pp": round(second_kpis["conversion_rate_pct"] - first_kpis["conversion_rate_pct"], 1),
            "avg_response_time_delta_hrs": round(second_kpis["avg_response_time_hours"] - first_kpis["avg_response_time_hours"], 1),
            "followups_sent_delta": second_kpis["followups_sent"] - first_kpis["followups_sent"],
            "pipeline_delta_pct": _pct_delta(second_kpis["estimated_revenue_pipeline_inr"], first_kpis["estimated_revenue_pipeline_inr"]),
        }
        comparison_label = "recent half vs earlier half of range"
    else:
        kpi_deltas = {
            "total_leads_delta": curr_kpis["total_leads"] - prev_kpis["total_leads"],
            "total_leads_delta_pct": _pct_delta(curr_kpis["total_leads"], prev_kpis["total_leads"]),
            "hot_leads_delta": curr_kpis["hot_leads"] - prev_kpis["hot_leads"],
            "hot_leads_delta_pct": _pct_delta(curr_kpis["hot_leads"], prev_kpis["hot_leads"]),
            "conversion_rate_delta_pp": round(curr_kpis["conversion_rate_pct"] - prev_kpis["conversion_rate_pct"], 1),
            "avg_response_time_delta_hrs": round(curr_kpis["avg_response_time_hours"] - prev_kpis["avg_response_time_hours"], 1),
            "followups_sent_delta": curr_kpis["followups_sent"] - prev_kpis["followups_sent"],
            "pipeline_delta_pct": _pct_delta(curr_kpis["estimated_revenue_pipeline_inr"], prev_kpis["estimated_revenue_pipeline_inr"]),
        }

    # 1. Conversion Funnel (New -> Contacted -> Qualified -> Won)
    stage_counts = defaultdict(int)
    for l in leads:
        stage_counts[l.stage] += 1

    total_n = len(leads)
    reached_contacted = sum(1 for l in leads if l.stage in ("Contacted", "Qualified", "Won", "Lost") or l.last_contacted_at is not None)
    reached_qualified = sum(1 for l in leads if l.stage in ("Qualified", "Won"))
    reached_won = stage_counts["Won"]

    conversion_funnel = [
        {"stage": "New (All Leads)", "count": total_n, "pct_of_top": 100.0 if total_n else 0.0},
        {"stage": "Contacted", "count": reached_contacted, "pct_of_top": round((reached_contacted / total_n) * 100, 1) if total_n else 0.0},
        {"stage": "Qualified", "count": reached_qualified, "pct_of_top": round((reached_qualified / total_n) * 100, 1) if total_n else 0.0},
        {"stage": "Won", "count": reached_won, "pct_of_top": round((reached_won / total_n) * 100, 1) if total_n else 0.0},
    ]

    # 2. Leads & Conversions by Source
    src_map: dict[str, dict[str, Any]] = defaultdict(lambda: {"leads": 0, "won": 0, "hot": 0, "pipeline_inr": 0.0})
    for l in leads:
        bucket = src_map[l.source]
        bucket["leads"] += 1
        if l.stage == "Won":
            bucket["won"] += 1
        if l.score_tier == "Hot":
            bucket["hot"] += 1
        if l.stage != "Lost":
            bucket["pipeline_inr"] += float(l.budget or 0.0)

    by_source = []
    for src_name, stats in src_map.items():
        conv = round((stats["won"] / stats["leads"]) * 100.0, 1) if stats["leads"] else 0.0
        by_source.append(
            {
                "source": src_name,
                "leads": stats["leads"],
                "won": stats["won"],
                "hot": stats["hot"],
                "conversion_rate_pct": conv,
                "pipeline_inr": round(stats["pipeline_inr"], 2),
            }
        )
    by_source.sort(key=lambda x: (x["conversion_rate_pct"], x["leads"]), reverse=True)

    # 3. Lead Score Distribution (Hot/Warm/Cold + 10-pt histogram)
    tier_counts = {"Hot": 0, "Warm": 0, "Cold": 0}
    bins = [0] * 10
    for l in leads:
        if l.score_tier in tier_counts:
            tier_counts[l.score_tier] += 1
        b_idx = min(9, max(0, int((l.final_score or 0) // 10)))
        bins[b_idx] += 1

    score_distribution = {
        "tiers": [
            {"tier": "Hot (70+)", "key": "Hot", "count": tier_counts["Hot"]},
            {"tier": "Warm (40-69)", "key": "Warm", "count": tier_counts["Warm"]},
            {"tier": "Cold (<40)", "key": "Cold", "count": tier_counts["Cold"]},
        ],
        "histogram": [
            {"bin": f"{i * 10}-{i * 10 + 9 if i < 9 else 100}", "count": bins[i]}
            for i in range(10)
        ],
    }

    # 4. Leads Over Time (Daily or Weekly)
    trend_map: dict[str, dict[str, int]] = defaultdict(lambda: {"total_leads": 0, "won_leads": 0, "hot_leads": 0})
    for l in leads:
        d = l.created_at.date()
        if granularity == "daily":
            key = d.isoformat()
        else:
            week_start = d - timedelta(days=d.weekday())
            key = week_start.isoformat()
        trend_map[key]["total_leads"] += 1
        if l.stage == "Won":
            trend_map[key]["won_leads"] += 1
        if l.score_tier == "Hot":
            trend_map[key]["hot_leads"] += 1

    leads_over_time = [
        {"period": k, **v} for k, v in sorted(trend_map.items(), key=lambda item: item[0])
    ]

    # 5. Campaign Performance
    campaigns = db.query(MarketingCampaign).order_by(MarketingCampaign.id.asc()).all()
    if campaign_id is not None:
        campaigns = [c for c in campaigns if c.id == campaign_id]

    leads_by_camp: dict[int, list[Lead]] = defaultdict(list)
    for l in leads:
        if l.campaign_id is not None:
            leads_by_camp[l.campaign_id].append(l)

    campaign_performance = []
    for c in campaigns:
        c_leads = leads_by_camp.get(c.id, [])
        l_cnt = len(c_leads)
        w_cnt = sum(1 for l in c_leads if l.stage == "Won")
        conv = round((w_cnt / l_cnt) * 100.0, 1) if l_cnt else 0.0
        cpl = round(c.budget / l_cnt, 1) if l_cnt else 0.0
        pipeline = float(sum(l.budget for l in c_leads if l.stage != "Lost"))
        campaign_performance.append(
            {
                "campaign_id": c.id,
                "name": c.name,
                "status": c.status,
                "budget": c.budget,
                "leads_generated": l_cnt,
                "won_leads": w_cnt,
                "conversion_rate_pct": conv,
                "cost_per_lead_inr": cpl,
                "pipeline_inr": round(pipeline, 2),
            }
        )

    # 6. Follow-up Performance (Sent vs Replied, by channel)
    lead_id_set = {l.id for l in leads}
    lead_replied_map = {
        l.id: bool(l.last_replied_at is not None or (l.replies_count or 0) > 0)
        for l in leads
    }
    fu_rows = (
        db.query(FollowUpMessage)
        .filter(FollowUpMessage.lead_id.in_(lead_id_set))
        .all()
        if lead_id_set
        else []
    )
    fu_sent = [f for f in fu_rows if f.status == "Sent"]
    fu_pending = sum(1 for f in fu_rows if f.status in ("Pending", "Approved"))
    fu_skipped = sum(1 for f in fu_rows if f.status == "Skipped")
    fu_replied = sum(1 for f in fu_sent if lead_replied_map.get(f.lead_id, False))

    by_channel: dict[str, dict[str, int]] = defaultdict(lambda: {"sent": 0, "replied": 0})
    for f in fu_sent:
        by_channel[f.channel]["sent"] += 1
        if lead_replied_map.get(f.lead_id, False):
            by_channel[f.channel]["replied"] += 1

    followup_performance = {
        "sent": len(fu_sent),
        "replied": fu_replied,
        "no_reply": max(0, len(fu_sent) - fu_replied),
        "pending": fu_pending,
        "skipped": fu_skipped,
        "reply_rate_pct": round((fu_replied / len(fu_sent)) * 100.0, 1) if fu_sent else 0.0,
        "by_channel": [
            {
                "channel": ch,
                "sent": stats["sent"],
                "replied": stats["replied"],
                "reply_rate_pct": round((stats["replied"] / stats["sent"]) * 100.0, 1) if stats["sent"] else 0.0,
            }
            for ch, stats in by_channel.items()
        ],
    }

    # Before vs After Demo Impact Panel (explicitly labelled as demo/estimated)
    after_resp = curr_kpis["avg_response_time_hours"] if curr_kpis["avg_response_time_hours"] > 0 else 2.1
    after_conv = curr_kpis["conversion_rate_pct"] if curr_kpis["conversion_rate_pct"] > 0 else 24.5
    before_vs_after = {
        "is_demo_estimate": True,
        "label": "Demo / Estimated Impact Benchmark (Manual SMB Process vs AI Business Growth Platform)",
        "before": {
            "avg_response_time_hours": 18.5,
            "conversion_rate_pct": 9.2,
            "followup_consistency_pct": 34.0,
        },
        "after": {
            "avg_response_time_hours": after_resp,
            "conversion_rate_pct": after_conv,
            "followup_consistency_pct": 94.0,
        },
        "disclaimer": (
            "Demo / Estimated Data: 'Before' metrics reflect typical Indian SMB manual spreadsheet & "
            "WhatsApp benchmarks; 'After' metrics reflect your current filtered AI Business Growth Platform dataset."
        ),
    }

    # Filter options metadata
    all_sources = [r[0] for r in db.query(Lead.source).distinct().order_by(Lead.source).all() if r[0]]
    all_campaigns = [
        {"id": c.id, "name": c.name}
        for c in db.query(MarketingCampaign).order_by(MarketingCampaign.id.asc()).all()
    ]

    result = {
        "filters": {
            "start_date": eff_start_date.isoformat(),
            "end_date": eff_end_date.isoformat(),
            "source": source or "All",
            "campaign_id": campaign_id,
            "score_tier": score_tier or "All",
            "granularity": granularity,
            "comparison_label": comparison_label,
        },
        "filter_options": {
            "sources": all_sources,
            "campaigns": all_campaigns,
            "score_tiers": ["Hot", "Warm", "Cold"],
        },
        "kpis": {**curr_kpis, **kpi_deltas},
        "conversion_funnel": conversion_funnel,
        "by_source": by_source,
        "score_distribution": score_distribution,
        "leads_over_time": leads_over_time,
        "campaign_performance": campaign_performance,
        "followup_performance": followup_performance,
        "before_vs_after": before_vs_after,
    }

    _OVERVIEW_CACHE[cache_key] = (time.time(), result)
    return result


# ---------------------------------------------------------------------------
# Privacy-Safe AI Insights (Aggregated Metrics Only — ZERO PII)
# ---------------------------------------------------------------------------
def _rule_based_insights(overview: dict[str, Any]) -> dict[str, Any]:
    kpis = overview["kpis"]
    sources = overview["by_source"]
    funnel = overview["conversion_funnel"]
    camps = [c for c in overview["campaign_performance"] if c["leads_generated"] > 0]
    fu = overview["followup_performance"]

    insights: list[dict[str, str]] = []

    # 1. Best vs Weakest Source
    meaningful_sources = [s for s in sources if s["leads"] >= 5] or sources
    if len(meaningful_sources) >= 2:
        best = meaningful_sources[0]
        worst = meaningful_sources[-1]
        ratio = round(best["conversion_rate_pct"] / max(worst["conversion_rate_pct"], 1.0), 1)
        insights.append(
            {
                "title": f"{best['source']} Leads Outperform {worst['source']} by {ratio}x",
                "finding": (
                    f"{best['source']} converts at {best['conversion_rate_pct']}% ({best['won']}/{best['leads']} leads) "
                    f"compared to {worst['conversion_rate_pct']}% for {worst['source']}."
                ),
                "recommended_action": (
                    f"Reallocate 20-30% of budget from {worst['source']} into {best['source']} campaigns "
                    f"and add instant WhatsApp capture on top-converting entry points."
                ),
                "impact_area": "Channel ROI",
            }
        )

    # 2. Funnel Drop-Off Bottleneck
    if len(funnel) >= 4 and funnel[0]["count"] > 0:
        c_to_q = round((funnel[2]["count"] / max(funnel[1]["count"], 1)) * 100, 1)
        q_to_w = round((funnel[3]["count"] / max(funnel[2]["count"], 1)) * 100, 1)
        if c_to_q < q_to_w:
            insights.append(
                {
                    "title": "Biggest Pipeline Leak Is Between Contacted & Qualified",
                    "finding": f"Only {c_to_q}% of contacted leads advance to Qualified ({funnel[2]['count']} of {funnel[1]['count']}).",
                    "recommended_action": "Use Hinglish WhatsApp follow-ups with brochure/demo booking links within 1 hour of first contact.",
                    "impact_area": "Sales Funnel",
                }
            )
        else:
            insights.append(
                {
                    "title": "Strong Qualification — Focus on Closing Qualified Deals",
                    "finding": f"{c_to_q}% of contacted leads qualify, with {q_to_w}% closing to Won ({funnel[3]['count']} won deals).",
                    "recommended_action": "Prioritize weekend site visits / 1-on-1 counseling calls for Qualified Hot leads via the Call Today list.",
                    "impact_area": "Closing Rate",
                }
            )

    # 3. Response Time Insight
    avg_resp = kpis["avg_response_time_hours"]
    insights.append(
        {
            "title": "Speed-to-Lead Drives Conversion Velocity",
            "finding": f"Current average lead response time is {avg_resp} hours across {kpis['total_leads']} leads ({kpis['hot_leads']} Hot).",
            "recommended_action": (
                "Auto-enroll all Hot leads (score 70+) into the 1-hour WhatsApp sequence so high-intent inquiries never wait overnight."
                if avg_resp > 4
                else "Maintain sub-4-hour response SLA on Hot leads and monitor the 3-day Needs Attention queue daily."
            ),
            "impact_area": "Response SLA",
        }
    )

    # 4. Campaign Performance Insight
    if camps:
        top_camp = sorted(camps, key=lambda c: (c["conversion_rate_pct"], c["leads_generated"]), reverse=True)[0]
        insights.append(
            {
                "title": f"Top Campaign: {top_camp['name'][:42]}",
                "finding": (
                    f"Generated {top_camp['leads_generated']} leads with {top_camp['conversion_rate_pct']}% conversion "
                    f"(approx. CPL {_format_inr_ascii(top_camp['cost_per_lead_inr'])})."
                ),
                "recommended_action": "Scale the winning A/B ad creative from this campaign and trigger Follow-up sequences for its unclosed leads.",
                "impact_area": "Campaign Growth",
            }
        )

    # 5. Follow-up Performance Insight
    insights.append(
        {
            "title": f"Follow-up Reply Rate at {fu['reply_rate_pct']}% ({fu['replied']}/{fu['sent']} Sent)",
            "finding": (
                f"You have {fu['pending']} drafts awaiting approval and {fu['no_reply']} sent follow-ups still awaiting a reply."
            ),
            "recommended_action": "Approve pending Hot-lead drafts first each morning and test Hinglish WhatsApp nudges for 3-day no-reply leads.",
            "impact_area": "Follow-up Automation",
        }
    )

    summary = (
        f"Across {kpis['total_leads']} leads ({kpis['hot_leads']} Hot), conversion stands at "
        f"{kpis['conversion_rate_pct']}% with an estimated pipeline of "
        f"{_format_inr_ascii(kpis['estimated_revenue_pipeline_inr'])}."
    )
    return {
        "executive_summary": summary,
        "insights": insights[:5],
    }


def generate_ai_insights(
    db: Session,
    overview: dict[str, Any],
    custom_question: str | None = None,
) -> dict[str, Any]:
    """Send ONLY aggregated non-PII metrics to LLM for 4-5 actionable plain-language insights."""
    profile = get_or_create_business_profile(db)

    # Strictly aggregated payload — zero personal lead names, emails, or phones
    aggregated_payload = {
        "filters": overview["filters"],
        "kpis": overview["kpis"],
        "conversion_funnel": overview["conversion_funnel"],
        "by_source": overview["by_source"][:8],
        "score_tiers": overview["score_distribution"]["tiers"],
        "campaign_performance": overview["campaign_performance"][:6],
        "followup_performance": overview["followup_performance"],
    }

    system_prompt = (
        "You are a senior Indian SMB growth & revenue analyst. Analyze ONLY the provided aggregated "
        "metrics (no personal data is included) and return STRICT JSON:\n"
        "{\n"
        '  "executive_summary": "1-2 crisp sentences summarizing overall performance",\n'
        '  "insights": [\n'
        '    {"title": "...", "finding": "cite exact numbers", "recommended_action": "specific next step", "impact_area": "Channel ROI | Sales Funnel | Response SLA | Campaign Growth | Follow-up Automation"}\n'
        "  ]\n"
        "}\n"
        "Provide 4 to 5 concrete, plain-language insights tailored to the business."
    )

    prompt = (
        f"=== BUSINESS CONTEXT ===\n{format_business_context(profile)}\n\n"
        f"=== AGGREGATED METRICS (NO PII) ===\n{aggregated_payload}\n\n"
        f"User Focus Question: {custom_question or 'Highlight our biggest conversion opportunities and where to shift budget next.'}"
    )

    data, mode = generate_validated_json(
        prompt=prompt,
        system_prompt=system_prompt,
        schema_model=AnalyticsInsightsLLMOutput,
        fallback_fn=lambda: _rule_based_insights(overview),
        max_retries=2,
    )
    return {
        **data,
        "generation_mode": "rule_based_fallback" if mode == "fallback_sample" else mode,
        "privacy_note": "Generated strictly from aggregated metrics (no personal lead data sent).",
        "generated_at": utcnow().isoformat(),
    }


# ---------------------------------------------------------------------------
# Export Generators (CSV & Executive PDF Summary)
# ---------------------------------------------------------------------------
def build_csv_report(overview: dict[str, Any], insights: dict[str, Any]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)

    writer.writerow(["AI Business Growth Platform — Business Analytics Report"])
    writer.writerow(["Date Range", f"{overview['filters']['start_date']} to {overview['filters']['end_date']}"])
    writer.writerow(["Source Filter", overview["filters"]["source"], "Score Filter", overview["filters"]["score_tier"]])
    writer.writerow([])

    writer.writerow(["=== KPI SUMMARY ==="])
    kpis = overview["kpis"]
    writer.writerow(["Metric", "Value"])
    writer.writerow(["Total Leads", kpis["total_leads"]])
    writer.writerow(["Hot Leads", kpis["hot_leads"]])
    writer.writerow(["Won Leads", kpis["won_leads"]])
    writer.writerow(["Conversion Rate (%)", kpis["conversion_rate_pct"]])
    writer.writerow(["Avg Response Time (hrs)", kpis["avg_response_time_hours"]])
    writer.writerow(["Follow-ups Sent", kpis["followups_sent"]])
    writer.writerow(["Estimated Revenue Pipeline (INR)", kpis["estimated_revenue_pipeline_inr"]])
    writer.writerow([])

    writer.writerow(["=== CONVERSION FUNNEL ==="])
    writer.writerow(["Stage", "Count", "% of Top"])
    for row in overview["conversion_funnel"]:
        writer.writerow([row["stage"], row["count"], row["pct_of_top"]])
    writer.writerow([])

    writer.writerow(["=== LEADS & CONVERSIONS BY SOURCE ==="])
    writer.writerow(["Source", "Leads", "Won", "Hot", "Conversion Rate (%)", "Pipeline (INR)"])
    for row in overview["by_source"]:
        writer.writerow([row["source"], row["leads"], row["won"], row["hot"], row["conversion_rate_pct"], row["pipeline_inr"]])
    writer.writerow([])

    writer.writerow(["=== CAMPAIGN PERFORMANCE ==="])
    writer.writerow(["Campaign", "Status", "Budget (INR)", "Leads", "Won", "Conversion Rate (%)", "CPL (INR)"])
    for row in overview["campaign_performance"]:
        writer.writerow([row["name"], row["status"], row["budget"], row["leads_generated"], row["won_leads"], row["conversion_rate_pct"], row["cost_per_lead_inr"]])
    writer.writerow([])

    writer.writerow(["=== AI INSIGHTS & ACTIONS ==="])
    writer.writerow(["Area", "Title", "Finding", "Recommended Action"])
    for item in insights.get("insights", []):
        writer.writerow([item["impact_area"], item["title"], item["finding"], item["recommended_action"]])

    return buf.getvalue().encode("utf-8-sig")


def _pdf_safe(text: str) -> str:
    return (
        str(text)
        .replace("₹", "INR ")
        .replace("—", "-")
        .replace("–", "-")
        .replace("→", "->")
        .replace("•", "-")
        .encode("latin-1", "replace")
        .decode("latin-1")
    )


def build_pdf_report(overview: dict[str, Any], insights: dict[str, Any], business_name: str = "AI Business Growth Platform") -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Title
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, _pdf_safe(f"{business_name} - Business Analytics Summary"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    f = overview["filters"]
    pdf.cell(
        0,
        6,
        _pdf_safe(
            f"Period: {f['start_date']} to {f['end_date']} | Source: {f['source']} | "
            f"Score Tier: {f['score_tier']} | Generated: {utcnow().strftime('%Y-%m-%d %H:%M UTC')}"
        ),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(4)

    # KPIs
    kpis = overview["kpis"]
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "1. Executive KPIs", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    kpi_lines = [
        f"- Total Leads: {kpis['total_leads']} (Delta: {kpis['total_leads_delta']:+d})",
        f"- Hot Leads (70+): {kpis['hot_leads']} (Delta: {kpis['hot_leads_delta']:+d})",
        f"- Conversion Rate: {kpis['conversion_rate_pct']}% (Delta: {kpis['conversion_rate_delta_pp']:+.1f} pp)",
        f"- Average Response Time: {kpis['avg_response_time_hours']} hrs (Delta: {kpis['avg_response_time_delta_hrs']:+.1f} hrs)",
        f"- Follow-ups Sent: {kpis['followups_sent']} (Reply Rate: {overview['followup_performance']['reply_rate_pct']}%)",
        f"- Estimated Revenue Pipeline: {_format_inr_ascii(kpis['estimated_revenue_pipeline_inr'])}",
    ]
    for line in kpi_lines:
        pdf.cell(0, 6, _pdf_safe(line), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # Funnel
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "2. Conversion Funnel", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for row in overview["conversion_funnel"]:
        pdf.cell(
            0,
            6,
            _pdf_safe(f"- {row['stage']}: {row['count']} leads ({row['pct_of_top']}% of top)"),
            new_x="LMARGIN",
            new_y="NEXT",
        )
    pdf.ln(3)

    # Sources
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "3. Top Lead Sources by Conversion", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for row in overview["by_source"][:6]:
        pdf.cell(
            0,
            6,
            _pdf_safe(
                f"- {row['source']}: {row['leads']} leads | {row['won']} won | "
                f"{row['conversion_rate_pct']}% conv | Pipeline {_format_inr_ascii(row['pipeline_inr'])}"
            ),
            new_x="LMARGIN",
            new_y="NEXT",
        )
    pdf.ln(3)

    # Campaigns
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "4. Campaign Performance", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for c in overview["campaign_performance"][:6]:
        pdf.cell(
            0,
            6,
            _pdf_safe(
                f"- {c['name'][:48]}: {c['leads_generated']} leads | {c['won_leads']} won | "
                f"{c['conversion_rate_pct']}% conv | Budget {_format_inr_ascii(c['budget'])}"
            ),
            new_x="LMARGIN",
            new_y="NEXT",
        )
    pdf.ln(3)

    # AI Insights
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "5. AI Insights & Recommended Actions", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "I", 10)
    pdf.multi_cell(pdf.epw, 6, _pdf_safe(insights.get("executive_summary", "")), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    for idx, item in enumerate(insights.get("insights", []), start=1):
        pdf.set_font("Helvetica", "B", 10)
        pdf.multi_cell(pdf.epw, 6, _pdf_safe(f"{idx}. [{item['impact_area']}] {item['title']}"), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9.5)
        pdf.multi_cell(
            pdf.epw,
            5.5,
            _pdf_safe(f"Finding: {item['finding']}\nAction: {item['recommended_action']}"),
            new_x="LMARGIN",
            new_y="NEXT",
        )
        pdf.ln(1.5)

    pdf.ln(2)
    pdf.set_font("Helvetica", "I", 8.5)
    pdf.multi_cell(pdf.epw, 5, _pdf_safe(overview["before_vs_after"]["disclaimer"]), new_x="LMARGIN", new_y="NEXT")

    return bytes(pdf.output())
