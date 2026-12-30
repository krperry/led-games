"""Speech for the games: Android's own text to speech."""
from ledphone import pads
from ledphone import phone


class Auto:
    def speak(self, text: str, interrupt: bool = True) -> None:
        pads.say(str(text), bool(interrupt))

    output = speak

    def silence(self) -> None:
        phone.host.hush()

    @property
    def name(self) -> str:
        """sapi5 is what the games call speech without a screen reader.

        They ask, because with the sounds for blind players off the menus
        only speak to those who use a screen reader. On a phone TalkBack is
        off while playing, so it counts if it was ever on.
        """
        return "talkback" if phone.host.usesReader() else "sapi5"

    def get_first_available_output(self) -> "Auto":
        return self
