#!/usr/bin/env python3
"""Systemmonitor für EmanueleF mit schreibgeschützter Hardwareabfrage."""
import ctypes
import fcntl
import glob
import heapq
import json
import math
import os
import re
import signal
import subprocess
import sys
import threading
import time
import traceback
from collections import deque

import cairo
import gi
import psutil

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, GLib, Gtk, Pango, PangoCairo  # noqa: E402

TAKT_MS = 250              # Grundtakt, alles andere sind Vielfache davon
EINSTELLUNGEN = os.path.expanduser("~/.config/sysmon/einstellungen.json")
VERLAUF_S = 120            # Länge der Verlaufskurven in den Kacheln

# Hologramm-Farben (RGB 0 bis 1)
CYAN = (0.0, 0.898, 1.0)
MAGENTA = (1.0, 0.24, 0.94)
FARBE_RGB = {"gruen": (0.212, 0.949, 0.804), "gelb": (1.0, 0.761, 0.294), "rot": (1.0, 0.239, 0.431)}

CHROM = ("linear-gradient(to bottom, #f6faff 0%, #c6d3e5 44%, #7d8ca5 52%, "
         "#b6c5da 78%, #e9f1fd 100%)")
CSS = ("""
* { font-family: "Noto Sans", sans-serif; }
window.haupt { background-color: #04070f; }
window.haupt scrolledwindow, window.haupt viewport { background: transparent; }
label { color: #cfe8ff; }
.karte { background-image: linear-gradient(160deg, rgba(24,40,70,0.90), rgba(6,10,20,0.95));
  border-radius: 14px; padding: 14px 18px; border: 1px solid rgba(0,229,255,0.28);
  box-shadow: inset 0 1px rgba(255,255,255,0.10), inset 0 -1px rgba(0,229,255,0.12); }
.kachel { padding: 10px 14px 6px 14px; }
.titel { font-family: "Orbitron"; font-weight: 700; font-size: 10.5pt; color: #aef4ff;
  letter-spacing: 3px; text-shadow: 0 0 6px rgba(0,229,255,0.75); margin-bottom: 6px; }
.untertitel { color: #5f7c9e; font-size: 9pt; margin-bottom: 4px; }
.gross { font-family: "Orbitron"; font-size: 23pt; font-weight: 800; }
.gross.gruen { text-shadow: 0 0 12px rgba(54,242,205,0.65); }
.gross.gelb { text-shadow: 0 0 12px rgba(255,194,75,0.70); }
.gross.rot { text-shadow: 0 0 14px rgba(255,61,110,0.85); }
.grossname { font-family: "Orbitron"; color: #6f8db3; font-size: 7.5pt; letter-spacing: 2px; }
.name { color: #9db6d6; }
.wert { font-family: "Noto Sans Mono", monospace; font-weight: bold; color: #e2f6ff; }
.gruen { color: #36f2cd; } .gelb { color: #ffc24b; } .rot { color: #ff3d6e; }
.hinweis { color: #5f7c9e; font-size: 9pt; }
button { background-image: CHROM; background-color: #c6d3e5; color: #06101e; border-radius: 8px;
  border: 1px solid rgba(255,255,255,0.65); padding: 4px 14px; font-weight: bold;
  box-shadow: 0 0 6px rgba(0,229,255,0.35); text-shadow: none; -gtk-icon-shadow: none; }
button label { color: #06101e; font-family: "Orbitron"; font-size: 8.5pt; letter-spacing: 1px; }
button:hover { box-shadow: 0 0 12px rgba(0,229,255,0.85); }
button:checked { background-image: linear-gradient(to bottom, #ffe6fc 0%, #ff86f3 44%, #b4128f 52%,
  #ff5fe9 82%, #ffd3f7 100%); box-shadow: 0 0 14px rgba(255,61,240,0.85); }
button:disabled { background-image: none; background-color: #121a2a; box-shadow: none;
  border-color: rgba(255,255,255,0.08); }
button:disabled label { color: #3f5170; }
menu, .menu, .popup { background-color: #0a1222; border: 1px solid rgba(0,229,255,0.45); }
menu menuitem, menuitem label { color: #d8f1ff; }
menu menuitem:hover { background-color: rgba(0,229,255,0.22); }
switch { background-color: #0c1322; background-image: none; border: 1px solid rgba(0,229,255,0.40);
  border-radius: 14px; color: #3f5170; }
switch:checked { background-image: linear-gradient(to bottom, #7ff7ff, #00b3d1);
  box-shadow: 0 0 10px rgba(0,229,255,0.75); color: #06101e; }
switch slider { background-image: CHROM; border-radius: 12px; border: 1px solid rgba(255,255,255,0.75);
  min-width: 22px; min-height: 22px; }
switch:disabled { background-image: none; background-color: #121a2a; box-shadow: none; }
scale trough { background-color: rgba(255,255,255,0.05); border: 1px solid rgba(0,229,255,0.25);
  min-height: 6px; border-radius: 4px; }
scale highlight { background-image: linear-gradient(to right, #007f9e, #00e5ff); border-radius: 4px; }
scale slider { background-image: CHROM; min-width: 18px; min-height: 18px; border-radius: 9px;
  border: 1px solid rgba(255,255,255,0.85); box-shadow: 0 0 8px rgba(0,229,255,0.65); }
scale value { color: #aef4ff; font-family: "Orbitron"; font-size: 9pt; }
scrollbar { background: transparent; border: none; }
scrollbar slider { background-color: rgba(0,229,255,0.35); min-width: 6px; border-radius: 3px; }
tooltip, tooltip.background { background-color: rgba(5,10,22,0.97); border: 1px solid rgba(0,229,255,0.65);
  border-radius: 8px; }
tooltip label { color: #d8f1ff; padding: 4px; }
window.hinweisfenster { background-image: linear-gradient(160deg, #142341, #060a16);
  border: 2px solid #ffc24b; }
window.hinweisfenster.rot { border-color: #ff3d6e; }
window.hinweisfenster.gruen { border-color: #36f2cd; }
""").replace("CHROM", CHROM).encode()

# ---------- Erklärungen ----------
T = {
    "cpu_last": "<b>CPU-Gesamtlast</b>\nWie stark der Prozessor gerade arbeitet, gemittelt über alle 16 Threads.\n"
                "0 % bedeutet Leerlauf, 100 % heißt alle Kerne sind voll beschäftigt.\n"
                "Dauerhaft über 80 % ohne bewusste Arbeit (Rendern, Spiel) deutet auf ein hängendes Programm hin.",
    "load": "<b>Lastdurchschnitt (1 / 5 / 15 Minuten)</b>\nDurchschnittliche Zahl der Prozesse, die Rechenzeit wollen oder auf Ein-/Ausgabe warten.\n"
            "Dein Prozessor hat 16 Threads: Werte bis 16 kann er ohne Wartezeit abarbeiten.\n"
            "Liegt der Wert dauerhaft über 16, stauen sich Aufgaben und alles wird träge.\n"
            "Der Vergleich der drei Zahlen zeigt den Trend: links höher als rechts heißt, die Last steigt gerade.",
    "takt": "<b>CPU-Takt</b>\nDurchschnitt aller Kerne und der schnellste Kern, in GHz.\n"
            "Im Leerlauf taktet er herunter, um Strom zu sparen, unter Last bis 4,6 GHz hoch.\n"
            "Sinkt der Takt unter Last stark ab, während die Temperatur bei 100 °C liegt, drosselt er wegen Hitze.",
    "package": "<b>CPU-Package-Temperatur</b>\nDie höchste Temperatur im gesamten Prozessorchip.\n"
               "Bis 70 °C: entspannt. 70 bis 85 °C: normal unter Last. Über 85 °C: heiß.\n"
               "Bei 100 °C drosselt die CPU ihren Takt, um sich zu schützen.\n"
               "Dauerhaft hohe Werte im Leerlauf sprechen für verstaubte Lüfter oder alte Wärmeleitpaste.\n\n"
               "<i>Messung:</i> viermal pro Sekunde direkt im Prozessor (Sensor x86_pkg_temp).\n"
               "Der Sensor liefert ganze Grad, angezeigt wird der Mittelwert der letzten Sekunde.",
    "kern": "<b>Temperatur von Kern {n}</b>\nTemperatur eines einzelnen physischen Prozessorkerns.\n"
            "Einzelne Kerne sind oft deutlich heißer als andere, weil das System Aufgaben gezielt auf schnelle Kerne legt.\n"
            "Grenzwerte wie beim Package: ab 85 °C heiß, bei 100 °C Drosselung.\n\n"
            "<i>Messung:</i> Der Kernsensor (coretemp) liefert ganze Grad und nur einmal pro Sekunde einen neuen Wert.",
    "thread": "<b>Auslastung von Thread {n}</b>\nJeder Balken steht für einen logischen Prozessor.\n"
              "Ist nur ein Balken voll, nutzt ein Programm nur einen Thread. Sind alle voll, arbeitet der ganze Prozessor.",
    "gpu_takt": "<b>Grafiktakt</b>\nAktuelle Frequenz der Intel-Grafikeinheit.",
    "ram": "<b>Arbeitsspeicher (RAM) belegt</b>\nSpeicher, den Programme gerade wirklich benutzen.\n"
           "Der Cache zählt hier nicht mit, weil Linux ihn sofort freigibt, wenn ein Programm Speicher braucht.\n"
           "Ab etwa 90 % beginnt das System auszulagern und wird langsamer.",
    "ram_frei": "<b>Verfügbarer RAM</b>\nSo viel Speicher können neue Programme sofort bekommen (freier Speicher plus freigebbarer Cache).\n"
                "Das ist die wichtigste Zahl: Solange hier noch einige GB stehen, ist alles in Ordnung.",
    "cache": "<b>Puffer und Cache</b>\nLinux nutzt ungenutzten RAM, um zuletzt gelesene Dateien vorzuhalten.\n"
             "Das beschleunigt das System und ist kein Problem: Der Platz wird bei Bedarf sofort freigegeben.",
    "swap": "<b>Auslagerungsspeicher (Swap)</b>\nBereich auf der SSD, der einspringt, wenn der RAM knapp wird.\n"
            "Etwas Swap-Nutzung ist normal. Steigt der Wert stark an, reicht der RAM nicht und das System wird zäh.",
    "disk": "<b>Belegung von {m}</b>\nWie voll dieses Laufwerk ist.\n"
            "Ab etwa 90 % kann es eng werden: Updates, Zwischenspeicher und Programme brauchen freien Platz.",
    "nvme": "<b>SSD-Temperatur ({n})</b>\nTemperatur des NVMe-Laufwerks, alle 2 Sekunden gelesen.\n"
            "Bis 60 °C ist alles gut. Über 70 °C bremst die SSD sich selbst, um Schäden zu vermeiden.",
    "acpi": "<b>Mainboard-Temperatur (ACPI)</b>\nVom BIOS gemeldeter Wert, meist nahe an CPU oder Spannungswandlern gemessen.\n"
            "Er folgt oft der CPU-Temperatur. Werte über 90 °C bedeuten, dass das ganze Gerät sehr warm ist.",
    "tcpu": "<b>CPU laut Mainboard (ACPI TCPU)</b>\nDiesen Wert meldet das BIOS für den Prozessor.\n"
            "Er liegt meist ein paar Grad neben der Package-Temperatur und dient als zweite, unabhängige Messung.",
    "wlan": "<b>WLAN-Chip-Temperatur</b>\nTemperatur der WLAN-Karte. Werte bis etwa 70 °C sind unbedenklich.",
    "fan": "<b>{name}</b>\nDrehzahl in Umdrehungen pro Minute.\n"
           "Hohe Werte (um 5000 U/min) sind laut und zeigen, dass das Gerät kräftig gekühlt werden muss.\n"
           "0 U/min bedeutet: Lüfter steht oder ist nicht vorhanden.",
    "akku": "<b>Akku</b>\nLadestand und ob gerade geladen wird. Der Balken zeigt den Ladestand.",
    "proc": "<b>Prozess {name}</b>\nEin laufendes Programm.\n"
            "CPU: Anteil an einem einzelnen Thread, daher sind Werte über 100 % möglich (z. B. 400 % = 4 Threads voll).\n"
            "RAM: Speicher, den dieses Programm gerade belegt.",
    "btop": "Öffnet btop++ im Terminal mit allen Details, Prozessbaum und Netzwerk.",
    "bewegung": "<b>Bewegung</b>\nSchaltet die Animation im Kopfbereich ein oder aus.\n"
                "Ausgeschaltet spart das etwas Rechenzeit. Die Balken gleiten weiter sanft.",
}


# ---------- kleine Helfer ----------
def de(x, n=1):
    """Zahl mit deutschem Dezimalkomma."""
    return f"{x:.{n}f}".replace(".", ",")


def gib(z):
    return de(z / 1024**3) + " GB"


def lies(pfad, standard=None):
    try:
        with open(pfad) as f:
            return f.read().strip()
    except OSError:
        return standard


def natuerlich(s):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)]


def farbe(wert, gelb, rot, umgekehrt=False):
    if umgekehrt:
        return "rot" if wert <= rot else "gelb" if wert <= gelb else "gruen"
    return "rot" if wert >= rot else "gelb" if wert >= gelb else "gruen"


def mische(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def farbe_weich(wert, gelb, rot, band, umgekehrt=False):
    """Wie farbe(), aber mit weichem Übergang (Breite band) an den Grenzen."""
    if umgekehrt:
        wert, gelb, rot = -wert, -gelb, -rot

    def anteil(grenze):
        if band <= 0:
            return 1.0 if wert >= grenze else 0.0
        return min(1.0, max(0.0, (wert - grenze + band) / (2 * band)))
    c = mische(FARBE_RGB["gruen"], FARBE_RGB["gelb"], anteil(gelb))
    return mische(c, FARBE_RGB["rot"], anteil(rot))


def rundrechteck(cr, x, y, w, h, r):
    r = max(0.0, min(r, w / 2, h / 2))
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def klasse_setzen(widget, neu, alt):
    """CSS-Farbklasse nur bei Änderung tauschen (spart Stilberechnungen)."""
    if neu == alt:
        return alt
    ctx = widget.get_style_context()
    if alt:
        ctx.remove_class(alt)
    if neu:
        ctx.add_class(neu)
    return neu


def einstellungen_laden():
    try:
        with open(EINSTELLUNGEN) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def einstellungen_speichern(d):
    try:
        os.makedirs(os.path.dirname(EINSTELLUNGEN), exist_ok=True)
        with open(EINSTELLUNGEN, "w") as f:
            json.dump(d, f)
    except OSError:
        pass


class Datei:
    """Sysfs-Datei, die offen bleibt. pread an Stelle 0 liefert jedes Mal einen frischen Wert."""
    __slots__ = ("pfad", "fd")

    def __init__(self, pfad):
        self.pfad = pfad
        self.fd = None

    def roh(self):
        try:
            if self.fd is None:
                self.fd = os.open(self.pfad, os.O_RDONLY | os.O_CLOEXEC)
            return os.pread(self.fd, 64, 0).decode(errors="replace").strip()
        except OSError:
            if self.fd is not None:
                try:
                    os.close(self.fd)
                except OSError:
                    pass
                self.fd = None
            return None

    def zahl(self, teiler=1):
        r = self.roh()
        try:
            return int(r) / teiler
        except (TypeError, ValueError):
            return None


class Sensoren:
    def __init__(self):
        self.pkg = None
        self.pkg_live = False
        self.kerne = []      # (nummer, Datei)
        self.nvme = []       # (gerät, Datei)
        self.acpi = self.tcpu = self.wlan = None
        self.luefter = []    # (nummer, name, Datei)
        self.akku = None     # (capacity, status)
        pkg_core = None
        for h in sorted(glob.glob("/sys/class/hwmon/hwmon*"), key=natuerlich):
            chip = lies(f"{h}/name", "?")
            for t in sorted(glob.glob(f"{h}/temp*_input"), key=natuerlich):
                label = lies(t[:-len("_input")] + "_label", "")
                if chip == "coretemp":
                    if label.startswith("Package"):
                        pkg_core = Datei(t)
                    elif label.startswith("Core"):
                        self.kerne.append((int(label.split()[-1]), Datei(t)))
                elif chip == "nvme" and label == "Composite":
                    self.nvme.append((os.path.basename(os.path.realpath(f"{h}/device")), Datei(t)))
                elif chip == "acpitz" and self.acpi is None:
                    self.acpi = Datei(t)
                elif chip.startswith("iwlwifi") and self.wlan is None:
                    self.wlan = Datei(t)
            for f in sorted(glob.glob(f"{h}/fan*_input"), key=natuerlich):
                n = int(re.search(r"fan(\d+)_input$", f).group(1))
                d = Datei(f)
                name = "ThinkPad-Lüfter" if chip == "thinkpad" and n == 1 else f"Lüfter {n}"
                self.luefter.append((n, name, d))
        for z in sorted(glob.glob("/sys/class/thermal/thermal_zone*"), key=natuerlich):
            typ = lies(f"{z}/type", "")
            if typ == "x86_pkg_temp" and self.pkg is None:
                self.pkg = Datei(f"{z}/temp")
                self.pkg_live = True
            elif typ == "TCPU" and self.tcpu is None:
                self.tcpu = Datei(f"{z}/temp")
        if self.pkg is None or self.pkg.zahl() is None:
            self.pkg, self.pkg_live = pkg_core, False
        self.kerne.sort(key=lambda k: k[0])
        for b in sorted(glob.glob("/sys/class/power_supply/BAT*")):
            self.akku = (Datei(f"{b}/capacity"), Datei(f"{b}/status"))
            break


def prozessor():
    with open("/proc/cpuinfo", encoding="utf-8") as datei:
        for zeile in datei:
            if zeile.startswith("model name"):
                return zeile.partition(":")[2].strip()
    return "Prozessor"


def grafiktakt():
    for karte in sorted(glob.glob("/sys/class/drm/card[0-9]*")):
        if lies(f"{karte}/device/vendor") != "0x8086":
            continue
        for pfad in (f"{karte}/gt_cur_freq_mhz", f"{karte}/gt/gt0/rps_cur_freq_mhz"):
            if os.access(pfad, os.R_OK):
                return Datei(pfad)
    return None


# ---------- Zeichenelemente ----------
class Animator:
    """Ein gemeinsamer Takt (24 Bilder/s) für alle Balken, der nur läuft, solange sich etwas bewegt.

    Bewusst ein eigener Zeitgeber statt der Bilduhr des Fensters: Die liefe mit 60 Hz und hielte
    X-Server und Compositor ständig beschäftigt. Neu gezeichnet wird nur, was sich sichtbar ändert.
    """
    FPS = 24

    def __init__(self):
        self.aktiv = set()
        self.timer = None
        self.t_alt = 0.0

    def anmelden(self, w):
        self.aktiv.add(w)
        if self.timer is None:
            self.t_alt = time.monotonic()
            self.timer = GLib.timeout_add(1000 // self.FPS, self._schritt)

    def _schritt(self):
        t = time.monotonic()
        dt, self.t_alt = min(0.1, t - self.t_alt), t
        for w in [w for w in self.aktiv if not w.animieren(dt)]:
            self.aktiv.discard(w)
        if not self.aktiv:
            self.timer = None
            return GLib.SOURCE_REMOVE
        return GLib.SOURCE_CONTINUE


ANIMATOR = Animator()


class Feder:
    """Gleitet in fester Zeit (0,45 s) mit weichem Anfahren und Abbremsen zum neuen Wert.

    Neue Werte kommen einmal pro Sekunde, die Bewegung ist also immer vorher fertig und der
    Bildschirm ruht den Rest der Sekunde.
    """
    __slots__ = ("ist", "ziel", "start", "t", "gezeichnet")
    DAUER = 0.45

    def __init__(self):
        self.ist = self.ziel = self.start = 0.0
        self.t = self.DAUER
        self.gezeichnet = -1.0

    def ziel_setzen(self, ziel):
        self.start, self.ziel, self.t = self.ist, ziel, 0.0

    def sofort(self, ziel):
        self.ist = self.ziel = self.start = ziel
        self.t = self.DAUER

    def schritt(self, dt):
        """True, solange sie sich noch bewegt."""
        self.t += dt
        p = min(1.0, self.t / self.DAUER)
        e = p * p * (3 - 2 * p)                  # weich anfahren und abbremsen
        self.ist = self.start + (self.ziel - self.start) * e
        return p < 1.0

    def sichtbar_geaendert(self, laenge):
        return abs(self.ist - self.gezeichnet) * laenge >= 1.0


def roehre(cr, x0, y0, laenge, dicke, c, senkrecht):
    """Leuchtende Chromröhre in Farbe c als Striche mit runden Enden (keine Bogenpfade nötig).

    x0, y0: Anfang der Bahn (waagrecht: linke Mitte, senkrecht: untere Mitte), laenge > 0.
    """
    r = dicke / 2
    laenge = max(laenge, 0.01)
    if senkrecht:
        a, b = (x0, y0 - r), (x0, y0 - r - max(0.0, laenge - dicke))
        g = cairo.LinearGradient(x0 - r, 0, x0 + r, 0)
    else:
        a, b = (x0 + r, y0), (x0 + r + max(0.0, laenge - dicke), y0)
        g = cairo.LinearGradient(0, y0 - r, 0, y0 + r)
    g.add_color_stop_rgb(0.0, *mische(c, (1, 1, 1), 0.65))
    g.add_color_stop_rgb(0.4, *c)
    g.add_color_stop_rgb(1.0, *(x * 0.5 for x in c))
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.move_to(*a)
    cr.line_to(*b)
    pfad = cr.copy_path()
    cr.set_source_rgba(*c, 0.16)
    cr.set_line_width(dicke + 4)
    cr.stroke()
    cr.append_path(pfad)
    cr.set_source(g)
    cr.set_line_width(dicke)
    cr.stroke()
    # Glanzlinie und leuchtende Spitze
    cr.set_source_rgba(1, 1, 1, 0.5)
    cr.set_line_width(1)
    cr.set_line_cap(cairo.LINE_CAP_BUTT)
    if senkrecht:
        cr.move_to(x0 - r + 2, a[1])
        cr.line_to(x0 - r + 2, b[1])
        cr.stroke()
        cr.rectangle(x0 - r + 1, b[1] - r + 1, dicke - 2, 1.5)
    else:
        cr.move_to(a[0], y0 - r + 2)
        cr.line_to(b[0], y0 - r + 2)
        cr.stroke()
        cr.rectangle(b[0] + r - 2.5, y0 - r + 1, 1.5, dicke - 2)
    cr.fill()


def rinne(cr, x, y, w, h, r):
    """Leere Bahn aus dunklem Glas."""
    rundrechteck(cr, x, y, w, h, r)
    cr.set_source_rgba(1, 1, 1, 0.035)
    cr.fill_preserve()
    cr.set_source_rgba(*CYAN, 0.18)
    cr.set_line_width(1)
    cr.stroke()


class Balken(Gtk.DrawingArea):
    """Waagrechter Balken, der bei neuen Werten sanft gleitet. Die leere Bahn wird vorgerendert."""

    def __init__(self, maximum=100, gelb=70, rot=85, umgekehrt=False, dicke=10):
        super().__init__()
        self.maximum, self.gelb, self.rot, self.umgekehrt = maximum, gelb, rot, umgekehrt
        self.dicke = dicke
        self.f = Feder()
        self.cache = None
        self.cache_groesse = None
        self.set_size_request(60, dicke + 8)
        self.set_valign(Gtk.Align.CENTER)
        self.connect("draw", self._zeichnen)

    def setze(self, wert, gelb=None, rot=None, maximum=None):
        if gelb is not None:
            self.gelb = gelb
        if rot is not None:
            self.rot = rot
        if maximum:
            self.maximum = maximum
        ziel = 0.0 if wert is None else min(1.0, max(0.0, wert / self.maximum))
        if ziel == self.f.ziel:
            return
        if self.get_mapped():
            self.f.ziel_setzen(ziel)
            ANIMATOR.anmelden(self)
        else:
            self.f.sofort(ziel)
            self.queue_draw()

    def animieren(self, dt):
        weiter = self.f.schritt(dt)
        if not weiter or self.f.sichtbar_geaendert(self.get_allocated_width() * self.get_scale_factor()):
            self.queue_draw()
        return weiter

    def _zeichnen(self, w, cr):
        W, H = w.get_allocated_width(), w.get_allocated_height()
        d = self.dicke
        x0, y0, bw = 4, (H - d) / 2, W - 8
        if self.cache_groesse != (W, H):
            self.cache = w.get_window().create_similar_surface(cairo.CONTENT_COLOR_ALPHA, W, H)
            rinne(cairo.Context(self.cache), x0, y0, bw, d, d / 2)
            self.cache_groesse = (W, H)
        cr.set_source_surface(self.cache, 0, 0)
        cr.paint()
        frac = self.f.gezeichnet = self.f.ist
        if frac > 0.002:
            c = farbe_weich(frac * self.maximum, self.gelb, self.rot, self.maximum * 0.025, self.umgekehrt)
            roehre(cr, x0, y0 + d / 2, max(d, bw * frac), d, c, False)
        return False


class Saeulen(Gtk.DrawingArea):
    """Alle Thread-Auslastungen in einem Zeichenelement (ein Zeichenaufruf statt 16)."""

    def __init__(self, anzahl, gelb=70, rot=90, dicke=9):
        super().__init__()
        self.federn = [Feder() for _ in range(anzahl)]
        self.gelb, self.rot, self.dicke = gelb, rot, dicke
        self.set_size_request(anzahl * 18, 78)
        self.set_has_tooltip(True)
        self.connect("query-tooltip", self._tooltip)
        self.connect("draw", self._zeichnen)
        self.cache = None
        self.cache_groesse = None

    def setze(self, werte):
        bewegt = False
        for f, v in zip(self.federn, werte):
            z = min(1.0, max(0.0, v / 100))
            if z != f.ziel:
                f.ziel_setzen(z)
                bewegt = True
        if bewegt:
            ANIMATOR.anmelden(self)

    def _hoehe(self):
        return (self.get_allocated_height() - 26) * self.get_scale_factor()

    def animieren(self, dt):
        laenge = self._hoehe()
        weiter = False
        for f in self.federn:
            weiter |= f.schritt(dt)
        if not weiter or any(f.sichtbar_geaendert(laenge) for f in self.federn):
            self.queue_draw()
        return weiter

    def _spalte(self, x):
        n = len(self.federn)
        return min(n - 1, max(0, int(x / max(1, self.get_allocated_width()) * n)))

    def _tooltip(self, _w, x, _y, _tastatur, tip):
        i = self._spalte(x)
        tip.set_markup(T["thread"].format(n=i) + f"\n\nGerade: {self.federn[i].ziel * 100:.0f} %")
        return True

    def _zeichnen(self, w, cr):
        W, H = w.get_allocated_width(), w.get_allocated_height()
        n = len(self.federn)
        spalte = W / n
        d = self.dicke
        y0, bh = 4, H - 26
        if self.cache_groesse != (W, H):
            self.cache = w.get_window().create_similar_surface(cairo.CONTENT_COLOR_ALPHA, W, H)
            cc = cairo.Context(self.cache)
            for i in range(n):
                rinne(cc, i * spalte + (spalte - d) / 2, y0, d, bh, d / 2)
                lay = self.create_pango_layout(str(i))
                lay.set_font_description(Pango.FontDescription.from_string("Orbitron 7"))
                tw, _ = lay.get_pixel_size()
                cc.move_to(i * spalte + (spalte - tw) / 2, H - 18)
                cc.set_source_rgba(0.37, 0.49, 0.62, 1)
                PangoCairo.show_layout(cc, lay)
            self.cache_groesse = (W, H)
        cr.set_source_surface(self.cache, 0, 0)
        cr.paint()
        for i, f in enumerate(self.federn):
            f.gezeichnet = f.ist
            if f.ist > 0.002:
                c = farbe_weich(f.ist * 100, self.gelb, self.rot, 2.5)
                roehre(cr, i * spalte + spalte / 2, y0 + bh, max(d, bh * f.ist), d, c, True)
        return False


class Verlauf(Gtk.DrawingArea):
    """Holografische Verlaufskurve der letzten zwei Minuten (ein Wert pro Sekunde)."""

    def __init__(self, minimum, maximum, gelb, rot):
        super().__init__()
        self.minimum, self.maximum, self.gelb, self.rot = minimum, maximum, gelb, rot
        self.werte = deque(maxlen=VERLAUF_S)
        self.set_size_request(-1, 38)
        self.connect("draw", self._zeichnen)

    def neu(self, wert):
        self.werte.append(wert)
        if self.get_mapped():
            self.queue_draw()

    def _zeichnen(self, w, cr):
        W, H = w.get_allocated_width(), w.get_allocated_height()
        cr.set_line_width(1)
        for i in range(1, 4):
            y = round(H * i / 4) + 0.5
            cr.set_source_rgba(*CYAN, 0.07)
            cr.move_to(0, y)
            cr.line_to(W, y)
            cr.stroke()
        werte = [v for v in self.werte]
        if len(werte) < 2:
            return False
        spanne = self.maximum - self.minimum
        schritt = W / (VERLAUF_S - 1)
        x0 = W - (len(werte) - 1) * schritt

        def y(v):
            return H - 2 - (min(max(v, self.minimum), self.maximum) - self.minimum) / spanne * (H - 5)
        c = farbe_weich(werte[-1], self.gelb, self.rot, spanne * 0.02)
        cr.move_to(x0, y(werte[0]))
        for i, v in enumerate(werte[1:], 1):
            cr.line_to(x0 + i * schritt, y(v))
        linie = cr.copy_path()
        cr.line_to(W, H)
        cr.line_to(x0, H)
        cr.close_path()
        g = cairo.LinearGradient(0, 0, 0, H)
        g.add_color_stop_rgba(0, *c, 0.35)
        g.add_color_stop_rgba(1, *c, 0.0)
        cr.set_source(g)
        cr.fill()
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        for breite, alpha in ((4, 0.18), (1.6, 1.0)):
            cr.append_path(linie)
            cr.set_source_rgba(*c, alpha)
            cr.set_line_width(breite)
            cr.stroke()
        ex, ey = W, y(werte[-1])
        cr.set_source_rgba(1, 1, 1, 0.9)
        cr.arc(ex - 2, ey, 2.2, 0, 2 * math.pi)
        cr.fill()
        return False


def titel_zeichnen(widget, cr, H):
    """Chromschrift mit Leuchten für den Kopfbereich (wird nur einmal gerendert)."""
    # Titel in Chrom mit Leuchten
    lay = widget.create_pango_layout("SYSTEMMONITOR")
    lay.set_font_description(Pango.FontDescription.from_string("Orbitron Bold 21"))
    unter = widget.create_pango_layout("EMANUELEF  ·  SYSTEMMONITOR")
    unter.set_font_description(Pango.FontDescription.from_string("Orbitron 7.5"))
    for l, abstand in ((lay, 5), (unter, 3)):
        try:
            attrs = Pango.AttrList()
            attrs.insert(Pango.attr_letter_spacing_new(abstand * Pango.SCALE))
            l.set_attributes(attrs)
        except (AttributeError, TypeError):
            pass
    tw, th = lay.get_pixel_size()
    tx, ty = 96, (H - th) / 2 - 8
    cr.move_to(tx, ty)
    PangoCairo.layout_path(cr, lay)
    pfad = cr.copy_path()
    cr.new_path()
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    for breite, alpha in ((10, 0.07), (6, 0.12), (3, 0.25)):
        cr.append_path(pfad)
        cr.set_source_rgba(*CYAN, alpha)
        cr.set_line_width(breite)
        cr.stroke()
    chrom = cairo.LinearGradient(0, ty, 0, ty + th)
    for pos, f in ((0, (1, 1, 1)), (0.42, (0.76, 0.83, 0.92)), (0.5, (0.36, 0.42, 0.53)),
                   (0.62, (0.62, 0.70, 0.82)), (1, (0.93, 0.97, 1))):
        chrom.add_color_stop_rgb(pos, *f)
    cr.append_path(pfad)
    cr.set_source(chrom)
    cr.fill_preserve()
    cr.set_source_rgba(1, 1, 1, 0.55)
    cr.set_line_width(0.6)
    cr.stroke()
    cr.move_to(tx + 2, ty + th + 4)
    cr.set_source_rgba(0.55, 0.92, 1, 0.85)
    PangoCairo.show_layout(cr, unter)


class Hologramm(Gtk.DrawingArea):
    """Kopfbereich: perspektivisches Gitter, rotierende Drahtwürfel und Chromschrift.

    Hintergrundleuchten, Fluchtlinien und Schrift werden einmal vorgerendert. Pro Bild kommen nur die
    wandernden Querlinien, der Lichtstreifen und die Würfel dazu, und neu gezeichnet wird nur der
    bewegte Teil links der Bedienleiste (die Knöpfe darüber bleiben unberührt).
    Läuft nur, wenn das Fenster sichtbar und die Bewegung eingeschaltet ist.
    """
    FPS = 20
    ECKEN = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    KANTEN = [(a, b) for a in range(8) for b in range(a + 1, 8) if bin(a ^ b).count("1") == 1]

    def __init__(self):
        super().__init__()
        self.set_size_request(-1, 92)
        self.t0 = time.monotonic()
        self.timer = None
        self.cache = None
        self.cache_schluessel = None
        self.bewegung = True
        self.sichtbar = True
        self.anim_breite = None     # rechts davon liegt die Bedienleiste
        self.connect("draw", self._zeichnen)
        self.connect("map", lambda *_: self._pruefen())
        self.connect("unmap", lambda *_: self._pruefen())

    def setze(self, bewegung=None, sichtbar=None):
        if bewegung is not None:
            self.bewegung = bewegung
        if sichtbar is not None:
            self.sichtbar = sichtbar
        self._pruefen()
        self.queue_draw()

    def leiste_bei(self, x):
        x = max(200, int(x) - 10)
        if x != self.anim_breite:
            self.anim_breite = x
            self.queue_draw()

    def _pruefen(self):
        laufen = self.bewegung and self.sichtbar and self.get_mapped()
        if laufen and self.timer is None:
            self.timer = GLib.timeout_add(1000 // self.FPS, self._bild)
        elif not laufen and self.timer is not None:
            GLib.source_remove(self.timer)
            self.timer = None

    def _bild(self):
        """Nur neu zeichnen, was sich bewegt: Boden mit Querlinien, Würfel und Lichtstreifen."""
        A, H = self._breite(), self.get_allocated_height()
        hy = int(H * 0.42)
        self.queue_draw_area(0, hy, A, H - hy)
        self.queue_draw_area(0, 0, 100, H)
        sx = int(self._streifen(time.monotonic() - self.t0, A))
        alt, self.streifen_alt = getattr(self, "streifen_alt", sx), sx
        links = max(0, min(alt, sx) - 92)
        self.queue_draw_area(links, 0, max(0, min(A, max(alt, sx) + 92) - links), hy)
        return True

    @staticmethod
    def _streifen(t, A):
        return ((t / 7.0) % 1.4 - 0.2) * A

    def _breite(self):
        W = self.get_allocated_width()
        return min(W, self.anim_breite or W)

    def _geometrie(self, H):
        A = self._breite()
        return A, H * 0.42, A * 0.56      # bewegte Breite, Horizont, Fluchtpunkt

    def _statisch(self, W, H):
        s = self.get_window().create_similar_surface(cairo.CONTENT_COLOR_ALPHA, W, H)
        cr = cairo.Context(s)
        A, hy, vx = self._geometrie(H)
        # Leuchten hinter dem Horizont
        rg = cairo.RadialGradient(vx, hy, 0, vx, hy, A * 0.6)
        rg.add_color_stop_rgba(0, 0.06, 0.30, 0.55, 0.35)
        rg.add_color_stop_rgba(1, 0.06, 0.30, 0.55, 0.0)
        cr.push_group()
        cr.set_source(rg)
        cr.paint()
        cr.pop_group_to_source()
        rand = cairo.LinearGradient(0, 0, A, 0)      # zum rechten Rand hin ausblenden
        for pos, alpha in ((0, 0), (0.56, 1), (1, 0)):
            rand.add_color_stop_rgba(pos, 0, 0, 0, alpha)
        cr.mask(rand)
        # Fluchtlinien (stehen still)
        cr.set_line_width(1)
        for i in range(-24, 25):
            g = cairo.LinearGradient(0, hy, 0, H)
            g.add_color_stop_rgba(0, *CYAN, 0.0)
            g.add_color_stop_rgba(1, *CYAN, 0.22 * max(0.0, 1 - abs(i) / 24))
            cr.set_source(g)
            cr.move_to(vx + i * 7, hy)
            cr.line_to(vx + i * 70, H)
            cr.stroke()
        # Horizontlinie
        g = cairo.LinearGradient(0, 0, A, 0)
        for pos, alpha in ((0, 0), (0.56, 0.6), (1, 0)):
            g.add_color_stop_rgba(pos, *CYAN, alpha)
        cr.set_source(g)
        cr.rectangle(0, hy, A, 1)
        cr.fill()
        titel_zeichnen(self, cr, H)
        s.flush()
        return s

    def _zeichnen(self, w, cr):
        W, H = w.get_allocated_width(), w.get_allocated_height()
        schluessel = (W, H, self.anim_breite)
        if self.cache is None or self.cache_schluessel != schluessel:
            self.cache = self._statisch(W, H)
            self.cache_schluessel = schluessel
        cr.set_source_surface(self.cache, 0, 0)
        cr.paint()
        t = time.monotonic() - self.t0 if self.bewegung else 0.0
        A, hy, vx = self._geometrie(H)
        # Querlinien wandern auf den Betrachter zu
        cr.set_line_width(1)
        phase = (t * 0.6) % 1.0
        for k in range(12):
            z = k + 1 - phase
            if z <= 0.05:
                continue
            yy = hy + (H - hy) / z
            if yy > H:
                continue
            g = cairo.LinearGradient(0, 0, A, 0)
            g.add_color_stop_rgba(0, *CYAN, 0)
            g.add_color_stop_rgba(0.56, *CYAN, 0.30 / math.sqrt(z))
            g.add_color_stop_rgba(1, *CYAN, 0)
            cr.set_source(g)
            cr.move_to(0, yy)
            cr.line_to(A, yy)
            cr.stroke()
        # Lichtstreifen, der durchs Bild wandert
        sx = self._streifen(t, A)
        g = cairo.LinearGradient(sx - 90, 0, sx + 90, 0)
        g.add_color_stop_rgba(0, *CYAN, 0)
        g.add_color_stop_rgba(0.5, *CYAN, 0.07)
        g.add_color_stop_rgba(1, *CYAN, 0)
        cr.set_source(g)
        cr.rectangle(max(0, sx - 90), 0, min(A, sx + 90) - max(0, sx - 90), H)
        cr.fill()
        # zwei ineinander drehende Drahtwürfel
        self._wuerfel(cr, 48, H / 2, 24, t * 0.9, CYAN)
        self._wuerfel(cr, 48, H / 2, 12, -t * 1.4 + 0.6, MAGENTA)
        return False

    def _wuerfel(self, cr, cx, cy, groesse, winkel, farbe_):
        punkte = wuerfel_ecken(cx, cy, groesse, winkel)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        for breite, alpha in ((4.5, 0.15), (1.3, 0.95)):
            cr.set_line_width(breite)
            cr.set_source_rgba(*farbe_, alpha)
            for a, b in self.KANTEN:
                cr.move_to(*punkte[a])
                cr.line_to(*punkte[b])
            cr.stroke()


# ---------- Kopfbereich auf der GPU ----------
VERTEX_SHADER = b"""#version 330 core
void main() {
    vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
    gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);
}
"""

FRAGMENT_SHADER = b"""#version 330 core
out vec4 farbe;
uniform vec2 groesse;
uniform float zeit;
uniform float skala;
uniform sampler2D schrift;
uniform vec2 punkte[16];
const vec3 CYAN = vec3(0.0, 0.898, 1.0);
const vec3 MAGENTA = vec3(1.0, 0.24, 0.94);
const vec3 GRUND = vec3(0.0157, 0.0275, 0.0588);
const ivec2 KANTEN[12] = ivec2[12](KANTENLISTE);

float strecke(vec2 p, vec2 a, vec2 b) {
    vec2 pa = p - a, ba = b - a;
    float h = clamp(dot(pa, ba) / max(dot(ba, ba), 1e-4), 0.0, 1.0);
    return length(pa - ba * h);
}

float linie(float d) {
    return 1.0 - smoothstep(0.35 * skala, 1.1 * skala, d);
}

void main() {
    vec2 px = vec2(gl_FragCoord.x, groesse.y - gl_FragCoord.y);
    float W = groesse.x, H = groesse.y;
    float hy = H * 0.42, vx = W * 0.56;
    float quer = clamp(1.0 - abs(px.x / W - 0.56) / 0.56, 0.0, 1.0);
    vec3 col = GRUND;
    float r = length((px - vec2(vx, hy)) / vec2(W * 0.6, W * 0.6));
    col += vec3(0.06, 0.30, 0.55) * 0.35 * clamp(1.0 - r, 0.0, 1.0) * quer;
    col += CYAN * 0.6 * quer * linie(abs(px.y - hy));
    if (px.y > hy) {
        float t = (px.y - hy) / (H - hy);
        float abst = (7.0 + 63.0 * t) * skala;
        float i = (px.x - vx) / abst;
        float dv = abs(fract(i + 0.5) - 0.5) * abst;
        col += CYAN * 0.22 * t * clamp(1.0 - abs(i) / 24.0, 0.0, 1.0) * linie(dv);
        float z = (H - hy) / max(px.y - hy, 0.5);
        if (z < 12.0) {
            float f = fract(z + mod(zeit * 0.6, 1.0));
            float dh = min(f, 1.0 - f) * (H - hy) / (z * z);
            col += CYAN * (0.30 / sqrt(z)) * quer * linie(dh);
        }
    }
    float sx = (mod(zeit / 7.0, 1.4) - 0.2) * W;
    col += CYAN * 0.07 * max(0.0, 1.0 - abs(px.x - sx) / (90.0 * skala));
    vec4 tx = texture(schrift, px / groesse);
    col = col * (1.0 - tx.a) + tx.rgb;
    for (int w = 0; w < 2; w++) {
        float d = 1e9;
        for (int k = 0; k < 12; k++) {
            d = min(d, strecke(px, punkte[w * 8 + KANTEN[k].x], punkte[w * 8 + KANTEN[k].y]));
        }
        vec3 c = w == 0 ? CYAN : MAGENTA;
        col += c * (0.95 * linie(d - 0.3 * skala) + 0.22 * exp(-d / (3.0 * skala)));
    }
    farbe = vec4(min(col, vec3(1.0)), 1.0);
}
""".replace(b"KANTENLISTE", ", ".join(f"ivec2({a}, {b})" for a, b in Hologramm.KANTEN).encode())


class GL:
    """Die wenigen OpenGL-Funktionen, die der Kopfbereich braucht, direkt aus libGL (ohne PyOpenGL)."""
    VERTEX, FRAGMENT = 0x8B31, 0x8B30
    COMPILE_STATUS, LINK_STATUS = 0x8B81, 0x8B82
    TEXTURE_2D, TEXTURE0 = 0x0DE1, 0x84C0
    RGBA8, BGRA, UNSIGNED_BYTE = 0x8058, 0x80E1, 0x1401
    MIN_FILTER, MAG_FILTER, LINEAR = 0x2801, 0x2800, 0x2601
    WRAP_S, WRAP_T, CLAMP = 0x2802, 0x2803, 0x812F
    UNPACK_ALIGNMENT, UNPACK_ROW_LENGTH = 0x0CF5, 0x0CF2
    TRIANGLES, COLOR_BUFFER_BIT = 0x0004, 0x4000

    def __init__(self):
        lib = ctypes.CDLL("libGL.so.1")
        u, i, f, p = ctypes.c_uint, ctypes.c_int, ctypes.c_float, ctypes.c_void_p
        sig = {
            "glCreateShader": (u, [u]), "glShaderSource": (None, [u, i, p, p]),
            "glCompileShader": (None, [u]), "glGetShaderiv": (None, [u, u, p]),
            "glGetShaderInfoLog": (None, [u, i, p, ctypes.c_char_p]),
            "glCreateProgram": (u, []), "glAttachShader": (None, [u, u]), "glLinkProgram": (None, [u]),
            "glGetProgramiv": (None, [u, u, p]), "glGetProgramInfoLog": (None, [u, i, p, ctypes.c_char_p]),
            "glUseProgram": (None, [u]), "glDeleteShader": (None, [u]), "glDeleteProgram": (None, [u]),
            "glGetUniformLocation": (i, [u, ctypes.c_char_p]),
            "glUniform1f": (None, [i, f]), "glUniform2f": (None, [i, f, f]), "glUniform1i": (None, [i, i]),
            "glUniform2fv": (None, [i, i, p]),
            "glGenVertexArrays": (None, [i, p]), "glBindVertexArray": (None, [u]),
            "glDeleteVertexArrays": (None, [i, p]),
            "glGenTextures": (None, [i, p]), "glBindTexture": (None, [u, u]),
            "glDeleteTextures": (None, [i, p]), "glActiveTexture": (None, [u]),
            "glTexParameteri": (None, [u, u, i]), "glPixelStorei": (None, [u, i]),
            "glTexImage2D": (None, [u, i, i, i, i, i, u, u, p]),
            "glDrawArrays": (None, [u, i, i]), "glClearColor": (None, [f, f, f, f]),
            "glClear": (None, [u]),
        }
        for name, (rueck, args) in sig.items():
            fn = getattr(lib, name)
            fn.restype, fn.argtypes = rueck, args
            setattr(self, name[2:], fn)

    def shader(self, art, quelle):
        sh = self.CreateShader(art)
        q = ctypes.c_char_p(quelle)
        self.ShaderSource(sh, 1, ctypes.addressof(q), None)
        self.CompileShader(sh)
        ok = ctypes.c_int()
        self.GetShaderiv(sh, self.COMPILE_STATUS, ctypes.addressof(ok))
        if not ok.value:
            log = ctypes.create_string_buffer(4096)
            self.GetShaderInfoLog(sh, 4096, None, log)
            raise RuntimeError("Shader: " + log.value.decode(errors="replace"))
        return sh

    def programm(self, vs, fs):
        prog = self.CreateProgram()
        shs = [self.shader(self.VERTEX, vs), self.shader(self.FRAGMENT, fs)]
        for sh in shs:
            self.AttachShader(prog, sh)
        self.LinkProgram(prog)
        for sh in shs:
            self.DeleteShader(sh)
        ok = ctypes.c_int()
        self.GetProgramiv(prog, self.LINK_STATUS, ctypes.addressof(ok))
        if not ok.value:
            log = ctypes.create_string_buffer(4096)
            self.GetProgramInfoLog(prog, 4096, None, log)
            raise RuntimeError("Programm: " + log.value.decode(errors="replace"))
        return prog


class GLHologramm(Gtk.GLArea):
    """Kopfbereich als Fragment-Shader auf der Grafikkarte.

    Die CPU liefert pro Bild nur Zeit und 16 Würfelecken, alles andere rechnet die GPU.
    Die Schrift wird einmal mit Cairo gerendert und als Textur hochgeladen.
    Schlägt OpenGL fehl, ruft das Widget bei_fehler auf und wird durch die Cairo-Fassung ersetzt.
    """
    FPS = 30

    def __init__(self):
        super().__init__()
        self.set_required_version(3, 3)
        self.set_has_alpha(False)
        self.set_auto_render(False)
        self.set_size_request(-1, 92)
        self.gl = None
        self.prog = 0
        self.vao = ctypes.c_uint(0)
        self.tex = ctypes.c_uint(0)
        self.tex_groesse = None
        self.orte = {}
        self.t0 = time.monotonic()
        self.timer = None
        self.bewegung = True
        self.sichtbar = True
        self.bei_fehler = None
        self.kaputt = False
        self.connect("realize", self._realisieren)
        self.connect("unrealize", self._aufraeumen)
        self.connect("render", self._rendern)
        self.connect("map", lambda *_: self._pruefen())
        self.connect("unmap", lambda *_: self._pruefen())

    # gleiche Schnittstelle wie Hologramm
    def setze(self, bewegung=None, sichtbar=None):
        if bewegung is not None:
            self.bewegung = bewegung
        if sichtbar is not None:
            self.sichtbar = sichtbar
        self._pruefen()
        self.queue_render()

    def _pruefen(self):
        laufen = self.bewegung and self.sichtbar and self.get_mapped() and not self.kaputt
        if laufen and self.timer is None:
            self.timer = GLib.timeout_add(1000 // self.FPS, self._bild)
        elif not laufen and self.timer is not None:
            GLib.source_remove(self.timer)
            self.timer = None

    def _bild(self):
        self.queue_render()
        return True

    def _fehler(self, grund):
        if self.kaputt:
            return
        self.kaputt = True
        self._pruefen()
        print("Kopfbereich ohne GPU:", grund, file=sys.stderr)
        if self.bei_fehler:
            GLib.idle_add(self.bei_fehler)

    def _realisieren(self, *_):
        self.make_current()
        if self.get_error() is not None:
            self._fehler(self.get_error().message)
            return
        try:
            self.gl = GL()
            self.prog = self.gl.programm(VERTEX_SHADER, FRAGMENT_SHADER)
            self.gl.GenVertexArrays(1, ctypes.addressof(self.vao))
            self.gl.GenTextures(1, ctypes.addressof(self.tex))
            for name in ("groesse", "zeit", "skala", "schrift", "punkte"):
                self.orte[name] = self.gl.GetUniformLocation(self.prog, name.encode())
        except (OSError, AttributeError, RuntimeError) as e:
            self._fehler(e)

    def _aufraeumen(self, *_):
        if self.gl is None or self.kaputt:
            return
        self.make_current()
        if self.get_error() is not None:
            return
        self.gl.DeleteTextures(1, ctypes.addressof(self.tex))
        self.gl.DeleteVertexArrays(1, ctypes.addressof(self.vao))
        self.gl.DeleteProgram(self.prog)
        self.tex_groesse = None

    def _schrift_hochladen(self, W, H, skala):
        """Chromschrift einmal in eine Textur rendern (bei Größenänderung erneut)."""
        bw, bh = W * skala, H * skala
        fl = cairo.ImageSurface(cairo.FORMAT_ARGB32, bw, bh)
        cr = cairo.Context(fl)
        cr.scale(skala, skala)
        titel_zeichnen(self, cr, H)
        fl.flush()
        g = self.gl
        g.ActiveTexture(g.TEXTURE0)
        g.BindTexture(g.TEXTURE_2D, self.tex.value)
        for par, wert in ((g.MIN_FILTER, g.LINEAR), (g.MAG_FILTER, g.LINEAR),
                          (g.WRAP_S, g.CLAMP), (g.WRAP_T, g.CLAMP)):
            g.TexParameteri(g.TEXTURE_2D, par, wert)
        g.PixelStorei(g.UNPACK_ALIGNMENT, 4)
        g.PixelStorei(g.UNPACK_ROW_LENGTH, fl.get_stride() // 4)
        daten = fl.get_data()
        puffer = (ctypes.c_char * len(daten)).from_buffer(daten)
        g.TexImage2D(g.TEXTURE_2D, 0, g.RGBA8, bw, bh, 0, g.BGRA, g.UNSIGNED_BYTE, ctypes.addressof(puffer))
        g.PixelStorei(g.UNPACK_ROW_LENGTH, 0)
        del puffer
        self.tex_groesse = (W, H, skala)

    def _rendern(self, _area, _ctx):
        if self.kaputt or self.gl is None:
            return True
        try:
            W, H = self.get_allocated_width(), self.get_allocated_height()
            skala = self.get_scale_factor()
            g = self.gl
            if self.tex_groesse != (W, H, skala):
                self._schrift_hochladen(W, H, skala)
            t = time.monotonic() - self.t0 if self.bewegung else 0.0
            punkte = []
            for groesse, winkel in ((24, t * 0.9), (12, -t * 1.4 + 0.6)):
                punkte += wuerfel_ecken(48, H / 2, groesse, winkel)
            flach = (ctypes.c_float * 32)(*[c * skala for xy in punkte for c in xy])
            g.UseProgram(self.prog)
            g.Uniform2f(self.orte["groesse"], W * skala, H * skala)
            g.Uniform1f(self.orte["zeit"], t)
            g.Uniform1f(self.orte["skala"], float(skala))
            g.Uniform1i(self.orte["schrift"], 0)
            g.Uniform2fv(self.orte["punkte"], 16, ctypes.addressof(flach))
            g.ActiveTexture(g.TEXTURE0)
            g.BindTexture(g.TEXTURE_2D, self.tex.value)
            g.BindVertexArray(self.vao.value)
            g.DrawArrays(g.TRIANGLES, 0, 3)
            g.BindVertexArray(0)
            g.UseProgram(0)
        except Exception as e:  # noqa: BLE001
            self._fehler(e)
        return True


def wuerfel_ecken(cx, cy, groesse, winkel):
    """Perspektivisch projizierte Ecken eines gedrehten Würfels."""
    ca, sa = math.cos(winkel), math.sin(winkel)
    kx = 0.55 + 0.12 * math.sin(winkel * 0.7)
    cb, sb = math.cos(kx), math.sin(kx)
    punkte = []
    for x, y, z in Hologramm.ECKEN:
        x, z = x * ca + z * sa, -x * sa + z * ca
        y, z = y * cb - z * sb, y * sb + z * cb
        f = 3.2 / (z + 4.2)
        punkte.append((cx + x * groesse * f, cy + y * groesse * f))
    return punkte


def hologramm_erzeugen():
    """Standard ist Cairo. Die GPU-Fassung nur mit SYSMON_GL=1.

    Gemessen (GTK 3.24, X11, NVIDIA): Sobald eine GLArea im Fenster ist, setzt GTK das ganze Fenster
    über OpenGL zusammen und lädt jede neu gezeichnete Fläche als Textur hoch. Das kostete hier
    mehr als doppelt so viel CPU (35 % statt 16 %), als der Shader einspart.
    """
    if os.environ.get("SYSMON_GL") == "1":
        return GLHologramm()
    return Hologramm()


class Zeile:
    """Name, Wert und optional Balken in einer Zeile mit Tooltip."""

    def __init__(self, grid, reihe, name, tooltip, balken=True, maximum=100, gelb=70, rot=85,
                 umgekehrt=False):
        self.gelb, self.rot, self.umgekehrt = gelb, rot, umgekehrt
        self.name = Gtk.Label(label=name, xalign=0)
        self.name.get_style_context().add_class("name")
        self.name.set_width_chars(20)
        self.wert = Gtk.Label(xalign=1, width_chars=18)
        self.wert.get_style_context().add_class("wert")
        self.balken = Balken(maximum, gelb, rot, umgekehrt) if balken else None
        widgets = [self.name, self.wert]
        if self.balken:
            self.balken.set_hexpand(True)
            widgets.append(self.balken)
        for i, w in enumerate(widgets):
            w.set_tooltip_markup(tooltip)
            grid.attach(w, i, reihe, 1, 1)
        self._klasse = None
        self._text = None

    def setze(self, text, wert=None, gelb=None, rot=None):
        gelb = self.gelb if gelb is None else gelb
        rot = self.rot if rot is None else rot
        if text != self._text:
            self.wert.set_text(text)
            self._text = text
        k = farbe(wert, gelb, rot, self.umgekehrt) if wert is not None else None
        self._klasse = klasse_setzen(self.wert, k, self._klasse)
        if self.balken:
            self.balken.setze(wert, gelb, rot)


class Kachel(Gtk.Box):
    def __init__(self, name, tooltip, minimum, maximum, gelb, rot):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        ctx = self.get_style_context()
        ctx.add_class("karte")
        ctx.add_class("kachel")
        self.gelb, self.rot = gelb, rot
        self.wert = Gtk.Label(label="…")
        self.wert.get_style_context().add_class("gross")
        n = Gtk.Label(label=name.upper())
        n.get_style_context().add_class("grossname")
        self.verlauf = Verlauf(minimum, maximum, gelb, rot)
        self.verlauf.set_margin_top(4)
        self.pack_start(self.wert, False, False, 0)
        self.pack_start(n, False, False, 0)
        self.pack_start(self.verlauf, False, False, 0)
        self.set_tooltip_markup(tooltip)
        self._klasse = None
        self._text = None

    def setze(self, text, wert):
        if text != self._text:
            self.wert.set_text(text)
            self._text = text
        k = farbe(wert, self.gelb, self.rot) if wert is not None else None
        self._klasse = klasse_setzen(self.wert, k, self._klasse)


class Hinweis(Gtk.Window):
    """Eigenes Hinweisfenster statt Systembenachrichtigung: mit der Maus verschiebbar, merkt sich die Position.

    Warnungen (Stufe "critical") bleiben stehen, bis man sie schließt, alle anderen verschwinden nach 12 Sekunden.
    """
    POSITION = os.path.expanduser("~/.config/sysmon/hinweis-position.json")
    FARBE = {"critical": "rot", "normal": "gelb", "low": "gruen"}

    def __init__(self):
        super().__init__(title="Systemmonitor: Hinweis")
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_accept_focus(False)
        self.set_type_hint(Gdk.WindowTypeHint.UTILITY)
        self.set_default_size(440, -1)
        self.get_style_context().add_class("hinweisfenster")
        ev = Gtk.EventBox()
        ev.set_tooltip_text("Mit der Maus ziehen, um den Hinweis zu verschieben")
        ev.connect("button-press-event", self.ziehen)
        self.add(ev)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin=14)
        ev.add(box)
        kopf = Gtk.Box(spacing=8)
        self.titel = Gtk.Label(xalign=0)
        self.titel.get_style_context().add_class("wert")
        zu = Gtk.Button(label="Schließen")
        zu.connect("clicked", lambda *_: self.verstecken())
        kopf.pack_start(self.titel, True, True, 0)
        kopf.pack_start(zu, False, False, 0)
        self.text = Gtk.Label(xalign=0)
        self.text.set_line_wrap(True)
        self.text.set_max_width_chars(52)
        self.zeit = Gtk.Label(xalign=0)
        self.zeit.get_style_context().add_class("hinweis")
        box.pack_start(kopf, False, False, 0)
        box.pack_start(self.text, False, False, 0)
        box.pack_start(self.zeit, False, False, 0)
        self.timer = None
        self.merken_timer = None
        self._klasse = None
        self.connect("configure-event", self.bewegt)
        self.connect("delete-event", lambda *_: self.verstecken() or True)

    def ziehen(self, _w, e):
        if e.button == 1:
            self.begin_move_drag(e.button, int(e.x_root), int(e.y_root), e.time)
        return False

    def bewegt(self, *_):
        # Position erst nach dem Loslassen speichern (1 s Ruhe)
        if self.merken_timer:
            GLib.source_remove(self.merken_timer)
        self.merken_timer = GLib.timeout_add(1000, self.position_merken)
        return False

    def position_merken(self):
        self.merken_timer = None
        if self.get_visible():
            try:
                os.makedirs(os.path.dirname(self.POSITION), exist_ok=True)
                with open(self.POSITION, "w") as f:
                    json.dump(list(self.get_position()), f)
            except OSError:
                pass
        return False

    def position_laden(self):
        anzeige = Gdk.Display.get_default()
        try:
            with open(self.POSITION) as f:
                x, y = (int(v) for v in json.load(f))
            # nur verwenden, wenn die Stelle noch auf einem Bildschirm liegt
            for i in range(anzeige.get_n_monitors()):
                g = anzeige.get_monitor(i).get_geometry()
                if g.x <= x < g.x + g.width - 40 and g.y <= y < g.y + g.height - 40:
                    return x, y
        except (OSError, ValueError, TypeError):
            pass
        mon = anzeige.get_primary_monitor() or anzeige.get_monitor(0)
        g = mon.get_geometry()
        return g.x + g.width - 470, g.y + 50

    def zeigen(self, titel, text, stufe="normal"):
        k = self.FARBE.get(stufe, "gelb")
        if k != self._klasse:
            for w in (self, self.titel):
                ctx = w.get_style_context()
                if self._klasse:
                    ctx.remove_class(self._klasse)
                ctx.add_class(k)
            self._klasse = k
        self.titel.set_text(titel)
        self.text.set_text(text)
        self.zeit.set_text(GLib.DateTime.new_now_local().format("um %H:%M:%S Uhr") + "   (zum Verschieben ziehen)")
        if not self.get_visible():
            self.move(*self.position_laden())
        self.show_all()
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = None
        if stufe != "critical":
            self.timer = GLib.timeout_add_seconds(12, self.verstecken)

    def verstecken(self):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = None
        self.position_merken()
        self.hide()
        return False


# ---------- Messthread ----------
class Messung(threading.Thread):
    """Liest alle Sensoren im Hintergrund, damit langsame Quellen die Oberfläche nie blockieren.

    Akku und Lüfter laufen über ACPI/WMI des Mainboards und brauchen manchmal 30 ms und mehr,
    eine NVMe-Temperatur etwa 4 ms, die Prozessliste etwa 40 ms. Takt 250 ms:
      jedes Mal       CPU-Package (live, für den Mittelwert)
      alle 0,5 s      Kerne (coretemp liefert ohnehin nur einmal pro Sekunde Neues)
      jede Sekunde    Lüfter, Mainboard, WLAN, Grafiktakt
      alle 2 s        NVMe und (bei sichtbarem Fenster) Prozesse
      alle 30 s       Akku
    Das Hauptprogramm liest nur die fertigen Werte aus self.werte.
    """

    def __init__(self, sensoren, gpu):
        super().__init__(daemon=True)
        self.s, self.gpu = sensoren, gpu
        self.pkg = deque(maxlen=12)
        self.werte = {}
        self.prozesse_an = True
        self.stop = threading.Event()

    def run(self):
        for p in psutil.process_iter():
            try:
                p.cpu_percent()
            except psutil.Error:
                pass
        n, naechst = 0, time.monotonic()
        while not self.stop.is_set():
            jetzt = time.monotonic()
            try:
                self._runde(n, jetzt)
            except Exception:  # noqa: BLE001
                traceback.print_exc()
            n += 1
            naechst += TAKT_MS / 1000
            warte = naechst - time.monotonic()
            if warte < 0:           # zu langsam (z. B. nach dem Ruhezustand): nicht nachholen
                naechst, warte = time.monotonic(), 0
            self.stop.wait(warte)

    def _runde(self, n, jetzt):
        s, w = self.s, self.werte
        if s.pkg is not None:
            v = s.pkg.zahl(1000)
            if v is not None:
                self.pkg.append((jetzt, v))
        if n % 2 == 0:
            w["kerne"] = [d.zahl(1000) for _, d in s.kerne]
        if n % 4 == 0:
            w["luefter"] = [d.zahl() for _, _, d in s.luefter]
            for name in ("tcpu", "acpi", "wlan"):
                d = getattr(s, name)
                if d is not None:
                    w[name] = d.zahl(1000)
            if self.gpu is not None:
                w["gpu"] = self.gpu.zahl()
        if n % 8 == 1:
            w["nvme"] = [d.zahl(1000) for _, d in s.nvme]
        if n % 8 == 5 and self.prozesse_an:
            w["prozesse"] = self._prozesse()
        if s.akku and n % 120 == 3:
            w["akku"] = tuple(d.roh() for d in s.akku)

    @staticmethod
    def _prozesse():
        # CPU-Anteil für alle (eine Datei je Prozess), Name und Speicher nur für die obersten sechs
        liste = []
        for p in psutil.process_iter():
            try:
                liste.append((p.cpu_percent(), p.pid, p))
            except psutil.Error:
                pass
        top = []
        for cpu, _, p in heapq.nlargest(6, liste, key=lambda x: x[0]):
            try:
                top.append((cpu, p.name(), p.memory_info().rss))
            except psutil.Error:
                pass
        return top

    def pkg_mittel(self, jetzt):
        """Mittelwert der Package-Temperatur über die letzte Sekunde."""
        proben = [v for t, v in list(self.pkg) if t >= jetzt - 1.05]
        return sum(proben) / len(proben) if proben else None


# ---------- Hauptfenster ----------
class Monitor(Gtk.Window):
    def __init__(self):
        super().__init__(title="Systemmonitor")
        self.set_default_size(1180, 860)
        self.set_icon_name("utilities-system-monitor")
        self.get_style_context().add_class("haupt")
        self.maximize()
        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.einst = einstellungen_laden()
        self.sensoren = Sensoren()
        self.gpu = grafiktakt()
        self.messung = Messung(self.sensoren, self.gpu)
        self.n = 0
        self.sichtbar = True
        self.beendet = False
        self.t_cpu = None
        self.hinweis = None
        self._proc_namen = [None] * 6

        scroll = Gtk.ScrolledWindow()
        # nie breiter als das Fenster, bei Bedarf nur senkrecht scrollen
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.add(scroll)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=16)
        box.set_margin_top(6)
        scroll.add(box)

        # Kopf: Hologramm mit Bedienelementen darüber
        kopf = Gtk.Box(spacing=0)
        self.holo = hologramm_erzeugen()
        self.holo.set_hexpand(True)
        self.holo.bei_fehler = self._holo_ersetzen
        kopf.pack_start(self.holo, True, True, 0)
        leiste = Gtk.Box(spacing=10, valign=Gtk.Align.CENTER)
        leiste.set_margin_end(4)
        h = Gtk.Label(label="Mauszeiger auf einen Wert halten, um ihn erklärt zu bekommen.", xalign=1)
        h.get_style_context().add_class("hinweis")
        leiste.pack_start(h, False, False, 6)
        self.bewegung = Gtk.ToggleButton(label="Bewegung")
        self.bewegung.set_tooltip_markup(T["bewegung"])
        self.bewegung.set_active(self.einst.get("bewegung", False))
        self.bewegung.connect("toggled", self.bewegung_geklickt)
        self.holo.setze(bewegung=self.bewegung.get_active())
        leiste.pack_start(self.bewegung, False, False, 0)
        knopf = Gtk.Button(label="btop öffnen")
        knopf.set_tooltip_markup(T["btop"])
        knopf.connect("clicked", self.btop)
        leiste.pack_start(knopf, False, False, 0)
        kopf.pack_start(leiste, False, False, 0)
        box.pack_start(kopf, False, False, 0)

        # Große Kennzahlen mit Verlauf
        kacheln = Gtk.Box(spacing=12, homogeneous=True)
        box.pack_start(kacheln, False, False, 0)
        self.kacheln = {}
        for key, name, tip, lo, hi, gelb, rot in (
                ("cpu", "CPU-Last", "cpu_last", 0, 100, 70, 90),
                ("ctemp", "CPU-Temperatur", "package", 30, 105, 70, 85),
                ("ram", "RAM belegt", "ram", 0, 100, 75, 90)):
            k = Kachel(name, T[tip], lo, hi, gelb, rot)
            kacheln.pack_start(k, True, True, 0)
            self.kacheln[key] = k

        spalten = Gtk.Box(spacing=12, homogeneous=True)
        box.pack_start(spalten, True, True, 0)
        # drei Spalten: Prozessor | RAM, Prozesse | Grafik, Laufwerke, Gehäuse
        links = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        mitte = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        rechts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        for sp in (links, mitte, rechts):
            spalten.pack_start(sp, True, True, 0)

        def abschnitt(spalte, titel, untertitel=""):
            karte = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            karte.get_style_context().add_class("karte")
            l = Gtk.Label(label=titel.upper(), xalign=0)
            l.get_style_context().add_class("titel")
            karte.pack_start(l, False, False, 0)
            if untertitel:
                u = Gtk.Label(label=untertitel, xalign=0)
                u.set_line_wrap(True)
                u.get_style_context().add_class("untertitel")
                karte.pack_start(u, False, False, 0)
            g = Gtk.Grid(column_spacing=14, row_spacing=7)
            karte.pack_start(g, False, False, 0)
            spalte.pack_start(karte, False, False, 0)
            return karte, g

        # CPU
        karte, g = abschnitt(links, "Prozessor", f"{prozessor()} · {psutil.cpu_count()} Threads")
        self.cpu = Zeile(g, 0, "Gesamtlast", T["cpu_last"], gelb=70, rot=90)
        self.load = Zeile(g, 1, "Lastdurchschnitt", T["load"], balken=False, gelb=70, rot=100)
        self.takt = Zeile(g, 2, "Takt", T["takt"], balken=False)
        self.pkg = Zeile(g, 3, "Temperatur Package", T["package"], maximum=105)
        self.kerne = []
        for i, (nr, d) in enumerate(self.sensoren.kerne):
            self.kerne.append((Zeile(g, 4 + i, f"Temperatur Kern {nr}", T["kern"].format(n=nr), maximum=105), d))
        tl = Gtk.Label(label="AUSLASTUNG JE THREAD", xalign=0)
        tl.get_style_context().add_class("grossname")
        tl.set_margin_top(10)
        karte.pack_start(tl, False, False, 0)
        self.threads = Saeulen(psutil.cpu_count() or 1)
        karte.pack_start(self.threads, False, False, 2)

        # RAM
        _, g = abschnitt(mitte, "Arbeitsspeicher")
        self.ram = Zeile(g, 0, "Belegt", T["ram"], gelb=75, rot=90)
        self.ramf = Zeile(g, 1, "Verfügbar", T["ram_frei"], balken=False, gelb=75, rot=90)
        self.cache = Zeile(g, 2, "Puffer und Cache", T["cache"], balken=False)
        self.swap = Zeile(g, 3, "Swap", T["swap"], gelb=30, rot=60)

        # Prozesse
        _, g = abschnitt(mitte, "Top-Prozesse", "sortiert nach CPU-Last")
        self.procs = []
        for i in range(6):
            n = Gtk.Label(xalign=0)
            c = Gtk.Label(xalign=1)
            m = Gtk.Label(xalign=1)
            for w in (n, c, m):
                w.get_style_context().add_class("wert")
            n.set_hexpand(True)
            n.set_ellipsize(Pango.EllipsizeMode.END)
            g.attach(n, 0, i, 1, 1)
            g.attach(c, 1, i, 1, 1)
            g.attach(m, 2, i, 1, 1)
            self.procs.append((n, c, m))

        self.gc = None
        if self.gpu:
            _, g = abschnitt(rechts, "Grafik", "Intel-Grafik")
            self.gc = Zeile(g, 0, "Grafiktakt", T["gpu_takt"], balken=False)

        # Laufwerke
        _, g = abschnitt(rechts, "Laufwerke")
        self.disks = {}
        r = 0
        for p in psutil.disk_partitions():
            if p.fstype in ("squashfs", "tmpfs", "overlay") or "/snap" in p.mountpoint \
                    or "/boot" in p.mountpoint or p.mountpoint in self.disks:
                continue
            self.disks[p.mountpoint] = Zeile(g, r, p.mountpoint, T["disk"].format(m=GLib.markup_escape_text(p.mountpoint)),
                                             gelb=80, rot=90)
            r += 1
        self.nvme = []
        for dev, d in self.sensoren.nvme:
            self.nvme.append((Zeile(g, r, f"SSD {dev} Temperatur", T["nvme"].format(n=dev), maximum=90,
                                    gelb=60, rot=70), d))
            r += 1

        # Gehäuse
        _, g = abschnitt(rechts, "Gehäuse, Lüfter und Akku")
        r = 0
        self.acpi = self.tcpu = self.wlan = None
        if self.sensoren.tcpu:
            self.tcpu = Zeile(g, r, "CPU (Mainboard)", T["tcpu"], maximum=105)
            r += 1
        if self.sensoren.acpi:
            self.acpi = Zeile(g, r, "Mainboard (ACPI)", T["acpi"], maximum=105)
            r += 1
        if self.sensoren.wlan:
            self.wlan = Zeile(g, r, "WLAN-Chip", T["wlan"], gelb=60, rot=75)
            r += 1
        self.fans = []
        for nr, name, d in self.sensoren.luefter:
            self.fans.append((nr, name, Zeile(g, r, name, T["fan"].format(name=name), maximum=7500,
                                              gelb=4500, rot=6500), d))
            r += 1
        self.akku = Zeile(g, r, "Akku", T["akku"], gelb=30, rot=15, umgekehrt=True) if self.sensoren.akku else None

        # CPU-Prozente beziehen sich auf den vorigen Aufruf
        psutil.cpu_percent(percpu=True)
        self.connect("window-state-event", self.fensterzustand)
        self.messung.start()
        self._sicher(self.laufwerke)
        # erste Anzeige, sobald der Messthread eine Runde geschafft hat
        GLib.timeout_add(600, self._erste_anzeige)

    # ----- Fenster -----
    def fensterzustand(self, _w, e):
        sichtbar = not (e.new_window_state & (Gdk.WindowState.ICONIFIED | Gdk.WindowState.WITHDRAWN))
        if sichtbar != self.sichtbar:
            self.sichtbar = sichtbar
            self.messung.prozesse_an = sichtbar
            self.holo.setze(sichtbar=sichtbar)
        return False

    def _holo_ersetzen(self):
        """OpenGL ging nicht: Kopfbereich mit Cairo zeichnen (gleiches Aussehen, mehr CPU)."""
        alt = self.holo
        eltern = alt.get_parent()
        neu = Hologramm()
        neu.set_hexpand(True)
        eltern.remove(alt)
        eltern.pack_start(neu, True, True, 0)
        eltern.reorder_child(neu, 0)
        neu.setze(bewegung=self.bewegung.get_active(), sichtbar=self.sichtbar)
        neu.show()
        self.holo = neu
        return False

    def bewegung_geklickt(self, b):
        self.holo.setze(bewegung=b.get_active())
        self.einst["bewegung"] = b.get_active()
        einstellungen_speichern(self.einst)

    def btop(self, *_):
        try:
            subprocess.Popen(["xfce4-terminal", "--title=btop", "--maximize", "--execute", "btop"])
        except OSError as e:
            self.meldung("btop lässt sich nicht öffnen", str(e), "normal")

    def meldung(self, titel, text, stufe="normal"):
        if self.hinweis is None:
            self.hinweis = Hinweis()
        self.hinweis.zeigen(titel, text, stufe)

    # ----- Takt -----
    @staticmethod
    def _sicher(f, *args):
        """Ein Fehler in einem Teil darf den Takt nicht anhalten (sonst friert die Anzeige ein)."""
        try:
            f(*args)
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    def _erste_anzeige(self):
        jetzt = time.monotonic()
        self._sicher(self.jede_sekunde, jetzt)
        self._sicher(self.alle_zwei_sekunden, jetzt)
        GLib.timeout_add(1000, self.takt_schlag)
        return False

    def takt_schlag(self):
        """Jede Sekunde: Anzeige aus den Werten des Messthreads.

        Alle Balken bekommen ihre neuen Ziele im selben Moment. So laufen ihre Animationen in denselben
        Bildern und der Bildschirm ruht den Rest der Sekunde (spart CPU in Programm, X-Server und Compositor).
        """
        if self.beendet:
            return False
        self.n += 1
        n, jetzt = self.n, time.monotonic()
        self._sicher(self.jede_sekunde, jetzt)
        if n % 2 == 0:
            self._sicher(self.alle_zwei_sekunden, jetzt)
        if n % 10 == 0 and self.sichtbar:
            self._sicher(self.laufwerke)
        return True

    def temps_anzeigen(self, jetzt):
        """CPU-Temperaturen: Package als Mittelwert der letzten Sekunde, Kerne direkt."""
        self.t_cpu = self.messung.pkg_mittel(jetzt)
        if self.t_cpu is not None:
            text = f"{de(self.t_cpu)} °C"
            self.pkg.setze(text, self.t_cpu)
            self.kacheln["ctemp"].setze(text, self.t_cpu)
        elif self.sensoren.pkg is not None:
            self.pkg.setze("nicht lesbar")
            self.kacheln["ctemp"].setze("?", None)
        for (z, _), v in zip(self.kerne, self.messung.werte.get("kerne", [])):
            if v is None:
                z.setze("nicht lesbar")
            else:
                z.setze(f"{v:.0f} °C", v)

    def jede_sekunde(self, jetzt):
        w = self.messung.werte
        self.temps_anzeigen(jetzt)
        if self.t_cpu is not None:
            self.kacheln["ctemp"].verlauf.neu(self.t_cpu)

        per = psutil.cpu_percent(percpu=True)
        ges = sum(per) / len(per)
        self.cpu.setze(f"{de(ges)} %", ges)
        self.kacheln["cpu"].setze(f"{ges:.0f} %", ges)
        self.kacheln["cpu"].verlauf.neu(ges)
        self.threads.setze(per)
        try:
            fr = psutil.cpu_freq(percpu=True)
        except (OSError, RuntimeError):
            fr = None
        if fr:
            mhz = [f.current for f in fr]
            self.takt.setze(f"{de(sum(mhz) / len(mhz) / 1000, 2)} GHz, max {de(max(mhz) / 1000, 1)}")

        for (_, _, zeile, _), wert in zip(self.fans, w.get("luefter", [])):
            zeile.setze("nicht lesbar" if wert is None else f"{wert:.0f} U/min", wert)

        for zeile, name in ((self.tcpu, "tcpu"), (self.acpi, "acpi"), (self.wlan, "wlan")):
            if zeile is not None and name in w:
                v = w[name]
                zeile.setze("nicht lesbar" if v is None else f"{v:.0f} °C", v)

        if self.gc and "gpu" in w:
            takt = w["gpu"]
            self.gc.setze("nicht lesbar" if takt is None else f"{takt:.0f} MHz")

        # RAM (billig, jede Sekunde für die Verlaufskurve)
        vm = psutil.virtual_memory()
        belegt = 100 - vm.available / vm.total * 100
        self.ram.setze(f"{gib(vm.total - vm.available)} / {gib(vm.total)}", belegt)
        self.kacheln["ram"].setze(f"{belegt:.0f} %", belegt)
        self.kacheln["ram"].verlauf.neu(belegt)
        self.ramf.setze(gib(vm.available), belegt)
        self.cache.setze(gib(vm.buffers + vm.cached))


    def alle_zwei_sekunden(self, jetzt):
        w = self.messung.werte
        for (z, _), v in zip(self.nvme, w.get("nvme", [])):
            if v is None:
                z.setze("nicht lesbar")
            else:
                z.setze(f"{v:.0f} °C", v)

        l1, l5, l15 = os.getloadavg()
        anzahl = psutil.cpu_count() or 1
        self.load.setze(f"{de(l1, 2)} / {de(l5, 2)} / {de(l15, 2)}", l1 / anzahl * 100)
        sw = psutil.swap_memory()
        self.swap.setze(f"{gib(sw.used)} / {gib(sw.total)}" if sw.total else "keiner", sw.percent if sw.total else None)

        if self.akku and "akku" in w:
            kap, st = w["akku"]
            try:
                prozent = float(kap)
            except (TypeError, ValueError):
                prozent = None
            zustand = {"Charging": "lädt", "Discharging": "Akkubetrieb", "Full": "voll",
                       "Not charging": "Netzteil"}.get(st, st or "?")
            if prozent is None:
                self.akku.setze("nicht lesbar")
            else:
                self.akku.setze(f"{prozent:.0f} % ({zustand})", prozent)

        if self.sichtbar and "prozesse" in w:
            self.prozesse_anzeigen(w["prozesse"])

    def laufwerke(self):
        for mp, z in self.disks.items():
            try:
                u = psutil.disk_usage(mp)
                z.setze(f"{gib(u.used)} / {gib(u.total)}", u.percent)
            except OSError:
                z.setze("nicht erreichbar")

    def prozesse_anzeigen(self, top):
        for i, (n, c, m) in enumerate(self.procs):
            if i >= len(top):
                for w in (n, c, m):
                    w.set_text("")
                continue
            cpu, name, rss = top[i]
            n.set_text(name)
            c.set_text(f"{de(cpu)} %")
            m.set_text(f"{rss / 1024**2:,.0f} MB".replace(",", "."))
            if self._proc_namen[i] != name:
                self._proc_namen[i] = name
                tip = T["proc"].format(name=GLib.markup_escape_text(name))
                for w in (n, c, m):
                    w.set_tooltip_markup(tip)

    # ----- Beenden -----
    def zuruecksetzen(self, *_):
        if self.beendet:
            return False
        self.beendet = True
        self.messung.stop.set()
        self.hide()
        if self.hinweis is not None:
            self.hinweis.hide()
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)
        Gtk.main_quit()
        return False


def main():
    sperre = open(os.path.join(GLib.get_user_runtime_dir(), "sysmon-gui.lock"), "w")
    try:
        fcntl.flock(sperre, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        # läuft schon: vorhandenes Fenster nach vorn holen
        try:
            subprocess.run(["wmctrl", "-a", "Systemmonitor"], timeout=5)
        except (OSError, subprocess.SubprocessError):
            pass
        sys.exit(0)
    w = Monitor()
    w.connect("delete-event", w.zuruecksetzen)
    for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        GLib.unix_signal_add(GLib.PRIORITY_HIGH, sig, w.zuruecksetzen)
    w.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
