# FrostBite Creamery

A full-stack quick-commerce ice cream storefront built with a **TypeScript + HTML/CSS** frontend, **Python FastAPI + Uvicorn** backend, and **SQLite** database (with WAL concurrency, RAG-powered Frosty AI recommendations, and Google OAuth 2.0).

---

## Key Features

- **Quick-Commerce Cold-Chain Delivery & Dynamic Pincode ETA**
  - Zone-based delivery estimation from the Andheri East Cold-Chain Hub (`400093`):
    - **12–16 mins** (Andheri Hub Express: `400053`, `400057`–`400060`, `400069`, `400093`, `400099`)
    - **18–24 mins** (Mumbai Express: `400049`–`400079`, `400090`–`400104`)
    - **25–35 mins** (Mumbai City Cold-Chain: `400001`–`400048`)
    - **40–55 mins** (Extended Cold-Chain for other 6-digit pincodes)
  - Saved per-user delivery address, area, pincode, and mobile number in SQLite.
  - Free express delivery progress bar in the cart drawer (free above ₹499, ₹39 below).

- **Frosty AI Scoop Concierge (`backend/ai_engine.py`)**
  - Multi-turn interactive chat widget grounded in `database/rag_documents.jsonl` and live SQLite inventory.
  - Chunked parallel scoring (`ThreadPoolExecutor`) with BM25 + prefix/typo matching, price bounds (`under ₹400`), and allergen exclusions (`nut-free`, `peanut allergy`, `no dairy`, `eggless`, `soy-free`, `wheat-free`).
  - Supports casual greetings, step-by-step store guides, clickable follow-up chips, and strict website-only guardrails.

- **Payment Desk & Checkout Guardrails**
  - Supports **UPI** (strict VPA regex), **Credit/Debit Card** (Luhn mod-10 check, non-expired `MM/YY` validation, 3–4 digit CVV, auto-formatting), and **Cash / UPI on Delivery (COD)** with explicit confirmation.
  - Inline field-level error feedback (`aria-invalid`), double-submit locking, atomic SQLite stock decrement on order placement, and an itemized Order Confirmed Receipt.
  - **2-minute Order Cancellation** (`POST /api/orders/{order_id}/cancel`) with atomic stock restoration.

- **Delivery Partner OTP Verification (`/delivery.html`)**
  - Generates a 4-digit Delivery OTP per order and dispatches SMS via Twilio (when configured) or an in-app SMS preview notification.
  - Dedicated mobile-first `/delivery.html` verification portal (`POST /api/delivery/verify-otp`) for riders to verify the customer's mobile number and 4-digit OTP before marking orders delivered.

- **Accounts, Frosty Avatar Aliases & Google OAuth 2.0**
  - Sign in with **Google OAuth 2.0** (`/api/auth/google`) or **Email / Username + Password** (`scrypt` salted hashing + `HttpOnly` sessions).
  - Selectable 6-pose **Frosty Polar Bear** profile alias (`wave`, `peek`, `celebrate`, `oops`, `thinking`, `sleepy`) stored in SQLite.

---

## Project Structure

```text
My Ecomm/
├── api/
│   └── index.py              # Vercel serverless FastAPI entrypoint
├── backend/
│   ├── ai_engine.py          # Chunked RAG + BM25 Frosty AI recommendation engine
│   ├── app.py                # FastAPI routes, static serving, OAuth, concurrency
│   ├── catalog.py            # Catalog search, scoring, filtering, sorting
│   ├── orders.py             # Pincode ETA & minute-by-minute order tracking
│   ├── store.py              # SQLite WAL store, auth, carts, orders, OTP, guardrails
│   ├── requirements.txt      # Python dependencies
│   └── tests/
│       └── test_backend.py   # 24 unit, API, AI, and concurrency stress tests
├── database/
│   ├── frostbite_demo.db     # SQLite database (72 products, variants, users, orders)
│   ├── products.json         # Catalog JSON dataset
│   ├── rag_documents.jsonl   # Store knowledge & allergen documents for Frosty AI
│   ├── search_tests.json     # Search relevance test fixtures
│   ├── schema.sql            # Catalog schema
│   ├── store-schema.sql      # Users, sessions, carts, orders schema
│   └── seed_demo.py          # Deterministic catalog seeder
├── frontend/
│   ├── assets/               # Product photos, brand cards, logo, Frosty mascot & avatars
│   ├── dist/style.js         # Compiled TypeScript bundle
│   ├── src/style.ts          # TypeScript storefront, cart, Payment Desk, AI chat & OTP UI
│   ├── index.html            # Main storefront
│   ├── login.html            # Dedicated Google + Email/Username sign-in page
│   ├── orders.html           # Shopping history, Buy Again, & live order tracking
│   ├── search.html           # Search results & product detail page
│   ├── delivery.html         # Delivery Partner OTP verification portal
│   ├── style.css             # Responsive desktop & mobile styles
│   ├── package.json          # TypeScript build scripts
│   └── tsconfig.json         # TypeScript compiler configuration
├── .env.example              # Environment variable template
├── Dockerfile                # Production container image
├── Procfile                  # Process command for PaaS hosts
├── render.yaml               # Render deployment blueprint
├── requirements.txt          # Root Python requirements pointer
└── vercel.json               # Vercel deployment configuration
```

---

## Local Development

### 1. Environment Variables
Copy `.env.example` to `.env` and fill in your credentials as needed:
```env
GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-client-secret
# Optional Twilio SMS credentials for live Delivery OTP SMS:
# TWILIO_ACCOUNT_SID=
# TWILIO_AUTH_TOKEN=
# TWILIO_FROM_NUMBER=
```

### 2. Install & Build Frontend (TypeScript)
```powershell
cd frontend
npm install
npm run build
cd ..
```

### 3. Install Backend Dependencies & Run
```powershell
pip install -r requirements.txt
python -m backend.app
```
Open `http://127.0.0.1:3000` (and `http://127.0.0.1:3000/delivery.html` for Rider OTP verification).

---

## Running Tests
```powershell
# Frontend TypeScript check
cd frontend
npm run typecheck
cd ..

# Backend unit, API, AI, and 24-request concurrency stress tests
python -m unittest discover -s backend/tests -v
```

---

## Deployment

### Vercel
1. Push this repository to GitHub.
2. Import the repository in [Vercel](https://vercel.com/new) (uses `vercel.json` + `api/index.py`).
3. Add `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and `ENV=production` in Vercel Project Environment Variables.
4. Add `https://<your-vercel-domain>/api/auth/google/callback` to **Authorized redirect URIs** in Google Cloud Console.

### Render / Docker
- **Render:** Connect the GitHub repo and deploy using `render.yaml`.
- **Docker:**
  ```bash
  docker build -t frostbite-creamery .
  docker run -p 8000:8000 -e ENV=production frostbite-creamery
  ```
