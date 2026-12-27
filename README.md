<div align="center">

<img src="extension/icons/icon-128.png" alt="Policy Safeguard Logo" width="84" height="84" />

# Policy Safeguard v3.1

**Context-Aware Digital Terms & Privacy Policy Threat Analyzer**

*Stop blindly clicking "I Agree." Uncover predatory clauses, verify GDPR/CCPA/DPDPA protections, jump straight to risky sentences on the page, and ask a grounded AI lawyer anything—right inside Chrome.*

![Version](https://img.shields.io/badge/Version-3.1.0-4F46E5?style=for-the-badge)
![Chrome MV3](https://img.shields.io/badge/Chrome-Manifest%20V3-0F172A?style=for-the-badge&logo=googlechrome&logoColor=white)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-059669?style=for-the-badge&logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Gemini AI](https://img.shields.io/badge/AI-Google%20Gemini-6366F1?style=for-the-badge&logo=googlegemini&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-74%20Passed-10B981?style=for-the-badge)
![Benchmark](https://img.shields.io/badge/Benchmark%20F1-100%25-10B981?style=for-the-badge)

</div>

---

## Table of Contents

- [Why Policy Safeguard?](#why-policy-safeguard)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [How Context-Aware Scoring Works](#how-context-aware-scoring-works)
- [The 12 Risk Categories & 42 Rules](#the-12-risk-categories--42-rules)
- [Evaluation Benchmark](#evaluation-benchmark)
- [UI Overview (v3.1 Precision Tabbed Drawer)](#ui-overview-v31-precision-tabbed-drawer)
- [Project Structure](#project-structure)
- [Quick Start Guide](#quick-start-guide)
- [API Reference](#api-reference)
- [Configuration & Multi-Model AI Fallback](#configuration--multi-model-ai-fallback)
- [Testing & Quality Checks](#testing--quality-checks)
- [Security & Privacy Design](#security--privacy-design)
- [Roadmap](#roadmap)

---

## Why Policy Safeguard?

Most people accept dozens of **Privacy Policies** and **Terms of Service** every year without reading them. Predatory apps—especially instant lending and credit apps—bury critical threats inside thousands of words of legalese:

- Uploading your **phone contact list**, **SMS messages**, and **call logs**
- Contacting your **friends, family, or employer** if a payment is overdue
- Enabling **automatic bank debits**, hidden processing charges, and **36%+ penalty interest**
- Tracking **continuous background GPS location** and **biometric identifiers**
- Retaining data **indefinitely** and forcing **mandatory binding arbitration**

Existing highlighters either use **dumb keyword matching** (which falsely flags *"We do **not** sell your personal data"*) or pass raw text straight to an LLM (which is slow, inconsistent, and prone to rate limits).

**Policy Safeguard combines both approaches** into a fast, transparent, **hybrid neuro-symbolic pipeline**: deterministic rule-based scanning with negation filtering and proportionality-aware app context, paired with structured Google Gemini analysis and grounded Q&A on demand.

---

## Key Features

| Feature | What It Does |
| :--- | :--- |
| **True Context-Aware Scoring** | Auto-detects **8 app/website categories** (*Lending & Finance*, *Video/Voice & Media*, *Maps/Travel*, *Health & Wellness*, *E-Commerce*, *Social Media*, *Productivity/SaaS*, *General*) and adjusts severity by proportionality. Users can also switch context live in the drawer. |
| **Negation & User-Rights Filtering** | Filters protective statements like *"We do not sell your personal data"* and *"You may request deletion of your account at any time"*—while catching sneaky contrast pivots (*"We do not sell directly, however we share..."*). |
| **Non-Escalating Transparency Guards** | Prevents low-risk disclosures (anonymized/aggregated stats, legal/court-order disclosures, standard liability caps, COPPA statements) from being falsely escalated to **Critical**. |
| **Hybrid Neuro-Symbolic AI (`POST /ai-summary`)** | Sends **both** the policy text *and* rule-engine findings + app context to Google Gemini, returning structured JSON (`verdict`, `tldr`, `top_red_flags`, `missing_protections`, `good_signs`). Never fakes "safe" when AI is unavailable. |
| **Multi-Model Gemini Fallback** | Automatically resolves `backend/.env` from any working directory and fails over cleanly across `gemini-3.5-flash-lite` → `gemini-3.1-flash-lite` → `gemini-3.6-flash` → `gemini-3.5-flash` → `gemini-3.7-flash` on `429` quota, `404` deprecation, or `503` overload. |
| **Ask This Policy Q&A (`POST /ask`)** | Multi-turn chat inside the sidebar with starter prompt pills; answers are strictly grounded in the scanned policy text. |
| **GDPR / CCPA / India DPDPA Checklist** | Evaluates **8 positive safeguards** (no-sell pledge, erasure right, encryption, DPO/grievance contact, advance notice, COPPA, opt-out, regulation mentions) with evidence snippets. |
| **Shadow DOM Chrome MV3 Extension** | Isolated Obsidian Slate + Crisp White LegalTech UI with **zero CSS leakage**, inline SVG icons, toolbar risk-score badge, right-click **"Analyze selected policy text"** menu, and **Locate on page** smooth scroll & highlight pulse. |
| **Paste Text, History & Policy Diff** | Popup includes a **Paste Text** tab for mobile app/Play Store policies, scan **History** stored locally, **Policy Diff** banners when a domain's score changes, configurable **API URL**, and one-click **2× Retina PNG Visual Report Card** export. |

---

## System Architecture

```mermaid
flowchart LR
    subgraph Browser["Chrome Browser (Manifest V3)"]
        P["Policy / Terms Webpage"]
        CS["Content Script\n(Shadow DOM Drawer v3.1)"]
        POP["Extension Popup\n(Scan · Paste · History)"]
        SW["MV3 Service Worker\n(Badges · Context Menu · Storage)"]
    end

    subgraph Backend["FastAPI Backend (localhost:8000)"]
        API["FastAPI Router\n(/health · /contexts · /analyze · /ai-summary · /ask)"]
        CTX["Context Profiler\n(8 App Categories)"]
        RE["Risk Engine\n(42 Regex Rules + Negation Filter)"]
        CMP["Compliance Checker\n(GDPR · CCPA · DPDPA)"]
        AI["AI Service\n(Structured JSON + Multi-Model Fallback)"]
    end

    LLM["Google Gemini API\n(Flash-Lite / Flash Chain)"]

    P -->|"Extract clean text"| CS
    CS -->|"POST /analyze"| API
    POP -->|"POST /analyze (Paste)"| API
    CS -->|"Badge & history"| SW
    API --> CTX
    API --> RE
    API --> CMP
    CTX --> RE
    RE -->|"Structured RiskReport"| API
    API -->|"POST /ai-summary & /ask"| AI
    AI -->|"Cross-checked prompt"| LLM
    LLM -->|"JSON verdict / Q&A"| AI
```

### Request Flow (Two-Stage Hybrid Pipeline)

```mermaid
sequenceDiagram
    actor User
    participant Ext as Chrome Extension
    participant API as FastAPI Backend
    participant Rules as Rule Engine + Context
    participant Gemini as Gemini AI

    User->>Ext: Open policy page & click "Analyze Policy"
    Ext->>API: POST /analyze {text, url, context_override}
    API->>Rules: Detect context → Match 42 rules → Filter negations → Check compliance
    Rules-->>API: RiskReport (score, adjusted clauses, checklist, stats)
    API-->>Ext: Instant deterministic report (<50ms)
    Ext->>Ext: Update toolbar badge, save scan diff, render 5-tab drawer

    opt User opens "AI Lawyer" or "Ask"
        User->>Ext: Click "Generate Summary" or ask question
        Ext->>API: POST /ai-summary or POST /ask
        API->>Gemini: Policy text + rule findings + context
        Gemini-->>API: Structured JSON summary or grounded answer
        API-->>Ext: Display verdict, red flags, good signs, or answer
    end
```

---

## How Context-Aware Scoring Works

1. **Detect App Context (`context_profiler.py`):** Scores URL hints and policy keywords across 8 profiles:

   | Context Key | Label | Expected (Downgraded) | Elevated (Extra Weight / Upgraded) |
   | :--- | :--- | :--- | :--- |
   | `lending_finance` | Lending & Finance | — | Contacts, Location, Camera/Mic, Auto-Debit, Biometrics, Data Selling (+5) |
   | `communication_media` | Video, Voice & Media | Camera & Mic* | Contacts, Data Selling, Biometrics (+4) |
   | `navigation_maps` | Maps, Travel & Delivery | Location* | Contacts, Camera/Mic, Biometrics (+4) |
   | `health_fitness` | Health & Wellness | — | Data Selling, Cross-Device, Location, Retention, Biometrics (+6) |
   | `ecommerce` | E-Commerce & Retail | — | Contacts, Camera/Mic, Biometrics (+5) |
   | `social_media` | Social Media & Community | Camera & Mic* | Data Selling, Cross-Device, Biometrics, Child Data (+5) |
   | `productivity_saas` | Productivity & SaaS | — | Contacts, Location, Biometrics, Data Selling (+5) |
   | `general` | General Web / App | — | Default weights (+0) |

   *\*Qualifiers like `continuous`, `background`, `persistent`, `always-on`, or `without consent` are **never** downgraded—even on video or maps apps.*

2. **Filter Negations & User Rights (`risk_engine.py`):**
   - Suppresses negated promises (*"We do not sell your personal data"*), unless a contrast word (`but`, `however`, `except`, `although`) introduces a real threat in the same sentence or matched span.
   - Suppresses user-controlled account deletion statements (*"You may request deletion of your account at any time"*) from triggering arbitrary termination warnings.
   - Preserves risk-bearing negatives (*"without explicit consent"*, *"no refund"*).

3. **Deduplicate by Unique Category:**
   - Each unique flagged category contributes **once** using its highest severity:
     - **Critical (`red`)**: `20 pts` (+ context `elevated_bonus` if applicable)
     - **Warning (`yellow`)**: `10 pts`
     - **Info (`green`)**: `2 pts`
   - Total score is capped at `100` to prevent repetitive phrasing from inflating scores.

4. **Risk Thresholds:**
   - **0–25:** `SAFE` (green)
   - **26–55:** `CAUTION` (amber)
   - **56–100:** `DANGEROUS` (red)

---

## The 12 Risk Categories & 42 Rules

| # | Category | Rules | Key Patterns Detected |
| :---: | :--- | :---: | :--- |
| 1 | Data Selling to Third Parties | 6 | Third-party/broker selling, monetization, sharing without consent, anonymized stats, government disclosure |
| 2 | Contact List Access | 4 | Contacts/phonebook sync, SMS & call log reading, contacting friends/family/employer, device storage/gallery |
| 3 | Auto-Debit & Financial Penalties | 5 | Automatic debits, hidden/processing fees, late penalties & 30%+ APR, recurring billing |
| 4 | Location Tracking | 4 | GPS collection, continuous/background tracking, movement monitoring, tracking when unused |
| 5 | Camera & Microphone Access | 4 | Camera/photo access, background audio recording, microphone use, screen capture/recording |
| 6 | Indefinite Data Retention | 3 | Perpetual storage, retention after account deletion, missing erasure mechanism |
| 7 | Waiver of Legal Rights | 3 | Class-action lawsuit waiver, mandatory binding arbitration, liability caps |
| 8 | Unilateral Policy Changes | 2 | Modifying terms without notice/consent, continued-use implicit acceptance |
| 9 | Arbitrary Account Termination | 2 | Company-initiated termination without cause/notice, termination with no refund |
| 10 | Children's Data Collection | 2 | Collecting minor data, positive COPPA safeguard detection (`green`) |
| 11 | Biometric Data Collection | 2 | Fingerprints, face scans, iris/voice prints, facial recognition |
| 12 | Cross-Device Tracking | 5 | Cross-platform tracking, device fingerprinting, ad IDs/pixels, social media profiling, Wi-Fi/Bluetooth beacons |

**Total:** `42` compiled regex rules (`risk_rules.py`) + `8` compliance safeguard checks (`compliance.py`).

---

## Evaluation Benchmark

Run `python evaluate.py` inside `backend/` to reproduce metrics across 12 labeled benign, negation-heavy, context-sensitive, and predatory policies:

| Case | Detected Context | Score | Expected | Result |
| :--- | :--- | :---: | :---: | :---: |
| TaskPulse Productivity (sample policy) | `productivity_saas` | `2` | Safe | PASS |
| CashQuick Predatory Loan (sample policy) | `lending_finance` | `100` | Risky | PASS |
| Privacy-First Notes App (strong negations) | `general` | `2` | Safe | PASS |
| Video Call App (active camera/mic) | `communication_media` | `2` | Safe | PASS |
| Loan App (camera/mic + contacts + SMS) | `lending_finance` | `50` | Risky | PASS |
| Navigation App (active GPS) | `navigation_maps` | `2` | Safe | PASS |
| Aggressive Ad-Tech Tracker | `general` | `30` | Risky | PASS |
| Predatory Subscription + Forced Arbitration | `general` | `60` | Risky | PASS |
| Health App Selling Data + Indefinite Retention | `health_fitness` | `78` | Risky | PASS |
| Minimal Transparent Open-Source Tool | `general` | `0` | Safe | PASS |
| Loan App with Contrast Negation Trick | `lending_finance` | `50` | Risky | PASS |
| Standard SaaS with GDPR Notice & Encryption | `general` | `0` | Safe | PASS |

```text
Confusion Matrix: TP=6  FP=0  TN=6  FN=0
Accuracy : 100.0%
Precision: 100.0%
Recall   : 100.0%
F1 Score : 100.0%
```

> *Note: This curated benchmark demonstrates rule precision, negation handling, and context adjustments. Adding larger real-world scraped datasets is on the roadmap for broader statistical validation.*

---

## UI Overview (v3.1 Precision Tabbed Drawer)

Policy Safeguard renders inside a **Shadow DOM** host (`#policy-safeguard-host`) with an Obsidian Slate header, crisp white cards, electric indigo accents, and inline SVG icons—completely immune to host-page CSS conflicts.

```text
┌──────────────────────────────────────────────────────────┐
│  [Shield]  Policy Safeguard               [Export] [ X ] │
│            Context-Aware Threat Analyzer                 │
├──────────┬─────────────┬───────────┬───────┬─────────────┤
│ Overview │ Clauses [5] │ AI Lawyer │  Ask  │ Checklist   │
├──────────┴─────────────┴───────────┴───────┴─────────────┤
│                                                          │
│   ╭───────╮   [ DANGEROUS ]                              │
│   │  95   │   High Risk Detected                         │
│   │ / 100 │   Serious privacy or financial risks found.  │
│   ╰───────╯                                              │
│   [ 3 Critical ]   [ 2 Warning ]   [ 1 Info ]            │
│                                                          │
│   [ App Context:  Lending & Finance            ▾ ]       │
│   [ ✨ AI Lawyer TL;DR ]     [ 💬 Ask Policy ]           │
│                                                          │
│   KEY FINDINGS                                [View all] │
│   • Contact List Access            →                     │
│   • Auto-Debit & Financial         →                     │
│   • Data Selling to Third Parties  →                     │
└──────────────────────────────────────────────────────────┘
```

- **Overview:** Animated SVG score ring, severity tiles, filtered negation stats, live App Context dropdown, Policy Diff banner, and clickable Key Findings.
- **Clauses:** Live keyword search, severity filter pills, expandable cards with highlighted excerpts, context notes, recommendations, and **Locate on page** scroll-and-highlight.
- **AI Lawyer:** Dedicated Gemini workspace with verdict badge, plain-English TL;DR, red flags, missing protections, and good signs.
- **Ask:** Multi-turn chat thread with starter question pills grounded strictly in the policy text.
- **Checklist:** Progress meter and evidence snippets for GDPR / CCPA / India DPDPA protections.

---

## Project Structure

```text
policy-threat-analyzer/
├── README.md
├── backend/
│   ├── .env.example                 # Environment template (copy to .env)
│   ├── requirements.txt             # FastAPI, Pydantic, google-genai, dotenv, pytest
│   ├── evaluate.py                  # Precision / Recall / F1 benchmark script
│   ├── app/
│   │   ├── main.py                  # FastAPI v3.0.0 routes & CORS
│   │   ├── models/
│   │   │   └── schemas.py           # Pydantic request & response models
│   │   └── engine/
│   │       ├── context_profiler.py  # 8 app profiles & proportionality logic
│   │       ├── compliance.py        # 8 GDPR / CCPA / DPDPA checks
│   │       ├── risk_categories.py   # SeverityLevel & 12 RiskCategory enums
│   │       ├── risk_rules.py        # 42 compiled regex rules & lookup helpers
│   │       ├── risk_engine.py       # Negation filtering & unique-category scoring
│   │       └── ai_service.py        # Hybrid Gemini JSON summary, Q&A & model fallback
│   └── tests/
│       ├── test_api.py              # Endpoint, override, AI unavailable & Q&A tests
│       ├── test_risk_engine.py      # Negation, context, compliance & scoring tests
│       ├── test_risk_rules.py       # Rule integrity & pattern matching tests
│       └── sample_policies/
│           ├── benign_app.txt
│           └── predatory_loan_app.txt
└── extension/
    ├── manifest.json                # Manifest V3 config (v3.0.0)
    ├── icons/
    │   ├── icon-16.png
    │   ├── icon-48.png
    │   └── icon-128.png
    ├── background/
    │   └── service-worker.js        # Per-tab badges, context menu & scan history
    ├── content/
    │   ├── content.js               # Shadow DOM v3.1 tabbed drawer & DOM locator
    │   └── content.css              # Scoped Obsidian Slate LegalTech styles
    └── popup/
        ├── popup.html               # Scan, Paste Text, History & Settings UI
        ├── popup.css                # Matching popup theme
        └── popup.js                 # Async/await health check, paste scan & history
```

---

## Quick Start Guide

### Prerequisites
- **Python 3.11+** (tested on Python 3.13)
- **Google Chrome** (or any Chromium browser supporting Manifest V3)
- Optional: A free **Google Gemini API key** from [Google AI Studio](https://aistudio.google.com/)

### 1. Clone & Set Up the Backend

**Windows (PowerShell):**
```powershell
git clone https://github.com/LaxmiGunaShekar/policy-threat-analyzer.git
cd policy-threat-analyzer\backend

python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

Copy-Item .env.example .env
# Edit backend\.env and paste your real GEMINI_API_KEY
```

**macOS / Linux:**
```bash
git clone https://github.com/LaxmiGunaShekar/policy-threat-analyzer.git
cd policy-threat-analyzer/backend

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Edit backend/.env and paste your real GEMINI_API_KEY
```

### 2. Start the FastAPI Server

```powershell
# From backend/ (with venv active)
uvicorn app.main:app --reload
```

Or run directly from the repo root:
```powershell
.\backend\venv\Scripts\uvicorn.exe app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

Verify the server is running:
- Health check: `http://localhost:8000/health`
- Interactive Swagger docs: `http://localhost:8000/docs`

### 3. Load the Chrome Extension

1. Open Chrome and go to `chrome://extensions`
2. Enable **Developer mode** (top-right toggle)
3. Click **Load unpacked** and select the `extension/` folder
4. Pin **Policy Safeguard** from the Extensions menu
5. Click the icon and verify the header shows **Online**
6. Open any Privacy Policy / Terms page and click **Analyze Policy** — or use the popup's **Paste Text** tab to scan any copied text!

---

## API Reference

| Method | Endpoint | Description |
| :---: | :--- | :--- |
| `GET` | `/health` | Returns server status, version (`3.0.0`), and active default Gemini model. |
| `GET` | `/contexts` | Lists all 8 supported app context profiles (`key`, `label`, `description`). |
| `POST` | `/analyze` | Fast rule-based, negation-filtered, context-aware scan. Does **not** call Gemini. |
| `POST` | `/ai-summary` | Hybrid neuro-symbolic summary combining rule findings + full text via Gemini. |
| `POST` | `/ask` | Answers a user's question strictly grounded in the provided policy text. |

### Example: `POST /analyze`

```json
{
  "text": "To process your loan, we access your contact list and authorize automatic debit.",
  "url": "https://example-loan.app/privacy",
  "context_override": null
}
```

### Example Response (abbreviated)

```json
{
  "total_matches": 2,
  "overall_risk_score": 50,
  "risk_level": "caution",
  "severity_counts": { "red": 2, "yellow": 0, "green": 0 },
  "app_context": "lending_finance",
  "context_label": "Lending & Finance",
  "negated_clauses_skipped": 0,
  "word_count": 13,
  "compliance_checks": [
    { "check_id": "NO_SELL", "title": "No Data Selling Pledge", "present": false }
  ],
  "matches": [
    {
      "rule_id": "CONTACT_001",
      "category": "Contact List Access",
      "severity": "red",
      "context_note": "High-severity red flag for Lending & Finance services."
    }
  ]
}
```

### Example: `POST /ai-summary` Response

```json
{
  "summary": "By using this lending service, you allow access to your contacts and automatic bank debits...",
  "source": "gemini",
  "verdict": "dangerous",
  "top_red_flags": ["Contact list scraping", "Automatic debit authorization"],
  "missing_protections": ["No data deletion instructions"],
  "good_signs": [],
  "model": "gemini-3.5-flash-lite",
  "error": null
}
```

---

## Configuration & Multi-Model AI Fallback

Edit `backend/.env`:

```env
GEMINI_API_KEY=your_gemini_api_key_here
# Optional: override the primary model
GEMINI_MODEL=gemini-3.5-flash-lite
```

- `backend/app/engine/ai_service.py` resolves `backend/.env` relative to itself—so it always loads even if you start `uvicorn` from outside `backend/`.
- If a model hits free-tier daily quota (`429`), isn't available (`404`), or is overloaded (`503`), requests automatically fail over through:
  1. `GEMINI_MODEL` (default `gemini-3.5-flash-lite`)
  2. `gemini-3.1-flash-lite`
  3. `gemini-3.6-flash`
  4. `gemini-3.5-flash`
  5. `gemini-3.7-flash`
- If every model fails or the API key isn't set, `/ai-summary` honestly returns `source: "unavailable"` with a clear error message instead of falsely reporting "safe."

---

## Testing & Quality Checks

From `backend/`:

```powershell
# Run full unit, integration & API test suite (74 tests)
.\venv\Scripts\python.exe -m pytest -v

# Run labeled evaluation benchmark
.\venv\Scripts\python.exe evaluate.py
```

Latest verified results:
- **Pytest:** `74 passed in 0.62s`
- **Benchmark:** `12/12 passed` (`Accuracy: 100.0%`, `Precision: 100.0%`, `Recall: 100.0%`, `F1: 100.0%`)

---

## Security & Privacy Design

- **Zero secrets in Git:** `backend/.env` is strictly excluded via `.gitignore`; only `backend/.env.example` is tracked.
- **XSS-safe rendering:** All extracted policy excerpts and matched clauses are HTML-escaped before highlighting inside the Shadow DOM.
- **Deterministic local-first core:** Rule scanning runs completely on your local FastAPI backend without sending data to any external LLM unless you explicitly click **AI Lawyer** or ask a question in **Ask**.
- **Minimal extension surface:** Unused `scripting` permission removed; CSS is fully encapsulated inside Shadow DOM with no external font CDN requests.
- **Local scan history:** Previous scan scores and diffs remain strictly in `chrome.storage.local` on your device.

---

## Roadmap

- [ ] Side-by-side **Policy Version Diff** highlighting exact added/removed clauses
- [ ] **PDF / HTML** printable report export alongside Markdown
- [ ] Expanded real-world evaluation corpus (50+ annotated privacy policies across Play Store & web)
- [ ] Optional cloud backend deployment guide (Render / Railway / Cloud Run) + scoped `host_permissions`
- [ ] Multilingual policy analysis (Hindi & regional languages)
- [ ] Chrome Web Store packaging (`CHROMEWEBSTORE.md` & hosted privacy policy)

---

<div align="center">

Built by **[LaxmiGunaShekar](https://github.com/LaxmiGunaShekar)** · **Policy Safeguard v3.1**

</div>
