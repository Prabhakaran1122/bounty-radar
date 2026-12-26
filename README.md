# Autonomous Bounty Radar ($0 Stack, Zero Affiliate Marketing)

An automated Python pipeline that scouts live open-source bounties, scores them by reward and competition, verifies quality, and packages them into:
- **Sellable Full Pack:** CSV, JSON, and Markdown report (`output/full_bounty_pack_YYYY-MM-DD.*`)
- **Free Traffic Teaser:** Top 5 leads ready for Substack / sharing (`output/free_teaser_YYYY-MM-DD.md`)
- **Free Landing Page:** Static HTML ready for GitHub Pages (`output/index.html`)

Zero paid dependencies (Python standard library only).

## Run Locally Right Now
```bash
python src/main.py
```

## Make It 100% Autonomous ($0/month)
1. Create a free repository on **GitHub** and push this folder.
2. Open **Settings → Actions → General → Workflow permissions** and enable **Read and write permissions**.
3. (Optional) Add free API keys under **Settings → Secrets and variables → Actions → Secrets**:
   - `GEMINI_API_KEY` (Google AI Studio free tier)
   - `GROQ_API_KEY` (Groq free tier)
   - `OPENROUTER_API_KEY` (OpenRouter free `:free` models)
4. Add your free **Gumroad** or **Lemon Squeezy** product URL under **Actions → Variables** as `PRODUCT_URL` and `PRODUCT_PRICE` (e.g., `$9`).
5. Enable **GitHub Pages** pointing to `/output` (or copy `output/index.html` into a `docs/` folder) for a free live storefront page.

The workflow in `.github/workflows/run_radar.yml` runs automatically **every Monday at 09:00 UTC** (or anytime manually via **Actions → Run workflow**).

## Reinvestment Rule
- Start at **$0 out-of-pocket**.
- First sales go **70% kept profit / 30% reinvested** into higher API rate limits only after real revenue arrives.
