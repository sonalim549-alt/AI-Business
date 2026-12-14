"""Step 5 Services: Business Profile, AI Content Marketing (+RAG), 30-Day Social Planner,
and AI Marketing Campaign Generator with structured JSON validation, retries & fallbacks."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from backend.models import BlogContent, BusinessProfile, Lead, MarketingCampaign, SocialPost
from backend.schemas.marketing import (
    BusinessProfileIn,
    CampaignGenerateRequest,
    CampaignLLMOutput,
    ContentGenerateRequest,
    ContentLLMOutput,
    SocialPlanGenerateRequest,
    SocialPlanLLMOutput,
)
from backend.services.followup_service import create_single_draft
from backend.services.llm_service import generate_validated_json
from backend.services.rag_service import retrieve_relevant_chunks


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ---------------------------------------------------------------------------
# Business Profile (Injected into every marketing prompt)
# ---------------------------------------------------------------------------
def get_or_create_business_profile(db: Session) -> BusinessProfile:
    profile = db.query(BusinessProfile).order_by(BusinessProfile.id.asc()).first()
    if profile:
        return profile

    profile = BusinessProfile(
        business_name="Horizon Heights Realty & Excellence Academy",
        industry="Real Estate",
        target_audience="Salaried families, IT professionals & parents aged 26-48 in Indian Tier-1 & Tier-2 cities",
        brand_voice="Trustworthy, transparent, practical, and warm Indian advisor",
        products_services="RERA-approved 2BHK & 3BHK Ready-to-Move Flats, Plots, Home Loan Assistance (plus JEE/NEET Foundation Coaching batches)",
        city="Pune",
        languages=["English", "Hinglish", "Hindi"],
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def upsert_business_profile(db: Session, payload: BusinessProfileIn) -> BusinessProfile:
    profile = get_or_create_business_profile(db)
    profile.business_name = payload.business_name.strip()
    profile.industry = payload.industry.strip()
    profile.target_audience = payload.target_audience.strip()
    profile.brand_voice = payload.brand_voice.strip()
    profile.products_services = payload.products_services.strip()
    profile.city = payload.city.strip()
    profile.languages = payload.languages or ["English"]
    profile.updated_at = utcnow()
    db.commit()
    db.refresh(profile)
    return profile


def format_business_context(profile: BusinessProfile) -> str:
    langs = ", ".join(profile.languages or ["English"])
    return (
        f"Business Name: {profile.business_name}\n"
        f"Industry: {profile.industry}\n"
        f"City / Market: {profile.city}\n"
        f"Target Audience: {profile.target_audience}\n"
        f"Brand Voice: {profile.brand_voice}\n"
        f"Products & Services: {profile.products_services}\n"
        f"Preferred Languages: {langs}"
    )


# ---------------------------------------------------------------------------
# A) AI Content Marketing Assistant (+ Optional RAG)
# ---------------------------------------------------------------------------
def _content_fallback(
    profile: BusinessProfile,
    req: ContentGenerateRequest,
    rag_chunks: list[dict[str, Any]],
) -> dict[str, Any]:
    biz = profile.business_name
    city = profile.city
    topic = req.topic.strip()
    rag_fact_line = ""
    if rag_chunks:
        snippet = rag_chunks[0]["text"][:220].strip()
        rag_fact_line = f"\n\n**Verified Fact from {rag_chunks[0]['filename']}:** {snippet}"

    outline = [
        f"1. Why {topic} Matters for {profile.target_audience.split(',')[0]} in {city}",
        f"2. Key Checklist & Transparent Facts from {biz}",
        f"3. Common Mistakes to Avoid & Smart Financing / Planning Tips",
        f"4. Next Steps: Book a Free Consultation / Visit with {biz}",
    ]

    if req.language == "Hindi":
        draft = (
            f"### {topic}\n\n"
            f"{city} में सही निर्णय लेना हर परिवार के लिए महत्वपूर्ण है। **{biz}** ({profile.industry}) "
            f"के साथ आपको पारदर्शी जानकारी और भरोसेमंद मार्गदर्शन मिलता है।\n\n"
            f"**मुख्य बिंदु:**\n"
            f"- {profile.products_services} के लिए स्पष्ट विवरण और कोई छिपा हुआ शुल्क नहीं।\n"
            f"- आपकी आवश्यकता और बजट के अनुसार व्यक्तिगत परामर्श।\n"
            f"- इस सप्ताहांत निःशुल्क विज़िट या डेमो सेशन बुक करें।"
            f"{rag_fact_line}"
        )
        linkedin = f"{city} में {topic} पर हमारी नई गाइड पढ़ें। {biz} के साथ पारदर्शी और भरोसेमंद सलाह पाएं। #IndiaSMB #{city.replace(' ', '')}"
        instagram = f"✨ {topic} को समझना अब आसान! स्वाइप करें और {biz} ({city}) के साथ सही कदम बढ़ाएं। लिंक बायो में है! 🚀"
        whatsapp = f"नमस्ते! {topic} के बारे में {biz} ({city}) की खास गाइड तैयार है। क्या मैं आपको पूरी जानकारी और फ्री कंसल्टेशन स्लॉट भेजूं?"
    elif req.language == "Hinglish":
        draft = (
            f"### {topic}\n\n"
            f"Agar aap {city} mein smart decision lena chahte hain, toh **{biz}** ki yeh practical guide aapke kaam aayegi.\n\n"
            f"**Aapko kya dhyan rakhna chahiye ({req.content_type}):**\n"
            f"1. **Clear Transparency:** {profile.products_services} ke saare details aur pricing upfront verify karein.\n"
            f"2. **Right Fit for Your Goal:** Apne budget aur timeline ke hisaab se shortlist karein.\n"
            f"3. **Expert Guidance:** {biz} team ke saath free consultation / demo book karke saare doubts clear karein."
            f"{rag_fact_line}\n\n"
            f"**Ready to take the next step?** Aaj hi {biz}, {city} se connect karein!"
        )
        linkedin = f"{city} buyers & families ke liye {topic} par practical checklist by {biz}. Transparent advice, zero confusion. Comment 'GUIDE' for details!"
        instagram = f"🚀 {topic} — simple Hinglish checklist by {biz} ({city})! Save this post aur DM karein 'INFO' for brochure & slot. ✨"
        whatsapp = f"Namaste! {biz} ({city}) se humne '{topic}' par ek short guide share ki hai. Kya aap is weekend free demo/visit book karna chahenge?"
    else:
        draft = (
            f"### {topic}\n\n"
            f"Choosing right in {city} starts with transparent information. At **{biz}**, our {profile.brand_voice.lower()} "
            f"approach helps {profile.target_audience} make confident decisions around {profile.products_services}.\n\n"
            f"#### 1. What to Evaluate First\n"
            f"Always verify official credentials, compare total value rather than headline discounts, and shortlist options aligned with your timeline.\n\n"
            f"#### 2. How {biz} Makes It Simple\n"
            f"From transparent comparisons to personalized walkthroughs in {city}, our team supports you at every step with zero pressure."
            f"{rag_fact_line}\n\n"
            f"#### 3. Your Next Step\n"
            f"Schedule a complimentary consultation or visit with **{biz}** this week to get a tailored roadmap."
        )
        linkedin = (
            f"Navigating {topic} in {city}? At {biz}, we see one pattern consistently: clarity beats hype. "
            f"Here are 3 practical checks for {profile.target_audience.split(',')[0]}. Reach out for our full checklist."
        )
        instagram = (
            f"✨ {topic} made simple! Save this checklist from {biz} ({city}) before you decide. "
            f"DM us 'START' to book your free walkthrough/demo this weekend! 🚀"
        )
        whatsapp = (
            f"Hi! Quick update from {biz} ({city}): we just put together a practical guide on '{topic}'. "
            f"Reply 'YES' if you'd like the summary or want to book a quick call this week."
        )

    if req.action == "shorten":
        draft = "\n".join(line for line in draft.splitlines()[:6]).strip() + f"\n\nConnect with **{biz} ({city})** today!"
    elif req.action == "more_persuasive":
        draft = (
            f"**Limited-Time Advantage with {biz} ({city}):** Don't leave your decision to guesswork!\n\n"
            + draft
            + "\n\n**Act this week** to unlock priority slots and a complimentary 1-on-1 advisory session."
        )

    base_kw = topic.lower().split()[:4]
    keywords = [
        topic,
        f"{' '.join(base_kw)} {city}",
        f"best {profile.industry.lower()} in {city}",
        f"{biz} {city}",
        f"{profile.industry.lower()} guide India",
    ]
    return {
        "seo_keywords": keywords,
        "outline": outline,
        "full_draft": draft,
        "meta_title": f"{topic[:46]} | {biz} {city}"[:65],
        "meta_description": f"Discover {topic} with {biz} in {city}. Practical insights, transparent guidance, and next steps tailored for you."[:155],
        "channel_rewrites": {
            "linkedin": linkedin,
            "instagram": instagram,
            "whatsapp": whatsapp,
        },
    }


def generate_content_asset(db: Session, req: ContentGenerateRequest) -> dict[str, Any]:
    profile = get_or_create_business_profile(db)
    rag_chunks = retrieve_relevant_chunks(req.topic, top_k=4) if req.use_rag else []
    rag_context = "\n".join(
        f"- [Source: {c['filename']} #{c['chunk_index']}] {c['text']}" for c in rag_chunks
    )

    action_instructions = {
        "generate": "Create a fresh, high-converting marketing asset from scratch.",
        "regenerate": "Create a brand-new angle and fresh structure different from the previous version.",
        "shorten": "Make the draft concise, punchy, and ~40% shorter while preserving all key facts and CTA.",
        "more_persuasive": "Strengthen the emotional hook, social proof, urgency, and call-to-action to maximize conversions.",
    }[req.action]

    system_prompt = (
        "You are a senior Indian SMB content strategist & copywriter. "
        "Return STRICT JSON matching this schema:\n"
        "{\n"
        '  "seo_keywords": ["kw1", "kw2", "kw3", "kw4", "kw5"],\n'
        '  "outline": ["1. ...", "2. ...", "3. ...", "4. ..."],\n'
        '  "full_draft": "markdown string",\n'
        '  "meta_title": "SEO title under 65 chars",\n'
        '  "meta_description": "SEO description under 160 chars",\n'
        '  "channel_rewrites": {"linkedin": "...", "instagram": "...", "whatsapp": "..."}\n'
        "}\n"
        "Stay factually faithful to the Business Profile and any provided RAG document facts."
    )

    prompt = (
        f"=== BUSINESS PROFILE ===\n{format_business_context(profile)}\n\n"
        f"=== REQUEST ===\n"
        f"Topic: {req.topic}\n"
        f"Content Type: {req.content_type}\n"
        f"Tone: {req.tone}\n"
        f"Language: {req.language} (if Hindi use Devanagari; if Hinglish use natural Romanized Hindi+English)\n"
        f"Action: {action_instructions}\n"
    )
    if req.existing_draft and req.action in ("shorten", "more_persuasive", "regenerate"):
        prompt += f"\n=== EXISTING DRAFT TO TRANSFORM ===\n{req.existing_draft[:2500]}\n"
    if rag_context:
        prompt += f"\n=== VERIFIED BUSINESS DOCUMENTS (RAG CONTEXT) ===\n{rag_context}\n"

    data, mode = generate_validated_json(
        prompt=prompt,
        system_prompt=system_prompt,
        schema_model=ContentLLMOutput,
        fallback_fn=lambda: _content_fallback(profile, req, rag_chunks),
        max_retries=2,
    )

    return {
        **data,
        "topic": req.topic,
        "content_type": req.content_type,
        "tone": req.tone,
        "language": req.language,
        "rag_sources": [f"{c['filename']} (chunk #{c['chunk_index']})" for c in rag_chunks],
        "rag_snippets": rag_chunks,
        "generation_mode": mode,
        "business_name": profile.business_name,
    }


def save_content_to_library(db: Session, payload: dict[str, Any]) -> BlogContent:
    profile = get_or_create_business_profile(db)
    item = BlogContent(
        topic=payload["topic"],
        content_type=payload.get("content_type", "Blog Post"),
        tone=payload.get("tone", "Professional"),
        language=payload.get("language", "English"),
        brand_voice=profile.brand_voice,
        target_audience=profile.target_audience,
        seo_keywords=payload.get("seo_keywords", []),
        outline=payload["outline"],
        draft=payload["draft"],
        meta_title=payload.get("meta_title"),
        meta_description=payload.get("meta_description"),
        channel_rewrites=payload.get("channel_rewrites", {}),
        rag_sources=payload.get("rag_sources", []),
        generation_mode=payload.get("generation_mode"),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


# ---------------------------------------------------------------------------
# B) 30-Day Social Media Content Planner
# ---------------------------------------------------------------------------
def _social_plan_fallback(profile: BusinessProfile, req: SocialPlanGenerateRequest) -> dict[str, Any]:
    platforms = req.platforms or ["Instagram", "LinkedIn", "Facebook", "WhatsApp"]
    festivals = [f.strip() for f in req.festivals_events.split(",") if f.strip()] or ["Weekend Special"]
    biz = profile.business_name
    city = profile.city
    industry_tag = "#" + "".join(w.capitalize() for w in profile.industry.split())
    city_tag = "#" + "".join(w.capitalize() for w in city.split())

    pillars_templates = [
        ("Educational Tip", "Myth vs Reality breakdown for first-time buyers/students", "7:30 PM IST", "Clean infographic carousel with bold Indian modern typography, warm teal & gold palette"),
        ("Behind the Scenes", f"Inside {biz} in {city}: meet the team & quality standards", "1:00 PM IST", "Bright candid lifestyle photo of friendly Indian advisory team at a modern office"),
        ("Customer Success", "Real client/student milestone story & transformation quote", "8:00 PM IST", "Minimal testimonial card with smiling portrait silhouette and 5-star highlight badge"),
        ("Offer / CTA", f"Weekend {req.goal} invite — book your free slot now", "11:00 AM IST", "High-contrast promotional banner with clear weekend date badge and clean product visual"),
        ("Local Market Insight", f"Top trends shaping {profile.industry} in {city} this month", "9:30 AM IST", "Editorial data graphic highlighting city growth trends with sleek modern icons"),
        ("FAQ Spotlight", "Answering the #1 question families ask before deciding", "6:30 PM IST", "Split-screen Q&A visual card with crisp icons and trustworthy corporate styling"),
    ]

    # Determine which day numbers to schedule based on frequency (always covering the 30-day window)
    freq_lower = req.posting_frequency.lower()
    if "3x" in freq_lower or "12" in freq_lower:
        day_numbers = [d for d in range(1, 31) if d % 2 == 1][:15]
    elif "5x" in freq_lower or "20" in freq_lower:
        day_numbers = [d for d in range(1, 31) if d % 7 not in (0, 6)][:22]
    else:
        day_numbers = list(range(1, 31))

    posts = []
    for idx, day_num in enumerate(day_numbers):
        platform = platforms[idx % len(platforms)]
        pillar, idea_base, best_time, img_base = pillars_templates[idx % len(pillars_templates)]

        # Weave festivals/events cleanly into milestone days
        if day_num in (1, 14, 26) or (idx % 9 == 4):
            fest = festivals[idx % len(festivals)]
            pillar = "Festival / Event"
            idea = f"{fest} Special — {req.goal} spotlight by {biz}"
            caption = (
                f"Wishing all our {city} families a joyful {fest}! ✨ "
                f"Celebrate with transparent guidance on {profile.products_services} at {biz}. "
                f"Comment or DM 'SPECIAL' to claim your priority weekend slot."
            )
            image_prompt = f"Festive Indian celebration creative for {fest}, subtle warm diyas/marigold accents, modern brand banner for {biz} in {city}, no cluttered text."
            hashtags = [f"#{''.join(fest.split())}", industry_tag, city_tag, "#IndianSMB", "#GrowthPulse"]
        else:
            idea = f"Day {day_num}: {idea_base}"
            caption = (
                f"{idea_base} — brought to you by {biz} ({city}). "
                f"Focused on {req.goal.lower()} with our {profile.brand_voice.lower()} approach. "
                f"Reply or DM 'DETAILS' to get our quick checklist & book a free session!"
            )
            image_prompt = f"{img_base}, tailored for {profile.industry} in {city}, {platform} aspect ratio, crisp studio lighting."
            hashtags = [industry_tag, city_tag, f"#{pillar.replace(' ', '').replace('/', '')}", "#IndiaBusiness", "#Tips"]

        posts.append(
            {
                "day_number": day_num,
                "platform": platform,
                "post_idea": idea,
                "content_pillar": pillar,
                "caption": caption,
                "hashtags": hashtags,
                "best_posting_time": best_time,
                "image_prompt": image_prompt,
            }
        )

    return {"posts": posts}


def generate_social_calendar(db: Session, req: SocialPlanGenerateRequest) -> tuple[str, list[SocialPost], str]:
    profile = get_or_create_business_profile(db)
    plan_name = (req.plan_name or f"{req.month} — {req.goal[:35]}").strip()
    start_dt = req.start_date or date.today()

    system_prompt = (
        "You are a senior social media strategist for Indian SMBs. "
        "Generate a 30-day social media calendar strictly as JSON: "
        '{"posts": [{"day_number": 1..30, "platform": "...", "post_idea": "...", '
        '"content_pillar": "...", "caption": "...", "hashtags": ["#..."], '
        '"best_posting_time": "7:30 PM IST", "image_prompt": "..."}]}. '
        "Include festivals/events naturally and align every post with the Business Profile."
    )
    prompt = (
        f"=== BUSINESS PROFILE ===\n{format_business_context(profile)}\n\n"
        f"=== SOCIAL PLAN BRIEF ===\n"
        f"Month: {req.month}\n"
        f"Platforms: {', '.join(req.platforms)}\n"
        f"Posting Frequency: {req.posting_frequency}\n"
        f"Primary Goal: {req.goal}\n"
        f"Festivals & Events: {req.festivals_events}\n"
        f"Generate engaging posts across the 30-day period (up to 30 posts for Daily frequency)."
    )

    data, mode = generate_validated_json(
        prompt=prompt,
        system_prompt=system_prompt,
        schema_model=SocialPlanLLMOutput,
        fallback_fn=lambda: _social_plan_fallback(profile, req),
        max_retries=2,
    )

    saved_posts: list[SocialPost] = []
    for item in data["posts"]:
        day_num = int(item["day_number"])
        post = SocialPost(
            plan_name=plan_name,
            day_number=day_num,
            scheduled_date=start_dt + timedelta(days=day_num - 1),
            platform=item["platform"],
            post_idea=item["post_idea"],
            content_pillar=item["content_pillar"],
            caption=item["caption"],
            hashtags=item["hashtags"],
            best_posting_time=item["best_posting_time"],
            image_prompt=item["image_prompt"],
            status="Planned",
        )
        db.add(post)
        saved_posts.append(post)

    db.commit()
    for p in saved_posts:
        db.refresh(p)
    return plan_name, saved_posts, mode


# ---------------------------------------------------------------------------
# C) AI Marketing Campaign Generator
# ---------------------------------------------------------------------------
def _campaign_fallback(profile: BusinessProfile, req: CampaignGenerateRequest) -> dict[str, Any]:
    budget = float(req.budget)
    ch1_amt = round(budget * 0.40)
    ch2_amt = round(budget * 0.35)
    ch3_amt = round(budget - ch1_amt - ch2_amt)

    # Approximate benchmark estimates scaled cleanly to budget
    est_impressions = int(round(budget * 0.65))
    est_clicks = max(50, int(round(est_impressions * 0.036)))
    est_cpl = 380.0 if "real" in profile.industry.lower() else 240.0
    est_leads = max(15, int(round(budget / est_cpl)))
    est_conversions = max(3, int(round(est_leads * 0.14)))

    return {
        "campaign_name": f"{profile.city} {req.product[:38]} — {req.goal[:28]} Drive",
        "target_segments": [
            {
                "segment_name": "High-Intent Decision Makers",
                "description": f"{req.target_audience} actively comparing options in {profile.city}.",
                "hook_angle": "Transparent pricing + zero-hassle weekend walkthrough/demo.",
            },
            {
                "segment_name": "Value-Conscious Family Evaluators",
                "description": "Families looking for long-term trust, verified credentials, and EMI/installment flexibility.",
                "hook_angle": "Verified outcomes, customer testimonials, and guided 1-on-1 counseling.",
            },
            {
                "segment_name": "Warm Retargeting Audience",
                "description": "Website visitors, brochure downloaders & Instagram engagers from the past 30 days.",
                "hook_angle": "Limited-period priority slot + instant WhatsApp response.",
            },
        ],
        "recommended_channels": [
            {
                "channel": "Google Local Search Ads",
                "budget_share_pct": 40,
                "amount_inr": ch1_amt,
                "rationale": f"Captures high-intent searches for {req.product} in {profile.city}.",
            },
            {
                "channel": "Instagram & Facebook Lead Ads",
                "budget_share_pct": 35,
                "amount_inr": ch2_amt,
                "rationale": "Visual walkthrough Reels & instant in-app lead forms for broad discovery.",
            },
            {
                "channel": "WhatsApp Click-to-Chat & Retargeting",
                "budget_share_pct": 25,
                "amount_inr": ch3_amt,
                "rationale": "Highest reply speed for Indian SMBs; connects directly with our Follow-up Assistant.",
            },
        ],
        "core_messaging": (
            f"At {profile.business_name} ({profile.city}), get transparent, stress-free access to {req.product} "
            f"backed by our {profile.brand_voice.lower()} commitment."
        ),
        "key_messages": [
            f"100% transparent pricing & verified credentials for {req.product} in {profile.city}.",
            "Personalized 1-on-1 consultation / walkthrough with zero sales pressure.",
            "Fast WhatsApp brochure delivery & priority weekend slots.",
            f"Trusted by local families & professionals across {profile.city}.",
        ],
        "ab_ad_copy": {
            "variant_a": {
                "headline": f"Explore {req.product} in {profile.city} — Book Your Free Slot!",
                "body": f"Transparent pricing, verified details, and guided support from {profile.business_name}. Reserve your priority weekend visit/demo today.",
                "cta": "Book Free Visit / Demo",
                "angle": "Trust & Clarity (Value-First)",
            },
            "variant_b": {
                "headline": f"Limited Priority Slots Open for {req.product} — Act This Week!",
                "body": f"Don't miss this {req.duration} window in {profile.city}. Get the official price sheet & brochure directly on WhatsApp in 60 seconds.",
                "cta": "Get Details on WhatsApp",
                "angle": "Urgency & Frictionless WhatsApp Capture",
            },
        },
        "timeline": [
            {
                "week": "Week 1 — Launch & Capture",
                "focus": "Deploy Google Search + Meta Lead Forms + WhatsApp instant brochure flow",
                "deliverables": ["2 A/B ad creatives live", "Landing page & WhatsApp form connected", "Lead scoring active"],
            },
            {
                "week": "Week 2 — A/B Test & Rapid Follow-up",
                "focus": "Compare Variant A vs B CPL; auto-enroll Hot leads in 1-hour WhatsApp sequence",
                "deliverables": ["Shift 20% budget to winning variant", "Publish 2 client testimonial Reels"],
            },
            {
                "week": "Week 3 — Retargeting Push",
                "focus": "Retarget brochure openers and no-reply leads with weekend open-house invite",
                "deliverables": ["WhatsApp reminder broadcast", "Weekend event / demo surge"],
            },
            {
                "week": "Week 4 — Conversion Close & Audit",
                "focus": "Close qualified pipeline leads & review cost-per-acquisition by channel",
                "deliverables": ["Final urgency reminder", "ROI summary report on Analytics Dashboard"],
            },
        ],
        "kpis_expected": {
            "estimated_impressions": est_impressions,
            "estimated_clicks": est_clicks,
            "estimated_leads": est_leads,
            "estimated_cpl_inr": round(budget / max(est_leads, 1), 1),
            "estimated_conversions": est_conversions,
            "primary_kpis": [
                "Cost Per Qualified Lead (CPL in ₹)",
                "Lead-to-Site-Visit / Demo Show-up Rate (%)",
                "WhatsApp First-Response Time (< 15 mins)",
                "Overall Campaign ROAS & Pipeline Conversion (%)",
            ],
            "disclaimer": (
                "Approximate Estimate Only: Projected impressions, clicks, CPL, leads, and conversions "
                "are directional benchmarks for Indian SMBs and are not guaranteed results."
            ),
        },
    }


def generate_marketing_campaign(db: Session, req: CampaignGenerateRequest) -> MarketingCampaign:
    profile = get_or_create_business_profile(db)

    system_prompt = (
        "You are a senior performance marketing director for Indian small businesses. "
        "Return STRICT JSON matching this exact structure:\n"
        "{\n"
        '  "campaign_name": "...",\n'
        '  "target_segments": [{"segment_name": "...", "description": "...", "hook_angle": "..."}],\n'
        '  "recommended_channels": [{"channel": "...", "budget_share_pct": 40, "amount_inr": 40000, "rationale": "..."}],\n'
        '  "core_messaging": "...",\n'
        '  "key_messages": ["...", "...", "..."],\n'
        '  "ab_ad_copy": {\n'
        '    "variant_a": {"headline": "...", "body": "...", "cta": "...", "angle": "..."},\n'
        '    "variant_b": {"headline": "...", "body": "...", "cta": "...", "angle": "..."}\n'
        "  },\n"
        '  "timeline": [{"week": "Week 1", "focus": "...", "deliverables": ["..."]}],\n'
        '  "kpis_expected": {\n'
        '    "estimated_impressions": 50000, "estimated_clicks": 1800, "estimated_leads": 120,\n'
        '    "estimated_cpl_inr": 400, "estimated_conversions": 18,\n'
        '    "primary_kpis": ["..."],\n'
        '    "disclaimer": "Approximate estimates only, not guaranteed."\n'
        "  }\n"
        "}\n"
        "Ensure recommended_channels budget_share_pct sums to 100 and amount_inr matches the total INR budget."
    )

    prompt = (
        f"=== BUSINESS PROFILE ===\n{format_business_context(profile)}\n\n"
        f"=== CAMPAIGN BRIEF ===\n"
        f"Product / Offer: {req.product}\n"
        f"Goal: {req.goal}\n"
        f"Total Budget (INR): ₹{req.budget:,.0f}\n"
        f"Target Audience: {req.target_audience}\n"
        f"Duration: {req.duration}\n"
    )

    data, mode = generate_validated_json(
        prompt=prompt,
        system_prompt=system_prompt,
        schema_model=CampaignLLMOutput,
        fallback_fn=lambda: _campaign_fallback(profile, req),
        max_retries=2,
    )

    kpis = data["kpis_expected"]
    campaign = MarketingCampaign(
        name=data["campaign_name"],
        product=req.product.strip(),
        goal=req.goal.strip(),
        budget=float(req.budget),
        duration=req.duration.strip(),
        target_audience=req.target_audience.strip(),
        target_segments=data["target_segments"],
        recommended_channels=data["recommended_channels"],
        core_messaging=data["core_messaging"],
        key_messages=data["key_messages"],
        ab_ad_copy=data["ab_ad_copy"],
        timeline=data["timeline"],
        kpis_expected=kpis,
        generation_mode=mode,
        status="Draft",
        simulated_impressions=int(kpis.get("estimated_impressions", 0)),
        simulated_clicks=int(kpis.get("estimated_clicks", 0)),
        simulated_conversions=int(kpis.get("estimated_conversions", 0)),
    )
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


def create_followups_for_campaign_leads(
    db: Session,
    campaign: MarketingCampaign,
    channel: str = "WhatsApp",
    tone: str = "friendly",
    language: str = "Hinglish",
    max_leads: int = 5,
) -> list[dict[str, Any]]:
    """Bridge Campaign -> Follow-up Module: draft campaign-specific Pending follow-ups for matching active leads."""
    text_blob = f"{campaign.name} {campaign.product} {campaign.target_audience}".lower()
    coaching_hints = ("jee", "neet", "upsc", "cat", "ielts", "batch", "coaching", "student", "scholarship", "class")
    vertical = "Coaching Institute" if any(k in text_blob for k in coaching_hints) else "Real Estate"

    leads = (
        db.query(Lead)
        .filter(
            Lead.stage.in_(["New", "Contacted", "Qualified"]),
            Lead.business_vertical == vertical,
        )
        .order_by(Lead.final_score.desc())
        .limit(max_leads)
        .all()
    )
    if not leads:
        leads = (
            db.query(Lead)
            .filter(Lead.stage.in_(["New", "Contacted", "Qualified"]))
            .order_by(Lead.final_score.desc())
            .limit(max_leads)
            .all()
        )

    custom_ctx = (
        f"Campaign '{campaign.name}' promoting {campaign.product}. "
        f"Core message: {campaign.core_messaging}"
    )

    created = []
    for lead in leads:
        fu = create_single_draft(
            db=db,
            lead=lead,
            channel=channel,
            tone=tone,
            language=language,
            custom_context=custom_ctx,
        )
        fu.sequence_label = f"Campaign: {campaign.name[:45]}"
        db.commit()
        created.append(
            {
                "followup_id": fu.id,
                "lead_id": lead.id,
                "lead_name": lead.name,
                "score_tier": lead.score_tier,
                "final_score": lead.final_score,
                "channel": fu.channel,
                "status": fu.status,
            }
        )
    return created
