import os
import logging
import streamlit as st
from dotenv import load_dotenv
from pydexcom import Dexcom

from modules.voice_companion import voice
from modules.glucose_monitor import GlucoseMonitor
from modules.meal_scan import capture_from_webcam, analyze_meal
from modules.coach import build_spoken_insight, build_daily_insight

load_dotenv()
logging.basicConfig(level=logging.INFO)

# ──────────────────────────────────────────────────────────────────────────────
# Singletons — @st.cache_resource ensures these are created exactly once
# ──────────────────────────────────────────────────────────────────────────────

@st.cache_resource
def init_monitor() -> GlucoseMonitor | None:
    try:
        dexcom_username = os.environ.get("DEXCOM_USERNAME")
        dexcom_password = os.environ.get("DEXCOM_PASSWORD")
        if not dexcom_username or not dexcom_password:
            return None
            
        dexcom = Dexcom(
            username=dexcom_username,
            password=dexcom_password,
        )
        # Pass the voice companion to speak out alerts
        monitor = GlucoseMonitor(dexcom, voice)
        monitor.start()
        return monitor
    except Exception as exc:
        logging.error("Dexcom init failed: %s", exc)
        return None

# ──────────────────────────────────────────────────────────────────────────────
# Page layout
# ──────────────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Loona Diabetes Companion",
    page_icon="🩸",
    layout="centered",
)
st.title("Loona Diabetes Companion")
st.markdown("*A companion app utilizing PC Audio to communicate with Loona.*")

monitor = init_monitor()

# ── Status row ────────────────────────────────────────────────────────────────
c1, c2 = st.columns(2)
with c1:
    st.success("🗣️ Companion Voice: Ready (PC Audio)")
with c2:
    if monitor:
        st.success("🩸 Dexcom: Live monitoring active")
    else:
        st.error("🩸 Dexcom: Check .env credentials")

st.divider()

# ── Live glucose panel ────────────────────────────────────────────────────────
st.subheader("Live Glucose readings")
if st.button("Refresh / Fetch Now"):
    latest = monitor.get_latest() if monitor else None
    if latest:
        bg_col, tr_col = st.columns(2)
        bg_col.metric("Blood Glucose", f"{latest['value']} mg/dL")
        tr_col.metric("Trend", f"{latest['trend']} {latest['trend_arrow']}")
        v = latest["value"]
        if v < 70:
            st.error("LOW — treat immediately")
            voice.speak("Warning, your blood sugar is low.")
        elif v > 180:
            st.warning("HIGH")
        else:
            st.success("In Range (70–180 mg/dL)")
    else:
        st.info("No readings yet — monitor is warming up (first reading in ~5 min).")

st.divider()

# ── Meal scanner ──────────────────────────────────────────────────────────────
st.subheader("Meal Scanner")
st.caption(
    "Use your PC webcam to scan your meal. "
    "The AI will identify the food, calculate macros, and suggest modifications based on your blood sugar."
)

if st.button("Scan Meal from Webcam"):
    latest      = monitor.get_latest() if monitor else None
    glucose     = latest["value"]       if latest else 120
    trend       = latest["trend"]       if latest else "steady"
    trend_arrow = latest["trend_arrow"] if latest else "→"

    with st.spinner("Capturing from webcam (Look into the camera!)..."):
        path = capture_from_webcam()

    if not path:
        st.error("Image capture failed. Check camera connection.")
    else:
        st.image(path, caption="Meal captured", use_column_width=True)

        with st.spinner("Analysing meal with GPT-4o Vision..."):
            try:
                meal = analyze_meal(path, glucose, trend)
            except Exception as exc:
                st.error(f"Analysis failed: {exc}")
                meal = None

        if meal:
            st.subheader("Meal Breakdown")
            mc1, mc2, mc3, mc4, mc5 = st.columns(5)
            mc1.metric("Carbs",    f"{meal.get('carbs_g', '?')}g")
            mc2.metric("Protein",  f"{meal.get('protein_g', '?')}g")
            mc3.metric("Fat",      f"{meal.get('fat_g', '?')}g")
            mc4.metric("Calories", str(meal.get("calories", "?")))
            mc5.metric("Fibre",    f"{meal.get('fiber_g', '?')}g")

            st.write(f"**Foods detected:** {', '.join(meal.get('foods', []))}")
            st.write(f"**Glycemic impact:** {meal.get('glycemic_impact', '—').capitalize()}")
            st.write(f"**Suggested insulin/action:** {meal.get('insulin_units_suggestion', '—')}")

            with st.spinner("Preparing your coaching message..."):
                message = build_spoken_insight(meal, glucose, trend, trend_arrow)

            st.info(f"**Companion says:** _{message}_")
            voice.speak(message)
            
            # Example of triggering Loona via voice wake word
            if "high" in message.lower() or glucose > 180:
                voice.trigger_loona_action("do a sad look")
            else:
                voice.trigger_loona_action("do a happy dance")

st.divider()

# ── Daily summary ─────────────────────────────────────────────────────────────
st.subheader("Daily Summary")
if st.button("Generate Daily Summary"):
    history = monitor.get_history_list() if monitor else []
    with st.spinner("Generating your daily summary..."):
        insight = build_daily_insight(history)
    st.info(f"**Companion says:** _{insight}_")
    voice.speak(insight)

st.divider()

# ── Voice test ────────────────────────────────────────────────────────────────
with st.expander("Test Voice & Loona Acoustic Triggers"):
    msg = st.text_input("Type a message to say aloud")
    if st.button("Speak") and msg:
        voice.speak(msg)
        st.success("Spoken!")
    if st.button("Trigger Loona 'Happy Dance' via Audio"):
        voice.trigger_loona_action("do a happy dance")
