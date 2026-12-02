# Der Code der DoorCam, einfach erklärt

> **Hinweis:** Diese Erklärung wurde mit KI (Claude) erstellt. Sie ist nicht Teil der Begleitdokumentation der Vertiefungsarbeit, sondern soll Besuchern des Repos helfen, den Code zu verstehen.

Diese Seite erklärt, was im Code passiert. Man muss dafür nicht programmieren können.

## Das Ganze in einem Bild

Die DoorCam ist ein einziges Python-Programm, das auf dem Raspberry Pi läuft. Darin arbeiten mehrere kleine Helfer gleichzeitig, jeder mit einer eigenen Aufgabe:

```mermaid
flowchart LR
    K[Kamera] --> C[camera.py<br>holt laufend Bilder]
    C --> M[motion.py<br>erkennt Bewegung]
    C --> R[recorder.py<br>nimmt Videos auf]
    M --> R
    M --> N[notify.py<br>schickt Mail]
    A[away.py<br>Abwesend-Modus] --> N
    M --> S[screen.py<br>Display an/aus]
    R --> L[cleanup.py<br>löscht alte Videos]
    C --> W[app.py<br>Website]
    W --> B1[Browser am Handy/PC<br>mit Login]
    W --> B2[Display am Pi<br>ohne Login]
```

Man kann es sich wie eine kleine Firma vorstellen. `camera.py` steht den ganzen Tag am Fenster und macht Fotos. Die anderen Helfer schauen sich diese Fotos an: Einer prüft, ob sich etwas bewegt, einer filmt, einer schreibt Mails. `app.py` ist der Empfang, der Besuchern (dem Browser) die Bilder und Seiten zeigt.

| Datei | Aufgabe in einem Satz |
|---|---|
| `app.py` | Startet alles und stellt die Website bereit |
| `camera.py` | Liest laufend Bilder von der Kamera |
| `motion.py` | Vergleicht Bilder und erkennt Bewegung |
| `recorder.py` | Speichert Videos bei Bewegung oder auf Knopfdruck |
| `cleanup.py` | Löscht Videos, die älter als 24 Stunden sind |
| `away.py` | Merkt sich, ob der Abwesend-Modus an ist |
| `notify.py` | Schickt im Abwesend-Modus eine Mail mit Foto |
| `screen.py` | Schaltet das Licht des Displays an und aus |
| `auth.py` | Kümmert sich um den Login |
| `kiosk.py` | Öffnet auf dem Pi den Browser im Vollbild |
| `setup_env.py` | Erstellt beim Einrichten die Datei mit den Passwörtern |

## Wichtige Begriffe

| Begriff | Bedeutung |
|---|---|
| **Python** | Die Programmiersprache, in der alles geschrieben ist |
| **Modul / Datei** | Eine `.py`-Datei. Mit `import` holt sich eine Datei Werkzeuge aus einer anderen |
| **Funktion** | Ein benannter Ablauf, der mit `def` beginnt. Wie ein Rezept, das man mit seinem Namen aufrufen kann |
| **Klasse** | Eine Vorlage für ein „Ding“, das sich etwas merken kann, z.B. die Kamera |
| **Variable** | Ein Name für einen Wert, z.B. `camera` für die Kamera |
| **Thread** | Ein Helfer, der gleichzeitig mit den anderen arbeitet. So kann die Kamera Bilder holen, während die Website Seiten ausliefert |
| **Server** | Ein Programm, das auf Anfragen wartet und antwortet. Hier: die Website |
| **Route** | Eine Adresse der Website, z.B. `/recordings`. Jede Route hat eine Funktion, die die Antwort erzeugt |
| **GET / POST** | Zwei Arten von Anfragen. GET = „zeig mir etwas“, POST = „tu etwas“ (z.B. Knopf gedrückt) |
| **Template** | Eine HTML-Vorlage mit Lücken, die Python ausfüllt (Ordner `templates/`) |
| **Cookie** | Ein kleiner Zettel, den der Browser speichert. Daran erkennt die Website, dass man eingeloggt ist |
| **Hash** | Eine Art Fingerabdruck des Passworts. Daraus lässt sich das Passwort nicht zurückrechnen |
| **`.env`** | Eine Datei auf dem Pi mit Passwörtern und Einstellungen. Sie ist absichtlich nicht im Repo |
| **Log** | Ein Tagebuch des Programms: Was ist wann passiert? |
| **JSON** | Ein einfaches Textformat, um Daten zu übertragen, z.B. `{"motion": true}` |
| **MJPEG-Stream** | Viele JPEG-Bilder schnell nacheinander, die im Browser wie ein Video wirken |

---

## app.py: der Startpunkt und die Website

`app.py` ist die Datei, die gestartet wird. Sie macht zwei Dinge: Sie startet alle Helfer, und sie beantwortet die Anfragen der Browser.

### 1. Werkzeuge holen (Imports)

```python
import logging
import os
import time
from datetime import timedelta
from functools import wraps
```

Python bringt eine grosse Werkzeugkiste mit, die **Standardbibliothek**. Hier holt sich die Datei daraus:

- `logging`: um ins Log (Tagebuch) zu schreiben
- `os`: um Einstellungen und Dateipfade vom Betriebssystem zu lesen
- `time`: um zu warten, z.B. „0,1 Sekunden schlafen“
- `timedelta`: um eine Zeitdauer anzugeben, z.B. „30 Tage“
- `wraps`: ein Hilfsmittel für eigene Schutzregeln (siehe Abschnitt 6)

```python
from dotenv import load_dotenv
from flask import (Flask, Response, abort, flash, jsonify, redirect, render_template, request,
                   send_from_directory, url_for)
from flask_login import current_user, login_required
```

Das sind **Fremdpakete**, die zusätzlich installiert werden (siehe `requirements.txt`):

- `load_dotenv` liest die Datei `.env` mit den Passwörtern ein.
- **Flask** ist das Gerüst für die Website. Die einzelnen Teile:
  - `Flask` erstellt die Website
  - `Response` ist eine Antwort an den Browser
  - `abort` bricht mit einer Fehlermeldung ab (z.B. „Verboten“)
  - `flash` zeigt eine kurze Meldung auf der nächsten Seite
  - `jsonify` verpackt Daten als JSON
  - `redirect` schickt den Browser auf eine andere Seite
  - `render_template` füllt eine HTML-Vorlage aus
  - `request` ist die Anfrage, die gerade vom Browser kommt
  - `send_from_directory` schickt eine Datei aus einem Ordner
  - `url_for` baut die Adresse einer Seite
- **Flask-Login** kümmert sich um den Login: `current_user` ist der Benutzer der aktuellen Anfrage, `login_required` ist ein Türsteher, der nur Eingeloggte durchlässt.

```python
from auth import bp as auth_bp, login_manager
from away import AwayMode
from camera import Camera
...
from screen import Screen
```

Hier holt sich `app.py` die **eigenen Helfer** aus den anderen Dateien des Projekts.

### 2. Einstellungen und Log vorbereiten

```python
load_dotenv(override=True)  # .env wins over old terminal variables
```

Liest die Datei `.env`. Danach kann das Programm z.B. mit `os.getenv("SECRET_KEY")` den geheimen Schlüssel abfragen. `override=True` heisst: Wenn es einen Wert doppelt gibt, gewinnt der aus der `.env`.

```python
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.StreamHandler(), logging.FileHandler("doorcam.log", encoding="utf-8")],
)
```

Richtet das Tagebuch ein:

- `level=logging.INFO`: Normale Meldungen werden aufgeschrieben, nicht nur Fehler.
- `format` und `datefmt`: Jede Zeile beginnt mit Datum und Uhrzeit, z.B. `2026-12-02 20:38:04 Screen off`.
- `handlers`: Das Tagebuch wird an zwei Orte geschrieben, auf den Bildschirm und in die Datei `doorcam.log`.

```python
logging.getLogger("werkzeug").setLevel(logging.WARNING)  # hide request lines
```

Flask würde sonst jede einzelne Anfrage ins Log schreiben, beim Livebild also viele Male pro Sekunde. Diese Zeile blendet das aus, damit nur Wichtiges im Log steht.

### 3. Der geheime Schlüssel

```python
secret = os.getenv("SECRET_KEY")
if not secret or secret == "change-me":
    raise RuntimeError("Set a real SECRET_KEY in .env")
```

Mit dem `SECRET_KEY` unterschreibt die Website das Login-Cookie, damit niemand es fälschen kann. Fehlt der Schlüssel oder steht noch der Platzhalter `change-me` drin, bricht das Programm **absichtlich** ab (`raise`). Lieber gar nicht starten als unsicher starten.

### 4. Die Website erstellen

```python
app = Flask(__name__)
app.config["SECRET_KEY"] = secret
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["REMEMBER_COOKIE_DURATION"] = timedelta(days=30)
app.config["REMEMBER_COOKIE_REFRESH_EACH_REQUEST"] = True
app.config["REMEMBER_COOKIE_SAMESITE"] = "Lax"
```

- `app = Flask(__name__)` erstellt die Website. Ab jetzt heisst sie im Code `app`.
- `SECRET_KEY` gibt der Website den geheimen Schlüssel.
- `SAMESITE = "Lax"`: Das Login-Cookie wird nicht mitgeschickt, wenn eine **fremde** Webseite versucht, im Hintergrund einen Knopf der DoorCam zu drücken. Das schützt vor einem Angriff namens CSRF.
- `REMEMBER_COOKIE_DURATION = 30 Tage`: Wer beim Login „Angemeldet bleiben“ ankreuzt, bleibt 30 Tage eingeloggt.
- `REFRESH_EACH_REQUEST = True`: Bei jedem Besuch beginnen die 30 Tage von vorne.

```python
login_manager.init_app(app)
app.register_blueprint(auth_bp)
```

Hängt den Login aus `auth.py` an die Website. Ein **Blueprint** ist ein Paket von Seiten aus einer anderen Datei, hier die Seiten `/login` und `/logout`.

### 5. Alle Helfer starten

```python
camera = Camera(os.getenv("CAMERA_SOURCE", "0"))
camera.start()
```

Erstellt die Kamera. Welche Kamera, steht in der `.env` unter `CAMERA_SOURCE`. Fehlt der Eintrag, wird `"0"` genommen, die erste Kamera des Computers. `start()` schickt den Kamera-Helfer los: Ab jetzt holt er im Hintergrund laufend Bilder.

```python
motion = MotionDetector(camera)
motion.start()
```

Der Bewegungsmelder bekommt die Kamera, damit er sich deren Bilder anschauen kann.

```python
recorder = Recorder(camera, motion)

cleanup = Cleanup()
cleanup.start()  # before recorder.start(), removes leftovers of old recordings

recorder.start()
```

Der Rekorder braucht die Kamera (für die Bilder) und den Bewegungsmelder (um zu wissen, wann er filmen soll). Die Reihenfolge ist wichtig: Zuerst räumt `cleanup` halbfertige Videos von einem früheren Absturz weg, **erst dann** beginnt der Rekorder. Sonst könnte das Aufräumen ein Video löschen, das gerade neu entsteht.

```python
away = AwayMode()

notifier = Notifier(camera, motion, away)
notifier.start()

screen = Screen(motion)
screen.start()
```

- `away` merkt sich, ob der Abwesend-Modus an ist.
- `notifier` schickt Mails. Er braucht die Kamera (für das Foto), den Bewegungsmelder (wann?) und den Abwesend-Modus (überhaupt?).
- `screen` schaltet das Display an und aus und braucht dafür nur den Bewegungsmelder.

### 6. Hilfsfunktionen

#### Das Livebild als Stream

```python
def generate_frames():
    while True:
        jpeg = camera.get_jpeg()
        if jpeg is None:
            time.sleep(0.1)
            continue

        yield (b"--frame\r\n"
               b"Content-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n")
        time.sleep(1 / 15)  # ~15 fps is enough
```

Diese Funktion liefert dem Browser endlos neue Bilder:

- `while True:` heisst „wiederhole für immer“.
- `camera.get_jpeg()` holt das neueste Bild als JPEG.
- Gibt es noch kein Bild (`None`), z.B. direkt nach dem Start, wartet sie 0,1 Sekunden und versucht es nochmal (`continue`).
- `yield` gibt ein Bild an den Browser weiter und macht danach weiter. Vor jedem Bild steht eine Trennzeile `--frame` und die Angabe „jetzt kommt ein JPEG“. So weiss der Browser, wo ein Bild aufhört und das nächste beginnt.
- `time.sleep(1 / 15)` wartet eine Fünfzehntelsekunde. Das ergibt etwa 15 Bilder pro Sekunde. Das reicht für ein flüssiges Bild und schont den Pi.

```python
def stream_response():
    return Response(generate_frames(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")
```

Verpackt den Bilderstrom in eine Antwort. `multipart/x-mixed-replace` sagt dem Browser: „Ersetze das Bild jedes Mal, wenn ein neues kommt.“ Darum reicht im HTML ein ganz normales `<img>`-Tag.

#### Kommt die Anfrage vom Display?

```python
def is_kiosk():
    """True for the browser on the Pi itself, the display has no login."""
    local = request.remote_addr == "127.0.0.1"
    own_host = request.host.split(":")[0] == "127.0.0.1"  # blocks DNS rebinding
    fetch_site = request.headers.get("Sec-Fetch-Site", "none")
    same_site = fetch_site in ("none", "same-origin")  # blocks other websites
    return local and own_host and same_site
```

Das Display am Pi soll ohne Login funktionieren, alle anderen Geräte brauchen einen Login. Diese Funktion prüft darum drei Dinge. Nur wenn **alle drei** stimmen, gilt die Anfrage als „vom Display“:

1. `local`: Kommt die Anfrage vom Pi selbst? `127.0.0.1` ist die Adresse, mit der ein Computer sich selbst anspricht. Diese Adresse kann ein anderes Gerät im WLAN nicht vortäuschen.
2. `own_host`: Wurde die Seite auch wirklich unter `127.0.0.1` aufgerufen? Das verhindert einen Trick, bei dem eine fremde Webseite ihren Namen auf die Adresse des Pi umbiegt („DNS Rebinding“).
3. `same_site`: Der Browser verrät mit `Sec-Fetch-Site`, woher eine Anfrage kommt. Erlaubt sind nur `none` (direkt eingetippt) und `same-origin` (von der DoorCam-Seite selbst). So kann eine fremde Webseite im Browser des Pi nichts auslösen.

```python
def local_only():
    if not is_kiosk():
        abort(403)
```

Für Seiten, die **nur** das Display sehen darf. Kommt die Anfrage nicht vom Display, antwortet die Website mit `403`, das heisst „Verboten“.

#### Eigener Türsteher: Login oder Display

```python
def login_or_kiosk(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if is_kiosk() or current_user.is_authenticated:
            return view(*args, **kwargs)
        return login_manager.unauthorized()
    return wrapper
```

Das ist ein **Decorator**, eine Art Türsteher, den man vor eine Seite stellt. Er lässt durch, wer **entweder** vom Display kommt **oder** eingeloggt ist (`is_authenticated`). Alle anderen schickt er zur Login-Seite (`unauthorized()`). `@wraps(view)` sorgt nur dafür, dass die Seite ihren Namen behält, damit Flask sie noch findet.

#### Schutz-Angaben für jede Antwort

```python
@app.after_request
def security_headers(response):
    response.headers["X-Frame-Options"] = "DENY"  # no embedding in other sites
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response
```

`@app.after_request` heisst: Diese Funktion läuft **nach jeder Anfrage**, kurz bevor die Antwort zum Browser geht. Sie hängt zwei Sicherheitshinweise an:

- `X-Frame-Options: DENY`: Andere Webseiten dürfen die DoorCam nicht unsichtbar in sich einbetten. Sonst könnte jemand Besucher dazu bringen, unbemerkt auf DoorCam-Knöpfe zu klicken.
- `X-Content-Type-Options: nosniff`: Der Browser soll nicht raten, was für eine Datei er bekommt, sondern der Angabe der Website glauben.

### 7. Die Seiten der Website (Routen)

Jede Route besteht aus drei Teilen: der **Adresse** (`@app.route(...)`), dem **Türsteher** (wer darf rein?) und der **Funktion**, die die Antwort erzeugt.

| Adresse | Wer darf | Was passiert |
|---|---|---|
| `/` | nur mit Login | Startseite mit Livebild |
| `/stream` | nur mit Login | Der Bilderstrom für die Startseite |
| `/status` | Login oder Display | Aktueller Zustand als JSON |
| `/away` | nur mit Login | Abwesend-Modus ein- oder ausschalten |
| `/recordings` | Login oder Display | Galerie der Aufnahmen |
| `/recordings/<name>` | Login oder Display | Ein einzelnes Video oder Standbild |
| `/recordings/<name>/delete` | nur mit Login | Aufnahme löschen |
| `/clip` | Login oder Display | Die letzten 60 Sekunden speichern |
| `/display` | nur Display | Die Vollbild-Seite für das Display |
| `/display/away` | nur Display | Abwesend-Modus **nur einschalten** |
| `/display/wake` | nur Display | Display wurde berührt |
| `/display/stream` | nur Display | Der Bilderstrom für das Display |

#### Startseite

```python
@app.route("/")
@login_required
def index():
    return render_template("index.html", clip_seconds=recorder.clip_seconds, away_on=away.is_on())
```

Füllt die Vorlage `index.html` aus. Sie bekommt zwei Werte mit: wie viele Sekunden der „Speichern“-Knopf sichert (für die Beschriftung) und ob der Abwesend-Modus an ist (damit der Knopf „einschalten“ oder „ausschalten“ heisst).

#### Livebild

```python
@app.route("/stream")
@login_required
def stream():
    return stream_response()
```

Liefert den Bilderstrom aus Abschnitt 6, aber nur an Eingeloggte. Ohne diesen Türsteher könnte jeder im WLAN das Kamerabild direkt über diese Adresse anschauen.

#### Status

```python
@app.route("/status")
@login_or_kiosk
def status():
    return jsonify(motion=motion.active, away=away.status(), screen=screen.is_on)
```

Die Seiten im Browser fragen diese Adresse jede Sekunde ab. Die Antwort sieht z.B. so aus: `{"motion": true, "away": {...}, "screen": true}`. Damit zeigt die Website „Bewegung erkannt“ oder den Countdown des Abwesend-Modus an, ohne die ganze Seite neu zu laden.

#### Abwesend-Modus schalten

```python
@app.route("/away", methods=["POST"])
@login_required  # only the website, not the display
def set_away():
    if request.form.get("on") == "1":
        away.turn_on()
        flash(f"Abwesend-Modus startet in {away.delay} s")
    else:
        away.turn_off()
        flash("Abwesend-Modus ausgeschaltet")
    return redirect(url_for("index"))
```

- `methods=["POST"]`: Diese Adresse reagiert nur auf einen Knopfdruck, nicht auf blosses Aufrufen.
- Das Formular schickt `on=1` (einschalten) oder `on=0` (ausschalten) mit.
- `flash(...)` zeigt danach eine kurze Meldung an.
- `redirect(...)` schickt den Browser zurück zur Startseite.
- Nur mit Login, damit niemand am Display den Modus ausschalten kann.

#### Galerie

```python
@app.route("/recordings")
@login_or_kiosk
def recordings():
    return render_template("recordings.html", recordings=list_recordings(),
                           storage=storage_info(), kiosk=is_kiosk(),
                           retention_minutes=cleanup.retention_minutes)
```

Füllt die Galerie-Vorlage mit der Liste aller Aufnahmen, dem freien Speicherplatz und der Angabe, nach wie vielen Minuten gelöscht wird. `kiosk=is_kiosk()` sagt der Vorlage, ob sie gerade auf dem Display angezeigt wird. Dann blendet sie Download und Löschen aus und macht die Knöpfe grösser.

#### Ein Video oder Bild ausliefern

```python
@app.route("/recordings/<name>")
@login_or_kiosk
def recording_file(name):
    # only our own file names, blocks path traversal
    if not is_recording_file(name):
        abort(404)

    download = request.args.get("download") == "1"
    return send_from_directory(os.path.abspath(RECORDINGS_DIR), name, as_attachment=download)
```

- `<name>` ist ein Platzhalter: Bei `/recordings/2026-12-02_20-00-00.mp4` steht in `name` der Dateiname.
- `is_recording_file(name)` prüft, ob der Name genau wie eine DoorCam-Aufnahme aussieht (Datum, Uhrzeit, `.mp4` oder `.jpg`). Sonst gibt es `404` („nicht gefunden“). Das verhindert einen Angriff namens **Path Traversal**, bei dem jemand mit `../.env` versuchen würde, die Passwort-Datei abzurufen.
- `?download=1` am Ende der Adresse bedeutet „herunterladen statt abspielen“.
- `send_from_directory` schickt die Datei aus dem Aufnahmen-Ordner.

#### Löschen

```python
@app.route("/recordings/<name>/delete", methods=["POST"])
@login_required  # not on the display, only with login
def delete_file(name):
    if delete_recording(name):
        flash("Aufnahme gelöscht")
    else:
        flash("Aufnahme konnte nicht gelöscht werden")
    return redirect(url_for("recordings"))
```

Löscht eine Aufnahme und zeigt danach wieder die Galerie. Nur mit Login: Am Display kann man nichts löschen, damit niemand in der Wohnung Beweise entfernen kann.

#### Letzte 60 Sekunden speichern

```python
@app.route("/clip", methods=["POST"])
@login_or_kiosk
def save_clip():
    if recorder.save_clip():
        flash("Wird gespeichert, erscheint gleich unter Aufnahmen")
    else:
        flash("Speichern ist gerade nicht möglich")
    return redirect(url_for("display" if is_kiosk() else "index"))
```

Sagt dem Rekorder, dass er die letzten Sekunden speichern soll. Läuft schon ein Speichervorgang, lehnt er ab, und es kommt die zweite Meldung. Danach geht es zurück zur Seite, von der man kam: zum Display oder zur Startseite.

#### Die Display-Seiten

```python
@app.route("/display")
def display():
    local_only()
    return render_template("display.html", clip_seconds=recorder.clip_seconds)
```

Die Vollbild-Seite für das Display. `local_only()` steht als Erstes: Wer nicht das Display ist, bekommt „Verboten“.

```python
@app.route("/display/away", methods=["POST"])
def display_away_on():
    local_only()
    away.turn_on()  # display can only turn it on, off needs the login
    flash(f"Abwesend-Modus startet in {away.delay} s")
    return redirect(url_for("display"))
```

Am Display kann man den Abwesend-Modus **nur einschalten**. So kann man ihn beim Rausgehen an der Tür aktivieren. Ausschalten geht nur auf der Website mit Login, damit ein Einbrecher ihn am Display nicht abschalten kann.

```python
@app.route("/display/wake", methods=["POST"])
def display_wake():
    local_only()
    screen.wake()
    return "", 204
```

Wird das Display berührt, meldet die Seite das hierher. `screen.wake()` schaltet das Licht an und startet die Minute bis zum Ausschalten neu. `204` bedeutet „erledigt, aber ich schicke nichts zurück“.

```python
@app.route("/display/stream")
def display_stream():
    local_only()
    return stream_response()
```

Derselbe Bilderstrom wie `/stream`, aber für das Display ohne Login.

### 8. Programm starten

```python
if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=5000, threaded=True)
```

- `if __name__ == "__main__":` heisst: Nur wenn diese Datei direkt gestartet wird (`python app.py`), wird die Website eingeschaltet.
- `host`: Auf welcher Adresse die Website hört. `127.0.0.1` = nur auf diesem Computer (zum Entwickeln am PC). Auf dem Pi steht in der `.env` `0.0.0.0` = im ganzen Heimnetz erreichbar.
- `port=5000`: Die „Türnummer“ der Website. Darum lautet die Adresse `http://doorcam.local:5000`.
- `threaded=True`: Jeder Browser bekommt einen eigenen Helfer. Sonst würde ein offenes Livebild alle anderen Anfragen blockieren.
