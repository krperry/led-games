"""Sound. The mixing is done in Mixer.kt."""
import wave

import numpy as np

from ledphone import phone

RATE = 44100
_ready = False
_channels: list["Channel"] = []
_reserved = 0


class error(RuntimeError):
    pass


class Sound:
    def __init__(self, source) -> None:
        """From the name of a .wav file, or 16-bit stereo numbers."""
        if not isinstance(source, np.ndarray):
            source = read_wave(source)
        self.frames = len(source)
        self.volume = 1.0
        self.number = phone.host.newSound(
            np.ascontiguousarray(source, dtype="<i2").tobytes())

    def __del__(self) -> None:
        if phone and getattr(self, "number", None) is not None:
            phone.host.freeSound(self.number)

    def get_length(self) -> float:
        return self.frames / RATE

    def set_volume(self, volume: float) -> None:
        self.volume = max(0.0, min(1.0, volume))

    def get_volume(self) -> float:
        return self.volume

    def play(self, loops: int = 0, *_) -> "Channel | None":
        for channel in _channels[_reserved:]:
            if not channel.get_busy():
                channel.play(self, loops)
                return channel
        return None

    def stop(self) -> None:
        for channel in _channels:
            if channel.sound is self:
                channel.stop()


def read_wave(name) -> np.ndarray:
    with wave.open(str(name), "rb") as file:
        channels, width, rate, count = file.getparams()[:4]
        if width != 2:
            raise error("only 16-bit files can be played")
        data = np.frombuffer(file.readframes(count), "<i2")
    data = data.reshape(-1, channels)
    if rate != RATE:
        places = np.arange(int(len(data) * RATE / rate)) * rate / RATE
        data = np.column_stack([np.interp(places, np.arange(len(data)), side)
                                for side in data.T]).astype("<i2")
    return data if channels == 2 else np.repeat(data[:, :1], 2, axis=1)


class Channel:
    """There is one object for each number, as the state is shared."""
    def __new__(cls, number: int) -> "Channel":
        if not 0 <= number < len(_channels):
            raise IndexError("invalid channel index")
        return _channels[number]

    @classmethod
    def make(cls, number: int) -> "Channel":
        channel = object.__new__(cls)
        channel.number, channel.sound = number, None
        return channel

    def play(self, sound: Sound, loops: int = 0, *_) -> None:
        self.sound = sound
        phone.host.play(self.number, sound.number, loops, sound.volume,
                        sound.volume)

    def stop(self) -> None:
        self.sound = None
        phone.host.stop(self.number)

    def set_volume(self, left: float, right: float | None = None) -> None:
        if right is None:
            right = left
        own = self.sound.volume if self.sound else 1.0
        phone.host.setVolume(self.number, max(0.0, min(1.0, left)) * own,
                             max(0.0, min(1.0, right)) * own)

    def get_busy(self) -> bool:
        return self.sound is not None and phone.host.busy(self.number)


def pre_init(*_, **__) -> None: ...


def init(*_, **__) -> None:
    global _ready
    if not phone.host.openSound():
        raise error("the sound of the phone did not open")
    _ready = True
    if not _channels:
        set_num_channels(8)


def quit() -> None:
    global _ready
    stop()
    _ready = False


def get_init():
    return (RATE, -16, 2) if _ready else None


def set_num_channels(count: int) -> None:
    for channel in _channels[count:]:
        channel.stop()
    del _channels[count:]
    _channels.extend(Channel.make(number)
                     for number in range(len(_channels), count))


def set_reserved(count: int) -> int:
    global _reserved
    _reserved = min(count, len(_channels))
    return _reserved


def stop() -> None:
    for channel in _channels:
        channel.stop()
