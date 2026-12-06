from pygame import Rect


class Camera:
    def __init__(
        self,
        world_size: tuple[int, int],
        screen_size: tuple[int, int],
        zoom: float = 1.0,
    ):
        self.world_width, self.world_height = world_size
        self.screen_width, self.screen_height = screen_size
        self.zoom = zoom

        self.x = self.screen_width / 2
        self.y = self.screen_height / 2

        # Zoom limits do not depend on window size: a large viewport can show
        # space around the world instead of forcing a crop to fill the window.
        self.min_zoom = 0.2
        self.max_zoom = 5.0
        self.zoom = max(self.min_zoom, min(self.max_zoom, self.zoom))
        self._clamp()

    def move(self, dx: float, dy: float) -> None:
        self.x += dx
        self.y += dy
        self._clamp()

    def zoom_by(self, factor: float) -> None:
        self.zoom *= factor
        self.zoom = max(self.min_zoom, min(self.max_zoom, self.zoom))
        self._clamp()

    def set_screen_size(self, screen_size: tuple[int, int]) -> None:
        width, height = screen_size
        self.screen_width = max(1, int(width))
        self.screen_height = max(1, int(height))
        self._clamp()

    def get_view_rect(self) -> Rect:
        view_w = max(1, round(self.screen_width / self.zoom))
        view_h = max(1, round(self.screen_height / self.zoom))
        left = round(self.x - (view_w / 2))
        top = round(self.y - (view_h / 2))
        rect = Rect(left, top, view_w, view_h)
        return rect

    def _clamp(self) -> None:
        view_rect = self.get_view_rect()
        view_w, view_h = view_rect.size

        min_x = view_w / 2
        max_x = self.world_width - (view_w / 2)
        min_y = view_h / 2
        max_y = self.world_height - (view_h / 2)

        if max_x < min_x:
            self.x = self.world_width / 2
        else:
            self.x = max(min_x, min(max_x, self.x))

        if max_y < min_y:
            self.y = self.world_height / 2
        else:
            self.y = max(min_y, min(max_y, self.y))
