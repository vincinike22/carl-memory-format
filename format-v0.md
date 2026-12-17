# Gedächtnisformat v0

Stand: 11. Dezember 2026. Entwurf v0, öffentlich seit 17. Dezember 2026.

Dieses Dokument beschreibt, wie Carls Gedächtnis auf der Platte liegt. Es ist so geschrieben, dass du danach einen Ordner bauen kannst, den das Prüfwerkzeug `pruefe_format.py` ohne Verstoß annimmt. Wer gleich bauen will, beginnt bei [Abschnitt 15](#15-in-zehn-minuten-zum-ersten-gültigen-ordner).

## Inhalt

Zum Bauen: [Abschnitt 15](#15-in-zehn-minuten-zum-ersten-gültigen-ordner). Die Regeln R1 bis R38 stehen in den Abschnitten [5](#5-aufbau-des-ordners-und-erlaubte-dateiarten) bis [12](#12-papierkorb-und-entfernen). Was das Werkzeug zu jeder Regel meldet, steht in [Abschnitt 13, „Je Regel“](#je-regel), die Abweichungen W1 bis W13 stehen in [Abschnitt 17, „Werkzeug und Text“](#werkzeug-und-text).

1. [Zweck und Status](#1-zweck-und-status)
2. [So liest du dieses Dokument](#2-so-liest-du-dieses-dokument)
3. [Begriffe](#3-begriffe)
4. [Die sechs Grundregeln](#4-die-sechs-grundregeln)
5. [Aufbau des Ordners und erlaubte Dateiarten](#5-aufbau-des-ordners-und-erlaubte-dateiarten) (R1)
6. [carl.json und die JSON-Dateien](#6-carljson-und-die-json-dateien) (R2 bis R4)
7. [kern.md](#7-kernmd) (R5 bis R7)
8. [Quellen](#8-quellen) (R8 bis R22)
9. [Themenseiten, Briefe und Verweise](#9-themenseiten-briefe-und-verweise) (R23 bis R27)
10. [Protokoll](#10-protokoll) (R28 bis R32)
11. [Lesbarkeit, Abgeleitetes, Mitnehmen](#11-lesbarkeit-abgeleitetes-mitnehmen) (R33 bis R36)
12. [Papierkorb und Entfernen](#12-papierkorb-und-entfernen) (R37, R38)
13. [Was das Prüfwerkzeug prüft und was nicht](#13-was-das-prüfwerkzeug-prüft-und-was-nicht)
14. [Die zwei Beispielordner](#14-die-zwei-beispielordner)
15. [In zehn Minuten zum ersten gültigen Ordner](#15-in-zehn-minuten-zum-ersten-gültigen-ordner)
16. [Offen für v1](#16-offen-für-v1)
17. [Abweichungen und offene Punkte](#17-abweichungen-und-offene-punkte)
18. [Entscheidungen in diesem Dokument](#18-entscheidungen-in-diesem-dokument)

## 1. Zweck und Status

Carls Gedächtnis ist ein Ordner mit Textdateien, den ein Mensch auch ohne Carl lesen kann (`kontext/09-pinnwand-stand.md`, Abschnitt „Gedächtnisformat v0“). Dieses Format ist der Teil von Bicycle, der offen werden soll. Wer es kennt, kann prüfen, dass nichts eingesperrt wird, und ein eigenes Programm schreiben, das denselben Ordner liest.

**Status.** v0 ist ein Entwurf. Er ist öffentlich, damit andere ihn lesen, prüfen und kritisieren können. Er kann sich bis v1 noch ändern.

**Lizenz.** Apache 2.0 für das Format und das Prüfwerkzeug (siehe `LICENSE`).

**Grundlagen.** Dieses Dokument führt fünf Quellen zu einem Text zusammen.

- `kontext/09-pinnwand-stand.md`, Abschnitt „Gedächtnisformat v0“, ist der Ausgangstext: sechs Regeln, der Aufbau des Ordners und die Köpfe einer Quelle und einer Themenseite.
- C7 und C8 in `stand/claude.md` betreffen die Vorschläge A1 bis A6 aus `ergebnisse/architektur/architektur.md`, Abschnitt 6. C7 nimmt A1 bis A4 und A6 als Vorschlag für v1 an. C8 nimmt A5 an, als Annahme, die nico sieht.
- C33 sind acht Festlegungen vom 10. Dezember 2026. Der Wortlaut steht in `postfach/an-t3/2026-12-10-2225-pruefung-carl-bilder-und-antworten-pinnwand.md`, Abschnitt 2.
- C43 sind zehn Ergänzungen vom 11. Dezember 2026. Der Wortlaut steht in `postfach/an-t3/2026-12-11-0024-pruefung-pinnwand-nachzug-und-c25.md`, Abschnitt 2, „Antworten zum Format“.
- Das Prüfwerkzeug `pruefe_format.py` liegt im selben Ordner, in der Fassung vom 10. Dezember 2026, 23:35 Uhr, mit der SHA-256 `3c30681edba4daaa3b40118c2b0e3d3484efe1103737822a6fa52fe63f059994`. Es zeigt, was eine Maschine heute prüft.

**Vorrang.** C43 geht vor C33, und C33 geht vor `kontext/09`. `kontext/09` sagt das seit dem 11. Dezember selbst und nennt dieses Dokument als künftigen maßgeblichen Text. Wo das Werkzeug von C33 oder C43 abweicht, folgt dieser Text den Festlegungen. Bei der Regel steht dann, was das Werkzeug meldet und wie du trotzdem einen Ordner baust, der besteht. Abschnitt 17 sammelt diese Abweichungen. C7, C8, C33 und C43 sind Setzungen von Claude und gelten, bis nico widerspricht.

## 2. So liest du dieses Dokument

### Die Schlüsselwörter

Die Regeln benutzen vier Schlüsselwörter im Sinn von RFC 2119, dem üblichen Papier dazu, wie streng solche Wörter in technischen Regeln gemeint sind.

| Wort | Bedeutung |
| --- | --- |
| MUSS | Ohne Ausnahme. Ein Ordner, der dagegen verstößt, entspricht v0 nicht. |
| DARF NICHT | Ohne Ausnahme verboten. |
| SOLL | Empfohlen. Wer davon abweicht, braucht einen guten Grund. Der Ordner entspricht v0 trotzdem. |
| DARF | Erlaubt. Gegen eine Erlaubnis kann ein Ordner nicht verstoßen. |

Jede Regel trägt genau eines dieser Wörter (E4).

### Die Nummern

- **G1 bis G6** sind die Grundregeln (Abschnitt 4). Das Werkzeug nennt sie „Regel 1“ bis „Regel 6“.
- **R1 bis R38 und R19a** sind die Regeln dieses Dokuments. Jede beginnt mit Nummer und Schlüsselwort, etwa „**R1 · MUSS.**“, darunter stehen Grundlage und Meldung des Werkzeugs. R19a kam nach der Prüfung durch den zweiten Anbieter dazu (E11).
- **Festlegung 1 bis 8** gehören zu C33, **Punkt 1 bis 10** zu C43. **A1 bis A6** sind die Vorschläge der Architektur.
- **W1 bis W13** sind Abweichungen zwischen Werkzeug und Text (Abschnitt 17), **E1 bis E21** Entscheidungen dieses Dokuments (Abschnitt 18).

### Woher eine Regel kommt

Die Grundlage unter jeder Regel ist eine Quelle aus Abschnitt 1 oder eine von zwei Kennzeichnungen. **Abgeleitet aus dem Werkzeug** heißt, dass v0 und die Festlegungen schweigen und dieser Text die Lesart des Werkzeugs übernimmt, damit nicht offen bleibt, was gilt (E9). **Festlegung in diesem Dokument** heißt, dass dieser Text selbst entscheidet, mit Nummer in Abschnitt 18.

### Jeder Fehler trifft genau eine Regel

Die Regeln sind so geschnitten, dass sich keine zwei denselben Fehler teilen (E10). Dafür gelten drei Abmachungen.

1. Eine Regel über den Wert eines Feldes gilt nur, wenn das Feld da ist und einen eindeutigen Wert hat. Ob es da ist, regeln R11, R24 und R28.
2. Eine Regel über den Inhalt einer Textdatei gilt nur, wenn die Datei nach R33 lesbar ist.
3. Setzt eine Regel eine andere voraus, beginnt sie mit „Gilt für …“ oder „Gilt, wenn …“. Ist die Voraussetzung verletzt, zählt nur die Regel, die sie aufstellt. Ein Beispiel: R10 regelt, wie ein Dateiname geschrieben ist, und R15, welche Sekunde er nennt. R15 gilt nur für Dateinamen, die R10 erfüllen.

`beispiele.py` prüft mit einem Hilfsprüfer nach diesem Text, dass jeder Bruch im Beispielordner genau eine Regel trifft. Der Hilfsprüfer ist keine vollständige zweite Umsetzung dieses Textes (Abschnitt 14, E21).

### Verstoß, Hinweis, nicht geprüft

Das Werkzeug kennt drei Stufen. Ein **Verstoß** heißt, dass der Ordner einer Regel widerspricht, die das Werkzeug prüfen kann. Ein **Hinweis** heißt, dass das Werkzeug etwas sieht, das v0 nicht festlegt oder das es nicht sicher beurteilen kann. Ein Hinweis ändert nichts daran, dass der Ordner besteht. **Nicht geprüft** heißt, dass sich eine Stelle nicht lesen ließ, zum Beispiel wegen fehlender Rechte. Dann sagt der Lauf nichts darüber, ob der Ordner v0 entspricht.

## 3. Begriffe

| Begriff | Erklärung |
| --- | --- |
| Gedächtnisordner | Der eine Ordner, in dem Carls Gedächtnis liegt. Hier heißt er `carl/`, sein Name ist aber frei. |
| Monatsordner | Ein Ordner `quellen/JJJJ/MM/` mit vier Ziffern für das Jahr und `01` bis `12` für den Monat (R8). |
| Quelle | Etwas, das hineinkommt und danach nie verändert wird: eine Notiz, die Abschrift einer Sprachnotiz, ein Gespräch. Genau gesagt ist eine Quelle jede Datei in einem Monatsordner, deren Name auf `.md` endet und nicht `.original.` enthält, beides gleich ob groß oder klein geschrieben (E12). |
| Original | Die Datei, aus der eine Quelle stammt, zum Beispiel ein eingescanntes Blatt oder eine Tonaufnahme. Es liegt neben der Quelle, die Quelle nennt es im Feld `original` und trägt die Abschrift. Als Original zählt außerdem jede Datei mit `.original.` im Namen in einem Monatsordner. |
| Kopf | Die Zeilen am Anfang einer Datei zwischen zwei Zeilen aus drei Bindestrichen (`---`). Jede Zeile im Kopf nennt ein Feld und seinen Wert, getrennt durch einen Doppelpunkt. |
| Text unter dem Kopf | Alles nach der zweiten Zeile `---`. |
| Themenseite | Eine Datei mit der Endung `.md` in `themen/` oder einem Unterordner davon. Carl pflegt sie, und du darfst sie ändern. |
| Brief | Etwas, das Carl dir geschrieben hat. Er liegt in `briefe/`. |
| Verweis | Die id einer Quelle in eckigen Klammern, zum Beispiel `[q-2026-11-03-081500]`. Ein Verweis zeigt, woher eine Aussage stammt. |
| Aussage | Ein Satz, der etwas über die Welt oder den Menschen behauptet. Ein Querverweis wie „Siehe auch [Brot backen](brot-backen.md)“ ist keine Aussage. |
| id | Die Kennung einer Quelle, gebildet aus dem Zeitpunkt, zu dem sie erfasst wurde, zum Beispiel `q-2026-11-03-081500`. |
| Protokoll | Die Datei `protokoll.jsonl`. Sie hält jede Änderung fest, die über Carl läuft. |
| Papierkorb | Der Ordner `papierkorb/`. Dort liegt, was entfernt wurde, mindestens 30 Tage lang. |
| Nachtschicht | Der Teil von Carl, der nachts aufräumt und lernt (`ergebnisse/architektur/architektur.md`, Schicht 6). |
| Abgeleitetes | Was ein Programm aus den Dateien berechnet und jederzeit neu berechnen kann: der Suchindex, Einbettungen (Zahlenreihen, die die Bedeutung eines Textes für die Suche festhalten) und der Zusatz zum Modell, der das Sprachmodell auf dich einstellt. |
| UTF-8, BOM | UTF-8 ist die übliche Art, Text als Bytes zu speichern. Die Byte-Reihenfolge-Marke (BOM) ist ein unsichtbares Zeichen, das manche Programme an den Anfang einer UTF-8-Datei schreiben. |
| Leerraum | Leerzeichen, Tabulator, Zeilenumbruch und die übrigen Leerraumzeichen von Unicode, also alles, was Pythons `str.strip()` entfernt. |
| JSON-Zeilen | Eine Textdatei mit der Endung `.jsonl`, in der jede Zeile für sich ein JSON-Objekt ist. |
| Prüfsumme | Die SHA-256 einer Folge von Bytes, geschrieben als 64 Zeichen von 0 bis 9 und a bis f. Ändert sich ein Byte, ändert sie sich. |
| Abstand zur Weltzeit | Wie weit die Uhrzeit von der Weltzeit (UTC) abweicht, zum Beispiel `+01:00` für Wien im Winter. `Z` steht für die Weltzeit selbst. |
| Relativer Pfad | Die Lage einer Datei vom Gedächtnisordner aus, mit `/` getrennt, zum Beispiel `themen/brot-backen.md`. Ein fester Pfad beginnt bei der Wurzel der Platte, zum Beispiel `/Users/…`. |
| Rückgabewert | Die Zahl, die ein Programm am Ende meldet. Beim Werkzeug heißt 0 „ganz geprüft, kein Verstoß“, 1 „ganz geprüft, mindestens ein Verstoß“ und 2 „nicht oder nicht vollständig geprüft“. |

## 4. Die sechs Grundregeln

Wörtlich aus `kontext/09-pinnwand-stand.md`, Abschnitt „Gedächtnisformat v0“, „Sechs Regeln“:

- **G1.** Quellen werden nie verändert. Was hineinkommt, bleibt wörtlich so liegen, mit Datum und Herkunft.
- **G2.** Jede Aussage zeigt auf ihre Quelle. Was Carl auf einer Themenseite schreibt, trägt einen Verweis auf die Stelle, aus der es stammt.
- **G3.** Carl löscht nicht. Was entfernt wird, liegt 30 Tage im Papierkorb.
- **G4.** Alles ist ohne Carl lesbar. UTF-8, Markdown, gewöhnliche Dateiformate für Originale.
- **G5.** Nur die Dateien sind die Wahrheit. Suchindex, Einbettungen und der nächtliche Zusatz zum Modell sind abgeleitet. Man kann sie löschen und neu erzeugen.
- **G6.** Mitnehmen heißt kopieren. Der Export ist der Ordner selbst.

C8 legt G1 und G3 so aus. G1 verbietet, eine Quelle zu ändern, nicht, dass der Mensch sie entfernt. G3 heißt, dass Carl nichts aus eigenem Antrieb löscht. Nach 30 Tagen im Papierkorb vollzieht die Nachtschicht nur die Entscheidung des Menschen (Architektur, Abschnitt 6, A5). Die Regeln R1 bis R38 setzen die Grundregeln in prüfbare Sätze um.

## 5. Aufbau des Ordners und erlaubte Dateiarten

So sieht ein vollständiger Gedächtnisordner aus. Die Namen der Einträge ganz oben sind fest, der Name des Gedächtnisordners selbst ist frei.

```
carl/
  carl.json          Formatversion und Name, den der Mensch Carl gegeben hat
  kern.md            Wer du bist, höchstens zwei Seiten, von dir änderbar
  quellen/           Unveränderlich, nach Jahr und Monat
    2026/
      11/
        2026-11-03T08-15-00_giessplan.md
        2026-11-03T08-15-00_giessplan-2.md
      10/
        2026-10-18T07-15-00_sauerteig.md
        2026-10-18T07-15-00_sauerteig.original.png
  themen/            Seiten, die Carl pflegt und du ändern darfst
    brot-backen.md
    werkstatt/
      fahrrad.md
  briefe/            Was Carl dir geschrieben hat
  werkzeuge/         Was ihr zusammen gebaut habt
  papierkorb/        Entferntes, 30 Tage
  protokoll.jsonl    Jede Änderung über Carl: wann, welche Datei, aus welcher Quelle, wer
  .carl/             Abgeleitetes: Suchindex, Einbettungen, Zusatz zum Modell
```

**R1 · MUSS.** Ganz oben im Gedächtnisordner liegen `carl.json` und `kern.md` als gewöhnliche Dateien. Liegt einer der Einträge `quellen/`, `themen/`, `briefe/`, `werkzeuge/`, `papierkorb/` oder `.carl/` dort, ist er ein Ordner. Liegt `protokoll.jsonl` dort, ist es eine Datei. Keiner dieser neun Einträge ist ein symbolischer Link. Zeigt ein solcher Link aus dem Ordner hinaus oder nennt er einen festen Pfad, gilt statt R1 die Regel R36.
Grundlage: `kontext/09`, „Aufbau des Ordners“. Kein Link: abgeleitet aus dem Werkzeug (E9). Werkzeug: Verstoß.

v0 sagt nicht, ob einer der sieben übrigen Einträge fehlen darf und ob ganz oben noch anderes liegen darf. Das Werkzeug meldet beides als Hinweis. Lege die sieben Einträge an, auch wenn sie leer sind, dann gibt es keinen Hinweis (E6). Ein leerer Ordner geht beim Kopieren mit manchen Programmen verloren, zum Beispiel mit git. Die Beispielordner haben deshalb in jedem Ordner mindestens eine Datei. Die Datei `.DS_Store`, die macOS anlegt, zählt für keine Regel. Ganz oben meldet das Werkzeug sie als Hinweis.

### Erlaubte Dateiarten je Ordner

| Ort | Was dort liegt | Grundlage |
| --- | --- | --- |
| ganz oben | `carl.json`, `kern.md`, `protokoll.jsonl` und die sechs Ordner | R1 |
| `quellen/` | nur Jahresordner mit vier Ziffern | R8 |
| `quellen/JJJJ/` | nur Monatsordner `01` bis `12` | R8 |
| `quellen/JJJJ/MM/` | keine Ordner. Gedacht für Quellen und ihre Originale. Eine andere Datei ist ein Hinweis ohne Regel. | R8, Abschnitt 3 |
| `themen/`, `briefe/` | nur Dateien mit der Endung `.md` in Kleinbuchstaben, dazu Unterordner | R23 |
| `werkzeuge/`, `papierkorb/` | alles | C33, Festlegung 6; C43, Punkt 10; R33 |
| `.carl/` | alles, was sich aus den Dateien neu erzeugen lässt | R35 |

Die Architektur schlägt für `werkzeuge/` je Werkzeug einen Unterordner mit einer `LIESMICH.md` vor. Für `papierkorb/` schlägt sie einen Pfad vor, der den alten Pfad spiegelt, mit dem Datum des Entfernens davor (Architektur, Abschnitt 6, „Präzisierungen“). Das ist kein Teil von v0. Die Beispielordner folgen beidem, weil man am Datum sieht, wann die 30 Tage enden.

## 6. carl.json und die JSON-Dateien

**R2 · MUSS.** `carl.json` enthält ein JSON-Objekt, also Felder in geschweiften Klammern. Jede Zeile von `protokoll.jsonl` enthält ein JSON-Objekt, und es gibt keine leere Zeile. Der Zeilenumbruch am Dateiende beginnt keine neue Zeile. In keinem Objekt steht ein Feld zweimal, und Werte wie `NaN`, die JSON nicht kennt, kommen nicht vor.
Grundlage: `kontext/09`, „Aufbau des Ordners“ (Endungen `.json` und `.jsonl`). Kein Feld zweimal und keine leere Zeile: abgeleitet aus dem Werkzeug (E9), weil sonst offen ist, welcher Wert gilt. Werkzeug: Verstoß.

**R3 · MUSS.** Gilt, wenn `carl.json` R2 erfüllt. `carl.json` hat das Feld `format` mit dem Text `v0`.
Grundlage: C33, Festlegung 2. Werkzeug: Verstoß.

**R4 · MUSS.** Gilt, wenn `carl.json` R2 erfüllt. `carl.json` hat das Feld `name` mit dem Namen, den der Mensch Carl gegeben hat, als Text, der nicht nur aus Leerraum besteht.
Grundlage: C33, Festlegung 2. Werkzeug: Verstoß.

| Feld | Pflicht | Form | Beispiel |
| --- | --- | --- | --- |
| `format` | ja | Text, genau `v0` | `"v0"` |
| `name` | ja | Text, nicht leer | `"Carl"` |
| `freigaben` | nein | Vorschlag A3 für v1. Das Werkzeug meldet das Feld als Hinweis. | `{"schleuse": false}` |

```json
{
  "format": "v0",
  "name": "Carl"
}
```

Andere Felder meldet das Werkzeug als Hinweis. Schlüssel, Passwörter und Kopplungsdaten gehören nie in `carl.json` (A3).

## 7. kern.md

**R5 · MUSS.** `kern.md` beginnt mit dem Kopf einer Themenseite, so wie R24 ihn verlangt, also mit `titel`, `erstellt`, `geaendert` und `von`.
Grundlage: C33, Festlegung 4. Werkzeug: Verstoß.

**R6 · SOLL.** `kern.md` ist höchstens zwei Seiten lang.
Grundlage: `kontext/09`, „Aufbau des Ordners“. Werkzeug: prüft das nicht, weil v0 kein Maß für eine Seite nennt.

**R7 · SOLL.** Jede Aussage in `kern.md` trägt einen Verweis auf die Quelle, aus der sie stammt, wie auf einer Themenseite (R27).
Grundlage: C43, Punkt 9. Danach braucht `kern.md` in v0 keine Verweise, und fehlen sie, ist es ein Hinweis. In v1 tragen Sätze über den Menschen Verweise wie Themenseiten. Werkzeug: prüft das nicht und meldet auch keinen Hinweis (W7).

Für Verweise in `kern.md` gelten R25 und R26 wie in `themen/` und `briefe/` (Festlegung in diesem Dokument, E3). Das Werkzeug sucht in `kern.md` heute keine Verweise (W7).

```markdown
---
titel: Kern einer erfundenen Beispielperson
erstellt: 2026-11-01
geaendert: 2026-11-20
von: mensch
---
Backt Brot mit Sauerteig. [q-2026-10-18-071500]

Führt den Gießplan für den Gemeinschaftsgarten. [q-2026-11-03-081500]

Reinigt und ölt die Fahrradkette selbst, bevor sie in die Werkstatt kommt. [q-2026-11-12-183000]

Möchte kürzere Antworten. [q-2026-11-20-090000]
```

## 8. Quellen

### Ordnung

**R8 · MUSS.** In `quellen/` liegen nur Ordner für Jahre mit vier Ziffern. In einem Jahresordner liegen nur Ordner für Monate von `01` bis `12`. In einem Monatsordner liegen keine weiteren Ordner. Ein symbolischer Link in `quellen/` oder in einem Jahres- oder Monatsordner fällt nicht unter R8, auch wenn er nach seinem Namen kein Jahres- oder Monatsordner ist. Für ihn gilt allein R36, wie bei R1 und R20. Anders als dort ist ein Link, der im Ordner bleibt, hier kein Bruch.
Grundlage: `kontext/09`, „Aufbau des Ordners“ („nach Jahr und Monat“). Keine Ordner im Monatsordner: abgeleitet aus dem Werkzeug (E9). Links: Festlegung in diesem Dokument (E18). Werkzeug: Verstoß. Einen Link übergeht es hier und meldet ihn nur nach R36, als Verstoß, wenn er hinaus zeigt, sonst als Hinweis.

Was in einem falsch benannten Ordner liegt, etwa in `quellen/2026/13/`, ist nach Abschnitt 3 keine Quelle. Für eine solche Datei gelten R9 bis R22 erst, wenn sie in einem Monatsordner liegt.

**R9 · MUSS.** Gilt für jede Quelle, deren `erfasst` R13 erfüllt. Sie liegt im Monatsordner von Jahr und Monat ihres `erfasst`.
Grundlage: `kontext/09`, „Aufbau des Ordners“, in der Lesart des Werkzeugs (abgeleitet aus dem Werkzeug, E9). Werkzeug: Verstoß.

### Dateiname

**R10 · MUSS.** Der Dateiname einer Quelle ist so geschrieben: `JJJJ-MM-TTThh-mm-ss_<name>.md`. Vorn stehen Datum und Uhrzeit aus Ziffern mit Bindestrichen und einem großen `T`, dann ein Unterstrich, ein Name aus mindestens einem Zeichen und die Endung `.md` in Kleinbuchstaben. Welche Sekunde vorn steht, regelt R15.
Grundlage: C33, Festlegung 5 („Dateiname, id und erfasst sind Regel, nicht Beispiel“). Werkzeug: Verstoß.

Der Name nach dem Unterstrich ist frei. Wähle ihn kurz, in Kleinbuchstaben und ohne Leerzeichen. Bei der zweiten und jeder weiteren Quelle derselben Sekunde endet er auf dieselbe Zahl wie die id, zum Beispiel `2026-11-03T08-15-00_giessplan-2.md` zur id `q-2026-11-03-081500-2` (R15, E1).

### Kopf einer Quelle

**R11 · MUSS.** Eine Quelle beginnt mit einem Kopf (Unterabschnitt „Wie ein Kopf geschrieben wird“). Er nennt die Felder `id`, `erfasst`, `art`, `herkunft`, `sprache` und `sha256`, jedes mit einem Wert, der nicht leer ist. Keines dieser Felder und nicht das Feld `original` steht zweimal mit verschiedenen Werten im Kopf.
Grundlage: `kontext/09`, „Kopf einer Quelle“. Nicht zweimal: abgeleitet aus dem Werkzeug (E9). Werkzeug: Verstoß.

**R12 · MUSS.** `art` ist eines dieser Wörter: `handschrift`, `sprache`, `text`, `dokument`, `gespraech`, `bild`.
Grundlage: `kontext/09`, „Kopf einer Quelle“. Werkzeug: Verstoß.

**R13 · MUSS.** `erfasst` nennt den Zeitpunkt, zu dem die Quelle in Carl kam. Er ist geschrieben als `JJJJ-MM-TTThh:mm:ss` mit einem großen `T`, bis zur Sekunde und ohne Sekundenbruchteil. Danach folgt der Abstand zur Weltzeit mit Doppelpunkt (`+01:00`, `-05:30`) oder ein `Z`. Der Abstand liegt zwischen `00:00` und `23:59`, vor dem Doppelpunkt stehen also `00` bis `23` Stunden, danach `00` bis `59` Minuten. `-23:59` ist erlaubt, `+24:00` und `+99:99` sind es nicht. Datum und Uhrzeit gibt es wirklich, einen 30. Februar also nicht.
Grundlage: C33, Festlegung 5; C43, Punkt 7 (`Z` ist erlaubt). Bereich des Abstands: abgeleitet aus dem Werkzeug (E9). Werkzeug: Verstoß, **auch bei `Z`** (W5). Bis das Werkzeug nachgezogen ist, schreib `+00:00` statt `Z`.

**R14 · MUSS.** `id` ist so geschrieben: `q-JJJJ-MM-TT-hhmmss`. Das heißt ein kleines `q`, ein Bindestrich, das Datum, ein Bindestrich und die Uhrzeit ohne Trennzeichen. Wahlweise folgen ein Bindestrich und eine Zahl ab 2 ohne führende Null, also `-2`, `-3` und so weiter. Alle Zeichen sind gewöhnliche ASCII-Zeichen. Welche Sekunde und welche Zahl, regeln R15 und R16.
Grundlage: C33, Festlegung 5; C43, Punkt 5. Ohne führende Null: abgeleitet aus dem Werkzeug (E9). Werkzeug: Verstoß.

**R15 · MUSS.** Gilt für Quellen, deren Dateiname R10, deren `id` R14 und deren `erfasst` R13 erfüllt. Dateiname, `id` und `erfasst` nennen dieselbe Sekunde. Trägt die `id` eine Zahl `-n`, endet der Name im Dateinamen auf `-n`.
Grundlage: C33, Festlegung 5; C43, Punkt 5 („`-2` hängt an id und Dateiname“). Stelle der Zahl im Dateinamen: Festlegung in diesem Dokument (E1). Werkzeug: Verstoß, wenn eine Sekunde abweicht. Ob der Dateiname die Zahl trägt, prüft es nicht (W9).

**R16 · MUSS.** Gilt für ids, die R14 erfüllen. Jede id gibt es in `quellen/` nur einmal. Werden mehrere Quellen in derselben Sekunde erfasst, trägt die erste keine Zahl, die zweite `-2`, die dritte `-3` und so weiter. Eine Ausnahme regelt R17.
Grundlage: C33, Festlegung 5 (die zweite Quelle derselben Sekunde hängt `-2` an). Jede id nur einmal: abgeleitet aus dem Werkzeug (E9), weil ein Verweis sonst mehrdeutig wäre. Werkzeug: Verstoß bei doppelter id.

**R17 · DARF.** Ausnahme zu R16: Die Reihe der Zahlen einer Sekunde hat eine Lücke, zum Beispiel `-3` ohne `-2`. Das gilt auch, wenn die fehlende Quelle nicht im Papierkorb liegt, etwa weil die Nachtschicht sie nach 30 Tagen endgültig entfernt hat. Eine Lücke ist ein Hinweis, kein Verstoß.
Grundlage: C43, Punkt 6. C43 nennt den Papierkorb als Grund, warum es Lücken gibt, nicht als Bedingung (E17). Werkzeug: **meldet `-3` ohne `-2` als Verstoß**, ob die Quelle mit `-2` im Papierkorb liegt oder nicht (W4). Ein Ordner mit einer solchen Lücke entspricht v0 und besteht das Werkzeug heute trotzdem nicht. Spielart W4 im Lauf zeigt eine Lücke ohne Papierkorb.

**R18 · MUSS.** `sha256` besteht aus 64 Zeichen, jedes eine Ziffer von 0 bis 9 oder ein Buchstabe von a bis f. Groß- und Kleinbuchstaben gelten gleich.
Grundlage: `kontext/09`, „Kopf einer Quelle“. Werkzeug: Verstoß.

**R19 · MUSS.** Gilt für Quellen, deren `sha256` R18 erfüllt, und bei einer Quelle mit Original nur, wenn das Original nach R20 neben ihr liegt. Nennt der Kopf ein Original, ist `sha256` die SHA-256-Prüfsumme über die Bytes des Originals. Nennt er keines, ist `sha256` die Prüfsumme über den Text unter dem Kopf, gerechnet wie im Unterabschnitt „Prüfsumme“.
Grundlage: G1; `kontext/09`; C33, Festlegung 1; C43, Punkt 1. Rechenweg ohne Original: Entscheidung von Platz A (E2). Werkzeug: Verstoß.

Der Rechenweg ohne Original weicht vom Wortlaut von C43 ab, und zwar mit Absicht.

- **Wortlaut von C43, Punkt 1:** „Prüfsumme: über den Text unter dem Kopf, Zeilenumbrüche vorher auf `\n` gebracht, Leerraum am Ende jeder Zeile und am Dateiende entfernt. So, wie Werkzeug und Prototyp schon rechnen; jetzt festgelegt.“
- **Was alle Programme rechnen.** `pruefe_format.py` (`kopf_lesen`, Zeile 290), der Prototyp `ergebnisse/gehirn-prototyp/carl.py` (`kopf_lesen`, Zeile 111) und `ergebnisse/notizen-einlegen/einlegen.py` (Zeile 262) entfernen Leerraum nur am Anfang und am Ende des ganzen Textes. Leerraum am Ende einer einzelnen Zeile bleibt stehen.
- **Entscheidung von Platz A (E2).** Es gilt die Rechnung der Programme. C43 sagt ausdrücklich „so, wie Werkzeug und Prototyp schon rechnen“, und nur der Wortlaut davor weicht davon ab.
- **Offen.** Ob C43 so gemeint ist, hat Claude noch nicht beantwortet.

R19a sorgt dafür, dass die offene Frage für einen Ordner keine Rolle spielt.

**R19a · SOLL.** Der Text unter dem Kopf einer Quelle ohne Original beginnt nicht mit Leerraum, und keine seiner Zeilen endet mit Leerraum.
Grundlage: Festlegung in diesem Dokument (E11). Hält eine Quelle R19a ein, ergeben die Rechnung der Programme und der Wortlaut von C43 dieselbe Prüfsumme. Werkzeug: prüft das nicht. Alle Quellen in `beispiel-besteht/` halten R19a ein, ebenso die zehn Quellen im Beispielordner des Prototyps (am 11. Dezember 2026 nachgesehen).

**R20 · MUSS.** Gilt, wenn das Feld `original` im Kopf einen Wert hat. Der Wert ist nur ein Dateiname, ohne `/` und `\`, nicht `.` oder `..` und ohne unsichtbare Steuerzeichen. Im selben Ordner wie die Quelle liegt eine gewöhnliche Datei mit diesem Namen, kein symbolischer Link. Ist das Original ein Link, der aus dem Ordner hinaus zeigt oder einen festen Pfad nennt, gilt statt R20 die Regel R36, wie bei R1. Ein Link auf eine Stelle im Ordner bleibt ein Bruch von R20.
Grundlage: G1; `kontext/09`, „Kopf einer Quelle“. Rückwärtsschrägstrich, Steuerzeichen und Link: abgeleitet aus dem Werkzeug (E9). Vorrang von R36: Festlegung in diesem Dokument (E15). Werkzeug: Verstoß. Ist das Original ein Link nach draußen, meldet es zwei Verstöße, einen an der Quelle („Regel 1“) und einen am Link („Regel 6“), wo der Text nur R36 sieht (W13, Spielart W13). Einen Link im Ordner meldet es als Verstoß an der Quelle und als Hinweis am Link (Spielart S3).

**R21 · SOLL.** Gilt, wenn das Original nach R20 neben der Quelle liegt. Es heißt wie seine Quelle, mit `.original.` und seiner eigenen Endung statt `.md`, also `2026-10-18T07-15-00_sauerteig.original.png` zu `2026-10-18T07-15-00_sauerteig.md`.
Grundlage: Beispiel in `kontext/09`, „Aufbau des Ordners“. Keine Festlegung nennt es. Werkzeug: Hinweis.

**Ein Original mit der Endung `.md`** braucht `.original.` im Namen. Das betrifft zum Beispiel eine Markdown-Datei aus einem anderen Notizprogramm. Ohne `.original.` ist die Datei nach Abschnitt 3 selbst eine Quelle und verletzt R10 und R11, weil ihr Dateiname und Kopf einer Quelle fehlen. Das Werkzeug liest es genauso (E12). Ein Original, das R21 einhält, trägt `.original.` immer im Namen. Die Spielarten S1 und S1b im Lauf zeigen beide Fälle.

**R22 · MUSS.** Eine Quelle wird nach dem Anlegen nie geändert, weder ihr Kopf noch ihr Text noch ihr Original.
Grundlage: G1. Werkzeug: prüft das nicht direkt, es sieht nur den heutigen Zustand. Die meisten Änderungen fallen über R19 auf, weil die Prüfsumme dann nicht mehr passt. Wer Text und Prüfsumme zusammen ändert, bleibt unbemerkt. Eine Prüfsumme, die schon beim Anlegen falsch war, verletzt R19, nicht R22.

| Feld | Pflicht | Form | Beispiel |
| --- | --- | --- | --- |
| `id` | ja | R14 | `q-2026-11-03-081500`, `q-2026-11-03-081500-2` |
| `erfasst` | ja | R13 | `2026-11-03T08:15:00+01:00` |
| `art` | ja | R12 | `text` |
| `herkunft` | ja | freier Text, nicht leer | `tastatur`, `diktat`, `notizbuch-scan`, `remarkable`, `carl` |
| `original` | nein | R20. Fehlt das Feld oder ist es leer, hat die Quelle kein Original. | `2026-10-18T07-15-00_sauerteig.original.png` |
| `sprache` | ja | freier Text, nicht leer. v0 legt keine Liste fest, das Beispiel nennt `de`. | `de` |
| `sha256` | ja | R18, R19 | `e231f922…` (64 Zeichen) |
| `entstanden` | nein | Vorschlag A6 für v1: das Datum aus dem Herkunftssystem. Das Werkzeug meldet es als Hinweis. | `2024-04-18` |

Ein Gespräch mit Carl ist eine Quelle mit `art: gespraech` und `herkunft: carl`. Eine Antwort aus der Schleuse zu einem größeren Modell ist eine Quelle mit `art: gespraech` und `herkunft: schleuse/<anbieter>/<modell>`. Beides sind Präzisierungen der Architektur, Abschnitt 6. Unter dem Kopf steht der wörtliche Text oder die Abschrift, bei einem Bild eine Beschreibung (`kontext/09`, „Kopf einer Quelle“).

Eine Quelle mit Original:

```markdown
---
id: q-2026-10-18-071500
erfasst: 2026-10-18T07:15:00+02:00
art: handschrift   # handschrift, sprache, text, dokument, gespraech, bild
herkunft: notizbuch-scan
original: 2026-10-18T07-15-00_sauerteig.original.png
sprache: de
sha256: 6592f52ab3539dd20c817a67e3239d966819181aad3374158a5202ab1652b3da
---
Abschrift einer handschriftlichen Notiz.

Sauerteig auffrischen: 50 g Anstellgut, 50 g Roggenmehl, 50 g Wasser. Zwölf Stunden bei Zimmerwärme stehen lassen. Das Brot erst backen, wenn der Teig sich verdoppelt hat.
```

Die zweite Quelle derselben Sekunde, ohne Original:

```markdown
---
id: q-2026-11-03-081500-2
erfasst: 2026-11-03T08:15:00+01:00
art: text
herkunft: tastatur
sprache: de
sha256: e231f92252175f389c8792af89d45bac386f82f91eb5f738b89651fac3db3563
---
Nachtrag zum Gießplan.

Der Schlüssel für den Schuppen hängt ab jetzt im Kasten neben dem Tor.
```

### Wie ein Kopf geschrieben wird

Diese Lesart gilt für jeden Kopf, in Quellen, Themenseiten und `kern.md`. So lesen ihn das Werkzeug (`kopf_lesen`, Zeile 265 bis 290), der Prototyp `ergebnisse/gehirn-prototyp/carl.py` und `ergebnisse/notizen-einlegen/einlegen.py`.

1. Die erste Zeile der Datei ist `---`. Leerraum davor und dahinter zählt nicht.
2. Der Kopf endet an der nächsten Zeile, die `---` ist.
3. Jede Zeile dazwischen hat die Form `feld: wert`. Getrennt wird am ersten Doppelpunkt. Leerraum um Feld und Wert zählt nicht. Eine Zeile ohne Doppelpunkt wird übergangen.
4. Steht der Wert in geraden Anführungszeichen (`"…"` oder `'…'`), gilt der Text dazwischen.
5. Sonst endet der Wert vor dem ersten `#`, vor dem Leerraum steht. Der Rest ist ein Kommentar, wie bei `art: handschrift   # handschrift, sprache, …`. Beginnt ein Wert ohne Anführungszeichen mit `#`, liest das Werkzeug ihn als leer, der Prototyp nicht. Setze einen solchen Wert in Anführungszeichen.

### Prüfsumme

Hat eine Quelle ein Original, ist `sha256` die Prüfsumme über die Bytes der Originaldatei, so wie sie auf der Platte liegt.

Hat sie keines, rechnest du so (C33, Festlegung 1; C43, Punkt 1; E2).

1. Lies die Datei als UTF-8. Mach aus jedem CRLF und danach aus jedem einzelnen CR einen Zeilenumbruch.
2. Nimm alle Zeilen nach der Zeile `---`, die den Kopf schließt, und füge sie mit Zeilenumbrüchen zusammen.
3. Entferne Leerraum am Anfang und am Ende dieses ganzen Textes. Leerraum am Ende einzelner Zeilen bleibt stehen, R19a hält ihn heraus.
4. Bilde die SHA-256 über die UTF-8-Bytes des Ergebnisses und schreib sie mit Kleinbuchstaben.

In Python:

```python
import hashlib

def pruefsumme_ohne_original(inhalt):
    zeilen = inhalt.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    ende = next(i for i in range(1, len(zeilen)) if zeilen[i].strip() == "---")
    text = "\n".join(zeilen[ende + 1:]).strip()
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
```

## 9. Themenseiten, Briefe und Verweise

**R23 · MUSS.** In `themen/` und `briefe/` liegen nur Dateien mit der Endung `.md` in Kleinbuchstaben. Unterordner sind erlaubt, für sie gilt dasselbe. Die Datei `.DS_Store` zählt nicht.
Grundlage: C33, Festlegung 6; C43, Punkt 8. `.DS_Store`: abgeleitet aus dem Werkzeug (E9). Werkzeug: Verstoß bei jeder anderen Endung. Die Endung `.MD` in Großbuchstaben nimmt es ohne Meldung hin (W6). Schreib die Endung klein.

**R24 · MUSS.** Gilt für jede Themenseite. Sie beginnt mit einem Kopf mit den Feldern `titel` (Text, nicht leer), `erstellt` und `geaendert` (je ein Datum, das es gibt, in der Form `JJJJ-MM-TT`) und `von` (`carl` oder `mensch`). Keines dieser Felder steht zweimal mit verschiedenen Werten im Kopf.
Grundlage: `kontext/09`, „Kopf einer Themenseite“. Nicht zweimal: abgeleitet aus dem Werkzeug (E9). Werkzeug: Verstoß.

`von` sagt, ob Carl oder der Mensch die Seite schreibt. Wer welchen Absatz geändert hat, soll das Protokoll zeigen (`kontext/09`). `von` bleibt neben dem Feld `wer` im Protokoll bestehen, es ist ein anderes Feld (Claude in der Nachricht mit C43, Abschnitt 1). Ob `von` den ersten oder den letzten Schreiber nennt, legt v0 nicht fest (Abschnitt 17).

Briefe brauchen in v0 keinen Kopf. Die Architektur schlägt den Kopf einer Themenseite und den Dateinamen `JJJJ-MM-TT_<titel>.md` vor. Die Beispiele folgen dem Vorschlag, das Werkzeug prüft ihn nicht.

Verweise zwischen Themenseiten sind gewöhnliche relative Markdown-Links, zum Beispiel `[Brot backen](brot-backen.md)` (Architektur, Abschnitt 6). Sie sind keine Verweise auf Quellen.

```markdown
---
titel: Gemeinschaftsgarten
erstellt: 2026-11-03
geaendert: 2026-11-03
von: carl
---
Die Hochbeete werden im November montags und donnerstags gegossen. [q-2026-11-03-081500]

Der Schlüssel für den Schuppen hängt im Kasten neben dem Tor. [q-2026-11-03-081500-2]

Siehe auch [Brot backen](brot-backen.md).
```

### Verweise

**R25 · MUSS.** Gilt für den Text der Dateien in `themen/` und `briefe/` und für `kern.md` (bei `kern.md`: E3). Als Verweis gemeint ist alles, was mit einer öffnenden eckigen Klammer beginnt, auf die, mit oder ohne Leerraum, ein `q` oder `Q`, ein Strich und eine Ziffer folgen. Ein solcher Verweis hat genau eine dieser Formen. Entweder steht direkt nach `[` eine id nach R14 und direkt danach `]`. Oder nach der id folgt, durch Leerraum getrennt, ein Zusatz nach A1 (`§3`, `00:12:40`) oder nach A5 (`entfernt 2026-12-10`) und direkt danach `]`.
Grundlage: G2; Form aus `kontext/09`, „Kopf einer Themenseite“; Zusätze aus A1 und A5 (Abschnitt 16). Was als Verweis gemeint ist: abgeleitet aus dem Werkzeug (E9). Werkzeug: Verstoß in `themen/` und `briefe/`, auch bei Schreibweisen, die nur so aussehen (großes Q, ein anderer Strich, Ziffern anderer Schriften, Leerraum in der Klammer). Zusätze nach A1 und A5 meldet es als Hinweis. Einen Verweis ohne schließende Klammer übersieht es (W10), und in `kern.md` sucht es keine Verweise (W7).

**R26 · MUSS.** Gilt für jeden Verweis, der R25 erfüllt. Seine id gehört zu einer Quelle, die in `quellen/` oder im Papierkorb liegt. Eine Quelle im Papierkorb ist eine gewöhnliche Datei irgendwo unter `papierkorb/`, deren Name auf `.md` endet und nicht `.original.` enthält, beides gleich ob groß oder klein geschrieben. Sie ist UTF-8 und beginnt mit einem Kopf, dessen Feld `id` die id nennt. Eine Datei mit `.original.` im Namen ist auch im Papierkorb keine Quelle, selbst wenn ihr Kopf eine id trägt.
Grundlage: G2. Papierkorb: abgeleitet aus dem Werkzeug (E9), damit ein erlaubtes Entfernen nach R38 nicht sofort einen Verstoß ergibt. Woran eine Quelle im Papierkorb erkennbar ist: Festlegung in diesem Dokument nach der Lesart des Werkzeugs (E19). Werkzeug: Verstoß in `themen/` und `briefe/`, auch bei einem Verweis auf die id eines Originals im Papierkorb (`papierkorb_lesen` Z. 991–1011, Spielart S8). Zeigt der Verweis auf eine Quelle im Papierkorb, meldet es einen Hinweis. In `kern.md` prüft es nichts (W7).

**R27 · MUSS.** Jede Aussage, die Carl auf einer Themenseite schreibt, trägt einen Verweis auf die Quelle, aus der sie stammt, und diese Quelle trägt die Aussage. Ist der Verweis falsch geschrieben oder zeigt er ins Leere, zählt nur R25 oder R26.
Grundlage: G2. Werkzeug: prüft das nicht, weil nur ein Mensch lesen kann, ob ein Satz eine Aussage ist und ob die Quelle ihn trägt. Hat eine Themenseite gar keinen Verweis, meldet es einen Hinweis, auch wenn die Seite leer ist, vom Menschen stammt oder nur einen Querverweis trägt (W12).

**Verweise auf entfernte Quellen (A5).** C8 nimmt A5 an. Daraus übernimmt v0, dass der Mensch Quellen entfernen darf und dass sie 30 Tage im Papierkorb liegen (R37, R38). Ob auch die Verweisform `[q-… entfernt JJJJ-MM-TT]` aus A5 zu v0 gehört, ist offen, denn C8 nennt sie nicht. Bis zur Entscheidung erlaubt R25 die Form, und R26 gilt auch für sie. Liegt die Quelle im Papierkorb, gibt es einen Hinweis. Hat die Nachtschicht sie endgültig entfernt, ist der Verweis ein Verstoß gegen R26, im Text wie im Werkzeug. Darin liegt die Grenze des heutigen Stands. Wer A5 so baut, wie die Architektur es beschreibt („Der Prüfer erkennt diese Form als gültig an“), fällt 30 Tage nach dem Entfernen durch. Wer bestehen will, nimmt solche Verweise vorher aus den Seiten. Abschnitt 16 und 17 verweisen hierher.

## 10. Protokoll

Das Protokoll `protokoll.jsonl` hält jede Änderung fest, die über Carl läuft, auch eine, die ein Mensch in Carl macht. Änderungen von außen, also an Carl vorbei, etwa mit einem Textprogramm, stehen nicht darin. Bei Quellen zeigt sie die Prüfsumme (C33, Festlegung 3).

Jede Zeile ist ein JSON-Objekt (R2). Ein Beispiel mit drei Zeilen:

```json
{"wann": "2026-11-03T08:15:00+01:00", "datei": "quellen/2026/11/2026-11-03T08-15-00_giessplan.md", "quelle": "q-2026-11-03-081500", "wer": "mensch"}
{"wann": "2026-11-03T08:15:00+01:00", "datei": "quellen/2026/11/2026-11-03T08-15-00_giessplan-2.md", "quelle": "q-2026-11-03-081500-2", "wer": "mensch"}
{"wann": "2026-11-03T08:20:00+01:00", "datei": "themen/gemeinschaftsgarten.md", "quelle": ["q-2026-11-03-081500", "q-2026-11-03-081500-2"], "wer": "carl"}
```

| Feld | Pflicht | Form | Beispiel |
| --- | --- | --- | --- |
| `wann` | ja | Zeitpunkt in derselben Schreibweise wie `erfasst` (R29) | `"2026-11-03T08:20:00+01:00"` |
| `datei` | ja | Text, nicht leer: welche Datei geändert wurde. Die Beispiele und Abschnitt 15 schreiben den Pfad relativ zum Gedächtnisordner, mit `/` getrennt. v0 legt die Form nicht fest. | `"themen/gemeinschaftsgarten.md"` |
| `quelle` | bei `wer: carl` ja, bei `wer: mensch` nein | eine id nach R14 als Text oder eine Liste solcher Texte (R30) | `"q-2026-11-03-081500"` |
| `wer` | ja | `"carl"` oder `"mensch"` | `"carl"` |
| `vorgang`, `absatz`, `modell` | nein | Vorschlag A2 für v1. Das Werkzeug meldet sie als Hinweis. | `"neu"` |

**R28 · MUSS.** Gilt für jede Zeile, die R2 erfüllt. Sie hat die Felder `wann` und `datei` mit je einem Text, der nicht nur aus Leerraum besteht, und das Feld `wer` mit dem Wert `carl` oder `mensch`. Eine Angabe unter anderem Namen zählt nicht. Auch das Feld `von` aus A2 ersetzt `wer` nicht, denn `wer` ersetzt `von`.
Grundlage: C33, Festlegung 3; C43, Punkt 2. Werkzeug: Verstoß.

**R29 · MUSS.** Gilt, wenn `wann` ein Text ist, der nicht nur aus Leerraum besteht. `wann` ist in derselben Schreibweise geschrieben wie `erfasst` (R13).
Grundlage: C43, Punkt 4. Werkzeug: meldet nur einen Hinweis, wenn es den Wert gar nicht als Zeitpunkt erkennt. Andere Schreibweisen eines Zeitpunkts, zum Beispiel mit Leerzeichen statt `T`, nimmt es ohne Meldung hin (W3).

**R30 · MUSS.** Gilt für jede Zeile, die R2 erfüllt. Bei `wer: carl` nennt das Feld `quelle` die Quelle, aus der die Änderung stammt. Hat `quelle` einen Wert, der nicht leer ist, dann ist es eine id nach R14 als Text oder eine nicht leere Liste solcher Texte. Leer heißt hier `null`, `""` oder `[]`. Eine Ausnahme regelt R31.
Grundlage: `kontext/09`, „Aufbau des Ordners“ („aus welcher Quelle“); C33, Festlegung 3. Liste und leere Werte: abgeleitet aus dem Werkzeug (E9). Werkzeug: Verstoß, wenn bei `wer: carl` die Quelle fehlt oder wenn `quelle` weder ein Text noch eine Liste von Texten ist. Ob der Text eine id ist, prüft es nicht, `"quelle": "keine ID"` bleibt unbemerkt (W11). Ob es die genannte Quelle und die genannte Datei gibt, prüft es auch nicht.

**R31 · DARF.** Ausnahme zu R30: Bei `wer: mensch` fehlt `quelle` oder ist leer, also `null`, `""` oder `[]`. Ein Text nur aus Leerraum oder eine Liste mit einem leeren Text ist nicht leer und verletzt R30.
Grundlage: C43, Punkt 3. Welche Werte leer sind: abgeleitet aus dem Werkzeug (E9). Werkzeug: **meldet das als Hinweis**, mit einem Satz, der noch sagt, die Festlegung lasse es offen (W2). Der Ordner besteht trotzdem.

**R32 · MUSS.** Jede Änderung, die über Carl läuft, bekommt eine neue Zeile am Ende von `protokoll.jsonl`. Vorhandene Zeilen werden nicht geändert.
Grundlage: `kontext/09`, „Aufbau des Ordners“ („Jede Änderung von Carl“); C33, Festlegung 3. Nur anhängen: Festlegung in diesem Dokument nach der Architektur, Abschnitt 6, Tabelle „Wo was liegt“ (E13). Werkzeug: prüft das nicht. Eine fehlende Zeile hinterlässt keine Spur.

## 11. Lesbarkeit, Abgeleitetes, Mitnehmen

**R33 · MUSS.** Jede gewöhnliche Datei außerhalb von `.carl/` ist UTF-8-Text. Ausgenommen sind Originale (Abschnitt 3), alles in `werkzeuge/` und `papierkorb/` und jede Datei, die genau `.DS_Store` heißt. Eine Datei wie `notiz.DS_Store` ist nicht ausgenommen.
Grundlage: G4; C33, Festlegung 6; C43, Punkt 10. `.DS_Store`: abgeleitet aus dem Werkzeug (E9). Nur der genaue Name: Festlegung in diesem Dokument (E20). Werkzeug: Verstoß. In `werkzeuge/` und `papierkorb/` meldet es eine Datei, die kein UTF-8 ist, trotzdem als Verstoß, wenn ihre Endung Text verspricht: `.md`, `.markdown`, `.json`, `.jsonl`, `.txt`, `.csv`, `.html` oder `.htm` (W8). Speichere solche Dateien als UTF-8.

Eine Byte-Reihenfolge-Marke am Dateianfang erwähnt v0 nicht. Das Werkzeug meldet sie als Hinweis, und der Prototyp erkennt den Kopf einer solchen Datei nicht. Speichere UTF-8 ohne diese Marke.

**R34 · MUSS.** Originale liegen in gewöhnlichen Dateiformaten, die ein Mensch ohne Carl öffnen kann, zum Beispiel PDF, PNG, JPEG oder M4A.
Grundlage: G4. Werkzeug: prüft das nicht, weil v0 keine Liste der Formate nennt. Wie groß ein Original sein darf, ist offen für v1.

**R35 · MUSS.** Abgeleitetes liegt nur in `.carl/`. Alles in `.carl/` lässt sich löschen und aus den Dateien neu erzeugen. Was sich nicht neu erzeugen lässt, liegt nicht in `.carl/`.
Grundlage: G5; Architektur, Abschnitt 6. Werkzeug: liest `.carl/` nicht. Außerhalb davon vermutet es Abgeleitetes nur am Namen, zum Beispiel `index`, `einbettungen`, `cache` oder die Endung `.sqlite`, und meldet das als Hinweis. In `werkzeuge/` und `papierkorb/` schaut es dafür nicht auf den Namen. Ob sich etwas neu erzeugen lässt, zeigt nur ein Versuch mit dem Programm, das es schreibt. `beispiele.py` macht diesen Versuch für den Suchindex der Beispielordner.

**R36 · MUSS.** Kein symbolischer Link im Gedächtnisordner zeigt aus dem Ordner hinaus, auch nicht auf dem Weg zu einem Ziel im Ordner, und keiner nennt einen festen Pfad. Führt der Weg über einen weiteren Link, geht er an dessen Ziel weiter. Zeigt also `werkzeuge/a` auf `b` und `werkzeuge/b` auf `../../aussen`, verletzen beide Links R36.
Grundlage: G6. Werkzeug: Verstoß, bei einer Linkkette an jedem Link, der hinaus führt (Spielart S4). Liegt derselbe Link mehrmals auf dem Weg, zählt er jedes Mal: `werkzeuge/a` auf `b/b/../../aussen` mit `werkzeuge/b` auf `.` führt hinaus (Spielart S7). Einen Link, der im Ordner bleibt, und einen Link ohne Ziel meldet es als Hinweis. Ist der Link ein Original, meldet es zusätzlich einen Verstoß an der Quelle (W13). Lege Dateien selbst in den Ordner statt Links.

## 12. Papierkorb und Entfernen

**R37 · MUSS.** Carl löscht nichts aus eigenem Antrieb. Was entfernt wird, geht nach `papierkorb/` und bleibt dort mindestens 30 Tage wiederherstellbar. Erst danach entfernt die Nachtschicht es endgültig und schreibt dazu eine Zeile ins Protokoll.
Grundlage: G3; C8; Architektur, Abschnitt 6, A5. Werkzeug: prüft das nicht. Ob etwas am Papierkorb vorbei gelöscht wurde und wie lange etwas schon im Papierkorb liegt, steht in keiner Datei, die v0 festlegt.

**R38 · DARF.** Der Mensch entfernt jede Datei, auch eine Quelle. Sie geht dann in den Papierkorb.
Grundlage: C8 (A5). C8 ist eine Annahme von Claude, die Regel 1 des Formats berührt, und nico sieht sie.

Was mit Verweisen auf eine entfernte Quelle geschieht, steht in Abschnitt 9, „Verweise auf entfernte Quellen“.

## 13. Was das Prüfwerkzeug prüft und was nicht

### Aufruf

Im Ordner `bicycle-design/`:

```
python3 ergebnisse/pinnwand/c1-gedaechtnisformat/pruefe_format.py <Gedächtnisordner>
```

Das Werkzeug braucht Python 3.9 oder neuer, kein Netz und keine Installation. Es liest nur und verändert den Ordner nicht. Innerhalb des Gedächtnisordners folgt es keinem symbolischen Link. Ist der angegebene Ordner selbst ein Link, prüft es dessen Ziel und meldet das als Hinweis (Spielart S2 im Lauf). Erprobt ist es auf macOS. Unter Windows läuft es in dieser Form voraussichtlich nicht, weil es Dateien ohne Linkverfolgung öffnet (LIESMICH, „Nicht geprüft“).

| Rückgabewert | Bedeutung |
| --- | --- |
| 0 | Ganz geprüft, kein Verstoß. Hinweise können dabei sein. |
| 1 | Ganz geprüft, mindestens ein Verstoß. |
| 2 | Nicht oder nicht vollständig geprüft, zum Beispiel weil eine Datei sich nicht lesen ließ oder größer als 16 Megabyte war. |

Die Grenze von 16 Megabyte gilt für Dateien, deren Inhalt das Werkzeug als Ganzes braucht: `carl.json`, `kern.md`, Quellen, Themenseiten, Briefe, das Protokoll und Quellen im Papierkorb. Sie ist eine Setzung des Werkzeugs, v0 nennt keine.

### Je Regel

Die Zeilen beziehen sich auf `pruefe_format.py` in der Fassung mit der SHA-256 aus Abschnitt 1. „Teilweise“ heißt, dass ein Teil der Regel geprüft wird und ein anderer nicht.

| Regel | Werkzeug | Stelle in `pruefe_format.py` |
| --- | --- | --- |
| R1 | Verstoß | `datei_erwartet` Z. 539–551, `aufbau` Z. 732–746, Link dort in `links` Z. 668–670 |
| R2 | Verstoß | `json_lesen` Z. 234–256, aufgerufen in `carl_json` Z. 691–703 und `protokoll` Z. 1125–1135 |
| R3, R4 | Verstoß | `carl_json` Z. 706–711 und 712–717 |
| R5 | Verstoß | `kern` Z. 725–730 mit `themenkopf` Z. 1041–1064 |
| R6, R7 | nicht geprüft, bei R7 auch kein Hinweis (W7) | – |
| R8 | Verstoß | `quellen_pruefen` Z. 796–815 |
| R9 | Verstoß | `quelle` Z. 920–922 |
| R10 | Verstoß | Muster `NAME_QUELLE` Z. 66, `quelle` Z. 866–869 |
| R11 | Verstoß | `quelle` Z. 874–883, `doppelte_felder` Z. 844–861 |
| R12 | Verstoß | `quelle` Z. 901–903 |
| R13 | Verstoß, auch bei erlaubtem `Z` (W5) | `zeit_lesen` Z. 309–327, `quelle` Z. 905–915 |
| R14 | Verstoß | Muster `ID` Z. 67, `quelle` Z. 891–900 |
| R15 | teilweise: Sekunde ja, Zahl im Dateinamen nein (W9) | `quelle` Z. 917–919 und 923–926 |
| R16 | Verstoß bei doppelter id | `quellen_pruefen` Z. 826–829 |
| R17 | meldet eine Lücke als Verstoß (W4) | `quellen_pruefen` Z. 833–842, Hinweis zu `-3` Z. 898–900 |
| R18 | Verstoß | `quelle` Z. 928–932 |
| R19 | Verstoß | `quelle` Z. 964–974 (mit Original) und Z. 975–979 (ohne), Zeilenenden in `text_holen` Z. 580–583 |
| R19a | nicht geprüft | – |
| R20 | Verstoß; ist das Original ein Link nach draußen, zusätzlich zum Verstoß gegen R36 (W13) | `quelle` Z. 936–960, Link als Original Z. 953–956 |
| R21 | Hinweis | `quelle` Z. 961–963 |
| R22 | nicht geprüft, teilweise über R19 | – |
| R23 | Verstoß, aber `.MD` ohne Meldung (W6) | `themen_und_briefe` Z. 1024–1030 |
| R24 | Verstoß | `themenkopf` Z. 1041–1064 |
| R25 | Verstoß; nicht in `kern.md` (W7), ohne schließende Klammer unbemerkt (W10) | `verweise_finden` Z. 293–306 (Abbruch Z. 300), `verweise` Z. 1079–1092 |
| R26 | Verstoß, Hinweis bei Quelle im Papierkorb; nicht in `kern.md` (W7) | `verweise` Z. 1093–1104, Quellen im Papierkorb in `papierkorb_lesen` Z. 991–1011 |
| R27 | nicht geprüft; Hinweis bei jeder Themenseite ohne Verweis (W12) | `verweise` Z. 1105–1107 |
| R28 | Verstoß | `protokoll` Z. 1139–1154 und 1174–1180 |
| R29 | nur Hinweis bei unerkennbarem Zeitpunkt (W3) | `protokoll` Z. 1146–1147 und 1181–1183 |
| R30 | teilweise: fehlende Quelle bei `wer: carl` ja, ob `quelle` eine id ist nein (W11) | `protokoll` Z. 1155–1168 |
| R31 | meldet einen Hinweis (W2) | `protokoll` Z. 1187–1189 |
| R32 | nicht geprüft | – |
| R33 | Verstoß, in `werkzeuge/` und `papierkorb/` strenger als C43 (W8) | `text_lesen` Z. 598–608, `uebrige_dateien` Z. 1199–1213 |
| R34 | nicht geprüft | – |
| R35 | Hinweis, nur am Namen | `abgeleitetes` Z. 768–786 |
| R36 | Verstoß, bei einer Linkkette an jedem Link; bei einem Original dazu ein Verstoß an der Quelle (W13) | `links` Z. 652–667, `linkart` Z. 620–650 |
| R37, R38 | nicht geprüft; R38 ist eine Erlaubnis | – |

### Hinweise, zu denen es keine Regel gibt

Diese Meldungen sind immer Hinweise und ändern den Rückgabewert nicht.

- Ein Eintrag aus dem Aufbau fehlt, oder ganz oben liegt ein Eintrag, den v0 nicht nennt (`aufbau` Z. 741–758). Für `ausgang.jsonl` nennt der Hinweis den Vorschlag A4, für `.DS_Store` sagt er, dass macOS die Datei anlegt.
- Felder, die v0 nicht kennt, in `carl.json`, in einem Kopf oder im Protokoll, darunter die Felder aus A2, A3 und A6.
- Ein Feld steht zweimal im Kopf, mit demselben Wert.
- Eine Datei im Monatsordner ist weder Quelle noch Original, oder ein Original wird von keiner Quelle genannt.
- Eine id endet auf `-3` oder eine höhere Zahl.
- Ein Verweis trägt einen Zusatz aus A1 oder A5.
- Eine Byte-Reihenfolge-Marke am Dateianfang.
- Ein symbolischer Link, der im Ordner bleibt oder kein Ziel hat, ein harter Link nach draußen, ein angegebener Ordner, der selbst ein Link ist, und ein Eintrag, der weder Datei noch Ordner ist.

### Grenzen der Verweis- und Protokollprüfung

Jede dieser Grenzen ist im Lauf an einer Spielart belegt.

- Einen Verweis ohne schließende Klammer übersieht es, obwohl er R25 verletzt (W10).
- Ob `quelle` im Protokoll eine id ist, prüft es nicht, `"quelle": "keine ID"` bleibt unbemerkt (R30, W11). Ob es die genannte Quelle und die Datei in `datei` gibt, prüft es auch nicht.
- Den Hinweis „keinen einzigen Verweis“ gibt es für jede Themenseite ohne Verweis, auch für eine leere, eine des Menschen und eine mit nur einem Querverweis (R27, W12, Spielart S5).
- In `kern.md` sucht es keine Verweise (W7).
- Ein Original mit der Endung `.md` ohne `.original.` im Namen liest es als Quelle und meldet zwei Verstöße und einen Hinweis. Das stimmt mit dem Text überein (Abschnitt 8, Spielart S1).

### Was das Werkzeug grundsätzlich nicht kann

Es sieht nur den heutigen Zustand. Ob eine Quelle früher anders war (R22), ob etwas am Papierkorb vorbei gelöscht wurde (R37) und ob eine Zeile im Protokoll fehlt (R32), kann es nicht wissen. Ob ein Satz eine Aussage ist und ob die Quelle ihn trägt (R27), kann nur ein Mensch lesen. Ob sich `.carl/` wirklich neu erzeugen lässt (R35), zeigt nur ein Versuch mit dem Programm, das es schreibt. Ob eine Kopie auf einem anderen Gerät vollständig ankommt, prüft es nicht. Das Werkzeug sagt das am Ende jedes Laufs selbst.

## 14. Die zwei Beispielordner

Beide Ordner liegen neben diesem Dokument. Sie enthalten nur erfundene, unpersönliche Notizen über Brot, einen Gemeinschaftsgarten und ein Fahrrad (E7). Die Originale sind einfarbige Platzhalterbilder im Format PNG. Das Skript `beispiele.py` erzeugt beide Ordner und prüft sie. Seine Ausgabe liegt in `lauf-beispiele.txt`.

```
python3 -B ergebnisse/pinnwand/c1-gedaechtnisformat/beispiele.py --bauen <neuer Ordner>
python3 -B ergebnisse/pinnwand/c1-gedaechtnisformat/beispiele.py > ergebnisse/pinnwand/c1-gedaechtnisformat/lauf-beispiele.txt
```

Der erste Befehl baut beide Ordner an einem Ort, den du nennst, und schreibt nie über einen vorhandenen Ordner (E8). Der zweite prüft in den Schritten 0 bis 7 und endet mit 0, wenn alle Erwartungen stimmen. Er prüft, dass dieses Dokument dieselben Regeln mit derselben Stärke nennt wie das Skript, die Tabelle unten wörtlich enthält und dass jede Sprungmarke zu einer Überschrift führt (Schritt 0), dass sich beide Ordner Eintrag für Eintrag neu bauen lassen (1), was das Werkzeug über beide sagt (2 bis 5, mit voller Ausgabe und der vollen Tabelle mit Datei und Meldung), jeden Bruch allein (6), die Spielarten aus Abschnitt 17 und die Gegenproben S1 bis S8 (7).

**Der Hilfsprüfer.** „Nach dem Text“ heißt im Lauf zweierlei (E21).

- **Maschinell, begrenzt.** Die Funktion `regeln_nach_text` in `beispiele.py` ist keine vollständige zweite Umsetzung dieses Textes. Sie prüft die Brüche, die in `beispiel-scheitert` und in den Spielarten liegen, und dass `beispiel-besteht` keinen dieser Brüche enthält. Geschrieben ist sie nach diesem Text, mit seinen „Gilt für …“ und ohne Code aus dem Werkzeug, für 28 Regeln: R1 bis R5, R8 bis R16, R18 bis R21, R19a, R23 bis R26, R28 bis R30, R33 und R36. Für andere Ordner und andere Randfälle ist allein dieser Text maßgeblich. Meldet der Hilfsprüfer dort etwas anderes, gilt der Text.
- **Von Hand beurteilt, mit Indiz.** Ob ein Satz eine Aussage ist (R7, R27), liest nur ein Mensch. Die Funktion `indizien` meldet `kern.md` und jede Themenseite von Carl, die Text, aber keinen einzigen Verweis trägt. Das ist ein Indiz, kein Beweis. Zu jedem Indiz steht in `URTEILE` ein Urteil über genau diesen Text, beim Lesen gefällt und nicht berechnet, und erst das Urteil entscheidet. Gefällt hat es der Bearbeiter dieses Dokuments am 11. Dezember 2026. Wer anders liest, ändert das Urteil, und der Lauf zeigt die Folgen. Ein Indiz ohne Urteil lässt den Lauf scheitern. Eine Seite von Carl, auf der nur `Siehe auch [Brot backen](brot-backen.md).` steht, ist so ein Indiz ohne Bruch (Spielart S5).

Die übrigen Regeln prüft der Hilfsprüfer nicht. In der Einzelprobe (Schritt 6) wird jeder Bruch allein auf `beispiel-besteht` angewandt. Danach muss nach dem Hilfsprüfer und dem Urteil von Hand genau seine Regel verletzt sein, bei einer Regel außerhalb der 28 und R7, R27 keine, und das Werkzeug muss genau die erwartete Meldung geben oder, wie erwartet, keine.

### beispiel-besteht

Ein kleiner, vollständiger Ordner mit fünf Quellen in zwei Monaten: eine Handschrift mit Original, ein Text, eine zweite Quelle derselben Sekunde mit `-2`, eine Sprachnotiz und ein Gespräch mit Carl. Dazu kommen eine `kern.md` mit einem Verweis je Aussage, drei Themenseiten (eine im Unterordner, vom Menschen geschrieben), ein Brief, ein Werkzeug mit Tabelle und Bild, eine entfernte Themenseite im Papierkorb, zehn Zeilen im Protokoll und in `.carl/index/` ein Suchindex, den `beispiele.py` aus den Quellen berechnet. Das Werkzeug meldet nichts und endet mit 0. Der Hilfsprüfer findet keinen der Brüche aus `beispiel-scheitert` und den Spielarten.

Von Hand beurteilt, zu R7 und R27: Alle Aussagen tragen einen Verweis, und die genannte Quelle trägt die Aussage.

- `kern.md`: vier Aussagen über den Menschen (Brot mit Sauerteig, Gießplan, Fahrradkette, kürzere Antworten), jede mit Verweis auf die Quelle, die das sagt.
- `themen/brot-backen.md` (von Carl): zwei Aussagen, beide mit Verweis auf die Sauerteig-Notiz, die Mengen, zwölf Stunden und das Verdoppeln nennt.
- `themen/gemeinschaftsgarten.md` (von Carl): zwei Aussagen, Gießtage und Schlüssel, mit Verweis auf den Gießplan und seinen Nachtrag. Die Zeile `Siehe auch [Brot backen](brot-backen.md).` ist ein Querverweis und keine Aussage (Abschnitt 3).
- `themen/werkstatt/fahrrad.md` stammt vom Menschen, der Brief ist keine Themenseite. R27 gilt für beide nicht, beide tragen trotzdem Verweise.

Die entfernte Themenseite liegt unter `papierkorb/2026-11-25/themen/`. Sie wurde von außen in den Papierkorb gelegt und hat deshalb keine Zeile im Protokoll (C33, Festlegung 3). Zwei Erlaubnisse zeigt der Ordner nicht, weil das Werkzeug sie heute meldet: eine Lücke in der Reihe nach R17 (W4) und eine Zeile `wer: mensch` ohne `quelle` nach R31 (W2).

### beispiel-scheitert

Derselbe Ordner mit genau einem Bruch je Regel, für die es einen Bruch geben kann (E14). Alle Brüche sind von außen in den Ordner gelegt, an Carl vorbei. Deshalb haben sie keine Zeile im Protokoll, und R32 ist nicht berührt. Kein Bruch ändert eine vorhandene Quelle. Jede Quelle mit einem Bruch ist neu und war schon so, als sie hineinkam, darum ist auch R22 nicht berührt.

| Regel | Änderung im Ordner | erwartete Stufe |
| --- | --- | --- |
| R1 | Statt des Ordners `.carl/` liegt ganz oben eine Datei `.carl`. | Verstoß |
| R2 | Zeile 11 im Protokoll bricht mitten im JSON ab. | Verstoß |
| R3 | `carl.json` nennt die Formatversion `v0.1`. | Verstoß |
| R4 | In `carl.json` ist `name` leer. | Verstoß |
| R5 | Im Kopf von `kern.md` steht `von: niemand`. | Verstoß |
| R6 | Kein Bruch im Ordner, weil v0 kein Maß für eine Seite nennt. | – |
| R7 | Aus `kern.md` sind alle Verweise entfernt. | keine Meldung |
| R8 | In `quellen/2026/` liegt ein Ordner `13` mit einer Textdatei. | Verstoß |
| R9 | Eine Quelle vom 5. November liegt im Ordner `2026/10/`. | Verstoß |
| R10 | Eine Quelle heißt `2026-11-06T10-00-00.md`, ohne Unterstrich und Namen. | Verstoß |
| R11 | Im Kopf einer Quelle fehlt `herkunft`. | Verstoß |
| R12 | Eine Quelle nennt `art: video`. | Verstoß |
| R13 | `erfasst` trägt ein Leerzeichen statt `T`. | Verstoß |
| R14 | Eine `id` beginnt mit großem `Q`. | Verstoß |
| R15 | Der Dateiname nennt eine Sekunde später als `erfasst` und `id`. | Verstoß |
| R16 | Zwei Quellen derselben Sekunde tragen dieselbe `id`, die zweite ohne `-2`. | Verstoß |
| R17 | Kein Bruch möglich, weil gegen eine Erlaubnis kein Ordner verstoßen kann. | – |
| R18 | `sha256` lautet `abc123`. | Verstoß |
| R19 | Eine Quelle ohne Original trägt von Anfang an die Prüfsumme des leeren Textes. | Verstoß |
| R19a | Eine Zeile im Text einer Quelle ohne Original endet mit Leerzeichen. Die Prüfsumme stimmt. | keine Meldung |
| R20 | Der Kopf einer Quelle nennt ein Original, das nicht daneben liegt. | Verstoß |
| R21 | Ein Original heißt `zettel-scan.original.png` statt wie seine Quelle. | Hinweis |
| R22 | Kein Bruch im Ordner, weil ein einzelner Zustand nicht zeigt, ob eine Quelle früher anders war. | – |
| R23 | In `briefe/` liegt `einkaufszettel.txt`. | Verstoß |
| R24 | Im Kopf einer Themenseite fehlt `geaendert`. | Verstoß |
| R25 | Auf der Seite des Menschen steht der Verweis `[Q-2026-11-12-183000]`. | Verstoß |
| R26 | Ein Brief verweist auf `q-2025-01-01-000000`, die es nicht gibt. | Verstoß |
| R27 | Eine neue Seite von Carl enthält eine Aussage ohne jeden Verweis. | Hinweis |
| R28 | Zeile 12 im Protokoll hat kein `wer`. | Verstoß |
| R29 | Zeile 13 im Protokoll schreibt `wann` als `26.11.2026 10:15`. | Hinweis |
| R30 | Zeile 14 im Protokoll sagt `wer: carl` und nennt keine `quelle`. | Verstoß |
| R31 | Kein Bruch möglich, weil gegen eine Erlaubnis kein Ordner verstoßen kann. | – |
| R32 | Kein Bruch im Ordner, weil eine fehlende Zeile im Protokoll keine Spur hinterlässt. | – |
| R33 | Ein Brief ist in Latin-1 gespeichert, nicht in UTF-8. | Verstoß |
| R34 | Ein Original liegt im erfundenen Format `.xyz`. | keine Meldung |
| R35 | Ganz oben liegt `suchindex.json`, aus den Quellen des Ordners berechnet. | Hinweis |
| R36 | In `werkzeuge/` zeigt ein symbolischer Link aus dem Ordner hinaus. | Verstoß |
| R37 | Kein Bruch im Ordner, weil ein Löschen am Papierkorb vorbei keine Spur hinterlässt. | – |
| R38 | Kein Bruch möglich, weil gegen eine Erlaubnis kein Ordner verstoßen kann. | – |

Zusammen sind es 25 Verstöße zu 25 Regeln und 4 Hinweise zu 4 Regeln, und das Werkzeug endet mit 1. Nach dem Text sind 32 Regeln verletzt, jede durch genau einen Bruch. 30 davon bestätigt der Lauf, 28 mit dem Hilfsprüfer und R7 und R27 von Hand beurteilt zum Indiz. Die übrigen zwei, R34 und R35, belegen ein Mensch und Schritt 5 (siehe unten).

Wo eine Regel nicht maschinell prüfbar ist, steht hier, warum der Bruch trotzdem genau eine Regel trifft.

- **R7 und R27.** Zu beiden Brüchen gibt `indizien` in `beispiele.py` ein Indiz, weil `kern.md` und `themen/nachbarschaft.md` keinen Verweis tragen. Von Hand beurteilt: In `kern.md` stehen vier Sätze über den Menschen, jeder eine Aussage, keiner mit Verweis, also ist R7 verletzt. „Das Straßenfest findet im Juni statt.“ ist eine Aussage von Carl über die Welt ohne Verweis, also ist R27 verletzt. Die übrigen Seiten von Carl im Ordner geben kein Indiz. Auch die neue Seite zum Bruch von R24 trägt ihre eine Aussage, „Die Regentonne wird Ende November geleert.“, mit Verweis auf den Gießplan, der das sagt.
- **R19.** Die Prüfsumme war schon beim Anlegen falsch, geändert wurde nichts. R22 ist also nicht berührt.
- **R25 und R26.** Der falsch geschriebene Verweis steht auf der Seite des Menschen, der tote Verweis in einem Brief. R27 gilt nur für Aussagen von Carl auf Themenseiten und ist darum von keinem der beiden berührt.
- **R34.** Die Quelle zum `.xyz`-Original erfüllt jede maschinell prüfbare Regel. Dass `.xyz` kein gewöhnliches Format ist, sieht nur ein Mensch, weil v0 keine Liste nennt.
- **R35.** Die Einzelprobe findet keine maschinell prüfbare Regel verletzt, und eine weitere Datei ganz oben verbietet keine Regel (E6). Dass `suchindex.json` abgeleitet ist, belegt Schritt 5, der die Datei aus den Quellen neu erzeugt und Byte für Byte vergleicht.
- **R19a.** Der Hilfsprüfer erkennt den Bruch, das Werkzeug prüft die Regel nicht.

Für R6, R22, R32 und R37 gibt es keinen Bruch im Ordner, weil v0 kein Maß nennt oder ein einzelner Zustand den Bruch nicht zeigt. R17, R31 und R38 sind Erlaubnisse.

Drei Dateien tragen mehrere Brüche, weil es sie nur einmal gibt: `carl.json` (R3, R4), `kern.md` (R5, R7) und `protokoll.jsonl` (R2, R28, R29, R30, je eine eigene Zeile). Die Einzelproben zeigen, dass jeder dieser Brüche auch allein nur seine Regel trifft.

## 15. In zehn Minuten zum ersten gültigen Ordner

Du brauchst ein Terminal und Python 3.9 oder neuer. Prüfe die Fassung mit `python3 --version`. Alle Befehle stehen für die Shell `zsh` auf dem Mac und laufen auch in `bash`. Am Ende hast du einen Ordner `meincarl/` mit einer Quelle, einer `kern.md`, einer Themenseite und einem Protokoll, und das Werkzeug endet mit Rückgabewert 0.

Tausche den Zeitpunkt `2026-12-11T09:30:00+01:00` gegen deinen eigenen, wenn du willst. Er steht im Ordner `2026/12`, im Dateinamen der Quelle, in `id`, in `erfasst` und im Protokoll. Dateiname, `id` und `erfasst` müssen dieselbe Sekunde nennen, der Ordner denselben Monat.

**Schritt 1.** Öffne das Terminal im Ordner, in dem `pruefe_format.py` liegt. Die erste Zeile merkt sich den Pfad zum Werkzeug. Die zweite wechselt in einen neuen, leeren Ordner. Willst du den Ordner behalten, wechsle stattdessen mit `cd` in einen leeren Ordner deiner Wahl.

```
WERKZEUG="$PWD/pruefe_format.py"
cd "$(mktemp -d)"
```

**Schritt 2.** Lege den Gedächtnisordner mit allen Einträgen aus dem Aufbau an:

```
mkdir -p meincarl/quellen/2026/12 meincarl/themen meincarl/briefe meincarl/werkzeuge meincarl/papierkorb meincarl/.carl
```

**Schritt 3.** Schreib `carl.json`:

```
cat > meincarl/carl.json <<'ENDE'
{"format": "v0", "name": "Carl"}
ENDE
```

**Schritt 4.** Schreib eine Quelle. Die Prüfsumme setzt der nächste Schritt ein, bis dahin steht dort `PRUEFSUMME`:

```
cat > meincarl/quellen/2026/12/2026-12-11T09-30-00_erste-notiz.md <<'ENDE'
---
id: q-2026-12-11-093000
erfasst: 2026-12-11T09:30:00+01:00
art: text
herkunft: tastatur
sprache: de
sha256: PRUEFSUMME
---
Meine erste Notiz. Der Gießplan hängt ab jetzt an der Kühlschranktür.
ENDE
```

**Schritt 5.** Rechne die Prüfsumme über den Text unter dem Kopf und setze sie ein. Das Python-Stück rechnet genau wie in Abschnitt 8, „Prüfsumme“:

```
python3 - meincarl/quellen/2026/12/2026-12-11T09-30-00_erste-notiz.md <<'ENDE'
import hashlib, sys
pfad = sys.argv[1]
inhalt = open(pfad, encoding="utf-8").read().replace("\r\n", "\n").replace("\r", "\n")
zeilen = inhalt.split("\n")
ende = next(i for i in range(1, len(zeilen)) if zeilen[i].strip() == "---")
summe = hashlib.sha256("\n".join(zeilen[ende + 1:]).strip().encode("utf-8")).hexdigest()
open(pfad, "w", encoding="utf-8").write(inhalt.replace("sha256: PRUEFSUMME", "sha256: " + summe))
print(summe)
ENDE
```

Du siehst eine Zeile mit 64 Zeichen. Ändere die Quelle danach nicht mehr (R22).

Hat eine spätere Quelle ein Original, zum Beispiel ein Foto, lege es neben die Quelle und nenne seinen Namen im Kopf unter `original:`. Statt der Textprüfsumme trägst du dann die Prüfsumme der Originaldatei ein. Auf dem Mac zeigt `shasum -a 256 <Original>` sie als erste 64 Zeichen, unter Linux `sha256sum <Original>`. Der Text unter dem Kopf ist dann die Abschrift oder Beschreibung und geht nicht in die Prüfsumme ein.

**Schritt 6.** Schreib `kern.md` mit dem Kopf einer Themenseite und einem Verweis für die Aussage:

```
cat > meincarl/kern.md <<'ENDE'
---
titel: Kern
erstellt: 2026-12-11
geaendert: 2026-12-11
von: mensch
---
Hängt den Gießplan an die Kühlschranktür. [q-2026-12-11-093000]
ENDE
```

**Schritt 7.** Schreib eine Themenseite, die auf die Quelle verweist:

```
cat > meincarl/themen/haushalt.md <<'ENDE'
---
titel: Haushalt
erstellt: 2026-12-11
geaendert: 2026-12-11
von: carl
---
Der Gießplan hängt an der Kühlschranktür. [q-2026-12-11-093000]
ENDE
```

**Schritt 8.** Schreib das Protokoll, eine Zeile für die Quelle und eine für die Themenseite. `datei` ist der Pfad relativ zum Gedächtnisordner, mit `/` getrennt:

```
cat > meincarl/protokoll.jsonl <<'ENDE'
{"wann": "2026-12-11T09:30:00+01:00", "datei": "quellen/2026/12/2026-12-11T09-30-00_erste-notiz.md", "quelle": "q-2026-12-11-093000", "wer": "mensch"}
{"wann": "2026-12-11T09:31:00+01:00", "datei": "themen/haushalt.md", "quelle": "q-2026-12-11-093000", "wer": "carl"}
ENDE
```

**Schritt 9.** Prüfe den Ordner:

```
python3 "$WERKZEUG" meincarl; echo "Rückgabewert: $?"
```

Die Ausgabe endet mit „Ergebnis: Kein Verstoß gegen das, was sich am Entwurf v0 von einer Maschine prüfen lässt.“ und „Rückgabewert: 0“. Legt dein Mac im Ordner eine Datei `.DS_Store` an, gibt es einen Hinweis. Er ändert den Rückgabewert nicht.

Danach kannst du weitere Quellen anlegen. Halte dabei fünf Dinge ein.

- Der Zeitpunkt steht in Ordner, Dateiname, `id` und `erfasst` gleich (R9, R15).
- Eine zweite Quelle derselben Sekunde bekommt `-2` an `id` und an das Ende des Namens (R15, R16, E1).
- Der Text einer Quelle ohne Original beginnt nicht mit Leerraum, und keine Zeile endet mit Leerraum (R19a).
- Schreib `+00:00` statt `Z`, bis das Werkzeug nachgezogen ist (W5).
- Jede Änderung über dein Programm bekommt eine Zeile am Ende des Protokolls (R32).

## 16. Offen für v1

v0 darf mit diesen offenen Punkten erscheinen (C33, Festlegung 7).

### Die vier Punkte aus `kontext/09`

1. Wie das Gedächtnis zwischen Mac, iPhone und dem Gerät abgeglichen wird, ohne fremden Server (O6 in der Architektur).
2. Wie mehrere Menschen in einem Haushalt getrennte Gedächtnisse haben. Das Muster ist inzwischen entschieden, ein Ordner und ein Schlüssel je Mensch (C9, O7). Die Felder dafür in `carl.json` kommen mit v1.
3. Verschlüsselung. Vorschlag ist die ganze Platte, nicht die einzelne Datei, damit die Dateien lesbar bleiben.
4. Wie groß Originale sein dürfen, etwa lange Sprachaufnahmen oder Videos (O8).

Dazu kommt der Abgleich mit dem, was die Carl-App heute schreibt (`kontext/09`; O16). Diesen Abgleich hat noch niemand gemacht, weil kein Ordner der App vorliegt.

### Die Vorschläge A1 bis A6

Sie stehen in `ergebnisse/architektur/architektur.md`, Abschnitt 6, „Abweichungen von v0, einzeln begründet“. Ein Ordner darf ihre Felder und Formen schon heute tragen, das Werkzeug meldet sie als Hinweis.

| Vorschlag | Inhalt | Stand |
| --- | --- | --- |
| A1 | Ein Verweis darf die Stelle nennen: `[q-… §3]` für den dritten Absatz, `[q-… 00:12:40]` für einen Zeitpunkt in einer Aufnahme. | Vorschlag für v1 (C7). Form in R25 erlaubt. |
| A2 | Mehr Felder im Protokoll: `vorgang` (neu, geändert, in Papierkorb, endgültig entfernt, abgelehnt), `absatz`, `modell`. Das Feld `von` aus A2 ist durch `wer` ersetzt (C43, Punkt 2). | Vorschlag für v1 (C7) |
| A3 | Ein Block `freigaben` in `carl.json`: welche Wege nach außen eingeschaltet sind und welche Werkzeuge Schreibrecht haben. Keine Schlüssel, Passwörter oder Kopplungsdaten. | Vorschlag für v1 (C7) |
| A4 | Eine Datei `ausgang.jsonl` ganz oben: eine Zeile für alles, was das Haus verlassen hat, mit `wann`, Weg, an wen, was genau und dem Ja des Menschen. | Vorschlag für v1 (C7) |
| A5 | Der Mensch darf jede Datei entfernen, auch Quellen. Nach 30 Tagen entfernt die Nachtschicht endgültig, mit Zeile im Protokoll. Verweise auf entfernte Quellen werden zu `[q-… entfernt JJJJ-MM-TT]` ergänzt. | Angenommen (C8), als Annahme. Entfernen und 30 Tage gehören zu v0 (R37, R38). Die Verweisform ist offen, was bis dahin gilt, steht in Abschnitt 9, „Verweise auf entfernte Quellen“. |
| A6 | Ein Feld `entstanden` im Kopf einer Quelle: das Datum aus dem Herkunftssystem, wenn es verlässlich ist. | Vorschlag für v1 (C7) |

### A4: `ausgang.jsonl`

Das Datenversprechen sagt, was das Haus nur mit deinem Ja verlässt (`kontext/09`, „Datenversprechen, Sicherheit und Updates“). A4 macht das prüfbar. Jede Übertragung bekommt eine Zeile in `ausgang.jsonl`, und die Datei zieht mit dem Gedächtnis um. `protokoll.jsonl` passt dafür nicht, weil es Änderungen an Dateien beschreibt und keine Übertragungen. Zwei Beispielzeilen aus der Architektur, Abschnitt 7:

```json
{"wann": "2026-12-10T17:20:00+01:00", "weg": "schleuse", "ueber": "durchreiche", "anbieter": "mistral", "modell": "mistral-large", "land": "Schweden", "aufbewahrung": "bis 30 Tage zur Missbrauchsprüfung, kein Training", "was": {"frage": "…", "quellen": ["q-2026-03-08-183005"]}, "marken": {"beigelegt": 20, "zurueck": 12}, "ja": "2026-12-10T17:19:52+01:00"}
{"wann": "2027-01-14T03:41:00+01:00", "weg": "schleuse", "ueber": "ausgabestelle", "was": {"gezeigt": "Abo-Beleg", "marken_geholt": 2000}, "freigabe": "Schalter Marken holen"}
```

Die Zeile trägt keine Marke, nur die Zahl der Marken. Das monatliche Holen der Marken steht als eigene Zeile mit `freigabe` statt `ja` darin (C22). In v0 gibt es die Datei nicht. Liegt sie im Ordner, meldet das Werkzeug einen Hinweis.

## 17. Abweichungen und offene Punkte

### Werkzeug und Text

Jede Abweichung ist in `lauf-beispiele.txt`, Schritt 7, an einer Spielart von `beispiel-besteht` belegt, mit dem Urteil nach dem Text und den Meldungen des Werkzeugs. Das Werkzeug ist auf dem Stand von C33 vom 10. Dezember 2026, 23:35 Uhr. C43 kam am 11. Dezember um 00:24 Uhr. Die dritte Zeile seiner Ausgabe nennt deshalb nur „acht Festlegungen“ und C33.

| Nr. | Regel | Was der Text sagt | Was das Werkzeug tut | Folge für dich |
| --- | --- | --- | --- | --- |
| W1 | R19, R19a | Rechnung der Programme (E2). Der Wortlaut von C43, Punkt 1, kürzt zusätzlich jede Zeile. | Rechnet wie der Text. W1 trennt also beide vom Wortlaut von C43. | Halte R19a ein, dann ergeben beide Lesarten dieselbe Prüfsumme. |
| W2 | R31 | `wer: mensch` ohne `quelle` ist erlaubt (C43, Punkt 3). | Hinweis mit dem überholten Satz „sagt aber nicht, ob es … leer bleiben darf“. | Rückgabewert bleibt 0. |
| W3 | R29 | `wann` ist geschrieben wie `erfasst` (C43, Punkt 4). | Hinweis nur, wenn `wann` gar kein Zeitpunkt ist, mit dem Satz „für das Protokoll ist keine Schreibweise festgelegt“. Andere Schreibweisen ohne Meldung. | Schreib `wann` wie `erfasst`, ein Bruch fällt sonst nicht auf. |
| W4 | R17 | Eine Lücke wie `-3` ohne `-2` ist ein Hinweis (C43, Punkt 6). | Verstoß. | Ein solcher Ordner entspricht v0 und fällt heute trotzdem durch, bis das Werkzeug nachgezogen ist. |
| W5 | R13 | `Z` ist erlaubt (C43, Punkt 7). | Verstoß. | Schreib `+00:00` statt `Z`. |
| W6 | R23 | Nur `.md` in Kleinbuchstaben (C43, Punkt 8). | Nimmt `.MD` ohne Meldung hin. | Schreib die Endung klein, ein Bruch fällt sonst nicht auf. |
| W7 | R7, R25, R26 | Aussagen in `kern.md` sollen Verweise tragen (C43, Punkt 9), R25 und R26 gelten dort (E3). | Keine Meldung, auch nicht bei toten Verweisen. | Prüfe Verweise in `kern.md` selbst. |
| W8 | R33 | In `werkzeuge/` und `papierkorb/` darf alles liegen (C43, Punkt 10). | Verstoß, wenn dort eine Datei mit Text-Endung kein UTF-8 ist. | Speichere solche Dateien als UTF-8. |
| W9 | R15 | `-2` hängt an id und Dateiname (C43, Punkt 5). | Prüft nicht, ob der Dateiname die Zahl trägt. | Häng die Zahl ans Ende des Namens (E1). Direkt nach der Sekunde (`…T08-15-00-2_name.md`) bricht sie R10. |
| W10 | R25 | Ein Verweis ohne schließende Klammer verletzt R25. | Übersieht ihn. | Schließ jede Klammer. |
| W11 | R30 | `quelle` nennt eine id. | Prüft nur, ob `quelle` ein Text oder eine Liste von Texten ist. | Trag nur ids ein. |
| W12 | R27 | Nur Aussagen von Carl brauchen einen Verweis, eine leere Seite, eine des Menschen und ein bloßer Querverweis („Siehe auch“, Spielart S5) nicht. | Hinweis bei jeder Themenseite ohne Verweis. | Rückgabewert bleibt 0. |
| W13 | R20, R36 | Ein Original, das als Link aus dem Ordner hinaus zeigt, verletzt nur R36 (E15). | Zwei Verstöße: „Regel 1“ an der Quelle und „Regel 6“ am Link. | Rückgabewert 1 in beiden Lesarten. Lege das Original selbst neben die Quelle. |

**Vorschlag an Platz A**, nicht umgesetzt, weil dieser Auftrag das Werkzeug nicht ändern darf. W2 bis W6 und W8 an C43 angleichen. W7 mit einer Verweisprüfung für `kern.md` und einem Hinweis bei fehlenden Verweisen schließen. W9 mit einem Vergleich der Zahl in id und Dateiname schließen. W10 mit einem Verstoß für einen Verweis ohne schließende Klammer schließen. W11 mit einer Prüfung der Form von `quelle` schließen. W12 auf Seiten mit `von: carl` und Text unter dem Kopf begrenzen. W13 schließen, indem das Werkzeug bei einem Original, das als Link hinaus zeigt, nur den Verstoß am Link meldet. W1 nach Claudes Antwort zu E2 so lassen oder ändern. Die dritte Zeile der Ausgabe um C43 ergänzen. Jede Änderung braucht einen Test. Nach einem Nachziehen endet `beispiele.py` mit 1 und nennt jede Spielart, bei der dieser Abschnitt nicht mehr stimmt. Dann brauchen dieser Abschnitt und die Erwartungen im Skript eine neue Fassung.

### Zwischen den Quellen

1. **`kontext/09` und C33.** Der Ausgangstext kennt keine Feldnamen in `carl.json` und im Protokoll, kein `wer`, keinen Kopf für `kern.md`, kein `-2` und keine Dateiarten je Ordner, und er rechnet `sha256` nur über das Original. C33 ergänzt das alles. Seit dem 11. Dezember sagt `kontext/09` selbst, dass C33 und C43 vorgehen. Dieses Dokument folgt C33 und C43.
2. **C43, Punkt 1, widerspricht sich selbst.** Er kürzt Leerraum „am Ende jeder Zeile“ und sagt zugleich, so rechneten Werkzeug und Prototyp schon. Beide rechnen anders. Platz A hat entschieden (E2), die Frage an Claude ist offen, und für einen Ordner, der R19a einhält, spielt sie keine Rolle (Abschnitt 8, R19).
3. **C8 und G1, G3.** G1 sagt „Quellen werden nie verändert“, C8 erlaubt dem Menschen, Quellen zu entfernen. C8 nennt das selbst eine Annahme, die Regel 1 berührt, und A5 begründet, warum Entfernen kein Verändern ist. Ein Widerspruch bleibt nicht, solange nico C8 nicht verwirft.
4. **C7 und C8 zu A5.** C7 nimmt A1 bis A4 und A6 „als Vorschlag für v1“ an, C8 nimmt A5 ohne diesen Zusatz an, nennt aber nur das Entfernen und die 30 Tage. Ob die Verweisform aus A5 zu v0 gehört, ist deshalb offen (Abschnitt 9).
5. **Architektur, A2, und C43, Punkt 2.** Die Architektur nennt im Protokoll ein Feld `von`, C43 ersetzt es durch `wer`. `architektur.md` ist an dieser Stelle noch nicht nachgezogen.
6. **Kopf einer Themenseite.** `kontext/09` kommentiert `von` mit „carl oder mensch, je Absatz im Protokoll“. Das Protokoll von v0 hat aber kein Feld für den Absatz, erst A2 schlägt `absatz` vor. Wer welchen Absatz geschrieben hat, lässt sich in v0 also nicht sagen.
7. **Lizenz.** `kontext/09` sagt „ab Mitte 2027“, C1 sagt „ab etwa Mitte 2027“. Dieses Dokument folgt C1.
8. **Briefe.** Die Architektur schlägt für Briefe den Kopf einer Themenseite und einen Dateinamen mit Datum vor. v0, C33 und C43 sagen dazu nichts, und das Werkzeug prüft es nicht.
9. **LIESMICH ist hinter C43 zurück.** `LIESMICH.md` im selben Ordner führt unter „Was fehlt“ elf Fragen an Claude als offen. C43 beantwortet die Fragen 2 bis 11, Frage 1 erledigt der Vermerk in `kontext/09`. Die Datei durfte in diesem Auftrag nicht geändert werden.
10. **Prototyp und `-2`.** `ergebnisse/gehirn-prototyp/carl.py` nennt eine Quelle mit `-2` nie als Beleg. `einlegen.py` wartet deshalb lieber auf die nächste Sekunde (`ergebnisse/ENTSCHEIDUNGEN.md`, E55). Das ist eine Lücke im Prototyp, nicht im Format.
11. **Kopf mit `#` am Anfang eines Wertes.** Das Werkzeug und `einlegen.py` lesen einen Wert, der ohne Anführungszeichen mit `#` beginnt, als leer, der Prototyp liest ihn als Text. v0 sagt dazu nichts. Abschnitt 8 rät zu Anführungszeichen.

### Offen, ohne Regel

- Ob Einträge aus dem Aufbau fehlen und ob ganz oben weitere Einträge liegen dürfen (E6).
- Die Form von `datei` im Protokoll. Die Beispiele und Abschnitt 15 schreiben den Pfad relativ zum Gedächtnisordner.
- Wie `sprache` geschrieben wird. Das Beispiel nennt `de`.
- Ob `von` im Kopf den ersten oder den letzten Schreiber nennt.
- Ob die Verweisform aus A5 zu v0 gehört.
- Der Abgleich mit der Carl-App (O16).

## 18. Entscheidungen in diesem Dokument

Jede Entscheidung lässt sich zurücknehmen. Platz A trägt sie in `ergebnisse/ENTSCHEIDUNGEN.md` ein.

| Nr. | Entscheidung | Grundsatz | Verworfen |
| --- | --- | --- | --- |
| E1 | Bei der zweiten und jeder weiteren Quelle einer Sekunde steht die Zahl `-n` im Dateinamen am Ende des Namens vor `.md` (`…T08-15-00_giessplan-2.md`), weil C43 die Stelle nicht nennt, `einlegen.py` schon so schreibt und das Werkzeug es annimmt. | M4 | Die Zahl direkt nach der Sekunde (`…T08-15-00-2_giessplan.md`), die das Werkzeug als Verstoß meldet und kein Programm schreibt |
| E2 | Entscheidung von Platz A: Die Prüfsumme ohne Original wird wie in `pruefe_format.py`, `carl.py` und `einlegen.py` gerechnet, mit Leerraum nur am Anfang und Ende des ganzen Textes entfernt, weil C43 ausdrücklich „so, wie Werkzeug und Prototyp schon rechnen“ sagt. Die Frage, ob C43 so gemeint ist, liegt offen bei Claude. | M4 | Entfernen am Ende jeder Zeile nach dem Wortlaut von C43, das heute kein Programm rechnet |
| E3 | Verweise in `kern.md` folgen R25 und R26 wie Verweise in `themen/` und `briefe/`, obwohl das Werkzeug sie nicht prüft. | M4 | Verweise in `kern.md` ohne Regel lassen |
| E4 | Jede Regel trägt genau ein Schlüsselwort, und Erlaubnisse bekommen eigene Nummern. | M10 | Regeln mit MUSS und DARF im selben Satz, an denen sich „an jeder Regel genau einmal“ nicht eindeutig prüfen lässt |
| E5 | Wo das Werkzeug von C43 abweicht, folgt der Text C43 und nennt bei der Regel, was das Werkzeug meldet und wie man trotzdem besteht. | M10 | Den Text an das Werkzeug anpassen, dann widerspräche er Claudes Festlegungen |
| E6 | Ob Einträge aus dem Aufbau fehlen oder weitere Einträge ganz oben liegen dürfen, bleibt ohne Regel, und das Dokument rät nur, den Aufbau vollständig anzulegen. | M5 | Ein Verbot weiterer Einträge, das niemand festgelegt hat |
| E7 | Die Beispielordner enthalten nur erfundene, unpersönliche Notizen und einfarbige Platzhalterbilder, unabhängig vom Ordner des Prototyps. | M3 | Notizen aus `ergebnisse/gehirn-prototyp/gedaechtnis/` kopieren, wo ein anderer Thread schreibt |
| E8 | `beispiele.py` baut die Ordner nur an einen neuen Ort und vergleicht sonst, statt vorhandene Ordner zu überschreiben. | M11 | Bauen mit Überschreiben, das Dateien löscht |
| E9 | Wo v0 und die Festlegungen schweigen und sonst offen bliebe, was gilt, übernimmt dieser Text die Lesart des Werkzeugs und kennzeichnet sie bei der Regel als „abgeleitet aus dem Werkzeug“ (R1, R2, R8, R9, R11, R13, R14, R16, R20, R23 bis R26, R30, R31, R33). | M10 | Diese Punkte offen lassen, dann gälte für denselben Ordner je nach Programm etwas anderes |
| E10 | Jede Regel prüft nur ihren Teil. Schreibweise (R10, R13, R14, R18) und Inhalt (R9, R15, R16, R19) sind getrennte Regeln, und wer eine andere Regel voraussetzt, sagt „Gilt für …“. | M10 | Überlappende Regeln wie in der ersten Fassung, in der ein falscher Zeitpunkt im Dateinamen R10 und R15 zugleich brach |
| E11 | R19a (SOLL) hält Leerraum vom Anfang und von den Zeilenenden des Textes einer Quelle ohne Original fern, damit beide Lesarten von C43, Punkt 1, dieselbe Prüfsumme ergeben. Sie trägt einen Buchstaben, damit alle anderen Nummern bleiben. | M4 | R19a als Teil von R19 mit zwei Schlüsselwörtern (gegen E4), oder alle folgenden Regeln neu nummerieren, obwohl die Prüfungen die alten Nummern nennen |
| E12 | Eine Quelle ist jede Datei auf `.md` ohne `.original.` im Namen in einem Monatsordner, so wie das Werkzeug es liest. Ein Original mit der Endung `.md` braucht deshalb `.original.` im Namen. | M10 | Eine eigene MUSS-Regel für `.md`-Originale, die sich mit R10 und R11 überschnitte |
| E13 | Das Protokoll wird nur verlängert, vorhandene Zeilen bleiben (R32), wie die Architektur es für alle Schreiber vorsieht. | M3 | Vorhandene Zeilen berichtigen, dann zeigt das Protokoll nicht mehr verlässlich, was geschah |
| E14 | Jeder Bruch in `beispiel-scheitert` ist von außen gelegt, ändert keine vorhandene Quelle und lässt sich allein auf `beispiel-besteht` anwenden. Der Ordner `13` enthält nur eine Textdatei, die Prüfsumme zu R19 war von Anfang an falsch, und der Suchindex ist aus den Quellen berechnet. | M11 | Brüche, die nebenbei R9, R22, R27 oder R32 berühren, wie in der ersten Fassung |
| E15 | Ein Original, das als Link aus dem Ordner hinaus zeigt oder einen festen Pfad nennt, verletzt nur R36, wie bei R1; ein Link im Ordner bleibt ein Bruch von R20. | M10 | R20 und R36 zugleich, dann träfe ein Fehler zwei Regeln (gegen E10); oder jedes Original, das ein Link ist, nur unter R36, dann wäre ein Link im Ordner als Original erlaubt, obwohl R20 eine gewöhnliche Datei verlangt |
| E16 | Für R7 und R27 gibt `beispiele.py` nur ein Indiz aus, und ein beim Lesen gefälltes Urteil über genau diesen Text (in `beispiele.py`, `URTEILE`, und in Abschnitt 14) entscheidet, ob die Regel verletzt ist. | M10 | Die Heuristik „kein Verweis“ weiter als Beweis zählen, die eine Seite mit nur „Siehe auch“ fälschlich als Bruch meldet, oder sie um eine Erkennung von Querverweisen erweitern, die wieder nur rät |
| E17 | Eine Lücke in der Reihe `-2`, `-3` ist nach R17 auch dann erlaubt, wenn die fehlende Quelle nicht im Papierkorb liegt, weil C43, Punkt 6, den Papierkorb als Grund nennt und nicht als Bedingung. | M4 | Die Lücke nur erlauben, solange die fehlende Quelle im Papierkorb liegt; dann würde ein Ordner ungültig, sobald die Nachtschicht sie nach 30 Tagen endgültig entfernt |
| E18 | Ein symbolischer Link in `quellen/` oder in einem Jahres- oder Monatsordner fällt allein unter R36, auch wenn er nach seinem Namen kein Jahres- oder Monatsordner ist, so wie das Werkzeug ihn liest. | M10 | Den Link auch unter R8 zählen; dann träfe ein Link nach draußen R8 und R36 zugleich (gegen E10), und ein Link im Ordner wäre ein Bruch, den das Werkzeug nur als Hinweis meldet |
| E19 | Eine Quelle im Papierkorb ist eine Datei auf `.md` ohne `.original.` im Namen, in UTF-8, mit einem Kopf, der die id nennt (R26), so wie das Werkzeug sie erkennt. Ein Original ist auch im Papierkorb keine Quelle. | M10 | Jede Datei im Papierkorb mit einer id im Kopf zählen, auch ein Original; dann hielte im Papierkorb ein Original einen Verweis am Leben, das in `quellen/` nach Abschnitt 3 keine Quelle ist |
| E20 | Von R33 ausgenommen ist nur eine Datei, die genau `.DS_Store` heißt. | M10 | Jede Datei, deren Name auf `.DS_Store` endet; dann entginge eine Datei wie `notiz.DS_Store` der Prüfung auf UTF-8, obwohl macOS nur die eine Datei anlegt |
| E21 | Entscheidung von Platz A: Der Hilfsprüfer `regeln_nach_text` in `beispiele.py` prüft nur die Brüche aus `beispiel-scheitert` und den Spielarten und dass `beispiel-besteht` keinen davon enthält. Für alles andere gilt allein der Text (Abschnitt 14). | M8 | Den Hilfsprüfer zu einer vollständigen zweiten Umsetzung ausbauen, die in drei Prüfrunden des zweiten Anbieters jedes Mal neue Randfälle hatte und den Text ein zweites Mal führt |
