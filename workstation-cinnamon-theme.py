"""Derive the EmanueleF Cinnamon theme from the packaged default theme.

Usage: workstation-cinnamon-theme.py <upstream theme dir> <output dir>
The upstream colours are mapped to the EmanueleF palette and a set of glass
overrides for the panel, menu and popups is appended.
"""
from pathlib import Path
import re
import shutil
import sys

source, target = map(Path, sys.argv[1:3])
shutil.rmtree(target, ignore_errors=True)
shutil.copytree(source, target)

COLOURS = {
    "#1a1a1a": "#070a14", "#242424": "#0c1224", "#303030": "#111933",
    "#313131": "#111933", "#333333": "#1e2950", "#393939": "#18223f",
    "#454545": "#24305a", "#656565": "#34447c", "#7c7c7c": "#6f7ba3",
    "#b2b2b2": "#aab4d6", "#3584e4": "#3fe0ff", "#1f76e1": "#2bb8e8",
    "#78aeed": "#8c6cff", "#441b1e": "#2a1f5c",
}
RGBA = {
    "36, 36, 36": "12, 18, 36", "26, 26, 26": "7, 10, 20", "51, 51, 51": "16, 22, 42",
    "48, 48, 48": "17, 25, 51", "120, 174, 237": "63, 224, 255",
}

css = (target / "cinnamon.css").read_text()
for old, new in COLOURS.items():
    css = re.sub(re.escape(old) + r"\b", new, css, flags=re.IGNORECASE)
for old, new in RGBA.items():
    css = css.replace(f"rgba({old},", f"rgba({new},")

css += """

/* ---- EmanueleF glass overrides ---- */
stage { font-family: "Noto Sans", "DejaVu Sans", sans-serif; color: #e6ecff; }

.panel-top, .panel-bottom, .panel-left, .panel-right {
  font-weight: bold;
  color: #e6ecff;
  background-color: rgba(9, 13, 28, 0.86);
  background-gradient-direction: vertical;
  background-gradient-start: rgba(20, 28, 58, 0.92);
  background-gradient-end: rgba(7, 10, 20, 0.92); }
.panel-bottom { box-shadow: inset 0 1px rgba(63, 224, 255, 0.35); border-top: 1px solid rgba(140, 108, 255, 0.25); }
.panel-top { box-shadow: inset 0 -1px rgba(63, 224, 255, 0.35); }

.applet-box { border-radius: 10px; margin: 4px 1px; padding: 0 8px; transition-duration: 120; }
.applet-box:hover { background-color: rgba(63, 224, 255, 0.14); }
.applet-box:checked, .applet-box:active { background-color: rgba(63, 224, 255, 0.22); }
.applet-separator-line { background: rgba(140, 151, 189, 0.25); }

.grouped-window-list-item-box { border-radius: 10px; margin: 4px 1px; }
.grouped-window-list-item-box:hover { background-color: rgba(63, 224, 255, 0.12); }
.grouped-window-list-item-box:focus {
  background-gradient-direction: vertical;
  background-gradient-start: rgba(63, 224, 255, 0.22);
  background-gradient-end: rgba(140, 108, 255, 0.18); }
.grouped-window-list-item-box:active { border-color: #3fe0ff; }
.grouped-window-list-item-box .progress { background-color: rgba(63, 224, 255, 0.8); }
.grouped-window-list-item-demands-attention { background-color: #c03a7a; }

.popup-menu-content, .menu-context-menu {
  background-color: rgba(10, 15, 31, 0.96);
  border: 1px solid rgba(63, 224, 255, 0.28);
  border-radius: 18px;
  box-shadow: 0 8px 28px rgba(0, 0, 0, 0.65); }
.popup-menu-item { border-radius: 9px; }
.popup-menu-item:active {
  color: #ffffff;
  background-gradient-direction: horizontal;
  background-gradient-start: rgba(63, 224, 255, 0.40);
  background-gradient-end: rgba(140, 108, 255, 0.40); }

.menu-favorites-box {
  background-color: rgba(24, 34, 63, 0.75);
  border: 1px solid rgba(63, 224, 255, 0.18);
  border-radius: 14px; }
.menu-favorites-button:hover { background-color: rgba(63, 224, 255, 0.22); }
.menu-category-button, .menu-application-button { border-radius: 10px; }
.menu-category-button:hover { background-color: rgba(63, 224, 255, 0.12); }
.menu-category-button-selected, .menu-application-button-selected {
  color: #ffffff;
  background-gradient-direction: horizontal;
  background-gradient-start: rgba(63, 224, 255, 0.38);
  background-gradient-end: rgba(140, 108, 255, 0.34); }
.menu-selected-app-title { color: #3fe0ff; }
.menu-selected-app-description { color: #8b97bd; }

#menu-search-entry, .run-dialog-entry, .prompt-dialog-password-entry {
  background-color: rgba(17, 25, 51, 0.95);
  border: 1px solid rgba(63, 224, 255, 0.35);
  border-radius: 12px; }
#menu-search-entry:focus, .run-dialog-entry:focus, .prompt-dialog-password-entry:focus {
  border: 1px solid #3fe0ff;
  box-shadow: 0 0 6px rgba(63, 224, 255, 0.45); }

.calendar-today { background-color: #3fe0ff; color: #07101f; border-radius: 50%; }
.calendar-day-base:hover { background-color: rgba(63, 224, 255, 0.18); }

.switcher-list, .workspace-switch-osd, .media-keys-osd, .notification, .info-osd, .window-list-preview, .grouped-window-list-thumbnail-menu {
  background-color: rgba(10, 15, 31, 0.95);
  border: 1px solid rgba(63, 224, 255, 0.25);
  border-radius: 18px;
  box-shadow: 0 8px 26px rgba(0, 0, 0, 0.6); }
.switcher-list .item-box:selected {
  border-color: rgba(63, 224, 255, 0.6);
  background-color: rgba(63, 224, 255, 0.16); }

.modal-dialog {
  background-color: rgba(10, 15, 31, 0.97);
  border: 1px solid rgba(63, 224, 255, 0.3);
  border-radius: 18px; }

.tile-preview, .tile-hud { background-color: rgba(63, 224, 255, 0.18); border: 2px solid rgba(63, 224, 255, 0.7); border-radius: 12px; }
"""
(target / "cinnamon.css").write_text(css)
