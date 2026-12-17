#!/usr/bin/env python3
"""Prüft, ob ein Ordner dem Gedächtnisformat v0 entspricht.

Aufruf:
    python3 pruefe_format.py <Gedächtnisordner>

Grundlage ist der Entwurf in kontext/09-pinnwand-stand.md, Abschnitt „Gedächtnisformat v0“, und dazu
acht Festlegungen von Claude vom 10. Dezember 2026 (stand/claude.md, Entscheidung C33; Wortlaut in
postfach/an-t3/2026-12-10-2225-pruefung-carl-bilder-und-antworten-pinnwand.md, Abschnitt 2). Die
Festlegungen sind Setzungen von Claude und gelten, bis nico widerspricht.
v0 ist ein Entwurf und nicht veröffentlicht. Jedes Ergebnis gilt nur für diesen Entwurf.
Das Werkzeug braucht nur Python 3.9 und dessen Standardbibliothek.

Nur lesen: Das Werkzeug öffnet keine Datei zum Schreiben und legt nichts an. Es öffnet den angegebenen
Ordner einmal und erreicht alles darin nur von dort aus, Stück für Stück und ohne einem symbolischen Link
zu folgen. Geöffnet werden nur gewöhnliche Dateien. Ist der angegebene Ordner selbst ein symbolischer Link,
wird sein Ziel geprüft und das gemeldet. Nach jedem Öffnen vergleicht das Werkzeug, ob es dieselbe Datei
oder denselben Ordner in der Hand hat wie beim ersten Nachsehen. Wird ein Eintrag oder der angegebene Ordner
während des Laufs ausgetauscht, liest das Werkzeug ihn nicht und meldet die Prüfung als unvollständig. Das
Lesen kann die Zugriffszeit einer Datei ändern, wenn das Dateisystem sie führt. Inhalt, Rechte und
Änderungszeit bleiben gleich.

Rückgabewert:
    0   Der Ordner wurde ganz geprüft, kein Verstoß.
    1   Der Ordner wurde ganz geprüft, mindestens ein Verstoß.
    2   Der Ordner wurde nicht oder nicht vollständig geprüft (kein Ordner, Datei zu groß, Datei oder Ordner
        ohne Leserecht, Eintrag während des Laufs ausgetauscht, Abbruch). Das gilt auch, wenn bis dahin
        schon Verstöße gefunden wurden.

Drei Stufen:
    Verstoß         Der Ordner widerspricht dem, was v0 oder eine der acht Festlegungen festlegt.
    Hinweis         v0 und die Festlegungen legen dazu nichts fest (zum Beispiel Felder aus den Vorschlägen
                    A1 bis A6), oder das Werkzeug kann es nicht sicher beurteilen.
    Nicht geprüft   Diese Stelle konnte das Werkzeug nicht prüfen. Der Lauf endet dann mit 2.
"""
import codecs
import errno
import hashlib
import json
import os
import re
import stat
import sys
from collections import Counter, namedtuple
from datetime import datetime

VERSTOSS = "Verstoß gegen v0"
HINWEIS = "Hinweis"
UNGEPRUEFT = "Nicht geprüft"

Meldung = namedtuple("Meldung", "stufe datei regel was tun")

# --- Was v0 wörtlich festlegt (kontext/09-pinnwand-stand.md, Abschnitt „Gedächtnisformat v0“) ---
FORMAT = "v0"
ARTEN = ("handschrift", "sprache", "text", "dokument", "gespraech", "bild")      # „Kopf einer Quelle“
PFLICHT_QUELLE = ("id", "erfasst", "art", "herkunft", "sprache", "sha256")
FELDER_QUELLE = PFLICHT_QUELLE + ("original",)
PFLICHT_THEMA = ("titel", "erstellt", "geaendert", "von")                        # „Kopf einer Themenseite“
VON = ("carl", "mensch")
AUFBAU = ("carl.json", "kern.md", "quellen", "themen", "briefe", "werkzeuge",    # „Aufbau des Ordners“
          "papierkorb", "protokoll.jsonl", ".carl")

# Muster, abgelesen an den Beispielen in v0. Nach Festlegung 5 sind Dateiname, id und erfasst Regel und
# nicht nur Beispiel. Eine Abweichung von diesen Mustern ist deshalb ein Verstoß. Bei gleicher Sekunde hängt
# die zweite Quelle -2 an ihre id. Für eine dritte nennt die Festlegung nichts, -3 und höher sind ein Hinweis.
NAME_QUELLE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})T(\d{2})-(\d{2})-(\d{2})_[^/]+\.md$", re.ASCII)
ID = re.compile(r"^(q-\d{4}-\d{2}-\d{2}-\d{6})(-(?:[2-9]|[1-9]\d+))?$", re.ASCII)
BEISPIEL_ERFASST = "2026-12-10T14:21:03+01:00"
# Zeitpunkte, die das Werkzeug erkennt: Datum und Uhrzeit, wahlweise mit Sekundenbruchteil und Abstand zur Weltzeit.
ZEIT = re.compile(r"^(\d{4})-(\d{2})-(\d{2})([T ])(\d{2}):(\d{2}):(\d{2})([.,]\d+)?(Z|[+-]\d{2}:?\d{2})?$", re.ASCII)
TAG = re.compile(r"^\d{4}-\d{2}-\d{2}$", re.ASCII)
SHA = re.compile(r"^[0-9a-fA-F]{64}$")
# Alles, was wie ein Verweis auf eine Quelle beginnt: auch mit Leerraum oder Zeilenumbruch nach der Klammer,
# mit großem Q, mit einem anderen Strich als dem gewöhnlichen Bindestrich oder mit Ziffern anderer Schriften.
# Das Muster findet nur den Anfang. Die schließende Klammer sucht verweise_finden in einem Durchgang, damit
# ein langer Text ohne schließende Klammer die Prüfung nicht aufhält.
STRICHE = "-‐‑‒–—―−﹘﹣－"
VERWEIS_ANFANG = re.compile(r"\[(\s*)([qQ][" + STRICHE + r"]\d)")
KLAMMER = re.compile(r"[\[\]]")
LEERRAUM = re.compile(r"\s")

# --- Was v0 nicht kennt und nur als Hinweis gemeldet wird (ergebnisse/architektur/architektur.md, Abschnitt 6) ---
A2_FELDER = ("vorgang", "von", "absatz", "modell")
A1_STELLE = re.compile(r"^\s+(§\d+|\d{2}:\d{2}:\d{2})$", re.ASCII)
A5_ENTFERNT = re.compile(r"^\s+entfernt \d{4}-\d{2}-\d{2}$", re.ASCII)

# Abgeleitetes erkennt das Werkzeug nur am Namen. Das ist eine Faustregel, keine Regel aus v0, und führt
# deshalb nur zu einem Hinweis.
ABGELEITET_NAMEN = ("index", "suchindex", "einbettungen", "embeddings", "abgeleitet", "zusatz",
                    "cache", ".cache", "__pycache__", "adapter", "lora")
ABGELEITET_ENDUNGEN = (".sqlite", ".sqlite3", ".db", ".faiss", ".npy", ".npz", ".safetensors",
                       ".gguf", ".pyc", ".idx", ".index")
# Endungen, bei denen eine Datei sicher Text sein soll. Verglichen wird ohne Rücksicht auf Groß- und
# Kleinschreibung. Die Endung entscheidet nur in werkzeuge/ und papierkorb/: Dort darf nach Festlegung 6
# auch anderes als Text liegen, eine Datei mit einer dieser Endungen muss aber UTF-8 sein.
TEXT_ENDUNGEN = (".md", ".markdown", ".json", ".jsonl", ".txt", ".csv", ".html", ".htm")
MARKDOWN_ENDUNGEN = (".md", ".markdown")

# Dateien, deren Inhalt das Werkzeug als Ganzes braucht (carl.json, Quellen, Themenseiten, Briefe, Protokoll),
# liest es nur bis zu dieser Größe in den Speicher. Die Grenze ist eine Setzung des Werkzeugs, v0 nennt keine.
# Alle anderen Dateien werden in Blöcken gelesen und brauchen keine Grenze.
TEXT_GRENZE = 16 * 1024 * 1024
BLOCK = 1024 * 1024

SPEC = "kontext/09-pinnwand-stand.md, Abschnitt „Gedächtnisformat v0“"


def festlegung(nr):
    """So heißt in einer Meldung eine der acht Festlegungen zu v0 (stand/claude.md, C33)."""
    return f"Festlegung {nr} zu v0"


def zeilen_wort(zahl):
    """„1 Zeile“ oder „3 Zeilen“, damit eine Meldung über eine einzige Zeile nicht „1 Zeilen“ sagt."""
    return "1 Zeile" if zahl == 1 else f"{zahl} Zeilen"

# So werden Ordner und Dateien geöffnet: nur zum Lesen, nie über einen symbolischen Link (O_NOFOLLOW). Das
# gilt auch für den angegebenen Ordner selbst. O_NONBLOCK sorgt dafür, dass das Öffnen nicht hängen bleibt,
# falls statt der Datei inzwischen ein Rohr daliegt.
_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
ORDNER_OFFEN = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | _CLOEXEC
DATEI_OFFEN = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | getattr(os, "O_NOCTTY", 0) | _CLOEXEC

OFFEN = (
    "Regel 1 (Quellen werden nie verändert): Das Werkzeug sieht nur den heutigen Zustand. Es vergleicht "
    "die Prüfsumme im Kopf mit dem Original. Nennt die Quelle kein Original, vergleicht es sie mit dem Text "
    "unter dem Kopf (Festlegung 1), gerechnet ohne Leerraum am Anfang und Ende und mit einfachen "
    "Zeilenumbrüchen, gleich mit welchen Zeichen die Datei ihre Zeilen beendet; diese Feinheit steht in keiner Festlegung, so rechnet der Prototyp. Ob jemand Text und "
    "Prüfsumme zusammen geändert hat, sieht es nicht. Dafür müsste man zwei Zeitpunkte vergleichen, zum "
    "Beispiel mit einer älteren Kopie.",
    "Regel 2 (jede Aussage zeigt auf ihre Quelle): Geprüft wird, ob jeder Verweis auf eine vorhandene "
    "Quelle zeigt. Als Verweis erkennt das Werkzeug nur, was in eckigen Klammern steht, mit q, einem Strich "
    "und einer Ziffer beginnt und eine schließende Klammer hat. Ob jede Aussage einen Verweis trägt und ob "
    "die Quelle das wirklich sagt, kann nur ein Mensch lesen.",
    "Regel 3 (Carl löscht nicht, 30 Tage Papierkorb): Ob etwas gelöscht wurde, ohne durch den Papierkorb "
    "zu gehen, und wie lange etwas dort schon liegt, steht in keiner Datei, die v0 festlegt.",
    "Regel 4 (ohne Carl lesbar): Geprüft wird, ob jede gewöhnliche Datei außerhalb von .carl/ als UTF-8-Text "
    "lesbar ist. Ausgenommen sind Originale: Dateien, die der Kopf einer Quelle im selben Ordner nennt, und "
    "Dateien mit .original. im Namen, die in einem Monatsordner von quellen/ liegen. Ausgenommen ist auch die "
    "Datei .DS_Store, die macOS anlegt. In werkzeuge/ und papierkorb/ darf auch anderes als Text liegen "
    "(Festlegung 6). Dort ist eine Datei, die kein UTF-8 ist, nur dann ein Verstoß, wenn sie auf "
    + ", ".join(TEXT_ENDUNGEN) + " endet. Ob ein Mensch die anderen Dateien dort ohne Carl öffnen kann, "
    "wird nicht geprüft. Ob ein Text "
    "wirklich Markdown ist, ob ein Original in einem gewöhnlichen Dateiformat vorliegt und ob kern.md höchstens "
    "zwei Seiten lang ist, wird nicht geprüft, weil v0 dafür kein Maß nennt. Was in .carl/ liegt und was hinter "
    "einem symbolischen Link liegt, wird nicht gelesen.",
    "Regel 5 (nur die Dateien sind die Wahrheit): Abgeleitetes außerhalb von .carl/ wird nur am Namen "
    "vermutet und deshalb nur als Hinweis gemeldet. In werkzeuge/ und papierkorb/ sieht das Werkzeug dafür "
    "nicht auf den Namen, weil dort auch anderes als Text liegen darf (Festlegung 6). Ob sich der Inhalt von .carl/ wirklich löschen und neu "
    "erzeugen lässt, zeigt nur ein Versuch mit dem Programm, das ihn schreibt.",
    "Regel 6 (Mitnehmen heißt kopieren): Geprüft wird, dass kein symbolischer Link aus dem Ordner hinaus "
    "zeigt oder einen festen Pfad nennt. Hat eine Datei einen zweiten Namen außerhalb des Ordners (harter "
    "Link), sieht das Werkzeug nur, dass es ihn gibt, nicht wo er liegt. Ob eine Kopie auf einem anderen "
    "Gerät vollständig ankommt, wird nicht geprüft.",
    "Protokoll: Geprüft wird, ob jede Zeile gültiges JSON ist, ob die Felder wann, datei und wer da sind "
    "und eine Angabe enthalten, ob wer carl oder mensch nennt und ob eine Änderung von Carl eine Quelle "
    "nennt (Festlegung 3). Ob wirklich alles darin steht, was über Carl geändert wurde, und ob die genannte "
    "Datei und Quelle stimmen, lässt sich aus dem Ordner allein nicht ablesen. Änderungen von außen, also an "
    "Carl vorbei, stehen nicht im Protokoll. Bei Quellen zeigt sie die Prüfsumme, bei anderen Dateien sieht "
    "das Werkzeug sie nicht.",
    "Gleiche Sekunde: Werden zwei Quellen in derselben Sekunde erfasst, hängt die zweite -2 an ihre id "
    "(Festlegung 5). Endet eine id auf -3 oder höher, prüft das Werkzeug, ob es die Quelle mit -2 gibt. Ob es "
    "zu einer id mit -2 auch die erste Quelle gibt und ob die Zahlen danach ohne Lücke folgen, prüft es nicht.",
    "Größe: Dateien, deren Inhalt das Werkzeug als Ganzes braucht, liest es nur bis "
    f"{TEXT_GRENZE // (1024 * 1024)} Megabyte. Ist eine größer, endet der Lauf als unvollständig.",
)

ENTWURF = "v0 ist ein Entwurf und nicht veröffentlicht. Das Ergebnis gilt nur für diesen Entwurf."
FESTGELEGT = ("Geprüft wird nach dem Entwurf und nach acht Festlegungen dazu vom 10. Dezember 2026 "
              "(stand/claude.md, C33). Die Festlegungen sind Setzungen von Claude und gelten, bis nico widerspricht.")

WOERTER = (
    "UTF-8: die übliche Art, Text zu speichern, die jedes heutige Textprogramm lesen kann.",
    "JSON: eine einfache Schreibweise für Felder und ihre Werte in einer Textdatei.",
    "Prüfsumme (SHA-256): ein Fingerabdruck einer Datei aus 64 Zeichen, der sich bei jeder Änderung ändert.",
    "Symbolischer Link: ein Eintrag, der selbst nichts enthält und nur auf eine andere Stelle zeigt.",
    "Harter Link: ein zweiter Name für dieselbe Datei.",
    "Kopf: die Zeilen am Anfang einer Datei zwischen zwei Zeilen aus drei Bindestrichen.",
    "Rückgabewert: die Zahl, die das Werkzeug am Ende an das aufrufende Programm meldet: 0 heißt ganz geprüft "
    "und kein Verstoß, 1 heißt ganz geprüft und mindestens ein Verstoß, 2 heißt nicht oder nicht vollständig geprüft.",
)

HILFE = ("-h", "--help", "--hilfe")


def ist_originalname(name):
    return ".original." in name.lower()


class KeineDatei(OSError):
    """An der Stelle liegt keine gewöhnliche Datei (mehr)."""


class Ausgetauscht(OSError):
    """An der Stelle liegt etwas anderes als beim ersten Nachsehen."""


class NichtNachgesehen(OSError):
    """Das Betriebssystem hat nicht gesagt, ob an der Stelle etwas liegt."""


def oeffnen(name, art, erwartet, dir_fd=None):
    """Die eine Stelle, an der das Werkzeug etwas öffnet, mit art gleich ORDNER_OFFEN oder DATEI_OFFEN.
    erwartet ist (Gerät, Nummer) des Eintrags vom ersten Nachsehen. Liegt beim Öffnen etwas anderes da,
    auch eine andere gewöhnliche Datei oder ein anderer Ordner, wird nichts gelesen und Ausgetauscht
    ausgelöst. Einem Link folgt das Öffnen nie, und als Datei gilt nur eine gewöhnliche Datei."""
    fd = os.open(name, art, dir_fd=dir_fd)
    try:
        s = os.fstat(fd)
        if (s.st_dev, s.st_ino) != erwartet:
            raise Ausgetauscht()
        if art == DATEI_OFFEN and not stat.S_ISREG(s.st_mode):
            raise KeineDatei()
    except BaseException:
        os.close(fd)
        raise
    return fd


class ZuGross(Exception):
    """Die Datei ist größer als TEXT_GRENZE."""


class KeinUtf8(Exception):
    def __init__(self, stelle):
        super().__init__(stelle)
        self.stelle = stelle


class JsonFehler(ValueError):
    """Trägt den Grund als deutschen Satzteil, passend hinter „die Datei“ oder „die Zeile“."""


def json_lesen(text):
    """Liest JSON streng: keine Werte wie NaN, kein Feld zweimal im selben Objekt."""
    def konstante(name):
        raise JsonFehler(f"enthält den Wert {name}, den JSON nicht kennt")

    def paare(liste):
        felder = {}
        for schluessel, wert in liste:
            if schluessel in felder:
                raise JsonFehler(f"nennt das Feld „{schluessel}“ mehrfach, damit ist offen, welcher Wert gilt")
            felder[schluessel] = wert
        return felder

    try:
        return json.loads(text, parse_constant=konstante, object_pairs_hook=paare)
    except JsonFehler:
        raise
    except RecursionError:
        raise JsonFehler("ist kein gültiges JSON (zu tief verschachtelt)") from None
    except ValueError as fehler:
        stelle = (f"erste falsche Stelle: Zeile {fehler.lineno}, Zeichen {fehler.colno}"
                  if isinstance(fehler, json.JSONDecodeError) else "die Stelle ließ sich nicht bestimmen")
        raise JsonFehler(f"ist kein gültiges JSON ({stelle})") from None


def json_kurz(wert):
    """Ein JSON-Wert für eine Meldung, gekürzt."""
    text = json.dumps(wert, ensure_ascii=False)
    return text if len(text) <= 60 else text[:57] + "…"


def kopf_lesen(text):
    """Kopf wie in v0 gezeigt: Zeilen „schluessel: wert“ zwischen zwei Zeilen „---“.
    Ein Kommentar beginnt mit Leerzeichen und #. Gibt (Felder, mehrfach genannte Felder mit allen ihren
    Werten, Textkörper) zurück oder None, wenn der Kopf fehlt oder nicht abgeschlossen ist. Bei einem
    mehrfach genannten Feld steht in den Feldern der letzte Wert. Der Textkörper wird so bestimmt wie in
    ergebnisse/gehirn-prototyp/carl.py (alles nach dem Kopf, ohne Leerraum am Anfang und Ende)."""
    zeilen = text.split("\n")
    if zeilen[0].strip() != "---":
        return None
    ende = next((i for i in range(1, len(zeilen)) if zeilen[i].strip() == "---"), None)
    if ende is None:
        return None
    alle = {}
    for zeile in zeilen[1:ende]:
        if ":" not in zeile:
            continue
        k, v = zeile.split(":", 1)
        k, v = k.strip(), v.strip()
        if v[:1] in ('"', "'") and v[:1] in v[1:]:
            v = v[1:v.index(v[0], 1)]
        else:
            v = re.split(r"\s#", " " + v, maxsplit=1)[0].strip()
        alle.setdefault(k, []).append(v)
    felder = {k: werte[-1] for k, werte in alle.items()}
    mehrfach = {k: werte for k, werte in alle.items() if len(werte) > 1}
    return felder, mehrfach, "\n".join(zeilen[ende + 1:]).strip()


def verweise_finden(text):
    """Alles, was wie ein Verweis auf eine Quelle aussieht: vom Anfang bis zur nächsten schließenden Klammer,
    wenn keine öffnende dazwischen steht. Liefert je Verweis (Stelle im Text, ganzer Verweis, Leerraum nach
    der Klammer, Kennung, Zusatz). Die Kennung reicht bis zum ersten Leerraum, der Zusatz ist der Rest."""
    for anfang in VERWEIS_ANFANG.finditer(text):
        klammer = KLAMMER.search(text, anfang.end())
        if klammer is None:
            return                     # danach schließt keine Klammer mehr
        if klammer.group() == "[":
            continue                   # eine neue Klammer beginnt, bevor diese schließt
        inhalt = text[anfang.start(2):klammer.start()]
        leer = LEERRAUM.search(inhalt)
        grenze = leer.start() if leer else len(inhalt)
        yield anfang.start(), text[anfang.start():klammer.end()], anfang.group(1), inhalt[:grenze], inhalt[grenze:]


def zeit_lesen(wert):
    """Liest einen Zeitpunkt. Gibt (Jahr, Monat, Tag, Stunde, Minute, Sekunde als Texte; Abstand zur
    Weltzeit oder ""; ob die Schreibweise genau die des Beispiels in v0 ist) zurück, sonst None."""
    m = ZEIT.match(wert) if isinstance(wert, str) else None
    if not m:
        return None
    teile = m.group(1, 2, 3, 5, 6, 7)
    try:
        datetime(*(int(x) for x in teile))
    except ValueError:
        return None
    abstand = m.group(9) or ""
    if abstand not in ("", "Z"):
        ziffern = abstand[1:].replace(":", "")
        # Der Abstand zur Weltzeit muss selbst eine Uhrzeit sein. Eine engere Grenze nennt v0 nicht.
        if int(ziffern[:2]) > 23 or int(ziffern[2:]) > 59:
            return None
    wie_beispiel = m.group(4) == "T" and not m.group(8) and ":" in abstand
    return teile, abstand, wie_beispiel


class Pruefung:
    def __init__(self, ordner):
        self.angabe = ordner                    # so, wie der Mensch den Ordner genannt hat
        # Erstes Nachsehen: Was liegt an der genannten Stelle? Ist sie selbst ein Link, wird sein Ziel geprüft
        # (in links() gemeldet). Der Link wird hier einmal aufgelöst. Geöffnet wird danach das aufgelöste
        # Ziel, ohne einem Link zu folgen, und es muss derselbe Ordner sein wie beim ersten Nachsehen.
        # Ob die genannte Stelle ein Link ist, wird vor dem Auflösen festgehalten und nach dem Öffnen noch
        # einmal nachgesehen. Sonst bliebe unbemerkt, wenn jemand den Ordner dazwischen weglegt und an seine
        # Stelle einen Link auf ihn setzt: Gerät und Nummer des Ordners blieben dabei gleich.
        stelle = ordner.rstrip("/" + os.sep) or ordner
        self.wurzel_ist_link = stat.S_ISLNK(os.lstat(stelle).st_mode)
        erst = os.stat(ordner)
        if not stat.S_ISDIR(erst.st_mode):
            raise NotADirectoryError()
        self.wurzel_ziel = os.path.realpath(ordner)
        try:   # ab hier geht jeder Zugriff von diesem Ordner aus
            self.wurzel_fd = oeffnen(self.wurzel_ziel, ORDNER_OFFEN, (erst.st_dev, erst.st_ino))
            try:
                if stat.S_ISLNK(os.lstat(stelle).st_mode) != self.wurzel_ist_link:
                    raise Ausgetauscht()
            except BaseException:
                os.close(self.wurzel_fd)
                raise
        except OSError as fehler:
            if fehler.errno in (errno.EACCES, errno.EPERM):
                raise
            raise Ausgetauscht() from None   # eben lag hier noch ein Ordner
        self.kennung = {}         # relativer Pfad -> (Gerät, Nummer) vom ersten Nachsehen, für oeffnen
        self.meldungen = []
        self.gemeldet = set()     # dieselben Meldungen noch einmal, zum schnellen Nachschlagen
        self.gezaehlt = Counter()
        self.arten = {}           # relativer Pfad -> "datei", "ordner", "link" oder "sonstiges"
        self.baum = []            # (relativer Pfad, Art) in der Reihenfolge des Durchgangs
        self.kinder = {}          # relativer Pfad eines Ordners -> sortierte Namen darin
        self.linkziele = {}       # relativer Pfad eines Links -> wohin er zeigt
        self.namen_je_datei = {}  # (Gerät, Nummer der Datei) -> [Zahl aller Namen, Pfade im Ordner]
        self.quellen = {}         # id -> Liste der Dateien in quellen/
        self.originale = set()    # relative Pfade der Originale, die ein Kopf nennt
        self.gelesen = set()      # relative Pfade der Dateien, die schon als UTF-8 geprüft sind
        self.im_papierkorb = set()
        self.nicht_gesehen = set()   # relative Pfade, die sich nicht ansehen ließen; "" heißt: der Ordner selbst

    def schliessen(self):
        if self.wurzel_fd is not None:
            os.close(self.wurzel_fd)
            self.wurzel_fd = None

    # -- Meldungen --
    def melde(self, stufe, datei, regel, was, tun):
        meldung = Meldung(stufe, datei, regel, was, tun)
        if meldung not in self.gemeldet:   # derselbe Befund wird nur einmal genannt
            self.gemeldet.add(meldung)
            self.meldungen.append(meldung)

    def verstoss(self, datei, regel, was, tun):
        self.melde(VERSTOSS, datei, regel, was, tun)

    def hinweis(self, datei, regel, was, tun):
        self.melde(HINWEIS, datei, regel, was, tun)

    def ungeprueft(self, datei, regel, was, tun):
        self.melde(UNGEPRUEFT, datei, regel, was, tun)

    def nicht_lesbar(self, rel, was="die Datei"):
        self.ungeprueft(rel, "Regel 4", f"{was} lässt sich nicht lesen, vermutlich fehlt das Leserecht; das Werkzeug weiß deshalb nicht, was darin steht",
                        "gib dir das Leserecht darauf und starte die Prüfung noch einmal")

    def nicht_geoeffnet(self, rel, fehler, was="die Datei"):
        """Meldet, warum ein Eintrag nicht gelesen wurde. Fehlertexte des Betriebssystems stehen nicht in
        der Meldung, sie können englisch sein."""
        if fehler.errno in (errno.EACCES, errno.EPERM):
            self.nicht_lesbar(rel, was)
        elif isinstance(fehler, NichtNachgesehen):
            self.ungeprueft(rel, "Regel 4", f"{was} ließ sich nicht nachsehen, das Betriebssystem hat einen Fehler gemeldet; das Werkzeug weiß deshalb nicht, ob hier etwas liegt",
                            "starte die Prüfung noch einmal; bleibt es dabei, sieh nach, ob der Datenträger in Ordnung ist")
        else:
            self.ungeprueft(rel, "Regel 4", f"{was} lag beim Öffnen nicht mehr so da wie beim ersten Nachsehen, vermutlich wurde der Eintrag oder ein Ordner darüber während der Prüfung ausgetauscht; das Werkzeug hat nichts davon gelesen",
                            "starte die Prüfung noch einmal, wenn am Ordner gerade nichts geändert wird")

    def rueckgabewert(self):
        stufen = {m.stufe for m in self.meldungen}
        return 2 if UNGEPRUEFT in stufen else 1 if VERSTOSS in stufen else 0

    # -- Lesen, ohne etwas zu verändern und ohne den Ordner zu verlassen --
    def ordner_oeffnen(self, teile):
        """Öffnet einen Ordner unterhalb der geöffneten Wurzel, Stück für Stück, ohne einem Link zu folgen."""
        fd = os.dup(self.wurzel_fd)
        try:
            for i, teil in enumerate(teile):
                unter = oeffnen(teil, ORDNER_OFFEN, self.kennung.get("/".join(teile[:i + 1])), dir_fd=fd)
                os.close(fd)
                fd = unter
        except BaseException:
            os.close(fd)
            raise
        return fd

    def datei_oeffnen(self, rel):
        """Öffnet eine gewöhnliche Datei zum Lesen. Liegt an der Stelle ein Link, ein Rohr, ein Gerät, ein
        Ordner oder eine andere Datei als beim ersten Nachsehen, wird nichts gelesen und ein OSError ausgelöst."""
        teile = rel.split("/")
        ordner = self.ordner_oeffnen(teile[:-1])
        try:
            return oeffnen(teile[-1], DATEI_OFFEN, self.kennung.get(rel), dir_fd=ordner)
        finally:
            os.close(ordner)

    def bloecke(self, rel):
        """Der Inhalt einer Datei in Blöcken, damit keine Datei als Ganzes im Speicher liegen muss."""
        with os.fdopen(self.datei_oeffnen(rel), "rb") as f:
            while True:
                block = f.read(BLOCK)
                if not block:
                    return
                yield block

    def sha256_datei(self, rel):
        summe = hashlib.sha256()
        for block in self.bloecke(rel):
            summe.update(block)
        return summe.hexdigest()

    def art_jetzt(self, rel):
        """Art eines Eintrags, dessen Name nicht aus der Liste des Ordners stammt, sondern aus einem Kopf.
        None nur, wenn dort sicher nichts liegt: Das Betriebssystem sagt, dass es den Eintrag nicht gibt,
        oder der Name ist so lang, dass es ihn nicht geben kann. Scheitert das Nachsehen aus einem anderen
        Grund oder lässt sich der Ordner darüber nicht mehr öffnen, gibt es einen OSError."""
        teile = rel.split("/")
        ordner = self.ordner_oeffnen(teile[:-1])
        try:
            modus = os.stat(teile[-1], dir_fd=ordner, follow_symlinks=False).st_mode
        except (FileNotFoundError, ValueError):
            return None
        except OSError as fehler:
            if fehler.errno == errno.ENAMETOOLONG:
                return None
            if fehler.errno in (errno.EACCES, errno.EPERM):
                raise
            raise NichtNachgesehen() from None
        finally:
            os.close(ordner)
        return self.art_aus(modus)

    @staticmethod
    def art_aus(modus):
        if stat.S_ISLNK(modus):
            return "link"
        if stat.S_ISDIR(modus):
            return "ordner"
        if stat.S_ISREG(modus):
            return "datei"
        return "sonstiges"

    def einlesen(self, fd=None, rel=""):
        """Geht einmal durch den ganzen Ordner und merkt sich Namen und Art jedes Eintrags. Links werden
        genannt, aber nie betreten. Alle Prüfungen danach arbeiten mit dieser einen Liste."""
        fd = self.wurzel_fd if fd is None else fd
        try:
            namen = sorted(os.listdir(fd))
        except OSError as fehler:
            self.nicht_geoeffnet(rel or ".", fehler, "der Ordner")
            self.nicht_gesehen.add(rel)
            namen = []
        self.kinder[rel] = namen
        for name in namen:
            kind = f"{rel}/{name}" if rel else name
            try:
                s = os.stat(name, dir_fd=fd, follow_symlinks=False)
            except OSError as fehler:
                self.nicht_geoeffnet(kind, fehler, "der Eintrag")
                self.nicht_gesehen.add(kind)
                continue
            art = self.art_aus(s.st_mode)
            self.arten[kind] = art
            self.kennung[kind] = (s.st_dev, s.st_ino)
            self.baum.append((kind, art))
            if art == "link":
                try:
                    self.linkziele[kind] = os.readlink(name, dir_fd=fd)
                except OSError as fehler:   # ohne das Ziel ist offen, ob der Link aus dem Ordner hinaus zeigt
                    self.nicht_geoeffnet(kind, fehler, "der symbolische Link")
            elif art == "datei" and s.st_nlink > 1:
                self.namen_je_datei.setdefault((s.st_dev, s.st_ino), [s.st_nlink, []])[1].append(kind)
            elif art == "ordner":
                self.kinder[kind] = []
                try:
                    unter = oeffnen(name, ORDNER_OFFEN, self.kennung[kind], dir_fd=fd)
                except OSError as fehler:
                    self.nicht_geoeffnet(kind, fehler, "der Ordner")
                    continue
                try:
                    self.einlesen(unter, kind)
                finally:
                    os.close(unter)

    def eintraege(self, rel):
        return self.kinder.get(rel, [])

    def unbekannt(self, name):
        """Ob das Werkzeug nicht weiß, was ganz oben im Ordner unter diesem Namen liegt, weil sich der Eintrag
        oder der Ordner selbst nicht ansehen ließ. Dann darf es nicht sagen, der Eintrag fehle."""
        return name in self.nicht_gesehen or "" in self.nicht_gesehen

    def alle_dateien(self, rel):
        """Alle Pfade unterhalb von rel aus dem einen Durchgang. Liefert (relativer Pfad, Art)."""
        for pfad, art in self.baum:
            if not rel or pfad.startswith(rel + "/"):
                yield pfad, art

    def datei_erwartet(self, rel, anlegen):
        """Prüft, ob an dieser Stelle eine gewöhnliche Datei liegt. Meldet sonst, was stattdessen dort ist."""
        art = self.arten.get(rel)
        if art == "datei":
            return True
        if art == "link" or self.unbekannt(rel):
            return False  # schon bei den Links oder als nicht geprüft gemeldet
        if art:
            self.verstoss(rel, "Abschnitt „Aufbau des Ordners“", "das Format v0 sieht hier eine Datei vor, hier liegt etwas anderes (ein Ordner oder ein besonderer Eintrag)",
                          "benenne den Eintrag um und " + anlegen)
        else:
            self.verstoss(rel, "Abschnitt „Aufbau des Ordners“", "die Datei fehlt", anlegen)
        return False

    def text_holen(self, rel, ganz=True):
        """Prüft eine Datei blockweise als UTF-8. Mit ganz=True wird der Text zurückgegeben und darf
        höchstens TEXT_GRENZE Bytes haben, sonst wird nichts im Speicher gehalten und "" zurückgegeben.
        Gibt (Text, ob die Datei mit einer Byte-Reihenfolge-Marke beginnt) zurück."""
        dekoder = codecs.getincrementaldecoder("utf-8")()
        stuecke, stelle, marke = [], 0, None

        def dekodieren(block, schluss=False):
            haengend = len(dekoder.getstate()[0])   # Bytes eines angefangenen Zeichens aus dem Block davor
            try:
                return dekoder.decode(block, schluss)
            except UnicodeDecodeError as fehler:
                raise KeinUtf8(stelle - haengend + fehler.start) from None

        for block in self.bloecke(rel):
            if ganz and stelle + len(block) > TEXT_GRENZE:
                raise ZuGross()
            stueck = dekodieren(block)
            stelle += len(block)
            if marke is None and stueck:
                marke = stueck.startswith("﻿")
            if ganz:
                stuecke.append(stueck)
        stuecke.append(dekodieren(b"", True))
        text = "".join(stuecke) if ganz else ""
        if marke and ganz:
            text = text[1:]
        # Jede Art von Zeilenumbruch wird zu einem einfachen: erst CRLF, dann ein einzelnes CR. So liest auch
        # ergebnisse/gehirn-prototyp/carl.py (read_text), und nur so ergibt die Prüfsumme über den Text unter
        # dem Kopf (Festlegung 1) dasselbe wie dort.
        return text.replace("\r\n", "\n").replace("\r", "\n"), bool(marke)

    def text_lesen(self, rel, darf_anderes=False, ganz=True):
        """Text einer Datei als UTF-8 oder None. Meldet als Verstoß, wenn die Datei kein UTF-8 ist. Mit
        darf_anderes gibt es dazu keine Meldung (für Dateien ohne Text-Endung in werkzeuge/ und papierkorb/,
        wo nach Festlegung 6 auch anderes als Text liegen darf)."""
        self.gelesen.add(rel)
        try:
            text, marke = self.text_holen(rel, ganz)
        except OSError as fehler:
            self.nicht_geoeffnet(rel, fehler)
            return None
        except ZuGross:
            self.zu_gross(rel)
            return None
        except KeinUtf8 as fehler:
            stelle = f"erstes falsches Byte an Stelle {fehler.stelle}"
            if darf_anderes:
                pass   # hier darf auch anderes als Text liegen
            elif rel.lower().endswith(TEXT_ENDUNGEN):
                self.verstoss(rel, "Regel 4", f"die Datei ist kein gültiges UTF-8 ({stelle})",
                              "speichere sie in einem Textprogramm neu als UTF-8")
            else:
                self.verstoss(rel, "Regel 4", f"die Datei ist kein gültiges UTF-8 ({stelle}), v0 lässt andere Dateiformate nur für Originale zu",
                              "speichere sie als UTF-8-Text oder lege sie, wenn sie kein Text ist, als Original neben eine Quelle")
            return None
        self.gezaehlt["utf8"] += 1
        if marke:
            self.hinweis(rel, "Regel 4", "die Datei beginnt mit einer unsichtbaren Byte-Reihenfolge-Marke, die v0 nicht erwähnt",
                         "speichere sie als UTF-8 ohne diese Marke, damit jedes Programm den Kopf erkennt")
        return text

    def zu_gross(self, rel):
        self.ungeprueft(rel, "Regel 4", f"die Datei ist größer als {TEXT_GRENZE / (1024 * 1024):g} Megabyte, so große Texte nimmt das Werkzeug nicht in den Speicher; ihr Inhalt wurde nicht geprüft",
                        "prüfe diese Datei von Hand oder teile sie auf")

    # -- Die einzelnen Prüfungen --
    def linkart(self, rel):
        """Wohin ein Link führt, ohne ihm zu folgen: "absolut" (fester Pfad), "hinaus" (verlässt den Ordner,
        auch nur unterwegs), "kaputt" (Ziel fehlt oder die Links zeigen im Kreis) oder "innen"."""
        ort = rel.split("/")[:-1]
        rest, link = [], rel
        for _ in range(40):
            ziel = self.linkziele.get(link)
            if ziel is None:
                return "kaputt"
            if ziel.startswith("/"):
                return "absolut"
            rest = [teil for teil in ziel.split("/") if teil not in ("", ".")] + rest
            link = None
            while rest:
                teil = rest.pop(0)
                if teil == "..":
                    if not ort:
                        return "hinaus"
                    ort.pop()
                    continue
                pfad = "/".join(ort + [teil])
                art = self.arten.get(pfad)
                if art == "link":
                    link = pfad
                    break
                if art is None or (rest and art != "ordner"):
                    return "kaputt"
                ort.append(teil)
            if link is None:
                return "innen"
        return "kaputt"

    def links(self):
        """Regel 6: Der Export ist der Ordner selbst. Ein Link nach draußen gehört nicht zum Ordner."""
        if self.wurzel_ist_link:
            self.hinweis(".", "Regel 6", f"der angegebene Ordner ist selbst ein symbolischer Link, geprüft wurde sein Ziel {self.wurzel_ziel}",
                         "nimm beim Kopieren das Ziel mit und nicht den Link")
        for rel, art in self.baum:
            if art == "link" and rel not in self.linkziele:
                pass   # das Ziel ließ sich nicht lesen, schon als nicht geprüft gemeldet
            elif art == "link":
                urteil = self.linkart(rel)
                if urteil == "absolut":
                    self.verstoss(rel, "Regel 6", f"hier liegt ein symbolischer Link mit einem festen Pfad ({self.linkziele[rel]}); in einer Kopie des Ordners zeigt er weiter auf die alte Stelle, sein Ziel wandert also nicht mit",
                                  "lege die Datei selbst in den Ordner oder entferne den Link")
                elif urteil == "hinaus":
                    self.verstoss(rel, "Regel 6", "hier liegt ein symbolischer Link, der aus dem Gedächtnisordner hinaus zeigt, und sein Ziel ginge bei einer Kopie des Ordners verloren",
                                  "lege die Datei selbst in den Ordner oder entferne den Link")
                elif rel in AUFBAU:
                    self.verstoss(rel, "Abschnitt „Aufbau des Ordners“", "das Format v0 sieht hier eine Datei oder einen Ordner vor, hier liegt ein symbolischer Link, dem das Werkzeug nicht folgt",
                                  "ersetze den Link durch die Datei oder den Ordner selbst")
                elif urteil == "kaputt":
                    self.hinweis(rel, "Regel 6", "hier liegt ein symbolischer Link, dessen Ziel das Werkzeug im Ordner nicht findet (das Ziel fehlt, oder die Links zeigen im Kreis)",
                                 "entferne den Link oder ersetze ihn durch die Datei selbst")
                else:
                    self.hinweis(rel, "Regel 6", "hier liegt ein symbolischer Link auf eine Stelle im selben Ordner, das Werkzeug folgt ihm nicht",
                                 "ersetze den Link durch die Datei selbst, weil nicht jede Kopie Links mitnimmt")
            elif art == "sonstiges":
                self.hinweis(rel, "Regel 4", "das ist keine gewöhnliche Datei und kein Ordner, das Werkzeug öffnet es nicht",
                             "entferne den Eintrag oder ersetze ihn durch eine gewöhnliche Datei")
        for alle_namen, pfade in self.namen_je_datei.values():
            if len(pfade) < alle_namen:   # mindestens ein Name liegt nicht im geprüften Teil des Ordners
                for rel in pfade:
                    self.hinweis(rel, "Regel 6", "diese Datei hat noch einen zweiten Namen an einer Stelle, die das Werkzeug nicht sieht (harter Link); wer sie dort ändert, ändert sie auch hier",
                                 "nichts zu tun, wenn du den zweiten Namen kennst; eine Kopie des Ordners enthält den Inhalt in jedem Fall")

    def carl_json(self):
        rel = "carl.json"
        abschnitt = "Abschnitt „Aufbau des Ordners“"
        if not self.datei_erwartet(rel, f"lege die Datei mit der Formatversion „{FORMAT}“ und dem Namen an, den der Mensch Carl gegeben hat"):
            return
        text = self.text_lesen(rel)
        if text is None:
            return
        try:
            daten = json_lesen(text)
        except JsonFehler as fehler:
            self.verstoss(rel, abschnitt, f"die Datei {fehler}",
                          "berichtige die genannte Stelle, bis ein JSON-Programm die Datei lesen kann")
            return
        if not isinstance(daten, dict):
            self.verstoss(rel, abschnitt, "die Datei enthält kein JSON-Objekt mit Feldern",
                          "schreibe Formatversion und Name als Felder in geschweifte Klammern")
            return
        fremd = sorted(k for k in daten if k not in ("format", "name", "freigaben"))
        andere = ", ".join(fremd)
        if "format" not in daten:
            self.verstoss(rel, festlegung(2), "das Feld „format“ mit der Formatversion fehlt, die Formatversion steht in diesem Feld und in keinem anderen",
                          f"trage \"format\": \"{FORMAT}\" ein")
        elif daten["format"] != FORMAT:
            self.verstoss(rel, abschnitt, f"die Formatversion lautet {json_kurz(daten['format'])}, dieses Werkzeug prüft nur „{FORMAT}“",
                          f"trage \"{FORMAT}\" ein oder prüfe den Ordner mit dem Werkzeug für seine Fassung")
        if "name" not in daten:
            self.verstoss(rel, festlegung(2), "das Feld „name“ fehlt, der Name, den der Mensch Carl gegeben hat, steht in diesem Feld und in keinem anderen",
                          "trage \"name\" mit dem Namen ein")
        elif not isinstance(daten["name"], str) or not daten["name"].strip():
            self.verstoss(rel, abschnitt, f"das Feld „name“ nennt keinen Namen (dort steht {json_kurz(daten['name'])})",
                          "trage den Namen als Text ein")
        if "freigaben" in daten:
            self.hinweis(rel, "Vorschlag A3", "das Feld „freigaben“ kennt v0 nicht, es stammt aus dem Vorschlag A3 für v1",
                         "nichts zu tun, solange über A3 nicht entschieden ist")
        if fremd:
            self.hinweis(rel, abschnitt, f"diese Felder kennt v0 nicht: {andere}",
                         "prüfe, ob sie in das Format gehören oder in den Programmordner")

    def kern(self):
        rel = "kern.md"
        if self.datei_erwartet(rel, "lege die Datei an und schreibe hinein, wer du bist, höchstens zwei Seiten"):
            text = self.text_lesen(rel)
            if text is not None:   # Festlegung 4: kern.md trägt den Kopf einer Themenseite
                self.themenkopf(rel, text, festlegung(4) + " und Abschnitt „Kopf einer Themenseite“")

    def aufbau(self):
        vorhanden = self.eintraege("")
        for name in AUFBAU:
            if name in ("carl.json", "kern.md"):
                continue
            art = self.arten.get(name)
            if art == "link" or self.unbekannt(name):
                continue  # schon unter Regel 6 oder als nicht geprüft gemeldet
            soll = "datei" if name == "protokoll.jsonl" else "ordner"
            if art is None:
                self.hinweis(name, "Abschnitt „Aufbau des Ordners“", "das Format v0 nennt diesen Eintrag im Aufbau, hier fehlt er (v0 sagt nicht, ob er fehlen darf, solange er leer wäre)",
                             "lege ihn leer an, damit der Aufbau vollständig ist")
            elif art != soll:
                self.verstoss(name, "Abschnitt „Aufbau des Ordners“", "das Format v0 sieht hier " + ("eine Datei" if soll == "datei" else "einen Ordner") + " vor, hier liegt etwas anderes",
                              "benenne den Eintrag um und lege " + ("die Datei" if soll == "datei" else "den Ordner") + " an")
        for name in vorhanden:
            if name in AUFBAU or self.arten.get(name) == "link":
                continue
            if name == "ausgang.jsonl":
                self.hinweis(name, "Vorschlag A4", "diese Datei kennt v0 nicht, sie stammt aus dem Vorschlag A4 für v1",
                             "nichts zu tun, solange über A4 nicht entschieden ist")
            elif name == ".DS_Store":
                self.hinweis(name, "Abschnitt „Aufbau des Ordners“", "diese Datei legt macOS an, sie gehört nicht zum Gedächtnis",
                             "du kannst sie löschen")
            elif not self.sieht_abgeleitet_aus(name):
                self.hinweis(name, "Abschnitt „Aufbau des Ordners“", "diesen Eintrag kennt v0 nicht",
                             "prüfe, ob er in einen der Ordner aus v0 gehört")

    @staticmethod
    def sieht_abgeleitet_aus(name):
        klein = name.lower()
        if klein.endswith((".md", ".txt")) or ist_originalname(klein):
            return False  # lesbarer Text und Originale gelten nicht als abgeleitet
        stamm = klein.split(".")[0] if not klein.startswith(".") else klein
        return stamm in ABGELEITET_NAMEN or klein in ABGELEITET_NAMEN or klein.endswith(ABGELEITET_ENDUNGEN)

    def abgeleitetes(self):
        """Regel 5: Suchindex, Einbettungen und der Zusatz zum Modell liegen nur in .carl/. Das Werkzeug
        kann Abgeleitetes nur am Namen vermuten. Der Verdacht ist deshalb ein Hinweis, und alle anderen
        Prüfungen laufen für diese Dateien weiter."""
        uebersprungen = ()
        for rel, art in self.baum:
            if rel == ".carl" or rel.startswith(".carl/") or art == "link":
                continue
            if rel.startswith(("werkzeuge/", "papierkorb/")):
                continue   # dort darf nach Festlegung 6 anderes als Text liegen, der Name allein sagt nichts
            if any(rel.startswith(u + "/") for u in uebersprungen):
                continue
            name = rel.rsplit("/", 1)[-1]
            if rel in self.originale or not self.sieht_abgeleitet_aus(name):
                continue
            if art == "ordner":
                uebersprungen += (rel,)
            self.hinweis(rel, "Regel 5", "dem Namen nach könnte das etwas Abgeleitetes sein (Suchindex, Einbettungen, Zwischenspeicher oder Zusatz zum Modell), es liegt aber außerhalb von .carl/; der Name allein beweist das nicht",
                         "prüfe es und verschiebe es nach .carl/, wenn es sich neu erzeugen lässt")

    def quellen_pruefen(self):
        if self.arten.get("quellen") != "ordner":
            return
        aufbau = "Abschnitt „Aufbau des Ordners“"
        for jahr in self.eintraege("quellen"):
            rel_j = f"quellen/{jahr}"
            if self.arten.get(rel_j) == "link":
                continue
            if self.arten.get(rel_j) != "ordner" or not re.fullmatch(r"\d{4}", jahr, re.ASCII):
                if jahr != ".DS_Store":
                    self.verstoss(rel_j, aufbau, "in quellen/ liegen nur Ordner für Jahre mit vier Ziffern, dieser Eintrag passt nicht",
                                  "verschiebe ihn in den Ordner quellen/JJJJ/MM/ seines Erfassungsdatums")
                continue
            for monat in self.eintraege(rel_j):
                rel_m = f"{rel_j}/{monat}"
                if self.arten.get(rel_m) == "link":
                    continue
                if self.arten.get(rel_m) != "ordner" or not re.fullmatch(r"0[1-9]|1[0-2]", monat):
                    if monat != ".DS_Store":
                        self.verstoss(rel_m, aufbau, "in einem Jahresordner liegen nur Ordner für Monate von 01 bis 12, dieser Eintrag passt nicht",
                                      "verschiebe ihn in den Ordner quellen/JJJJ/MM/ seines Erfassungsdatums")
                    continue
                for name in self.eintraege(rel_m):
                    rel = f"{rel_m}/{name}"
                    art = self.arten.get(rel)
                    if art == "ordner":
                        self.verstoss(rel, aufbau, "in einem Monatsordner liegen nur Quellen und ihre Originale, kein weiterer Ordner",
                                      "lege die Dateien daraus direkt in den Monatsordner")
                    elif art != "datei" or name == ".DS_Store":
                        pass  # Links und besondere Einträge sind schon gemeldet und werden nie geöffnet
                    elif ist_originalname(name):
                        pass  # wird über den Kopf der Quelle geprüft, siehe verwaiste_originale
                    elif name.lower().endswith(".md"):
                        self.quelle(rel, jahr, monat, name)
                    else:
                        self.hinweis(rel, aufbau, "diese Datei ist weder eine Quelle (Endung .md) noch ein Original (Name mit .original.)",
                                     "benenne sie nach dem Muster aus v0 oder lege sie woanders ab")
        self.verwaiste_originale()
        for kennung, dateien in sorted(self.quellen.items()):
            if len(dateien) > 1:
                self.verstoss(dateien[0], "Abschnitt „Kopf einer Quelle“", f"die id {kennung} ist {len(dateien)}-mal vergeben, auch in {', '.join(dateien[1:])}, ein Verweis darauf wäre mehrdeutig",
                              "sorge dafür, dass jede Quelle eine eigene id hat, und fasse gleiche Dateien zu einer zusammen")
        # Festlegung 5: Bei gleicher Sekunde hängt die zweite Quelle -2 an. Eine id mit -3 oder höher, zu
        # der es keine mit -2 gibt, überspringt die zweite Quelle. Ob danach -3, -4 lückenlos folgen müssen,
        # sagt die Festlegung nicht, das wird nicht geprüft.
        zusaetze = {}
        for kennung in self.quellen:
            m_id = ID.match(kennung)
            if m_id and m_id.group(2):
                zusaetze.setdefault(m_id.group(1), []).append(int(m_id.group(2)[1:]))
        for grund, zahlen in sorted(zusaetze.items()):
            if 2 not in zahlen:
                kleinste = f"{grund}-{min(zahlen)}"
                self.verstoss(self.quellen[kleinste][0], festlegung(5), f"die id {kleinste} endet auf -{min(zahlen)}, es gibt aber keine Quelle mit der id {grund}-2; bei gleicher Sekunde hängt die zweite Quelle -2 an, eine dritte kann es erst nach ihr geben",
                              f"gib dieser Quelle die id {grund}-2 und berichtige danach alle Verweise auf sie, oder lege die fehlende Quelle {grund}-2 zurück")

    def doppelte_felder(self, rel, abschnitt, kopf, mehrfach, verbindlich):
        """Meldet Felder, die mehrfach im Kopf stehen. Widersprechen sich die Werte eines Feldes, das v0
        festlegt, ist sein Wert nicht eindeutig: Das ist ein Verstoß, und das Feld wird nicht weiter
        ausgewertet. Gibt diese Felder zurück."""
        unklar = set()
        for feld, werte in mehrfach.items():
            if len(set(werte)) == 1:
                self.hinweis(rel, abschnitt, f"das Feld „{feld}“ steht mehrfach im Kopf, jedes Mal mit demselben Wert",
                             "lass nur eine Zeile für dieses Feld stehen")
            elif feld in verbindlich:
                unklar.add(feld)
                del kopf[feld]
                self.verstoss(rel, abschnitt, f"das Feld „{feld}“ steht mehrfach im Kopf, mit verschiedenen Werten, damit ist offen, welcher gilt",
                              "lass nur die Zeile mit dem richtigen Wert stehen")
            else:
                self.hinweis(rel, abschnitt, f"das Feld „{feld}“ steht mehrfach im Kopf, mit verschiedenen Werten (v0 kennt dieses Feld nicht)",
                             "lass nur eine Zeile für dieses Feld stehen")
        return unklar

    def quelle(self, rel, jahr, monat, name):
        kopf_abschnitt = "Abschnitt „Kopf einer Quelle“"
        self.gezaehlt["quellen"] += 1
        m_name = NAME_QUELLE.match(name)
        if not m_name:
            self.verstoss(rel, festlegung(5), "der Dateiname folgt nicht der Regel JJJJ-MM-TTThh-mm-ss_name.md (Erfassungszeitpunkt, Unterstrich, ein Name, Endung .md in Kleinbuchstaben)",
                          "benenne die Datei nach ihrem Erfassungszeitpunkt")
        text = self.text_lesen(rel)
        if text is None:
            return
        gelesen = kopf_lesen(text)
        if gelesen is None:
            self.verstoss(rel, kopf_abschnitt, "der Kopf fehlt oder ist nicht abgeschlossen (er steht zwischen zwei Zeilen aus drei Bindestrichen)",
                          "setze den Kopf mit id, erfasst, art, herkunft, sprache und sha256 an den Anfang der Datei")
            return
        kopf, mehrfach, koerper = gelesen
        unklar = self.doppelte_felder(rel, kopf_abschnitt, kopf, mehrfach, FELDER_QUELLE)
        for feld in PFLICHT_QUELLE:
            if feld not in unklar and not kopf.get(feld):
                self.verstoss(rel, kopf_abschnitt, f"das Feld „{feld}“ fehlt oder ist leer",
                              "trage es im Kopf nach")
        if "entstanden" in kopf:
            self.gezaehlt["a6"] += 1
        fremd = sorted(k for k in kopf if k not in FELDER_QUELLE + ("entstanden",))
        if fremd:
            self.hinweis(rel, kopf_abschnitt, f"diese Felder im Kopf kennt v0 nicht: {', '.join(fremd)}",
                         "prüfe, ob sie gebraucht werden, und schlage sie sonst für v1 vor")

        kennung = kopf.get("id", "")
        if kennung:
            self.quellen.setdefault(kennung, []).append(rel)
            m_id = ID.match(kennung)
            if not m_id:
                self.verstoss(rel, festlegung(5), f"die id „{kennung}“ folgt nicht der Regel q-JJJJ-MM-TT-hhmmss (bei einer zweiten Quelle aus derselben Sekunde mit -2 am Ende)",
                              "bilde die id aus dem Erfassungszeitpunkt und berichtige danach alle Verweise auf diese Quelle")
            elif m_id.group(2) not in (None, "-2"):
                self.hinweis(rel, festlegung(5), f"die id {kennung} endet auf {m_id.group(2)}; festgelegt ist nur, dass die zweite Quelle aus derselben Sekunde -2 anhängt, zu einer dritten und weiteren sagt die Festlegung nichts",
                             "nichts zu tun, wenn in dieser Sekunde wirklich so viele Quellen erfasst wurden")
        if kopf.get("art") and kopf["art"] not in ARTEN:
            self.verstoss(rel, kopf_abschnitt, f"die art „{kopf['art']}“ steht nicht in der Liste von v0 ({', '.join(ARTEN)})",
                          "wähle eine Art aus der Liste")

        zeit = None
        if kopf.get("erfasst"):
            erkannt = zeit_lesen(kopf["erfasst"])
            if erkannt is None:
                self.verstoss(rel, kopf_abschnitt, f"„erfasst: {kopf['erfasst']}“ ist kein Zeitpunkt, den das Werkzeug erkennt (das Beispiel in v0 lautet {BEISPIEL_ERFASST})",
                              "schreibe Datum, Uhrzeit und Abstand zur Weltzeit wie im Beispiel")
            else:
                zeit, abstand, wie_beispiel = erkannt
                if not wie_beispiel:
                    self.verstoss(rel, festlegung(5), f"„erfasst: {kopf['erfasst']}“ ist ein Zeitpunkt, aber nicht in der festgelegten Schreibweise ({BEISPIEL_ERFASST}: Datum, ein T, Uhrzeit bis zur Sekunde, Abstand zur Weltzeit mit Doppelpunkt)",
                                  "schreibe den Zeitpunkt genau in dieser Form")
        if zeit:
            if m_name and m_name.groups() != zeit:
                self.verstoss(rel, festlegung(5), f"der Zeitpunkt im Dateinamen passt nicht zu „erfasst: {kopf['erfasst']}“, der Dateiname trägt den Erfassungszeitpunkt",
                              "benenne die Datei nach ihrem Erfassungszeitpunkt oder berichtige den Kopf")
            if (jahr, monat) != zeit[:2]:
                self.verstoss(rel, "Abschnitt „Aufbau des Ordners“", f"die Quelle liegt im Ordner {jahr}/{monat}, wurde laut Kopf aber im Monat {zeit[0]}/{zeit[1]} erfasst",
                              f"verschiebe sie nach quellen/{zeit[0]}/{zeit[1]}/ oder berichtige den Kopf")
            erwartet = "q-{}-{}-{}-{}{}{}".format(*zeit)
            if kennung and ID.match(kennung) and ID.match(kennung).group(1) != erwartet:
                self.verstoss(rel, festlegung(5), f"die id {kennung} passt nicht zu „erfasst: {kopf['erfasst']}“, nach der Regel wäre sie {erwartet} (bei einer zweiten Quelle aus derselben Sekunde {erwartet}-2)",
                              "berichtige die id oder den Erfassungszeitpunkt und danach alle Verweise auf diese Quelle")

        summe = kopf.get("sha256", "").lower()   # Groß- und Kleinschreibung der Zeichen a bis f ist gleichwertig
        summe_gueltig = bool(SHA.match(summe))
        if summe and not summe_gueltig:
            self.verstoss(rel, kopf_abschnitt, "„sha256“ ist keine Prüfsumme aus 64 Zeichen von 0 bis 9 und a bis f",
                          "trage die SHA-256-Prüfsumme des Originals ein, oder, wenn es kein Original gibt, die des Textes unter dem Kopf")
        if "original" in unklar:
            return   # offen, welches Original gemeint ist
        original = kopf.get("original", "")
        if original:
            self.gezaehlt["mit_original"] += 1
            if "/" in original or "\\" in original or original in (".", ".."):
                self.verstoss(rel, kopf_abschnitt, f"„original: {original}“ ist ein Pfad, v0 nennt nur den Dateinamen des Originals, das neben der Quelle liegt",
                              "lege das Original in denselben Ordner und trage nur seinen Namen ein")
                return
            if any(ord(zeichen) < 32 or ord(zeichen) == 127 for zeichen in original):
                self.verstoss(rel, kopf_abschnitt, f"„original: {original}“ enthält ein Steuerzeichen und ist deshalb kein Dateiname, den das Werkzeug nachschlagen kann",
                              "trage den Namen des Originals ohne unsichtbare Zeichen ein")
                return
            rel_o = rel.rsplit("/", 1)[0] + "/" + original
            self.originale.add(rel_o)
            try:
                art_o = self.art_jetzt(rel_o)
            except OSError as fehler:
                self.nicht_geoeffnet(rel_o, fehler, "das Original")
                return
            if art_o == "link":
                self.verstoss(rel, "Regel 1", f"das Original {original} ist ein symbolischer Link und keine Datei, das Werkzeug folgt ihm nicht",
                              "lege das Original selbst neben die Quelle")
                return
            if art_o != "datei":
                self.verstoss(rel, "Regel 1", f"der Kopf nennt das Original {original}, es liegt aber nicht neben der Quelle",
                              "lege das Original zurück in denselben Ordner oder hole es aus einer Sicherung")
                return
            if original != name[:-3] + ".original." + original.rsplit(".", 1)[-1]:
                self.hinweis(rel, "Abschnitt „Aufbau des Ordners“", f"das Original heißt {original}, im Beispiel von v0 trägt es den Namen der Quelle mit dem Zusatz .original und seiner Endung",
                             "benenne es so, dass man Quelle und Original am Namen als Paar erkennt, und berichtige den Kopf")
            if summe_gueltig:
                try:
                    ist = self.sha256_datei(rel_o)
                except OSError as fehler:
                    self.nicht_geoeffnet(rel_o, fehler, "das Original")
                    return
                if ist == summe:
                    self.gezaehlt["summe_original_ok"] += 1
                else:
                    self.verstoss(rel, "Regel 1", f"die Prüfsumme im Kopf stimmt nicht mit dem Original {original} überein (im Kopf {summe[:12]}…, berechnet {ist[:12]}…), das Original oder der Kopf wurde also verändert",
                                  "stelle das Original aus einer Sicherung wieder her und ändere die Prüfsumme nicht von Hand")
        elif summe_gueltig:
            # Festlegung 1: Fehlt ein Original, gilt die Prüfsumme über den Text unter dem Kopf.
            if hashlib.sha256(koerper.encode("utf-8")).hexdigest() != summe:
                    self.verstoss(rel, "Regel 1 und " + festlegung(1), "die Quelle nennt kein Original, und ihre Prüfsumme passt nicht zum Text unter dem Kopf, der Text oder der Kopf wurde also verändert (das Werkzeug rechnet über den Text ohne Leerraum am Anfang und Ende und mit einfachen Zeilenumbrüchen)",
                                  "stelle die Quelle aus einer Sicherung wieder her und ändere die Prüfsumme nicht von Hand")

    @staticmethod
    def im_quellenmonat(rel):
        return bool(re.fullmatch(r"quellen/\d{4}/\d{2}/[^/]+", rel, re.ASCII))

    def verwaiste_originale(self):
        for rel, art in self.alle_dateien("quellen"):
            if art == "datei" and self.im_quellenmonat(rel) and ist_originalname(rel.rsplit("/", 1)[-1]) and rel not in self.originale:
                self.hinweis(rel, "Abschnitt „Kopf einer Quelle“", "dieses Original wird von keiner Quelle im Feld „original“ genannt, sein Inhalt wurde nicht geprüft",
                             "trage es im Kopf der zugehörigen Quelle ein oder lege es in den Papierkorb")

    def papierkorb_lesen(self):
        """Quellen, die im Papierkorb liegen: ihre ids, um einen toten Verweis besser zu erklären, und die
        Originale, die ihr Kopf nennt, damit diese nicht als Text geprüft werden."""
        if self.arten.get("papierkorb") != "ordner":
            return
        for rel, art in self.alle_dateien("papierkorb"):
            if art == "datei" and rel.lower().endswith(".md") and not ist_originalname(rel.rsplit("/", 1)[-1]):
                try:
                    gelesen = kopf_lesen(self.text_holen(rel)[0])
                except ZuGross:
                    self.zu_gross(rel)
                    continue
                except (OSError, KeinUtf8):
                    continue   # wird in uebrige_dateien gemeldet
                if not gelesen:
                    continue
                kopf = gelesen[0]
                if kopf.get("id"):
                    self.im_papierkorb.add(kopf["id"])
                original = kopf.get("original", "")
                if original and "/" not in original and "\\" not in original and original not in (".", ".."):
                    self.originale.add(rel.rsplit("/", 1)[0] + "/" + original)

    def themen_und_briefe(self):
        for ordner in ("themen", "briefe"):
            if self.arten.get(ordner) != "ordner":
                continue
            for rel, art in self.alle_dateien(ordner):
                name = rel.rsplit("/", 1)[-1]
                if art != "datei" or name == ".DS_Store":
                    continue
                # Als Markdown-Seite zählt eine Datei mit der Endung .md oder .markdown, groß oder klein geschrieben.
                ist_md = name.lower().endswith(MARKDOWN_ENDUNGEN)
                if not name.lower().endswith(".md"):
                    if ist_md:
                        self.verstoss(rel, festlegung(6), f"in {ordner}/ liegen nur Dateien mit der Endung .md, diese Datei endet auf .markdown (sie wird trotzdem wie eine Markdown-Seite geprüft)",
                                      "benenne sie auf .md um")
                    else:
                        self.verstoss(rel, festlegung(6), f"in {ordner}/ liegen nur Dateien mit der Endung .md, diese Datei ist etwas anderes",
                                      "lege sie nach werkzeuge/ oder als Original neben eine Quelle, oder speichere ihren Inhalt als .md")
                text = self.text_lesen(rel)   # jede Datei hier wird gelesen und nach Verweisen durchsucht
                if text is None:
                    continue
                if ordner == "themen" and ist_md:
                    self.gezaehlt["themen"] += 1
                    self.themenkopf(rel, text)
                elif ordner == "briefe":
                    self.gezaehlt["briefe"] += 1
                self.verweise(rel, text, ordner if ist_md else "")

    def themenkopf(self, rel, text, abschnitt="Abschnitt „Kopf einer Themenseite“"):
        gelesen = kopf_lesen(text)
        if gelesen is None:
            self.verstoss(rel, abschnitt, "der Kopf fehlt oder ist nicht abgeschlossen (er steht zwischen zwei Zeilen aus drei Bindestrichen)",
                          "setze den Kopf mit titel, erstellt, geaendert und von an den Anfang der Datei")
            return
        kopf, mehrfach, _ = gelesen
        unklar = self.doppelte_felder(rel, abschnitt, kopf, mehrfach, PFLICHT_THEMA)
        for feld in PFLICHT_THEMA:
            if feld not in unklar and not kopf.get(feld):
                self.verstoss(rel, abschnitt, f"das Feld „{feld}“ fehlt oder ist leer", "trage es im Kopf nach")
        for feld in ("erstellt", "geaendert"):
            wert = kopf.get(feld)
            if wert:
                try:
                    if not TAG.match(wert):
                        raise ValueError
                    datetime.strptime(wert, "%Y-%m-%d")
                except ValueError:
                    self.verstoss(rel, abschnitt, f"„{feld}: {wert}“ ist kein Datum in der Form JJJJ-MM-TT",
                                  "schreibe das Datum in dieser Form")
        if kopf.get("von") and kopf["von"] not in VON:
            self.verstoss(rel, abschnitt, f"„von: {kopf['von']}“ ist weder carl noch mensch",
                          "trage carl oder mensch ein")
        fremd = sorted(k for k in kopf if k not in PFLICHT_THEMA)
        if fremd:
            self.hinweis(rel, abschnitt, f"diese Felder im Kopf kennt v0 nicht: {', '.join(fremd)}",
                         "prüfe, ob sie gebraucht werden, und schlage sie sonst für v1 vor")

    def verweise(self, rel, text, ordner):
        """Sucht im ganzen Text, nicht Zeile für Zeile, damit ein Umbruch in der Klammer nichts versteckt."""
        gefunden, nr, bis = 0, 1, 0
        for stelle, verweis, davor, kennung, zusatz in verweise_finden(text):
            gefunden += 1
            self.gezaehlt["verweise"] += 1
            nr += text.count("\n", bis, stelle)
            bis = stelle
            wo = f"{rel}, Zeile {nr}"
            form_stimmt = ID.match(kennung) or kennung in self.quellen
            if davor or not form_stimmt or (zusatz and not zusatz.strip()):
                self.verstoss(wo, "Regel 2", f"der Verweis {verweis} hat nicht die Form aus v0 ([q-JJJJ-MM-TT-hhmmss]) und zeigt so auf keine Quelle",
                              "schreibe die id der Quelle vollständig, mit kleinem q, gewöhnlichen Bindestrichen und Ziffern und ohne Leerzeichen oder Umbruch in die Klammer")
                continue
            entfernt = bool(A5_ENTFERNT.match(zusatz))
            if entfernt:
                self.gezaehlt["a5"] += 1
            elif A1_STELLE.match(zusatz):
                self.gezaehlt["a1"] += 1
            elif zusatz:
                self.verstoss(wo, "Regel 2", f"der Verweis {verweis} enthält mehr als die id, und der Zusatz hat auch keine der Formen aus den Vorschlägen A1 und A5",
                              "lass in der Klammer nur die id der Quelle stehen")
                continue
            if kennung in self.quellen:
                continue
            if kennung in self.im_papierkorb:
                self.hinweis(wo, "Regel 2 und Regel 3", f"der Verweis {verweis} zeigt auf eine Quelle, die im Papierkorb liegt (v0 sagt nicht, was dann gilt)",
                             "hole die Quelle zurück oder prüfe den Absatz, bevor der Papierkorb geleert wird")
            elif entfernt:
                # Der Zusatz „entfernt“ (Vorschlag A5) ändert nichts daran, dass die Quelle nirgends liegt.
                self.verstoss(wo, "Regel 2", f"der Verweis {verweis} zeigt auf keine Quelle in quellen/ und auch auf keine im Papierkorb (den Zusatz „entfernt“ kennt v0 nicht)",
                              "berichtige die id, lege die fehlende Quelle zurück oder nimm die Aussage heraus")
            else:
                self.verstoss(wo, "Regel 2", f"der Verweis {verweis} zeigt auf keine Quelle in quellen/",
                              "berichtige die id oder lege die fehlende Quelle zurück")
        if ordner == "themen" and gefunden == 0:
            self.hinweis(rel, "Regel 2", "diese Themenseite enthält keinen einzigen Verweis auf eine Quelle",
                         "lies nach, ob Aussagen darin stehen, die einen Verweis brauchen")

    def protokoll(self):
        rel = "protokoll.jsonl"
        aufbau = "Abschnitt „Aufbau des Ordners“"
        if self.arten.get(rel) != "datei":
            return
        text = self.text_lesen(rel)
        if text is None:
            return
        zeilen = text.split("\n")
        if zeilen and zeilen[-1] == "":
            zeilen.pop()
        a2, ohne_quelle, mensch_ohne_quelle = Counter(), [], []
        ohne_wer, wer_als_von = [], []   # Zeilen ohne das Feld „wer“, und davon die mit „von“ aus A2
        zeit_unklar = []
        for nr, zeile in enumerate(zeilen, 1):
            wo = f"{rel}, Zeile {nr}"
            try:
                eintrag = json_lesen(zeile)
            except JsonFehler as fehler:
                grund = "die Zeile ist leer" if not zeile.strip() else f"die Zeile {fehler}"
                self.verstoss(wo, aufbau, grund + ", in dieser Datei steht je Zeile genau ein Eintrag",
                              "berichtige oder entferne nur diese Zeile und lass alle anderen unverändert")
                continue
            if not isinstance(eintrag, dict):
                self.verstoss(wo, aufbau, "die Zeile ist gültiges JSON, aber kein Eintrag mit Feldern",
                              "schreibe den Eintrag als Objekt in geschweiften Klammern")
                continue
            self.gezaehlt["protokoll"] += 1
            # Festlegung 3: Die Feldnamen wann, datei, quelle und wer gelten. Eine Angabe unter anderem
            # Namen zählt nicht.
            for feld, wort in (("wann", "wann"), ("datei", "welche Datei")):
                if feld not in eintrag:
                    self.verstoss(wo, festlegung(3), f"das Feld „{feld}“ fehlt, die Angabe „{wort}“ steht in diesem Feld und in keinem anderen",
                                  "ergänze das Feld in dieser Zeile")
                elif not isinstance(eintrag[feld], str) or not eintrag[feld].strip():
                    self.verstoss(wo, aufbau, f"das Feld „{feld}“ liefert die Angabe „{wort}“ nicht (dort steht {json_kurz(eintrag[feld])})",
                                  "trage den Zeitpunkt als Text ein" if feld == "wann" else "trage den Pfad der geänderten Datei als Text ein")
                elif feld == "wann" and zeit_lesen(eintrag[feld]) is None:
                    zeit_unklar.append(nr)
            if "wer" not in eintrag:
                ohne_wer.append(nr)
                if "von" in eintrag:
                    wer_als_von.append(nr)
            elif eintrag["wer"] not in VON:
                self.verstoss(wo, festlegung(3), f"das Feld „wer“ nennt weder carl noch mensch (dort steht {json_kurz(eintrag['wer'])})",
                              "trage carl oder mensch ein")
            wer = eintrag.get("wer")
            quelle = eintrag.get("quelle")
            if quelle in (None, "", []):
                if wer == "carl":
                    self.verstoss(wo, aufbau, "diese Änderung ist als Änderung von Carl gekennzeichnet („wer“: „carl“), nennt aber keine Quelle; v0 verlangt für jede Änderung von Carl „aus welcher Quelle“",
                                  "ergänze die id der Quelle im Feld „quelle“ dieser Zeile")
                elif wer == "mensch":
                    mensch_ohne_quelle.append(nr)
                else:
                    ohne_quelle.append(nr)
            elif not (isinstance(quelle, str) and quelle.strip()) and not (
                    isinstance(quelle, list) and all(isinstance(q, str) and q.strip() for q in quelle)):
                self.verstoss(wo, aufbau, f"das Feld „quelle“ liefert die Angabe „aus welcher Quelle“ nicht (dort steht {json_kurz(quelle)})",
                              "trage die id der Quelle als Text ein")
            for feld in eintrag:
                if feld in A2_FELDER:
                    a2[feld] += 1
                elif feld not in ("wann", "datei", "quelle", "wer"):
                    a2["?" + feld] += 1
        if ohne_wer:
            # Ein Befund für die ganze Datei, damit ein Protokoll mit vielen Zeilen nicht viele gleiche Sätze ergibt.
            zusatz = ""
            if wer_als_von:
                zusatz = (f"; in {len(wer_als_von)} davon steht „von“ aus dem Vorschlag A2, festgelegt ist aber der Name „wer“")
            self.verstoss(rel, festlegung(3), f"in {zeilen_wort(len(ohne_wer))} von {self.gezaehlt['protokoll']} fehlt das Feld „wer“, das mit carl oder mensch sagt, wer geändert hat (erste Zeile: {ohne_wer[0]}){zusatz}",
                          "ergänze in jeder dieser Zeilen \"wer\" mit carl oder mensch")
        if zeit_unklar:
            self.hinweis(rel, aufbau, f"in {zeilen_wort(len(zeit_unklar))} erkennt das Werkzeug den Wert von „wann“ nicht als Zeitpunkt (erste Zeile: {zeit_unklar[0]}); für das Protokoll ist keine Schreibweise festgelegt",
                         f"schreibe den Zeitpunkt wie bei „erfasst“ im Kopf einer Quelle ({BEISPIEL_ERFASST}), wenn nichts dagegen spricht")
        if ohne_quelle:
            self.hinweis(rel, aufbau, f"in {zeilen_wort(len(ohne_quelle))} steht keine Angabe im Feld „quelle“ (erste Zeile: {ohne_quelle[0]}), v0 nennt für Änderungen von Carl „aus welcher Quelle“; ob {'das eine Änderung von Carl ist' if len(ohne_quelle) == 1 else 'das Änderungen von Carl sind'}, kann das Werkzeug nicht sehen, weil „wer“ dort fehlt oder etwas anderes nennt",
                         "ergänze die id der Quelle dort, wo Carl die Änderung geschrieben hat")
        if mensch_ohne_quelle:
            self.hinweis(rel, festlegung(3), f"in {zeilen_wort(len(mensch_ohne_quelle))} mit „wer“: „mensch“ steht keine Angabe im Feld „quelle“ (erste Zeile: {mensch_ohne_quelle[0]}); die Festlegung nennt „quelle“ als Feld, sagt aber nicht, ob es bei einer Änderung durch einen Menschen leer bleiben darf",
                         "nichts zu tun, solange das nicht festgelegt ist; trage die id der Quelle ein, wenn die Änderung auf einer Quelle beruht")
        bekannt = [f for f in A2_FELDER if a2[f]]
        if bekannt:
            self.hinweis(rel, "Vorschlag A2", f"die Felder {', '.join(bekannt)} kennt v0 nicht, sie stammen aus dem Vorschlag A2 für v1",
                         "nichts zu tun, solange über A2 nicht entschieden ist")
        fremd = sorted(f[1:] for f in a2 if f.startswith("?"))
        if fremd:
            self.hinweis(rel, aufbau, f"diese Felder kennen weder v0 noch der Vorschlag A2: {', '.join(fremd)}",
                         "prüfe, ob sie gebraucht werden, und schlage sie sonst für v1 vor")

    def uebrige_dateien(self):
        """Regel 4 für jede gewöhnliche Datei, die noch nicht gelesen wurde, überall außer in .carl/.
        Ausgenommen sind Originale. Als Original gilt nur, was einer Quelle zugeordnet ist: eine Datei, die
        der Kopf einer Quelle im selben Ordner nennt, oder eine Datei mit .original. im Namen in einem
        Monatsordner von quellen/ (dort als verwaist gemeldet, wenn keine Quelle sie nennt). Der Name allein
        nimmt eine Datei an anderer Stelle nicht aus, und auch der Verdacht nach Regel 5 tut das nicht.
        In werkzeuge/ und papierkorb/ darf auch anderes als Text liegen (Festlegung 6), dort wird eine
        Datei ohne Text-Endung, die kein UTF-8 ist, nicht gemeldet."""
        for rel, art in self.baum:
            name = rel.rsplit("/", 1)[-1]
            if (art != "datei" or rel in self.gelesen or rel.startswith(".carl/") or name == ".DS_Store"
                    or rel in self.originale or (ist_originalname(name) and self.im_quellenmonat(rel))):
                continue
            self.text_lesen(rel, darf_anderes=rel.startswith(("werkzeuge/", "papierkorb/"))
                            and not name.lower().endswith(TEXT_ENDUNGEN), ganz=False)

    def sammelhinweise(self):
        z = self.gezaehlt
        if z["a6"]:
            self.hinweis("quellen/", "Vorschlag A6", f"{z['a6']} Quellen tragen das Feld „entstanden“, das v0 nicht kennt",
                         "nichts zu tun, solange über A6 nicht entschieden ist")
        if z["a1"]:
            self.hinweis("themen/ und briefe/", "Vorschlag A1", f"{z['a1']} Verweise nennen eine Stelle in der Quelle, diese Form kennt v0 nicht",
                         "nichts zu tun, solange über A1 nicht entschieden ist")
        if z["a5"]:
            self.hinweis("themen/ und briefe/", "Vorschlag A5", f"{z['a5']} Verweise tragen den Zusatz „entfernt“, diese Form kennt v0 nicht",
                         "nichts zu tun, solange über A5 nicht entschieden ist")

    def alles(self):
        self.einlesen()
        self.links()
        self.carl_json()
        self.kern()
        self.aufbau()
        self.quellen_pruefen()
        self.abgeleitetes()
        self.papierkorb_lesen()
        self.themen_und_briefe()
        self.protokoll()
        self.uebrige_dateien()
        self.sammelhinweise()
        return self.meldungen

    def abbruch_melden(self, fehler):
        self.ungeprueft(".", "Ablauf der Prüfung", f"die Prüfung wurde vorzeitig abgebrochen, weil das Werkzeug auf einen Fall gestoßen ist, mit dem es nicht umgehen kann (interne Fehlerart: {type(fehler).__name__})",
                        "gib diese Ausgabe an die weiter, die das Werkzeug pflegen; die Meldungen gelten nur für das, was bis zum Abbruch geprüft war")


def pruefe(ordner):
    """Prüft einen Gedächtnisordner und gibt die Prüfung mit ihren Meldungen zurück."""
    pruefung = Pruefung(ordner)
    try:
        pruefung.alles()
    finally:
        pruefung.schliessen()
    return pruefung


def satz(m):
    """Eine Meldung als ein Satz: Stufe, Datei, Regel, was ist, was zu tun ist. Steuerzeichen aus
    Dateinamen oder Köpfen werden sichtbar gemacht, damit kein Dateiname eine eigene Zeile schreibt."""
    roh = f"{m.stufe} in {m.datei} ({m.regel}): {m.was[0].upper()}{m.was[1:]}; {m.tun}."
    return "".join(c if c.isprintable() else c.encode("unicode_escape", "backslashreplace").decode() for c in roh)


def bericht(pruefung):
    z = pruefung.gezaehlt
    verstoesse = [m for m in pruefung.meldungen if m.stufe == VERSTOSS]
    hinweise = [m for m in pruefung.meldungen if m.stufe == HINWEIS]
    ungeprueft = [m for m in pruefung.meldungen if m.stufe == UNGEPRUEFT]
    aus = ["Prüfung nach Gedächtnisformat v0", ENTWURF, FESTGELEGT, f"Ordner: {pruefung.angabe}", "",
           f"Gelesen: {z['quellen']} Quellen ({z['mit_original']} mit Original), {z['themen']} Themenseiten, "
           f"{z['briefe']} Briefe, {z['verweise']} Verweise, {z['protokoll']} Zeilen im Protokoll, "
           f"{z['utf8']} Dateien als UTF-8-Text.", ""]
    if ungeprueft:
        aus.append(f"Nicht geprüft: {len(ungeprueft)}")
        aus += ["  " + satz(m) for m in ungeprueft]
        aus.append("")
    aus.append(f"Verstöße gegen v0: {len(verstoesse)}")
    aus += ["  " + satz(m) for m in verstoesse]
    aus += ["", f"Hinweise: {len(hinweise)}"]
    aus += ["  " + satz(m) for m in hinweise]
    aus += ["", "Was dieses Werkzeug nicht prüfen kann:"]
    aus += ["  " + zeile for zeile in OFFEN]
    aus += ["", "Wörter kurz erklärt:"]
    aus += ["  " + zeile for zeile in WOERTER]
    aus.append("")
    if ungeprueft:
        aus.append(f"Ergebnis: Die Prüfung ist unvollständig, {len(ungeprueft)} "
                   + ("Stelle konnte" if len(ungeprueft) == 1 else "Stellen konnten") + " nicht geprüft werden. "
                   f"Bis dahin gefunden: {len(verstoesse)} " + ("Verstoß." if len(verstoesse) == 1 else "Verstöße.")
                   + " Ob der Ordner dem Entwurf v0 entspricht, sagt dieser Lauf nicht.")
    elif verstoesse:
        aus.append(f"Ergebnis: Der Ordner entspricht dem Entwurf v0 nicht, es gibt {len(verstoesse)} "
                   + ("Verstoß." if len(verstoesse) == 1 else "Verstöße."))
    else:
        aus.append("Ergebnis: Kein Verstoß gegen das, was sich am Entwurf v0 von einer Maschine prüfen lässt.")
    return "\n".join(aus)


def main(argumente):
    for strom in (sys.stdout, sys.stderr):
        if hasattr(strom, "reconfigure"):
            strom.reconfigure(encoding="utf-8", errors="backslashreplace")
    if len(argumente) != 1 or argumente[0] in HILFE:
        print("Aufruf: python3 pruefe_format.py <Gedächtnisordner>\n"
              "Prüft den Ordner nach Gedächtnisformat v0 und verändert ihn nicht.\n"
              + ENTWURF + "\n" + FESTGELEGT + "\n"
              "Rückgabewert 0: ganz geprüft, kein Verstoß. 1: ganz geprüft, mindestens ein Verstoß.\n"
              "2: nicht oder nicht vollständig geprüft.")
        return 0 if len(argumente) == 1 else 2   # Hilfe gibt es nur auf genau ein Hilfe-Argument hin
    try:
        pruefung = Pruefung(argumente[0])
    except Ausgetauscht:
        print(f"Nicht geprüft: „{argumente[0]}“ lag beim Öffnen nicht mehr so da wie beim ersten Nachsehen, vermutlich "
              "wurde der Ordner während der Prüfung ausgetauscht; das Werkzeug hat nichts davon gelesen. Starte die "
              "Prüfung noch einmal, wenn am Ordner gerade nichts geändert wird.", file=sys.stderr)
        return 2
    except (OSError, ValueError):
        print(f"„{argumente[0]}“ ist kein Ordner, der sich öffnen lässt, deshalb wurde nichts geprüft.", file=sys.stderr)
        return 2
    try:
        pruefung.alles()
    except Exception as fehler:   # kein Abbruch ohne Bericht: ausgeben, was bis dahin feststeht, dann 2
        pruefung.abbruch_melden(fehler)
    finally:
        pruefung.schliessen()
    print(bericht(pruefung))
    return pruefung.rueckgabewert()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
