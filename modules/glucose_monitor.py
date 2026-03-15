import threading
import time
import logging
from pydexcom import Dexcom

logger = logging.getLogger(__name__)

class GlucoseMonitor:
    def __init__(self, dexcom_client, voice_client):
        self.dexcom = dexcom_client
        self.voice = voice_client
        self._history = []
        self._latest = None
        self._alert_cooldown = 0
        self.worker = threading.Thread(target=self._monitor_loop, daemon=True)

    def start(self):
        self.worker.start()
        
    def get_latest(self):
        return self._latest
        
    def get_history_list(self):
        return self._history
        
    def _monitor_loop(self):
        while True:
            try:
                bg = self.dexcom.get_current_glucose_reading()
                if bg:
                    reading = {
                        "value": bg.value,
                        "trend": bg.trend_description,
                        "trend_arrow": bg.trend_arrow,
                        "time": bg.datetime
                    }
                    self._latest = reading
                    self._history.append(reading)
                    
                    if self._alert_cooldown <= 0:
                        if bg.value < 70:
                            self.voice.speak(f"Alert! Blood sugar is critically low at {bg.value}. Please consume carbs.")
                            self.voice.trigger_loona_action("do a sad look")
                            self._alert_cooldown = 15
                        elif bg.value > 180:
                            self.voice.speak(f"Alert! Blood sugar is high at {bg.value}. Consider insulin correction.")
                            self.voice.trigger_loona_action("spin around")
                            self._alert_cooldown = 15
                    else:
                        self._alert_cooldown -= 5  # Decrease cooldown by 5 minutes
            except Exception as e:
                logger.error(f"Dexcom error: {e}")
            time.sleep(300) # Sleep for 5 minutes
