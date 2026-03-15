import base64
import json
import logging
import os
import cv2
from pathlib import Path
from openai import OpenAI

logger = logging.getLogger(__name__)


def _openai_client() -> OpenAI:
    return OpenAI(api_key=os.environ["OPENAI_API_KEY"])


def capture_from_loona(loona_bridge, save_path: str = "data/meal.jpg") -> str | None:
    """Use Loona's on-board camera via ADB screencap."""
    return loona_bridge.capture_camera_frame(save_path)


def capture_from_webcam(save_path: str = "data/meal.jpg") -> str | None:
    """Fallback: capture from the PC's default webcam."""
    Path("data").mkdir(exist_ok=True)
    cap = cv2.VideoCapture(0)
    ret, frame = cap.read()
    cap.release()
    if ret:
        cv2.imwrite(save_path, frame)
        return save_path
    return None


def analyze_meal(image_path: str, glucose: int, trend: str) -> dict:
    """
    Send the meal image to GPT-4o Vision and return structured nutrition data
    plus a spoken recommendation tailored to the person's current glucose.
    """
    with open(image_path, "rb") as f:
        image_b64 = base64.b64encode(f.read()).decode("utf-8")

    suffix = Path(image_path).suffix.lower()
    mime_type = "image/png" if suffix == ".png" else "image/jpeg"

    prompt = (
        f"You are a certified diabetes nutrition assistant. Analyze this meal image carefully.\n"
        f"The person's current blood glucose is {glucose} mg/dL with a {trend} trend.\n\n"
        "Respond ONLY with a valid JSON object (no markdown, no explanation). "
        "Include exactly these keys:\n"
        '  "foods": list of identified food items (strings)\n'
        '  "carbs_g": estimated total carbohydrates (integer)\n'
        '  "protein_g": estimated total protein (integer)\n'
        '  "fat_g": estimated total fat (integer)\n'
        '  "fiber_g": estimated dietary fiber (integer)\n'
        '  "calories": estimated total calories (integer)\n'
        '  "glycemic_impact": "low", "moderate", or "high"\n'
        '  "insulin_units_suggestion": string like "3-4 units" based on a 1:15 insulin-to-carb ratio\n'
        '  "recommendation": 1-2 spoken sentences for this person given their current glucose level'
    )

    client = _openai_client()
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime_type};base64,{image_b64}"},
                    },
                ],
            }
        ],
        max_tokens=600,
    )

    raw = response.choices[0].message.content.strip()
    # Strip potential markdown code fences from the response
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw.strip())
