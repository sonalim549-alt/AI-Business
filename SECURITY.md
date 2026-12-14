# Security Policy — AI Business Growth Platform

## Built-In Security & Privacy Safeguards

1. **Zero Hardcoded Secrets**
   - All third-party credentials (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `SMTP_*`, `TWILIO_*`, `APP_ADMIN_PASSWORD`) are loaded strictly from environment variables (`.env`) or Streamlit Cloud Secrets.
   - `.env`, `*.db`, `logs/`, and local artifacts are excluded via `.gitignore`.

2. **Privacy-Safe AI Analytics (Zero PII)**
   - The Business Analytics AI Insights engine sends **strictly aggregated metrics** (counts, conversion percentages, INR totals) to the LLM — never personal lead names, phone numbers, or email addresses.

3. **Human-in-the-Loop Messaging Control**
   - No Email or WhatsApp follow-up message is ever sent without explicit human review and approval.
   - Demo Mode defaults to safe simulated delivery so public demos never send accidental external messages.

4. **API & Input Hardening**
   - Strict Pydantic v2 schema validation across all REST endpoints.
   - Parameterized SQLAlchemy ORM queries preventing SQL injection.
   - HTTP security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`) and sliding-window API rate limiting to protect public instances against abuse.
   - Strict file upload size caps (**5 MB** max for CSV lead imports, **10 MB** max for RAG PDF/TXT documents) and filename sanitization against path traversal.
   - Optional `APP_ADMIN_PASSWORD` environment variable to lock destructive admin actions (`Reset Demo Data` and switching off Demo Mode) in production deployments without blocking public hackathon judge walkthroughs when left unset.

## Supported Versions

| Version | Supported |
| :--- | :---: |
| `main` (v1.0.x) | ✅ Yes |

## Reporting a Vulnerability
If you discover a security vulnerability, please **do not** open a public issue with exploit details. Instead, contact the repository maintainer privately via GitHub Security Advisories or email (`sonalim549@gmail.com`) with reproduction steps. We will investigate and patch confirmed issues promptly.
