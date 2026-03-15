import pyttsx3
import threading
import queue
import time
import logging

logger = logging.getLogger(__name__)

class AudioCompanion:
    """
    Handles Text-to-Speech without blocking the main Streamlit thread.
    Since Loona's internal API is closed, this acts as the "Voice" of the companion,
    speaking aloud from the PC/Raspberry Pi. 
    It can also speak Loona's wake word ("Hello Loona, do a happy dance") 
    to physically trigger the robot in the real world.
    """
    def __init__(self):
        self.q = queue.Queue()
        self.worker = threading.Thread(target=self._tts_worker, daemon=True)
        self.worker.start()

    def _tts_worker(self):
        engine = pyttsx3.init()
        # Optional: Adjust voice rate and properties to sound less robotic
        rate = engine.getProperty('rate')
        engine.setProperty('rate', rate - 20)
        
        # Try to find a good voice (Zira/Hazel on Windows, Samantha on Mac)
        voices = engine.getProperty('voices')
        for v in voices:
            if "Zira" in v.name or "Samantha" in v.name or "female" in v.name.lower():
                engine.setProperty('voice', v.id)
                break

        while True:
            text = self.q.get()
            if text is None:
                break
            try:
                engine.say(text)
                engine.runAndWait()
            except Exception as e:
                logger.error(f"TTS Error: {e}")
            self.q.task_done()

    def speak(self, text: str):
        """Queue text to be spoken asynchronously."""
        self.q.put(text)
        
    def trigger_loona_action(self, action_phrase: str):
        """
        Triggers the physical Loona robot by acting as a human speaking its wake word out loud.
        Example action_phrase: 'do a happy dance', 'go to sleep', 'spin around'
        """
        self.speak(f"Hello Loona. {action_phrase}")
        # Pause to let Loona process the wake word and action
        time.sleep(1)

# Singleton instance for the app
voice = AudioCompanion()
