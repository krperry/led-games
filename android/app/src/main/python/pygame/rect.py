"""pygame.Rect, as far as the games use it, and a little further."""


class Rect:
    __slots__ = ("x", "y", "w", "h")

    def __init__(self, *args) -> None:
        if len(args) == 1:
            args = tuple(args[0])
        if len(args) == 2:
            args = (*args[0], *args[1])
        self.x, self.y, self.w, self.h = map(int, args)

    def __iter__(self):
        return iter((self.x, self.y, self.w, self.h))

    def __len__(self) -> int:
        return 4

    def __getitem__(self, index):
        return (self.x, self.y, self.w, self.h)[index]

    def __eq__(self, other) -> bool:
        try:
            return tuple(self) == tuple(other)
        except TypeError:
            return NotImplemented

    __hash__ = None

    def __bool__(self) -> bool:
        return self.w != 0 and self.h != 0

    def __repr__(self) -> str:
        return f"Rect({self.x}, {self.y}, {self.w}, {self.h})"

    def copy(self) -> "Rect":
        return Rect(self)

    def move(self, *way) -> "Rect":
        dx, dy = way[0] if len(way) == 1 else way
        return Rect(self.x + dx, self.y + dy, self.w, self.h)

    def inflate(self, *more) -> "Rect":
        dw, dh = more[0] if len(more) == 1 else more
        return Rect(self.x - int(dw / 2), self.y - int(dh / 2), self.w + dw,
                    self.h + dh)

    def collidepoint(self, *point) -> bool:
        x, y = point[0] if len(point) == 1 else point
        return (self.x <= x < self.x + self.w
                and self.y <= y < self.y + self.h)

    def union(self, other) -> "Rect":
        other = Rect(other)
        x, y = min(self.x, other.x), min(self.y, other.y)
        return Rect(x, y, max(self.right, other.right) - x,
                    max(self.bottom, other.bottom) - y)


def _side(name, size, part):
    """left, centerx, right and so on: part is 0, 1 or 2 halves."""
    def get(self):
        return getattr(self, name) + getattr(self, size) * part // 2

    def put(self, value):
        setattr(self, name, int(value) - getattr(self, size) * part // 2)
    return property(get, put)


def _pair(first, second):
    def get(self):
        return getattr(self, first), getattr(self, second)

    def put(self, value):
        setattr(self, first, value[0])
        setattr(self, second, value[1])
    return property(get, put)


for _part, (_x, _y) in enumerate((("left", "top"), ("centerx", "centery"),
                                  ("right", "bottom"))):
    setattr(Rect, _x, _side("x", "w", _part))
    setattr(Rect, _y, _side("y", "h", _part))


def _whole(name):
    return property(lambda self: getattr(self, name),
                    lambda self, value: setattr(self, name, int(value)))


Rect.width, Rect.height = _whole("w"), _whole("h")
Rect.size = _pair("w", "h")
Rect.center = _pair("centerx", "centery")
for _y in ("top", "bottom"):
    setattr(Rect, "mid" + _y, _pair("centerx", _y))
    for _x in ("left", "right"):
        setattr(Rect, _y + _x, _pair(_x, _y))
Rect.midleft = _pair("left", "centery")
Rect.midright = _pair("right", "centery")
