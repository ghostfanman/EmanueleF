# EmanueleF bauen und pflegen

Die öffentliche Ausgabe enthält den Cinnamon-Arbeitsplatz und die Klassik-Ausgabe. Sie verwendet Firefox ESR und bringt Ollama ohne Modellgewichte mit. Der persönliche Build ohne Schalter enthält zusätzlich Chrome, Claude Code und das lokale Modell.

## USB-Stick erstellen

Verwende einen Stick mit mindestens 8 GB für die öffentliche Ausgabe oder 16 GB für den persönlichen Build. Unter Linux Mint öffnest du den USB-Abbildersteller, wählst das ISO und kontrollierst den Zielstick. Beim Schreiben wird der vorhandene Inhalt des Sticks gelöscht. Das Programm schreibt das Abbild auf das gesamte Gerät. Eine Dateiablage per Dateimanager erzeugt auf einem gewöhnlichen Stick kein startfähiges Medium.

Stecke den Stick in den Zielrechner, öffne dessen Bootmenü und wähle den USB-Eintrag. Das Medium ist für x86-64 mit BIOS oder UEFI bei deaktiviertem Secure Boot gebaut. Die zum Rechner passende Bootmenü-Taste zeigt häufig der Hersteller beim Einschalten an.

## Arbeitsplatz verwenden und installieren

Der erste Menüeintrag startet den Live-Arbeitsplatz. Unter „Erweiterte Optionen für EmanueleF“ findest du den grafischen Installer Calamares und die Klassik-Ausgabe. Im Installer wählst du Sprache, Tastatur, Ziellaufwerk, Partitionierung und dein Benutzerkonto. Der Installer verlangt ein Laufwerk mit mindestens 28 GiB. Für Programme, Aktualisierungen und eigene Dateien sind 32 GiB oder mehr sinnvoll. Kontrolliere vor der Bestätigung Laufwerk und Partitionsänderungen. Die Option zum Löschen des Laufwerks entfernt alle dort vorhandenen Daten. Nach Abschluss vom installierten Laufwerk neu starten.

Zum Arbeitsplatz gehören Nemo, Firefox ESR, Xfce-Terminal, LibreOffice, Mousepad, Atril, Ristretto, Druckverwaltung, Audioeinstellungen, NetworkManager und Synaptic. Die Installation verwendet die Debian-Paketquellen für Software und Sicherheitsaktualisierungen. WLAN, Audio, Grafik und Drucker setzen passende Treiber und gegebenenfalls Firmware für die Geräte voraus. Das Handbuch im Anwendungsmenü ist offline verfügbar.

Das Design heißt EmanueleF: dunkles Navy mit Glaseffekten, Akzente in Cyan und Violett, abgerundete Leiste und Menüs. Es besteht aus dem GTK- und Cinnamon-Theme `EmanueleF`, dem gleichnamigen Symbolthema auf Basis von Papirus Dark und dem Hintergrund `Arbeitsplatz.png`. Beim Start zeigt Plymouth das animierte EmanueleF-Logo, auch im Live-Modus. Unter Systemeinstellungen → Themen kannst du jedes Teil einzeln wechseln.

Die Leiste am unteren Bildschirmrand beginnt links mit dem Anwendungsmenü. Die Kategorien stehen neben der Programmliste. Rechts zeigt die Leiste Statussymbole und die Uhr. Unter „System“ öffnest du den Systemmonitor. Er zeigt Prozessor, Arbeitsspeicher, Laufwerke, Prozesse und verfügbare ThinkPad-Sensoren. Über „btop öffnen“ siehst du zusätzliche Prozess- und Netzwerkdaten im Terminal.

Im persönlichen Build stehen im Terminal `codex` und `claude` bereit. Beim ersten Aufruf kannst du dich mit deinem ChatGPT- bzw. Claude-Konto anmelden. Das Startupdate für vorhandene Arbeitsplatz-Installationen liegt unter `build/EmanueleF-Cinnamon-Update.tar.zst`. Entpacke es auf dem Zielrechner, führe im entpackten Ordner `sudo ./workstation-boot-update.sh` aus und starte neu. Das Update lädt Cinnamon aus den Debian-Paketquellen, falls es noch fehlt. Wenn LightDM deine bisherige Sitzung vorauswählt, kannst du am Anmeldebildschirm Cinnamon wählen.

Der persönliche Build enthält Ollama und das Modell `huihui_ai/qwen3.5-abliterated:9b`. Im öffentlichen Build lädt Ollama das Modell beim ersten Aufruf. Im Terminal öffnest du es mit `ollama run huihui_ai/qwen3.5-abliterated:9b`. Die vorinstallierte Variante ist für den CPU-Betrieb mit 16 GB RAM eingerichtet. Modellantworten entstehen lokal und brauchen kein Konto.

Bei einem regulären Start bleibt das GRUB-Menü verborgen. Drücke direkt nach dem Herstellerlogo `Esc`, um die Startauswahl zu öffnen. EmanueleF steht oben. Weitere Kernel und der Wiederherstellungsmodus stehen unter den erweiterten Optionen.

## Hardware und Internet

Beide Ausgaben verwenden bei der Installation, im Live-Modus und auf der Festplatte den generischen Debian-Kernel für x86-64. udev erkennt Geräte beim Start und beim Einstecken. Die Treiber für SATA, NVMe, USB, Ethernet, WLAN, Grafik, Audio und Eingabegeräte stehen zusammen mit den von Debian mitgelieferten Firmwarepaketen auf dem Medium. Die Startumgebung enthält die Treiber für den Zugriff auf das Installationsmedium und das Systemlaufwerk. Die Firmware für ältere Intel-PRO/Wireless-2100/2200-Adapter und ivtv-TV-Karten ist im Arbeitsplatz vorkonfiguriert. In Klassik brauchen diese beiden Pakete bei der Nachinstallation eine Lizenzbestätigung.

Im Arbeitsplatz wählst du dein WLAN am Netzwerksymbol in der Cinnamon-Leiste aus. In Klassik drückst du F7 und gibst im Terminal `nmtui` ein. Unter „Activate a connection“ wählst du das Netz und gibst das Passwort ein. NetworkManager verbindet sich über ein angeschlossenes Netzwerkkabel automatisch, wenn das Netz Adressen per DHCP vergibt. Auf der Installation bleiben gespeicherte WLAN-Verbindungen beim Neustart erhalten.

Für die Grafik stehen die freien Standardtreiber bereit, darunter AMDGPU, Radeon, Intel und Nouveau, dazu Mesa und die Xorg-Treiber. Unter „Hardwareübersicht“ im Cinnamon-Anwendungsmenü siehst du die erkannten Geräte und ihre Treiber. In Klassik öffnest du die Übersicht mit H bei der Laufwerksauswahl oder mit `fanizzae-hardware` im Terminal. Welche Grafikkarten und Treiber der Kernel erkannt hat, zeigt `lspci -nnk`. Mit `lsusb -t` prüfst du USB-Geräte und mit `nmcli device status` die Netzwerkverbindungen. Geräte, die spezielle Herstellerfirmware oder einen separaten Herstellertreiber verlangen, können weitere Pakete benötigen.

Auf der Festplatte prüft der Dienst `fanizzae-update-drivers` nach dem Start und täglich die signierten Debian-Paketquellen. Er aktualisiert den Kernel, Netzwerkkomponenten und Firmware sowie bei erkannter Grafik die installierten Grafikbibliotheken. Bei Grafikfirmware berücksichtigt er die erkannten Hersteller, auch bei zwei Grafikkarten. Neue Kernel werden beim nächsten regulären Neustart aktiv. Den letzten Lauf zeigt `journalctl -u fanizzae-update-drivers.service`.

## USB-ISO neu bauen

```bash
./build-usb.sh --public
(cd build && sha256sum -c EmanueleF-1.0-amd64.iso.sha256)
```

Der Aufruf `./build-usb.sh` baut die persönliche Ausgabe unter `build/FanizzaE-1.0-amd64.iso` und erzeugt das zugehörige Updatepaket.

Der erste Build prüft das Debian-Live-Abbild 13.8.0 anhand seiner SHA-512-Prüfsumme. Eine temporäre QEMU-VM baut beide Debian-Systeme und bezieht den Kernel, Mesa und Firmware aus Trixie und Trixie-Backports. Ein eigener Build-Schritt ergänzt Cinnamon auf dem Arbeitsplatz. APT prüft die signierten Paketlisten. Die VM verwendet 8 GiB Arbeitsspeicher und eine mitwachsende virtuelle Arbeitsplatte von 35 GiB. Dafür braucht der Build Internet, QEMU, curl, xorriso, GRUB mit BIOS- und UEFI-Unterstützung samt `grub-mkfont`, squashfs-tools, zstd, cpio, e2fsprogs, dpkg-deb, `glib-compile-schemas`, `gtk-update-icon-cache`, fontconfig, GCC mit X11-Headern und Xtst sowie Python mit Pillow und den Schriften DejaVu Sans und DejaVu Sans Mono.

Die Grafiken entstehen beim Build mit `workstation-art.py` aus `design/ki-kern.jpg` und der Schrift Orbitron (`design/fonts`, SIL Open Font License). Das Cinnamon-Theme leitet `workstation-cinnamon-theme.py` aus dem Standardtheme des Abbilds ab. Das Papirus-Paket aus Debian Trixie prüft der Build anhand seiner SHA-256-Summe.

Die fertigen Dateisysteme bleiben im Build-Cache. Um die Pakete für ein neues Medium erneut aus den Paketquellen zu holen, verwende eine neue Revisionskennung, etwa `FANIZZAE_HARDWARE_REVISION=2026-12-05 ./build-usb.sh`.

# FanizzaE Klassik 0.4

FanizzaE ist ein installierbares Linux-System für x86-64 mit Live-Modus. Klassik verwendet ein dunkles Lamellenmotiv und mintfarbene Akzente. Der Klassik-Desktop zeichnet seine Oberfläche direkt auf den Framebuffer. Netzwerk, Hardware-Erkennung und Treiberupdates kommen aus Debian.

## Festplatteninstallation

Boote das ISO von einer DVD oder einem als Image geschriebenen USB-Stick. Im Startmenü kannst du FanizzaE live ausprobieren oder **auf Festplatte installieren** wählen. Die Installation richtet eine ganze Festplatte neu ein und löscht deren vorhandene Daten. Der Installer berechnet den Mindestplatz aus der Systemgröße und zeigt ihn vor der Laufwerksauswahl an. Sie zeigt Laufwerksname, Größe und verfügbares Modell an. Zum Start der Partitionierung musst du den gewählten Laufwerksnamen nochmals bestätigen.

Die Installationsroutine erstellt eine GPT mit BIOS-Bootpartition, EFI-Systempartition und Ext4-Systempartition. Sie installiert Linux, den Desktop, Terminal, Firefox und GRUB. Nach der Erfolgsmeldung schaltest du den Rechner mit der Eingabetaste aus, entfernst das Medium und startest von der Festplatte. Das System unterstützt x86-64 mit BIOS oder UEFI bei deaktiviertem Secure Boot. Dual-Boot und die Installation in eine vorhandene Partition sind in dieser Version nicht vorgesehen.

Für einen Test in QEMU startet `./run.sh --install` das ISO und stellt eine eigene virtuelle Festplatte mit 8 GiB bereit. Wähle im Startmenü die Installation. Danach bootet `./run.sh --installed` die Datei `state/system.qcow2` ohne ISO. Das normale `./run.sh` startet weiterhin das Live-Medium mit separater Datendisk.

## Start in QEMU

```bash
./run.sh
```

QEMU startet das ISO mit 2 GiB RAM. Firefox nutzt das QEMU-Benutzernetzwerk. Mit `./run.sh --offline` bleibt die VM ohne Netzwerk. Beim ersten Start legt das Skript mit `mke2fs` die virtuelle Festplatte `state/data.img` an. Der Gast nutzt die Datei für sein Home-Verzeichnis. Das ISO kann neu gebaut werden, ohne gespeicherte Notizen zu verlieren.

Mit `./run.sh --ram` startest du ohne Datendisk. In diesem Modus geht die Notiz beim Ausschalten verloren. Für eine separate VM kannst du mit `FANIZZAE_DISK=/pfad/zur/disk.img ./run.sh` eine andere Datendatei wählen. F12 fährt die VM herunter. Beende sie, bevor du die Datendatei kopierst.

Mit F2 bis F5 wechselst du zwischen Arbeitsplatz, Dateien, Notizen und Systeminformationen. F6 speichert die Notiz. Du kannst dieselben Funktionen mit der Maus bedienen und das Fenster an der Titelleiste verschieben. Der Editor unterstützt einfache ASCII-Texte mit deutschem QWERTZ-Buchstabenlayout.

F7 öffnet das Terminal mit einer Shell. F8 öffnet Mozilla Firefox. Beide Programme laufen im Gast als Benutzer `fanizzae` ohne Root-Rechte. Mit F9 oder der Desktop-Schaltfläche kehrst du zur Programmauswahl zurück. Die Programme laufen dabei weiter. Firefox verwendet ein eigenes Profil im Gast. Das Terminal und Firefox nutzen `/home/fanizzae/.apps` als Arbeitsverzeichnis. Dieses Verzeichnis bleibt beim Neustart erhalten, wenn die Datendisk aktiv ist.

## ISO neu bauen

```bash
./build.sh
```

Das Skript verwendet denselben Hardware-Build wie das USB-Abbild. Die fertige Klassik-Ausgabe liegt in `build/FanizzaE-Klassik-0.4-amd64.iso`. Firefox ESR und die Treiber sind als Debian-Pakete installiert.
