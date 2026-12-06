"""Shared appearance for the simulation's Dear ImGui panels."""

import imgui
import pygame

ACCENT = (0.25, 0.79, 0.70, 1.0)
MUTED = (0.52, 0.60, 0.69, 1.0)


def configure_theme(font_size: int = 16) -> None:
    imgui.style_colors_dark()
    style = imgui.get_style()
    style.window_padding = (16, 14)
    style.frame_padding = (9, 6)
    style.item_spacing = (9, 8)
    style.item_inner_spacing = (8, 6)
    style.window_rounding = 6
    style.child_rounding = 4
    style.frame_rounding = 4
    style.popup_rounding = 5
    style.tab_rounding = 4
    style.scrollbar_size = 12
    style.scrollbar_rounding = 6
    style.window_border_size = 1
    style.frame_border_size = 0
    colors = {
        imgui.COLOR_TEXT: (0.88, 0.92, 0.96, 1),
        imgui.COLOR_TEXT_DISABLED: MUTED,
        imgui.COLOR_WINDOW_BACKGROUND: (0.065, 0.085, 0.115, 1),
        imgui.COLOR_CHILD_BACKGROUND: (0, 0, 0, 0),
        imgui.COLOR_POPUP_BACKGROUND: (0.085, 0.11, 0.15, 1),
        imgui.COLOR_BORDER: (0.16, 0.21, 0.27, 1),
        imgui.COLOR_FRAME_BACKGROUND: (0.11, 0.15, 0.20, 1),
        imgui.COLOR_FRAME_BACKGROUND_HOVERED: (0.15, 0.21, 0.27, 1),
        imgui.COLOR_FRAME_BACKGROUND_ACTIVE: (0.16, 0.28, 0.32, 1),
        imgui.COLOR_BUTTON: (0.13, 0.22, 0.28, 1),
        imgui.COLOR_BUTTON_HOVERED: (0.18, 0.34, 0.39, 1),
        imgui.COLOR_BUTTON_ACTIVE: (0.17, 0.43, 0.43, 1),
        imgui.COLOR_HEADER: (0.11, 0.18, 0.23, 1),
        imgui.COLOR_HEADER_HOVERED: (0.16, 0.28, 0.33, 1),
        imgui.COLOR_HEADER_ACTIVE: (0.18, 0.35, 0.39, 1),
        imgui.COLOR_TAB: (0.10, 0.15, 0.20, 1),
        imgui.COLOR_TAB_HOVERED: (0.18, 0.34, 0.39, 1),
        imgui.COLOR_TAB_ACTIVE: (0.14, 0.27, 0.31, 1),
        imgui.COLOR_CHECK_MARK: ACCENT,
        imgui.COLOR_SLIDER_GRAB: ACCENT,
        imgui.COLOR_SLIDER_GRAB_ACTIVE: (0.4, 0.9, 0.8, 1),
        imgui.COLOR_SEPARATOR: (0.16, 0.21, 0.27, 1),
        imgui.COLOR_RESIZE_GRIP: (0.25, 0.79, 0.70, 0.25),
        imgui.COLOR_PLOT_HISTOGRAM: ACCENT,
    }
    for color_id, color in colors.items():
        style.colors[color_id] = color
    font_path = pygame.font.match_font("dejavusans")
    if font_path:
        io = imgui.get_io()
        io.fonts.add_font_from_file_ttf(font_path, font_size, glyph_ranges=io.fonts.get_glyph_ranges_latin())


def section_title(text: str) -> None:
    imgui.spacing()
    imgui.text_colored(text.upper(), *ACCENT)
    imgui.separator()
