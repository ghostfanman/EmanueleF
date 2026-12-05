# EmanueleF

Ein Debian-13-Arbeitsplatz mit Cinnamon, den du direkt vom USB-Stick ausprobieren kannst. Das Anwendungsmenü sitzt unten links, geöffnete Programme stehen daneben und die Uhr findest du rechts. EmanueleF richtet sich an Menschen, die eine vertraute Desktop-Anordnung, die üblichen Büroprogramme und ein Terminal für Entwicklung und lokale KI auf demselben System haben möchten.

[**ISO herunterladen**](https://github.com/ghostfanman/EmanueleF/releases/latest) · [Build-Anleitung](docs/BUILD.md)

![EmanueleF mit Cinnamon, unterer Leiste und Installationssymbol](docs/cinnamon.jpg)

## Was du ausprobieren kannst

- **Alltag und Büro.** Firefox ESR, LibreOffice, Nemo, Dokumentenbetrachter und Druckverwaltung stehen im Anwendungsmenü bereit.
- **Hardware im Blick.** Der Systemmonitor zeigt CPU, RAM, Laufwerke und Prozesse. Auf ThinkPads zeigt er auch Akku, Temperaturen und Lüfterdrehzahl, sofern der Kernel diese Werte bereitstellt.
- **Entwicklung und lokale KI.** Codex und Ollama sind vorinstalliert. Codex braucht beim ersten Einsatz eine Anmeldung. Ollama lädt das gewählte Modell beim ersten Aufruf und kann es danach lokal ausführen. Für größere Modelle wie Qwen 3.5 mit 9 Milliarden Parametern sind 16 GB RAM ein sinnvoller Ausgangspunkt.
- **Ausprobieren und installieren.** Cinnamon startet vom USB-Stick. Der grafische Installer Calamares richtet den Arbeitsplatz auf der Festplatte ein. Über die erweiterten Startoptionen erreichst du außerdem den schlankeren Klassik-Desktop.

Die öffentliche ISO verwendet Firefox ESR als Standardbrowser. [Google Chrome](https://www.google.com/chrome/) und [Claude Code](https://code.claude.com/docs/en/setup) kannst du direkt beim jeweiligen Anbieter beziehen.

## Vom Download zum Desktop

1. Lade die ISO-Teile im [Release](https://github.com/ghostfanman/EmanueleF/releases/latest) herunter und füge sie nach der Anleitung dort zusammen. Prüfe anschließend die SHA-256-Summe.
2. Schreibe die fertige ISO mit einem Abbildschreiber auf einen USB-Stick mit mindestens **16 GB**. Der Inhalt des Sticks wird dabei überschrieben.
3. Starte den Rechner über sein Bootmenü vom USB-Stick. Beim ThinkPad L14 Gen 1 öffnet **F12** das Bootmenü.
4. Wähle **EmanueleF | Arbeitsplatz live starten**. Wenn du das System installieren möchtest, öffne **EmanueleF installieren** auf dem Desktop.

Du brauchst einen x86-64-PC mit BIOS oder UEFI. Für UEFI muss Secure Boot für dieses Abbild deaktiviert sein. Der Installer verlangt ein Laufwerk mit mindestens **28 GiB**. Der Live-Start des öffentlichen Abbilds wurde als virtuelles USB-Laufwerk im UEFI-Modus geprüft. Die Treiberunterstützung hängt vom jeweiligen Gerät ab.

## Rückmeldung

Beschreibe in einem [Issue](https://github.com/ghostfanman/EmanueleF/issues/new) dein Rechnermodell, die verwendete Version und den Schritt, bei dem etwas nicht wie erwartet funktioniert. Für eigene Builds findest du die Paketquellen und den Ablauf in der [Build-Anleitung](docs/BUILD.md).
