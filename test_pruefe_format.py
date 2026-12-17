#!/usr/bin/env python3
"""Tests für pruefe_format.py.

Aufruf (im Ordner dieser Datei):
    python3 -B -m unittest -v test_pruefe_format

Jeder Test baut in einem temporären Ordner einen gültigen Kleinst-Ordner nach Gedächtnisformat v0,
macht daran genau eine Sache falsch und prüft die Meldung. Der temporäre Ordner wird danach gelöscht.
"""
import contextlib
import hashlib
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import re
import tempfile
import time
import unittest
from unittest import mock

sys.dont_write_bytecode = True          # kein __pycache__ neben dem Werkzeug
HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import pruefe_format as pf              # noqa: E402

ORIGINAL = b"%PDF-1.4 erfundenes Original fuer den Test\n\x00\x01\xff\xfe"   # absichtlich kein UTF-8
SUMME = hashlib.sha256(ORIGINAL).hexdigest()
QUELLE = "quellen/2026/12/2026-12-10T14-21-03_notiz.md"
ORIGINALDATEI = "quellen/2026/12/2026-12-10T14-21-03_notiz.original.pdf"
THEMA = "themen/fahrrad-fuer-den-geist.md"
BRIEF = "briefe/2026-12-10_gruss.md"
# Festlegung 4: kern.md trägt den Kopf einer Themenseite.
KERN = ("---\ntitel: Kern\nerstellt: 2026-12-10\ngeaendert: 2026-12-10\nvon: mensch\n---\n"
        "Ich bin eine erfundene Testperson.\n")
# Festlegung 3: Im Protokoll gelten wann, datei, quelle und wer.
ZEILE = {"wann": "2026-12-10T14:21:03+01:00", "datei": QUELLE, "quelle": "q-2026-12-10-142103", "wer": "mensch"}


def quellentext(**anders):
    felder = {"id": "q-2026-12-10-142103", "erfasst": "2026-12-10T14:21:03+01:00",
              "art": "handschrift   # handschrift, sprache, text, dokument, gespraech, bild",
              "herkunft": "remarkable", "original": "2026-12-10T14-21-03_notiz.original.pdf",
              "sprache": "de", "sha256": SUMME}
    felder.update(anders)
    kopf = "".join(f"{k}: {v}\n" for k, v in felder.items() if v is not None)
    return "---\n" + kopf + "---\nEin Fahrrad für den Geist.\n"


def schreibe(wurzel, rel, inhalt):
    pfad = os.path.join(wurzel, *rel.split("/"))
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "wb") as f:
        f.write(inhalt if isinstance(inhalt, bytes) else inhalt.encode("utf-8"))
    return pfad


def gueltiger_ordner(wurzel):
    """Der kleinste Ordner, an dem das Werkzeug nichts zu melden hat."""
    for ordner in ("quellen", "themen", "briefe", "werkzeuge", "papierkorb", ".carl"):
        os.makedirs(os.path.join(wurzel, ordner))
    schreibe(wurzel, "carl.json", json.dumps({"format": "v0", "name": "Carl"}, ensure_ascii=False))
    schreibe(wurzel, "kern.md", KERN)
    schreibe(wurzel, QUELLE, quellentext())
    schreibe(wurzel, ORIGINALDATEI, ORIGINAL)
    schreibe(wurzel, THEMA, "---\ntitel: Ein Fahrrad für den Geist\nerstellt: 2026-12-10\n"
             "geaendert: 2026-12-10\nvon: carl   # carl oder mensch, je Absatz im Protokoll\n---\n"
             "Der Leitsatz steht fest. [q-2026-12-10-142103]\n")
    schreibe(wurzel, BRIEF, "Guten Morgen. Gestern kam eine Notiz dazu. [q-2026-12-10-142103]\n")
    schreibe(wurzel, "protokoll.jsonl", json.dumps(ZEILE) + "\n")
    schreibe(wurzel, ".carl/index/einbettungen.json", "{}")
    return wurzel


def abbild(wurzel):
    """Was der Nachweis „unverändert“ erfasst: Namen, Art, Rechte, Größe, Änderungszeit, Inhalt und
    Linkziele. Zugriffszeiten erfasst er nicht, denn Lesen darf sie ändern."""
    bild = {}
    for ordner, unterordner, dateien in os.walk(wurzel, followlinks=False):
        for name in unterordner + dateien:
            pfad = os.path.join(ordner, name)
            s = os.lstat(pfad)
            eintrag = [stat.S_IFMT(s.st_mode), stat.S_IMODE(s.st_mode), s.st_mtime_ns]
            if stat.S_ISLNK(s.st_mode):
                eintrag.append(os.readlink(pfad))
            elif stat.S_ISREG(s.st_mode):
                with open(pfad, "rb") as f:
                    eintrag += [s.st_size, hashlib.sha256(f.read()).hexdigest()]
            bild[os.path.relpath(pfad, wurzel)] = eintrag
    s = os.lstat(wurzel)
    bild["."] = [stat.S_IMODE(s.st_mode), s.st_mtime_ns]
    return bild


class Grundlage(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.mkdtemp(prefix="gedaechtnis-test-")
        self.addCleanup(shutil.rmtree, self.temp, ignore_errors=True)
        self.wurzel = gueltiger_ordner(os.path.join(self.temp, "carl"))

    def meldungen(self, stufe=None):
        alle = pf.pruefe(self.wurzel).meldungen
        return [m for m in alle if stufe in (None, m.stufe)]

    def erwarte(self, stufe, datei, regel, teil, genau_ein_verstoss=True):
        """Es gibt eine Meldung dieser Stufe zu dieser Datei und Regel, deren Satz den Teil enthält."""
        alle = self.meldungen()
        passend = [m for m in alle if m.stufe == stufe and m.datei.startswith(datei)
                   and regel in m.regel and teil in pf.satz(m)]
        self.assertTrue(passend, "Meldung fehlt. Vorhanden:\n" + "\n".join(pf.satz(m) for m in alle))
        satz = pf.satz(passend[0])
        self.assertNotIn("\n", satz)
        self.assertTrue(satz.endswith("."))
        self.assertIn("; ", satz, "Der Satz sagt nicht, was zu tun ist")
        if stufe == pf.VERSTOSS and genau_ein_verstoss:
            verstoesse = [pf.satz(m) for m in alle if m.stufe == pf.VERSTOSS]
            self.assertEqual(len(verstoesse), 1, "Ein Fehler soll genau einen Verstoß ergeben:\n" + "\n".join(verstoesse))
        return passend[0]

    def kein_verstoss(self):
        verstoesse = [pf.satz(m) for m in self.meldungen(pf.VERSTOSS)]
        self.assertEqual(verstoesse, [])

    def lauf(self):
        """Startet das Werkzeug als eigenes Programm. Gibt (Rückgabewert, Ausgabe) zurück."""
        lauf = subprocess.run([sys.executable, "-B", os.path.join(HIER, "pruefe_format.py"), self.wurzel],
                              capture_output=True, timeout=60)
        return lauf.returncode, lauf.stdout.decode("utf-8")

    def haupt(self, *argumente):
        """Ruft main im selben Prozess auf. Gibt (Rückgabewert, Ausgabe, Fehlerausgabe) zurück."""
        aus, fehler = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(aus), contextlib.redirect_stderr(fehler):
            code = pf.main(list(argumente) if argumente else [self.wurzel])
        return code, aus.getvalue(), fehler.getvalue()


class GueltigerOrdner(Grundlage):
    def test_kleinst_ordner_hat_keine_meldung(self):
        self.assertEqual([pf.satz(m) for m in self.meldungen()], [])

    def test_rueckgabewert_null_und_offene_punkte_im_bericht(self):
        lauf = subprocess.run([sys.executable, "-B", os.path.join(HIER, "pruefe_format.py"), self.wurzel],
                              capture_output=True)
        text = lauf.stdout.decode("utf-8")
        self.assertEqual(lauf.returncode, 0, text)
        self.assertIn("Verstöße gegen v0: 0", text)
        self.assertIn("Was dieses Werkzeug nicht prüfen kann:", text)
        for regel in range(1, 7):
            self.assertIn(f"Regel {regel} (", text)

    def test_bericht_nennt_v0_einen_entwurf_und_erklaert_die_woerter(self):
        code, text = self.lauf()
        zeilen = text.split("\n")
        self.assertEqual(zeilen[0], "Prüfung nach Gedächtnisformat v0")
        self.assertEqual(zeilen[1], "v0 ist ein Entwurf und nicht veröffentlicht. Das Ergebnis gilt nur für diesen Entwurf.")
        # Die acht Festlegungen sind Setzungen von Claude, keine Entscheidung von nico. Das sagt jeder Lauf.
        self.assertIn("acht Festlegungen", zeilen[2])
        self.assertIn("stand/claude.md, C33", zeilen[2])
        self.assertIn("Setzungen von Claude und gelten, bis nico widerspricht", zeilen[2])
        self.assertIn("Wörter kurz erklärt:", text)
        for wort in ("UTF-8:", "JSON:", "Prüfsumme (SHA-256):", "Symbolischer Link:", "Kopf:", "Rückgabewert:"):
            self.assertIn("  " + wort, text)
        self.assertTrue(zeilen[-2].startswith("Ergebnis: Kein Verstoß"), zeilen[-2])
        self.assertNotIn("Feldnamen aus dem Prototyp", zeilen[-2])

    def test_bericht_erklaert_den_rueckgabewert(self):
        code, text = self.lauf()
        self.assertIn("0 heißt ganz geprüft und kein Verstoß", text)
        self.assertIn("2 heißt nicht oder nicht vollständig geprüft", text)

    def test_keine_meldung_beginnt_mit_grossem_v0(self):
        os.rmdir(os.path.join(self.wurzel, "werkzeuge"))
        os.remove(os.path.join(self.wurzel, "protokoll.jsonl"))
        os.makedirs(os.path.join(self.wurzel, "protokoll.jsonl"))
        os.rmdir(os.path.join(self.wurzel, "papierkorb"))
        os.symlink("themen", os.path.join(self.wurzel, "papierkorb"))
        saetze = [pf.satz(m) for m in self.meldungen()]
        self.assertEqual(len(saetze), 3, saetze)
        for satz in saetze:
            self.assertNotIn("V0", satz)
            self.assertIn("Das Format v0", satz)

    def test_rueckgabewert_eins_bei_verstoss(self):
        os.remove(os.path.join(self.wurzel, "kern.md"))
        lauf = subprocess.run([sys.executable, "-B", os.path.join(HIER, "pruefe_format.py"), self.wurzel],
                              capture_output=True)
        self.assertEqual(lauf.returncode, 1)
        self.assertIn("Verstoß gegen v0 in kern.md", lauf.stdout.decode("utf-8"))

    def test_rueckgabewert_zwei_ohne_ordner(self):
        lauf = subprocess.run([sys.executable, "-B", os.path.join(HIER, "pruefe_format.py"),
                               os.path.join(self.temp, "gibt-es-nicht")], capture_output=True)
        self.assertEqual(lauf.returncode, 2)
        self.assertEqual(lauf.stdout, b"")


class RueckgabewertUndAbbruch(Grundlage):
    """Befund 10 und 4: Ein Lauf, der nicht alles prüfen konnte, endet mit 2 und mit einem Bericht."""

    def test_hilfe_nur_bei_einem_einzelnen_hilfeargument(self):
        for wort in ("-h", "--help", "--hilfe"):
            self.assertEqual(self.haupt(wort)[0], 0, wort)
        for argumente in (("--help", "zusatz"), ("--help", self.wurzel), (self.wurzel, "--help"), (self.wurzel, self.wurzel)):
            code, aus, _ = self.haupt(*argumente)
            self.assertEqual(code, 2, argumente)
            self.assertIn("Aufruf:", aus)
        lauf = subprocess.run([sys.executable, "-B", os.path.join(HIER, "pruefe_format.py"), "--help", "zusatz"],
                              capture_output=True, timeout=60)
        self.assertEqual(lauf.returncode, 2)

    def test_steuerzeichen_im_feld_original_ist_ein_verstoss_und_kein_abbruch(self):
        schreibe(self.wurzel, QUELLE, quellentext(original="a\x00b.original.pdf"))
        code, text = self.lauf()
        self.assertEqual(code, 1, text)
        self.assertNotIn("Traceback", text)
        self.assertIn("Ergebnis: Der Ordner entspricht dem Entwurf v0 nicht", text)
        self.erwarte(pf.VERSTOSS, QUELLE, "Kopf einer Quelle", "enthält ein Steuerzeichen")

    def test_unerwarteter_fehler_gibt_den_bericht_bis_dahin_aus_und_endet_mit_zwei(self):
        os.remove(os.path.join(self.wurzel, "kern.md"))

        def kaputt(pruefung):
            raise RuntimeError("erfundener Fehler mitten im Lauf")

        with mock.patch.object(pf.Pruefung, "protokoll", kaputt):
            code, aus, fehler = self.haupt()
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", aus + fehler)
        self.assertNotIn("erfundener Fehler", aus + fehler)
        self.assertIn("Verstoß gegen v0 in kern.md", aus)                 # was bis dahin feststand
        self.assertIn("Nicht geprüft in . (Ablauf der Prüfung): Die Prüfung wurde vorzeitig abgebrochen", aus)
        self.assertIn("interne Fehlerart: RuntimeError", aus)
        self.assertIn("Ergebnis: Die Prüfung ist unvollständig, 1 Stelle konnte nicht geprüft werden. Bis dahin gefunden: 1 Verstoß.", aus)

    def test_zu_grosser_text_wird_nicht_gelesen_und_der_lauf_endet_mit_zwei(self):
        """Die Grenze wird für den Test klein gesetzt, damit keine große Datei entstehen muss."""
        for rel in (THEMA, QUELLE, "protokoll.jsonl", "carl.json", BRIEF, "papierkorb/alt.md"):
            with self.subTest(datei=rel):
                wurzel = gueltiger_ordner(os.path.join(self.temp, "gross-" + rel.replace("/", "-")))
                schreibe(wurzel, rel, "x" * 3000 + " [q-1999-01-01-000000]\n")
                with mock.patch.object(pf, "TEXT_GRENZE", 2000):
                    code, aus, _ = self.haupt(wurzel)
                self.assertEqual(code, 2, aus)
                self.assertIn(f"Nicht geprüft in {rel} (Regel 4): Die Datei ist größer als", aus)
                self.assertNotIn("1999", aus)                                 # der Inhalt wurde nicht ausgewertet
                self.assertIn("Ergebnis: Die Prüfung ist unvollständig", aus)

    def test_datei_ohne_inhaltspruefung_wird_in_bloecken_gelesen_und_braucht_keine_grenze(self):
        """Dateien in werkzeuge/ werden nur auf UTF-8 geprüft. Zeichen über Blockgrenzen hinweg werden
        richtig gelesen, und die Stelle eines falschen Bytes stimmt auch im dritten Block."""
        text = ("Grüße aus dem Garten, äöü. " * 40).encode("utf-8")
        schreibe(self.wurzel, "werkzeuge/lang.txt", text)
        with mock.patch.object(pf, "TEXT_GRENZE", 700), mock.patch.object(pf, "BLOCK", 7):
            self.assertGreater(len(text), 700)
            self.assertEqual([pf.satz(m) for m in self.meldungen()], [])
            schreibe(self.wurzel, "werkzeuge/lang.txt", text[:20] + b"\xff" + text[20:])
            m = self.erwarte(pf.VERSTOSS, "werkzeuge/lang.txt", "Regel 4", "erstes falsches Byte an Stelle 20")
            schreibe(self.wurzel, "werkzeuge/lang.txt", text[:-3])     # endet mitten im Zeichen ü
            self.erwarte(pf.VERSTOSS, "werkzeuge/lang.txt", "Regel 4", f"erstes falsches Byte an Stelle {len(text) - 4}")

    def test_zu_grosse_kern_datei_wird_nicht_gelesen_und_der_lauf_endet_mit_zwei(self):
        """Seit Festlegung 4 braucht das Werkzeug den Kopf von kern.md und liest die Datei als Ganzes."""
        schreibe(self.wurzel, "kern.md", KERN + "x" * 3000 + "\n")
        with mock.patch.object(pf, "TEXT_GRENZE", 2000):
            code, aus, _ = self.haupt()
        self.assertEqual(code, 2, aus)
        self.assertIn("Nicht geprüft in kern.md (Regel 4): Die Datei ist größer als", aus)


class CarlJsonUndKern(Grundlage):
    def test_carl_json_fehlt(self):
        os.remove(os.path.join(self.wurzel, "carl.json"))
        self.erwarte(pf.VERSTOSS, "carl.json", "Aufbau des Ordners", "fehlt")

    def test_carl_json_kaputt(self):
        schreibe(self.wurzel, "carl.json", '{"format": "v0", "name": ')
        self.erwarte(pf.VERSTOSS, "carl.json", "Aufbau des Ordners", "kein gültiges JSON")

    def test_formatversion_fehlt(self):
        schreibe(self.wurzel, "carl.json", '{"name": "Carl"}')
        self.erwarte(pf.VERSTOSS, "carl.json", "Festlegung 2", "Feld „format“ mit der Formatversion fehlt")

    def test_andere_formatversion(self):
        schreibe(self.wurzel, "carl.json", '{"format": "v1", "name": "Carl"}')
        self.erwarte(pf.VERSTOSS, "carl.json", "Aufbau des Ordners", "prüft nur „v0“")

    def test_name_fehlt(self):
        schreibe(self.wurzel, "carl.json", '{"format": "v0"}')
        self.erwarte(pf.VERSTOSS, "carl.json", "Festlegung 2", "Feld „name“ fehlt")

    def test_carl_json_nennt_die_stelle_auf_deutsch(self):
        schreibe(self.wurzel, "carl.json", '{\n  "format": "v0",\n  name: "Carl"}')
        m = self.erwarte(pf.VERSTOSS, "carl.json", "Aufbau des Ordners", "erste falsche Stelle: Zeile 3, Zeichen 3")
        self.assertNotIn("Expecting", pf.satz(m))

    def test_carl_json_mit_doppeltem_feld(self):
        schreibe(self.wurzel, "carl.json", '{"format": "v1", "format": "v0", "name": "Carl"}')
        self.erwarte(pf.VERSTOSS, "carl.json", "Aufbau des Ordners", "nennt das Feld „format“ mehrfach")

    def test_carl_json_ist_ein_rohr(self):
        if not hasattr(os, "mkfifo"):
            self.skipTest("kein mkfifo auf diesem System")
        os.remove(os.path.join(self.wurzel, "carl.json"))
        os.mkfifo(os.path.join(self.wurzel, "carl.json"))
        m = self.erwarte(pf.VERSTOSS, "carl.json", "Aufbau des Ordners", "hier liegt etwas anderes")
        self.assertNotIn("fehlt", m.was)
        self.assertIn("benenne den Eintrag um", m.tun)

    def test_kern_ist_ein_ordner(self):
        os.remove(os.path.join(self.wurzel, "kern.md"))
        os.makedirs(os.path.join(self.wurzel, "kern.md"))
        m = self.erwarte(pf.VERSTOSS, "kern.md", "Aufbau des Ordners", "hier liegt etwas anderes")
        self.assertNotIn("fehlt", m.was)
        self.assertIn("benenne den Eintrag um", m.tun)

    def test_kern_fehlt(self):
        os.remove(os.path.join(self.wurzel, "kern.md"))
        self.erwarte(pf.VERSTOSS, "kern.md", "Aufbau des Ordners", "fehlt")

    def test_andere_feldnamen_in_carl_json_sind_ein_verstoss(self):
        """Festlegung 2: Die Feldnamen format und name gelten. Eine Angabe unter anderem Namen zählt nicht."""
        schreibe(self.wurzel, "carl.json", '{"formatversion": "v0", "anzeigename": "Carl"}')
        self.erwarte(pf.VERSTOSS, "carl.json", "Festlegung 2", "Feld „format“ mit der Formatversion fehlt", genau_ein_verstoss=False)
        self.erwarte(pf.VERSTOSS, "carl.json", "Festlegung 2", "Feld „name“ fehlt", genau_ein_verstoss=False)
        self.erwarte(pf.HINWEIS, "carl.json", "Aufbau des Ordners", "Diese Felder kennt v0 nicht: anzeigename, formatversion")
        self.assertEqual(len(self.meldungen(pf.VERSTOSS)), 2)
        self.assertEqual(self.lauf()[0], 1)

    def test_kern_ohne_kopf_ist_ein_verstoss(self):
        """Festlegung 4: kern.md trägt den Kopf einer Themenseite."""
        schreibe(self.wurzel, "kern.md", "Ich bin eine erfundene Testperson.\n")
        self.erwarte(pf.VERSTOSS, "kern.md", "Festlegung 4", "Kopf fehlt")
        self.assertEqual(self.lauf()[0], 1)

    def test_kern_mit_falschem_kopf(self):
        for alt, neu, teil in (("titel: Kern\n", "", "Feld „titel“ fehlt"),
                               ("von: mensch", "von: modell", "weder carl noch mensch"),
                               ("erstellt: 2026-12-10", "erstellt: 10.12.2026", "kein Datum in der Form JJJJ-MM-TT"),
                               ("von: mensch", "von: mensch\nvon: carl", "mit verschiedenen Werten")):
            with self.subTest(fall=teil):
                schreibe(self.wurzel, "kern.md", KERN.replace(alt, neu))
                self.erwarte(pf.VERSTOSS, "kern.md", "Festlegung 4", teil)

    def test_kern_braucht_keinen_verweis_und_darf_von_carl_sein(self):
        """Der Hinweis „kein einziger Verweis“ gilt nur für Themenseiten, nicht für kern.md."""
        schreibe(self.wurzel, "kern.md", KERN.replace("von: mensch", "von: carl"))
        self.assertEqual([pf.satz(m) for m in self.meldungen()], [])

    def test_name_ohne_inhalt_ist_ein_verstoss(self):
        for wert in ('""', '"  "', "42", "null", '{"vor": "Carl"}'):
            with self.subTest(name=wert):
                schreibe(self.wurzel, "carl.json", '{"format": "v0", "name": %s}' % wert)
                self.erwarte(pf.VERSTOSS, "carl.json", "Aufbau des Ordners", "nennt keinen Namen")

    def test_freigaben_sind_nur_ein_hinweis(self):
        schreibe(self.wurzel, "carl.json", '{"format": "v0", "name": "Carl", "freigaben": {"schleuse": false}}')
        self.erwarte(pf.HINWEIS, "carl.json", "A3", "freigaben")
        self.kein_verstoss()


class Quellen(Grundlage):
    def test_ordnung_nach_jahr_und_monat(self):
        os.rename(os.path.join(self.wurzel, "quellen/2026/12"), os.path.join(self.wurzel, "quellen/2026/13"))
        self.erwarte(pf.VERSTOSS, "quellen/2026/13", "Aufbau des Ordners", "Monate von 01 bis 12", genau_ein_verstoss=False)

    def test_quelle_im_falschen_monat(self):
        os.rename(os.path.join(self.wurzel, "quellen/2026/12"), os.path.join(self.wurzel, "quellen/2026/11"))
        self.erwarte(pf.VERSTOSS, "quellen/2026/11/", "Aufbau des Ordners", "im Monat 2026/12 erfasst")

    def test_quelle_direkt_in_quellen(self):
        schreibe(self.wurzel, "quellen/lose.md", quellentext())
        self.erwarte(pf.VERSTOSS, "quellen/lose.md", "Aufbau des Ordners", "Jahre mit vier Ziffern")

    def test_dateiname_ohne_muster(self):
        """Festlegung 5: Der Dateiname ist Regel, nicht Beispiel."""
        os.rename(os.path.join(self.wurzel, QUELLE), os.path.join(self.wurzel, "quellen/2026/12/notiz.md"))
        self.erwarte(pf.VERSTOSS, "quellen/2026/12/notiz.md", "Festlegung 5", "Dateiname folgt nicht der Regel")
        self.assertEqual(self.lauf()[0], 1)

    def test_dateiname_mit_zusatz_nach_der_sekunde_folgt_der_regel_nicht(self):
        """Die Festlegung nennt -2 für die zweite Quelle einer Sekunde, im Muster des Dateinamens steht es nicht."""
        neu = "quellen/2026/12/2026-12-10T14-21-03-2_notiz.md"
        os.rename(os.path.join(self.wurzel, QUELLE), os.path.join(self.wurzel, neu))
        self.erwarte(pf.VERSTOSS, neu, "Festlegung 5", "Dateiname folgt nicht der Regel")

    def test_dateiname_passt_nicht_zum_kopf(self):
        schreibe(self.wurzel, QUELLE, quellentext(erfasst="2026-12-10T14:21:04+01:00", id="q-2026-12-10-142104"))
        schreibe(self.wurzel, THEMA, "---\ntitel: T\nerstellt: 2026-12-10\ngeaendert: 2026-12-10\nvon: carl\n---\nSatz. [q-2026-12-10-142104]\n")
        schreibe(self.wurzel, BRIEF, "Kein Verweis.\n")
        self.erwarte(pf.VERSTOSS, QUELLE, "Festlegung 5", "Zeitpunkt im Dateinamen")

    def test_id_passt_nicht_zu_erfasst(self):
        schreibe(self.wurzel, QUELLE, quellentext(id="q-2026-12-10-000000"))
        m = self.erwarte(pf.VERSTOSS, QUELLE, "Festlegung 5", "q-2026-12-10-142103", genau_ein_verstoss=False)
        self.assertIn("passt nicht zu", m.was)
        # Der Verweis in der Themenseite nennt die alte id und zeigt jetzt ins Leere. Auch das ist ein Verstoß.
        self.erwarte(pf.VERSTOSS, THEMA, "Regel 2", "zeigt auf keine Quelle", genau_ein_verstoss=False)

    def test_id_in_anderer_form_ist_ein_verstoss_und_verweise_darauf_gelten(self):
        """Festlegung 5: Die id ist Regel. Ein Verweis auf die vorhandene Quelle ist kein zweiter Verstoß."""
        schreibe(self.wurzel, QUELLE, quellentext(id="q-17"))
        schreibe(self.wurzel, THEMA, "---\ntitel: T\nerstellt: 2026-12-10\ngeaendert: 2026-12-10\nvon: carl\n---\nSatz. [q-17]\n")
        schreibe(self.wurzel, BRIEF, "Kein Verweis.\n")
        self.erwarte(pf.VERSTOSS, QUELLE, "Festlegung 5", "id „q-17“ folgt nicht der Regel")

    def zweite_quelle(self, kennung, name="2026-12-10T14-21-03_zweite.md"):
        """Legt eine zweite Quelle aus derselben Sekunde ohne Original an und verweist im Brief auf sie."""
        koerper = "Ein Fahrrad für den Geist."
        rel = "quellen/2026/12/" + name
        schreibe(self.wurzel, rel, quellentext(id=kennung, original="", sha256=hashlib.sha256(koerper.encode()).hexdigest()))
        schreibe(self.wurzel, BRIEF, f"Zwei Notizen in einer Sekunde. [q-2026-12-10-142103] [{kennung}]\n")
        return rel

    def test_zweite_quelle_derselben_sekunde_haengt_minus_zwei_an(self):
        """Festlegung 5: Bei gleicher Sekunde hängt die zweite Quelle -2 an. Der Verweis darauf gilt."""
        self.zweite_quelle("q-2026-12-10-142103-2")
        self.assertEqual([pf.satz(m) for m in self.meldungen()], [])
        self.assertEqual(self.lauf()[0], 0)

    def test_zweite_quelle_ohne_zusatz_hat_dieselbe_id(self):
        self.zweite_quelle("q-2026-12-10-142103")
        self.erwarte(pf.VERSTOSS, "quellen/2026/12/", "Kopf einer Quelle", "2-mal vergeben")

    def test_dritte_quelle_derselben_sekunde_ist_ein_hinweis(self):
        """Zu einer dritten Quelle sagt die Festlegung nichts. Gibt es die zweite mit -2, bleibt -3 ein Hinweis."""
        self.zweite_quelle("q-2026-12-10-142103-2")
        rel = self.zweite_quelle("q-2026-12-10-142103-3", "2026-12-10T14-21-03_dritte.md")
        self.erwarte(pf.HINWEIS, rel, "Festlegung 5", "endet auf -3")
        self.kein_verstoss()
        self.assertEqual(self.lauf()[0], 0)

    def test_dritte_quelle_ohne_zweite_ist_ein_verstoss(self):
        """Dritte Prüfung, Befund 3: Grund-id und -3 ohne -2. Die zweite Quelle derselben Sekunde hängt -2 an,
        eine id mit -3 ohne eine mit -2 widerspricht dem."""
        rel = self.zweite_quelle("q-2026-12-10-142103-3")
        m = self.erwarte(pf.VERSTOSS, rel, "Festlegung 5", "keine Quelle mit der id q-2026-12-10-142103-2")
        self.assertEqual(m.datei, rel)
        self.erwarte(pf.HINWEIS, rel, "Festlegung 5", "endet auf -3")   # der Hinweis zur dritten Quelle bleibt
        self.assertEqual(self.lauf()[0], 1)

    def test_luecke_nach_der_grund_id_wird_je_sekunde_einmal_gemeldet(self):
        """-3 und -4 ohne -2: ein Verstoß, genannt an der Quelle mit der kleinsten Zahl."""
        self.zweite_quelle("q-2026-12-10-142103-4", "2026-12-10T14-21-03_vierte.md")
        rel = self.zweite_quelle("q-2026-12-10-142103-3", "2026-12-10T14-21-03_dritte.md")
        m = self.erwarte(pf.VERSTOSS, rel, "Festlegung 5", "keine Quelle mit der id q-2026-12-10-142103-2")
        self.assertIn("q-2026-12-10-142103-3 endet auf -3", m.was)

    def test_anderer_zusatz_an_der_id_ist_ein_verstoss(self):
        for kennung in ("q-2026-12-10-142103-1", "q-2026-12-10-142103-0", "q-2026-12-10-142103-02",
                        "q-2026-12-10-142103-2-2", "q-2026-12-10-142103-b", "q-2026-12-10-142103_2"):
            with self.subTest(id=kennung):
                rel = "quellen/2026/12/2026-12-10T14-21-03_zweite.md"
                schreibe(self.wurzel, rel, quellentext(id=kennung, original="",
                                                       sha256=hashlib.sha256("Ein Fahrrad für den Geist.".encode()).hexdigest()))
                self.erwarte(pf.VERSTOSS, rel, "Festlegung 5", "folgt nicht der Regel")

    def test_id_mit_minus_zwei_muss_zum_zeitpunkt_passen(self):
        rel = self.zweite_quelle("q-2026-12-10-142104-2")
        self.erwarte(pf.VERSTOSS, rel, "Festlegung 5", "nach der Regel wäre sie q-2026-12-10-142103")

    def test_pruefsumme_in_grossbuchstaben_gilt(self):
        schreibe(self.wurzel, QUELLE, quellentext(sha256=SUMME.upper()))
        self.assertEqual([pf.satz(m) for m in self.meldungen()], [])
        schreibe(self.wurzel, ORIGINALDATEI, ORIGINAL + b"ein Byte mehr")
        self.erwarte(pf.VERSTOSS, QUELLE, "Regel 1", "stimmt nicht mit dem Original")

    def test_erfasst_in_anderer_schreibweise_ist_ein_verstoss(self):
        """Festlegung 5: Die Form von erfasst ist Regel. Auch ein Zeitpunkt, den das Werkzeug erkennt, muss
        genau so geschrieben sein wie in v0: mit T, bis zur Sekunde, mit Abstand zur Weltzeit und Doppelpunkt."""
        for wert in ("2026-12-10T14:21:03.250+01:00", "2026-12-10T14:21:03,5+01:00", "2026-12-10 14:21:03+01:00",
                     "2026-12-10T14:21:03+0100", "2026-12-10T14:21:03Z", "2026-12-10T14:21:03"):
            with self.subTest(erfasst=wert):
                schreibe(self.wurzel, QUELLE, quellentext(erfasst=wert))
                self.erwarte(pf.VERSTOSS, QUELLE, "Festlegung 5", "nicht in der festgelegten Schreibweise")
        schreibe(self.wurzel, QUELLE, quellentext(erfasst="2026-12-10T14:21:03-05:30"))
        self.assertEqual([pf.satz(m) for m in self.meldungen()], [])

    def test_erkennbarer_zeitpunkt_wird_weiter_geprueft(self):
        """Auch in anderer Schreibweise muss der Monat zum Ordner passen und das Datum ein Datum sein."""
        schreibe(self.wurzel, QUELLE, quellentext(erfasst="2026-11-10T14:21:03.250+01:00"))
        self.erwarte(pf.VERSTOSS, QUELLE, "Aufbau des Ordners", "im Monat 2026/11 erfasst", genau_ein_verstoss=False)
        self.erwarte(pf.VERSTOSS, QUELLE, "Festlegung 5", "nicht in der festgelegten Schreibweise", genau_ein_verstoss=False)
        schreibe(self.wurzel, QUELLE, quellentext(erfasst="2026-12-32T14:21:03.250+01:00"))
        self.erwarte(pf.VERSTOSS, QUELLE, "Kopf einer Quelle", "kein Zeitpunkt")

    def test_doppeltes_kopffeld_mit_anderem_wert_ist_ein_verstoss(self):
        """Eine falsche Prüfsumme vor der richtigen darf nicht von der zweiten Zeile überdeckt werden."""
        falsch = "0" * 64
        for zeilen in (f"sha256: {falsch}\nsha256: {SUMME}", f"sha256: {SUMME}\nsha256: {falsch}"):
            with self.subTest(kopf=zeilen[:20]):
                schreibe(self.wurzel, QUELLE, quellentext().replace(f"sha256: {SUMME}", zeilen))
                self.erwarte(pf.VERSTOSS, QUELLE, "Kopf einer Quelle", "„sha256“ steht mehrfach im Kopf, mit verschiedenen Werten")
        schreibe(self.wurzel, QUELLE, quellentext().replace("original:", "original: anderes.original.pdf\noriginal:"))
        self.erwarte(pf.VERSTOSS, QUELLE, "Kopf einer Quelle", "„original“ steht mehrfach im Kopf, mit verschiedenen Werten")

    def test_doppeltes_kopffeld_mit_gleichem_wert_ist_ein_hinweis(self):
        schreibe(self.wurzel, QUELLE, quellentext().replace("sprache: de", "sprache: de\nsprache: de"))
        self.erwarte(pf.HINWEIS, QUELLE, "Kopf einer Quelle", "jedes Mal mit demselben Wert")
        self.kein_verstoss()

    def test_rohr_im_quellenmonat_haelt_den_lauf_nicht_auf(self):
        """Ein Rohr mit dem Namen einer Quelle wird nie geöffnet. Der Lauf hat eine Zeitgrenze."""
        if not hasattr(os, "mkfifo"):
            self.skipTest("kein mkfifo auf diesem System")
        rel = "quellen/2026/12/2026-12-10T14-22-03_rohr.md"
        os.mkfifo(os.path.join(self.wurzel, rel))
        lauf = subprocess.run([sys.executable, "-B", os.path.join(HIER, "pruefe_format.py"), self.wurzel],
                              capture_output=True, timeout=20)
        text = lauf.stdout.decode("utf-8")
        self.assertEqual(lauf.returncode, 0, text)
        self.assertIn(f"Hinweis in {rel} (Regel 4): Das ist keine gewöhnliche Datei", text)
        self.assertIn("Gelesen: 1 Quellen", text)

    def test_rohr_als_original_wird_nicht_geoeffnet(self):
        if not hasattr(os, "mkfifo"):
            self.skipTest("kein mkfifo auf diesem System")
        os.remove(os.path.join(self.wurzel, ORIGINALDATEI))
        os.mkfifo(os.path.join(self.wurzel, ORIGINALDATEI))
        lauf = subprocess.run([sys.executable, "-B", os.path.join(HIER, "pruefe_format.py"), self.wurzel],
                              capture_output=True, timeout=20)
        self.assertEqual(lauf.returncode, 1)
        self.assertIn("liegt aber nicht neben der Quelle", lauf.stdout.decode("utf-8"))

    def test_jedes_pflichtfeld(self):
        for feld in pf.PFLICHT_QUELLE:
            with self.subTest(feld=feld):
                schreibe(self.wurzel, QUELLE, quellentext(**{feld: None}))
                self.erwarte(pf.VERSTOSS, QUELLE, "Kopf einer Quelle", f"„{feld}“ fehlt", genau_ein_verstoss=False)
        schreibe(self.wurzel, QUELLE, quellentext(herkunft=""))
        self.erwarte(pf.VERSTOSS, QUELLE, "Kopf einer Quelle", "„herkunft“ fehlt oder ist leer")

    def test_kopf_fehlt(self):
        schreibe(self.wurzel, QUELLE, "Nur Text, kein Kopf.\n")
        self.erwarte(pf.VERSTOSS, QUELLE, "Kopf einer Quelle", "Kopf fehlt", genau_ein_verstoss=False)

    def test_art_nicht_in_der_liste(self):
        schreibe(self.wurzel, QUELLE, quellentext(art="video"))
        self.erwarte(pf.VERSTOSS, QUELLE, "Kopf einer Quelle", "„video“")

    def test_jede_art_aus_v0_gilt(self):
        self.assertEqual(pf.ARTEN, ("handschrift", "sprache", "text", "dokument", "gespraech", "bild"))
        for art in pf.ARTEN:
            with self.subTest(art=art):
                schreibe(self.wurzel, QUELLE, quellentext(art=art))
                self.kein_verstoss()

    def test_erfasst_ist_kein_zeitpunkt(self):
        schreibe(self.wurzel, QUELLE, quellentext(erfasst="10.12.2026 14:21"))
        self.erwarte(pf.VERSTOSS, QUELLE, "Kopf einer Quelle", "kein Zeitpunkt")

    def test_abstand_zur_weltzeit_ist_keine_uhrzeit(self):
        for wert in ("2026-12-10T14:21:03+99:99", "2026-12-10T14:21:03+24:00", "2026-12-10T14:21:03-01:60"):
            with self.subTest(erfasst=wert):
                schreibe(self.wurzel, QUELLE, quellentext(erfasst=wert))
                self.erwarte(pf.VERSTOSS, QUELLE, "Kopf einer Quelle", "kein Zeitpunkt")
        schreibe(self.wurzel, QUELLE, quellentext(erfasst="2026-12-10T14:21:03-23:59"))
        self.kein_verstoss()

    def test_quelle_mit_grosser_endung_wird_als_quelle_geprueft(self):
        """Auf macOS ist .MD naheliegend. Die Datei darf nicht ungeprüft durchgehen."""
        rel = "quellen/2026/12/2026-12-10T14-21-09_x.MD"
        schreibe(self.wurzel, rel, "Grüße ohne Kopf".encode("latin-1"))
        self.erwarte(pf.VERSTOSS, rel, "Festlegung 5", "Dateiname folgt nicht der Regel", genau_ein_verstoss=False)
        self.erwarte(pf.VERSTOSS, rel, "Regel 4", "kein gültiges UTF-8", genau_ein_verstoss=False)
        schreibe(self.wurzel, rel, "Ohne Kopf.\n")
        self.erwarte(pf.VERSTOSS, rel, "Kopf einer Quelle", "Kopf fehlt", genau_ein_verstoss=False)

    def test_pruefsumme_ist_keine_pruefsumme(self):
        schreibe(self.wurzel, QUELLE, quellentext(sha256="<Prüfsumme des Originals>"))
        self.erwarte(pf.VERSTOSS, QUELLE, "Kopf einer Quelle", "64 Zeichen")

    def test_falsche_pruefsumme_des_originals(self):
        schreibe(self.wurzel, ORIGINALDATEI, ORIGINAL + b"ein Byte mehr")
        self.erwarte(pf.VERSTOSS, QUELLE, "Regel 1", "stimmt nicht mit dem Original")

    def test_original_fehlt(self):
        os.remove(os.path.join(self.wurzel, ORIGINALDATEI))
        self.erwarte(pf.VERSTOSS, QUELLE, "Regel 1", "liegt aber nicht neben der Quelle")

    def test_original_als_pfad(self):
        schreibe(self.wurzel, QUELLE, quellentext(original="../../../kern.md"))
        self.erwarte(pf.VERSTOSS, QUELLE, "Kopf einer Quelle", "ist ein Pfad")

    def test_doppelte_id(self):
        zweite = "quellen/2026/12/2026-12-10T14-21-03_zweite.md"
        schreibe(self.wurzel, zweite, quellentext())
        m = self.erwarte(pf.VERSTOSS, QUELLE, "Kopf einer Quelle", "2-mal vergeben")
        self.assertIn(zweite, m.was)

    def test_ohne_original_gilt_die_pruefsumme_ueber_den_text(self):
        """Festlegung 1: Fehlt ein Original, gilt sha256 über den Text unter dem Kopf. Das ist erlaubt und
        ergibt weder Verstoß noch Hinweis."""
        koerper = "Ein Fahrrad für den Geist."
        os.remove(os.path.join(self.wurzel, ORIGINALDATEI))
        for original in ("", None):          # leeres Feld oder gar kein Feld
            with self.subTest(original=original):
                schreibe(self.wurzel, QUELLE, quellentext(original=original, sha256=hashlib.sha256(koerper.encode()).hexdigest()))
                self.assertEqual([pf.satz(m) for m in self.meldungen()], [])
        self.assertEqual(self.lauf()[0], 0)

    def test_ohne_original_und_text_geaendert(self):
        """Festlegung 1: Passt die Prüfsumme nicht zum Text unter dem Kopf, ist das ein Verstoß."""
        schreibe(self.wurzel, QUELLE, quellentext(original=""))      # die Prüfsumme gehört zum gelöschten Original
        os.remove(os.path.join(self.wurzel, ORIGINALDATEI))
        self.erwarte(pf.VERSTOSS, QUELLE, "Festlegung 1", "passt nicht zum Text unter dem Kopf")
        koerper = "Ein Fahrrad für den Geist."
        summe = hashlib.sha256(koerper.encode()).hexdigest()
        schreibe(self.wurzel, QUELLE, quellentext(original="", sha256=summe).replace("Geist.", "Geist!"))
        self.erwarte(pf.VERSTOSS, QUELLE, "Regel 1", "passt nicht zum Text unter dem Kopf")
        self.assertEqual(self.lauf()[0], 1)

    def test_ohne_original_zaehlt_leerraum_am_rand_nicht_mit(self):
        """So rechnet das Werkzeug, und so rechnet der Prototyp: Leerraum am Anfang und Ende des Textes und die
        Art des Zeilenumbruchs ändern die Prüfsumme nicht. In der Festlegung steht diese Feinheit nicht."""
        summe = hashlib.sha256("Ein Fahrrad für den Geist.".encode()).hexdigest()
        os.remove(os.path.join(self.wurzel, ORIGINALDATEI))
        text = quellentext(original="", sha256=summe)
        for anders in (text + "\n\n", text.replace("---\nEin", "---\n\nEin"), text.replace("\n", "\r\n")):
            with self.subTest(text=anders[-30:]):
                schreibe(self.wurzel, QUELLE, anders)
                self.assertEqual([pf.satz(m) for m in self.meldungen()], [])

    def test_ohne_original_zaehlt_ein_einzelnes_cr_als_zeilenumbruch(self):
        """ergebnisse/gehirn-prototyp/carl.py liest mit read_text und macht damit auch ein einzelnes CR zu
        einem Zeilenumbruch. Die Prüfsumme über „Hallo\nWelt“ passt deshalb zu einer Datei mit „Hallo\rWelt“,
        die über „Hallo\rWelt“ passt nicht."""
        os.remove(os.path.join(self.wurzel, ORIGINALDATEI))
        wie_prototyp = hashlib.sha256("Hallo\nWelt".encode()).hexdigest()
        ueber_cr = hashlib.sha256("Hallo\rWelt".encode()).hexdigest()
        def datei(summe):
            text = quellentext(original="", sha256=summe)
            self.assertIn("Ein Fahrrad für den Geist.", text)
            return text.replace("Ein Fahrrad für den Geist.", "Hallo\rWelt").encode("utf-8")
        with open(os.path.join(self.wurzel, QUELLE), "wb") as f:
            f.write(datei(wie_prototyp))
        self.assertEqual([pf.satz(m) for m in self.meldungen()], [])
        self.assertEqual(self.lauf()[0], 0)
        with open(os.path.join(self.wurzel, QUELLE), "wb") as f:
            f.write(datei(ueber_cr))
        self.erwarte(pf.VERSTOSS, QUELLE, "Festlegung 1", "passt nicht zum Text unter dem Kopf")
        self.assertEqual(self.lauf()[0], 1)

    def test_feld_entstanden_ist_ein_hinweis(self):
        schreibe(self.wurzel, QUELLE, quellentext(entstanden="2024-04-18"))
        self.erwarte(pf.HINWEIS, "quellen/", "A6", "entstanden")
        self.kein_verstoss()


class VerweiseUndThemen(Grundlage):
    def test_toter_verweis_in_themenseite(self):
        with open(os.path.join(self.wurzel, THEMA), "a", encoding="utf-8") as f:
            f.write("Noch ein Satz. [q-2024-04-18-090000]\n")
        m = self.erwarte(pf.VERSTOSS, THEMA, "Regel 2", "[q-2024-04-18-090000] zeigt auf keine Quelle")
        self.assertEqual(m.datei, THEMA + ", Zeile 8")

    def test_toter_verweis_im_brief(self):
        schreibe(self.wurzel, BRIEF, "Guten Morgen. [q-2024-04-18-090000]\n")
        self.erwarte(pf.VERSTOSS, BRIEF, "Regel 2", "zeigt auf keine Quelle")

    def test_verweis_in_falscher_form(self):
        schreibe(self.wurzel, BRIEF, "Guten Morgen. [q-2026-12-10]\n")
        self.erwarte(pf.VERSTOSS, BRIEF, "Regel 2", "hat nicht die Form aus v0")

    def test_verweis_mit_leerraum_oder_grossem_q(self):
        for verweis in ("[ q-2024-04-18-090000 ]", "[Q-2024-04-18-090000]", "[q-2024-04-18-090000 ]",
                        "[ q-2026-12-10-142103]", "[Q-2026-12-10-142103]"):
            with self.subTest(verweis=verweis):
                schreibe(self.wurzel, BRIEF, f"Guten Morgen. {verweis}\n")
                m = self.erwarte(pf.VERSTOSS, BRIEF, "Regel 2", "hat nicht die Form aus v0")
                self.assertIn(verweis, m.was)

    def test_toter_verweis_in_datei_mit_anderer_endung(self):
        """Jede Datei in themen/ und briefe/ wird nach Verweisen durchsucht, nicht nur .md. Eine andere
        Endung als .md ist dort nach Festlegung 6 selbst ein Verstoß."""
        for rel in ("themen/GROSS.MD", "themen/notiz.markdown", "themen/notiz", "briefe/brief.html", "briefe/BRIEF.MD"):
            with self.subTest(datei=rel):
                wurzel = gueltiger_ordner(os.path.join(self.temp, "tot-" + rel.replace("/", "-")))
                kopf = "---\ntitel: T\nerstellt: 2026-12-10\ngeaendert: 2026-12-10\nvon: carl\n---\n"
                schreibe(wurzel, rel, kopf + "tot [q-1999-01-01-000000]\n")
                treffer = sorted((m.datei, m.regel) for m in pf.pruefe(wurzel).meldungen if m.stufe == pf.VERSTOSS)
                erwartet = [(rel + ", Zeile 7", "Regel 2")]
                if not rel.lower().endswith(".md"):
                    erwartet.insert(0, (rel, "Festlegung 6 zu v0"))
                self.assertEqual(treffer, erwartet)

    def test_in_themen_und_briefe_liegt_nur_md(self):
        """Festlegung 6: In themen/ und briefe/ liegen nur Dateien mit der Endung .md."""
        for rel in ("themen/liste.txt", "briefe/gruss.txt", "briefe/gruss", "themen/unter/tabelle.csv"):
            with self.subTest(datei=rel):
                wurzel = gueltiger_ordner(os.path.join(self.temp, "nurmd-" + rel.replace("/", "-")))
                schreibe(wurzel, rel, "Ein Satz ohne Verweis.\n")
                treffer = [m for m in pf.pruefe(wurzel).meldungen if m.stufe == pf.VERSTOSS]
                self.assertEqual([(m.datei, m.regel) for m in treffer], [(rel, "Festlegung 6 zu v0")])
                self.assertIn("nur Dateien mit der Endung .md", treffer[0].was)
        schreibe(self.wurzel, "themen/bild.png", b"\x89PNG\xff\xfe")
        self.erwarte(pf.VERSTOSS, "themen/bild.png", "Festlegung 6", "ist etwas anderes", genau_ein_verstoss=False)
        self.assertEqual(self.lauf()[0], 1)

    def test_ds_store_in_themen_und_briefe_ist_kein_verstoss(self):
        schreibe(self.wurzel, "themen/.DS_Store", b"\x00\x01\xff")
        schreibe(self.wurzel, "briefe/.DS_Store", b"\x00\x01\xff")
        self.kein_verstoss()

    def test_themenseite_mit_grosser_endung_braucht_den_kopf(self):
        schreibe(self.wurzel, "themen/GROSS.MD", "Ohne Kopf. [q-2026-12-10-142103]\n")
        self.erwarte(pf.VERSTOSS, "themen/GROSS.MD", "Kopf einer Themenseite", "Kopf fehlt")

    def test_verweis_mit_stelle_ist_ein_hinweis(self):
        schreibe(self.wurzel, BRIEF, "Guten Morgen. [q-2026-12-10-142103 §3] und [q-2026-12-10-142103 00:12:40]\n")
        self.erwarte(pf.HINWEIS, "themen/ und briefe/", "A1", "2 Verweise")
        self.kein_verstoss()

    def test_verweis_mit_stelle_auf_fehlende_quelle_bleibt_verstoss(self):
        schreibe(self.wurzel, BRIEF, "Guten Morgen. [q-2024-04-18-090000 §3]\n")
        self.erwarte(pf.VERSTOSS, BRIEF, "Regel 2", "zeigt auf keine Quelle")

    def test_verweis_entfernt_auf_quelle_die_nirgends_liegt_bleibt_ein_verstoss(self):
        """Der Zusatz aus A5 ist ein Hinweis. Dass die Quelle fehlt, wird trotzdem gemeldet."""
        schreibe(self.wurzel, BRIEF, "Guten Morgen. [q-2024-04-18-090000 entfernt 2026-12-10]\n")
        self.erwarte(pf.HINWEIS, "themen/ und briefe/", "A5", "entfernt")
        self.erwarte(pf.VERSTOSS, BRIEF, "Regel 2", "zeigt auf keine Quelle in quellen/ und auch auf keine im Papierkorb")

    def test_verweis_entfernt_auf_quelle_im_papierkorb_ist_ein_hinweis(self):
        schreibe(self.wurzel, "papierkorb/quellen/2024/04/2024-04-18T09-00-00_alt.md",
                 quellentext(id="q-2024-04-18-090000", erfasst="2024-04-18T09:00:00+02:00", original=""))
        schreibe(self.wurzel, BRIEF, "Guten Morgen. [q-2024-04-18-090000 entfernt 2026-12-10]\n")
        self.erwarte(pf.HINWEIS, "themen/ und briefe/", "A5", "entfernt")
        self.erwarte(pf.HINWEIS, BRIEF, "Regel 2", "im Papierkorb")
        self.kein_verstoss()

    def test_verweisaehnliche_schreibweisen_bleiben_nicht_unbemerkt(self):
        """Umbruch nach der Klammer, ein anderer Strich als der Bindestrich, Ziffern einer anderen Schrift."""
        for verweis in ("[\nq-1999-01-01-000000]", "[q-1999-01-01-000000\n]", "[q\u20111999\u201101\u201101\u2011000000]",
                        "[q\u20131999-01-01-000000]", "[q-\u0661999-01-01-000000]", "[q-\uff11999-01-01-000000]",
                        "[q-1999-01-01-000000\nentfernt 2026-12-10 und mehr]"):
            with self.subTest(verweis=verweis):
                schreibe(self.wurzel, BRIEF, f"Guten Morgen.\nZweite Zeile. {verweis}\n")
                m = self.erwarte(pf.VERSTOSS, BRIEF + ", Zeile 2", "Regel 2", "")
                self.assertNotIn("\n", pf.satz(m))

    def test_verweis_ueber_zwei_zeilen_auf_vorhandene_quelle(self):
        schreibe(self.wurzel, BRIEF, "Guten Morgen. [\nq-2026-12-10-142103]\n")
        self.erwarte(pf.VERSTOSS, BRIEF + ", Zeile 1", "Regel 2", "hat nicht die Form aus v0")

    def test_themenkopf_mit_widerspruechlichem_feld_ist_ein_verstoss(self):
        kopf = "---\ntitel: T\nerstellt: 2026-12-10\ngeaendert: 2026-12-10\n%s---\nSatz. [q-2026-12-10-142103]\n"
        for zeilen in ("von: modell\nvon: carl\n", "von: carl\nvon: mensch\n"):
            with self.subTest(zeilen=zeilen):
                schreibe(self.wurzel, THEMA, kopf % zeilen)
                self.erwarte(pf.VERSTOSS, THEMA, "Kopf einer Themenseite", "„von“ steht mehrfach im Kopf, mit verschiedenen Werten")
        schreibe(self.wurzel, THEMA, kopf % "von: carl\nvon: carl\n")
        self.erwarte(pf.HINWEIS, THEMA, "Kopf einer Themenseite", "jedes Mal mit demselben Wert")
        self.kein_verstoss()

    def test_themenseite_mit_endung_markdown_braucht_den_kopf(self):
        schreibe(self.wurzel, "themen/ohne.markdown", "Ohne Kopf. [q-2026-12-10-142103]\n")
        self.erwarte(pf.VERSTOSS, "themen/ohne.markdown", "Kopf einer Themenseite", "Kopf fehlt", genau_ein_verstoss=False)
        self.erwarte(pf.VERSTOSS, "themen/ohne.markdown", "Festlegung 6", "endet auf .markdown", genau_ein_verstoss=False)
        os.remove(os.path.join(self.wurzel, "themen/ohne.markdown"))
        schreibe(self.wurzel, "themen/ohne.MarkDown", "Ohne Kopf. [q-2026-12-10-142103]\n")
        self.erwarte(pf.VERSTOSS, "themen/ohne.MarkDown", "Kopf einer Themenseite", "Kopf fehlt", genau_ein_verstoss=False)

    def test_verweis_auf_quelle_im_papierkorb(self):
        schreibe(self.wurzel, "papierkorb/quellen/2024/04/2024-04-18T09-00-00_alt.md",
                 quellentext(id="q-2024-04-18-090000", erfasst="2024-04-18T09:00:00+02:00", original=""))
        schreibe(self.wurzel, BRIEF, "Guten Morgen. [q-2024-04-18-090000]\n")
        self.erwarte(pf.HINWEIS, BRIEF, "Regel 2", "im Papierkorb")
        self.kein_verstoss()

    def test_themenkopf_feld_fehlt(self):
        schreibe(self.wurzel, THEMA, "---\ntitel: T\nerstellt: 2026-12-10\nvon: carl\n---\nSatz. [q-2026-12-10-142103]\n")
        self.erwarte(pf.VERSTOSS, THEMA, "Kopf einer Themenseite", "„geaendert“ fehlt")

    def test_themenkopf_von(self):
        schreibe(self.wurzel, THEMA, "---\ntitel: T\nerstellt: 2026-12-10\ngeaendert: 2026-12-10\nvon: modell\n---\nSatz. [q-2026-12-10-142103]\n")
        self.erwarte(pf.VERSTOSS, THEMA, "Kopf einer Themenseite", "weder carl noch mensch")

    def test_markdown_link_ist_kein_verweis(self):
        schreibe(self.wurzel, BRIEF, "Siehe [q-tipps](../themen/fahrrad-fuer-den-geist.md) und [Quelle].\n")
        self.assertEqual([pf.satz(m) for m in self.meldungen()], [])


class ProtokollUtf8Abgeleitetes(Grundlage):
    def test_kaputtes_json_im_protokoll(self):
        with open(os.path.join(self.wurzel, "protokoll.jsonl"), "a", encoding="utf-8") as f:
            f.write('{"wann": "2026-12-10T15:00:00+01:00", "datei": \n')
        m = self.erwarte(pf.VERSTOSS, "protokoll.jsonl", "Aufbau des Ordners", "kein gültiges JSON")
        self.assertEqual(m.datei, "protokoll.jsonl, Zeile 2")

    def test_leere_zeile_im_protokoll(self):
        zeile = json.dumps(ZEILE)
        schreibe(self.wurzel, "protokoll.jsonl", zeile + "\n\n" + zeile + "\n")
        self.erwarte(pf.VERSTOSS, "protokoll.jsonl, Zeile 2", "Aufbau des Ordners", "Zeile ist leer")

    def test_protokoll_nennt_die_stelle_auf_deutsch(self):
        schreibe(self.wurzel, "protokoll.jsonl", "{kaputt\n")
        m = self.erwarte(pf.VERSTOSS, "protokoll.jsonl, Zeile 1", "Aufbau des Ordners", "erste falsche Stelle: Zeile 1, Zeichen 2")
        self.assertNotIn("Expecting", pf.satz(m))
        self.assertNotIn("char", pf.satz(m))

    def test_protokoll_mit_nan_oder_doppeltem_feld(self):
        schreibe(self.wurzel, "protokoll.jsonl", '{"wann": NaN, "datei": "x", "quelle": "q"}\n')
        self.erwarte(pf.VERSTOSS, "protokoll.jsonl, Zeile 1", "Aufbau des Ordners", "enthält den Wert NaN")
        schreibe(self.wurzel, "protokoll.jsonl", '{"wann": "a", "wann": "b", "datei": "x", "quelle": "q"}\n')
        self.erwarte(pf.VERSTOSS, "protokoll.jsonl, Zeile 1", "Aufbau des Ordners", "nennt das Feld „wann“ mehrfach")

    def test_protokoll_ohne_wann_oder_datei(self):
        for feld in ("wann", "datei"):
            with self.subTest(feld=feld):
                eintrag = dict(ZEILE)
                del eintrag[feld]
                schreibe(self.wurzel, "protokoll.jsonl", json.dumps(eintrag) + "\n")
                self.erwarte(pf.VERSTOSS, "protokoll.jsonl, Zeile 1", "Festlegung 3", f"Feld „{feld}“ fehlt")

    def test_protokoll_mit_anderen_feldnamen_ist_ein_verstoss(self):
        """Festlegung 3: Die Feldnamen wann, datei, quelle und wer gelten. Eine Angabe unter anderem Namen
        zählt nicht."""
        schreibe(self.wurzel, "protokoll.jsonl", json.dumps({"zeit": "2026-12-10T14:21:03+01:00", "pfad": QUELLE,
                                                             "aus": "q-2026-12-10-142103", "autor": "mensch"}) + "\n")
        saetze = [pf.satz(m) for m in self.meldungen(pf.VERSTOSS)]
        self.assertEqual(len(saetze), 3, saetze)
        for feld in ("wann", "datei", "wer"):
            self.assertTrue([s for s in saetze if "Festlegung 3" in s and f"das Feld „{feld}“" in s.replace("Das Feld", "das Feld")], saetze)
        self.erwarte(pf.HINWEIS, "protokoll.jsonl", "Aufbau des Ordners", "keine Angabe im Feld „quelle“")
        self.erwarte(pf.HINWEIS, "protokoll.jsonl", "Aufbau des Ordners", "aus, autor, pfad, zeit")
        self.assertEqual(self.lauf()[0], 1)

    def test_wer_fehlt_im_protokoll(self):
        """Festlegung 3: Jede Zeile sagt mit wer, ob carl oder mensch geändert hat. Fehlt das Feld in vielen
        Zeilen, ist das ein Verstoß für die ganze Datei und nicht einer je Zeile."""
        ohne = {k: v for k, v in ZEILE.items() if k != "wer"}
        schreibe(self.wurzel, "protokoll.jsonl", json.dumps(ohne) + "\n")
        m = self.erwarte(pf.VERSTOSS, "protokoll.jsonl", "Festlegung 3", "In 1 Zeile von 1 fehlt das Feld „wer“")
        self.assertNotIn("Vorschlag A2", m.was)
        schreibe(self.wurzel, "protokoll.jsonl", (json.dumps(ZEILE) + "\n" + json.dumps(ohne) + "\n") * 3)
        self.erwarte(pf.VERSTOSS, "protokoll.jsonl", "Festlegung 3", "In 3 Zeilen von 6 fehlt das Feld „wer“")
        m = self.meldungen(pf.VERSTOSS)[0]
        self.assertIn("erste Zeile: 2", m.was)
        self.assertEqual(self.lauf()[0], 1)

    def test_von_aus_a2_ersetzt_wer_nicht(self):
        """So schreibt der Prototyp am 10. Dezember 2026: „von“ statt „wer“."""
        ohne = {k: v for k, v in ZEILE.items() if k != "wer"}
        schreibe(self.wurzel, "protokoll.jsonl", json.dumps(dict(ohne, von="mensch")) + "\n" + json.dumps(dict(ohne, von="carl")) + "\n")
        m = self.erwarte(pf.VERSTOSS, "protokoll.jsonl", "Festlegung 3", "In 2 Zeilen von 2 fehlt das Feld „wer“")
        self.assertIn("in 2 davon steht „von“ aus dem Vorschlag A2", m.was)
        self.erwarte(pf.HINWEIS, "protokoll.jsonl", "Vorschlag A2", "von")

    def test_wer_nennt_weder_carl_noch_mensch(self):
        for wert in ("modell", "Carl", "", 42, None, ["carl"]):
            with self.subTest(wer=wert):
                schreibe(self.wurzel, "protokoll.jsonl", json.dumps(dict(ZEILE, wer=wert)) + "\n")
                self.erwarte(pf.VERSTOSS, "protokoll.jsonl, Zeile 1", "Festlegung 3", "weder carl noch mensch")
        schreibe(self.wurzel, "protokoll.jsonl", json.dumps(dict(ZEILE, wer="carl")) + "\n")
        self.assertEqual([pf.satz(m) for m in self.meldungen()], [])

    def test_protokollfelder_ohne_die_geforderte_angabe(self):
        schreibe(self.wurzel, "protokoll.jsonl", '{"wann":true,"datei":42,"quelle":{"falsch":"falsch"},"wer":"mensch"}\n')
        saetze = [pf.satz(m) for m in self.meldungen(pf.VERSTOSS)]
        self.assertEqual(len(saetze), 3, saetze)
        for feld, wort in (("wann", "wann"), ("datei", "welche Datei"), ("quelle", "aus welcher Quelle")):
            self.assertTrue([s for s in saetze if f"Das Feld „{feld}“ liefert die Angabe „{wort}“ nicht" in s], saetze)
        self.assertEqual(self.lauf()[0], 1)

    def test_protokoll_wann_in_unbekannter_schreibweise_ist_ein_hinweis(self):
        """Für wann im Protokoll ist keine Schreibweise festgelegt, Festlegung 5 gilt für erfasst."""
        schreibe(self.wurzel, "protokoll.jsonl", json.dumps(dict(ZEILE, wann="gestern Abend")) + "\n")
        m = self.erwarte(pf.HINWEIS, "protokoll.jsonl", "Aufbau des Ordners", "nicht als Zeitpunkt")
        self.kein_verstoss()
        self.assertIn("In 1 Zeile erkennt", pf.satz(m))
        schreibe(self.wurzel, "protokoll.jsonl", (json.dumps(dict(ZEILE, wann="gestern Abend")) + "\n") * 2)
        m = self.erwarte(pf.HINWEIS, "protokoll.jsonl", "Aufbau des Ordners", "nicht als Zeitpunkt")
        self.assertIn("In 2 Zeilen erkennt", pf.satz(m))

    def test_aenderung_von_carl_ohne_quelle_ist_ein_verstoss(self):
        eintrag = {"wann": "2026-12-10T14:21:03+01:00", "datei": THEMA, "wer": "carl"}
        for mehr in ({}, {"quelle": ""}, {"quelle": None}, {"quelle": []}, {"herkunft": "q-2026-12-10-142103"}):
            with self.subTest(mehr=mehr):
                schreibe(self.wurzel, "protokoll.jsonl", json.dumps(dict(eintrag, **mehr)) + "\n")
                self.erwarte(pf.VERSTOSS, "protokoll.jsonl, Zeile 1", "Aufbau des Ordners", "nennt aber keine Quelle")
        schreibe(self.wurzel, "protokoll.jsonl", json.dumps(dict(eintrag, quelle=["q-2026-12-10-142103"])) + "\n")
        self.assertEqual([pf.satz(m) for m in self.meldungen()], [])

    def test_eintrag_ohne_quelle_von_mensch_oder_ohne_angabe_wer(self):
        eintrag = {"wann": "2026-12-10T14:21:03+01:00", "datei": THEMA}
        schreibe(self.wurzel, "protokoll.jsonl", json.dumps(dict(eintrag, wer="mensch")) + "\n")
        # Dritte Prüfung, Befund 4: Ob „quelle“ bei einer Änderung durch einen Menschen leer sein darf, sagt
        # Festlegung 3 nicht. Das ist ein Hinweis und kein Verstoß.
        m = self.erwarte(pf.HINWEIS, "protokoll.jsonl", "Festlegung 3", "sagt aber nicht, ob")
        self.assertIn("In 1 Zeile mit „wer“: „mensch“ steht keine Angabe im Feld „quelle“ (erste Zeile: 1)", pf.satz(m))
        self.assertEqual(len(self.meldungen()), 1)
        self.assertEqual(self.lauf()[0], 0)
        for leer in ("", None, []):
            schreibe(self.wurzel, "protokoll.jsonl", (json.dumps(dict(eintrag, wer="mensch", quelle=leer)) + "\n") * 2)
            m = self.erwarte(pf.HINWEIS, "protokoll.jsonl", "Festlegung 3", "sagt aber nicht, ob")
            self.assertIn("In 2 Zeilen mit „wer“: „mensch“", pf.satz(m))
            self.assertEqual(len(self.meldungen()), 1)
        schreibe(self.wurzel, "protokoll.jsonl", json.dumps(eintrag) + "\n")
        m = self.erwarte(pf.HINWEIS, "protokoll.jsonl", "Aufbau des Ordners", "keine Angabe im Feld „quelle“")
        self.assertIn("In 1 Zeile steht keine Angabe", pf.satz(m))
        self.assertIn("ob das eine Änderung von Carl ist", pf.satz(m))
        self.erwarte(pf.VERSTOSS, "protokoll.jsonl", "Festlegung 3", "fehlt das Feld „wer“")
        schreibe(self.wurzel, "protokoll.jsonl", (json.dumps(eintrag) + "\n") * 2)
        m = self.erwarte(pf.HINWEIS, "protokoll.jsonl", "Aufbau des Ordners", "keine Angabe im Feld „quelle“")
        self.assertIn("In 2 Zeilen steht keine Angabe", pf.satz(m))
        self.assertIn("ob das Änderungen von Carl sind", pf.satz(m))

    def test_protokollfelder_aus_a2_sind_ein_hinweis(self):
        schreibe(self.wurzel, "protokoll.jsonl", json.dumps(dict(ZEILE, vorgang="neu", von="mensch")) + "\n")
        self.erwarte(pf.HINWEIS, "protokoll.jsonl", "A2", "vorgang, von")
        self.kein_verstoss()

    def test_datei_ohne_utf8(self):
        for rel in ("kern.md", THEMA, BRIEF, QUELLE, "protokoll.jsonl", "carl.json", "werkzeuge/rechner/LIESMICH.md"):
            with self.subTest(datei=rel):
                wurzel = gueltiger_ordner(os.path.join(self.temp, "utf8-" + rel.replace("/", "-")))
                schreibe(wurzel, rel, "Grüße".encode("latin-1"))
                treffer = [m for m in pf.pruefe(wurzel).meldungen
                           if m.stufe == pf.VERSTOSS and m.datei == rel and m.regel == "Regel 4"
                           and "kein gültiges UTF-8" in m.was]
                self.assertEqual(len(treffer), 1)

    def test_utf8_gilt_fuer_jede_datei_nicht_nur_fuer_vier_endungen(self):
        """Regel 4: Alles ist UTF-8. Nur Originale dürfen etwas anderes sein."""
        for rel in ("themen/notiz.markdown", "themen/notiz", "themen/GROSS.MD", "briefe/brief.html", "kern.csv",
                    "quellen/2026/12/foto.jpg", "werkzeuge/NOTIZ.TXT", "papierkorb/alt.Md", "lose-datei"):
            with self.subTest(datei=rel):
                wurzel = gueltiger_ordner(os.path.join(self.temp, "alle-" + rel.replace("/", "-")))
                schreibe(wurzel, rel, "Grüße".encode("latin-1"))
                treffer = [m for m in pf.pruefe(wurzel).meldungen
                           if m.stufe == pf.VERSTOSS and m.datei == rel and m.regel == "Regel 4"
                           and "kein gültiges UTF-8" in m.was]
                self.assertEqual(len(treffer), 1)

    def test_in_werkzeuge_und_papierkorb_ist_anderes_als_text_erlaubt(self):
        """Festlegung 6: In werkzeuge/ und papierkorb/ darf anderes als Text liegen. Das ergibt weder
        Verstoß noch Hinweis."""
        for rel in ("werkzeuge/rechner.py", "werkzeuge/rechner/bild.png", "papierkorb/werkzeuge/alt.bin",
                    "papierkorb/aufnahme.m4a", "werkzeuge/ohne-endung"):
            with self.subTest(datei=rel):
                wurzel = gueltiger_ordner(os.path.join(self.temp, "erlaubt-" + rel.replace("/", "-")))
                schreibe(wurzel, rel, b"\x89PNG\x00\xff\xfe")
                self.assertEqual([pf.satz(m) for m in pf.pruefe(wurzel).meldungen], [])

    def test_in_werkzeuge_und_papierkorb_muss_eine_textdatei_utf8_sein(self):
        for rel in ("werkzeuge/anleitung.md", "papierkorb/alt.txt", "werkzeuge/daten.JSON"):
            with self.subTest(datei=rel):
                wurzel = gueltiger_ordner(os.path.join(self.temp, "text-" + rel.replace("/", "-")))
                schreibe(wurzel, rel, "Grüße".encode("latin-1"))
                treffer = [m for m in pf.pruefe(wurzel).meldungen if m.stufe == pf.VERSTOSS]
                self.assertEqual([(m.datei, m.regel) for m in treffer], [(rel, "Regel 4")])

    def test_utf8_text_mit_beliebiger_endung_ist_in_ordnung(self):
        schreibe(self.wurzel, "werkzeuge/rechner.py", "print('Grüße')\n")
        schreibe(self.wurzel, "werkzeuge/rechner/tabelle.csv", "a;b\nä;ö\n")
        self.assertEqual([pf.satz(m) for m in self.meldungen()], [])

    def test_original_im_papierkorb_bleibt_ungeprueft_wenn_eine_quelle_es_nennt(self):
        name = "2024-04-18T09-00-00_alt.ORIGINAL.PDF"
        schreibe(self.wurzel, "papierkorb/quellen/2024/04/" + name, ORIGINAL)
        schreibe(self.wurzel, "papierkorb/quellen/2024/04/2024-04-18T09-00-00_alt.md",
                 quellentext(id="q-2024-04-18-090000", erfasst="2024-04-18T09:00:00+02:00", original=name))
        self.assertEqual([pf.satz(m) for m in self.meldungen()], [])

    def test_der_name_allein_macht_keine_datei_zum_original(self):
        """.original. im Namen nimmt eine Datei nur in einem Monatsordner von quellen/ von Regel 4 aus. Im
        Papierkorb darf nach Festlegung 6 ohnehin anderes als Text liegen, solange die Endung keinen Text
        verspricht."""
        for rel, stufen in (("datei.original.md", [pf.VERSTOSS]), ("werkzeuge/datei.original.md", [pf.VERSTOSS]),
                            ("papierkorb/alt.original.md", [pf.VERSTOSS]), ("quellen/datei.original.md", [pf.VERSTOSS]),
                            ("papierkorb/quellen/2024/04/alt.ORIGINAL.PDF", [])):
            with self.subTest(datei=rel):
                wurzel = gueltiger_ordner(os.path.join(self.temp, "name-" + rel.replace("/", "-")))
                schreibe(wurzel, rel, "Grüße".encode("latin-1"))
                treffer = [m for m in pf.pruefe(wurzel).meldungen if m.datei == rel and m.regel == "Regel 4"]
                self.assertEqual([m.stufe for m in treffer], stufen, [pf.satz(m) for m in treffer])

    def test_verwaistes_original_im_quellenmonat_ist_ein_hinweis(self):
        rel = "quellen/2026/12/2026-12-10T14-21-03_anderes.original.pdf"
        schreibe(self.wurzel, rel, ORIGINAL)
        self.erwarte(pf.HINWEIS, rel, "Kopf einer Quelle", "von keiner Quelle")
        self.kein_verstoss()

    def test_original_darf_binaer_sein(self):
        with self.assertRaises(UnicodeDecodeError):
            ORIGINAL.decode("utf-8")
        self.kein_verstoss()

    def test_abgeleitetes_ausserhalb_von_carl(self):
        """Der Name ist nur ein Verdacht und deshalb ein Hinweis."""
        schreibe(self.wurzel, "einbettungen.json", "{}")
        self.erwarte(pf.HINWEIS, "einbettungen.json", "Regel 5", "außerhalb von .carl/")
        self.kein_verstoss()

    def test_in_werkzeuge_und_papierkorb_gibt_es_keinen_verdacht_am_namen(self):
        """Dritte Prüfung, Befund 4: Dort darf nach Festlegung 6 anderes als Text liegen. Eine eigene Datei
        mit Nutzdaten ist deshalb nicht schon wegen ihres Namens oder ihrer Endung verdächtig."""
        for rel in ("werkzeuge/nutzdaten.db", "papierkorb/nutzdaten.db", "werkzeuge/index/tabelle.sqlite",
                    "papierkorb/cache.npy"):
            schreibe(self.wurzel, rel, b"SQLite format 3\x00\xff\xfe")
        self.assertEqual([pf.satz(m) for m in self.meldungen()], [])
        self.assertEqual(self.lauf()[0], 0)
        schreibe(self.wurzel, "nutzdaten.db", "kein Binärinhalt")     # an anderer Stelle bleibt der Verdacht
        self.erwarte(pf.HINWEIS, "nutzdaten.db", "Regel 5", "außerhalb von .carl/")

    def test_handgepflegte_tabelle_namens_cache_ist_kein_verstoss(self):
        schreibe(self.wurzel, "werkzeuge/cache.csv", "a;b\nä;ö\n")
        schreibe(self.wurzel, "cache.csv", "a;b\nä;ö\n")
        self.erwarte(pf.HINWEIS, "cache.csv", "Regel 5", "der Name allein beweist das nicht")
        self.kein_verstoss()
        self.assertEqual(self.lauf()[0], 0)

    def test_index_ordner_ganz_oben(self):
        """Der Ordner ist dem Namen nach verdächtig (Hinweis). Die Datei darin wird trotzdem nach Regel 4 geprüft."""
        schreibe(self.wurzel, "index/suche.sqlite", b"SQLite format 3\x00\xff")
        m = self.erwarte(pf.HINWEIS, "index", "Regel 5", "außerhalb von .carl/")
        self.assertEqual(m.datei, "index")
        self.erwarte(pf.VERSTOSS, "index/suche.sqlite", "Regel 4", "kein gültiges UTF-8")

    def test_verdacht_nach_regel_5_schaltet_die_anderen_pruefungen_nicht_aus(self):
        for rel in ("werkzeuge/cache/unlesbar.md", "cache/suchindex.txt", "themen/cache/seite.md", "briefe/index/brief.md"):
            with self.subTest(datei=rel):
                wurzel = gueltiger_ordner(os.path.join(self.temp, "verdacht-" + rel.replace("/", "-")))
                schreibe(wurzel, rel, b"\xff\xfe kein UTF-8")
                treffer = [m for m in pf.pruefe(wurzel).meldungen if m.stufe == pf.VERSTOSS]
                self.assertEqual([(m.datei, m.regel) for m in treffer], [(rel, "Regel 4")])
        schreibe(self.wurzel, "themen/cache/seite.md", "---\ntitel: T\nerstellt: 2026-12-10\ngeaendert: 2026-12-10\nvon: carl\n---\ntot [q-1999-01-01-000000]\n")
        self.erwarte(pf.VERSTOSS, "themen/cache/seite.md", "Regel 2", "zeigt auf keine Quelle")

    def test_abgeleitetes_in_carl_ist_in_ordnung(self):
        schreibe(self.wurzel, ".carl/index/suche.sqlite", b"SQLite format 3\x00\xff\xfe")
        self.assertEqual([pf.satz(m) for m in self.meldungen()], [])

    def test_themenseite_namens_index_ist_nichts_abgeleitetes(self):
        schreibe(self.wurzel, "themen/index.md", "---\ntitel: Index\nerstellt: 2026-12-10\ngeaendert: 2026-12-10\nvon: mensch\n---\nSatz. [q-2026-12-10-142103]\n")
        self.assertEqual([pf.satz(m) for m in self.meldungen()], [])

    def test_ausgang_jsonl_ist_ein_hinweis(self):
        schreibe(self.wurzel, "ausgang.jsonl", "")
        self.erwarte(pf.HINWEIS, "ausgang.jsonl", "A4", "kennt v0 nicht")
        self.kein_verstoss()

    def test_fehlender_ordner_aus_dem_aufbau_ist_ein_hinweis(self):
        os.rmdir(os.path.join(self.wurzel, "werkzeuge"))
        self.erwarte(pf.HINWEIS, "werkzeuge", "Aufbau des Ordners", "fehlt")
        self.kein_verstoss()

    def test_fehlendes_protokoll_ist_ein_hinweis(self):
        os.remove(os.path.join(self.wurzel, "protokoll.jsonl"))
        self.erwarte(pf.HINWEIS, "protokoll.jsonl", "Aufbau des Ordners", "fehlt")
        self.kein_verstoss()

    def test_rohr_an_stelle_eines_ordners_aus_dem_aufbau_ist_ein_verstoss(self):
        if not hasattr(os, "mkfifo"):
            self.skipTest("kein mkfifo auf diesem System")
        for name in ("themen", "werkzeuge", ".carl", "quellen"):
            with self.subTest(eintrag=name):
                wurzel = gueltiger_ordner(os.path.join(self.temp, "rohr-" + name))
                shutil.rmtree(os.path.join(wurzel, name))
                os.mkfifo(os.path.join(wurzel, name))
                lauf = subprocess.run([sys.executable, "-B", os.path.join(HIER, "pruefe_format.py"), wurzel],
                                      capture_output=True, timeout=20)
                self.assertEqual(lauf.returncode, 1)
                self.assertIn(f"Verstoß gegen v0 in {name} (Abschnitt „Aufbau des Ordners“): Das Format v0 sieht hier einen Ordner vor",
                              lauf.stdout.decode("utf-8"))


class Links(Grundlage):
    def draussen(self):
        ziel = os.path.join(self.temp, "draussen")
        os.makedirs(ziel)
        schreibe(ziel, "geheim.md", "Kein Kopf, und [q-1999-01-01-000000] zeigt ins Leere.\n")
        return ziel

    def test_link_aus_dem_ordner_hinaus(self):
        self.draussen()
        os.symlink("../../draussen/geheim.md", os.path.join(self.wurzel, "themen/geheim.md"))
        self.erwarte(pf.VERSTOSS, "themen/geheim.md", "Regel 6", "aus dem Gedächtnisordner hinaus")

    def test_link_mit_festem_pfad_nach_draussen(self):
        os.symlink(os.path.join(self.draussen(), "geheim.md"), os.path.join(self.wurzel, "themen/geheim.md"))
        self.erwarte(pf.VERSTOSS, "themen/geheim.md", "Regel 6", "mit einem festen Pfad")

    def test_link_mit_festem_pfad_in_den_ordner_ist_ein_verstoss(self):
        """Das Ziel liegt heute im Ordner. In einer Kopie zeigt der Link trotzdem auf die alte Stelle."""
        os.symlink(os.path.join(self.wurzel, "kern.md"), os.path.join(self.wurzel, "themen/fest.md"))
        m = self.erwarte(pf.VERSTOSS, "themen/fest.md", "Regel 6", "mit einem festen Pfad")
        self.assertIn("wandert also nicht mit", m.was)
        self.assertEqual(self.lauf()[0], 1)

    def test_link_ueber_eine_stelle_draussen_zurueck_in_den_ordner_ist_ein_verstoss(self):
        os.symlink("../../carl/kern.md", os.path.join(self.wurzel, "themen/umweg.md"))
        self.erwarte(pf.VERSTOSS, "themen/umweg.md", "Regel 6", "aus dem Gedächtnisordner hinaus")

    def test_linkkette_wird_am_ganzen_weg_beurteilt(self):
        """Ein Link im Ordner, der auf einen Link nach draußen zeigt, führt selbst hinaus."""
        os.symlink("../../draussen", os.path.join(self.wurzel, "werkzeuge/tor"))
        os.symlink("../werkzeuge/tor/geheim.md", os.path.join(self.wurzel, "themen/kette.md"))
        os.symlink("../werkzeuge/tor/../carl/kern.md", os.path.join(self.wurzel, "themen/kette-zurueck.md"))
        verstoesse = sorted(m.datei for m in self.meldungen(pf.VERSTOSS) if m.regel == "Regel 6")
        self.assertEqual(verstoesse, ["themen/kette-zurueck.md", "themen/kette.md", "werkzeuge/tor"])

    def test_link_ohne_ziel_oder_im_kreis_ist_ein_eigener_hinweis(self):
        os.symlink("gibt-es-nicht.md", os.path.join(self.wurzel, "themen/leer.md"))
        os.symlink("kreis-b.md", os.path.join(self.wurzel, "themen/kreis-a.md"))
        os.symlink("kreis-a.md", os.path.join(self.wurzel, "themen/kreis-b.md"))
        for rel in ("themen/leer.md", "themen/kreis-a.md", "themen/kreis-b.md"):
            self.erwarte(pf.HINWEIS, rel, "Regel 6", "dessen Ziel das Werkzeug im Ordner nicht findet")
        self.kein_verstoss()

    def test_link_ueber_unterordner_und_zurueck_bleibt_im_ordner(self):
        os.symlink("../themen/../kern.md", os.path.join(self.wurzel, "themen/innen.md"))
        os.symlink("..", os.path.join(self.wurzel, "werkzeuge/hoch"))
        self.erwarte(pf.HINWEIS, "themen/innen.md", "Regel 6", "im selben Ordner")
        self.erwarte(pf.HINWEIS, "werkzeuge/hoch", "Regel 6", "im selben Ordner")
        self.kein_verstoss()

    def test_wurzel_als_link_wird_gemeldet_und_ihr_ziel_geprueft(self):
        link = os.path.join(self.temp, "zeiger")
        os.symlink(self.wurzel, link)
        os.remove(os.path.join(self.wurzel, "kern.md"))
        for angabe in (link, link + "/"):
            with self.subTest(angabe=angabe):
                meldungen = pf.pruefe(angabe).meldungen
                hinweise = [m for m in meldungen if m.stufe == pf.HINWEIS and m.datei == "." and m.regel == "Regel 6"]
                self.assertEqual(len(hinweise), 1, [pf.satz(m) for m in meldungen])
                self.assertIn("selbst ein symbolischer Link", hinweise[0].was)
                self.assertIn(os.path.realpath(self.wurzel), hinweise[0].was)
                self.assertEqual([m.datei for m in meldungen if m.stufe == pf.VERSTOSS], ["kern.md"])
        self.assertFalse([m for m in self.meldungen() if m.datei == "."])

    def test_zweiter_name_ausserhalb_ist_ein_hinweis(self):
        """Ein harter Link nach draußen lässt sich nicht verfolgen. Das Werkzeug sagt, dass es ihn gibt."""
        os.makedirs(os.path.join(self.temp, "draussen"))
        try:
            os.link(os.path.join(self.wurzel, "kern.md"), os.path.join(self.temp, "draussen", "kern-zweitname.md"))
            os.link(os.path.join(self.wurzel, THEMA), os.path.join(self.wurzel, "werkzeuge/zweitname-innen.md"))
        except OSError:
            self.skipTest("keine harten Links auf diesem Dateisystem")
        self.erwarte(pf.HINWEIS, "kern.md", "Regel 6", "zweiten Namen")
        self.assertEqual(len(self.meldungen()), 1, [pf.satz(m) for m in self.meldungen()])

    def test_link_auf_ordner_wird_nicht_betreten(self):
        os.symlink(self.draussen(), os.path.join(self.wurzel, "themen/mehr"))
        self.erwarte(pf.VERSTOSS, "themen/mehr", "Regel 6", "mit einem festen Pfad")
        self.assertFalse([m for m in self.meldungen() if "geheim" in pf.satz(m) or "1999" in pf.satz(m)])
        os.remove(os.path.join(self.wurzel, "themen/mehr"))
        os.symlink("../../draussen", os.path.join(self.wurzel, "themen/mehr"))
        self.erwarte(pf.VERSTOSS, "themen/mehr", "Regel 6", "aus dem Gedächtnisordner hinaus")
        self.assertFalse([m for m in self.meldungen() if "geheim" in pf.satz(m) or "1999" in pf.satz(m)])

    def test_original_als_link_nach_draussen(self):
        schreibe(self.temp, "draussen/original.pdf", ORIGINAL)
        os.remove(os.path.join(self.wurzel, ORIGINALDATEI))
        os.symlink("../../../../draussen/original.pdf", os.path.join(self.wurzel, ORIGINALDATEI))
        self.erwarte(pf.VERSTOSS, ORIGINALDATEI, "Regel 6", "hinaus", genau_ein_verstoss=False)
        self.erwarte(pf.VERSTOSS, QUELLE, "Regel 1", "ist ein symbolischer Link", genau_ein_verstoss=False)
        self.assertFalse([m for m in self.meldungen() if "Prüfsumme" in m.was])   # über fremde Bytes wird nicht gerechnet

    def test_link_im_ordner_ist_ein_hinweis(self):
        os.symlink("fahrrad-fuer-den-geist.md", os.path.join(self.wurzel, "themen/zweitname.md"))
        self.erwarte(pf.HINWEIS, "themen/zweitname.md", "Regel 6", "im selben Ordner")
        self.kein_verstoss()

    def test_kern_als_link_im_ordner_gilt_nicht_als_kern(self):
        os.remove(os.path.join(self.wurzel, "kern.md"))
        os.symlink(THEMA, os.path.join(self.wurzel, "kern.md"))
        self.erwarte(pf.VERSTOSS, "kern.md", "Aufbau des Ordners", "symbolischer Link")

    def test_steuerzeichen_im_dateinamen_schreiben_keine_eigene_zeile(self):
        schreibe(self.wurzel, "themen/a\nVerstoß gegen v0 in erfunden.txt", b"\xff")
        for m in self.meldungen():
            self.assertNotIn("\n", pf.satz(m))


class NurLesen(Grundlage):
    def test_ordner_bleibt_bit_fuer_bit_gleich(self):
        """Ein Ordner mit vielen Fehlern wird geprüft und ist danach unverändert, auch außerhalb."""
        w = self.wurzel
        draussen = os.path.join(self.temp, "draussen")
        schreibe(draussen, "ziel.md", "draußen\n")
        os.symlink(os.path.join(draussen, "ziel.md"), os.path.join(w, "themen/hinaus.md"))
        os.symlink(draussen, os.path.join(w, "briefe/ordner-hinaus"))
        os.symlink("kern.md", os.path.join(w, "kern-zweitname.md"))
        os.symlink("gibt-es-nicht", os.path.join(w, "themen/kaputter-link.md"))
        schreibe(w, "themen/latin.md", "Grüße".encode("latin-1"))
        schreibe(w, "themen/tot.md", "Ohne Kopf. [q-2024-04-18-090000]\n")
        schreibe(w, "protokoll.jsonl", "{kaputt\n\n[]\n")
        schreibe(w, "quellen/2026/12/2026-12-10T14-21-03_zweite.md", quellentext())
        schreibe(w, ORIGINALDATEI, b"anders")
        schreibe(w, "themen/einbettungen.json", "{}")
        schreibe(w, "papierkorb/alt.md", quellentext())
        os.chmod(os.path.join(w, "kern.md"), 0o444)
        if hasattr(os, "mkfifo"):
            os.mkfifo(os.path.join(w, "themen/rohr.md"))   # würde beim Öffnen hängen bleiben
        vorher, vorher_draussen = abbild(w), abbild(draussen)
        pruefung = pf.pruefe(w)
        lauf = subprocess.run([sys.executable, "-B", os.path.join(HIER, "pruefe_format.py"), w],
                              capture_output=True, timeout=60)
        self.assertEqual(lauf.returncode, 1)
        self.assertGreaterEqual(len([m for m in pruefung.meldungen if m.stufe == pf.VERSTOSS]), 8)
        self.assertEqual(abbild(w), vorher)
        self.assertEqual(abbild(draussen), vorher_draussen)
        self.assertEqual(sorted(os.listdir(self.temp)), ["carl", "draussen"])

    def test_gueltiger_ordner_bleibt_gleich(self):
        vorher = abbild(self.wurzel)
        pf.pruefe(self.wurzel)
        self.assertEqual(abbild(self.wurzel), vorher)

    def test_auch_ein_abgebrochener_lauf_laesst_den_ordner_gleich(self):
        vorher = abbild(self.wurzel)

        def kaputt(pruefung):
            raise RuntimeError("erfundener Fehler")

        with mock.patch.object(pf.Pruefung, "themen_und_briefe", kaputt):
            self.assertEqual(self.haupt()[0], 2)
        self.assertEqual(abbild(self.wurzel), vorher)
        self.assertEqual(sorted(os.listdir(self.temp)), ["carl"])

    def test_die_pruefung_haelt_keinen_ordner_offen(self):
        """Nach dem Lauf sind alle geöffneten Ordner und Dateien wieder geschlossen."""
        if not os.path.isdir("/dev/fd"):
            self.skipTest("kein /dev/fd auf diesem System")
        schreibe(self.wurzel, "werkzeuge/a/b/c/notiz.txt", "tief\n")
        vorher = len(os.listdir("/dev/fd"))
        for _ in range(3):
            pf.pruefe(self.wurzel)
            self.haupt()
        self.assertEqual(len(os.listdir("/dev/fd")), vorher)


class AustauschWaehrendDesLaufs(Grundlage):
    """Befund 1: Zwischen dem Nachsehen und dem Öffnen kann jemand einen Eintrag austauschen. Das Werkzeug
    darf dann nichts lesen, was außerhalb des Ordners liegt. Der Test tauscht den Eintrag in dem Augenblick
    aus, in dem das Werkzeug ihn öffnen will, also nach jeder Prüfung der Art."""

    def setUp(self):
        super().setUp()
        self.draussen = os.path.join(self.temp, "draussen")
        schreibe(self.draussen, "geheim.md", "Kein Kopf, und [q-1999-01-01-000000] zeigt ins Leere.\n")
        schreibe(self.draussen, "fremd.pdf", b"fremde Bytes von draussen")

    def lauf_mit_austausch(self, name, tauschen, beim=1):
        """Lässt main laufen und ruft tauschen() auf, kurz bevor das Werkzeug den Eintrag name öffnet
        (beim=2: kurz bevor es ihn zum zweiten Mal öffnet)."""
        echt = os.open
        zustand = {"getauscht": False, "mal": 0}

        def oeffnen(pfad, flags, mode=0o777, *, dir_fd=None):
            if pfad == name:
                zustand["mal"] += 1
            if pfad == name and zustand["mal"] == beim and not zustand["getauscht"]:
                zustand["getauscht"] = True
                tauschen()
            return echt(pfad, flags, mode, dir_fd=dir_fd)

        with mock.patch.object(os, "open", oeffnen):
            code, aus, fehler = self.haupt()
        self.assertTrue(zustand["getauscht"], "Der Eintrag wurde nie geöffnet, der Test prüft dann nichts")
        return code, aus + fehler

    def ersetze_durch_link(self, rel, ziel):
        def tauschen():
            pfad = os.path.join(self.wurzel, rel)
            os.rename(pfad, os.path.join(self.temp, "weggelegt"))
            os.symlink(ziel, pfad)
        return tauschen

    def erwarte_nichts_von_draussen(self, code, text, rel):
        self.assertEqual(code, 2, text)
        self.assertIn(f"Nicht geprüft in {rel}", text)
        self.assertIn("während der Prüfung ausgetauscht", text)
        self.assertIn("Ergebnis: Die Prüfung ist unvollständig", text)
        self.assertNotIn("1999", text)          # der Verweis aus der Datei draußen
        self.assertNotIn("Kopf fehlt", text)    # die Datei draußen hat keinen Kopf
        self.assertNotIn("Traceback", text)

    def test_themendatei_wird_durch_link_nach_draussen_ersetzt(self):
        code, text = self.lauf_mit_austausch("fahrrad-fuer-den-geist.md",
                                             self.ersetze_durch_link(THEMA, os.path.join(self.draussen, "geheim.md")))
        self.erwarte_nichts_von_draussen(code, text, THEMA)

    def test_original_wird_durch_link_nach_draussen_ersetzt(self):
        """Die Prüfsumme wird nicht über die fremden Bytes gerechnet."""
        code, text = self.lauf_mit_austausch("2026-12-10T14-21-03_notiz.original.pdf",
                                             self.ersetze_durch_link(ORIGINALDATEI, os.path.join(self.draussen, "fremd.pdf")))
        self.erwarte_nichts_von_draussen(code, text, ORIGINALDATEI)
        self.assertNotIn("stimmt nicht mit dem Original", text)
        self.assertNotIn(hashlib.sha256(b"fremde Bytes von draussen").hexdigest()[:12], text)

    def test_themenordner_wird_durch_link_nach_draussen_ersetzt(self):
        code, text = self.lauf_mit_austausch("themen", self.ersetze_durch_link("themen", self.draussen))
        self.erwarte_nichts_von_draussen(code, text, "themen")
        self.assertNotIn("geheim", text)

    def test_ordner_ueber_der_datei_wird_nach_dem_durchgang_ersetzt(self):
        """Der Monatsordner wird ausgetauscht, nachdem das Werkzeug ihn einmal durchgesehen hat und bevor
        es ihn betritt, um die Quelle darin zu lesen."""
        os.makedirs(os.path.join(self.draussen, "12"))
        schreibe(self.draussen, "12/2026-12-10T14-21-03_notiz.md", "Kein Kopf, und [q-1999-01-01-000000].\n")

        def tauschen():
            os.rename(os.path.join(self.wurzel, "quellen/2026/12"), os.path.join(self.temp, "weggelegt"))
            os.symlink(os.path.join(self.draussen, "12"), os.path.join(self.wurzel, "quellen/2026/12"))

        code, text = self.lauf_mit_austausch("12", tauschen, beim=2)
        self.erwarte_nichts_von_draussen(code, text, QUELLE)

    def test_ordner_wird_ersetzt_bevor_das_original_nachgeschlagen_wird(self):
        os.makedirs(os.path.join(self.draussen, "12"))
        schreibe(self.draussen, "12/2026-12-10T14-21-03_notiz.original.pdf", b"fremde Bytes von draussen")

        def tauschen():
            os.rename(os.path.join(self.wurzel, "quellen/2026/12"), os.path.join(self.temp, "weggelegt"))
            os.symlink(os.path.join(self.draussen, "12"), os.path.join(self.wurzel, "quellen/2026/12"))

        code, text = self.lauf_mit_austausch("12", tauschen, beim=3)
        self.erwarte_nichts_von_draussen(code, text, ORIGINALDATEI)
        self.assertNotIn("stimmt nicht mit dem Original", text)

    def test_datei_wird_durch_ein_rohr_ersetzt(self):
        """Das Öffnen bleibt nicht hängen, und aus dem Rohr wird nichts gelesen."""
        if not hasattr(os, "mkfifo"):
            self.skipTest("kein mkfifo auf diesem System")

        def tauschen():
            os.remove(os.path.join(self.wurzel, "kern.md"))
            os.mkfifo(os.path.join(self.wurzel, "kern.md"))

        code, text = self.lauf_mit_austausch("kern.md", tauschen)
        self.assertEqual(code, 2, text)
        self.assertIn("Nicht geprüft in kern.md", text)

    # -- Nachprüfung, Befund 1: der angegebene Ordner selbst, und ein Austausch ohne Link --
    def weglegen_und(self, rel, danach):
        """Legt den Eintrag rel (oder mit "" den angegebenen Ordner) nach draußen und ruft danach(alter
        Platz, neuer Platz) auf, um an den alten Platz etwas anderes zu legen."""
        def tauschen():
            pfad = os.path.join(self.wurzel, rel) if rel else self.wurzel
            weg = os.path.join(self.temp, "weggelegt")
            os.rename(pfad, weg)
            danach(pfad, weg)
        return tauschen

    def lauf_mit_austausch_der_wurzel(self, danach):
        """Tauscht den angegebenen Ordner aus, kurz bevor das Werkzeug ihn öffnet, also nach der Prüfung,
        ob dort ein Ordner liegt."""
        self.temp = os.path.realpath(self.temp)       # der Test nennt den Ordner so, wie das Werkzeug ihn öffnet
        self.wurzel = os.path.realpath(self.wurzel)
        self.anderer = gueltiger_ordner(os.path.join(self.temp, "anderer"))
        os.remove(os.path.join(self.anderer, "kern.md"))   # daran wäre zu erkennen, dass er geprüft wurde
        code, text = self.lauf_mit_austausch(self.wurzel, self.weglegen_und("", danach))
        self.assertEqual(code, 2, text)
        self.assertIn("Nicht geprüft", text)
        self.assertIn("während der Prüfung ausgetauscht", text)
        self.assertNotIn("Gelesen:", text)       # über einen anderen Ordner gibt es keinen Bericht
        self.assertNotIn("kern.md", text)
        self.assertNotIn("Traceback", text)

    def test_angegebener_ordner_wird_durch_link_auf_anderen_ordner_ersetzt(self):
        self.lauf_mit_austausch_der_wurzel(lambda pfad, weg: os.symlink(self.anderer, pfad))

    def test_angegebener_ordner_wird_durch_anderen_ordner_ersetzt(self):
        self.lauf_mit_austausch_der_wurzel(lambda pfad, weg: os.rename(self.anderer, pfad))

    def test_angegebener_ordner_wird_durch_link_auf_denselben_ordner_ersetzt(self):
        """Der Ordner ist derselbe, liegt aber woanders. Am alten Platz liegt nur noch ein Link."""
        self.lauf_mit_austausch_der_wurzel(lambda pfad, weg: os.symlink(weg, pfad))

    # -- Dritte Prüfung, Befund 1: Austausch, während das Werkzeug den angegebenen Ordner auflöst --
    def lauf_mit_austausch_beim_aufloesen(self, angabe, tauschen):
        """Ruft tauschen() auf, kurz bevor das Werkzeug den angegebenen Ordner auflöst, also nach dem ersten
        Nachsehen und vor dem Öffnen."""
        echt = os.path.realpath
        zustand = {"getauscht": False}

        def aufloesen(pfad, *mehr, **noch_mehr):
            if not zustand["getauscht"]:
                zustand["getauscht"] = True
                tauschen()
            return echt(pfad, *mehr, **noch_mehr)

        with mock.patch.object(os.path, "realpath", aufloesen):
            code, aus, fehler = self.haupt(angabe)
        self.assertTrue(zustand["getauscht"], "Der Ordner wurde nie aufgelöst, der Test prüft dann nichts")
        text = aus + fehler
        self.assertEqual(code, 2, text)
        self.assertIn("Nicht geprüft", text)
        self.assertIn("während der Prüfung ausgetauscht", text)
        self.assertNotIn("Gelesen:", text)
        self.assertNotIn("Traceback", text)

    def test_angegebener_ordner_wird_vor_dem_aufloesen_durch_link_auf_denselben_ordner_ersetzt(self):
        """Der Ordner wird weggelegt, an seinem Platz liegt ein Link auf ihn. Gerät und Nummer bleiben
        gleich, nur am Link ist der Austausch zu erkennen."""
        self.temp = os.path.realpath(self.temp)
        self.wurzel = os.path.realpath(self.wurzel)
        for angabe in (self.wurzel, self.wurzel + "/"):
            with self.subTest(angabe=angabe):
                weg = os.path.join(self.temp, "weggelegt")

                def tauschen():
                    os.rename(self.wurzel, weg)
                    os.symlink(weg, self.wurzel)

                self.lauf_mit_austausch_beim_aufloesen(angabe, tauschen)
                os.remove(self.wurzel)
                os.rename(weg, self.wurzel)

    def test_link_als_angegebener_ordner_wird_vor_dem_aufloesen_ausgetauscht(self):
        """Der angegebene Ordner ist ein Link. Beim Auflösen zeigt er schon auf einen anderen Ordner, oder an
        seinem Platz liegt der Ordner selbst."""
        self.temp = os.path.realpath(self.temp)
        self.wurzel = os.path.realpath(self.wurzel)
        anderer = gueltiger_ordner(os.path.join(self.temp, "anderer"))
        link = os.path.join(self.temp, "zeiger")

        def auf_anderen():
            os.remove(link)
            os.symlink(anderer, link)

        def ordner_statt_link():
            os.remove(link)
            os.rename(self.wurzel, link)

        for tauschen in (auf_anderen, ordner_statt_link):
            with self.subTest(tausch=tauschen.__name__):
                os.symlink(self.wurzel, link)
                self.lauf_mit_austausch_beim_aufloesen(link, tauschen)
                os.remove(link) if os.path.islink(link) else os.rename(link, self.wurzel)

    def erwarte_nicht_geprueft(self, code, text, rel):
        self.assertEqual(code, 2, text)
        self.assertIn(f"Nicht geprüft in {rel}", text)
        self.assertIn("während der Prüfung ausgetauscht", text)
        self.assertIn("Ergebnis: Die Prüfung ist unvollständig", text)
        self.assertNotIn("Traceback", text)

    def test_datei_wird_durch_andere_gewoehnliche_datei_ersetzt(self):
        """Kein Link, nur eine neue Datei am selben Platz: Geprüft würde etwas anderes als beim Nachsehen."""
        code, text = self.lauf_mit_austausch("kern.md", self.weglegen_und(
            "kern.md", lambda pfad, weg: schreibe(self.wurzel, "kern.md", b"neu und kein UTF-8: \xff\n")))
        self.erwarte_nicht_geprueft(code, text, "kern.md")
        self.assertNotIn("kein gültiges UTF-8", text)   # die neue Datei wurde nicht gelesen

    def test_ordner_wird_durch_anderen_ordner_ersetzt(self):
        def danach(pfad, weg):
            schreibe(self.wurzel, "themen/neu.md", "Kein Kopf, und [q-1999-01-01-000000] zeigt ins Leere.\n")

        code, text = self.lauf_mit_austausch("themen", self.weglegen_und("themen", danach))
        self.erwarte_nichts_von_draussen(code, text, "themen")

    def test_datei_wird_durch_link_auf_dieselbe_datei_ersetzt(self):
        """Die Datei ist dieselbe, liegt aber draußen. Einem Link folgt das Werkzeug auch dann nicht."""
        code, text = self.lauf_mit_austausch("kern.md", self.weglegen_und("kern.md", lambda pfad, weg: os.symlink(weg, pfad)))
        self.erwarte_nicht_geprueft(code, text, "kern.md")

    def test_ordner_wird_durch_link_auf_denselben_ordner_ersetzt(self):
        code, text = self.lauf_mit_austausch("themen", self.weglegen_und("themen", lambda pfad, weg: os.symlink(weg, pfad)))
        self.erwarte_nicht_geprueft(code, text, "themen")

    def test_nach_dem_oeffnen_zaehlt_nur_eine_gewoehnliche_datei(self):
        """Die eine Stelle, an der geöffnet wird, liest kein Rohr, auch wenn es dasselbe ist wie beim Nachsehen."""
        if not hasattr(os, "mkfifo"):
            self.skipTest("kein mkfifo auf diesem System")
        rohr = os.path.join(self.temp, "rohr")
        os.mkfifo(rohr)
        s = os.lstat(rohr)
        with self.assertRaises(pf.KeineDatei):
            os.close(pf.oeffnen(rohr, pf.DATEI_OFFEN, (s.st_dev, s.st_ino)))


class OhneLeserecht(Grundlage):
    """Nachprüfung, Befund 2: Was sich nicht lesen lässt, ist nicht geprüft. Es ist kein Verstoß, und der
    Lauf endet mit 2."""

    def setUp(self):
        super().setUp()
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            self.skipTest("mit allen Rechten lässt sich jede Datei lesen")

    def sperren(self, rel, rechte=0):
        pfad = os.path.join(self.wurzel, rel)
        self.addCleanup(os.chmod, pfad, 0o700)   # damit der temporäre Ordner sich löschen lässt
        os.chmod(pfad, rechte)

    def erwarte_ungeprueft(self, rel):
        code, aus, fehler = self.haupt()
        text = aus + fehler
        self.assertEqual(code, 2, text)
        self.assertIn(f"Nicht geprüft in {rel} (Regel 4)", text)
        self.assertIn("Leserecht", text)
        self.assertIn("Verstöße gegen v0: 0", text)
        self.assertIn("Ergebnis: Die Prüfung ist unvollständig", text)
        self.assertNotIn("Traceback", text)

    def test_datei_ohne_leserecht(self):
        self.sperren("kern.md")
        self.erwarte_ungeprueft("kern.md")

    def test_original_ohne_leserecht(self):
        self.sperren(ORIGINALDATEI)
        self.erwarte_ungeprueft(ORIGINALDATEI)

    def test_ordner_ohne_leserecht(self):
        self.sperren("themen")
        self.erwarte_ungeprueft("themen")

    def test_ordner_der_sich_auflisten_aber_nicht_betreten_laesst(self):
        self.sperren("themen", 0o400)
        self.erwarte_ungeprueft(THEMA)


class NachsehenScheitert(Grundlage):
    """Dritte Prüfung, Befund 2: Nur wenn das Betriebssystem sagt, dass an einer Stelle nichts liegt, fehlt
    dort etwas. Scheitert das Nachsehen aus einem anderen Grund, ist die Stelle nicht geprüft, und der Lauf
    endet mit 2."""

    def lauf_mit_fehler(self, funktion, name, fehler, beim=1):
        """Lässt main laufen. Der Aufruf Nummer beim von os.<funktion> für den Eintrag name scheitert."""
        echt = getattr(os, funktion)
        mal = [0]

        def nachsehen(pfad, *mehr, **noch_mehr):
            if name is None or pfad == name:
                mal[0] += 1
                if mal[0] == beim:
                    raise fehler
            return echt(pfad, *mehr, **noch_mehr)

        with mock.patch.object(os, funktion, nachsehen):
            code, aus, fehler_aus = self.haupt()
        self.assertGreaterEqual(mal[0], beim, "Die Stelle wurde nie nachgesehen, der Test prüft dann nichts")
        text = aus + fehler_aus
        self.assertEqual(code, 2, text)
        self.assertIn("Verstöße gegen v0: 0", text)
        self.assertIn("Ergebnis: Die Prüfung ist unvollständig", text)
        self.assertNotIn("Traceback", text)
        return text

    def test_original_laesst_sich_wegen_fehlender_rechte_nicht_nachsehen(self):
        """Das Original liegt da. Das zweite Nachsehen (beim Prüfen der Quelle) wird verweigert."""
        text = self.lauf_mit_fehler("stat", "2026-12-10T14-21-03_notiz.original.pdf", PermissionError(13, "verweigert"), beim=2)
        self.assertIn(f"Nicht geprüft in {ORIGINALDATEI} (Regel 4)", text)
        self.assertIn("Leserecht", text)
        self.assertNotIn("liegt aber nicht neben der Quelle", text)

    def test_original_laesst_sich_aus_anderem_grund_nicht_nachsehen(self):
        text = self.lauf_mit_fehler("stat", "2026-12-10T14-21-03_notiz.original.pdf", OSError(5, "Ein-/Ausgabefehler"), beim=2)
        self.assertIn(f"Nicht geprüft in {ORIGINALDATEI} (Regel 4)", text)
        self.assertIn("ließ sich nicht nachsehen", text)
        self.assertNotIn("liegt aber nicht neben der Quelle", text)
        self.assertNotIn("Ein-/Ausgabefehler", text)   # Fehlertexte des Betriebssystems stehen nicht im Bericht

    def test_original_mit_unmoeglich_langem_namen_fehlt(self):
        """Einen so langen Namen kann es in keinem Ordner geben. Das ist dasselbe wie „liegt nicht da“."""
        lang = "a" * 300 + ".original.pdf"
        schreibe(self.wurzel, QUELLE, quellentext(original=lang))
        self.erwarte(pf.VERSTOSS, QUELLE, "Regel 1", "liegt aber nicht neben der Quelle")

    def test_link_dessen_ziel_sich_nicht_lesen_laesst(self):
        """Ohne das Ziel kann das Werkzeug nicht sagen, ob der Link aus dem Ordner hinaus zeigt."""
        os.symlink("../../draussen", os.path.join(self.wurzel, "werkzeuge", "zeiger"))
        text = self.lauf_mit_fehler("readlink", "zeiger", PermissionError(13, "verweigert"))
        self.assertIn("Nicht geprüft in werkzeuge/zeiger", text)
        self.assertNotIn("dessen Ziel das Werkzeug im Ordner nicht findet", text)

    def test_eintrag_aus_dem_aufbau_laesst_sich_nicht_nachsehen(self):
        """Lässt sich ein Eintrag nicht ansehen, sagt das Werkzeug nicht, er fehle."""
        for name in ("carl.json", "kern.md", "themen", "protokoll.jsonl"):
            with self.subTest(eintrag=name):
                text = self.lauf_mit_fehler("stat", name, PermissionError(13, "verweigert"))
                self.assertIn(f"Nicht geprüft in {name} (Regel 4)", text)
                self.assertNotIn("fehlt", text.split("Was dieses Werkzeug nicht prüfen kann")[0].replace("fehlt das Leserecht", ""))

    def test_angegebener_ordner_laesst_sich_nicht_auflisten(self):
        text = self.lauf_mit_fehler("listdir", None, PermissionError(13, "verweigert"))
        self.assertIn("Nicht geprüft in . (Regel 4)", text)
        self.assertNotIn("fehlt", text.split("Was dieses Werkzeug nicht prüfen kann")[0].replace("fehlt das Leserecht", ""))


class LangeVerweise(Grundlage):
    """Nachprüfung, Befund 3: Die Suche nach Verweisen braucht für jeden Text nur einen Durchgang."""

    # Das Muster vor der Nachprüfung. Es steht hier nur zum Vergleich und wird nur auf kurze Texte angewandt.
    FRUEHER = re.compile(r"\[(\s*)([qQ][" + pf.STRICHE + r"]\d[^\[\]\s]*)([^\[\]]*)\]")

    def test_langer_text_haelt_die_pruefung_nicht_auf(self):
        n = 200_000
        for was, text in (("Verweis ohne schließende Klammer", "[q-" + "1" * n),
                          ("Verweis ohne schließende Klammer mit Leerraum", "[q-1" + " x" * (n // 2)),
                          ("viele Verweise ohne schließende Klammer", "[q-1 " * (n // 5)),
                          ("viel Leerraum nach der Klammer", "[" + " " * n + "q-1"),
                          ("viele Klammern", "[ " * (n // 2))):
            with self.subTest(was=was):
                schreibe(self.wurzel, BRIEF, text + "\n")
                beginn = time.monotonic()
                try:
                    lauf = subprocess.run([sys.executable, "-B", os.path.join(HIER, "pruefe_format.py"), self.wurzel],
                                          capture_output=True, timeout=2)
                except subprocess.TimeoutExpired:
                    self.fail(f"Die Prüfung war nach 2 Sekunden nicht fertig ({was}, {n} Zeichen)")
                self.assertLess(time.monotonic() - beginn, 2)
                self.assertEqual(lauf.returncode, 0, lauf.stdout.decode("utf-8"))

    def test_viele_meldungen_halten_die_pruefung_nicht_auf(self):
        """Dieselbe Schwäche an anderer Stelle: Auch bei sehr vielen toten Verweisen wächst die Zeit nur mit
        ihrer Zahl. Vorher wurde jede neue Meldung mit allen bisherigen verglichen."""
        n = 40_000
        schreibe(self.wurzel, BRIEF, "".join(f"[q-1999-01-01-{i:06d}]\n" for i in range(n)))
        beginn = time.monotonic()
        verstoesse = self.meldungen(pf.VERSTOSS)
        self.assertLess(time.monotonic() - beginn, 2)
        self.assertEqual(len(verstoesse), n)

    def test_bisher_erkannte_verweisformen_werden_weiter_erkannt(self):
        texte = (
            "Ein Satz. [q-2026-12-10-142103]", "[q-2026-12-10-142103][q-2024-04-18-090000]",
            "[q-2026-12-10-142103 §3] und [q-2026-12-10-142103 00:01:02]", "[q-2026-12-10-142103 entfernt 2026-12-11]",
            "[ q-2026-12-10-142103 ]", "[\nq-2026-12-10-142103]", "[q-2026-12-10-142103\n]", "[\t\n q-1\u00a0zusatz ]",
            "[Q-2026-12-10-142103]", "[q–2026-12-10-142103]", "[q‑2026]", "[q-٢٠٢٦-12-10-142103]", "[q-2026-12-10]", "[q-1]",
            "[q-2026-12-10-142103 und noch etwas]", "[q-2026-12-10-142103](https://example.org/q-1)",
            "[[q-2026-12-10-142103]]", "[q-1 [q-2026-12-10-142103] ]", "[q-1 [q-2 [q-3]", "[q-1 ]]",
            "Zeile eins [q-1\nZeile zwei] und [q-2\n\nzwei Zeilen später]",
            "kein Verweis: [q-], [q], [x-1], [q 1], q-2026-12-10-142103, [q-a], [-1]", "offen am Ende [q-2026-12-10-142103",
            "[q-1", "[", "]", "", "[q-1]" * 50, "Text [q-1] Text [ q-2 x] Text [q-3\n] Text",
        )
        for text in texte:
            with self.subTest(text=text):
                frueher = [(m.start(), m.group(0)) + m.groups() for m in self.FRUEHER.finditer(text)]
                self.assertEqual(list(pf.verweise_finden(text)), frueher)
        self.assertEqual(list(pf.verweise_finden("a [ q-1 §2] b")), [(2, "[ q-1 §2]", " ", "q-1", " §2")])


if __name__ == "__main__":
    unittest.main(verbosity=2)
