"""Seed script generating 200 realistic synthetic Indian SMB leads
(100 Real Estate + 100 Coaching Institute) plus starter follow-ups,
content drafts, social posts, and marketing campaigns.

Usage:
    python scripts/seed_data.py           # Seed only if DB is empty
    python scripts/seed_data.py --reset   # Clear tables and re-seed fresh
"""

import argparse
import random
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.database import SessionLocal, init_db
from backend.models import BlogContent, FollowUpMessage, Lead, MarketingCampaign, SocialPost

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan",
    "Krishna", "Ishaan", "Rohan", "Siddharth", "Vikram", "Rajesh", "Suresh",
    "Amit", "Nikhil", "Pranav", "Varun", "Karan", "Deepak", "Manish", "Gaurav",
    "Rahul", "Harsh", "Ananya", "Diya", "Aadhya", "Saanvi", "Myra", "Kavya",
    "Priya", "Sneha", "Neha", "Pooja", "Shreya", "Ritika", "Meera", "Divya",
    "Sunita", "Kavita", "Anjali", "Ritu", "Nandini", "Tanvi", "Swati", "Sakshi",
    "Komal", "Preeti", "Bhavna",
]

LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Gupta", "Mehta", "Nair", "Iyer", "Reddy",
    "Kulkarni", "Deshmukh", "Joshi", "Malhotra", "Kapoor", "Bhatia", "Agarwal",
    "Singhal", "Rao", "Menon", "Choudhary", "Yadav", "Tiwari", "Pandey",
    "Mishra", "Saxena", "Chatterjee", "Banerjee", "Mukherjee", "Bose",
    "Kaur", "Gill", "Bansal", "Garg", "Trivedi", "Shah", "Shetty",
]

REAL_ESTATE_CITIES = [
    ("Bengaluru", ["Whitefield", "Sarjapur Road", "Electronic City", "Hebbal", "Yelahanka"]),
    ("Pune", ["Hinjewadi", "Wakad", "Baner", "Kharadi", "Viman Nagar"]),
    ("Noida", ["Sector 150", "Noida Extension", "Sector 62", "Sector 137"]),
    ("Gurugram", ["Dwarka Expressway", "Sohna Road", "Golf Course Ext", "New Gurgaon"]),
    ("Hyderabad", ["Gachibowli", "Kokapet", "Miyapur", "Kondapur"]),
    ("Jaipur", ["Mansarovar", "Vaishali Nagar", "Jagatpura", "Ajmer Road"]),
    ("Ahmedabad", ["SG Highway", "Bopal", "Shela", "Gota"]),
    ("Thane", ["Ghodbunder Road", "Kolshet", "Majiwada", "Pokhran Road"]),
    ("Indore", ["Super Corridor", "Vijay Nagar", "AB Bypass"]),
    ("Lucknow", ["Gomti Nagar Ext", "Shaheed Path", "Sushant Golf City"]),
]

COACHING_CITIES = [
    "Kota", "Delhi NCR", "Pune", "Bengaluru", "Hyderabad",
    "Jaipur", "Lucknow", "Patna", "Chandigarh", "Bhopal", "Indore", "Kanpur",
]

REAL_ESTATE_NEEDS = [
    ("2BHK Ready-to-Move Flat", 45_00_000, 85_00_000),
    ("3BHK Gated Society Apartment", 75_00_000, 1_65_00_000),
    ("RERA Approved Residential Plot", 28_00_000, 70_00_000),
    ("3BHK Luxury Villa / Row House", 1_10_00_000, 2_20_00_000),
    ("Commercial Retail Shop", 40_00_000, 1_25_00_000),
    ("2BHK Investment Property Near Metro", 38_00_000, 68_00_000),
    ("4BHK Family Residence", 1_30_00_000, 2_40_00_000),
]

REAL_ESTATE_COMPANIES = [
    "Individual Homebuyer", "NRI Family Investor", "IT Professional",
    "Small Business Owner", "Doctor / Clinic Owner", "Bank Employee",
    "Chartered Accountant", "Manufacturing Proprietor", "Retail Store Owner",
]

COACHING_NEEDS = [
    ("2-Year JEE Main + Advanced Classroom Batch", 1_15_000, 1_85_000),
    ("1-Year NEET UG Dropper Target Batch", 85_000, 1_45_000),
    ("2-Year NEET Foundation (Class 11 & 12)", 1_05_000, 1_75_000),
    ("UPSC CSE GS + CSAT Foundation Course", 95_000, 1_60_000),
    ("CAT & OMETs Weekend Classroom + Mock Series", 42_000, 72_000),
    ("Class 10 Board + NTSE Foundation Batch", 28_000, 52_000),
    ("Class 12 CBSE PCM/PCB Crash Course", 22_000, 42_000),
    ("IELTS Academic & Spoken English Fast-Track", 16_000, 30_000),
    ("SSC CGL / Banking PO Complete Classroom Batch", 18_000, 35_000),
    ("CUET UG + Board Exam Integrated Batch", 25_000, 48_000),
]

COACHING_PROFILES = [
    "Parent (Class 11 Student)", "Parent (Class 12 Student)", "Parent (Class 10 Student)",
    "College Final Year Student", "Engineering Graduate", "Drop-year Aspirant",
    "Working Professional", "B.Com Student",
]

SOURCES = [
    ("Referral", 0.14),
    ("Walk-in", 0.12),
    ("WhatsApp", 0.18),
    ("Google Ads", 0.14),
    ("Website", 0.12),
    ("Instagram", 0.12),
    ("Facebook Ads", 0.08),
    ("Justdial", 0.06),
    ("Cold Email", 0.04),
]

SOURCE_CONVERSION_BONUS = {
    "Referral": 0.24,
    "Walk-in": 0.20,
    "WhatsApp": 0.14,
    "Google Ads": 0.10,
    "Website": 0.08,
    "Instagram": 0.04,
    "Facebook Ads": 0.02,
    "Justdial": -0.02,
    "Cold Email": -0.08,
}


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def weighted_choice(rng: random.Random, options: list[tuple[str, float]]) -> str:
    items = [o[0] for o in options]
    weights = [o[1] for o in options]
    return rng.choices(items, weights=weights, k=1)[0]


def format_inr_short(amount: float) -> str:
    if amount >= 1_00_00_000:
        return f"₹{amount / 1_00_00_000:.2f} Cr"
    if amount >= 1_00_000:
        return f"₹{amount / 1_00_000:.1f} Lakh"
    return f"₹{amount:,.0f}"


def generate_phone(rng: random.Random) -> str:
    prefix = rng.choice(["98", "97", "96", "99", "91", "88", "87", "70", "79", "90"])
    rest = "".join(str(rng.randint(0, 9)) for _ in range(8))
    return f"+91 {prefix}{rest[:3]}-{rest[3:]}"


def build_real_estate_message(
    rng: random.Random,
    name: str,
    city: str,
    locality: str,
    need: str,
    budget: float,
    urgency: str,
    source: str,
) -> str:
    budget_txt = format_inr_short(budget)
    if urgency == "High":
        templates = [
            f"Hi, this is {name}. Looking for a {need} near {locality}, {city}. Budget around {budget_txt}, home loan pre-approved. Want to book a site visit this weekend.",
            f"Namaste, saw your {locality} listing via {source}. Need {need} urgently within 30 days. Budget is {budget_txt}. Please call back with brochure & RERA number.",
            f"Hello team, shifting to {city} next month. Interested in {need} in {locality} up to {budget_txt}. Ready for immediate booking if possession is clear.",
        ]
    elif urgency == "Medium":
        templates = [
            f"Hi, exploring {need} options in {locality}, {city}. Budget roughly {budget_txt}. Planning to finalize in 2-3 months. Please share floor plan and price sheet.",
            f"Saw your ad on {source}. Looking for {need} around {locality} within {budget_txt}. Can you share EMI plans and clubhouse details on WhatsApp?",
        ]
    else:
        templates = [
            f"Just checking current rates for {need} in {locality}, {city}. Budget maybe around {budget_txt}. Not in a hurry, just comparing projects.",
            f"Hi, please send brochure for your {city} project. Might invest later this year around {budget_txt}.",
        ]
    return rng.choice(templates)


def build_coaching_message(
    rng: random.Random,
    name: str,
    city: str,
    need: str,
    budget: float,
    urgency: str,
    source: str,
) -> str:
    budget_txt = format_inr_short(budget)
    if urgency == "High":
        templates = [
            f"Namaste, I am {name} from {city}. Looking to enroll immediately in {need}. Fee budget is {budget_txt}. When is the next demo class and scholarship test?",
            f"Hi, got your number via {source}. Need admission for {need} starting this batch itself. Comfortable with fees up to {budget_txt}. Can we visit the center tomorrow?",
            f"Hello, want to join {need} in {city} urgently before seats fill up. Budget around {budget_txt}. Please share batch timings and hostel/library details.",
        ]
    elif urgency == "Medium":
        templates = [
            f"Hi, enquiring about {need} at your {city} branch. Expected budget around {budget_txt}. Planning to join next month after school exams. Please share fee structure.",
            f"Hello, found you on {source}. Interested in {need}. Can you send faculty profile, past results, and installment options? Budget is {budget_txt}.",
        ]
    else:
        templates = [
            f"Just checking fees and syllabus for {need} in {city}. Budget around {budget_txt}. Still deciding between online and offline coaching.",
            f"Please share brochure for {need}. Planning for next academic session.",
        ]
    return rng.choice(templates)


def assign_stage_and_timestamps(
    rng: random.Random,
    propensity: float,
    now: datetime,
) -> tuple[str, datetime, datetime | None, datetime | None]:
    roll = rng.random()
    # Balanced realistic CRM: ~15% New, ~16% Contacted, ~15% Qualified, ~54% Closed (Won/Lost)
    if roll < 0.15:
        stage = "New"
    elif roll < 0.31:
        stage = "Contacted"
    elif roll < 0.46:
        stage = "Qualified"
    else:
        # Realistic ~50/50 Won vs Lost split driven by pre-conversion propensity + natural variance
        noisy_score = propensity + rng.gauss(0.0, 0.085)
        stage = "Won" if noisy_score >= 0.72 else "Lost"

    # Spread across 6 full months (180 days) with realistic month-over-month growth
    # Weight slightly toward recent months so growth trends & period deltas look realistic
    bucket = rng.choices(
        [(1, 30), (31, 60), (61, 90), (91, 120), (121, 150), (151, 180)],
        weights=[0.24, 0.21, 0.18, 0.15, 0.12, 0.10],
        k=1,
    )[0]
    days_ago_created = rng.randint(bucket[0], bucket[1])
    created_at = now - timedelta(days=days_ago_created, hours=rng.randint(0, 22))
    last_contacted_at = None
    last_replied_at = None

    if stage == "New":
        pass
    elif stage == "Contacted":
        contact_delay = rng.randint(0, min(3, days_ago_created))
        last_contacted_at = created_at + timedelta(days=contact_delay, hours=rng.randint(1, 8))
        if rng.random() < 0.48 and (now - last_contacted_at).days >= 1:
            last_replied_at = last_contacted_at + timedelta(hours=rng.randint(2, 48))
            if last_replied_at > now:
                last_replied_at = now - timedelta(hours=2)
    elif stage in ("Qualified", "Won"):
        last_contacted_at = created_at + timedelta(days=rng.randint(0, min(2, days_ago_created)))
        last_replied_at = last_contacted_at + timedelta(hours=rng.randint(1, 36))
        if last_replied_at > now:
            last_replied_at = now - timedelta(hours=1)
        if stage == "Qualified" and rng.random() < 0.25 and days_ago_created >= 5:
            last_contacted_at = now - timedelta(days=rng.randint(4, 10))
            last_replied_at = None
    else:  # Lost
        last_contacted_at = created_at + timedelta(days=rng.randint(1, min(5, days_ago_created)))
        if rng.random() < 0.28:
            last_replied_at = last_contacted_at + timedelta(days=rng.randint(1, 3))
            if last_replied_at > now:
                last_replied_at = now - timedelta(hours=6)

    return stage, created_at, last_contacted_at, last_replied_at


def compute_initial_placeholder_score(
    budget: float,
    min_b: float,
    max_b: float,
    urgency: str,
    source: str,
) -> tuple[int, str, str]:
    """Quick baseline rules score for Step 1 (replaced by full Rules + RF engine in Step 2)."""
    budget_ratio = (budget - min_b) / max(max_b - min_b, 1.0)
    score = int(round(30 + budget_ratio * 28))
    reasons = []
    if urgency == "High":
        score += 24
        reasons.append("high urgency")
    elif urgency == "Medium":
        score += 12
        reasons.append("moderate urgency")
    else:
        reasons.append("low urgency")

    if source in ("Referral", "Walk-in"):
        score += 16
        reasons.append(f"strong {source.lower()} intent")
    elif source in ("WhatsApp", "Google Ads", "Website"):
        score += 10
        reasons.append(f"active {source} inquiry")
    else:
        score += 4

    if budget_ratio >= 0.6:
        reasons.append("strong budget fit")

    score = max(10, min(98, score))
    tier = "Hot" if score >= 70 else ("Warm" if score >= 45 else "Cold")
    reason = f"Baseline score from {', '.join(reasons[:2])}."
    return score, tier, reason


def generate_200_leads(
    seed: int = 42,
    total_leads: int = 240,
    re_campaign_ids: list[int] | None = None,
    co_campaign_ids: list[int] | None = None,
) -> list[Lead]:
    rng = random.Random(seed)
    now = utcnow()
    leads: list[Lead] = []
    half = total_leads // 2

    for idx in range(total_leads):
        vertical = "Real Estate" if idx < half else "Coaching Institute"
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        full_name = f"{first} {last}"
        email_domain = rng.choice(["gmail.com", "yahoo.in", "outlook.com", "rediffmail.com"])
        email = f"{first.lower()}.{last.lower()}{rng.randint(10, 999)}@{email_domain}"
        phone = generate_phone(rng)
        source = weighted_choice(rng, SOURCES)
        urgency = weighted_choice(rng, [("High", 0.32), ("Medium", 0.43), ("Low", 0.25)])

        if vertical == "Real Estate":
            city, localities = rng.choice(REAL_ESTATE_CITIES)
            locality = rng.choice(localities)
            need_label, min_b, max_b = rng.choice(REAL_ESTATE_NEEDS)
            # Round to nearest 1 Lakh
            budget = float(round(rng.uniform(min_b, max_b) / 1_00_000) * 1_00_000)
            need = f"{need_label} in {locality}"
            company = rng.choice(REAL_ESTATE_COMPANIES)
            raw_message = build_real_estate_message(
                rng, full_name, city, locality, need_label, budget, urgency, source
            )
        else:
            city = rng.choice(COACHING_CITIES)
            need_label, min_b, max_b = rng.choice(COACHING_NEEDS)
            # Round to nearest 1,000 INR
            budget = float(round(rng.uniform(min_b, max_b) / 1_000) * 1_000)
            need = need_label
            company = rng.choice(COACHING_PROFILES)
            raw_message = build_coaching_message(
                rng, full_name, city, need_label, budget, urgency, source
            )

        # 1. Pre-conversion buyer intent drives realistic engagement & responsiveness first
        budget_ratio = (budget - min_b) / max(max_b - min_b, 1.0)
        urg_val = 1.0 if urgency == "High" else (0.55 if urgency == "Medium" else 0.15)
        src_bonus = SOURCE_CONVERSION_BONUS.get(source, 0.0)
        base_intent = max(
            0.05,
            min(0.95, 0.22 + 0.30 * budget_ratio + 0.32 * urg_val + src_bonus + rng.gauss(0.0, 0.07)),
        )

        # Realistic partial contact info (~18% of colder leads omit email)
        if base_intent < 0.48 and rng.random() < 0.45:
            email = None

        # Pre-conversion behavioral signals driven by buyer intent
        email_opens = max(0, min(9, int(round(rng.gauss(base_intent * 6.8, 1.0)))))
        site_visits = max(0, min(5, int(round(rng.gauss(base_intent * 3.4, 0.7)))))
        replies_count = max(0, min(6, int(round(rng.gauss(base_intent * 4.2, 0.8)))))
        if replies_count > 0:
            if base_intent >= 0.62:
                response_time_hours = round(rng.uniform(0.3, 4.5), 1)
            elif base_intent >= 0.42:
                response_time_hours = round(rng.uniform(5.0, 24.0), 1)
            else:
                response_time_hours = round(rng.uniform(28.0, 84.0), 1)
        else:
            response_time_hours = None

        # 2. True conversion propensity combines all pre-conversion signals causally
        resp_score = (
            1.0 if (response_time_hours is not None and response_time_hours <= 4.5)
            else (0.6 if (response_time_hours is not None and response_time_hours <= 24.0) else 0.2)
        )
        eng_index = 0.25 * (min(email_opens, 6) / 6.0) + 0.40 * (min(site_visits, 3) / 3.0) + 0.35 * (min(replies_count, 4) / 4.0)
        completeness_bonus = 0.06 if email else -0.05
        propensity = max(
            0.05,
            min(0.96, 0.40 * base_intent + 0.38 * eng_index + 0.20 * resp_score + completeness_bonus),
        )

        stage, created_at, last_contacted_at, last_replied_at = assign_stage_and_timestamps(
            rng, propensity, now
        )

        rules_score, score_tier, score_reason = compute_initial_placeholder_score(
            budget, min_b, max_b, urgency, source
        )

        campaign_id = None
        if vertical == "Real Estate" and re_campaign_ids and source not in ("Walk-in", "Cold Email"):
            if rng.random() < 0.80:
                campaign_id = rng.choice(re_campaign_ids)
        elif vertical == "Coaching Institute" and co_campaign_ids and source not in ("Walk-in", "Cold Email"):
            if rng.random() < 0.80:
                campaign_id = rng.choice(co_campaign_ids)

        leads.append(
            Lead(
                name=full_name,
                email=email,
                phone=phone,
                company=company,
                city=city,
                business_vertical=vertical,
                source=source,
                campaign_id=campaign_id,
                stage=stage,
                budget=budget,
                need=need,
                urgency=urgency,
                raw_message=raw_message,
                email_opens=email_opens,
                site_visits=site_visits,
                replies_count=replies_count,
                response_time_hours=response_time_hours,
                rules_score=rules_score,
                ml_score=0,
                final_score=rules_score,
                score_tier=score_tier,
                score_reason=score_reason,
                last_contacted_at=last_contacted_at,
                last_replied_at=last_replied_at,
                created_at=created_at,
                updated_at=created_at,
            )
        )

    return leads


def seed_starter_campaigns(db) -> tuple[list[int], list[int]]:
    """Seed 5 realistic Indian SMB marketing campaigns (3 Real Estate, 2 Coaching)."""
    re_campaigns = [
        MarketingCampaign(
            name="Festive Ready-to-Move 3BHK Site Visit Drive",
            product="RERA-Approved 2 & 3BHK Apartments",
            goal="Generate 120 qualified weekend site visits",
            budget=1_50_000.0,
            duration="6 Weeks",
            target_audience="Salaried IT & finance couples aged 28-42 in Bengaluru & Pune",
            recommended_channels=[
                {"channel": "Google Search Ads", "budget_share_pct": 40, "amount_inr": 60000, "rationale": "High-intent property searches"},
                {"channel": "Instagram & Facebook Lead Ads", "budget_share_pct": 35, "amount_inr": 52500, "rationale": "Model flat Reels walkthrough"},
                {"channel": "WhatsApp Click-to-Chat Retargeting", "budget_share_pct": 25, "amount_inr": 37500, "rationale": "Instant brochure & site visit slots"},
            ],
            core_messaging="Zero-wait possession, transparent carpet-area pricing, and pre-approved SBI/HDFC home loans.",
            key_messages=["100% RERA verified", "Zero GST on ready flats", "Pre-approved SBI/HDFC loans"],
            ab_ad_copy={
                "variant_a": {
                    "headline": "Move Into Your 3BHK This Season — Zero GST!",
                    "body": "RERA-approved gated flats near IT hub. Book a free family site visit this weekend.",
                    "cta": "Book Site Visit",
                    "angle": "Value & Zero Wait",
                },
                "variant_b": {
                    "headline": "Stop Paying ₹35K Rent — Own a 3BHK Starting ₹78L",
                    "body": "Instant home loan check + transparent floor plans sent directly on WhatsApp.",
                    "cta": "Get Price Sheet on WhatsApp",
                    "angle": "Rent vs Buy",
                },
            },
            timeline=[
                {"week": "Week 1", "focus": "Launch Search + Meta Lead Forms & WhatsApp instant brochure bot", "deliverables": ["2 ad sets", "WhatsApp flow"]},
                {"week": "Week 2", "focus": "A/B test rent-vs-buy creative; call all Hot leads within 10 mins", "deliverables": ["Optimize CPL"]},
                {"week": "Week 3", "focus": "Retarget brochure openers with weekend site-visit cab offer", "deliverables": ["Site visit drive"]},
                {"week": "Week 4", "focus": "Close festive booking offers & shift budget to top ad set", "deliverables": ["ROI audit"]},
            ],
            status="Active",
            simulated_impressions=84500,
            simulated_clicks=3120,
            simulated_conversions=96,
        ),
        MarketingCampaign(
            name="NRI & Metro Corridor Plot Investment Campaign",
            product="RERA Approved Residential Plots Near Metro",
            goal="Sell 25 highway & metro-corridor plots",
            budget=1_10_000.0,
            duration="4 Weeks",
            target_audience="Senior IT managers, doctors & NRI investors aged 32-52",
            recommended_channels=[
                {"channel": "Google Search Ads", "budget_share_pct": 45, "amount_inr": 49500, "rationale": "Captures plot investment searches"},
                {"channel": "LinkedIn & Instagram", "budget_share_pct": 35, "amount_inr": 38500, "rationale": "Targets high-income investors"},
                {"channel": "WhatsApp Video Walkthroughs", "budget_share_pct": 20, "amount_inr": 22000, "rationale": "Direct drone video sharing"},
            ],
            core_messaging="High-appreciation RERA plots with clear title, gated roads & 12-15% historical corridor growth.",
            key_messages=["Clear title & RERA", "Drone site tour on WhatsApp", "Flexible payment milestones"],
            ab_ad_copy={
                "variant_a": {"headline": "RERA Plots 5 Mins From Metro — High Appreciation", "body": "Clear title gated plots with clubhouse.", "cta": "Get Layout Map", "angle": "Location Growth"},
                "variant_b": {"headline": "Invest in Land That Grows Faster Than FDs", "body": "Watch 60-sec drone video & price sheet on WhatsApp.", "cta": "Watch Drone Tour", "angle": "ROI"},
            },
            timeline=[
                {"week": "Week 1", "focus": "Launch drone Reels & Google Search", "deliverables": ["Drone video"]},
                {"week": "Week 2", "focus": "Investor webinar & site visit bookings", "deliverables": ["Webinar"]},
            ],
            status="Active",
            simulated_impressions=56200,
            simulated_clicks=2140,
            simulated_conversions=48,
        ),
        MarketingCampaign(
            name="Monsoon Zero-Brokerage 2BHK First Homebuyer Push",
            product="Affordable 2BHK Starter Homes",
            goal="Generate 90 first-time homebuyer inquiries",
            budget=75_000.0,
            duration="4 Weeks",
            target_audience="Young salaried couples aged 25-34 paying high monthly rent",
            recommended_channels=[
                {"channel": "Instagram Reels Ads", "budget_share_pct": 50, "amount_inr": 37500, "rationale": "Strong young-family reach"},
                {"channel": "Google Local Ads", "budget_share_pct": 30, "amount_inr": 22500, "rationale": "Local buyer intent"},
                {"channel": "WhatsApp Retargeting", "budget_share_pct": 20, "amount_inr": 15000, "rationale": "EMI calculator follow-up"},
            ],
            core_messaging="Own your first 2BHK with zero brokerage and EMI matching your current rent.",
            key_messages=["Zero brokerage", "EMI starts ₹32K/mo", "PMAY & SBI assistance"],
            ab_ad_copy={
                "variant_a": {"headline": "First 2BHK With Zero Brokerage!", "body": "Move in before year end.", "cta": "Check EMI", "angle": "Affordability"},
                "variant_b": {"headline": "Why Rent When Your Own 2BHK Costs the Same?", "body": "Free loan eligibility check.", "cta": "Book Visit", "angle": "Comparison"},
            },
            timeline=[
                {"week": "Week 1", "focus": "Launch Reels + EMI calculator lead form", "deliverables": ["EMI quiz"]},
                {"week": "Week 2", "focus": "Weekend open house blitz", "deliverables": ["Open house"]},
            ],
            status="Completed",
            simulated_impressions=49800,
            simulated_clicks=1980,
            simulated_conversions=44,
        ),
    ]

    co_campaigns = [
        MarketingCampaign(
            name="JEE & NEET 2027 National Scholarship Admission Drive",
            product="2-Year Classroom + Test Series Foundation Batch",
            goal="Enroll 80 new Class 11 students",
            budget=90_000.0,
            duration="6 Weeks",
            target_audience="Parents of Class 10 board students & CBSE/ICSE school toppers",
            recommended_channels=[
                {"channel": "Instagram Reels & Meta Lead Ads", "budget_share_pct": 45, "amount_inr": 40500, "rationale": "Parent & student Reels reach"},
                {"channel": "Google Local Search Ads", "budget_share_pct": 35, "amount_inr": 31500, "rationale": "Captures coaching searches"},
                {"channel": "WhatsApp Parent Counseling Broadcast", "budget_share_pct": 20, "amount_inr": 18000, "rationale": "Instant scholarship admit card"},
            ],
            core_messaging="Small 35-student batches, 1-on-1 doubt clinics, and up to 75% merit scholarship.",
            key_messages=["Up to 75% scholarship", "35-student small batches", "Weekly parent progress reports"],
            ab_ad_copy={
                "variant_a": {"headline": "Win Up to 75% Scholarship for JEE & NEET 2027", "body": "Register for Sunday's Free Merit Test.", "cta": "Register Free", "angle": "Scholarship"},
                "variant_b": {"headline": "Small Batches. Big Ranks. Admissions Open!", "body": "Only 35 students per classroom with personal mentors.", "cta": "Book Free Demo Class", "angle": "Quality"},
            },
            timeline=[
                {"week": "Week 1", "focus": "Promote Free Scholarship Test with topper reels", "deliverables": ["Test landing page"]},
                {"week": "Week 2", "focus": "Host Sunday test + instant WhatsApp scorecard", "deliverables": ["Scorecards"]},
                {"week": "Week 3", "focus": "1-on-1 parent counseling & demo lectures", "deliverables": ["Demo week"]},
                {"week": "Week 4", "focus": "Early-bird fee deadline reminders", "deliverables": ["Enrollment close"]},
            ],
            status="Active",
            simulated_impressions=62400,
            simulated_clicks=2680,
            simulated_conversions=74,
        ),
        MarketingCampaign(
            name="Weekend CAT, UPSC & IELTS Career Accelerator",
            product="Weekend Classroom + Mock Interview Program",
            goal="Generate 65 high-intent graduate & working-pro leads",
            budget=55_000.0,
            duration="4 Weeks",
            target_audience="Final-year college students and early-career IT professionals aged 21-27",
            recommended_channels=[
                {"channel": "Instagram Stories & Reels", "budget_share_pct": 45, "amount_inr": 24750, "rationale": "College & young-pro discovery"},
                {"channel": "Google Search Ads", "budget_share_pct": 35, "amount_inr": 19250, "rationale": "Exam prep intent"},
                {"channel": "LinkedIn Lead Gen Forms", "budget_share_pct": 20, "amount_inr": 11000, "rationale": "Working professionals"},
            ],
            core_messaging="Crack CAT 99+%ile, UPSC Prelims, or IELTS Band 8 without quitting your job.",
            key_messages=["Weekend live batches", "Free diagnostic mock", "1-on-1 mentor feedback"],
            ab_ad_copy={
                "variant_a": {"headline": "Target IIMs on Weekends — Free Mock Diagnostic", "body": "Take a 30-min diagnostic test & get a custom roadmap.", "cta": "Take Free Test", "angle": "Diagnostic"},
                "variant_b": {"headline": "IELTS Band 8 in 6 Weeks — Live Speaking Drills", "body": "Daily 1-on-1 mock speaking evaluations.", "cta": "Join Demo Session", "angle": "Outcome"},
            },
            timeline=[
                {"week": "Week 1", "focus": "Launch free diagnostic mock landing page & Reels", "deliverables": ["Diagnostic funnel"]},
                {"week": "Week 2", "focus": "WhatsApp score review + counselor callback", "deliverables": ["Counseling"]},
            ],
            status="Completed",
            simulated_impressions=44800,
            simulated_clicks=1820,
            simulated_conversions=58,
        ),
    ]

    db.add_all(re_campaigns + co_campaigns)
    db.flush()
    return [c.id for c in re_campaigns], [c.id for c in co_campaigns]


def seed_starter_marketing_records(db, leads: list[Lead]) -> None:
    now = utcnow()
    rng = random.Random(101)

    # 1. Rich 6-month Follow-ups (~100 messages across Sent, Pending, Skipped, Email & WhatsApp)
    contacted_leads = [l for l in leads if l.stage in ("Contacted", "Qualified", "Won", "Lost")]
    for i, lead in enumerate(contacted_leads[:95]):
        channel = "WhatsApp" if i % 3 != 0 else "Email"
        tone = rng.choice(["friendly", "professional", "urgent"])
        lang = rng.choice(["English", "Hinglish", "Hindi"])
        sent_at = lead.last_contacted_at or (lead.created_at + timedelta(hours=4))
        due_at = sent_at + timedelta(days=3)
        status = "Sent" if i < 82 else ("Pending" if i < 90 else "Skipped")
        body = (
            f"Namaste {lead.name}, following up regarding your inquiry for {lead.need} "
            f"in {lead.city}. Would you like to schedule a quick call or visit this week?"
        )
        db.add(
            FollowUpMessage(
                lead_id=lead.id,
                channel=channel,
                subject=None if channel == "WhatsApp" else f"Next steps for {lead.need}",
                message_body=body,
                status=status,
                tone=tone,
                language=lang,
                sequence_step=1,
                sequence_label=f"{lead.score_tier} • Step 1",
                delivery_mode="simulated" if status == "Sent" else None,
                delivery_note="Simulated send (Seeded history)" if status == "Sent" else None,
                generation_mode="fallback_template",
                lead_stage_snapshot=lead.stage,
                lead_score_snapshot=lead.final_score,
                due_at=now + timedelta(hours=2) if status == "Pending" else due_at,
                approved_at=sent_at if status == "Sent" else None,
                sent_at=sent_at if status == "Sent" else None,
                created_at=sent_at if status == "Sent" else now,
            )
        )

    # 2. Starter Blog Content drafts
    db.add_all(
        [
            BlogContent(
                topic="First-Time Homebuyer Checklist in India: RERA, Carpet Area & Home Loan Tips",
                content_type="Blog Post",
                tone="Professional",
                language="English",
                brand_voice="Trustworthy, practical Indian real estate advisor",
                target_audience="Salaried families in Tier-1 & Tier-2 Indian cities",
                seo_keywords=[
                    "RERA checklist India",
                    "first time homebuyer India",
                    "carpet area vs super built up",
                    "home loan pre approval tips",
                ],
                outline="1. Verify RERA Registration\n2. Understand Carpet vs Built-Up Area\n3. Hidden Costs (Stamp Duty, GST, Maintenance)\n4. Home Loan Pre-Approval Checklist",
                draft="Buying your first home in India is a milestone decision. Start by verifying the project's RERA registration number on your state RERA portal, comparing carpet area carefully, and getting home loan pre-approval before site visits to negotiate better pricing.",
                meta_title="First-Time Homebuyer Checklist India | RERA & Loan Guide",
                meta_description="Essential RERA, carpet area, and home loan checklist for first-time homebuyers across India.",
                channel_rewrites={
                    "linkedin": "Buying your first home in India? Never skip RERA verification and carpet area comparison.",
                    "instagram": "🏡 Save this 4-step Indian Homebuyer Checklist before your next site visit! ✨",
                    "whatsapp": "Namaste! Sharing our quick RERA & home-loan checklist before your weekend site visit.",
                },
            ),
            BlogContent(
                topic="How to Choose the Right JEE/NEET Coaching Batch for Class 11 Students",
                content_type="Blog Post",
                tone="Friendly",
                language="English",
                brand_voice="Encouraging academic mentor for students & parents",
                target_audience="Parents of Class 10 & 11 students across India",
                seo_keywords=[
                    "best JEE coaching batch",
                    "NEET foundation Class 11",
                    "coaching scholarship test",
                    "small batch size coaching",
                ],
                outline="1. Batch Size & Doubt Resolution\n2. Regular Mock Test Analytics\n3. Board + Competitive Exam Balance\n4. Scholarship & Fee Structure",
                draft="Selecting the right coaching institute after Class 10 sets the tone for two crucial years. Parents should prioritize batch size, weekly test feedback, NCERT alignment, and accessible doubt counters over flashy advertisements.",
                meta_title="Choose the Best Class 11 JEE/NEET Coaching Batch",
                meta_description="A parent's guide to selecting the ideal Class 11 JEE or NEET coaching program.",
                channel_rewrites={
                    "linkedin": "Parents of Class 10 toppers: batch size and weekly error analysis beat giant lecture halls.",
                    "instagram": "🎓 Class 11 JEE/NEET Checklist for Parents! Book a free demo & scholarship test this Sunday.",
                    "whatsapp": "Namaste! Choosing a Class 11 batch? Reply 'DEMO' for this Sunday's free scholarship test.",
                },
            ),
        ]
    )

    # 3. Starter Social Posts
    start_day = date.today()
    social_samples = [
        ("Instagram", "Property Walkthrough", "Step inside our sun-lit 3BHK model flat in Whitefield! Swipe for carpet area & pricing.", ["#RealEstateIndia", "#3BHK", "#HomeBuying"], "7:30 PM IST", "Bright modern Indian 3BHK living room with balcony view"),
        ("LinkedIn", "Market Insight", "Why infrastructure corridors are driving 12-15% appreciation across Pune & Hyderabad micro-markets.", ["#IndianRealEstate", "#PropertyInvestment"], "9:30 AM IST", "Clean real estate growth infographic in teal and gold"),
        ("Instagram", "Student Success", "Meet Aarav: From 62% in first mock test to 99.1 percentile in JEE Main with weekly error analysis.", ["#JEEMain", "#StudentSuccess", "#Coaching"], "6:30 PM IST", "Celebratory student success card with 99.1%ile badge"),
        ("Facebook", "Parent Guide", "Admissions open for Class 11 NEET & JEE Foundation! Register for Sunday's Free Scholarship Test.", ["#NEET2027", "#ScholarshipTest", "#AdmissionsOpen"], "8:00 PM IST", "Warm academic banner announcing Sunday scholarship test"),
        ("WhatsApp", "Site Visit Invite", "Weekend Site Visit Special: Zero brokerage + free home loan eligibility check this Sat & Sun.", ["#WeekendVisit", "#RERA"], "11:00 AM IST", "Weekend open house invite banner"),
    ]
    for i, (platform, pillar, caption, tags, best_time, img_p) in enumerate(social_samples, start=1):
        db.add(
            SocialPost(
                plan_name="Indian SMB Starter Plan",
                day_number=i,
                scheduled_date=start_day + timedelta(days=i - 1),
                platform=platform,
                post_idea=f"Day {i}: {pillar}",
                content_pillar=pillar,
                caption=caption,
                hashtags=tags,
                best_posting_time=best_time,
                image_prompt=img_p,
                status="Posted" if i <= 2 else "Planned",
            )
        )


def seed_database(reset: bool = False) -> None:
    init_db()
    db = SessionLocal()
    try:
        existing_leads = db.query(Lead).count()
        if existing_leads > 0 and not reset:
            print(f"Database already contains {existing_leads} leads. Use --reset to re-seed.")
            return

        if reset:
            db.query(FollowUpMessage).delete()
            db.query(Lead).delete()
            db.query(BlogContent).delete()
            db.query(SocialPost).delete()
            db.query(MarketingCampaign).delete()
            db.commit()

        re_camp_ids, co_camp_ids = seed_starter_campaigns(db)
        leads = generate_200_leads(
            seed=42,
            total_leads=240,
            re_campaign_ids=re_camp_ids,
            co_campaign_ids=co_camp_ids,
        )
        db.add_all(leads)
        db.flush()

        seed_starter_marketing_records(db, leads)
        db.commit()

        re_count = sum(1 for l in leads if l.business_vertical == "Real Estate")
        ci_count = sum(1 for l in leads if l.business_vertical == "Coaching Institute")
        print(
            f"Successfully seeded {len(leads)} 6-month Indian SMB leads "
            f"({re_count} Real Estate, {ci_count} Coaching Institute), 5 campaigns, "
            "95 follow-ups, blog drafts, and social posts."
        )
    finally:
        db.close()


def backfill_engagement_metrics(seed: int = 42) -> int:
    """Populate realistic engagement/response columns on existing leads that have zeros."""
    init_db()
    rng = random.Random(seed)
    db = SessionLocal()
    updated = 0
    try:
        leads = db.query(Lead).all()
        for lead in leads:
            if (lead.email_opens or 0) == 0 and (lead.site_visits or 0) == 0 and (lead.replies_count or 0) == 0:
                if lead.business_vertical == "Real Estate":
                    min_b, max_b = 25_00_000.0, 2_20_00_000.0
                else:
                    min_b, max_b = 15_000.0, 1_85_000.0
                budget_ratio = max(0.0, min(1.0, (lead.budget - min_b) / max(max_b - min_b, 1.0)))
                intent_level = (
                    0.30 * budget_ratio
                    + (0.35 if lead.urgency == "High" else (0.18 if lead.urgency == "Medium" else 0.04))
                    + (0.20 if lead.source in ("Referral", "Walk-in", "WhatsApp") else 0.08)
                    + (0.22 if lead.stage == "Won" else (0.10 if lead.stage == "Qualified" else (-0.08 if lead.stage == "Lost" else 0.0)))
                    + rng.uniform(-0.18, 0.18)
                )
                intent_level = max(0.05, min(0.98, intent_level))

                lead.email_opens = max(0, min(9, int(round(rng.gauss(intent_level * 6.5, 1.6)))))
                lead.site_visits = max(0, min(5, int(round(rng.gauss(intent_level * 3.2, 1.0)))))
                lead.replies_count = (
                    0
                    if lead.stage == "New" and rng.random() < 0.7
                    else max(0, min(6, int(round(rng.gauss(intent_level * 3.8, 1.1)))))
                )
                if lead.replies_count > 0:
                    if intent_level >= 0.65:
                        lead.response_time_hours = round(rng.uniform(0.4, 5.5), 1)
                    elif intent_level >= 0.42:
                        lead.response_time_hours = round(rng.uniform(4.0, 28.0), 1)
                    else:
                        lead.response_time_hours = round(rng.uniform(22.0, 84.0), 1)
                else:
                    lead.response_time_hours = None
                updated += 1
        db.commit()
        print(f"Backfilled engagement metrics for {updated} existing leads.")
        return updated
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed GrowthPulse AI SQLite database.")
    parser.add_argument("--reset", action="store_true", help="Clear existing data before seeding.")
    parser.add_argument("--backfill-engagement", action="store_true", help="Backfill engagement columns on existing leads.")
    args = parser.parse_args()
    if args.backfill_engagement:
        backfill_engagement_metrics()
    else:
        seed_database(reset=args.reset)
