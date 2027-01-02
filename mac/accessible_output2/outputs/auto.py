"""Speech for the games: the Mac's own voice, also while VoiceOver is on.

VoiceOver cannot read the window of a game, and takes words from other
programs only after the player allows it. With VoiceOver on, the voice and
the speed are those of VoiceOver.
"""
import subprocess

try:
    import AVFoundation
    from AppKit import NSWorkspace
except ImportError:                      # then the command "say" speaks
    AVFoundation = NSWorkspace = None


class Auto:
    def __init__(self) -> None:
        self.saying: subprocess.Popen | None = None
        self.voice = AVFoundation and self.new_voice()

    @staticmethod
    def new_voice():
        return AVFoundation.AVSpeechSynthesizer.alloc().init()

    def speak(self, text: str, interrupt: bool = True) -> None:
        if interrupt:
            self.silence()
        if not str(text).strip():
            return
        if self.voice:
            words = AVFoundation.AVSpeechUtterance \
                .speechUtteranceWithString_(str(text))
            words.setPrefersAssistiveTechnologySettings_(True)
            self.voice.speakUtterance_(words)    # after what it says now
        else:
            if self.saying:
                self.saying.wait()
            self.saying = subprocess.Popen(
                ["say"], stdin=subprocess.PIPE, text=True)
            self.saying.stdin.write(str(text))
            self.saying.stdin.close()

    output = speak

    def silence(self) -> None:
        if self.voice:
            self.voice.stopSpeakingAtBoundary_(
                AVFoundation.AVSpeechBoundaryImmediate)
            # After a stop the old one can stay silent for good.
            self.voice = self.new_voice()
        elif self.saying:
            self.saying.kill()
            self.saying.wait()
            self.saying = None

    @property
    def name(self) -> str:
        """sapi5 is what the games call speech without a screen reader."""
        reader = NSWorkspace and \
            NSWorkspace.sharedWorkspace().isVoiceOverEnabled()
        return "VoiceOver" if reader else "sapi5"

    def get_first_available_output(self) -> "Auto":
        return self
