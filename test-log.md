# Test Log — Used Car Price Insight Assistant (AI-27)

## 1. Functional & Edge Case Testing (10 Cases)

| Test ID | Input / Scenario | Expected Outcome | Actual Outcome | Status |
| :--- | :--- | :--- | :--- | :--- |
| T01 | Upload `data/used_cars.csv` (167 rows) | Dataset loads and previews first 20 rows | Loaded 167 rows cleanly with column validation | Pass |
| T02 | Select `CAR001` (Normal Fair listing within ±10% median) | Verdict shows `Fair`, table & scatter plot render, AI explains verdict | Displayed `Fair` verdict, Plotly chart, and 3 negotiation points | Pass |
| T03 | Select a listing > 10% above comparable median | Verdict shows `High` with percentage difference | Displayed `High` warning badge and data-backed negotiation points | Pass |
| T04 | Select a listing < 10% below comparable median | Verdict shows `Low` with percentage difference | Displayed `Low` badge and buyer verification checklist | Pass |
| T05 | Edge Case: `CAR166` (2022 Volvo XC90 — rare model) | `< 3` comparables found; verdict must say `Not enough data` | Showed `Not enough data (<3 comparables)` without hallucinating price | Pass |
| T06 | Edge Case: `CAR167` (2025 Maruti Swift, `0 km` driven) | Evaluates comparables normally; AI flags 0 km inspection | Computed verdict and generated checklist/negotiation points | Pass |
| T07 | Diesel vehicle selection (e.g., Innova Crysta / Creta Diesel) | Pre-purchase checklist includes diesel-specific checks (DPF, injectors, turbo) | Checklist tailored specifically to Diesel powertrain and vehicle age | Pass |
| T08 | EV selection (Tata Nexon EV) | Pre-purchase checklist includes battery health (SoH) and charging checks | Checklist tailored to EV battery degradation and charger verification | Pass |
| T09 | Upload an empty CSV file | App stops gracefully and displays clear empty-file error | Displayed `"The uploaded CSV file is empty."` | Pass |
| T10 | Upload a CSV missing the `price_lakhs` column | App stops gracefully and lists missing required column | Displayed `"Missing required columns: price_lakhs"` | Pass |

---

## 2. Prompt Iteration & Re-Test

* **Initial Prompt Behavior:** On `CAR167` (`0 km` driven) and multi-owner vehicles (`owners >= 2`), the initial `system_prompt.txt` produced general inspection items and did not explicitly call out odometer verification or multi-owner resale impact.
* **Prompt Change Made:** Added an explicit rule to `prompts/system_prompt.txt` instructing the model: *"If km_driven is 0, explicitly warn the buyer to verify odometer tampering or unregistered demo-car status; if owners > 1, highlight ownership transfer depreciation in negotiation."*
* **Re-Test Result (`CAR167`):** **Improved.** Re-testing `CAR167` produced a targeted checklist item warning to verify whether the 0 km reading is an unregistered showroom demo unit or an odometer reset, making the advice noticeably more practical for a buyer.
