"""Bridge pygame input and software scene surfaces to Dear ImGui / OpenGL."""

import os
import sys

import imgui
import pygame

from view.imgui_theme import configure_theme


class ImGuiRenderer:
    def __init__(self, size: tuple[int, int], font_size: int = 16):
        # Import GL after pygame creates its context, keeping imports headless-safe.
        # A Wayland session may still use SDL's X11 driver; select a matching binding.
        if "OpenGL" not in sys.modules and "PYOPENGL_PLATFORM" not in os.environ:
            platform = {"x11": "glx", "wayland": "egl", "offscreen": "egl"}.get(pygame.display.get_driver())
            if platform is not None:
                os.environ["PYOPENGL_PLATFORM"] = platform
        from OpenGL import GL
        from imgui.integrations.pygame import PygameRenderer

        self._gl = GL
        self._context = imgui.create_context()
        io = imgui.get_io()
        io.ini_file_name = None
        io.display_size = size
        io.config_windows_move_from_title_bar_only = True
        configure_theme(font_size)
        self._backend = PygameRenderer()
        self._texture = int(GL.glGenTextures(1))
        self._texture_size = (0, 0)
        self._text_input_active = False
        self._closed = False
        pygame.key.stop_text_input()
        GL.glBindTexture(GL.GL_TEXTURE_2D, self._texture)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_LINEAR)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_S, GL.GL_CLAMP_TO_EDGE)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_T, GL.GL_CLAMP_TO_EDGE)
        GL.glBindTexture(GL.GL_TEXTURE_2D, 0)

    @property
    def wants_mouse(self) -> bool:
        return imgui.get_io().want_capture_mouse

    @property
    def wants_keyboard(self) -> bool:
        return imgui.get_io().want_capture_keyboard

    def process_event(self, event: pygame.event.Event) -> None:
        io = imgui.get_io()
        if event.type == pygame.WINDOWFOCUSLOST:
            for index in range(len(io.mouse_down)):
                io.mouse_down[index] = False
            for index in range(len(io.keys_down)):
                io.keys_down[index] = False
            io.key_ctrl = io.key_shift = io.key_alt = io.key_super = False
            return
        if event.type in (pygame.VIDEORESIZE, pygame.WINDOWSIZECHANGED):
            # pygame-ce resizes the window itself. Recreating it could invalidate GL textures.
            return
        if event.type == pygame.MOUSEWHEEL:
            io.mouse_wheel += event.y
            io.mouse_wheel_horizontal += event.x
            return
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            button = {1: 0, 3: 1, 2: 2}.get(event.button)
            if button is not None:
                io.mouse_pos = event.pos
                io.mouse_down[button] = event.type == pygame.MOUSEBUTTONDOWN
            return
        if event.type == pygame.TEXTINPUT:
            io.add_input_characters_utf8(event.text)
            return
        if event.type == pygame.KEYDOWN:
            # Text comes from TEXTINPUT, including composed / non-ASCII characters.
            event = pygame.event.Event(event.type, {**event.dict, "unicode": ""})
        self._backend.process_event(event)

    def begin_frame(self, size: tuple[int, int], dt: float) -> None:
        io = imgui.get_io()
        io.display_size = size
        io.delta_time = max(dt, 0.001)
        imgui.new_frame()
        if io.want_text_input != self._text_input_active:
            self._text_input_active = io.want_text_input
            if self._text_input_active:
                pygame.key.start_text_input()
            else:
                pygame.key.stop_text_input()

    def present(self, scene: pygame.Surface, destination: pygame.Rect) -> None:
        gl = self._gl
        pixels = pygame.image.tobytes(scene, "RGBA")
        gl.glBindTexture(gl.GL_TEXTURE_2D, self._texture)
        if scene.get_size() != self._texture_size:
            self._texture_size = scene.get_size()
            gl.glTexImage2D(
                gl.GL_TEXTURE_2D, 0, gl.GL_RGBA, *self._texture_size,
                0, gl.GL_RGBA, gl.GL_UNSIGNED_BYTE, pixels,
            )
        else:
            gl.glTexSubImage2D(
                gl.GL_TEXTURE_2D, 0, 0, 0, *self._texture_size,
                gl.GL_RGBA, gl.GL_UNSIGNED_BYTE, pixels,
            )
        gl.glBindTexture(gl.GL_TEXTURE_2D, 0)
        imgui.get_background_draw_list().add_image(
            self._texture, destination.topleft, destination.bottomright,
        )
        gl.glViewport(0, 0, *map(int, imgui.get_io().display_size))
        gl.glClearColor(0.045, 0.06, 0.08, 1)
        gl.glClear(gl.GL_COLOR_BUFFER_BIT)
        imgui.render()
        self._backend.render(imgui.get_draw_data())
        pygame.display.flip()

    def capture(self) -> pygame.Surface:
        """Read the framebuffer for screenshots and integration tests."""
        size = tuple(map(int, imgui.get_io().display_size))
        pixels = self._gl.glReadPixels(0, 0, *size, self._gl.GL_RGBA, self._gl.GL_UNSIGNED_BYTE)
        return pygame.image.frombytes(bytes(pixels), size, "RGBA", True)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._gl.glDeleteTextures([self._texture])
        self._backend.shutdown()
        imgui.destroy_context(self._context)
