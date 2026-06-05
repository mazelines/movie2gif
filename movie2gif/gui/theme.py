"""Central design tokens + QSS for the Soft Cut theme (ports SoftCut.jsx)."""

from __future__ import annotations

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QWidget

# ---- Color tokens (from SoftCut.jsx / README) -------------------------------
INK = "#2A2622"
INK_SOFT = "#4A463C"
PAPER = "#F6F2EA"
SURFACE = "#FFFFFF"
SURFACE_2 = "#F0ECE0"
LINE = "#E4DECF"
MUTE = "#9C9582"
MUTE_2 = "#8A836F"
LIME = "#CDE86A"
LIME_TEXT = "#7C8A2E"
CORAL = "#F47458"
PREVIEW_BG = "#322D28"
TB_NAME = "#6E6857"
FOOT_TEXT = "#B4AD99"

# ---- Font families (resolved at setup) --------------------------------------
SANS = "Archivo"
MONO = "Space Mono"


def font_setup() -> None:
    """Use bundled Archivo / Space Mono if available, else system fallbacks.

    Bundled .ttf files (optional) live under movie2gif/fonts/. If none load,
    SANS/MONO fall back to a system sans-serif and monospace family.
    """
    global SANS, MONO
    from pathlib import Path

    from PySide6.QtGui import QFontDatabase

    fonts_dir = Path(__file__).resolve().parent.parent / "fonts"
    loaded_families: set[str] = set()
    if fonts_dir.is_dir():
        for ttf in fonts_dir.glob("*.ttf"):
            fid = QFontDatabase.addApplicationFont(str(ttf))
            for fam in QFontDatabase.applicationFontFamilies(fid):
                loaded_families.add(fam)

    if "Archivo" not in loaded_families:
        SANS = "Segoe UI"  # Windows default sans; Qt substitutes elsewhere
    if "Space Mono" not in loaded_families:
        MONO = "Consolas"


def apply_shadow(
    widget: QWidget,
    blur: int = 24,
    dy: int = 10,
    color: str = "#2A2622",
    alpha: int = 90,
) -> None:
    """Attach a soft drop shadow (QSS can't express box-shadow)."""
    eff = QGraphicsDropShadowEffect(widget)
    eff.setBlurRadius(blur)
    eff.setOffset(0, dy)
    c = QColor(color)
    c.setAlpha(alpha)
    eff.setColor(c)
    widget.setGraphicsEffect(eff)


def app_qss() -> str:
    """Global stylesheet. Widgets opt in via objectName selectors."""
    return f"""
    QWidget {{
        color: {INK};
        font-family: "{SANS}";
        font-size: 13px;
    }}
    /* Root paper panel */
    #SoftCutRoot {{
        background: {PAPER};
        border: 1px solid {LINE};
        border-radius: 16px;
    }}
    #Body {{ background: {PAPER}; }}

    /* Title bar */
    #TitleBar {{ background: {SURFACE}; border-bottom: 1px solid {LINE}; }}
    #LogoBox {{
        background: {LIME}; color: {INK}; font-weight: 800; font-size: 12px;
        padding: 4px 9px; border-radius: 7px;
    }}
    #TitleName {{ color: {TB_NAME}; font-weight: 700; font-size: 12px; }}
    QPushButton#WinBtn {{
        color: {MUTE}; border: none; background: transparent;
        font-weight: 700; font-size: 12px; border-radius: 6px;
    }}
    QPushButton#WinBtn:hover {{ background: {SURFACE_2}; }}
    QPushButton#WinClose {{ color: {CORAL}; }}
    QPushButton#WinClose:hover {{ background: #FBE3DC; }}

    /* Cards / panels */
    #FilePanel, QFrame#Card {{
        background: {SURFACE}; border: 1px solid {LINE}; border-radius: 12px;
    }}
    #SectionLabel {{
        color: {MUTE_2}; font-weight: 800; font-size: 11px;
        letter-spacing: 1px;
    }}
    #LabelVal {{ color: {CORAL}; font-weight: 700; font-size: 11px;
        font-family: "{MONO}"; }}

    /* Preset cards */
    QFrame#PresetCard {{
        background: {SURFACE}; border: 1px solid {LINE}; border-radius: 11px;
    }}
    QFrame#PresetCard[selected="true"] {{
        background: #FBFCEF; border: 1px solid {LIME_TEXT};
    }}
    #PresetName {{ color: {INK_SOFT}; font-weight: 800; font-size: 13px; }}
    #PresetSpec {{ color: {MUTE}; font-weight: 600; font-size: 10px;
        font-family: "{MONO}"; }}
    #PresetEst {{ color: {MUTE_2}; background: {SURFACE_2}; font-weight: 700;
        font-size: 9px; padding: 2px 7px; border-radius: 10px; }}
    QFrame#PresetCard[selected="true"] #PresetEst {{
        background: {LIME}; color: {LIME_TEXT}; }}

    /* Options */
    #OptLabel {{ color: {MUTE_2}; font-weight: 700; font-size: 11px; }}
    QFrame#OptBox {{ background: {SURFACE}; border: 1px solid {LINE};
        border-radius: 9px; }}
    QPushButton#Stepper {{ color: {MUTE}; border: none; background: transparent;
        font-weight: 700; font-size: 16px; }}
    QPushButton#Stepper:hover {{ color: {INK}; }}
    #OptVal {{ color: {INK}; font-weight: 700; font-size: 13px;
        font-family: "{MONO}"; }}
    QComboBox#Dither {{ background: {SURFACE}; border: 1px solid {LINE};
        border-radius: 9px; padding: 0 12px; color: {INK};
        font-family: "{MONO}"; font-size: 13px; }}
    QComboBox#Dither::drop-down {{ border: none; }}

    /* Output bar */
    #OutputBar {{ background: {SURFACE_2}; border: 1px solid {LINE};
        border-radius: 10px; }}
    #OutTag {{ color: {MUTE_2}; font-weight: 800; font-size: 10px; }}
    #OutPath {{ color: {MUTE}; font-weight: 600; font-size: 12px;
        font-family: "{MONO}"; }}
    QPushButton#OutChange {{ color: {LIME_TEXT}; border: none;
        background: transparent; font-weight: 700; font-size: 11px; }}

    /* Convert + estimate */
    QPushButton#Convert {{
        background: {CORAL}; color: white; border: none; border-radius: 12px;
        font-size: 16px; font-weight: 800;
    }}
    QPushButton#Convert:disabled {{ background: #E3B5A9; }}
    #EstBox {{ background: {SURFACE}; border: 1px solid {LINE};
        border-radius: 12px; }}
    #EstK {{ color: {MUTE}; font-weight: 700; font-size: 10px; }}
    #EstV {{ color: {INK}; font-weight: 800; font-size: 17px;
        font-family: "{MONO}"; }}

    /* File panel text */
    #FileLabel {{ color: {MUTE}; font-weight: 800; font-size: 10px;
        letter-spacing: 1px; }}
    #FileName {{ color: {INK}; font-weight: 800; font-size: 16px; }}
    #StatK {{ color: {MUTE}; font-weight: 700; font-size: 11px; }}
    #StatV {{ color: {INK}; font-weight: 700; font-size: 12px;
        font-family: "{MONO}"; }}

    /* Footer */
    #FootText {{ color: {FOOT_TEXT}; font-weight: 600; font-size: 10px; }}
    #FootLink {{ color: {TB_NAME}; font-weight: 800; font-size: 10px;
        letter-spacing: 1px; }}

    /* Dialogs / message boxes — the global QWidget rule otherwise leaves these
       with no background and they render black. Paint them paper to match the
       app, with a coral default button. */
    QMessageBox, QDialog {{ background: {PAPER}; }}
    QMessageBox QLabel, QDialog QLabel {{ color: {INK}; font-size: 13px; }}
    QMessageBox QPushButton, QDialog QPushButton {{
        background: {SURFACE}; color: {INK}; border: 1px solid {LINE};
        border-radius: 8px; padding: 6px 16px; min-width: 72px; font-weight: 700;
    }}
    QMessageBox QPushButton:hover, QDialog QPushButton:hover {{
        background: {SURFACE_2}; }}
    QMessageBox QPushButton:default, QDialog QPushButton:default {{
        background: {CORAL}; color: white; border: none; }}
    QMessageBox QPushButton:default:hover, QDialog QPushButton:default:hover {{
        background: #E2664B; }}
    """
