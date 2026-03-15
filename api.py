import os
import logging
from fastapi import FastAPI, File, UploadFile, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
from pydexcom import Dexcom

from modules.meal_scan import analyze_meal
from modules.coach import build_spoken_insight

load_dotenv()
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Loona Companion API")

# Reusable Dexcom Client
def get_dexcom_client():
    try:
        return Dexcom(
            username=os.environ["DEXCOM_USERNAME"],
            password=os.environ["DEXCOM_PASSWORD"]
        )
    except Exception as e:
        logging.error(f"Dexcom auth error: {e}")
        return None

@app.get("/")
def home():
    return {"status": "Loona Companion API is running"}

@app.get("/glucose")
def get_glucose():
    dexcom = get_dexcom_client()
    if not dexcom:
        raise HTTPException(status_code=500, detail="Dexcom authentication failed")
    
    bg = dexcom.get_current_glucose_reading()
    if bg:
        return {
            "value": bg.value,
            "trend": bg.trend_description,
            "trend_arrow": bg.trend_arrow,
            "time": bg.datetime
        }
    return {"status": "No recent reading"}

@app.post("/analyze_meal")
async def api_analyze_meal(file: UploadFile = File(...), glucose: int = 120, trend: str = "steady"):
    try:
        # Save temp image
        temp_path = f"data/{file.filename}"
        os.makedirs("data", exist_ok=True)
        with open(temp_path, "wb") as f:
            f.write(await file.read())

        # Analyze using OpenAI
        meal_data = analyze_meal(temp_path, glucose, trend)
        
        # Build insight text for Text-To-Speech
        spoken_message = build_spoken_insight(meal_data, glucose, trend, "→")
        
        # Clean up
        os.remove(temp_path)

        return {
            "meal_data": meal_data,
            "spoken_message": spoken_message
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
