import os
import logging
from openai import OpenAI

logger = logging.getLogger(__name__)


def _client() -> OpenAI:
    return OpenAI(api_key=os.environ["OPENAI_API_KEY"])


def build_spoken_insight(meal: dict, glucose: int, trend: str, trend_arrow: str) -> str:
    """
    Generate a warm, conversational coaching message from Loona
    based on the meal analysis and current glucose state.
    """
    foods    = ", ".join(meal.get("foods", ["your meal"]))
    carbs    = meal.get("carbs_g", "?")
    protein  = meal.get("protein_g", "?")
    fat      = meal.get("fat_g", "?")
    calories = meal.get("calories", "?")
    glycemic = meal.get("glycemic_impact", "moderate")
    insulin  = meal.get("insulin_units_suggestion", "check with your care team")

    prompt = (
        "You are Loona, a friendly and caring diabetes companion robot. "
        "You are speaking directly to a person with Type 1 diabetes.\n\n"
        f"Current glucose: {glucose} mg/dL {trend_arrow} ({trend} trend)\n"
        f"Meal identified: {foods}\n"
        f"Macros: {carbs}g carbs | {protein}g protein | {fat}g fat | {calories} kcal\n"
        f"Glycemic impact: {glycemic}\n"
        f"Suggested insulin: {insulin}\n\n"
        "Give a warm, spoken 3-4 sentence response that:\n"
        "1. Mentions the meal and its key macros naturally in conversation\n"
        "2. Explains how this meal interacts with their current glucose and trend\n"
        "3. Gives one specific, helpful action tip (e.g. walk after eating, bolus timing, portion advice)\n"
        "Tone: supportive, clear, friendly — suitable for both kids and adults. "
        "NO bullet points. Speak naturally as if talking to them face-to-face."
    )

    response = _client().chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=220,
        temperature=0.7,
    )
    return response.choices[0].message.content.strip()


def build_daily_insight(history: list) -> str:
    """
    Generate a daily glucose summary spoken by Loona.
    history: list of dicts with keys 'value', 'trend', 'time'
    """
    if not history:
        return (
            "I don't have enough readings yet to give you a daily summary. "
            "Check back after I've been monitoring you for a while!"
        )

    values       = [r["value"] for r in history]
    avg          = sum(values) / len(values)
    time_in_range = sum(1 for v in values if 70 <= v <= 180) / len(values) * 100
    n_high       = sum(1 for v in values if v > 180)
    n_low        = sum(1 for v in values if v < 70)
    n_readings   = len(values)

    prompt = (
        "You are Loona, a warm and encouraging diabetes companion robot. "
        "Give a spoken daily glucose summary.\n\n"
        f"Today's data ({n_readings} readings):\n"
        f"- Average glucose: {avg:.0f} mg/dL\n"
        f"- Time in range (70-180): {time_in_range:.0f}%\n"
        f"- High readings (>180): {n_high}\n"
        f"- Low readings (<70): {n_low}\n\n"
        "Give a 3-5 sentence spoken summary that:\n"
        "1. Celebrates what went well\n"
        "2. Notes any patterns or concerns gently\n"
        "3. Ends with one practical tip for tomorrow\n"
        "Tone: warm, encouraging, non-judgmental. Suitable for kids and adults. No bullet points."
    )

    response = _client().chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=220,
        temperature=0.7,
    )
    return response.choices[0].message.content.strip()
