---
type: Frage
title: Bruecke zu NetResearch - was in welche Richtung uebertragbar ist
description: Analyse 2026-11-10 aus dem Lesen von Wiki und Code - was NetResearch von hier uebernimmt (Fovea, Phasen-Code, Wiki-Disziplin), was von dort hierher passt (Bibliotheks-Verwaltung, schnelle Gewichte, Orakel-Messlatte), der Stufenplan fuer implantierte Netze und Vorschlaege zum Reduzieren auf Foveas und Latent-Kommandos. Nichts davon ist hier gemessen.
tags: [architektur, netresearch, fovea, reduktion, benchmark]
status: draft
evidenz: vermutung
ebene: code
generated: { by: claude/fable-5.2, at: 2026-11-10T12:00:00Z }
sources:
  - id: auftrag
    resource: "Nutzerauftrag 2026-11-10: Projekt ansehen - was uebernehmen, was abgeben, Netze implantieren und die Aufgaben als End-Benchmark; Projekt reduzieren, Wahrnehmung nur ueber Fovea(s); Ziel: Roboter, der Ziele als Latent-Kommandos annimmt, spaeter von einem LLM gesteuert"
    title: Auftrag
  - id: netresearch
    resource: "../NetResearch (github.com/schmiereck/net_research): STAND.md, PLAN_TRAINER.md, AGENDA.md, Stand c2c5fd0"
    title: NetResearch, Stand der Forschung
  - id: gelesen
    resource: "wiki/ziel.md, mechanismen/act23-modullandschaft.md, mechanismen/fovea-und-blick.md, fragen/offene-faeden-act23.md, fragen/perceive-all-abloesen.md, fragen/stetige-adressierung.md, fragen/dream-rsi-fovea.md, fragen/dream-rsi-servosteuerung.md, befunde/generalisierung-relation-zielart.md, befunde/selbstaneignung-stockt.md, befunde/d0b-fovea-portaudit.md; Code pc_act18.py (HexFovea)"
    title: Gelesene Seiten und Code
---

# Einordnung

Diese Seite ist eine Einschaetzung aus dem Lesen. **Hier ist nichts gebaut und nichts gemessen.**
Zahlen aus NetResearch sind dort gemessen (isolierte Aufgaben, also hoechstens `pruefstand` in der
Zaehlung dieses Wikis) und sagen nach der [Pruefstandsfalle](/mechanismen/pruefstandsfalle.md)
keinen act23-Lauf vorher.

NetResearch in einem Absatz: eine Benchmark-Plattform, in der jede Aufgabe ein Bild 16x16x3 als
Eingabe und 64 Ausgaben hat, alle Netze etwa 100k Parameter. Schwerpunkte sind Gedaechtnis-
Architekturen und schnelles Nachlernen ohne Vergessen ("Bibliothek" aus Saetzen schneller Gewichte
auf einem eingefrorenen Netz, Auswahl per Fehlervergleich).

# Von hier nach NetResearch

* **Fovea.** NetResearch hat gemessen, dass alle Netze scheitern, wenn sich die Figur in einem
  festen Bild bewegt, und dieselbe Welt loesen, wenn das Bild auf die Figur zentriert ist. Der
  gelernte Blick von hier ([Fovea und Blick](/mechanismen/fovea-und-blick.md)) ist die allgemeine
  Antwort darauf.
* **Phasen-Code.** Das RoPE-Ziel ist hier 18x dichter und ~7x genauer gemessen. In NetResearch
  scheitert die lokale Lernregel an Servo-Kalibrierungen mit Vorzeichen und Versatz, weil der
  Bit-Code dafuer Uebertraege braucht; in einem Phasen-Code waeren das Drehung und Konjugation.
* **Wiki-Disziplin.** `evidenz` / `ebene`, die Liste "ausdruecklich geschlossen", ehrliche Negative.
* **Relation x Zielart** als Muster fuer Generalisierungstests
  ([Befund](/befunde/generalisierung-relation-zielart.md)).

# Von NetResearch nach hier

* **Verwaltung des Klassen-Lebenszyklus.** Der Engpass hier
  ([Selbst-Aneignung stockt](/befunde/selbstaneignung-stockt.md)) ist ein Verwaltungsproblem:
  geborene Klassen verhungern. Die Bibliothek dort verwaltet Eintraege fast auf Orakel-Niveau mit
  vier Bausteinen: Arbeitspuffer fuer junge Eintraege (ein junger Eintrag verdraengt nie einen
  reifen), Verdraengung nur nach bestaetigter Nutzung, Konsistenztest gegen schaedliches Teilen,
  Abspalten bei schleichender Veraenderung. Uebertragbar ist das Konzept, nicht der Code.
  Beruehrt [stetige Adressierung](/fragen/stetige-adressierung.md): faellt die Benennung weg,
  faellt auch der Lebenszyklus weg.
* **Schnelle Gewichte mit Kontext** statt Nachtrainieren je Episode. Eine Kopf-Regel zweiter
  Ordnung (rekursive kleinste Quadrate) lernt dort in einem Durchgang aus wenigen hundert
  Beispielen und vergisst mit Kontext nichts. Kandidaten hier: Koepfe auf Objekt-Latents, das
  Koerpermodell (schon linear in Merkmalen).
* **Orakel als Messlatte je Mechanismus**: trennt, ob eine Luecke am Verwalten oder am Lernen
  liegt. Hier koennte es Lieferquote und Aneignung trennen.
* **Notizblock-Gedaechtnis** (wenige Werte je Modul, `m <- mult*m + add`) fuer Objekt-Belief
  unter Verdeckung.

# Netze implantieren, Roboter als End-Benchmark

Zulaessig nach [Regel "lernendes Netz"](/entscheidungen/lernendes-netz-statt-pc-cvnn.md), Weg
nach [Expertenpfade](/entscheidungen/architektur-evolution-expertenpfad.md). Die Fovea hat 16x16
Zellen, der NetResearch-Eingang ist 16x16x3.

| Stufe | Inhalt | braucht |
|---|---|---|
| a | Fovea-Bilder und Etiketten exportieren, in NetResearch als Aufgabe einhaengen (Blick zentrieren, Hand zum Objekt) | Export-Skript hier, kein MuJoCo dort |
| b | MuJoCo-Welt als Regelkreis-Aufgabe, Teacher als Experte (beide Projekte nutzen DAgger) | MuJoCo-Anbindung dort |
| c | End-Benchmark: Lieferquote auf zurueckgehaltenen Relation-x-Zielart-Zellen, gepaart | act23-ab |

Stand 2026-11-10: Stufe a laeuft (`src/pc_cvnn/export_netresearch.py`). Gemessen wurde in NetResearch,
nicht hier; Zahlen und Protokoll stehen dort in `STAND.md` und `PLAN_TRAINER.md`. Kurz: Blick auf
den Wuerfel zentrieren gelingt (0.93-1.00), Hand-zum-Objekt nicht (um 0.10). Ein Zielobjekt laesst
sich per Kommando (Farbe) oder per Bild des Objekts vorgeben. Gleichfarbige Koerper verschiedener
Form findet kein Netz in einem Blick (0.05-0.09); mit Nacheinander-Anschauen und Gedaechtnis
waehlt ein Attention-Speicher in 82 % den richtigen (nie gesehene Form: 56 %). Das sind
Pruefstandswerte auf exportierten Bildern und sagen einen act23-Lauf nicht vorher.

Stand 2026-11-15: ein erster Regelkreis, ohne MuJoCo in NetResearch. Der Export speichert mit `--images`
das ganze Kamerabild der Suchszenen (`img`, `big`); NetResearch tastet die Fovea an jedem Blickpunkt selbst
neu ab (Kopie der Geometrie von `hex_sample` / `fine_sample`, bitgenau gegen die exportierten Bilder
geprueft). Der Blickschritt des Netzes wird ausgefuehrt, das naechste Bild kommt vom neuen Blickpunkt. Das
deckt nur die Blickschleife auf einer stehenden Szene ab (kein Arm, keine Physik); Stufe b im Sinn der
Tabelle bleibt offen. Befund vom Pruefstand: Netze, die im Einzelschritt in 94-96 % hoechstens eine Zelle
neben dem gesuchten Koerper landen, springen im naechsten Schritt wieder weg (nach 4 Schritten 57-88 %),
weil das Ziel in den exportierten Szenen nie in der Bildmitte liegt. Die Geometrie erlaubt 100 % nach zwei
wahren Schritten; ein wahrer Schritt allein trifft die Mittelzelle nur in 67 %, weil die Zellen ab 5 Zellen
neben der Mitte groeber sind. Folge fuer den Export: Szenen mit dem Ziel in und nahe der Mitte fehlen.
Nachtrag am selben Tag: mit der Export-Variante `gazeshapeu` (Ziel 0-5 Zellen von der Mitte) zur Haelfte im
Training bleiben die Netze auf dem Koerper (90-95 % nach 4 Schritten, hoechstens eine Zelle daneben). Die
Schleife korrigiert aber nichts: wer nach dem ersten Schritt auf dem falschen Koerper sitzt, bleibt dort, und
die letzte Zelle Abstand wird nicht nachgefuehrt. Pruefstand, keine act23-Aussage.
Zweiter Nachtrag am selben Tag: mit Training auf Blickfolgen (4 Bilder entlang eines Blicklaufs, verrauschter
Lehrer) wird die letzte Zelle oefter nachgefuehrt (Ziel in der Mittelzelle nach 4 Schritten bis 75 % statt
69 %), der falsche Koerper wird weiter nicht verlassen. Netze mit Gedaechtnis ueber die Schritte sind nicht
besser als ein CNN ohne; sie benutzen den Zustand nur als Schrittzaehler. Pruefstand, keine act23-Aussage.
Dritter Nachtrag am selben Tag: wird die Vorlage nur einmal vor dem Lauf gezeigt, brauchen die Netze ein
Gedaechtnis (ohne: 32 % statt bis 93 %). Wer die Loesung im Training findet, verliert durch das Merken nichts;
aber nicht jeder Trainingslauf findet sie (je nach Netz 3 bis 6 von 6 Laeufen). Pruefstand, keine act23-Aussage.
Nachtrag 2026-11-17: die Laeufe, die die Loesung nicht fanden, scheiterten am Eingang, nicht am Gedaechtnis: der
Vorlagen-Encoder endete in einem tanh, der frueh im Training saettigte und dann fuer jede Vorlage dasselbe
ausgab. Ohne den tanh loesen alle Laeufe der Gitter-Netze (85-91 % nach 4 Schritten ohne sichtbare Vorlage).
Lehre fuer Eingangs-Bausteine: ein begrenzender Ausgang kann eine Sackgasse sein. Pruefstand, keine act23-Aussage.
Nachtrag 2026-11-17 (2): schwerere Stufe mit zwei Zielen nacheinander (beide Vorlagen nur vor dem Lauf, 3 Schritte
zu A, dann 3 zu B). Die Gitter-Netze behalten beide Formen in Reihenfolge (beide Ziele getroffen: layer_s 72 %,
hier_s 55 %), Transformer mit Gedaechtnis (attnmem, vitmem) meist nur Zufall. Diese Stufe trennt die Bauarten
deutlich staerker als die mit einem Ziel. Pruefstand, keine act23-Aussage.
Nachtrag 2026-11-18: drei Ziele nacheinander, auch Rueckkehr zum ersten (A, B, A), damit das letzte Ziel
nicht per Ausschluss zu finden ist. Alle drei getroffen: layer_s 44 %, aber je Trainingslauf 18-61 %; ein Lauf
von drei findet nur das erste Ziel sicher. Die Stufe ist fuer die bisherige Trainingslaenge zu steil, die
Zuverlaessigkeit je Lauf wird zur wichtigeren Groesse. Pruefstand, keine act23-Aussage.
Nachtrag 2026-11-18 (2): mit doppelter Trainingslaenge loest das Gitter mit Notizblock (layer_s_sp4) alle drei
Laeufe (alle drei Ziele 71-75 %), layer_s ohne Notizblock wieder nur zwei von drei, nun ein anderer Lauf. Auf
dieser Stufe entscheidet die Trainingslaenge ueber die Rangfolge. Pruefstand, keine act23-Aussage.
Nachtrag 2026-11-18 (3): mit sechs Laeufen je Netz: layer_s_sp4 6 von 6, layer_s 3 von 6 (deutlicher Hinweis,
p = 0,09). Gescheiterte Laeufe behalten nur das erste Ziel. Die Bauart sagt hier vorher, ob ein Netz beim Training
verlaesslich ankommt, kaum wie gut es dann ist. Pruefstand, keine act23-Aussage.
Nachtrag 2026-11-18 (4): Die gescheiterten Laeufe merken sich alle drei Ziele zunaechst richtig, verlieren das
zweite und dritte aber in den ersten Schritten, sobald echte Kamerabilder kommen: die laufende Eingabe verdraengt
das Gemerkte. Lehre fuer Auftraege an den Roboter: Ein Gedaechtnis, das Auftraege ueber den Beginn der Bewegung
hinweg halten soll, muss gegen die laufende Wahrnehmung geschuetzt sein. Pruefstand, keine act23-Aussage.

Nachtrag 2026-11-19: Erster Test von Stufe b, siehe [NetResearch-Netze live im Simulator](/befunde/netresearch-live-blickschleife.md).
Die Netze steuern den Blick live in MuJoCo; mit ruhendem Arm wie im Pruefstand, die Rangfolge haelt auch mit
bewegtem Arm, der Arm im Bild kostet aber 13-28 %. Kinematischer Arm, keine act23-Aussage.

Nachtrag 2026-11-30: Neue Export-Aufgabe `reachseq` fuer NetResearch Phase F am Arm (Weltmodell und Bewertung im
Latent fuer "Hand zum Wuerfel"). Der Blick ruht auf dem roten Wuerfel, der Greifpunkt startet 4-10 cm daneben in 5 cm
Hoehe und macht 8 kinematische Schritte in der Tischebene (bleiben oder 1,5 cm in eine von 8 Richtungen, ueber
`reach_kinematic`, ohne Physik); halb zufaellig, halb Richtung Wuerfel. Je Bild die Zelle der Hand und der Versatz zum
Wuerfel, nur als Etikett. Die Aktionen sind so gewaehlt, dass dieser Arm sie spaeter live ausfuehren kann. Kein
act23-Lauf, kein Lernzustand beruehrt; nichts gemessen.
Nachtrag 2026-11-30 (2): Live-Test (`src/pc_cvnn/netresearch_live_arm.py` gegen NetResearch
`scripts/policy_server.py`, 200 frische Szenen wie `reachseq`, 10 Schritte): Ein Spieler, der im Latent eines
eingefrorenen NetResearch-Netzes mit einem gelernten Weltmodell drei Schritte vorausschaut, bringt die Hand in 97,5 %
der Szenen ueber den Wuerfel (ein Schritt Vorausschau 90 %); das wache Netz allein 99,5 %, die Richtung aus dem
wahren Versatz 99,5 %, zufaellig 1,5 %. Pruefstand-Messung (kinematisch), sagt keinen act23-Lauf vorher.
Nachtrag 2026-12-01: Nie geuebte Seite (NetResearch LOGBUCH R3-R3d): Das wache Netz uebt nur mit der Hand rechts vom
Wuerfel. Live mit Start links kommt es zu 27-43 % an. Ein Planer im Latent kommt zu 98-100 % an, wenn Weltmodell und
Erfolgs-Erkennung aus Bewegungen beider Seiten stammen und der Wert im Schlaf aus Traeumen gelernt ist; fehlt die
Erfolgs-Erkennung links, bleibt er 3 cm vor dem Ziel stehen (40 %). Fuer act23 als Hinweis: aufgabenfreies Bewegen mit
Erfolgs-Ereignissen plus Planen im Latent deckt Lagen ab, in denen eine eingeuebte Fertigkeit fehlt. Nicht in act23
gemessen.

Nachtrag 2026-12-01 (NetResearch LOGBUCH R4): Dasselbe aus reinem Zufalls-Bewegen (neue Export-Aufgabe `reachrand`,
jede Aktion zufaellig; nur 2,7 % der Folgen treffen den Wuerfel statt 48 %): Der Planer kommt auf der nie geuebten
Seite live zu 93-97 % an, aber nur mit dem im Schlaf aus Traeumen gelernten Wert; der Monte-Carlo-Wert der
Zufalls-Bewegung traegt dort kaum (36-81 %). Nicht in act23 gemessen.

Nachtrag 2026-12-01 (NetResearch LOGBUCH R5, Live-Test mit `netresearch_live_arm.py --side-balance --kinds random
expert wake`): Der Planer wird im Schlaf in einen schnellen wachen Kopf uebertragen (er beschriftet 30 000 Zustaende,
der Kopf lernt sie; zur Laufzeit keine Suche). Auf der nie geuebten Seite kommt der Kopf live zu 84-95 % an (Planer
93-97 %, einseitig geuebtes Netz 27-32 %), auch wenn die Zustaende nur im Latent getraeumt sind (84-94 %). Keine
Aenderung am Roboter-Code, nicht in act23 gemessen.

Nachtrag 2026-12-01 (NetResearch LOGBUCH R6, `netresearch_live_arm.py` neu mit `--record` und `--eps`, Commit
00d8c19): Tag und Nacht im Wechsel. Am Tag handelt der schnelle Kopf selbst mit 30 % Zufall in 2000 Szenen; Bilder,
eigene Aktionen und Erfolg werden im reachseq-Format aufgezeichnet (`data/robot/r6day_s*_d*.npz` im Share). Nachts
lernt NetResearch daraus neu und uebertraegt den Planer in den Kopf. Auf der nie geuebten Seite live: 20-27 % vor
der ersten Erfahrung, 91-92 % nach einer Nacht, 97-100 % ab der zweiten; die geuebte Seite bleibt bei 96-100 %. Nicht
in act23 gemessen, kein Lernzustand beruehrt.

Nachtrag 2026-12-01 (NetResearch LOGBUCH K-A, `netresearch_live_arm.py --table`): Ein bewiesenes ProveNet-Programm
(Wahrheitstabelle Zellen-Code -> Schritt, nur aus der geuebten Seite synthetisiert) steuert den Arm live. Mit wahren
Zellen 91 % / 65 % (geuebte / nie geuebte Seite), mit der Hand-Zelle, die das eingefrorene NetResearch-Netz aus der
Fovea liest, 90 % / 59 %. Kein act23, kein Lernzustand beruehrt.

Nachtrag 2026-12-02 (NetResearch LOGBUCH K-A v1, `netresearch_live_arm.py --table`, keine Code-Aenderung): ProveNet
hat die Tabelle diesmal nur aus der eigenen Tageserfahrung von R6 synthetisiert (Zellen, eigene Aktion, Erfolgsbit,
kein Experte). Live mit wahren Zellen 97 % / 96 % (geuebte / nie geuebte Seite), mit der vom NetResearch-Netz
gelesenen Hand-Zelle 98 % / 91 %; schon aus Tag 1 allein 94 % / 91 %. Kein act23, kein Lernzustand beruehrt.

Nachtrag 2026-12-02 (NetResearch LOGBUCH K1 am Arm, `netresearch_live_arm.py --table`, keine Code-Aenderung hier;
NetResearch-Server mit `--cells-net`): Neue, laenger trainierte NetResearch-Netze schreiben die Hand-Zelle (exakt
73 % statt 66 % der Bilder). Live mit derselben ProveNet-Tabelle aber nicht besser: 96-98 % / 89 % (geuebte / nie
geuebte Seite) gegen 98 % / 91 % mit dem alten Netz und 97 % / 96 % mit wahren Zellen. Die Zelle ist im
16x16-Bild offenbar nicht eindeutig zu sehen. Kein act23, kein Lernzustand beruehrt.

Nachtrag 2026-12-02 (NetResearch LOGBUCH K-A v2, `netresearch_live_arm.py --table`, keine Code-Aenderung hier):
ProveNet-Tabellen, die nur auf den von NetResearch geschriebenen Zellen synthetisiert sind, steuern den Arm mit
diesen Zellen zu 98-99 % / 91 % (geuebte / nie geuebte Seite), mit wahren Zellen zu 97-98 % / 96 %. Die Luecke liegt
im groben Zellen-Code selbst. Kein act23, kein Lernzustand beruehrt.

Nachtrag 2026-12-02 (NetResearch K-A v3, Code-Aenderung): `netresearch_live_arm.py` hat den Spieler `tablenet_ctx`.
Er bildet den 16-Bit-Code fuer die ProveNet-Tabelle mit Zeitkontext: Die oberen 8 Bit tragen statt der immer gleichen
Wuerfel-Zelle die vorige gelesene Hand-Zelle. Noch nicht gemessen. Kein act23, kein Lernzustand beruehrt.
Gemessen 2026-12-02 (NetResearch LOGBUCH K-A v3): 98 % / 90 % (geuebte / nie geuebte Seite), ohne Zeitkontext
98 % / 91 %. Der Zeitkontext hilft nicht.

Nachtrag 2026-12-02 (NetResearch K2, Code-Aenderung): Spieler `tablecode` in `netresearch_live_arm.py`. Der Code
fuer die ProveNet-Tabelle hat keine vorgegebene Bedeutung mehr, ein NetResearch-Netz schreibt ihn frei
(NetResearch-Server `--code-net`, op `arm_code`). Bisher nur ein Rauchtest mit 4 Szenen. Kein act23, kein
Lernzustand beruehrt.
Gemessen 2026-12-02 (NetResearch LOGBUCH K2.1): Auf dem frei gelernten 8- oder 16-Bit-Code steuern bewiesene
ProveNet-Entscheidungsbaeume (49-97 Byte) den Arm zu 97-98 % / 96-98 % (geuebte / nie geuebte Seite). Der Abstand
am Ende betraegt 0,6 cm, besser als mit der festen Hand-Zelle, selbst mit wahren Zellen (96 %, 0,96 cm).

# Reduzieren: Vorschlaege, ungeprueft

Kernpfad: Fovea(s) -> Objekt-Vektor -> Ziel-Latent mit Relation als Phasendrehung -> Policy ->
Servo. Das Kommando waere (Objekt-Vektor, Relation, Ziel-Vektor); ein LLM braucht dann nur ein
kleines Woerterbuch auf diese Vektoren.

* **Streichkandidaten**: die nicht verdrahteten Module (`motor.py`, `planner_chain.py`,
  `obstacle*.py`, `wrist.py`, `object_orientation.py`), der gemessen negative `LatentAttractor`,
  das doppelte `src/pc` neben `src/pc_cvnn`, die Alt-Phasen im Wurzelverzeichnis, entschiedene
  A/B-Schalter.
* **Mehrere Foveas statt `perceive_all`**: eine weite fuer das Wo, eine feine fuer das Was, eine,
  die der Hand per Propriozeption folgt. Die dritte lieferte das Handbild, das in
  [D0b](/befunde/d0b-fovea-portaudit.md) fehlte. Der Ort kaeme aus Blickrichtung und
  Propriozeption statt aus der Homographie.
* **Aufloesung**: F24/F32 brachten nichts, weil nur Peripherie dazukam. Feiner abtasten bei
  gleicher Zellzahl oder eine zweite Fovea ist der andere Weg; das ist keine Wiederholung des
  geschlossenen Versuchs, aber auch nicht belegt.
  Nachtrag 2026-11-13, gemessen in NetResearch am Export (`shapeview`, `shapeedge`; Pruefstand, sagt
  keinen act23-Lauf vorher): Liegt der Blick auf dem Koerper, erkennen 100k-Netze die Form (5 Klassen)
  schon mit der heutigen Fovea zu 93-99 %; doppelt so dichte Abtastung desselben Blickfelds
  (32 x 32, drei gelernte Schichten davor) bringt dort 98-100 %. Liegt der Koerper irgendwo im
  Blickfeld, faellt die heutige Fovea auf 55-62 %, die doppelt dichte haelt 65-77 %; in den zwei
  aeusseren, groben Ringen sinken beide (43-55 % gegen 54-72 %). Die dichtere Abtastung lohnt also
  abseits der Mitte, nicht auf dem angeblickten Koerper.
* **Erfolgsmass** wie in [perceive_all abloesen](/fragen/perceive-all-abloesen.md): gleiche
  Lieferquote mit weniger Geruest.

# Verwandt

* [Projektziel](/ziel.md)
* [Dream-RSI: Fovea](/fragen/dream-rsi-fovea.md), [Dream-RSI: Servosteuerung](/fragen/dream-rsi-servosteuerung.md)
