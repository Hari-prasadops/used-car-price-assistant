# 🚗 Used Car Price Insight Assistant (AI-27)

## 1. Live App Link
* **Streamlit Community Cloud:** [Add your live .streamlit.app link here after deployment]

## 2. Problem & Dataset Source
Used-car buyers often struggle to judge whether a seller's asking price is fair for a given model, age, and mileage. This assistant combines deterministic statistical filtering in **Pandas** with contextual buyer guidance from the **Groq API**.
* **Dataset:** `data/used_cars.csv` (167 synthetic listings covering popular Indian passenger vehicles across Petrol, Diesel, CNG, and EV powertrains, plus edge-case rows for rare models and `0 km` odometer readings).
* **Columns:** `car_id`, `brand`, `model`, `year`, `km_driven`, `fuel`, `owners`, `price_lakhs`.

## 3. AI Workflow & Prompts
1. **CSV Validation & Filtering (Pandas):** Validates required schema, filters comparable listings (`same model`, `±2 years`, `±20,000 km`), and computes the comparable median price.
2. **Rule-Based Verdict Engine (Pandas):** If fewer than 3 comparables exist, assigns `"Not enough data"`. Otherwise, assigns `"High"` (`> +10%` above median), `"Low"` (`< -10%` below median), or `"Fair"` (within `±10%`).
3. **AI Guidance Generation (Groq):** Sends only the selected car's metrics and pre-computed verdict (never the full CSV) to generate a plain-English explanation, a fuel/age-specific inspection checklist, and 3 data-backed negotiation points.
* **Prompt Files:** Stored in `prompts/system_prompt.txt` (with inline user prompt construction in `app.py`).

## 4. Model Name Used
* `openai/gpt-oss-120b` via Groq Cloud API (`temperature=0.3`, JSON object response mode).

## 5. Test Results (Pass / Fail)
All 10 functional and edge-case tests passed. Full details are recorded in [`test-log.md`](test-log.md):
* **Normal Fair / High / Low cases (T02–T04):** Pass
* **Rare model `< 3` comparables (`CAR166`, Volvo XC90) (T05):** Pass — returned `Not enough data`
* **Zero-kilometre listing (`CAR167`, 2025 Swift `0 km`) (T06):** Pass
* **Empty CSV & missing-column error handling (T09–T10):** Pass

## 6. Prompt Improvement & Re-Test
* **Change:** Updated `prompts/system_prompt.txt` to explicitly check for `km_driven == 0` (odometer/demo-car verification) and `owners > 1` (multi-owner resale depreciation).
* **Re-Test Outcome:** Re-running `CAR167` (`0 km`) produced more actionable buyer warnings regarding unregistered showroom demo status and odometer verification.

## 7. Responsible AI Checks
* **Estimate Disclaimer:** UI and system prompt explicitly state that verdicts are statistical estimates from comparable listings, not certified physical valuations.
* **No Condition Hallucination:** The model is instructed never to claim mechanical, accident, or physical condition since tabular listing data does not contain inspection history.
* **Privacy & Secret Hygiene:** Contains only synthetic vehicle data (no PII). API keys are loaded via environment variables / Streamlit Secrets and excluded from version control via `.gitignore`.
