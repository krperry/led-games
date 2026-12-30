"""Surfaces, drawing and text. All of it is only written down here.

Host.kt does the drawing, when a picture is finished. See phone.py.
"""
import math

from ledphone import phone
from .rect import Rect

SRCALPHA, BLEND_RGB_ADD = 0x10000, 1
BLEND_ADD = BLEND_RGB_ADD
DISPLAY = 0                              # the number of the window's surface
# Numbers are used again, as they travel as floats, which cannot count far.
_unused: list[int] = []
_most = 0


def _new_number() -> int:
    global _most
    if _unused:
        return _unused.pop()
    _most += 1
    return _most


def _color(color) -> tuple[int, int, int, int]:
    red, green, blue, *alpha = color
    return int(red), int(green), int(blue), int(alpha[0] if alpha else 255)


class Surface:
    def __init__(self, size, flags: int = 0, *_, number=None) -> None:
        self.size = self.w, self.h = int(size[0]), int(size[1])
        self.number = _new_number() if number is None else number
        self.alpha = 255
        self.scaled_from = None          # see smoothscale()
        self.see_through = bool(flags & SRCALPHA)
        phone.add(phone.NEW, self.number, self.w, self.h, self.see_through)

    def __del__(self) -> None:
        if self.number and phone:        # phone is None when Python ends
            phone.add(phone.FREE, self.number)
            _unused.append(self.number)

    def get_size(self) -> tuple[int, int]:
        return self.size

    def get_width(self) -> int:
        return self.w

    def get_height(self) -> int:
        return self.h

    def get_rect(self, **place) -> Rect:
        rect = Rect(0, 0, self.w, self.h)
        for name, value in place.items():
            setattr(rect, name, value)
        return rect

    def convert(self, *_) -> "Surface":
        return self

    convert_alpha = convert

    def set_alpha(self, alpha) -> None:
        self.alpha = 255 if alpha is None else int(alpha)

    def set_clip(self, rect) -> None:
        self.real()
        phone.add(phone.CLIP, self.number,
                  *(Rect(rect) if rect else (0, 0, self.w, self.h)))

    def fill(self, color, rect=None) -> None:
        self.real()
        phone.add(phone.FILL, self.number, *_color(color),
                  *(Rect(rect) if rect else (0, 0, self.w, self.h)))

    def blit(self, source, place, area=None, special_flags=0) -> None:
        self.real()
        x, y = place[0], place[1]
        if source.scaled_from is not None and self.number == DISPLAY:
            # The last step of every picture: straight to its final size.
            first = source.scaled_from
            phone.add(phone.SCALED, self.number, first.number, x, y,
                      source.w, source.h)
            return
        source.real()
        phone.add(phone.BLIT, self.number, source.number, int(x), int(y),
                  source.alpha, special_flags,
                  *(Rect(area) if area else (0, 0, source.w, source.h)))

    def real(self) -> None:
        """Do the scaling that smoothscale() put off."""
        if self.scaled_from is not None:
            first, self.scaled_from = self.scaled_from, None
            phone.add(phone.SCALED, self.number, first.number, 0, 0,
                      self.w, self.h)


def smoothscale(surface: Surface, size) -> Surface:
    surface.real()
    new = Surface(size, SRCALPHA if surface.see_through else 0)
    new.scaled_from = surface
    return new


def rotozoom(surface: Surface, angle: float, scale: float) -> Surface:
    """Turned against the clock, on a surface that is just big enough."""
    surface.real()
    turn = math.radians(angle)
    wide, high = abs(math.cos(turn)), abs(math.sin(turn))
    new = Surface((round((surface.w * wide + surface.h * high) * scale),
                   round((surface.w * high + surface.h * wide) * scale)),
                  SRCALPHA)
    phone.add(phone.TURNED, new.number, surface.number, angle, scale)
    return new


# ---- shapes --------------------------------------------------------------
class draw:
    @staticmethod
    def rect(surface, color, rect, width=0, border_radius=-1,
             border_top_left_radius=-1, border_top_right_radius=-1,
             border_bottom_left_radius=-1, border_bottom_right_radius=-1):
        surface.real()
        corners = (border_top_left_radius, border_top_right_radius,
                   border_bottom_right_radius, border_bottom_left_radius)
        x, y, w, h = Rect(rect)
        phone.add(phone.RECT, surface.number, *_color(color), x, y, w, h,
                  width, *(max(0, border_radius if corner < 0 else corner)
                           for corner in corners))
        return Rect(x, y, w, h)

    @staticmethod
    def circle(surface, color, center, radius, width=0,
               draw_top_right=False, draw_top_left=False,
               draw_bottom_left=False, draw_bottom_right=False):
        surface.real()
        quarters = (draw_top_right, draw_top_left, draw_bottom_left,
                    draw_bottom_right)
        if any(quarters) and not all(quarters):
            x, y = center
            for i, wanted in enumerate(quarters):
                if wanted and width:
                    draw.arc(surface, color, (
                        x - radius, y - radius, 2 * radius, 2 * radius),
                        i * math.pi / 2, (i + 1) * math.pi / 2, width)
                elif wanted:             # a slice, with its point at x, y
                    turns = [(i + n / 12) * math.pi / 2 for n in range(13)]
                    draw.polygon(surface, color, [(x, y), *(
                        (x + radius * math.cos(turn),
                         y - radius * math.sin(turn)) for turn in turns)])
            return
        phone.add(phone.CIRCLE, surface.number, *_color(color), *center,
                  radius, width)

    @staticmethod
    def line(surface, color, start, end, width=1):
        surface.real()
        phone.add(phone.LINE, surface.number, *_color(color), *start, *end,
                  width)

    @staticmethod
    def lines(surface, color, closed, points, width=1):
        draw._points(surface, color, points, max(1, width), closed)

    @staticmethod
    def polygon(surface, color, points, width=0):
        draw._points(surface, color, points, width, True)

    @staticmethod
    def _points(surface, color, points, width, closed):
        surface.real()
        points = list(points)
        phone.add(phone.POLYGON, surface.number, *_color(color), width,
                  bool(closed), len(points),
                  *(number for point in points for number in point[:2]))

    @staticmethod
    def ellipse(surface, color, rect, width=0):
        surface.real()
        phone.add(phone.ELLIPSE, surface.number, *_color(color), *Rect(rect),
                  width)

    @staticmethod
    def arc(surface, color, rect, start_angle, stop_angle, width=1):
        surface.real()
        if stop_angle < start_angle:
            stop_angle += 6.283185307179586
        phone.add(phone.ARC, surface.number, *_color(color), *Rect(rect),
                  start_angle, stop_angle, width)


draw.aaline, draw.aalines, draw.aacircle = draw.line, draw.lines, draw.circle


# ---- words ---------------------------------------------------------------
class Font:
    on_screen = staticmethod(lambda text: text)     # see words.py
    widths: dict = {}

    def __init__(self, _name=None, size: int = 20, bold: bool = False):
        self.points, self.bold = int(size), bool(bold)
        self.height = phone.host.lineHeight(self.points, self.bold)

    def get_height(self) -> int:
        return self.height

    get_linesize = get_height

    def size(self, text: str) -> tuple[int, int]:
        return self._size(self.on_screen(text))

    def _size(self, text: str) -> tuple[int, int]:
        key = self.points, self.bold, text
        if key not in self.widths:
            if len(self.widths) > 5000:
                self.widths.clear()
            self.widths[key] = phone.host.measure(
                self.points, self.bold, text)
        return self.widths[key], self.height

    def render(self, text, _antialias=True, color=(255, 255, 255),
               background=None) -> Surface:
        text = self.on_screen(text or "").replace(phone.SEPARATOR, " ")
        image = Surface(self._size(text), SRCALPHA)
        if background:
            image.fill(background)
        phone.add(phone.TEXT, image.number, len(phone.texts), self.points,
                  self.bold, *_color(color))
        phone.texts.append(text)
        return image
