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

        self._base_min_zoom = 0.2
        self._base_max_zoom = 5.0
        self.min_zoom = self._base_min_zoom
        self.max_zoom = self._base_max_zoom
        self._update_zoom_limits()
        self._clamp()

    def move(self, dx: float, dy: float) -> None:
        self.x += dx
        self.y += dy
        self._clamp()

    def zoom_by(self, factor: float) -> None:
        self.zoom *= factor
        self._update_zoom_limits()
        self.zoom = max(self.min_zoom, min(self.max_zoom, self.zoom))
        self._clamp()

    def set_screen_size(self, screen_size: tuple[int, int]) -> None:
        width, height = screen_size
        self.screen_width = max(1, int(width))
        self.screen_height = max(1, int(height))
        self._update_zoom_limits()
        self.zoom = max(self.min_zoom, min(self.max_zoom, self.zoom))
        self._clamp()

    def get_view_rect(self) -> Rect:
        view_w = max(1, int(self.screen_width / self.zoom))
        view_h = max(1, int(self.screen_height / self.zoom))
        view_w = min(view_w, self.world_width)
        view_h = min(view_h, self.world_height)
        left = int(self.x - (view_w / 2))
        top = int(self.y - (view_h / 2))
        rect = Rect(left, top, view_w, view_h)
        return rect

    def _clamp(self) -> None:
        view_w = max(1.0, self.screen_width / self.zoom)
        view_h = max(1.0, self.screen_height / self.zoom)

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

    def _update_zoom_limits(self) -> None:
        self.min_zoom = self._base_min_zoom
        self.max_zoom = self._base_max_zoom
        min_fit_x = self.screen_width / self.world_width
        min_fit_y = self.screen_height / self.world_height
        self.min_zoom = max(self.min_zoom, min_fit_x, min_fit_y)
        if self.max_zoom < self.min_zoom:
            self.max_zoom = self.min_zoom
