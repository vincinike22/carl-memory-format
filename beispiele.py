#!/usr/bin/env python3
"""Baut die zwei Beispielordner zu format-v0.md und belegt, was der Text und pruefe_format.py über sie sagen.

Aufruf im Ordner bicycle-design/:
    python3 -B ergebnisse/pinnwand/c1-gedaechtnisformat/beispiele.py --bauen [<Ordner>]
        legt beispiel-besteht/ und beispiel-scheitert/ in <Ordner> an, ohne Angabe neben diesem Skript. Gibt es einen
        der beiden dort schon, bricht das Skript ab und ändert nichts.
    python3 -B ergebnisse/pinnwand/c1-gedaechtnisformat/beispiele.py > ergebnisse/pinnwand/c1-gedaechtnisformat/lauf-beispiele.txt
        prüft die Ordner neben diesem Skript in den Schritten 0 bis 7 (siehe pruefen()) und endet mit 0, wenn jede
        Erwartung erfüllt ist, sonst mit 1.

Außer mit --bauen schreibt das Skript nur in einen temporären Ordner, den es am Ende selbst entfernt. Alle Notizen in den
Ordnern sind erfunden.
"""
import hashlib
import json
import os
import re
import stat
import struct
import subprocess
import sys
import tempfile
import zlib
from collections import Counter, namedtuple
from datetime import datetime

sys.dont_write_bytecode = True
HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import pruefe_format as pf  # noqa: E402   nur, um das Werkzeug laufen zu lassen und seine Meldungen zu lesen

WERKZEUG = os.path.join(HIER, "pruefe_format.py")
TEXT = os.path.join(HIER, "format-v0.md")
BESTEHT, SCHEITERT = "beispiel-besteht", "beispiel-scheitert"


# --- Kopf und Prüfsumme nach format-v0.md, Abschnitt 8, ohne Code aus dem Werkzeug geschrieben ---
def kopf_lesen(text):
    """(Felder mit ihrem letzten Wert, alle Werte je Feld, Text unter dem Kopf ungekürzt) oder None ohne Kopf."""
    zeilen = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if zeilen[0].strip() != "---":
        return None
    ende = next((i for i in range(1, len(zeilen)) if zeilen[i].strip() == "---"), None)
    if ende is None:
        return None
    alle = {}
    for z in zeilen[1:ende]:
        if ":" not in z:
            continue
        k, v = (teil.strip() for teil in z.split(":", 1))
        if v and v[0] in "\"'" and v[0] in v[1:]:
            v = v[1:v.index(v[0], 1)]
        else:
            v = re.split(r"\s#", " " + v, maxsplit=1)[0].strip()
        alle.setdefault(k, []).append(v)
    return {k: w[-1] for k, w in alle.items()}, alle, "\n".join(zeilen[ende + 1:])


def pruefsumme_text(inhalt):
    """R19 ohne Original: SHA-256 über den Text unter dem Kopf, ohne Leerraum am Anfang und Ende des ganzen Textes."""
    return hashlib.sha256(kopf_lesen(inhalt)[2].strip().encode("utf-8")).hexdigest()


def pruefsumme_bytes(daten):
    return hashlib.sha256(daten).hexdigest()


def als_bytes(inhalt):
    return inhalt if isinstance(inhalt, bytes) else inhalt.encode("utf-8")


def ist_quelle(rel):
    """Begriff „Quelle“ aus Abschnitt 3: eine Datei auf .md ohne .original. im Namen in einem Monatsordner nach R8."""
    t = rel.split("/")
    return (len(t) == 4 and t[0] == "quellen" and bool(re.fullmatch(r"\d{4}", t[1], re.ASCII))
            and bool(re.fullmatch(r"0[1-9]|1[0-2]", t[2])) and t[3].lower().endswith(".md")
            and ".original." not in t[3].lower())


def suchindex(dateien):
    """Abgeleitetes nach R35: zu jedem Wort aus mindestens fünf Buchstaben die ids der Quellen, in deren Text es steht.
    Das Ergebnis hängt nur von den Quellen ab und lässt sich jederzeit neu erzeugen."""
    index = {}
    for rel in sorted(dateien):
        if ist_quelle(rel) and isinstance(dateien[rel], str):
            gelesen = kopf_lesen(dateien[rel])
            if gelesen and gelesen[0].get("id"):
                for wort in re.findall(r"[^\W\d_]{5,}", gelesen[2].lower()):
                    index.setdefault(wort, set()).add(gelesen[0]["id"])
    return json.dumps({w: sorted(i) for w, i in sorted(index.items())}, ensure_ascii=False, indent=1) + "\n"


def png(breite, hoehe, grau):
    """Ein gültiges, einfarbiges Graustufenbild. Stufe 0 der Kompression, damit jede zlib-Fassung dieselben Bytes
    liefert und die Prüfsumme auf jedem Rechner gleich bleibt."""
    def stueck(art, daten):
        return struct.pack(">I", len(daten)) + art + daten + struct.pack(">I", zlib.crc32(art + daten) & 0xFFFFFFFF)
    roh = (b"\x00" + bytes([grau]) * breite) * hoehe
    return (b"\x89PNG\r\n\x1a\n" + stueck(b"IHDR", struct.pack(">IIBBBBB", breite, hoehe, 8, 0, 0, 0, 0))
            + stueck(b"IDAT", zlib.compress(roh, 0)) + stueck(b"IEND", b""))


def quelle(kennung, erfasst, art, herkunft, text, original=None, summe=None):
    """Eine Quelle nach format-v0.md. Ohne Original gilt die Prüfsumme über den Text unter dem Kopf."""
    kopf = f"---\nid: {kennung}\nerfasst: {erfasst}\nart: {art}\nherkunft: {herkunft}\n"
    if original:
        kopf += f"original: {original}\n"
    kopf += "sprache: de\nsha256: @SUMME@\n---\n"
    inhalt = kopf + text
    return inhalt.replace("@SUMME@", summe or pruefsumme_text(inhalt))


def seite(titel, erstellt, geaendert, von, text, felder=None):
    zeilen = felder if felder is not None else [f"titel: {titel}", f"erstellt: {erstellt}",
                                                f"geaendert: {geaendert}", f"von: {von}"]
    return "---\n" + "".join(z + "\n" for z in zeilen) + "---\n" + text


def zeile(**felder):
    return json.dumps(felder, ensure_ascii=False)


def q(name):
    return f"quellen/2026/11/{name}"


# --- beispiel-besteht ---
SCAN = png(32, 24, 232)
SKIZZE = png(16, 16, 96)
XYZ = b"XYZ-EIGENFORMAT\x00\x01\x02\x03"
Q1 = "q-2026-10-18-071500"
Q2 = "q-2026-11-03-081500"
Q2B = "q-2026-11-03-081500-2"
Q3 = "q-2026-11-12-183000"
Q4 = "q-2026-11-20-090000"

PROTOKOLL = [
    zeile(wann="2026-10-18T07:15:00+02:00", datei="quellen/2026/10/2026-10-18T07-15-00_sauerteig.md", quelle=Q1, wer="mensch"),
    zeile(wann="2026-10-18T07:16:10+02:00", datei="themen/brot-backen.md", quelle=Q1, wer="carl"),
    zeile(wann="2026-11-03T08:15:00+01:00", datei=q("2026-11-03T08-15-00_giessplan.md"), quelle=Q2, wer="mensch"),
    zeile(wann="2026-11-03T08:15:00+01:00", datei=q("2026-11-03T08-15-00_giessplan-2.md"), quelle=Q2B, wer="mensch"),
    zeile(wann="2026-11-03T08:20:00+01:00", datei="themen/gemeinschaftsgarten.md", quelle=[Q2, Q2B], wer="carl"),
    zeile(wann="2026-11-12T18:30:00+01:00", datei=q("2026-11-12T18-30-00_kette.md"), quelle=Q3, wer="mensch"),
    zeile(wann="2026-11-13T19:05:00+01:00", datei="themen/werkstatt/fahrrad.md", quelle=Q3, wer="mensch"),
    zeile(wann="2026-11-20T09:00:00+01:00", datei=q("2026-11-20T09-00-00_gespraech.md"), quelle=Q4, wer="carl"),
    zeile(wann="2026-11-20T09:02:00+01:00", datei="kern.md", quelle=[Q1, Q2, Q3, Q4], wer="mensch"),
    zeile(wann="2026-11-21T07:00:00+01:00", datei="briefe/2026-11-21_wochenrueckblick.md", quelle=[Q2B, Q3], wer="carl"),
]


def besteht_dateien():
    """Der Ordner, an dem weder der Text noch das Werkzeug etwas auszusetzen hat."""
    d = {
        "carl.json": '{\n  "format": "v0",\n  "name": "Carl"\n}\n',
        "kern.md": seite("Kern einer erfundenen Beispielperson", "2026-11-01", "2026-11-20", "mensch",
                         f"Backt Brot mit Sauerteig. [{Q1}]\n\n"
                         f"Führt den Gießplan für den Gemeinschaftsgarten. [{Q2}]\n\n"
                         f"Reinigt und ölt die Fahrradkette selbst, bevor sie in die Werkstatt kommt. [{Q3}]\n\n"
                         f"Möchte kürzere Antworten. [{Q4}]\n"),
        "quellen/2026/10/2026-10-18T07-15-00_sauerteig.md": quelle(
            Q1, "2026-10-18T07:15:00+02:00", "handschrift   # handschrift, sprache, text, dokument, gespraech, bild",
            "notizbuch-scan",
            "Abschrift einer handschriftlichen Notiz.\n\nSauerteig auffrischen: 50 g Anstellgut, 50 g Roggenmehl, "
            "50 g Wasser. Zwölf Stunden bei Zimmerwärme stehen lassen. Das Brot erst backen, wenn der Teig sich "
            "verdoppelt hat.\n",
            original="2026-10-18T07-15-00_sauerteig.original.png", summe=pruefsumme_bytes(SCAN)),
        "quellen/2026/10/2026-10-18T07-15-00_sauerteig.original.png": SCAN,
        q("2026-11-03T08-15-00_giessplan.md"): quelle(
            Q2, "2026-11-03T08:15:00+01:00", "text", "tastatur",
            "Gießplan für den Gemeinschaftsgarten im November.\n\nDie Hochbeete werden nur noch montags und "
            "donnerstags gegossen. Die Regentonne am Schuppen wird Ende November geleert, damit sie im Frost "
            "nicht platzt.\n"),
        q("2026-11-03T08-15-00_giessplan-2.md"): quelle(
            Q2B, "2026-11-03T08:15:00+01:00", "text", "tastatur",
            "Nachtrag zum Gießplan.\n\nDer Schlüssel für den Schuppen hängt ab jetzt im Kasten neben dem Tor.\n"),
        q("2026-11-12T18-30-00_kette.md"): quelle(
            Q3, "2026-11-12T18:30:00+01:00", "sprache", "diktat",
            "Abschrift einer Sprachnotiz.\n\nDie Fahrradkette knackt beim Anfahren. Erst reinigen und ölen. "
            "Wenn sie danach weiter knackt, in der Werkstatt nachmessen lassen.\n"),
        q("2026-11-20T09-00-00_gespraech.md"): quelle(
            Q4, "2026-11-20T09:00:00+01:00", "gespraech", "carl",
            "Gespräch mit Carl.\n\nMensch: Wann wird im Garten gegossen?\nCarl: Montags und donnerstags, so "
            "steht es im Gießplan vom 3. November.\nMensch: Bitte antworte in Zukunft kürzer.\n"),
        "themen/brot-backen.md": seite(
            "Brot backen", "2026-10-18", "2026-10-18", "carl",
            f"Der Sauerteig wird mit gleichen Teilen Anstellgut, Roggenmehl und Wasser aufgefrischt und steht "
            f"danach zwölf Stunden. [{Q1}]\n\nGebacken wird erst, wenn der Teig sich verdoppelt hat. [{Q1}]\n"),
        "themen/gemeinschaftsgarten.md": seite(
            "Gemeinschaftsgarten", "2026-11-03", "2026-11-03", "carl",
            f"Die Hochbeete werden im November montags und donnerstags gegossen. [{Q2}]\n\n"
            f"Der Schlüssel für den Schuppen hängt im Kasten neben dem Tor. [{Q2B}]\n\n"
            "Siehe auch [Brot backen](brot-backen.md).\n"),
        "themen/werkstatt/fahrrad.md": seite(
            "Fahrrad", "2026-11-13", "2026-11-13", "mensch",
            f"Knackt die Kette nach dem Reinigen und Ölen weiter, wird sie in der Werkstatt nachgemessen. [{Q3}]\n"),
        "briefe/2026-11-21_wochenrueckblick.md": seite(
            "Wochenrückblick", "2026-11-21", "2026-11-21", "carl",
            f"Guten Morgen. Diese Woche kamen zwei Notizen dazu. Der Schuppenschlüssel hängt jetzt neben dem "
            f"Tor [{Q2B}], und die Kette soll nachgemessen werden, falls sie weiter knackt. [{Q3}]\n"),
        "werkzeuge/giessplan/LIESMICH.md": "# Gießplan\n\nEine Tabelle, wer an welchem Tag gießt. Ihr habt sie "
                                            "zusammen angelegt. Öffnen lässt sie sich mit jedem Tabellenprogramm.\n",
        "werkzeuge/giessplan/giessplan.csv": "Tag;Beet\nMontag;Hochbeete\nDonnerstag;Hochbeete\n",
        "werkzeuge/giessplan/skizze.png": SKIZZE,
        "papierkorb/2026-11-25/themen/alte-einkaufsliste.md": seite(
            "Alte Einkaufsliste", "2026-10-01", "2026-10-01", "mensch", "Mehl, Salz, Hefe.\n"),
        "protokoll.jsonl": "".join(z + "\n" for z in PROTOKOLL),
    }
    d[".carl/index/suchindex.json"] = suchindex(d)
    return d


# --- Änderungen, aus denen beispiel-scheitert entsteht ---
# Jede Änderung ist eine Funktion, die einen Ordner (Pfad -> Inhalt) verändert. So lässt sich jeder Bruch allein auf
# beispiel-besteht anwenden (Einzelprobe, Schritt 6) und alle zusammen ergeben beispiel-scheitert.
def neu(dateien):
    return lambda d: d.update(dateien)


def ersetzen(rel, alt, ersatz):
    def aendern(d):
        if alt not in d[rel]:
            raise ValueError(f"{rel} enthält „{alt}“ nicht")
        d[rel] = d[rel].replace(alt, ersatz)
    return aendern


def anhaengen(rel, text):
    return lambda d: d.update({rel: d[rel] + text})


def carl_json_feld(feld, wert):
    def aendern(d):
        daten = json.loads(d["carl.json"])
        daten[feld] = wert
        d["carl.json"] = json.dumps(daten, ensure_ascii=False, indent=2) + "\n"
    return aendern


def carl_als_datei(d):
    for rel in [r for r in d if r.startswith(".carl/")]:
        del d[rel]
    d[".carl"] = "Hier sollte der Ordner .carl/ liegen.\n"


def kern_ohne_verweise(d):
    d["kern.md"] = re.sub(r" \[q-[^\]]*\]", "", d["kern.md"])


# Ein Fall nennt die Regel mit ihrer Stärke, die Änderung im Ordner und die Meldung, die das Werkzeug dazu geben muss.
# aendern None heißt: Für diese Regel gibt es keinen Bruch im Ordner. stufe None heißt: Das Werkzeug meldet zu diesem
# Bruch nichts. Eine Meldung wird an Datei (ohne „, Zeile n“), Regelangabe und einem Teil des Satzes erkannt.
Fall = namedtuple("Fall", "regel staerke was aendern links stufe datei regelangabe teil")
AUFBAU = "Aufbau des Ordners"


def fall(regel, staerke, was, aendern=None, links=None, stufe=pf.VERSTOSS, datei="", regelangabe="", teil=""):
    return Fall(regel, staerke, was, aendern, links or {}, stufe if aendern else None, datei, regelangabe, teil)


def erlaubnis(regel):
    return fall(regel, "DARF", "Kein Bruch möglich, weil gegen eine Erlaubnis kein Ordner verstoßen kann.")


FAELLE = [
    fall("R1", "MUSS", "Statt des Ordners `.carl/` liegt ganz oben eine Datei `.carl`.", carl_als_datei,
         datei=".carl", regelangabe=AUFBAU, teil="sieht hier einen Ordner vor"),
    fall("R2", "MUSS", "Zeile 11 im Protokoll bricht mitten im JSON ab.",
         anhaengen("protokoll.jsonl", '{"wann": "2026-11-26T10:00:00+01:00", "datei": \n'),
         datei="protokoll.jsonl", regelangabe=AUFBAU, teil="kein gültiges JSON"),
    fall("R3", "MUSS", "`carl.json` nennt die Formatversion `v0.1`.", carl_json_feld("format", "v0.1"),
         datei="carl.json", regelangabe=AUFBAU, teil="dieses Werkzeug prüft nur „v0“"),
    fall("R4", "MUSS", "In `carl.json` ist `name` leer.", carl_json_feld("name", ""),
         datei="carl.json", regelangabe=AUFBAU, teil="nennt keinen Namen"),
    fall("R5", "MUSS", "Im Kopf von `kern.md` steht `von: niemand`.", ersetzen("kern.md", "von: mensch", "von: niemand"),
         datei="kern.md", regelangabe="Festlegung 4", teil="weder carl noch mensch"),
    fall("R6", "SOLL", "Kein Bruch im Ordner, weil v0 kein Maß für eine Seite nennt."),
    fall("R7", "SOLL", "Aus `kern.md` sind alle Verweise entfernt.", kern_ohne_verweise, stufe=None),
    fall("R8", "MUSS", "In `quellen/2026/` liegt ein Ordner `13` mit einer Textdatei.",
         neu({"quellen/2026/13/LIESMICH.txt": "Dieser Ordner ist falsch benannt, einen Monat 13 gibt es nicht.\n"}),
         datei="quellen/2026/13", regelangabe=AUFBAU, teil="Monate von 01 bis 12"),
    fall("R9", "MUSS", "Eine Quelle vom 5. November liegt im Ordner `2026/10/`.",
         neu({"quellen/2026/10/2026-11-05T09-30-00_falscher-monat.md": quelle(
             "q-2026-11-05-093000", "2026-11-05T09:30:00+01:00", "text", "tastatur", "Notiz im falschen Monat.\n")}),
         datei="quellen/2026/10/2026-11-05T09-30-00_falscher-monat.md", regelangabe=AUFBAU, teil="im Monat 2026/11 erfasst"),
    fall("R10", "MUSS", "Eine Quelle heißt `2026-11-06T10-00-00.md`, ohne Unterstrich und Namen.",
         neu({q("2026-11-06T10-00-00.md"): quelle(
             "q-2026-11-06-100000", "2026-11-06T10:00:00+01:00", "text", "tastatur", "Notiz ohne Namen im Dateinamen.\n")}),
         datei=q("2026-11-06T10-00-00.md"), regelangabe="Festlegung 5", teil="Dateiname folgt nicht der Regel"),
    fall("R11", "MUSS", "Im Kopf einer Quelle fehlt `herkunft`.",
         neu({q("2026-11-07T11-00-00_ohne-herkunft.md"): quelle(
             "q-2026-11-07-110000", "2026-11-07T11:00:00+01:00", "text", "", "Notiz ohne Herkunft.\n").replace("herkunft: \n", "")}),
         datei=q("2026-11-07T11-00-00_ohne-herkunft.md"), regelangabe="Kopf einer Quelle", teil="„herkunft“ fehlt"),
    fall("R12", "MUSS", "Eine Quelle nennt `art: video`.",
         neu({q("2026-11-08T12-00-00_video.md"): quelle(
             "q-2026-11-08-120000", "2026-11-08T12:00:00+01:00", "video", "telefon", "Beschreibung eines kurzen Films.\n")}),
         datei=q("2026-11-08T12-00-00_video.md"), regelangabe="Kopf einer Quelle", teil="„video“ steht nicht in der Liste"),
    fall("R13", "MUSS", "`erfasst` trägt ein Leerzeichen statt `T`.",
         neu({q("2026-11-09T13-00-00_leerzeichen.md"): quelle(
             "q-2026-11-09-130000", "2026-11-09 13:00:00+01:00", "text", "tastatur", "Notiz mit Leerzeichen im Zeitpunkt.\n")}),
         datei=q("2026-11-09T13-00-00_leerzeichen.md"), regelangabe="Festlegung 5", teil="nicht in der festgelegten Schreibweise"),
    fall("R14", "MUSS", "Eine `id` beginnt mit großem `Q`.",
         neu({q("2026-11-10T14-00-00_grosses-q.md"): quelle(
             "Q-2026-11-10-140000", "2026-11-10T14:00:00+01:00", "text", "tastatur", "Notiz mit großem Q in der id.\n")}),
         datei=q("2026-11-10T14-00-00_grosses-q.md"), regelangabe="Festlegung 5", teil="folgt nicht der Regel q-JJJJ-MM-TT-hhmmss"),
    fall("R15", "MUSS", "Der Dateiname nennt eine Sekunde später als `erfasst` und `id`.",
         neu({q("2026-11-11T15-00-01_falsche-sekunde.md"): quelle(
             "q-2026-11-11-150000", "2026-11-11T15:00:00+01:00", "text", "tastatur", "Notiz mit falscher Sekunde im Namen.\n")}),
         datei=q("2026-11-11T15-00-01_falsche-sekunde.md"), regelangabe="Festlegung 5", teil="Zeitpunkt im Dateinamen passt nicht"),
    fall("R16", "MUSS", "Zwei Quellen derselben Sekunde tragen dieselbe `id`, die zweite ohne `-2`.",
         neu({q("2026-11-13T16-00-00_erste.md"): quelle(
                  "q-2026-11-13-160000", "2026-11-13T16:00:00+01:00", "text", "tastatur", "Erste Notiz der Sekunde.\n"),
              q("2026-11-13T16-00-00_zweite.md"): quelle(
                  "q-2026-11-13-160000", "2026-11-13T16:00:00+01:00", "text", "tastatur", "Zweite Notiz der Sekunde.\n")}),
         datei=q("2026-11-13T16-00-00_erste.md"), regelangabe="Kopf einer Quelle", teil="2-mal vergeben"),
    erlaubnis("R17"),
    fall("R18", "MUSS", "`sha256` lautet `abc123`.",
         neu({q("2026-11-14T17-00-00_kurze-pruefsumme.md"): quelle(
             "q-2026-11-14-170000", "2026-11-14T17:00:00+01:00", "text", "tastatur", "Notiz mit zu kurzer Prüfsumme.\n",
             summe="abc123")}),
         datei=q("2026-11-14T17-00-00_kurze-pruefsumme.md"), regelangabe="Kopf einer Quelle", teil="keine Prüfsumme aus 64 Zeichen"),
    fall("R19", "MUSS", "Eine Quelle ohne Original trägt von Anfang an die Prüfsumme des leeren Textes.",
         neu({q("2026-11-15T18-00-00_regentonne.md"): quelle(
             "q-2026-11-15-180000", "2026-11-15T18:00:00+01:00", "text", "tastatur",
             "Die Regentonne wird Ende November geleert.\n", summe=pruefsumme_bytes(b""))}),
         datei=q("2026-11-15T18-00-00_regentonne.md"), regelangabe="Festlegung 1", teil="passt nicht zum Text unter dem Kopf"),
    fall("R19a", "SOLL", "Eine Zeile im Text einer Quelle ohne Original endet mit Leerzeichen. Die Prüfsumme stimmt.",
         neu({q("2026-11-19T07-00-00_leerraum.md"): quelle(
             "q-2026-11-19-070000", "2026-11-19T07:00:00+01:00", "text", "tastatur",
             "Notiz mit Leerzeichen am Ende der ersten Zeile.   \nZweite Zeile.\n")}), stufe=None),
    fall("R20", "MUSS", "Der Kopf einer Quelle nennt ein Original, das nicht daneben liegt.",
         neu({q("2026-11-16T19-00-00_scan.md"): quelle(
             "q-2026-11-16-190000", "2026-11-16T19:00:00+01:00", "handschrift", "notizbuch-scan",
             "Abschrift eines Zettels, dessen Scan fehlt.\n", original="2026-11-16T19-00-00_scan.original.png",
             summe=pruefsumme_bytes(SCAN))}),
         datei=q("2026-11-16T19-00-00_scan.md"), regelangabe="Regel 1", teil="liegt aber nicht neben der Quelle"),
    fall("R21", "SOLL", "Ein Original heißt `zettel-scan.original.png` statt wie seine Quelle.",
         neu({q("2026-11-18T08-00-00_zettel.md"): quelle(
                  "q-2026-11-18-080000", "2026-11-18T08:00:00+01:00", "handschrift", "notizbuch-scan",
                  "Abschrift eines Zettels.\n", original="zettel-scan.original.png", summe=pruefsumme_bytes(SCAN)),
              q("zettel-scan.original.png"): SCAN}),
         stufe=pf.HINWEIS, datei=q("2026-11-18T08-00-00_zettel.md"), regelangabe=AUFBAU, teil="Original heißt zettel-scan"),
    fall("R22", "MUSS", "Kein Bruch im Ordner, weil ein einzelner Zustand nicht zeigt, ob eine Quelle früher anders war."),
    fall("R23", "MUSS", "In `briefe/` liegt `einkaufszettel.txt`.", neu({"briefe/einkaufszettel.txt": "Mehl, Salz, Hefe.\n"}),
         datei="briefe/einkaufszettel.txt", regelangabe="Festlegung 6", teil="nur Dateien mit der Endung .md"),
    fall("R24", "MUSS", "Im Kopf einer Themenseite fehlt `geaendert`.",
         neu({"themen/ohne-datum.md": seite("", "", "", "", f"Die Regentonne wird Ende November geleert. [{Q2}]\n",
                                            felder=["titel: Ohne Datum", "erstellt: 2026-11-26", "von: carl"])}),
         datei="themen/ohne-datum.md", regelangabe="Kopf einer Themenseite", teil="„geaendert“ fehlt"),
    fall("R25", "MUSS", "Auf der Seite des Menschen steht der Verweis `[Q-2026-11-12-183000]`.",
         anhaengen("themen/werkstatt/fahrrad.md", f"\nDie Kette wurde im Herbst gereinigt und geölt. [Q{Q3[1:]}]\n"),
         datei="themen/werkstatt/fahrrad.md", regelangabe="Regel 2", teil="hat nicht die Form aus v0"),
    fall("R26", "MUSS", "Ein Brief verweist auf `q-2025-01-01-000000`, die es nicht gibt.",
         anhaengen("briefe/2026-11-21_wochenrueckblick.md",
                   "\nDie alte Kette wurde im Januar 2025 getauscht. [q-2025-01-01-000000]\n"),
         datei="briefe/2026-11-21_wochenrueckblick.md", regelangabe="Regel 2", teil="zeigt auf keine Quelle in quellen/"),
    fall("R27", "MUSS", "Eine neue Seite von Carl enthält eine Aussage ohne jeden Verweis.",
         neu({"themen/nachbarschaft.md": seite("Nachbarschaft", "2026-11-26", "2026-11-26", "carl",
                                               "Das Straßenfest findet im Juni statt.\n")}),
         stufe=pf.HINWEIS, datei="themen/nachbarschaft.md", regelangabe="Regel 2", teil="keinen einzigen Verweis"),
    fall("R28", "MUSS", "Zeile 12 im Protokoll hat kein `wer`.",
         anhaengen("protokoll.jsonl", zeile(wann="2026-11-26T10:05:00+01:00", datei="themen/brot-backen.md", quelle=Q1) + "\n"),
         datei="protokoll.jsonl", regelangabe="Festlegung 3", teil="fehlt das Feld „wer“"),
    fall("R29", "MUSS", "Zeile 13 im Protokoll schreibt `wann` als `26.11.2026 10:15`.",
         anhaengen("protokoll.jsonl", zeile(wann="26.11.2026 10:15", datei="kern.md", quelle=Q4, wer="mensch") + "\n"),
         stufe=pf.HINWEIS, datei="protokoll.jsonl", regelangabe=AUFBAU, teil="nicht als Zeitpunkt"),
    fall("R30", "MUSS", "Zeile 14 im Protokoll sagt `wer: carl` und nennt keine `quelle`.",
         anhaengen("protokoll.jsonl",
                   zeile(wann="2026-11-26T10:10:00+01:00", datei="themen/gemeinschaftsgarten.md", wer="carl") + "\n"),
         datei="protokoll.jsonl", regelangabe=AUFBAU, teil="nennt aber keine Quelle"),
    erlaubnis("R31"),
    fall("R32", "MUSS", "Kein Bruch im Ordner, weil eine fehlende Zeile im Protokoll keine Spur hinterlässt."),
    fall("R33", "MUSS", "Ein Brief ist in Latin-1 gespeichert, nicht in UTF-8.",
         neu({"briefe/2026-11-22_gruesse.md": "Grüße aus dem Garten.\n".encode("latin-1")}),
         datei="briefe/2026-11-22_gruesse.md", regelangabe="Regel 4", teil="kein gültiges UTF-8"),
    fall("R34", "MUSS", "Ein Original liegt im erfundenen Format `.xyz`.",
         neu({q("2026-11-17T20-00-00_eigenformat.md"): quelle(
                  "q-2026-11-17-200000", "2026-11-17T20:00:00+01:00", "dokument", "unbekanntes-programm",
                  "Abschrift eines Dokuments in einem Format, das kein anderes Programm öffnet.\n",
                  original="2026-11-17T20-00-00_eigenformat.original.xyz", summe=pruefsumme_bytes(XYZ)),
              q("2026-11-17T20-00-00_eigenformat.original.xyz"): XYZ}), stufe=None),
    fall("R35", "MUSS", "Ganz oben liegt `suchindex.json`, aus den Quellen des Ordners berechnet.",
         lambda d: d.update({"suchindex.json": suchindex(d)}),
         stufe=pf.HINWEIS, datei="suchindex.json", regelangabe="Regel 5", teil="außerhalb von .carl/"),
    fall("R36", "MUSS", "In `werkzeuge/` zeigt ein symbolischer Link aus dem Ordner hinaus.", lambda d: None,
         links={"werkzeuge/verknuepfung": "../../ausserhalb-des-gedaechtnisses.md"},
         datei="werkzeuge/verknuepfung", regelangabe="Regel 6", teil="aus dem Gedächtnisordner hinaus"),
    fall("R37", "MUSS", "Kein Bruch im Ordner, weil ein Löschen am Papierkorb vorbei keine Spur hinterlässt."),
    erlaubnis("R38"),
]


def scheitert_dateien():
    dateien, links = besteht_dateien(), {}
    for f in FAELLE:
        if f.aendern:
            f.aendern(dateien)
            links.update(f.links)
    return dateien, links


def mit_einem_bruch(f):
    dateien = besteht_dateien()
    f.aendern(dateien)
    return dateien, dict(f.links)


STUFE_KURZ = {pf.VERSTOSS: "Verstoß", pf.HINWEIS: "Hinweis", None: "keine Meldung"}


def kurztabelle():
    """Die Tabelle aus format-v0.md, Abschnitt 14: Regel, Änderung, erwartete Stufe."""
    zeilen = ["| Regel | Änderung im Ordner | erwartete Stufe |", "| --- | --- | --- |"]
    zeilen += [f"| {f.regel} | {f.was} | {STUFE_KURZ[f.stufe] if f.aendern else '–'} |" for f in FAELLE]
    return "\n".join(zeilen)


# --- Hilfsprüfer nach dem Text, begrenzt auf die Brüche der Beispiele (format-v0.md, Abschnitt 14) ---
# Ohne Code aus dem Werkzeug geschrieben, nach dem Wortlaut von format-v0.md mit dessen „Gilt für …“. Ob ein Satz eine
# Aussage ist (R7, R27), liest nur ein Mensch: Dazu gibt indizien() ein Indiz aus, und das Urteil steht in URTEILE.
MASCHINELL = ("R1", "R2", "R3", "R4", "R5", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "R16", "R18",
              "R19", "R19a", "R20", "R21", "R23", "R24", "R25", "R26", "R28", "R29", "R30", "R33", "R36")
VON_HAND = ("R7", "R27")
ARTEN = ("handschrift", "sprache", "text", "dokument", "gespraech", "bild")
QUELLE_PFLICHT = ("id", "erfasst", "art", "herkunft", "sprache", "sha256")
THEMA_PFLICHT = ("titel", "erstellt", "geaendert", "von")
NAME_R10 = re.compile(r"(\d{4})-(\d{2})-(\d{2})T(\d{2})-(\d{2})-(\d{2})_(.+)\.md", re.ASCII)
ZEIT_R13 = re.compile(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(Z|[+-](\d{2}):(\d{2}))", re.ASCII)
ID_R14 = re.compile(r"q-(\d{4})-(\d{2})-(\d{2})-(\d{2})(\d{2})(\d{2})(-(?:[2-9]|[1-9]\d+))?", re.ASCII)
SHA_R18 = re.compile(r"[0-9a-fA-F]{64}")
GEMEINT_R25 = re.compile(r"\[\s*[qQ][-‐‑‒–—―−﹘﹣－]\d")
FORM_R25 = re.compile(r"\[(q-\d{4}-\d{2}-\d{2}-\d{6}(?:-(?:[2-9]|[1-9]\d+))?)"
                      r"(?:\s+(?:§\d+|\d{2}:\d{2}:\d{2}|entfernt \d{4}-\d{2}-\d{2}))?\]", re.ASCII)


def zeitpunkt(wert):
    """Die sechs Teile eines Zeitpunkts in der Schreibweise von R13, sonst None. Der Abstand zur Weltzeit hat Stunden
    von 00 bis 23 und Minuten von 00 bis 59."""
    m = ZEIT_R13.fullmatch(wert) if isinstance(wert, str) else None
    if not m or (m.group(7) != "Z" and (int(m.group(8)) > 23 or int(m.group(9)) > 59)):
        return None
    try:
        datetime(*(int(x) for x in m.groups()[:6]))
    except ValueError:
        return None
    return m.groups()[:6]


def json_streng(text):
    """JSON nach R2: kein Feld zweimal im selben Objekt, keine Werte wie NaN."""
    def paare(liste):
        felder = {}
        for k, v in liste:
            if k in felder:
                raise ValueError(k)
            felder[k] = v
        return felder

    def konstante(name):
        raise ValueError(name)
    return json.loads(text, object_pairs_hook=paare, parse_constant=konstante)


def themenkopf_falsch(text):
    """R24 (und über R5 für kern.md): Kopf mit titel, erstellt, geaendert, von."""
    gelesen = kopf_lesen(text)
    if gelesen is None:
        return True
    felder, alle, _ = gelesen
    if any(len(set(alle.get(k, []))) > 1 or not felder.get(k) for k in THEMA_PFLICHT):
        return True
    for k in ("erstellt", "geaendert"):
        try:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", felder[k], re.ASCII):
                return True
            datetime.strptime(felder[k], "%Y-%m-%d")
        except ValueError:
            return True
    return felder["von"] not in ("carl", "mensch")


def regeln_nach_text(dateien, links=None):
    """Gibt {Regel: [Stellen]} für Regeln aus MASCHINELL zurück.

    Keine vollständige zweite Umsetzung von format-v0.md. Die Funktion prüft die Brüche, die in beispiel-scheitert und
    in den Spielarten liegen, und dass beispiel-besteht keinen dieser Brüche enthält. Für andere Ordner und andere
    Randfälle ist allein der Text maßgeblich: Meldet die Funktion dort etwas anderes als der Text, gilt der Text.
    R7 und R27 prüft sie nicht, die beurteilt ein Mensch (indizien, URTEILE)."""
    links = links or {}
    verletzt = {}

    def bruch(regel, wo):
        verletzt.setdefault(regel, []).append(wo)

    arten = {}
    for rel in list(dateien) + list(links):
        teile = rel.split("/")
        for i in range(1, len(teile)):
            arten["/".join(teile[:i])] = "ordner"
    arten.update({rel: "datei" for rel in dateien})
    arten.update({rel: "link" for rel in links})

    def kinder(rel):
        return sorted(r for r in arten if r.startswith(rel + "/") and "/" not in r[len(rel) + 1:])

    def text(rel):
        try:
            return dateien[rel] if isinstance(dateien[rel], str) else dateien[rel].decode("utf-8")
        except UnicodeDecodeError:
            return None

    # R36: Ein Link zeigt aus dem Ordner hinaus, auch nur unterwegs, oder nennt einen festen Pfad. Trifft der Weg auf
    # einen weiteren Link im Ordner, geht es an dessen Ziel weiter (Linkkette). Jeder Link auf dem Weg wird für sich
    # aufgelöst, bevor der Rest des Weges weitergeht. So zählt ein Link, der mehrmals vorkommt (werkzeuge/b → . in
    # b/b/../../aussen), jedes Mal, und nur ein Link, der zu seiner eigenen Auflösung gebraucht wird, ist ein Kreis.
    def endet(link, unterwegs=frozenset()):
        """Der Ort, an dem link endet, als Liste von Namen; "hinaus"; oder None bei einem Kreis."""
        if links[link].startswith("/"):
            return "hinaus"
        if link in unterwegs:
            return None
        ort = link.split("/")[:-1]
        for teil in (t for t in links[link].split("/") if t not in ("", ".")):
            if teil == "..":
                if not ort:
                    return "hinaus"
                ort = ort[:-1]
            elif arten.get("/".join(ort + [teil])) == "link":
                ort = endet("/".join(ort + [teil]), unterwegs | {link})
                if not isinstance(ort, list):
                    return ort
            else:
                ort = ort + [teil]
        return ort

    # Grenze: Die Auflösung ruft sich je Glied einer Kette selbst auf. Eine Kette, länger als Python das erlaubt
    # (rund 1.000 Glieder), bricht ab; dann meldet der Hilfsprüfer das, statt ein Ergebnis zu behaupten. Für solche
    # Ordner gilt allein der Text. In den Beispielen und Spielarten hat keine Kette mehr als drei Glieder.
    def endet_sicher(rel):
        try:
            return endet(rel)
        except RecursionError:
            raise SystemExit(f"Hilfsprüfer: Die Linkkette ab {rel} ist zu lang zum Auflösen; nicht geprüft.")

    hinaus = {rel for rel in links if endet_sicher(rel) == "hinaus"}
    for rel in sorted(hinaus):
        bruch("R36", rel)

    # R1: der Aufbau ganz oben. Ein Link dort, der hinaus zeigt, fällt unter R36.
    for name, soll in [("carl.json", "datei"), ("kern.md", "datei"), ("protokoll.jsonl", "datei")] + [
            (o, "ordner") for o in ("quellen", "themen", "briefe", "werkzeuge", "papierkorb", ".carl")]:
        pflicht = name in ("carl.json", "kern.md")
        if name not in hinaus and (arten.get(name) != soll if pflicht else arten.get(name, soll) != soll):
            bruch("R1", name)

    # R8: Jahre, Monate, keine Ordner im Monat. .DS_Store zählt nicht, Links regelt allein R36 (E18).
    monatsdateien = []
    for j in kinder("quellen") if arten.get("quellen") == "ordner" else []:
        if arten[j] == "link" or j.endswith("/.DS_Store"):
            continue
        if arten[j] != "ordner" or not re.fullmatch(r"\d{4}", j.rsplit("/", 1)[1], re.ASCII):
            bruch("R8", j)
            continue
        for m in kinder(j):
            if arten[m] == "link" or m.endswith("/.DS_Store"):
                continue
            if arten[m] != "ordner" or not re.fullmatch(r"0[1-9]|1[0-2]", m.rsplit("/", 1)[1]):
                bruch("R8", m)
                continue
            for e in kinder(m):
                if arten[e] == "ordner":
                    bruch("R8", e)
                elif arten[e] == "datei":
                    monatsdateien.append(e)

    # R9 bis R21 und R19a für jede Quelle; Originale merken für R33.
    originale = {e for e in monatsdateien if ".original." in e.rsplit("/", 1)[1].lower()}
    ids = {}
    for rel in [e for e in monatsdateien if ist_quelle(e)]:
        ordner, name = rel.rsplit("/", 1)
        jahr, monat = ordner.split("/")[1:]
        teile = NAME_R10.fullmatch(name)
        if not teile:
            bruch("R10", rel)
        inhalt = text(rel)
        if inhalt is None:
            continue
        gelesen = kopf_lesen(inhalt)
        if gelesen is None:
            bruch("R11", rel)
            continue
        felder, alle, roh = gelesen
        unklar = {k for k, w in alle.items() if k in QUELLE_PFLICHT + ("original",) and len(set(w)) > 1}
        if unklar or any(not felder.get(k) for k in QUELLE_PFLICHT):
            bruch("R11", rel)
        wert = {k: v for k, v in felder.items() if k not in unklar and v}
        if "art" in wert and wert["art"] not in ARTEN:
            bruch("R12", rel)
        zeit = zeitpunkt(wert["erfasst"]) if "erfasst" in wert else None
        if "erfasst" in wert and zeit is None:
            bruch("R13", rel)
        kennung = ID_R14.fullmatch(wert["id"]) if "id" in wert else None
        if "id" in wert:
            ids.setdefault(wert["id"], []).append(rel)
            if not kennung:
                bruch("R14", rel)
        if zeit and (jahr, monat) != zeit[:2]:
            bruch("R9", rel)
        if zeit and kennung and teile:
            zahl = kennung.group(7)
            if not (teile.groups()[:6] == zeit == kennung.groups()[:6]) or (zahl and not teile.group(7).endswith(zahl)):
                bruch("R15", rel)
        summe = wert.get("sha256")
        summe_ok = bool(summe and SHA_R18.fullmatch(summe))
        if summe and not summe_ok:
            bruch("R18", rel)
        if "original" in unklar:
            continue
        original = wert.get("original")
        if original:
            if "/" in original or "\\" in original or original in (".", "..") or any(
                    ord(c) < 32 or ord(c) == 127 for c in original):
                bruch("R20", rel)
                continue
            rel_o = f"{ordner}/{original}"
            originale.add(rel_o)
            if rel_o in hinaus:
                continue   # ein Original, das als Link hinaus zeigt, fällt statt unter R20 unter R36
            if arten.get(rel_o) != "datei":
                bruch("R20", rel)
                continue
            if summe_ok and pruefsumme_bytes(als_bytes(dateien[rel_o])) != summe.lower():
                bruch("R19", rel)
            if not re.fullmatch(re.escape(name[:-3]) + r"\.original\.[^./]+", original):
                bruch("R21", rel)
        else:
            if summe_ok and hashlib.sha256(roh.strip().encode("utf-8")).hexdigest() != summe.lower():
                bruch("R19", rel)
            if roh[:1].isspace() or any(z != z.rstrip() for z in roh.split("\n")):
                bruch("R19a", rel)
    for kennung, wo in sorted(ids.items()):
        if len(wo) > 1 and ID_R14.fullmatch(kennung):
            bruch("R16", ", ".join(wo))

    # R33: UTF-8 außer in .carl/, werkzeuge/, papierkorb/ und außer Originalen und Dateien, die genau .DS_Store heißen.
    for rel, art in sorted(arten.items()):
        if (art == "datei" and not rel.startswith((".carl/", "werkzeuge/", "papierkorb/")) and rel not in originale
                and rel.rsplit("/", 1)[-1] != ".DS_Store" and text(rel) is None):
            bruch("R33", rel)

    # R2 bis R4: carl.json.
    if arten.get("carl.json") == "datei" and text("carl.json") is not None:
        try:
            daten = json_streng(text("carl.json"))
        except ValueError:
            daten = None
        if not isinstance(daten, dict):
            bruch("R2", "carl.json")
        else:
            if daten.get("format") != "v0":
                bruch("R3", "carl.json")
            if not (isinstance(daten.get("name"), str) and daten["name"].strip()):
                bruch("R4", "carl.json")

    # R25 und R26 in themen/, briefe/ und kern.md (E3). R26 zählt Quellen im Papierkorb mit (E19): eine Datei auf .md
    # ohne .original. im Namen, die UTF-8 ist und mit einem Kopf mit id beginnt.
    im_papierkorb = set()
    for rel, art in arten.items():
        if (art == "datei" and rel.startswith("papierkorb/") and rel.lower().endswith(".md")
                and ".original." not in rel.rsplit("/", 1)[-1].lower() and text(rel) is not None):
            gelesen = kopf_lesen(text(rel))
            if gelesen and gelesen[0].get("id"):
                im_papierkorb.add(gelesen[0]["id"])

    def verweise(rel, inhalt):
        for gemeint in GEMEINT_R25.finditer(inhalt):
            form = FORM_R25.match(inhalt, gemeint.start())
            if not form:
                bruch("R25", f"{rel}: {inhalt[gemeint.start():gemeint.start() + 30].splitlines()[0]}")
            elif form.group(1) not in ids and form.group(1) not in im_papierkorb:
                bruch("R26", f"{rel}: {form.group(0)}")

    # R5: kern.md.
    if arten.get("kern.md") == "datei" and text("kern.md") is not None:
        if themenkopf_falsch(text("kern.md")):
            bruch("R5", "kern.md")
        verweise("kern.md", text("kern.md"))

    # R23, R24: themen/ und briefe/.
    for rel, art in sorted(arten.items()):
        if art != "datei" or not rel.startswith(("themen/", "briefe/")) or rel.endswith("/.DS_Store"):
            continue
        if not rel.endswith(".md"):
            bruch("R23", rel)
        inhalt = text(rel)
        if inhalt is None:
            continue
        verweise(rel, inhalt)
        if rel.startswith("themen/") and rel.endswith(".md") and themenkopf_falsch(inhalt):
            bruch("R24", rel)

    # R2, R28 bis R30 (mit der Ausnahme R31): protokoll.jsonl.
    if arten.get("protokoll.jsonl") == "datei" and text("protokoll.jsonl") is not None:
        zeilen = text("protokoll.jsonl").replace("\r\n", "\n").replace("\r", "\n").split("\n")
        if zeilen and zeilen[-1] == "":
            zeilen.pop()
        for nr, z in enumerate(zeilen, 1):
            wo = f"protokoll.jsonl, Zeile {nr}"
            try:
                eintrag = json_streng(z)
            except ValueError:
                eintrag = None
            if not isinstance(eintrag, dict):
                bruch("R2", wo)
                continue
            wann = eintrag.get("wann")
            if not all(isinstance(eintrag.get(k), str) and eintrag[k].strip() for k in ("wann", "datei")) \
                    or eintrag.get("wer") not in ("carl", "mensch"):
                bruch("R28", wo)
            if isinstance(wann, str) and wann.strip() and zeitpunkt(wann) is None:
                bruch("R29", wo)
            leer = eintrag.get("quelle") in (None, "", [])
            wert = eintrag.get("quelle")
            ist_id = (isinstance(wert, str) and ID_R14.fullmatch(wert)) or (
                isinstance(wert, list) and wert and all(isinstance(x, str) and ID_R14.fullmatch(x) for x in wert))
            if (eintrag.get("wer") == "carl" and leer) or (not leer and not ist_id):
                bruch("R30", wo)
    return verletzt


def indizien(dateien):
    """Indizien für R7 und R27, kein Beweis: kern.md oder eine Themenseite von Carl, die Text, aber keinen einzigen
    Verweis trägt. Ob in dem Text eine Aussage steht, liest nur ein Mensch (Abschnitt 3). [(Regel, Datei, Text)]"""
    funde = []
    for rel, inhalt in sorted(dateien.items()):
        regel = "R7" if rel == "kern.md" else "R27" if rel.startswith("themen/") and rel.endswith(".md") else None
        if regel is None or not isinstance(inhalt, str):
            continue
        gelesen = kopf_lesen(inhalt)
        if regel == "R27" and not (gelesen and gelesen[0].get("von") == "carl"):
            continue
        koerper = gelesen[2] if gelesen else inhalt
        if koerper.strip() and not GEMEINT_R25.search(koerper):
            funde.append((regel, rel, koerper))
    return funde


# Von Hand beurteilt: Zu jedem Indiz, das ein Lauf findet, steht hier ein beim Lesen gefälltes Urteil über genau diesen
# Text (format-v0.md, Abschnitt 14, und E16).
# Ein Urteil gilt nur für den Text, über den es gefällt wurde. Ein Indiz ohne Urteil lässt den Lauf scheitern.
Urteil = namedtuple("Urteil", "regel datei text verletzt grund")
URTEILE = [
    Urteil("R7", "kern.md", "Backt Brot mit Sauerteig.\n\nFührt den Gießplan für den Gemeinschaftsgarten.\n\n"
                            "Reinigt und ölt die Fahrradkette selbst, bevor sie in die Werkstatt kommt.\n\n"
                            "Möchte kürzere Antworten.\n",
           True, "vier Sätze über den Menschen, jeder eine Aussage, keiner mit Verweis"),
    Urteil("R27", "themen/nachbarschaft.md", "Das Straßenfest findet im Juni statt.\n",
           True, "eine Aussage über die Welt, von Carl geschrieben, ohne Verweis"),
    Urteil("R27", "themen/siehe-auch.md", "Siehe auch [Brot backen](brot-backen.md).\n",
           False, "nur ein Querverweis auf eine andere Themenseite, nach Abschnitt 3 keine Aussage"),
]


def nach_dem_text(dateien, links=None):
    """Die Regeln aus regeln_nach_text (mit deren Grenze) und dazu R7 und R27, wo ein Mensch ein Indiz als Bruch
    beurteilt hat. Gibt ({Regel: [Stellen]}, [(Regel, Datei, Urteil oder None)])."""
    verletzt = regeln_nach_text(dateien, links)
    beurteilt = []
    for regel, datei, koerper in indizien(dateien):
        urteil = next((u for u in URTEILE if (u.regel, u.datei, u.text) == (regel, datei, koerper)), None)
        beurteilt.append((regel, datei, urteil))
        if urteil and urteil.verletzt:
            verletzt.setdefault(regel, []).append(datei)
    return verletzt, beurteilt


# --- Bauen, Lesen, Vergleichen ---
def schreiben(wurzel, dateien, links=None):
    for rel, inhalt in sorted(dateien.items()):
        pfad = os.path.join(wurzel, *rel.split("/"))
        os.makedirs(os.path.dirname(pfad), exist_ok=True)
        with open(pfad, "wb") as f:
            f.write(als_bytes(inhalt))
    for rel, ziel in sorted((links or {}).items()):
        pfad = os.path.join(wurzel, *rel.split("/"))
        os.makedirs(os.path.dirname(pfad), exist_ok=True)
        os.symlink(ziel, pfad)


def bauen(ziel):
    besteht, scheitert = os.path.join(ziel, BESTEHT), os.path.join(ziel, SCHEITERT)
    for ordner in (besteht, scheitert):
        if os.path.lexists(ordner):
            print(f"{ordner} gibt es schon. Nichts gebaut. Nenne mit --bauen <Ordner> einen anderen Ort.", file=sys.stderr)
            return 2
    schreiben(besteht, besteht_dateien())
    schreiben(scheitert, *scheitert_dateien())
    print(f"Gebaut: {besteht} und {scheitert}")
    return 0


def abbild(wurzel):
    """Jeder Eintrag unter wurzel mit Art und Prüfsumme (Dateien) oder Ziel (Links). .DS_Store zählt nicht mit, weil
    macOS die Datei beim Öffnen im Finder von selbst anlegt."""
    bild = {}
    for ordner, unterordner, dateien in os.walk(wurzel, followlinks=False):
        for name in unterordner + dateien:
            if name == ".DS_Store":
                continue
            pfad = os.path.join(ordner, name)
            rel = os.path.relpath(pfad, wurzel).replace(os.sep, "/")
            s = os.lstat(pfad)
            if stat.S_ISLNK(s.st_mode):
                bild[rel] = ("link", os.readlink(pfad))
            elif stat.S_ISREG(s.st_mode):
                with open(pfad, "rb") as f:
                    bild[rel] = ("datei", pruefsumme_bytes(f.read()))
            else:
                bild[rel] = ("ordner" if stat.S_ISDIR(s.st_mode) else "sonstiges", "")
    return bild


def von_der_platte(wurzel):
    """Alle gewöhnlichen Dateien unter wurzel: Text als str, alles andere als bytes."""
    dateien = {}
    for ordner, _, namen in os.walk(wurzel):
        for name in namen:
            pfad = os.path.join(ordner, name)
            if stat.S_ISREG(os.lstat(pfad).st_mode):
                with open(pfad, "rb") as f:
                    daten = f.read()
                try:
                    daten = daten.decode("utf-8")
                except UnicodeDecodeError:
                    pass
                dateien[os.path.relpath(pfad, wurzel).replace(os.sep, "/")] = daten
    return dateien


def vergleichen(neu_gebaut, vorhanden):
    a, b = abbild(neu_gebaut), abbild(vorhanden)
    unterschiede = []
    for rel in sorted(set(a) | set(b)):
        x, y = a.get(rel, ("fehlt", "")), b.get(rel, ("fehlt", ""))
        if x[0] != y[0]:
            unterschiede.append(f"{rel}: neu gebaut {x[0]}, im Ordner {y[0]}")
        elif x != y:
            unterschiede.append(f"{rel}: " + ("anderer Inhalt" if x[0] == "datei" else "anderes Linkziel"))
    return unterschiede


def lauf(name):
    """Startet das Werkzeug im Ordner dieses Skripts mit dem Namen des Beispielordners, damit die Ausgabe keinen Pfad
    mit dem Namen des Rechners oder des Benutzers trägt."""
    ergebnis = subprocess.run([sys.executable, "-B", WERKZEUG, name], capture_output=True, cwd=HIER)
    return ergebnis.returncode, ergebnis.stdout.decode("utf-8"), ergebnis.stderr.decode("utf-8", "replace")


def passt(m, f):
    return (m.stufe == f.stufe and (m.datei == f.datei or m.datei.startswith(f.datei + ", Zeile "))
            and f.regelangabe in m.regel and f.teil in pf.satz(m))


def nach_nummer(regeln):
    return sorted(regeln, key=lambda r: (int(re.sub(r"\D", "", r)), r))


def regeln_kurz(verletzt):
    return ", ".join(nach_nummer(verletzt)) or "keine"


def stellen_kurz(je_regel):
    """{Regel: Zahl der Stellen} als „R36 an 2 Stellen, R13 an 1 Stelle“."""
    return ", ".join(f"{r} an {je_regel[r]} Stelle{'' if je_regel[r] == 1 else 'n'}" for r in nach_nummer(je_regel)) or "keine"


def anker(ueberschrift):
    """Die Sprungmarke einer Überschrift, wie GitHub sie bildet: klein, ohne Satzzeichen, Leerzeichen als Bindestrich."""
    return re.sub(r"[^\w\- ]", "", ueberschrift.strip().lower()).replace(" ", "-")


def ueberschriften(dokument):
    """[(Ebene, Sprungmarke)] aller Überschriften außerhalb von Codeblöcken. Eine doppelte Marke bekommt wie bei
    GitHub -1, -2 und so weiter."""
    liste, im_code, gezaehlt = [], False, Counter()
    for z in dokument.split("\n"):
        if z.startswith("```"):
            im_code = not im_code
            continue
        m = None if im_code else re.match(r"(#{1,6}) (.+)$", z)
        if m:
            marke = anker(m.group(2))
            liste.append((len(m.group(1)), marke if not gezaehlt[marke] else f"{marke}-{gezaehlt[marke]}"))
            gezaehlt[marke] += 1
    return liste


# --- Spielarten von beispiel-besteht: Abweichungen (format-v0.md, Abschnitt 17) und Gegenproben (S-Nummern) ---
# text: welche Regeln die Spielart nach dem Text verletzt, als Menge (je Regel eine Stelle) oder als {Regel: Zahl der
# Stellen}; heute: (Verstöße, Hinweise) des Werkzeugs in der Fassung vom 10. Dezember 2026. Meldet es nach einem
# Nachziehen anders, endet dieses Skript mit 1, und Abschnitt 17 braucht eine neue Fassung.
Spielart = namedtuple("Spielart", "nr was text heute aendern links", defaults=(None,))
ORIGINAL_PNG = "quellen/2026/10/2026-10-18T07-15-00_sauerteig.original.png"


def original_nach(rel_neu):
    """Das PNG-Original zieht nach rel_neu um. An seiner Stelle liegt ein Link (in der Spielart angegeben)."""
    def aendern(d):
        inhalt = d.pop(ORIGINAL_PNG)
        if rel_neu:
            d[rel_neu] = inhalt
    return aendern


def quelle_mit_abstand(abstand):
    return neu({q("2026-11-26T10-00-00_abstand.md"): quelle("q-2026-11-26-100000", "2026-11-26T10:00:00" + abstand,
                                                             "text", "tastatur", "Notiz mit diesem Abstand zur Weltzeit.\n")})


def leerraum_am_zeilenende(d):
    inhalt = quelle("q-2026-11-26-110000", "2026-11-26T11:00:00+01:00", "text", "tastatur",
                    "Notiz mit Leerzeichen am Ende der ersten Zeile.   \nZweite Zeile.\n")
    nach_wortlaut = "\n".join(z.rstrip() for z in kopf_lesen(inhalt)[2].split("\n")).rstrip()
    d[q("2026-11-26T11-00-00_leerraum.md")] = inhalt.replace(pruefsumme_text(inhalt),
                                                            pruefsumme_bytes(nach_wortlaut.encode("utf-8")))


def md_original(name_original):
    def aendern(d):
        abschrift = "# Tagebuch\n\nEin Eintrag, aus einem anderen Notizprogramm übernommen.\n"
        d[q(name_original)] = abschrift
        d[q("2026-11-26T15-00-00_tagebuch.md")] = quelle(
            "q-2026-11-26-150000", "2026-11-26T15:00:00+01:00", "dokument", "notizprogramm",
            "Ein Tagebucheintrag, als Markdown-Datei übernommen.\n", original=name_original,
            summe=pruefsumme_bytes(abschrift.encode("utf-8")))
    return aendern


def protokoll_mit(*zeilen):
    return anhaengen("protokoll.jsonl", "".join(z + "\n" for z in zeilen))


SPIELARTEN = [
    Spielart("W1", "Prüfsumme nach dem Wortlaut von C43, Punkt 1 (Leerraum am Ende jeder Zeile entfernt), über einen "
                   "Text mit Leerzeichen am Zeilenende", {"R19", "R19a"}, (1, 0), leerraum_am_zeilenende),
    Spielart("W2", "Protokollzeile mit wer: mensch ohne quelle (erlaubt nach R31)", set(), (0, 1),
             protokoll_mit(zeile(wann="2026-11-26T12:00:00+01:00", datei="themen/werkstatt/fahrrad.md", wer="mensch"))),
    Spielart("W3a", "Protokollzeile mit wann in anderer Schreibweise (Leerzeichen statt T)", {"R29"}, (0, 0),
             protokoll_mit(zeile(wann="2026-11-26 12:00:00+01:00", datei="kern.md", quelle=Q4, wer="mensch"))),
    Spielart("W3b", "Protokollzeile mit wann: gestern", {"R29"}, (0, 1),
             protokoll_mit(zeile(wann="gestern", datei="kern.md", quelle=Q4, wer="mensch"))),
    Spielart("W4", "Dritte Quelle einer Sekunde (-3) ohne Quelle mit -2 (erlaubt nach R17)", set(), (1, 1),
             neu({q("2026-11-12T18-30-00_kette-3.md"): quelle(Q3 + "-3", "2026-11-12T18:30:00+01:00", "text", "tastatur",
                                                              "Dritte Notiz derselben Sekunde.\n")})),
    Spielart("W5", "erfasst mit Z statt Abstand zur Weltzeit (erlaubt nach R13)", set(), (1, 0),
             neu({q("2026-11-26T09-00-00_weltzeit.md"): quelle("q-2026-11-26-090000", "2026-11-26T09:00:00Z", "text",
                                                               "tastatur", "Notiz mit Z.\n")})),
    Spielart("W6", "Themenseite mit der Endung .MD", {"R23"}, (0, 0),
             neu({"themen/GROSS.MD": seite("Groß", "2026-11-26", "2026-11-26", "carl", f"Ein Satz. [{Q1}]\n")})),
    Spielart("W7a", "kern.md ohne Verweis", {"R7"}, (0, 0), kern_ohne_verweise),
    Spielart("W7b", "kern.md mit einem Verweis auf eine Quelle, die es nicht gibt", {"R26"}, (0, 0),
             ersetzen("kern.md", f"[{Q4}]", "[q-1999-01-01-000000]")),
    Spielart("W8", "werkzeuge/notiz.txt in Latin-1 (erlaubt nach R33)", set(), (1, 0),
             neu({"werkzeuge/notiz.txt": "Grüße".encode("latin-1")})),
    Spielart("W9", "Zweite Quelle einer Sekunde mit -2 in der id, aber ohne -2 im Dateinamen", {"R15"}, (0, 0),
             neu({q("2026-11-20T09-00-00_nachtrag.md"): quelle(Q4 + "-2", "2026-11-20T09:00:00+01:00", "text", "tastatur",
                                                              "Nachtrag zum Gespräch.\n")})),
    Spielart("W10", "Verweis ohne schließende Klammer am Ende einer Themenseite von Carl", {"R25"}, (0, 0),
             anhaengen("themen/brot-backen.md", f"\nAufgefrischt wird mit 50 g Roggenmehl. [{Q1}\n")),
    Spielart("W11", "Protokollzeile mit wer: carl und quelle: \"keine ID\"", {"R30"}, (0, 0),
             protokoll_mit(zeile(wann="2026-11-26T12:30:00+01:00", datei="themen/brot-backen.md", quelle="keine ID",
                                 wer="carl"))),
    Spielart("W12", "Leere Themenseite von Carl, nur der Kopf", set(), (0, 1),
             neu({"themen/leer.md": seite("Leer", "2026-11-26", "2026-11-26", "carl", "")})),
    Spielart("W13", "Das PNG-Original ist durch einen symbolischen Link aus dem Ordner hinaus ersetzt", {"R36"}, (2, 0),
             original_nach(None), {ORIGINAL_PNG: "../../../../ausserhalb-des-gedaechtnisses.png"}),
    Spielart("S1", "Original mit der Endung .md ohne .original. im Namen (abschrift.md)", {"R10", "R11", "R21"}, (2, 1),
             md_original("abschrift.md")),
    Spielart("S1b", "Dasselbe Original, benannt nach R21 (…_tagebuch.original.md)", set(), (0, 0),
             md_original("2026-11-26T15-00-00_tagebuch.original.md")),
    Spielart("S2", "Aufruf über einen symbolischen Link auf den Gedächtnisordner (Inhalt unverändert)", set(), (0, 1), None),
    Spielart("S3", "Das PNG-Original liegt in werkzeuge/scan.png, an seiner Stelle ein Link dorthin, also im Ordner",
             {"R20"}, (1, 1), original_nach("werkzeuge/scan.png"), {ORIGINAL_PNG: "../../../werkzeuge/scan.png"}),
    Spielart("S4", "Linkkette: werkzeuge/a zeigt auf b, werkzeuge/b auf ../../aussen", {"R36": 2}, (2, 0),
             lambda d: None, {"werkzeuge/a": "b", "werkzeuge/b": "../../aussen"}),
    Spielart("S5", "Themenseite von Carl, die nur „Siehe auch“ mit einem Markdown-Link enthält", set(), (0, 1),
             neu({"themen/siehe-auch.md": seite("Siehe auch", "2026-11-26", "2026-11-26", "carl",
                                                "Siehe auch [Brot backen](brot-backen.md).\n")})),
    Spielart("S6", "erfasst mit dem Abstand +99:99", {"R13"}, (1, 0), quelle_mit_abstand("+99:99")),
    Spielart("S6b", "erfasst mit dem Abstand -23:59, der Grenze", set(), (0, 0), quelle_mit_abstand("-23:59")),
    Spielart("S7", "Linkkette mit Restpfad: werkzeuge/a zeigt auf b/b/../../aussen, werkzeuge/b auf . (bleibt im Ordner)",
             {"R36"}, (1, 1), lambda d: None, {"werkzeuge/a": "b/b/../../aussen", "werkzeuge/b": "."}),
    Spielart("S8", "Brief mit Verweis auf eine id, die nur ein Original im Papierkorb in seinem Kopf trägt (E19)",
             {"R26"}, (1, 0), neu({
                 "papierkorb/2026-11-27/quellen/2026/11/2026-11-27T10-00-00_alt.original.md":
                     "---\nid: q-2026-11-27-100000\nerfasst: 2026-11-27T10:00:00+01:00\n---\nEin Original im Papierkorb.\n",
                 "briefe/2026-11-28_rueckblick.md": seite("Rückblick", "2026-11-28", "2026-11-28", "carl",
                                                          "Das stand in einer entfernten Notiz. [q-2026-11-27-100000]\n")})),
]


def pruefen():
    sys.stdout.reconfigure(encoding="utf-8")
    fehler = []

    def soll(ok, grund):
        if not ok:
            fehler.append(grund)
        return "erfüllt" if ok else "NICHT erfüllt"

    def nach_text(dateien, links, wo):
        """Urteil nach dem Text und je Indiz für R7 und R27 eine Zeile mit dem Urteil von Hand."""
        verletzt, beurteilt = nach_dem_text(dateien, links)
        zeilen = []
        for regel, datei, urteil in beurteilt:
            if urteil is None:
                fehler.append(f"{wo}: Indiz {regel} in {datei} ist nicht von Hand beurteilt")
                zeilen.append(f"Indiz {regel} in {datei}, NICHT von Hand beurteilt")
            else:
                zeilen.append(f"Indiz {regel} in {datei}, von Hand: {'verletzt' if urteil.verletzt else 'nicht verletzt'}, "
                              f"{urteil.grund}")
        return verletzt, zeilen

    print("Lauf: Beispielordner zu format-v0.md")
    print(f"Python {sys.version.split()[0]}. Diese Datei ist die Ausgabe von beispiele.py (liegt daneben).")
    print("Befehl im Ordner bicycle-design/: python3 -B ergebnisse/pinnwand/c1-gedaechtnisformat/beispiele.py")
    print()

    print("0. Nennen format-v0.md und dieses Skript dieselben Regeln?")
    try:
        with open(TEXT, encoding="utf-8") as datei:
            dokument = datei.read()
    except OSError:
        dokument = ""
    im_text = re.findall(r"^\*\*(R\d+[a-z]?) · (MUSS|SOLL|DARF)\.\*\*", dokument, re.M)
    in_faellen = [(f.regel, f.staerke) for f in FAELLE]
    print(f"   format-v0.md: {len(im_text)} Regeln, FAELLE: {len(in_faellen)} Regeln. Nummer, Reihenfolge und Stärke "
          f"gleich: {soll(im_text == in_faellen, 'format-v0.md und FAELLE nennen nicht dieselben Regeln')}.")
    for a, b in zip(im_text + [("–", "")] * len(in_faellen), in_faellen + [("–", "")] * len(im_text)):
        if a != b:
            print(f"     erste Abweichung: format-v0.md {a[0]} {a[1]}, FAELLE {b[0]} {b[1]}")
            break
    print("   Tabelle „Regel, Änderung, erwartete Stufe“ wörtlich in format-v0.md, Abschnitt 14: "
          + soll(kurztabelle() in dokument, "Die Tabelle in format-v0.md, Abschnitt 14, weicht von FAELLE ab") + ".")
    marken = ueberschriften(dokument)
    spruenge = re.findall(r"\]\(#([^)\s]+)\)", dokument)
    ohne_ziel = [s for s in spruenge if s not in {m for _, m in marken}]
    inhalt = dokument.split("\n## Inhalt\n", 1)[-1].split("\n## ", 1)[0]
    nicht_im_inhalt = [m for e, m in marken if e == 2 and m != "inhalt" and f"](#{m})" not in inhalt]
    print(f"   Sprungmarken: {len(spruenge)} Links auf Überschriften, jeder führt zu einer Überschrift: "
          + soll(bool(spruenge) and not ohne_ziel, f"format-v0.md: Sprungmarken ohne Überschrift: {', '.join(ohne_ziel)}") + ".")
    print("   Das Inhaltsverzeichnis verlinkt jede Überschrift der zweiten Ebene: "
          + soll(not nicht_im_inhalt, f"format-v0.md: nicht im Inhaltsverzeichnis: {', '.join(nicht_im_inhalt)}") + ".")
    for s in ohne_ziel:
        print(f"     ohne Überschrift: #{s}")
    for m in nicht_im_inhalt:
        print(f"     nicht im Inhaltsverzeichnis: #{m}")
    print()

    with tempfile.TemporaryDirectory(prefix="beispiele-") as temp:
        print("1. Lassen sich die Ordner neu bauen?")
        schreiben(os.path.join(temp, BESTEHT), besteht_dateien())
        schreiben(os.path.join(temp, SCHEITERT), *scheitert_dateien())
        for name in (BESTEHT, SCHEITERT):
            unterschiede = vergleichen(os.path.join(temp, name), os.path.join(HIER, name))
            print(f"   {name}/: " + ("neu gebaut und Eintrag für Eintrag gleich (Art, Inhalt, Linkziel)."
                                     if not unterschiede else f"{len(unterschiede)} Unterschiede:"))
            for u in unterschiede:
                print("     " + u)
            fehler += [f"{name}: {u}" for u in unterschiede]
        print()

        ergebnis = {}
        for nr, name in ((2, BESTEHT), (3, SCHEITERT)):
            vorher = abbild(os.path.join(HIER, name))
            code, aus, err = lauf(name)
            print(f"{nr}. pruefe_format.py {name}")
            print(f"   Rückgabewert: {code}. Ordner nach dem Lauf "
                  + ("unverändert." if abbild(os.path.join(HIER, name)) == vorher else "VERÄNDERT."))
            if abbild(os.path.join(HIER, name)) != vorher:
                fehler.append(f"{name}: Ordner hat sich während des Laufs verändert")
            print("   ---------------- Ausgabe ----------------")
            print("\n".join("   " + z for z in aus.rstrip("\n").split("\n")))
            if err:
                print("   ---------------- Fehlerausgabe ----------------")
                print("\n".join("   " + z for z in err.rstrip("\n").split("\n")))
            print()
            ergebnis[name] = (code, pf.pruefe(os.path.join(HIER, name)).meldungen)

        print("4. Erwartungen an beispiel-besteht/")
        code, meldungen = ergebnis[BESTEHT]
        print(f"   Werkzeug: Rückgabewert 0 und keine einzige Meldung: "
              f"{soll(code == 0 and not meldungen, 'beispiel-besteht besteht nicht ohne Meldung')} "
              f"(Rückgabewert {code}, {len(meldungen)} Meldungen).")
        verletzt, indiz = nach_text(besteht_dateien(), {}, BESTEHT)
        print(f"   Text (regeln_nach_text, begrenzt auf die Brüche der Beispiele, {len(MASCHINELL)} Regeln, dazu "
              f"{' und '.join(VON_HAND)} von Hand je Indiz): keiner dieser Brüche gefunden: "
              f"{soll(not verletzt, 'beispiel-besteht verletzt nach dem Text ' + regeln_kurz(verletzt))}"
              f" (verletzt: {regeln_kurz(verletzt)}; Indizien: {'; '.join(indiz) or 'keine'}).")
        platte = von_der_platte(os.path.join(HIER, BESTEHT))
        print("   R35: .carl/index/suchindex.json aus den Quellen auf der Platte neu erzeugt und Byte für Byte gleich: "
              + soll(suchindex(platte) == platte.get(".carl/index/suchindex.json"),
                     "beispiel-besteht: .carl/index/suchindex.json lässt sich nicht neu erzeugen") + ".")
        print()

        print("5. Erwartungen an beispiel-scheitert/: je Regel genau eine Meldung")
        code, meldungen = ergebnis[SCHEITERT]
        zugeordnet = {}
        print("   | Regel | Änderung im Ordner | Stufe | Datei | Meldung des Werkzeugs |")
        print("   | --- | --- | --- | --- | --- |")
        for f in FAELLE:
            treffer = [m for m in meldungen if f.stufe and passt(m, f)]
            for m in treffer:
                zugeordnet.setdefault(m, []).append(f.regel)
            if not f.aendern or f.stufe is None:
                print(f"   | {f.regel} | {f.was} | {'–' if not f.aendern else 'keine Meldung'} | | |")
            elif len(treffer) == 1:
                m = treffer[0]
                print(f"   | {f.regel} | {f.was} | {STUFE_KURZ[m.stufe]} | `{m.datei}` | ({m.regel}) {m.was[0].upper()}{m.was[1:]}. |")
            else:
                print(f"   | {f.regel} | {f.was} | FEHLER | | {len(treffer)} passende Meldungen statt einer |")
                fehler.append(f"{f.regel}: {len(treffer)} passende Meldungen")
        verstoesse = sum(m.stufe == pf.VERSTOSS for m in meldungen)
        hinweise = sum(m.stufe == pf.HINWEIS for m in meldungen)
        mit_verstoss = [f.regel for f in FAELLE if f.aendern and f.stufe == pf.VERSTOSS]
        mit_hinweis = [f.regel for f in FAELLE if f.aendern and f.stufe == pf.HINWEIS]
        ohne = [pf.satz(m) for m in meldungen if m not in zugeordnet]
        doppelt = {pf.satz(m): r for m, r in zugeordnet.items() if len(r) > 1}
        print()
        print(f"   Rückgabewert {code} (erwartet 1): {soll(code == 1, 'beispiel-scheitert endet nicht mit 1')}.")
        print(f"   Verstöße: {verstoesse}, Regeln mit erwartetem Verstoß: {len(mit_verstoss)} ({', '.join(mit_verstoss)}).")
        print(f"   Hinweise: {hinweise}, Regeln mit erwartetem Hinweis: {len(mit_hinweis)} ({', '.join(mit_hinweis)}).")
        print(f"   Brüche ohne Meldung: {', '.join(f.regel for f in FAELLE if f.aendern and f.stufe is None)}. "
              f"Regeln ohne Bruch im Ordner: {', '.join(f.regel for f in FAELLE if not f.aendern)}.")
        print(f"   Meldungen, die keiner Regel zugeordnet sind: {len(ohne)}. Meldungen, die zu mehr als einer Regel "
              f"passen: {len(doppelt)}.")
        for s in ohne:
            print("     ohne Regel: " + s)
        for s, r in doppelt.items():
            print(f"     {', '.join(r)}: {s}")
        soll(verstoesse == len(mit_verstoss) and hinweise == len(mit_hinweis) and not ohne and not doppelt,
             "beispiel-scheitert: Zahl oder Zuordnung der Meldungen stimmt nicht")
        verletzt, indiz = nach_text(*scheitert_dateien(), SCHEITERT)
        erwartet = {f.regel for f in FAELLE if f.aendern and f.regel in MASCHINELL + VON_HAND}
        print(f"   Text: verletzt sind genau die {len(MASCHINELL)} Regeln aus MASCHINELL und {' und '.join(VON_HAND)} (von "
              f"Hand), alle mit einem Bruch im Ordner: "
              + soll(set(verletzt) == erwartet and set(MASCHINELL + VON_HAND) == erwartet,
                     "beispiel-scheitert: Die Regeln nach dem Text stimmen nicht") + f" (verletzt: {regeln_kurz(verletzt)}).")
        for z in indiz:
            print("     " + z + ".")
        mit_bruch = [f.regel for f in FAELLE if f.aendern]
        print(f"   Brüche im Ordner: {len(mit_bruch)}, davon {len(MASCHINELL)} maschinell nach dem Text, "
              f"{len(VON_HAND)} von Hand ({', '.join(VON_HAND)}) und "
              f"{len(mit_bruch) - len(erwartet)} weitere ({', '.join(r for r in mit_bruch if r not in erwartet)}).")
        platte = von_der_platte(os.path.join(HIER, SCHEITERT))
        print("   R35: suchindex.json ganz oben aus den Quellen auf der Platte neu erzeugt und Byte für Byte gleich, also "
              "nachweislich abgeleitet: " + soll(suchindex(platte) == platte.get("suchindex.json"),
                                                  "beispiel-scheitert: suchindex.json ist nicht aus den Quellen erzeugt") + ".")
        print()

        print("6. Einzelproben: jeder Bruch allein auf beispiel-besteht angewandt")
        print("   Erwartet: Nach dem Text ist genau die eigene Regel verletzt (bei R7 und R27 nach dem Urteil von Hand zum")
        print("   Indiz, bei Regeln, die regeln_nach_text nicht prüft: keine), und das Werkzeug gibt genau die Meldung aus")
        print("   Schritt 5 oder, wie dort, keine.")
        print("   | Regel | nach dem Text verletzt | Werkzeug | Ergebnis |")
        print("   | --- | --- | --- | --- |")
        for f in FAELLE:
            if not f.aendern:
                continue
            dateien, links = mit_einem_bruch(f)
            wurzel = os.path.join(temp, "einzeln-" + f.regel)
            schreiben(wurzel, dateien, links)
            meldungen = pf.pruefe(wurzel).meldungen
            verletzt, indiz = nach_text(dateien, links, f"Einzelprobe {f.regel}")
            text_ok = set(verletzt) == ({f.regel} if f.regel in MASCHINELL + VON_HAND else set())
            werkzeug_ok = len(meldungen) == (1 if f.stufe else 0) and all(passt(m, f) for m in meldungen)
            werkzeug = "keine Meldung" if not meldungen else "; ".join(
                f"{STUFE_KURZ.get(m.stufe, m.stufe)} ({m.regel})" for m in meldungen)
            ergebnis_ = soll(text_ok and werkzeug_ok, f"Einzelprobe {f.regel}: Text {regeln_kurz(verletzt)}, "
                                                      f"Werkzeug {len(meldungen)} Meldung(en)")
            zusatz = "" if f.regel in MASCHINELL + VON_HAND else " (Regel nicht maschinell)"
            print(f"   | {f.regel} | {regeln_kurz(verletzt)}{zusatz}{''.join('; ' + z for z in indiz)} | {werkzeug} "
                  f"| {ergebnis_} |")
        print()

        print("7. Spielarten von beispiel-besteht: Abweichungen zwischen Werkzeug und Text (W, format-v0.md, Abschnitt 17)")
        print("   und Gegenproben zum Hilfsprüfer (S). Je Spielart wird beispiel-besteht in einem temporären Ordner")
        print("   gebaut und um eine Sache geändert. Nach dem Text zählt jede Stelle, an der eine Regel verletzt ist.")
        for s in SPIELARTEN:
            dateien, links = besteht_dateien(), dict(s.links or {})
            wurzel = os.path.join(temp, "spielart-" + s.nr)
            if s.aendern:
                s.aendern(dateien)
                schreiben(wurzel, dateien, links)
                pruefung = pf.pruefe(wurzel)
            else:
                schreiben(wurzel + "-ziel", dateien)
                os.symlink(wurzel + "-ziel", wurzel)
                pruefung = pf.pruefe(wurzel)
            verletzt, indiz = nach_text(dateien, links, f"Spielart {s.nr}")
            erwartet = s.text if isinstance(s.text, dict) else dict.fromkeys(s.text, 1)
            gefunden = {r: len(w) for r, w in verletzt.items()}
            gezaehlt = (sum(m.stufe == pf.VERSTOSS for m in pruefung.meldungen),
                        sum(m.stufe == pf.HINWEIS for m in pruefung.meldungen))
            print(f"   {s.nr}. {s.was}.")
            print(f"       Text: verletzt {stellen_kurz(gefunden)} (erwartet {stellen_kurz(erwartet)}): "
                  + soll(gefunden == erwartet, f"Spielart {s.nr}: Der Text verletzt {stellen_kurz(gefunden)}") + ".")
            for r in nach_nummer(verletzt):
                print(f"         {r}: {'; '.join(verletzt[r])}")
            for z in indiz:
                print(f"         {z}.")
            print(f"       Werkzeug: Rückgabewert {pruefung.rueckgabewert()}, {gezaehlt[0]} Verstoß, {gezaehlt[1]} Hinweis "
                  f"(erwartet {s.heute[0]} und {s.heute[1]}): "
                  + soll(gezaehlt == s.heute and len(pruefung.meldungen) == sum(s.heute),
                         f"Spielart {s.nr}: Das Werkzeug meldet anders, als Abschnitt 17 beschreibt") + ".")
            for m in pruefung.meldungen:
                satz = pf.satz(m)
                for pfad in (os.path.realpath(temp), temp):
                    satz = satz.replace(pfad, "<temp>")
                print("         " + satz)
    print()
    if fehler:
        print(f"Ergebnis: {len(fehler)} Erwartung(en) NICHT erfüllt:")
        for f in fehler:
            print("  " + f)
        return 1
    print("Ergebnis: Alle Erwartungen erfüllt. beispiel-besteht/ besteht ohne Meldung und enthält keinen der Brüche aus "
          "beispiel-scheitert/ und den Spielarten. beispiel-scheitert/ bricht jede Regel, für die es einen Bruch gibt, "
          "genau einmal: Jeder Bruch verletzt allein nach dem Text nur seine Regel (R7 und R27 von Hand beurteilt), und "
          "zu jedem Bruch in beispiel-scheitert/ gibt das Werkzeug genau die erwartete Meldung. Regeln ohne Bruch dort "
          "(etwa R31) zeigen die Spielarten.")
    return 0


def main(argumente):
    if argumente[:1] == ["--bauen"] and len(argumente) <= 2:
        return bauen(argumente[1] if len(argumente) == 2 else HIER)
    if argumente:
        print(__doc__)
        return 2
    return pruefen()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
