import os
import json
import pandas as pd
import streamlit as st
import plotly.express as px
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Used Car Price Insight Assistant", page_icon="🚗", layout="wide")

REQUIRED_COLUMNS = {"car_id", "brand", "model", "year", "km_driven", "fuel", "owners", "price_lakhs"}
MODEL_NAME = "openai/gpt-oss-120b"


def get_groq_client():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        try:
            api_key = st.secrets["GROQ_API_KEY"]
        except Exception:
            api_key = None

    if not api_key:
        return None
    return Groq(api_key=api_key)


def load_system_prompt():
    with open("prompts/system_prompt.txt", "r", encoding="utf-8") as f:
        return f.read().strip()


def find_comparables_and_verdict(df: pd.DataFrame, target_row: pd.Series):
    mask = (
        (df["car_id"] != target_row["car_id"])
        & (df["model"].str.lower() == str(target_row["model"]).lower())
        & (df["year"].between(target_row["year"] - 2, target_row["year"] + 2))
        & (df["km_driven"].between(target_row["km_driven"] - 20000, target_row["km_driven"] + 20000))
    )
    comps = df[mask].copy()
    count = len(comps)

    if count < 3:
        return comps, None, "Not enough data", None

    median_price = float(comps["price_lakhs"].median())
    asking_price = float(target_row["price_lakhs"])
    pct_diff = ((asking_price - median_price) / median_price) * 100

    if asking_price > median_price * 1.10:
        verdict = "High"
    elif asking_price < median_price * 0.90:
        verdict = "Low"
    else:
        verdict = "Fair"

    return comps, round(median_price, 2), verdict, round(pct_diff, 1)


def generate_ai_insights(client, target_row: pd.Series, comps_count: int, median_price, verdict: str, pct_diff):
    car_summary = {
        "brand": target_row["brand"],
        "model": target_row["model"],
        "year": int(target_row["year"]),
        "km_driven": int(target_row["km_driven"]),
        "fuel": target_row["fuel"],
        "owners": int(target_row["owners"]),
        "asking_price_lakhs": float(target_row["price_lakhs"]),
        "comparable_cars_found": comps_count,
        "comparable_median_price_lakhs": median_price,
        "percentage_difference_from_median": pct_diff,
        "rule_based_verdict": verdict,
    }

    user_prompt = (
        f"Analyze this used car listing and provide buyer guidance:\n"
        f"{json.dumps(car_summary, indent=2)}\n"
        f"Note: If rule_based_verdict is 'Not enough data', explain clearly that fewer than 3 similar listings "
        f"were found so no price fairness rating can be assigned, then still provide the fuel/age inspection "
        f"checklist and cautious negotiation tips."
    )

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": load_system_prompt()},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.3,
        response_format={"type": "json_object"},
    )
    raw_content = response.choices[0].message.content
    return json.loads(raw_content)


st.title("🚗 Used Car Price Insight Assistant")
st.caption(
    "⚠️ **Responsible AI Notice:** Price verdicts are statistical estimates derived from comparable dataset listings, "
    "not official appraisals. Listing data does not reflect actual mechanical, accident, or physical condition."
)

uploaded_file = st.file_uploader("Upload Used Cars CSV (optional - default dataset pre-loaded)", type=["csv"])

try:
    if uploaded_file is not None:
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_csv("data/used_cars.csv")
        st.caption("Loaded default dataset: `data/used_cars.csv` (167 rows). Upload another CSV above to override.")
except Exception as e:
    st.error(f"failed to read CSV file: {e}")
    st.stop()

if df.empty:
    st.error("The uploaded CSV file is empty.")
    st.stop()

missing_cols = REQUIRED_COLUMNS - set(df.columns)
if missing_cols:
    st.error(f"Missing required columns: {', '.join(sorted(missing_cols))}")
    st.stop()

with st.expander("Preview Uploaded Dataset", expanded=False):
    st.dataframe(df.head(20), use_container_width=True)
    st.caption(f"Total rows loaded: {len(df)}")

df["display_label"] = (
    df["car_id"].astype(str) + " | " + df["year"].astype(str) + " " + df["brand"] + " " + df["model"]
    + " (" + df["fuel"] + ", " + df["km_driven"].astype(str) + " km) - ₹" + df["price_lakhs"].astype(str) + "L"
)

selected_label = st.selectbox("Select a car to evaluate:", df["display_label"].tolist())
target_row = df[df["display_label"] == selected_label].iloc[0]

comps, median_price, verdict, pct_diff = find_comparables_and_verdict(df, target_row)

st.subheader("1. Price Verdict")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Asking Price", f"₹{target_row['price_lakhs']} Lakhs")
col2.metric("Comparable Median", f"₹{median_price} Lakhs" if median_price else "N/A")
col3.metric("Comparables Found", len(comps))

if verdict == "Fair":
    col4.success(f"Verdict: {verdict} ({pct_diff:+}%)")
elif verdict == "Low":
    col4.info(f"Verdict: {verdict} ({pct_diff:+}%)")
elif verdict == "High":
    col4.warning(f"Verdict: {verdict} ({pct_diff:+}%)")
else:
    col4.error("Verdict: Not enough data (<3 comparables)")

st.subheader("2. Comparable Market Analysis")
if len(comps) > 0:
    left_col, right_col = st.columns([1.1, 1])
    with left_col:
        st.markdown("**Matching Comparables (Same model, ±2 yrs, ±20,000 km)**")
        st.dataframe(
            comps[["car_id", "year", "km_driven", "fuel", "owners", "price_lakhs"]],
            use_container_width=True,
        )
    with right_col:
        plot_df = comps[["car_id", "km_driven", "price_lakhs", "year"]].copy()
        plot_df["Type"] = "Comparable Listing"
        target_plot = pd.DataFrame([{
            "car_id": target_row["car_id"],
            "km_driven": target_row["km_driven"],
            "price_lakhs": target_row["price_lakhs"],
            "year": target_row["year"],
            "Type": "Selected Car"
        }])
        chart_df = pd.concat([plot_df, target_plot], ignore_index=True)

        fig = px.scatter(
            chart_df,
            x="km_driven",
            y="price_lakhs",
            color="Type",
            hover_data=["car_id", "year"],
            title="Price Position vs. Kilometres Driven",
            labels={"km_driven": "Kilometres Driven", "price_lakhs": "Price (Lakhs ₹)"},
            color_discrete_map={"Comparable Listing": "#636EFA", "Selected Car": "#EF553B"},
        )
        if median_price:
            fig.add_hline(y=median_price, line_dash="dash", line_color="green", annotation_text=f"Median: ₹{median_price}L")
        fig.update_traces(marker=dict(size=12))
        st.plotly_chart(fig, use_container_width=True)
else:
    st.warning("No comparable cars found within ±2 years and ±20,000 km.")

st.subheader("3. AI Buyer Insights & Negotiation Strategy")
client = get_groq_client()
if not client:
    st.error("GROQ_API_KEY not found. Set it in `.env` locally or Streamlit Secrets in deployment.")
    st.stop()

with st.spinner("Generating tailored buyer insights via Groq..."):
    try:
        insights = generate_ai_insights(client, target_row, len(comps), median_price, verdict, pct_diff)
        st.markdown(f"**Analyst Explanation:** {insights.get('verdict_explanation', '')}")

        c_left, c_right = st.columns(2)
        with c_left:
            st.markdown("#### 🔍 Pre-Purchase Inspection Checklist")
            for item in insights.get("inspection_checklist", []):
                st.markdown(f"- {item}")
        with c_right:
            st.markdown("#### 🤝 Data-Backed Negotiation Points")
            for pt in insights.get("negotiation_points", []):
                st.markdown(f"- {pt}")

    except json.JSONDecodeError:
        st.error("The AI returned an invalid format. Please click Rerun or try another selection.")
    except Exception as e:
        st.error(f"Groq API Error: {e}")
