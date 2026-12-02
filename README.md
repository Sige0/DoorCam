# DoorCam

Selbstgebaute Türkamera mit einem Raspberry Pi 5. Entstanden als Schulprojekt (Vertiefungsarbeit).

## Funktionen

- Livebild auf einem kleinen Display in der Wohnung, das bei Bewegung angeht und nach einer Minute ohne Bewegung wieder ausgeht
- Bewegungserkennung per Software (OpenCV), ohne PIR-Sensor
- Aufnahme bei Bewegung mit 5 s Vorlauf, dazu ein Standbild
- Manuell die letzten 60 s speichern, auf dem Display und auf der Website
- Website mit Login: Livebild, Galerie, Download und Löschen von Aufnahmen
- Aufnahmen werden nach 24 h automatisch gelöscht, bei wenig Speicher die ältesten zuerst
- Abwesend-Modus: Bei Bewegung kommt eine E-Mail mit Foto
- Alles bleibt lokal, keine Cloud. Es wird kein Ton aufgenommen

Wie der Code funktioniert, ist in [docs/code-erklaert.md](docs/code-erklaert.md) auch für Nicht-Programmierer erklärt.

## Hardware

- Raspberry Pi 5 mit Raspberry Pi OS (64-bit, Desktop)
- USB-Webcam Logitech C270
- Raspberry Pi Touch Display 2 (5")

## Installation auf dem Pi

```bash
sudo apt install -y ffmpeg
git clone https://github.com/Sige0/DoorCam.git
cd DoorCam
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python setup_env.py        # creates .env with SECRET_KEY and password hash
nano .env                  # camera path, mail settings, see .env.example
```

Als Dienst starten und Display einrichten:

```bash
sudo cp deploy/doorcam.service /etc/systemd/system/
sudo cp deploy/99-backlight.rules /etc/udev/rules.d/
sudo systemctl daemon-reload
sudo systemctl enable --now doorcam
mkdir -p ~/.config/autostart
cp deploy/doorcam-kiosk.desktop ~/.config/autostart/
sudo raspi-config nonint do_boot_behaviour B4   # desktop autologin
sudo reboot
```

Die Dateien in `deploy/` gehen vom Benutzer `admin` und vom Ordner `/home/admin/DoorCam` aus. Danach ist die Website im Heimnetz unter `http://doorcam.local:5000` erreichbar.

## Entwickeln am PC

Ohne C270 in der `.env` `CAMERA_SOURCE=0` (eingebaute Webcam) oder `CAMERA_SOURCE=test` (Testbild) setzen und `python app.py` starten.

## Sicherheit

- Nur für das Heimnetz gedacht: keine Portweiterleitung einrichten
- Passwörter und Zugangsdaten nur in der `.env`, die nicht im Repo liegt
- Das Display braucht keinen Login, ist aber nur vom Pi selbst aus erreichbar
- Nach 5 falschen Logins wird die IP für 5 Minuten gesperrt
