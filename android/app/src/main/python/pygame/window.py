"""The one window. Android brings the right one to the front by itself."""


class Window:
    @classmethod
    def from_display_module(cls) -> "Window":
        return cls()

    def focus(self) -> None: ...
    def show(self) -> None: ...
    def hide(self) -> None: ...
