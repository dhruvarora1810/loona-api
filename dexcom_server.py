from fastapi import FastAPI, HTTPException
from pydexcom import Dexcom
from pydexcom import errors as dexcom_errors
from dotenv import load_dotenv
import os

load_dotenv()

app = FastAPI(title="Loona Dexcom Bridge")


def _connect() -> Dexcom:
    username = os.environ["DEXCOM_USERNAME"]
    password = os.environ["DEXCOM_PASSWORD"]
    region   = os.environ.get("DEXCOM_REGION", "us").lower()
    kwargs   = {"username": username, "password": password}
    if region in ("ous", "jp"):
        kwargs["region"] = region
    return Dexcom(**kwargs)


@app.get("/dexcom/latest-egv")
def latest_egv():
    try:
        reading = _connect().get_current_glucose_reading()
        if reading is None:
            raise HTTPException(status_code=503, detail="No reading available from Dexcom Share")
        return {
            "value":       reading.value,
            "mmol_l":      reading.mmol_l,
            "trend":       reading.trend_description,
            "trend_arrow": reading.trend_arrow,
            "timestamp":   str(reading.datetime),
        }
    except dexcom_errors.AccountError as exc:
        raise HTTPException(status_code=401, detail=f"Dexcom auth failed: {exc}")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/dexcom/history")
def glucose_history(minutes: int = 180):
    """Return up to `minutes` worth of glucose readings (max 1440 = 24 hrs)."""
    minutes = min(minutes, 1440)
    try:
        readings = _connect().get_glucose_readings(minutes=minutes)
        return [
            {
                "value":       r.value,
                "mmol_l":      r.mmol_l,
                "trend":       r.trend_description,
                "trend_arrow": r.trend_arrow,
                "timestamp":   str(r.datetime),
            }
            for r in readings
        ]
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
