import os
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000/api/v1").rstrip("/")


class APIError(Exception):
    """Readable error surfaced from FastAPI responses."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class APIClient:
    def __init__(self, base_url: str = API_BASE_URL, timeout: int = 30):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        url = f"{self.base_url}/{path.lstrip('/')}"
        try:
            response = requests.request(method, url, timeout=self.timeout, **kwargs)
        except requests.RequestException as exc:
            raise APIError(f"Could not connect to backend API ({exc})") from exc

        if not response.ok:
            detail = response.text
            try:
                body = response.json()
                detail = body.get("detail", detail)
            except Exception:
                pass
            raise APIError(str(detail), status_code=response.status_code)

        if response.content:
            return response.json()
        return None

    # System
    def health(self) -> dict[str, Any]:
        return self._request("GET", "/health")

    def summary(self) -> dict[str, Any]:
        return self._request("GET", "/summary")

    def set_demo_mode(self, enabled: bool, admin_password: str | None = None) -> dict[str, Any]:
        headers = {"X-Admin-Password": admin_password} if admin_password else None
        return self._request("POST", "/system/demo-mode", json={"enabled": enabled}, headers=headers)

    def reset_demo_data(self, admin_password: str | None = None) -> dict[str, Any]:
        headers = {"X-Admin-Password": admin_password} if admin_password else None
        return self._request("POST", "/system/reset-demo", headers=headers)

    # Module 1: Leads
    def get_leads_meta(self) -> dict[str, Any]:
        return self._request("GET", "/leads/meta")

    def list_leads(
        self,
        search: str | None = None,
        stage: str | None = None,
        source: str | None = None,
        score_tier: str | None = None,
        business_vertical: str | None = None,
        min_score: int | None = None,
        max_score: int | None = None,
        limit: int = 250,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"limit": limit}
        if search:
            params["search"] = search
        if stage and stage != "All":
            params["stage"] = stage
        if source and source != "All":
            params["source"] = source
        if score_tier and score_tier != "All":
            params["score_tier"] = score_tier
        if business_vertical and business_vertical != "All":
            params["business_vertical"] = business_vertical
        if min_score is not None:
            params["min_score"] = min_score
        if max_score is not None:
            params["max_score"] = max_score
        return self._request("GET", "/leads", params=params)

    def get_lead(self, lead_id: int) -> dict[str, Any]:
        return self._request("GET", f"/leads/{lead_id}")

    def create_lead(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/leads", json=payload)

    def update_lead(self, lead_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", f"/leads/{lead_id}", json=payload)

    def update_lead_stage(self, lead_id: int, stage: str, note: str | None = None) -> dict[str, Any]:
        return self._request("PATCH", f"/leads/{lead_id}/stage", json={"stage": stage, "note": note})

    def delete_lead(self, lead_id: int) -> dict[str, Any]:
        return self._request("DELETE", f"/leads/{lead_id}")

    def list_lead_activities(self, lead_id: int) -> list[dict[str, Any]]:
        return self._request("GET", f"/leads/{lead_id}/activities")

    def add_lead_activity(self, lead_id: int, activity_type: str, content: str) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/leads/{lead_id}/activities",
            json={"activity_type": activity_type, "content": content},
        )

    def extract_and_create_lead(
        self,
        raw_message: str,
        source: str = "WhatsApp",
        auto_create: bool = True,
        allow_duplicate: bool = False,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/leads/extract-and-create",
            json={
                "raw_message": raw_message,
                "source": source,
                "auto_create": auto_create,
                "allow_duplicate": allow_duplicate,
            },
        )

    def import_leads_csv(self, filename: str, file_bytes: bytes) -> dict[str, Any]:
        return self._request(
            "POST",
            "/leads/import-csv",
            files={"file": (filename, file_bytes, "text/csv")},
        )

    # Module 2: AI Lead Scoring
    def get_model_info(self) -> dict[str, Any]:
        return self._request("GET", "/scoring/model-info")

    def score_lead(self, lead_id: int) -> dict[str, Any]:
        return self._request("POST", f"/scoring/score/{lead_id}")

    def score_all_leads(self) -> dict[str, Any]:
        return self._request("POST", "/scoring/score-all")

    def retrain_scoring_model(self, rescore_after: bool = True) -> dict[str, Any]:
        return self._request(
            "POST",
            "/scoring/retrain",
            params={"rescore_after": str(rescore_after).lower()},
        )

    def get_call_today_leads(
        self,
        limit: int = 30,
        min_score: int = 0,
        business_vertical: str | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"limit": limit, "min_score": min_score}
        if business_vertical and business_vertical != "All":
            params["business_vertical"] = business_vertical
        return self._request("GET", "/scoring/call-today", params=params)

    # Module 3: Automated Follow-ups
    def get_followup_status(self) -> dict[str, Any]:
        return self._request("GET", "/followups/status")

    def list_followups(
        self,
        status: str | None = None,
        lead_id: int | None = None,
        due_today: bool = False,
        limit: int = 200,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"limit": limit}
        if status:
            params["status"] = status
        if lead_id is not None:
            params["lead_id"] = lead_id
        if due_today:
            params["due_today"] = "true"
        return self._request("GET", "/followups", params=params)

    def draft_followup(
        self,
        lead_id: int,
        channel: str = "WhatsApp",
        tone: str = "friendly",
        language: str = "English",
        custom_context: str | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/followups/draft",
            json={
                "lead_id": lead_id,
                "channel": channel,
                "tone": tone,
                "language": language,
                "custom_context": custom_context,
            },
        )

    def create_followup_sequence(
        self,
        lead_id: int,
        channel: str = "WhatsApp",
        tone: str = "friendly",
        language: str = "English",
        replace_pending: bool = True,
    ) -> list[dict[str, Any]]:
        return self._request(
            "POST",
            "/followups/sequence",
            json={
                "lead_id": lead_id,
                "channel": channel,
                "tone": tone,
                "language": language,
                "replace_pending": replace_pending,
            },
        )

    def update_followup_draft(
        self,
        followup_id: int,
        message_body: str,
        subject: str | None = None,
        channel: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"message_body": message_body, "subject": subject}
        if channel:
            payload["channel"] = channel
        return self._request("PUT", f"/followups/{followup_id}", json=payload)

    def approve_followup(
        self,
        followup_id: int,
        send_now: bool = True,
        demo_mode: bool = True,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/followups/{followup_id}/approve",
            json={"send_now": send_now, "demo_mode": demo_mode},
        )

    def reject_followup(self, followup_id: int, reason: str | None = None) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/followups/{followup_id}/reject",
            json={"reason": reason},
        )

    def get_needs_attention_leads(self, limit: int = 100) -> list[dict[str, Any]]:
        return self._request("GET", "/followups/needs-attention", params={"limit": limit})

    def run_reminder_check_now(self, days_threshold: int = 3) -> dict[str, Any]:
        return self._request(
            "POST",
            "/followups/reminders/run-check",
            params={"days_threshold": days_threshold},
        )

    def simulate_lead_reply(
        self,
        lead_id: int,
        channel: str = "WhatsApp",
        reply_text: str = "Thanks for following up! Available this weekend to connect.",
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/followups/leads/{lead_id}/simulate-reply",
            json={"channel": channel, "reply_text": reply_text},
        )

    # Step 5: Business Profile & RAG
    def get_business_profile(self) -> dict[str, Any]:
        return self._request("GET", "/business-profile")

    def update_business_profile(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", "/business-profile", json=payload)

    def list_rag_documents(self) -> dict[str, Any]:
        return self._request("GET", "/rag/documents")

    def upload_rag_document(self, filename: str, file_bytes: bytes) -> dict[str, Any]:
        mime = "application/pdf" if filename.lower().endswith(".pdf") else "text/plain"
        return self._request(
            "POST",
            "/rag/documents/upload",
            files={"file": (filename, file_bytes, mime)},
        )

    def delete_rag_document(self, doc_id: int) -> dict[str, Any]:
        return self._request("DELETE", f"/rag/documents/{doc_id}")

    # Module A: AI Content Marketing Assistant
    def generate_content(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/content/generate", json=payload)

    def save_content_to_library(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/content/library", json=payload)

    def list_content_library(
        self,
        content_type: str | None = None,
        language: str | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {}
        if content_type and content_type != "All":
            params["content_type"] = content_type
        if language and language != "All":
            params["language"] = language
        return self._request("GET", "/content/library", params=params)

    def delete_content_item(self, content_id: int) -> dict[str, Any]:
        return self._request("DELETE", f"/content/library/{content_id}")

    # Module B: 30-Day Social Media Planner
    def generate_social_plan(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/social/generate", json=payload)

    def list_social_plans(self) -> list[str]:
        return self._request("GET", "/social/plans").get("plans", [])

    def list_social_posts(
        self,
        plan_name: str | None = None,
        platform: str | None = None,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {}
        if plan_name and plan_name != "All":
            params["plan_name"] = plan_name
        if platform and platform != "All":
            params["platform"] = platform
        if status and status != "All":
            params["status"] = status
        return self._request("GET", "/social/posts", params=params)

    def update_social_post(self, post_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"/social/posts/{post_id}", json=payload)

    def delete_social_post(self, post_id: int) -> dict[str, Any]:
        return self._request("DELETE", f"/social/posts/{post_id}")

    # Module C: AI Marketing Campaign Generator
    def generate_campaign(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/campaigns/generate", json=payload)

    def list_campaigns(self, status: str | None = None) -> list[dict[str, Any]]:
        params: dict[str, Any] = {}
        if status and status != "All":
            params["status"] = status
        return self._request("GET", "/campaigns", params=params)

    def update_campaign_status(self, campaign_id: int, new_status: str) -> dict[str, Any]:
        return self._request(
            "PATCH",
            f"/campaigns/{campaign_id}/status",
            params={"new_status": new_status},
        )

    def delete_campaign(self, campaign_id: int) -> dict[str, Any]:
        return self._request("DELETE", f"/campaigns/{campaign_id}")

    def create_campaign_followups(
        self,
        campaign_id: int,
        channel: str = "WhatsApp",
        tone: str = "friendly",
        language: str = "Hinglish",
        max_leads: int = 5,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/campaigns/{campaign_id}/create-followups",
            json={
                "channel": channel,
                "tone": tone,
                "language": language,
                "max_leads": max_leads,
            },
        )

    # Module 7: Business Analytics Dashboard
    def _build_analytics_params(
        self,
        start_date: str | None = None,
        end_date: str | None = None,
        source: str | None = None,
        campaign_id: int | None = None,
        score_tier: str | None = None,
        granularity: str | None = None,
        refresh: bool = False,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {}
        if start_date:
            params["start_date"] = start_date
        if end_date:
            params["end_date"] = end_date
        if source and source != "All":
            params["source"] = source
        if campaign_id is not None:
            params["campaign_id"] = campaign_id
        if score_tier and score_tier != "All":
            params["score_tier"] = score_tier
        if granularity:
            params["granularity"] = granularity
        if refresh:
            params["refresh"] = "true"
        return params

    def get_analytics_overview(
        self,
        start_date: str | None = None,
        end_date: str | None = None,
        source: str | None = None,
        campaign_id: int | None = None,
        score_tier: str | None = None,
        granularity: str = "weekly",
        refresh: bool = False,
    ) -> dict[str, Any]:
        params = self._build_analytics_params(
            start_date=start_date,
            end_date=end_date,
            source=source,
            campaign_id=campaign_id,
            score_tier=score_tier,
            granularity=granularity,
            refresh=refresh,
        )
        return self._request("GET", "/analytics/overview", params=params)

    def get_analytics_ai_insights(
        self,
        start_date: str | None = None,
        end_date: str | None = None,
        source: str | None = None,
        campaign_id: int | None = None,
        score_tier: str | None = None,
        custom_question: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "start_date": start_date,
            "end_date": end_date,
            "source": source if source and source != "All" else None,
            "campaign_id": campaign_id,
            "score_tier": score_tier if score_tier and score_tier != "All" else None,
            "custom_question": custom_question,
        }
        return self._request("POST", "/analytics/ai-insights", json=payload)

    def download_analytics_file(
        self,
        fmt: str,
        start_date: str | None = None,
        end_date: str | None = None,
        source: str | None = None,
        campaign_id: int | None = None,
        score_tier: str | None = None,
    ) -> bytes:
        params = self._build_analytics_params(
            start_date=start_date,
            end_date=end_date,
            source=source,
            campaign_id=campaign_id,
            score_tier=score_tier,
        )
        url = f"{self.base_url}/analytics/export/{fmt}"
        try:
            resp = requests.get(url, params=params, timeout=self.timeout)
            resp.raise_for_status()
            return resp.content
        except requests.RequestException as exc:
            raise APIError(f"Export failed ({exc})") from exc


api = APIClient()
