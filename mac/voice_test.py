"""The voice must speak, also after it was interrupted again and again."""
import sys
import time

from accessible_output2.outputs.auto import Auto

it = Auto()
if not it.voice:
    sys.exit("AVFoundation is missing")


def wait(speaking: bool, seconds: float) -> float | None:
    begun = time.monotonic()
    while time.monotonic() - begun < seconds:
        if bool(it.voice.isSpeaking()) == speaking:
            return round(time.monotonic() - begun, 2)
        time.sleep(0.01)
    return None


began = []
for gap in 1, 0.5, 0.2, 0.05, 0.05, 0:
    it.speak("One two three four five six seven eight nine ten.")
    began.append(wait(True, 5))
    time.sleep(gap)
alone = wait(False, 20)
it.speak("One two three four five.")
it.speak("Six seven eight nine ten.", interrupt=False)
began.append(wait(True, 5))
both = wait(False, 20)
it.speak("One two three four five six seven eight nine ten.")
began.append(wait(True, 5))
it.silence()
quiet = not it.voice.isSpeaking()
print(f"began after {began}, lasted {alone}, in two parts {both}, "
      f"stopped {quiet}, name {it.name}")
if None in began or not alone or not both or min(alone, both) < 1.5 \
        or not quiet:
    sys.exit("The voice failed")
