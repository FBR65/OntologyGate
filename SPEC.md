# SPEC: OntologyGate — Sinnschicht vor dem Werkzeug-Gate

Status: Vorschlag, nicht freigegeben. Gebaut: ST1 bis ST6 (EVIDENCE/ST1.md bis ST6.md); offen: Freigabe, R15-Anker-Test, Flake.
Revision: 13 · Datum: 2026-12-31 · Projekt: `~/projects/OntologyGate` · Lizenz: MIT

Prüfung: Runde 1 auf Revision 1, Bericht `SPEC-2026-12-30-fassung1.md` (7 Major, 6 Nit);
eingearbeitet in Revision 2. Runde 2 auf Revision 3, Bericht `SPEC-2026-12-30-fassung3.md`
(2 Major, 4 Nit); eingearbeitet in Revision 4. Runde 3 auf Revision 4, Bericht
`SPEC-2026-12-30-fassung4.md` (0 Major, 4 Nit); eingearbeitet in Revision 5. Runde 5 auf
Revision 11, Bericht `SPEC-2026-12-30-fassung5.md` (2 Major, 5 Nit); eingearbeitet in
Revision 12. Trend der Majors: 7, 2, 0, 2. Die Revisionen 6 bis 10 (Umsetzung ST1 bis ST5,
E6) und Revision 11 (E7) sind nicht im Ganzen geprüft; geprüft wurde auf Revision 11
jeweils der neue Abschnitt §9.9 und die Stellen, die er berührt.

Grundlage: der Artikel von Plaban Nayak (Q1) für die Sinnschicht und das System
FinLens, und ToolGateHouse in Revision 23 (Q2) als Basis-Gate. Diese SPEC beschreibt
die Verbindung beider Systeme und den Aufbau des Artikel-Systems. Sie ändert die
Basis nur an den Stellen, die §8.3 nennt; die Basis bekommt dafür Revision 24.

## 0. In einfacher Sprache: was das System tut

ToolGateHouse prüft, ob ein Agent ein Werkzeug aufrufen darf. Es weiß aber nicht, was
die Werkzeuge bedeuten. Der Artikel beschreibt eine zweite Schicht: Begriffe,
Definitionen, Regeln und Belege. Ein Agent soll wissen, was "Netto-Ausgabe" heißt,
und ein Mensch soll sehen, woher eine Zahl kommt.

OntologyGate verbindet beide. Jedes Werkzeug, das eine geprüfte Definition trägt,
bekommt eine geprüfte Termliste. Vor dem Aufruf prüft ein Sinnprüfer die Terme. Nach
dem Aufruf liefert das Werkzeug einen Beleg: welche Definition, welcher Wert, welche
Quelle. Der Kern schreibt den Beleg in die Kette. Nach der Antwort prüft ein
Kommando, ob jede große Zahl der Antwort einen Beleg hat.

Im Alltag: Ein Billing-Agent soll "aktive Kunden" abfragen. Die Abfrage liefert 700.
Der zertifizierte Begriff sagt "aktive Kunden = laufende Verträge heute", und der
Beleg sagt 234. Der Mensch sieht auf der Freigabeseite die Definition, die Quelle und
die Zahl. Die Antwort mit 700 bekommt einen Befund "unbelegt".

## 1. Problem

Ein Gate, das nur Rechte prüft, lässt jede fachlich falsche Handlung durch, solange
sie erlaubt ist. Der Artikel nennt zwei Fälle:

- Ein Agent summiert alle Lastschriften und nennt 127.924,75 ₹, wo 62.925,75 ₹ richtig
  sind. Der Unterschied sind drei Entscheidungen, die nirgends aufgeschrieben waren.
- "Aktive Kunden" über ein `is_active`-Feld ergibt 700; laufende Verträge ergeben 234
  (Q1, §"The same failure in analytics").

ToolGateHouse kann das nicht erkennen: seine Policy hat Regeln für Pfade, Hosts und
Domänen und sonst nichts (Q2, Abschnitt 7.2). Der Artikel wiederum kann keine Rechte prüfen: sein
Gate ist ein Funktionsaufruf im Agentenprozess, und er sagt selbst, dass Autorisierung
besser in eine Policy-Engine gehört (Q1, §"When is an ontology worth it?").

Beide Schichten brauchen einander. Ohne Verbindung hat der Betreiber zwei Wahrheiten:
eine Policy-Datei mit Hashes und eine Begriffsliste ohne Hash.

## 2. Ziele

| ID | Ziel |
|---|---|
| Z1 | Jede bestätigte Policy kann je Werkzeug eine Termliste tragen. Die Bestätigung bindet die Terme als Hashes. |
| Z2 | Ein Sinnprüfer läuft im selben Prüfpunkt wie die Policy, vor der Ausführung, und kann nur zusätzlich abweisen. |
| Z3 | Ein Werkzeug liefert Belege statt nur Text. Der Kern schreibt sie in die Kette. |
| Z4 | Eine Antwortprüfung meldet Zahlen ohne Beleg. |
| Z5 | Die Freigabeseite zeigt Definition, Quelle und Beleg, damit ein Mensch mit Beweis freigibt. |
| Z6 | Entwürfe von Hand werden nie ohne Mensch zu Termen. |
| Z7 | Ohne Terme ruft der Kern keinen Sinnprüfer, und ein solcher Aufruf verhält sich im Prüfentscheid wie Revision 23. Der Basis-Testbestand bleibt bis auf Tests grün, die Rückgabeform oder Zeilenzahl je Aufruf prüfen; diese werden in ST1 gelistet und angepasst. |

## 3. Nicht-Ziele

| ID | Nicht-Ziel | Grund |
|---|---|---|
| NZ1 | Keine Fachregeln und keine Ontologie in dieser Fassung. | Der Zuschnitt ist die Mechanik der Verbindung. Ein Payment-Regelwerk wie im Artikel hat 14 SHACL-Regeln über 23 Methoden und 17 Länder; das ist ein eigener Auftrag mit eigenem Betreiberwissen. |
| NZ2 | Kein Reasoner und kein SHACL-Lauf im Kern. | Der Kern nutzt nur die Standardbibliothek und importiert weder `audit` noch `httpx` (Q2, Abschnitt 7.8 und 7.3). Eine zweite Regelsprache im Kern wäre eine neue Angriffsfläche und wäre nicht ohne Fachmodell prüfbar. |
| NZ3 | Keine automatische Zertifizierung. | Ein Entwurf aus einem Modell ist Fremdinhalt; nur `term confirm` durch einen Menschen zählt (Q1, §"Stage one"). |
| NZ4 | Keine Sandbox und kein Betrieb des System of Record. | Die Basis begrenzt Aufrufe, nicht die Rechte der Werkzeugserver (Q2, Abschnitt 3). Der Faktenleser liest nur. |
| NZ5 | Die Antwortprüfung blockiert keine Antwort. | Sie ist laut Artikel eine Heuristik und erkennt keine richtige Zahl mit falscher Beschriftung (Q1, §"Limits to know"). |
| NZ6 | Keine Ontologie-Entwürfe aus Schema und Abfragehistorie in dieser Fassung. | Das ist Auto Ontology selbst (Q1, §"Stage one"); diese Spec baut es nicht, und eine Anbindung gibt es nicht (E6). |

## 4. Begriffe

| Begriff | Bedeutung |
|---|---|
| Term | ein bestätigter Fachbegriff mit Definition und Quelle, in einer Termdatei |
| Termdatei | `terms/<name>.yaml`, eine Datei je Begriffsfamilie |
| Term-Hash | `term_sha256` über die Felder `{id, begriff, definition, quelle}` eines Terms |
| Sinnschicht | das System aus dem Artikel: Glossar, Ontologie, Wissensgraph, Gate, Belegung |
| Sinnprüfer | ein vom Betreiber gelieferter Aufruf, den der Kern vor der Ausführung fragt |
| Beleg | Datensatz zu einer Zahl: Begriff, Wert, Einheit, Zeitraum, Quelle |
| Belegzeile | Protokollzeile `evidence` mit Hash und Inhalt der Belege eines Aufrufs |
| Faktenleser | der Client, der Zustandswerte aus dem System of Record liest |
| Antwortprüfung | das Kommando `check-answer`, das Zahlen der Antwort mit Belegen vergleicht |
| Auto Ontology | Apache-2.0-Projekt von NVIDIA: Entwurf und Zertifizierung einer Bedeutungsschicht für Datenbanken |
| FinLens | das Beispielsystem des Artikels: PDF zu Tabelle, Agent mit Ontologie, drei Tore |
| Basis | ToolGateHouse in Revision 23 (Q2) |

## 5. Annahmen

| ID | Annahme | Wenn falsch |
|---|---|---|
| A1 | ToolGateHouse Revision 23 bleibt die Basis; die Erweiterung erscheint als deren Revision 24. | Ein eigenes Gate neben der Basis erzeugt zwei Prüfpunkte (ALT2) und ist abzulehnen. |
| A2 | Der Betreiber kann Termdateien auf dem Gateway-Rechner bearbeiten und bestätigen. | Ein Verwaltungsweg wäre eigener Umfang und eine zweite Angriffsfläche (Q2, Abschnitt 3). |
| A3 | Der Sinnprüfer wird als Modul in den Proxyprozess geladen und ist Python-Code des Betreibers (E5). | Ein eigener Dienst ist möglich; er kostet einen Start, ein Token und eine Ausfallart. |
| A4 | Die Werkzeuge liefern Belege im Format aus R12. | Ohne Belege läuft der Aufruf wie in Revision 23; die Antwortprüfung meldet jede Zahl. |
| A5 | Auto Ontology ist per MCP erreichbar und nur lesend angebunden (Q1, §"Using it, and securing it"). | Die Anbindung entfällt, weil es den Dienst nie geben wird (E6); Terme werden von Hand gepflegt (ALT5 bleibt). |
| A6 | Der Aufrufer meldet die Antwort selbst an `check-answer`. | Die Antwortprüfung bleibt ein Werkzeug in der Hand des Betreibers, kein Automatismus. |

## 6. Alternativen

| ID | Alternative | Warum abgelehnt |
|---|---|---|
| ALT1 | Ontologie und SHACL im Kern auswerten. | Der Kern müsste eine Reasoner-Bibliothek laden und eine zweite Regelsprache sprechen. Die Prüfbarkeit hinge an einem Fachmodell, das niemand geschrieben hat. Der Prüfer als eingehängter Aufruf erhält dieselbe Wirkung ohne Kernabhängigkeit. |
| ALT2 | Ein zweites Gateway vor den Proxy setzen, das die Bedeutung prüft. | Zwei Prüfpunkte, zwei Protokolle, zwei Budgets. Ein Aufruf, der am Proxy vorbei geht, umginge die Bedeutungsschicht; der Betreiber müsste beide Ketten vergleichen. Die Verbindung gehört in den einen Prüfpunkt (Q2, Abschnitt 2). |
| ALT3 | Die Definition als Volltext in die Policy schreiben. | Der Text wäre nicht gehasht und keine eigene Zertifizierung. Zwei Werkzeuge mit demselben Begriff hätten zwei Kopien, die auseinanderlaufen. Ein Term mit Hash ist eine Quelle, auf die die Policy verweist. |
| ALT4 | Belege in den Text von `result` schreiben. | `result` wird auf 200 Zeichen gekürzt und nicht redigiert (Q2, Abschnitt 7.6). Aus einem gekürzten Text lässt sich nicht zuverlässig prüfen und nicht redigieren. |
| ALT5 | Entwürfe aus Auto Ontology automatisch als Terme übernehmen. | Das Modell schriebe die Regeln. Die Basis lehnt das in ihrer Alternative ALT2 ab (Q2, Abschnitt 6); der Artikel ebenso: "Auto" deckt nur den Entwurf, ein Mensch zertifiziert (Q1, §"Stage one"). |
| ALT6 | Die Zahlprüfung im Werkzeug machen, das die Zahl liefert. | Das Werkzeug sieht die Antwort des Modells nicht. Ein Modell kann eine Zahl aus einem Abruf in einen anderen Zusammenhang schreiben; nur die Prüfung nach der Antwort sieht das. |
| ALT7 | Terme nur anzeigen, nicht prüfen. | Die Freigabeseite zeigte dann eine veraltete Definition, während der Aufruf mit ihr liefe. Ein Hinweis ohne Wirkung ist kein Gate. |

## 7. Aufbau des Systems im Artikel

### 7.1 Die vier Schichten

Der Artikel stapelt vier Schichten, weil keine allein etwas garantiert (Q1, §"Why guardrails come in layers").

| Schicht | Aufgabe | Technik | Was sie nicht kann |
|---|---|---|---|
| Glossar | menschliche Wörter auf Firmenbegriffe abbilden; "clawback" hat drei mögliche Bedeutungen | SKOS, als Nachschlagewerk `lookup_term` | nichts verbieten; ein unbekanntes Wort liefert "unknown term" |
| Ontologie | Arten, Regeln, Ableitung; was ein Kaufvorgang ist und wie er zur Bestellung wird | RDFS, OWL, SHACL, SPARQL | einen Kundendatensatz sehen |
| Wissensgraph | konkrete Fakten: Anfrage 100 wurde Bestellung 101, keine Rechnung vorhanden | Tripel, RDF oder Property Graph | Bedeutung festlegen; der Graph ist ein Schnappschuss |
| Gate | jeden Schreibaufruf vor der Ausführung prüfen, Entscheidung und Grund protokollieren | Code im Harness, kein LLM | eine Regel durchsetzen, die nicht geschrieben ist |

Der Artikel betont: OWL leitet ab und prüft nicht. Es nimmt an, dass eine fehlende
Tatsache unbekannt ist, und fügt gern Schlüsse hinzu. Für Ablehnung braucht man SHACL:
eine Form sagt, für welche Dinge sie gilt, was sie haben müssen, und welche Meldung
zurückgeht. Die Meldung muss den verletzten Grund nennen; ein bloßes "denied" erzeugt
Blindwiederholungen (Q1, §"The trap").

### 7.2 Die fünf Wirkpunkte

Der Artikel nennt fünf Stellen, an denen Bedeutung im Agenten wirkt, und sagt, dass
nur die letzten drei eine Garantie geben können (Q1, §"Where meaning can act inside your agent").

| Wirkpunkt | Wirkung | Garantie |
|---|---|---|
| Kontext | Fakten und Definitionen vor der Entscheidung ins Prompt, über schmale Lesewerkzeuge | nein |
| Werkzeug-Enumeration | erlaubte Werte einer Argumentliste kommen aus der Ontologie, nicht von Hand | nein |
| Pre-Tool-Gate | Aufruf vor der Ausführung prüfen, Ablehnung als Tool-Ergebnis mit Grund | ja, für geschriebene Regeln |
| Ergebnisprüfung | Antwort des Werkzeugs gegen Schemaprüfung und SHACL prüfen | ja, für geschriebene Regeln |
| Antwortprüfung | behauptete Aktionen und Zahlen gegen das eigene Protokoll vergleichen | ja, gegen das Protokoll |

Wichtig: Niemals gegen Fakten prüfen, die das Modell geliefert hat. Das Modell nennt
eine Kennung; Alter, Methode und Status liest der eigene Code (Q1, §"The rule that matters most").

### 7.3 Auto Ontology

Die Eigenschaften, die der Artikel nennt. Sie sind nicht gegen den Quellcode geprüft (Q1, §"NVIDIA Auto Ontology").

| Eigenschaft | Stand laut Artikel |
|---|---|
| Lizenz und Träger | Apache-2.0, Projekt von NVIDIA |
| Stellung | zwischen Datenplattformen, die bleiben, und den Agenten |
| Schnittstellen | Webanwendung auf Port 3000, MCP-Server auf Port 3003, REST-API, Export als YAML im Format Apache Ossie |
| Interne Ports | 3001 und 3002 vertrauen dem Gateway und werden nicht nach außen gegeben |
| Quellen | PostgreSQL, MySQL, Oracle, Databricks, Snowflake, ClickHouse, Trino, BigQuery, Kyuubi, HeavyDB, Fabric, DuckDB, SQLite, ODBC; keine Dokumente, keine PDFs |
| Stufe 1 | Entwurf aus Schema, Stichproben und Abfragehistorie; SQL prüft Joins; ein Mensch zertifiziert |
| Stufe 2 | Frage zu SQL: holen, testen, abgeben; bei erschöpftem Budget ein klares "kann ich nicht beantworten" |
| Wächter | Namen müssen im Katalog stehen, nur ein einzelnes SELECT, Zeitlimits, zertifizierte Einträge zuerst und markiert |
| Grenzen | ein Modell schreibt die SQL; Zertifizierung macht die richtige Abfrage wahrscheinlicher, nicht sicher; "Auto" gilt nur für den Entwurf |
| Messwerte | eine Umsatzfrage schlug etwa in einem von drei Fällen fehl, nach einem geprüften Beispiel jedes Mal richtig; bei 12 Fragen 10,3 richtige Antworten mit, 3,2 ohne; Minuten statt Sekunden; kleine Stichproben |
| Datenabfluss | Schema, Stichprobenwerte und Fragen gehen an den konfigurierten Modell-Endpunkt |

### 7.4 FinLens und die drei Tore

Das Beispielsystem des Artikels führt von PDFs zu geprüften Tabellen und dann zu
Antworten mit Belegen (Q1, §"Sample Implementation").

| Schritt | Inhalt |
|---|---|
| Identität | SHA-256 der Datei; dieselbe Datei zweimal ändert nichts; überlappende Zeiträume in Quarantäne |
| Lesen | Text und Tabellen je Seite aus dem PDF |
| Typ und Maskierung | Typ an Phrasen der Seite 1; E-Mail, PAN, Telefon und lange Kontonummern maskiert |
| Prüfung | Arithmetik: Anfangsbestand plus Haben minus Soll gleich Endbestand; bei Policen: Nummer, Prämie, Summe und jedes Zitat stehen in der PDF; ein Fehler quarantäniert die ganze Datei |
| Kategorisierung | feste Regeln, kein Modell: Ausgabe, Einnahme, Investment, Erstattung, eigene Umbuchung |
| Laden | alle Zeilen in einer Transaktion |
| Frageweg | Agent wählt Werkzeug; Zahlen über Auto Ontology; Wortlaut über Stichwortsuche; Antwort aus Werkzeugergebnissen; Zahlprüfung; rohe Werkzeugergebnisse neben der Antwort |
| Belegprotokoll | jede Werkzeugantwort wird protokolliert, damit die Anzeige die Rückgabe zeigt und nicht die Nacherzählung des Modells |

Der Artikel nennt drei Fehlerklassen, die die Tore abfangen: eine verlorene Zeile
fällt an der Arithmetik auf, ein nicht belegtes Zitat an der Quellenseite, ein
doppelter Import an der Identität.

### 7.5 Was die Sinnschicht zusagt und was nicht

- "100 %" gilt nur für die Regeln, die jemand geschrieben hat, für die Daten, die
  jemand geliefert hat, und für die Wege, die durch das Gate laufen.
- Eine falsche Regel wird perfekt durchgesetzt. Ein ungegateter API-Pfad wird nicht
  durchgesetzt.
- Gültig ist nicht gemeint: eine blockierte Konbini-Zahlung weicht auf eine
  Einmalzahlung aus, die jede Regel besteht (Q1, §"Read 100 % carefully").
- Ableitung erzeugt neue Fakten; sie prüft nicht. Prüfung braucht SHACL.
- Eine Ontologie lohnt sich, wenn Regeln relational, geteilt, änderbar oder
  prüfpflichtig sind. Fünf feste Regeln in einem Dienst bleiben besser reines Python.

## 8. Aufbau der Verbindung

### 8.1 Bausteine

| Baustein | Aufgabe | Technik | Datei |
|---|---|---|---|
| Terme | Termdatei lesen, Hash bilden, bestätigen | Standardbibliothek, PyYAML | `src/toolgatehouse/terms.py` (Basis, weil policy und Kern sie brauchen) |
| CLI | `term confirm` und weitere Kommandos | argparse | `src/ontologygate/cli.py` |
| Prüfer-Schnittstelle | Urteil als Aufruf `(anfrage) -> urteil`, Laden per Modulpfad | Standardbibliothek | Schnittstelle und Laden: `src/toolgatehouse/core.py`, `src/toolgatehouse/proxy.py`; Referenzprüfer: `src/ontologygate/pruefer.py` |
| Beleg | Format prüfen, kanonisches JSON, Hash | Standardbibliothek | `src/toolgatehouse/core.py` (`_belege_lesen`, `_belegzeile`), Prüfung der Kette in `src/toolgatehouse/audit.py` (`verify_chain`) |
| Faktenleser | Zustandswert aus dem System of Record lesen | httpx | `src/ontologygate/fakten.py` |
| Antwortprüfung | Zahlen aus Text mit Belegen der Sitzung vergleichen | Standardbibliothek | `src/ontologygate/antwort.py` |
| Entwurf aus Schema | Schema lesen, Modell fragen, Antwort prüfen, Entwurf schreiben | httpx, PyYAML | `src/ontologygate/entwurf.py` |
| Erweiterung der Basis | Kern, Policy, Protokoll, Seite, Proxy, CLI | wie Basis | `src/toolgatehouse/` |

Der Kern der Basis bleibt ohne Netz: Sinnprüfer, Faktenleser und Antwortprüfung sind
Aufrufe, die der Proxy oder der Wirtsprozess einhängt (Q2, Abschnitt 7.8 und 7.3).

### 8.2 Datenfluss eines Aufrufs

1. Client schickt `tools/call` mit Token an den Proxy.
2. Proxy löst die Sitzung auf und ruft `Gateway.call`.
3. Kern prüft wie in Revision 23: Policy und Bestätigung, Sitzung, Scope, Argumentnamen,
   Schema, Zusatzregeln.
4. Kern prüft die Termbindung: jede Term-ID der Policy existiert, `term_sha256` je Term
   stimmt mit der Datei überein.
5. Kern ruft den Sinnprüfer, wenn die Termliste nicht leer ist, und übergibt Sitzung,
   Server, Werkzeug, Argumente, die Terme mit Definition und Quelle und einen
   Faktenleser als Aufruf `(begriff, schluessel) -> wert oder None`. Der Prüfer liest
   Zustandswerte nur über diesen Aufruf.
6. Weist der Prüfer ab, schreibt der Kern eine Zeile `denied` mit `reason` und
   `detail`; der Aufruf endet mit `sinn_denied`. Bei fehlender Verbindung, Zeitlimit
   oder Fehler endet er mit `sinn_unreachable`. In beiden Fällen wird nichts
   ausgeführt und kein Zähler gebucht. Beide Fälle gelten auch im Schattenmodus (R30).
7. Weiter wie in Revision 23: Grössengrenze, Aufrufzähler, Ausgabegrenze, Freigabe,
   Zeile `allowed`, Ausführer.
8. Der Ausführer liefert `{text, belege}`. Der Kern schreibt `tool_result` und danach
   die Belegzeile `evidence`.
9. Nach der Antwort ruft der Betreiber `check-answer`; Zahlen ohne Beleg werden
   gemeldet, die Antwort bleibt unverändert.

### 8.3 Änderungen an der Basis (Revision 24)

| Stelle | Änderung |
|---|---|
| Policy und Bestätigung | neues Feld `terms` je Werkzeug; `confirmed_sha256` nimmt die Term-Hashes auf |
| Prüfkette im Kern | Termbindung und Sinnprüfer zwischen Zusatzregeln und Grössengrenze |
| Schattenmodus | `term_stale`, `sinn_denied`, `sinn_unreachable` werden in beiden Modi abgewiesen und als `denied` protokolliert; kein Zähler |
| Prüfer-Ausführung | Arbeitsthread je Aufruf, Ausnahme an der Aufrufstelle gefangen, Zustand `blockiert` nach Zeitüberschreitung (R10) |
| Fehlercodes | `term_stale`, `sinn_denied`, `sinn_unreachable`, `sinn_config` kommen zur Liste dazu |
| Basis-Tests | Tests der Basis, die die Rückgabeform des Ausführers oder die Zahl der Protokollzeilen je Aufruf prüfen, werden in ST1 angepasst und in `EVIDENCE/ST1.md` mit alter und neuer Zusicherung gelistet |
| Protokoll | neue Zeile `decision: evidence` mit `beleg_sha256` und `detail`; Feld `detail` auch auf `denied` |
| Ausführer | Rückgabe als Objekt `{text, belege}` statt nur Text |
| Freigabedienst | Anfrage trägt die Termliste aus der Policy; Seite zeigt Terme und Belege |
| Auditprüfung | `audit verify` prüft die Paarung `tool_result` zu `evidence` |

## 9. Anforderungen

### 9.1 Term und Bestätigung

| ID | Anforderung |
|---|---|
| R1 | Eine Termdatei `terms/<name>.yaml` enthält eine Liste von Termen mit `id` (Muster `[a-z0-9_]{1,40}`), `begriff`, `definition`, `quelle`, `stand` und den optionalen Feldern `certified_by`, `certified_at`. Jede `id` steht in einer Datei nur einmal. Fehlt ein Pflichtfeld, ist ein Wert leer, steht ein Feld `id` ausserhalb des Musters oder kommt eine `id` in derselben Datei doppelt vor, endet jeder Befehl mit Exitcode 2 und einer deutschen Meldung, die Datei und Zeile nennt. |
| R2 | `term_sha256` ist der sha256 über kanonisches JSON der Felder `{id, begriff, definition, quelle}`. Eine geänderte Definition, ein geänderter Begriff oder eine geänderte Quelle ergibt einen anderen Hash; `stand` und die beiden `certified_*`-Felder gehen nicht ein. |
| R3 | `ontologygate term confirm <name> <id>` setzt `certified_by` auf den Benutzernamen des Betriebssystems und `certified_at` auf UTC im Format ISO 8601. Der Befehl verweigert mit Exitcode 2, wenn ein Pflichtfeld leer ist oder die ID unbekannt ist. Ohne diese Felder gilt ein Term als unbestaetigt. |
| R4 | Die Policy trägt je Werkzeug ein Feld `terms`, eine Liste von IDs und darf leer sein. `policy confirm` verweigert mit Exitcode 2, wenn eine ID in keiner Termdatei steht, wenn sie unbestaetigt ist oder wenn dieselbe ID in zwei Dateien steht. Fehlt das Feld, gilt eine leere Liste. |
| R5 | `confirmed_sha256` ist sha256 über kanonisches JSON von `{definition_sha256, scope, tags, approval, cost, rules, terms}`, wobei `terms` als Liste von `{id, term_sha256}` in der Reihenfolge der Policy eingeht. Der Schlüssel `terms` geht nur ein, wenn die Liste nicht leer ist; ohne Terme bleibt der Hash der aus Revision 23 (R27). Der Befehl `policy confirm` schreibt die Hashes als Feld `term_sha256` in die Policy-Datei. Ändert sich ein Term oder die Liste, lautet der Status `veraltet`. |
| R6 | Beim Start, beim Nachladen und bei jedem Aufruf prüft das Gateway die Term-Hashes der Policy. Weicht ein Hash ab oder fehlt ein Term, lautet der Status `veraltet` und der Aufruf endet mit `term_stale`, ohne Ausführung. Die alte Definition gilt nicht weiter. |

### 9.2 Sinnprüfer im Kern

| ID | Anforderung |
|---|---|
| R7 | Der Kern nimmt einen Sinnprüfer als Aufruf `(anfrage) -> urteil` entgegen. Die Anfrage enthält `subject`, `session`, `server`, `tool`, `args`, je Term `{id, begriff, definition, quelle, term_sha256}` und `leser` als Aufruf `(begriff, schluessel) -> wert oder None`. `leser` ist der Faktenleser dieses Aufrufs; er gilt nur während des Aufrufs, und ein fehlender Dienst ergibt `None`. Das Urteil enthält `allowed` als Wahrheitswert und `grund` als Text. |
| R8 | Der Kern ruft den Sinnprüfer nur, wenn die Termliste des Werkzeugs nicht leer ist. Bei leerer Liste verhält sich der Aufruf wie in Revision 23; der Prüfer wird nicht aufgerufen. |
| R9 | Das Urteil kann nur abweisen. Ein Urteil `allowed` hebt keine Abweisung der Schritte davor auf. |
| R10 | Der Kern ruft den Prüfer in einem Arbeitsthread und wartet höchstens `SINN_CHECK_TIMEOUT_S`. Eine Ausnahme aus dem Prüfer, ein Fehlschlag des Faktenlesers oder eine Zeitüberschreitung ergeben `sinn_unreachable`, ohne Ausführung und ohne gebuchten Zähler. Nach der ersten Zeitüberschreitung setzt der Kern den Zustand `blockiert`: jeder weitere Aufruf eines Werkzeugs mit Termen endet mit `sinn_unreachable`, bis der Proxy neu startet. Den liegengebliebenen Thread stoppt der Kern nicht, denn Python kann keinen Thread beenden; sein späteres Ergebnis wird verworfen. |
| R11 | Ein Urteil `allowed: false` endet mit `sinn_denied`. Der Kern schreibt eine Zeile `denied` mit `reason: sinn_denied` und `detail` als Text des Urteils. `detail` hat höchstens 200 Zeichen; ein längerer Text wird auf 197 Zeichen gekürzt und endet auf `...`. Der Aufrufer erhält den Text `Code: sinn_denied. Grund: <detail>`. |

### 9.3 Beleg

| ID | Anforderung |
|---|---|
| R12 | Der Ausführer liefert ein Objekt `{text, belege}`. Ein Beleg enthält `term_id`, `wert`, `einheit`, `zeitraum`, `quelle` und `term_sha256`. `wert` ist eine Zahl oder eine Zeichenkette, `quelle` nennt Datei und Seite oder eine SQL-Kennung. Fehlt ein Feld oder hat ein Beleg eine unbekannte `term_id`, gilt der Aufruf als `tool_error`: der Aufrufer erhält ein Ergebnis mit `isError: true` und dem Text `tool_error: beleg ungueltig`, die `tool_result`-Zeile trägt denselben Text, und die Belegzeile trägt die leere Liste. Der Text des Ausführers wird dann nicht geliefert. |
| R13 | Der Kern schreibt nach `tool_result` eine Zeile `decision: evidence` mit `beleg_sha256` über kanonisches JSON der Belegliste und `detail` als kanonisches JSON der Liste, begrenzt auf `SINN_EVIDENCE_MAX_BYTES`. Über der Grenze steht in `detail` der Text `"[zu gross]"`, der Hash bleibt der über die volle Liste, und die Belege werden nicht gespeichert. Eine leere Liste ergibt die Zeile mit `beleg_sha256` über `[]`. |
| R14 | Die Belegzeile trägt `session`, `server`, `tool` und `request_id` der zugehörigen `tool_result`-Zeile. `audit verify` verlangt, dass auf jede `tool_result`-Zeile eine `evidence`-Zeile derselben Sitzung und desselben Werkzeugs folgt, und dass `beleg_sha256` zu `detail` passt, wenn `detail` nicht `"[zu gross]"` ist. Fehlt die Belegzeile oder passt der Hash nicht, ist die Prüfung falsch. Scheitert das Schreiben der Belegzeile, behält der Aufruf sein Ergebnis und der Aufrufer erhält es unverändert; der Kern schreibt keine Ersatzzeile, und die fehlende Belegzeile bleibt als Befund von `audit verify` sichtbar. Der Lauf endet dann wie in Revision 23, ohne neuen Code. |
| R15 | Die Belegzeile braucht volle Ankerdeckung wie jede andere Zeile. Eine Rotation der Kette ändert daran nichts. |

### 9.4 Faktenleser

| ID | Anforderung |
|---|---|
| R16 | Der Faktenleser ist ein Client mit `fakten.wert(begriff, schluessel)`, der `GET <SINN_FACTS_URL>/fact?begriff=<id>&schluessel=<wert>` mit dem Kopf `Authorization: Bearer <SINN_FACTS_TOKEN>` aufruft und JSON `{wert, quelle}` erwartet. Er sendet nur Begriff und Schlüssel, nie einen geprüften Wert und nie einen Antworttext. Jeder Fehler, jeder Status ausser 200 und jedes Zeitlimit `SINN_FACTS_TIMEOUT_S` gilt als Fehlschlag. Für `SINN_FACTS_URL` ausserhalb von Loopback gilt `https`, sonst startet der Proxy nicht (Exitcode 2) und die Bibliothek wirft einen Fehler mit Code `sinn_config`. Steht `SINN_FACTS_URL` leer, trägt aber ein bestätigtes Werkzeug Terme, meldet der Start eine Warnung; jeder Prüfer, der einen Fakt braucht, endet mit `sinn_unreachable`. |
| R17 | Der Sinnprüfer liest Zustandswerte ausschliesslich über den Faktenleser. Werte aus `args` oder aus einer Antwort des Modells sind keine Fakten. Ein Prüfer, der eine Zustandsregel ohne Faktenleser entscheidet, ist ein Fehler des Betreibers; der Kern kann ihn nicht erkennen. |
| R18 | Der Faktenleser-Dienst und das System of Record sind nicht Teil dieser Fassung. Die Tests benutzen einen lokalen Ersatz im selben Prozess und sprechen nie einen echten Dienst an. |

### 9.5 Antwortprüfung

| ID | Anforderung |
|---|---|
| R19 | `ontologygate check-answer --session <id> --text <datei>` liest die Belegzeilen der Sitzung, liest die Textdatei und vergleicht jede Zahl ab `SINN_ANSWER_MIN` mit den Werten der Belege. Eine Zahl gilt als belegt, wenn ein Beleg derselben Sitzung denselben Wert in Normalform hat; der Begriff des Belegs wird nicht verglichen, weil die Antwort keine Begriffskennung trägt (NZ5). Eine Zahl ohne gleichen Wert ergibt eine Zeile `unbelegt: <zahl>` auf der Standardausgabe. Der Befehl endet mit Exitcode 3, wenn mindestens ein Befund vorliegt, mit 0 ohne Befund und mit 2 bei fehlender Sitzung, fehlender Datei oder unlesbarer Belegzeile. |
| R20 | Die Antwortprüfung ändert die Antwort nicht und blockiert nichts. Sie schreibt keine Zeile in die Kette. |
| R21 | Das Muster ist eine Ziffernfolge aus Gruppen von einer bis drei Ziffern. Ein Punkt oder Komma, auf den genau drei Ziffern und danach ein weiterer Trenner oder das Textende folgen, ist ein Tausendertrenner; ein Trenner mit einer oder zwei folgenden Ziffern ist ein Dezimaltrenner. Die Normalform entfernt Tausendertrenner und ersetzt einen Dezimaltrenner durch einen Punkt. `1.234` ist damit `1234`, `12,75` ist `12.75`, `1.23` ist `1.23`, `1.234,56` ist `1234.56`. Ungültig und damit nicht gelesen sind eine Zahl mit zwei Dezimaltrennern wie `1.2.3`, eine Gruppe mit mehr als drei Ziffern vor einem Tausendertrenner wie `1234.567` und eine Zahl, die auf einen Trenner endet. Die Liste der ungültigen Formen hat Vorrang vor den Ableitungsregeln. |

### 9.6 Freigabeseite

| ID | Anforderung |
|---|---|
| R22 | Die Anfrage an den Freigabedienst trägt die Termliste des Werkzeugs aus der bestätigten Policy, nicht aus dem Aufruf. Ein Aufruf, der eigene Terme nennt, wird mit `bad_arguments` abgewiesen. |
| R23 | Die Freigabeseite zeigt je Anfrage die Terme mit `begriff`, `definition`, `quelle` und den ersten acht Hexzeichen von `term_sha256` und die Belege der Sitzung mit `term_id`, `wert`, `quelle`. Jeder Wert wird mit `html.escape` maskiert. Ist `detail` einer Belegzeile `"[zu gross]"`, zeigt sie die ersten acht Hexzeichen von `beleg_sha256` statt der Belege. |

### 9.7 Auto Ontology als Werkzeug

| ID | Anforderung |
|---|---|
| R24 | Auto Ontology wird nicht angebunden. In `servers.yaml` steht kein Server `ao` auf Auto Ontology, es gibt keinen Sonderweg in Erkennung, Manifest oder Policy. Lesewerkzeuge anderer Server laufen wie in der Basis. |
| R25 | Die Auto-Ontology-Anbindung entfällt: kein Befehl nutzt Auto Ontology, die Schlüssel `SINN_AO_URL`, `SINN_AO_TOKEN`, `SINN_AO_TIMEOUT_S` gibt es nicht (E6, E7). Ein Entwurf liegt in `terms/entwuerfe/<name>.yaml` mit leeren Feldern `certified_by` und `certified_at`; erzeugt wird er von Hand oder nach §9.9. Eine Datei unter `terms/entwuerfe/` gilt nie als Term. Erst `term confirm` auf einer nach `terms/` verschobenen Datei setzt die Zertifizierung. |
| R26 | Eine vom Modell erzeugte Definition ist ein Entwurf. Sie wird nur durch `term confirm` ein Term; `term confirm` liest keine Datei aus `terms/entwuerfe/` und weist Namen mit Pfadanteil ab. |

### 9.8 Betrieb und Grenzen

| ID | Anforderung |
|---|---|
| R27 | Ohne `terms`-Feld ruft der Kern keinen Sinnprüfer; ein solcher Aufruf verhält sich im Prüfentscheid wie in Revision 23 und schreibt eine Belegzeile mit leerer Liste. Die Basis-Tests, die Policy, Scope, Budget, Freigabe, Kette, Seite und CLI prüfen, laufen unverändert. Tests der Basis, die die Rückgabeform des Ausführers oder die Zahl der Protokollzeilen je Aufruf festnageln, werden in ST1 auf die neue Form angepasst und in `EVIDENCE/ST1.md` mit alter und neuer Zusicherung gelistet. |
| R28 | Der Sinnprüfer wird über `SINN_PRUEFER` als `modul:funktion` geladen. Steht der Schlüssel leer, ist die Funktion nicht ladbar oder hat die Form nicht, obwohl ein bestätigtes Werkzeug Terme trägt, startet der Proxy nicht mit Exitcode 2 und deutscher Meldung, und die Bibliothek wirft einen Fehler mit Code `sinn_config`. |
| R29 | Die vier neuen Codes `term_stale`, `sinn_denied`, `sinn_unreachable`, `sinn_config` stehen in der Codeliste der Basis (Q2, Abschnitt 7.3); die ersten drei gehen wie die anderen an das Modell, `sinn_config` nur an den Betreiber, weil er beim Start auftritt. Die README nennt sie. |
| R30 | Im Schattenmodus werden `term_stale`, `sinn_denied` und `sinn_unreachable` wie im Modus `enforce` behandelt: der Aufruf wird als `denied` protokolliert, nicht ausgeführt, und der Kern bucht keinen Zähler. Der Schattenmodus gilt nur für die Klassen der Basis (Q2, Abschnitt 7.3); Bedeutungsprüfungen werden nie im Schatten ausgeführt. |

### 9.9 Entwurf aus Schema

| ID | Anforderung |
|---|---|
| R31 | `ontologygate term draft --from-schema <pfad> [--name <name>]` liest eine SQLite-Datei nur lesend (`mode=ro`) und entnimmt Tabellen, Spalten und Spaltentypen sowie je Zahlenspalte höchstens fünf Stichprobenwerte (`LIMIT 5`). Fehlt die Datei oder ist sie nicht lesbar, endet der Befehl mit Exitcode 2 und deutscher Meldung. |
| R32 | Der Dialog mit dem Modell geht an einen OpenAI-kompatiblen Endpunkt `POST <SINN_DRAFT_URL>/v1/chat/completions` mit `model` aus `SINN_DRAFT_MODEL` und dem Kopf `Authorization: Bearer <SINN_DRAFT_TOKEN>`. Steht `SINN_DRAFT_TOKEN` leer, geht kein `Authorization`-Kopf mit, und jede Adresse ausserhalb von Loopback gilt als Fehlschlag; für jede Adresse ausserhalb von Loopback verlangt der Befehl `https` wie R16 und endet sonst mit Exitcode 2. Jeder Fehler, jeder Status ausser 200 und das Zeitlimit `SINN_DRAFT_TIMEOUT_S` ergeben Exitcode 2. |
| R33 | Der Prompt enthält nur Tabellenname, Spaltennamen, Spaltentypen und je Zahlenspalte höchstens fünf Stichprobenwerte; keine freien Textwerte und keine Zeilen. Die Antwort muss eine JSON-Liste sein; jeder Eintrag braucht `id`, `begriff`, `definition` und `quelle`, und `quelle` nennt `tabelle.spalte` aus dem gelesenen Schema. Fehlt ein Feld, ist `quelle` kein Element des Schemas oder ist die Antwort kein JSON, endet der Befehl mit Exitcode 2 und schreibt keine Datei. |
| R34 | Geschrieben wird nach `terms/entwuerfe/<name>.yaml` mit dem Feld `stand` als Erzeugungsdatum (JJJJ-MM-TT) und leeren Feldern `certified_by` und `certified_at`. Ein Entwurf gilt nie als Term (R26); erst `term confirm` auf einer nach `terms/` verschobenen Datei setzt die Zertifizierung. Der Entwurf ist damit ohne Handbearbeitung zertifizierbar (R1 verlangt `stand`). |

## 10. Konfiguration

| ID | Schlüssel | Standard | Bedeutung |
|---|---|---|---|
| K1 | `SINN_TERMS_DIR` | `./terms` | Verzeichnis der Termdateien; Unterverzeichnis `entwuerfe` zählt nicht |
| K2 | `SINN_PRUEFER` | leer | Modul und Funktion des Sinnprüfers, Form `modul:funktion` |
| K3 | `SINN_CHECK_TIMEOUT_S` | `2` | Zeitlimit des Sinnprüfers in Sekunden, ganze Zahl ab 1 |
| K4 | `SINN_FACTS_URL` | leer | Basisadresse des Faktenlesers; leer heisst: kein Zustand verfügbar, der Start meldet eine Warnung |
| K5 | `SINN_FACTS_TIMEOUT_S` | `2` | Zeitlimit des Faktenlesers in Sekunden, ganze Zahl ab 1 |
| K6 | `SINN_EVIDENCE_MAX_BYTES` | `8192` | Grösse des Beleg-JSON in einer Belegzeile in Bytes, ganze Zahl ab 1 |
| K7 | `SINN_ANSWER_MIN` | `100` | kleinste Zahl, die die Antwortprüfung prüft, ganze Zahl ab 0 |
| K11 | `SINN_FACTS_TOKEN` | leer | Token des Faktenlesers; steht er leer, geht kein Kopf `Authorization` mit, und jeder Aufruf an eine Adresse ausserhalb von Loopback gilt als Fehlschlag |
| K12 | `SINN_DRAFT_URL` | leer | Basisadresse des OpenAI-kompatiblen Endpunkts für den Entwurf; leer heisst: `term draft` endet mit Exitcode 2 (R32); ausserhalb von Loopback nur mit `https` |
| K13 | `SINN_DRAFT_MODEL` | leer | Modellname im Aufruf; leer heisst: `term draft` endet mit Exitcode 2 |
| K14 | `SINN_DRAFT_TOKEN` | leer | Token des Endpunkts; steht er leer, geht kein Kopf `Authorization` mit (R32) |
| K15 | `SINN_DRAFT_TIMEOUT_S` | `60` | Zeitlimit des Entwurfsaufrufs in Sekunden, ganze Zahl ab 1 |

Die Schlüssel der Basis (Q2, Abschnitt 9) gelten unverändert. Drei Nummern sind frei: sie gehörten bis Revision 9 zur Auto-Ontology-Schnittstelle und entfallen mit E6.

## 11. Datenmodell

| Gegenstand | Träger | Felder |
|---|---|---|
| Term | Eintrag in `terms/<name>.yaml` | `id`, `begriff`, `definition`, `quelle`, `stand`, `certified_by`, `certified_at`; `term_sha256` wird beim Laden nach R2 abgeleitet und steht nicht in der Datei |
| Policy | Feld je Werkzeug | zusätzlich `terms`: Liste von IDs und `term_sha256`: Zuordnung id → Hash, geschrieben von `policy confirm` |
| Bestätigung | `confirmed_sha256` | nimmt `terms` als Liste von `{id, term_sha256}` auf |
| Beleg | Teil der Ausführer-Rückgabe | `term_id`, `wert`, `einheit`, `zeitraum`, `quelle`, `term_sha256` |
| Belegzeile | Zeile in `audit.jsonl` | `seq`, `ts`, `subject`, `session`, `server`, `tool`, `request_id`, `decision` gleich `evidence`, `beleg_sha256`, `detail`, `prev`, `entry_hash` |
| Anfrage | Datensatz der Basis | zusätzlich `terms`: Liste von `{id, begriff, definition, quelle, term_sha256}`, für die Seite aus der bestätigten Policy und der Termdatei gebildet |
| Fakt | Antwort des Faktenlesers | `wert`, `quelle` |

## 12. Tests

| ID | Stufe | Zusicherung |
|---|---|---|
| T1 | ST1 | Termdatei mit fehlendem Pflichtfeld, leerer Definition und falscher `id` ergibt Exitcode 2 mit Datei und Zeile; gültige Datei lädt. |
| T2 | ST1 | `term_sha256` ändert sich bei geänderter Definition und Quelle, nicht bei geändertem `begriff`, `stand` oder `certified_*`. |
| T3 | ST1 | `policy confirm` verweigert unbekannte und unbestaetigte Terme und eine doppelt vergebene ID; eine geänderte Definition macht die Bestätigung `veraltet`. |
| T4 | ST2 | Ohne Termliste wird der Sinnprüfer nicht aufgerufen und der Prüfentscheid fällt wie in Revision 23; zusätzlich entsteht nach `tool_result` die Belegzeile mit leerer Liste nach R13 und R27. |
| T5 | ST2 | Urteil `allowed: false` ergibt `sinn_denied`, eine Zeile `denied` mit `detail` auf 200 Zeichen, keine Ausführung und keinen gebuchten Zähler. |
| T6 | ST2 | Fehlender Prüfer, Ausnahme im Prüfer und Zeitüberschreitung ergeben `sinn_unreachable`; ein Urteil `allowed` hebt eine Abweisung aus Policy, Scope oder Argumentprüfung nicht auf. |
| T7 | ST3 | Die Belegzeile folgt der `tool_result`-Zeile mit denselben `session`, `server`, `tool`, trägt `beleg_sha256` über die Liste und `detail` als kanonisches JSON; leere Liste ergibt einen Hash über `[]`. |
| T8 | ST3 | Über `SINN_EVIDENCE_MAX_BYTES` steht in `detail` der Text `"[zu gross]"`, der Hash gilt der vollen Liste; ein Beleg mit unbekannter `term_id` ergibt `tool_error`. |
| T9 | ST3 | `check-answer` meldet eine Zahl ohne Beleg mit Exitcode 3, gibt 0 bei belegter Zahl, 2 bei fehlender Sitzung oder Datei; eine richtige Zahl mit falscher Beschriftung meldet er nicht. |
| T10 | ST4 | Die Freigabeseite zeigt Begriffe, Definitionen, Quellen und acht Hexzeichen des Term-Hashes, maskiert Markup; eine Anfrage mit Termen aus dem Aufruf statt aus der Policy wird abgewiesen. |
| T11 | ST4 | Der Faktenleser gibt bei Fehler, Status ungleich 200 und Zeitüberschreitung einen Fehlschlag, der Aufruf endet mit `sinn_unreachable`; der Ersatzdienst im Test spricht nie eine echte Adresse an. |
| T12 | ST5 | Ein Entwurf von Hand unter `terms/entwuerfe/` gilt nicht als Term; `term confirm` verweigert ihn und Namen mit Pfadanteil und setzt nach dem Verschieben beide Felder; ein Lesewerkzeug-Aufruf steht mit Belegzeile im Protokoll. |
| T20 | ST6 | `term draft --from-schema` liest das Schema nur lesend, schickt nur Tabellen, Spalten, Typen und höchstens fünf Zahlenstichproben an den Endpunkt, setzt den Kopf `Authorization: Bearer` nur mit gesetztem Token und schreibt danach einen Entwurf mit `stand` und leeren `certified_*`-Feldern nach `terms/entwuerfe/`. |
| T21 | ST6 | Fehlendes Feld, `quelle` ausserhalb des Schemas, Antwort ohne JSON, Status ungleich 200, leeres `SINN_DRAFT_URL` oder `SINN_DRAFT_MODEL`, ein leeres Feld und eine Adresse ausserhalb von Loopback ohne Token oder mit `http` ergeben Exitcode 2 und keine Datei. |
| T14 | ST5 | Die Basis-Tests, die Policy, Scope, Budget, Freigabe, Kette, Seite und CLI prüfen, laufen unverändert; die in ST1 angepassten Tests stehen mit alter und neuer Zusicherung in `EVIDENCE/ST1.md`; ein Aufruf ohne Terme schreibt eine Belegzeile mit leerer Liste; die Wächter in `scripts/` sind byteweise gleich der Skill-Fassung. |
| T15 | ST3 | `audit verify` meldet eine fehlende Belegzeile, einen falschen `beleg_sha256` und eine Belegzeile ohne Partner als falsch; mit Anker verlangt jede Belegzeile Deckung. |
| T16 | ST2 | Im Schattenmodus ergibt `sinn_denied` eine Zeile `denied`, keine Ausführung und keinen Zähler; ein Werkzeug ohne Terme verhält sich im Schattenmodus wie in Revision 23. |
| T17 | ST2 | Nach einer Zeitüberschreitung endet jeder weitere Aufruf eines Werkzeugs mit Termen mit `sinn_unreachable`, bis der Proxy neu startet; ein liegengebliebener Thread ändert die Antwort nicht, auch wenn er später fertig wird. |
| T18 | ST3 | Scheitert das Schreiben der Belegzeile, erhält der Aufrufer das Ergebnis des Ausführers unverändert, es entsteht keine Ersatzzeile, und `audit verify` meldet die fehlende Belegzeile. |
| T19 | ST3 | Die Normalform liest `1.234` als `1234`, `12,75` als `12.75`, `1.23` als `1.23` und `1.234,56` als `1234.56`, verwirft `1.2.3` und `1234.567`, und eine Zahl gilt nur bei gleichem Wert eines Belegs derselben Sitzung als belegt. |

### 12.1 Erfolgskriterien

Die 20 Fragen und die von Hand geführte Belegliste je Werkzeug legt der Betreiber vor dem
Lauf in `EVIDENCE/ERFOLG-ST5.md` fest und ändert sie danach nicht mehr. Die verbotenen
Beispiele sind die Preflight-Fälle der Basis (Q2, Abschnitt 7.8) und die Fälle aus T5 und
T16; sie stehen in `EVIDENCE/ST2.md` und `EVIDENCE/ST3.md`.

| Merkmal | Schwelle | Messung |
|---|---|---|
| Belegte Zahlen bei Werkzeugen mit Termen | jede Zahl ab `SINN_ANSWER_MIN` einer Antwort hat einen Beleg oder erscheint in der Ausgabe von `check-answer` | Lauf über 20 Fragen je Werkzeug mit Termen; Ausgabe von `check-answer` zählen |
| Fehlalarme von `check-answer` | höchstens 1 von 20 Antworten nennt eine Zahl unbelegt, die durch einen Beleg belegt ist | dieselben 20 Fragen mit von Hand geführter Belegliste vergleichen |
| Blockierte Aufrufe mit Prüfer | kein Aufruf mit `allowed` in der Kette, der in `EVIDENCE` als verbotenes Beispiel steht | Preflight-Fälle der ST2 und ST3, T5 und T16 |
| Lücke in der Kette | `audit verify --anchor` meldet 0 Befunde nach einem Lauf mit Belegzeilen | `python scripts/verify_stN_realrun.py`, Ausgabe in `EVIDENCE/` |
| Angepasste Basis-Tests | jeder angepasste Basis-Test steht in `EVIDENCE/ST1.md` mit alter und neuer Zusicherung | Vergleich der Testliste vor und nach ST1 |

## 13. Stufen

| Stufe | Inhalt | Tests | Abhängig von |
|---|---|---|---|
| ST1 | Terme, Bestätigung, Basiserweiterung der Policy | T1 bis T3 | Basis Revision 23 |
| ST2 | Sinnprüfer im Kern, Fehlercodes, Protokollzeile `denied` mit `detail`, Schattenmodus | T4 bis T6, T16, T17 | ST1 |
| ST3 | Beleg, Belegzeile, Auditprüfung, Antwortprüfung, Zahlennormalform | T7 bis T9, T15, T18, T19 | ST2 |
| ST4 | Freigabeseite, Anfrage mit Termliste, Faktenleser | T10 bis T11 | ST3 |
| ST5 | Entwurf von Hand und Zertifizierung, Grenzen, README | T12, T14 | ST4 |
| ST6 | Entwurf aus Schema über einen OpenAI-kompatiblen Endpunkt | T20, T21 | ST5 |

## 14. GAUNTLET je Stufe

| Prüfung | Werkzeug |
|---|---|
| Stil | `uv run ruff check .` |
| Typen | `uv run mypy src` |
| Tests und Abdeckung | `uv run pytest --cov` |
| Eigenschaftstests | hypothesis für Term-Hash, Beleg-Hash und Zahlennormalform |
| Mutanten | `python scripts/mutants_stN.py`, je Stufe |
| Echter Lauf | `python scripts/verify_stN_realrun.py`, je Stufe |
| Struktur des Dokuments | `python3 scripts/lint_spec_structure.py SPEC.md` mit allen Präfixen |
| Herkunft der Entscheidungen | `python3 scripts/check_decisions.py SPEC.md` |
| Begriffe quer gelesen | `python3 scripts/check_terms.py SPEC.md term evidence beleg sinnpruefer` |
| Stufen und Tests | `python3 scripts/check_stage_tests.py SPEC.md` |

## 15. Risiken

| ID | Risiko | Gegenmittel |
|---|---|---|
| RIS1 | Eine falsche Definition wird perfekt durchgesetzt. | Zertifizierung durch einen Menschen mit Pflichtfeld `quelle`; die README sagt, dass die Schicht nur geschriebene Terme garantiert. |
| RIS2 | Der Sinnprüfer ist Code des Betreibers und kann selbst falsch sein. | Tests je Regel; der Prüfer liest nur über den Faktenleser; sein Urteil und sein Grund stehen im Protokoll. |
| RIS3 | Die Antwortprüfung erkennt eine richtige Zahl mit falscher Beschriftung nicht. | Als Heuristik ausgewiesen (NZ5); die Freigabeseite zeigt die Belege mit `term_id` und Quelle. |
| RIS4 | Eine Belegzeile über der Grösse verliert die Belege; die Antwortprüfung meldet dann jede Zahl. | Grenze ist konfigurierbar; `[zu gross]` ist sichtbar auf der Seite; die Ausgabe von `check-answer` unterscheidet nicht zwischen "kein Beleg" und "Belege zu gross" — die Seite schon. |
| RIS5 | Entwürfe von Hand unter `terms/entwuerfe/` könnten versehentlich als Term gelten. | `term confirm` liest nur `terms/<name>.yaml`, weist Pfadnamen ab, und der Ladepfad prüft `entwuerfe/` nicht; ein Entwurf hat leere Zertifizierungsfelder (R26). |
| RIS6 | Das Protokoll wächst um eine Zeile je Aufruf; Kette und Anker werden länger. | Rotation der Basis gilt; die Belegzeile hat eine Grössengrenze. |
| RIS7 | Eine Termänderung blockiert den Betrieb, bis der Betreiber neu bestätigt. | Gewollt (R6); die Meldung `term_stale` nennt Werkzeug und Term. |
| RIS8 | Belege kommen vom Werkzeug; ein kompromittiertes Werkzeug liefert falsche Belege. | Das Gate ersetzt keine Sandbox (Q2, Abschnitt 3); Belege belegen Herkunft, nicht Wahrheit. |
| RIS9 | Ein hängender Sinnprüfer hinterlässt einen Thread, den Python nicht beendet; ein zweiter Start des Proxys setzt den Zustand `blockiert` zurück. | Der Zustand `blockiert` bleibt bis zum Neustart (R10); der Betreiber sieht die Zeitüberschreitung im Protokoll und startet den Proxy neu. Der Prüfer soll keine blockierenden Aufrufe ohne Zeitlimit im Faktenleser machen; der Leser hat ein eigenes Zeitlimit (K5). |
| RIS10 | Schema und Zahlenstichproben gehen an den konfigurierten Entwurfs-Endpunkt; welcher Dienst dahinter steht, erzwungen ist das nicht. | Das Modell soll ein lokales sein (E7), die SPEC prüft das nicht. Ausserhalb von Loopback verlangt R32 Token und `https`; der Betreiber trägt die Verantwortung für die Wahl der Adresse (K12). |

## 16. Entscheidungen

Alle Zeilen sind durch Franks Wort belegt. Die Antwort auf die vier Fragen der ersten
Fassung lautete „1a 2a 3a 4a“; jede Zeile nennt den Buchstaben, der sie trägt.

| ID | Datum | Entscheidung | Quelle |
|---|---|---|---|
| E1 | 2026-12-30 | Auftrag: eine SPEC, die beide Systeme verbindet und den Aufbau des Artikel-Systems enthält. | Zitat: „Schreibe eine SPEC für die Verbindung beider Systeme inkl Aufbau des Systems im Artikel“ |
| E2 | 2026-12-30 | Die Verbindung ist ein eigenes Projekt `~/projects/OntologyGate`; die Basis bekommt Revision 24. | Zitat: „1a 2a 3a 4a“, Antwort 1a |
| E3 | 2026-12-30 | Die Antwortprüfung meldet und blockiert nicht. | Zitat: „1a 2a 3a 4a“, Antwort 3a |
| E4 | 2026-12-30 | Entwürfe aus Auto Ontology werden nie ohne `term confirm` ein Term. | Zitat: „1a 2a 3a 4a“, Antwort 4a |
| E5 | 2026-12-30 | Der Sinnprüfer wird als Aufruf in den Proxyprozess geladen, nicht als eigener Dienst. | Zitat: „1a 2a 3a 4a“, Antwort 2a |
| E6 | 2026-12-30 | Auto Ontology wird nicht angebunden: der Dienst wird nie kommen. Kein Server `ao`, keine `SINN_AO_*`-Schlüssel; Entwürfe liegen von Hand unter `terms/entwuerfe/`. | Zitat: „Auto-Ontology-Dienst. <- Wird es nie geben“ |
| E7 | 2026-12-30 | Der Entwurf von Termen aus dem Schema läuft lokal gegen einen OpenAI-kompatiblen Endpunkt (§9.9, ST6); das Modell ist ein lokales. | Zitat: „lokales Modell <- OpenAI kompatibler Endpunkt“ |

## 17. Offene Fragen

Keine. Die vier Fragen der ersten Fassung sind beantwortet und stehen als E2 bis E5 in §16.

## 18. Quellen

| ID | Quelle |
|---|---|
| Q1 | Plaban Nayak: "Agents That Understand What Things Mean — From context to layered guardrails to NVIDIA Auto Ontology", Level Up Coding, Dezember 2026, PDF `~/Downloads/Agents That Understand What Things Mean — From context to layered guardrails to NVIDIA Auto Ontology _ by Plaban Nayak _ Dec, 2026 _ Level Up Coding.pdf`. Alle Aussagen zu Auto Ontology, FinLens, SHACL, OWL und den Messwerten stammen hieraus und sind nicht gegen den Quellcode geprüft. |
| Q2 | `~/projects/ToolGateHouse`, `SPEC.md` Revision 23 und `README.md`: Basis, Anforderungsnummern, Konfigurationsschlüssel. |
| Q3 | NVIDIA, `auto-ontology`, Apache-2.0, laut Q1 §"References". |

## 19. Revisionshistorie

| Revision | Datum | Änderung |
|---|---|---|
| 1 | 2026-12-30 | Erste Fassung. Grundlage: Artikel Q1, Basis Q2, Auftrag E1. |
| 2 | 2026-12-30 | Befunde der Runde 1 eingearbeitet (7 Major, 6 Nit): Schattenmodus für die neuen Codes (R30, T16), Faktenleser im Prüfer-Aufruf (R7), Ausführungsmodell mit Thread und Zustand `blockiert` (R10, T17, RIS9), Rückgabeform und Belegzeile als bewusste Basisänderung mit Liste der Testanpassungen (Z7, R27, T14), Setzungen von offenen Fragen getrennt (§16), https und Token für den Faktenleser (R16, K11), Fehlerweg der Belegzeile (R14, T18), eigener Code `sinn_config` (R28, R29), Kürzungshinweis (R11), Zahlennormalform und Zuordnung (R19, R21, T19), Erfolgskriterien (§12.1). |
| 3 | 2026-12-30 | Franks Antwort „1a 2a 3a 4a“ in §16 eingetragen (E2 bis E5); §17 geschlossen. Anforderungen unverändert. |
| 4 | 2026-12-30 | Befunde der Runde 2 eingearbeitet (2 Major, 4 Nit): T4 auf den Prüfentscheid eingegrenzt, Zahlengrammatik in R21 und T19 berichtigt, doppelte `id` in einer Datei abgewiesen (R1), Träger von `term_sha256` im Datenmodell benannt, Fehlerweg in der Konfiguration ergänzt (R25), Bezugsmengen der Erfolgskriterien benannt (§12.1). |
| 5 | 2026-12-30 | Befunde der Runde 3 eingearbeitet (0 Major, 4 Nit): Rückgabe bei ungültigem Beleg festgelegt (R12), Anfragefelder im Datenmodell an R7 und R23 angeglichen (§11), T15 von ST5 nach ST3 gezogen (§13), Vorrang der Ungültigliste in R21 und Beispiel `1.234,56` (R21, T19). |
| 6 | 2026-12-30 | Umsetzung ST1: R2 auf die Feldliste berichtigt (`begriff` geht in den Hash ein, Widerspruch zum eigenen Satz gefunden beim Test), Termmodul liegt in `src/toolgatehouse/terms.py` (policy und Kern brauchen es, ein Modul in ontologygate gäbe einen Zyklus), `terms` geht nur nicht leer in `confirmed_sha256` ein (R5, R27), `policy confirm` schreibt `term_sha256` in die Datei. |
| 7 | 2026-12-30 | Umsetzung ST2: Sinnprüfer läuft nach der Argumentprüfung und vor der Zählerbuchung (R13 nennt Zusatzregeln und Grössengrenze; die Grössengrenze ist Teil der Argumentprüfung); Protokollzeile `denied` trägt `detail` nur, wenn ein Grund vorliegt; Laden von `SINN_PRUEFER` in `proxy.lade_pruefer`, Schnittstelle und Protokoll in `core`; Referenzprüfer ohne Fachregeln in `ontologygate/pruefer.py` (NZ1). |
| 8 | 2026-12-30 | Umsetzung ST3: jeder Aufruf schreibt eine Belegzeile `evidence`, auch ohne Terme (R27); `verify_chain` verlangt sie und prüft `beleg_sha256` gegen `detail`; `SINN_EVIDENCE_MAX_BYTES` und `SINN_ANSWER_MIN` in der Konfiguration; `check-answer` in `ontologygate/cli.py` und `ontologygate/antwort.py`; elf Basis-Tests auf die zusätzliche Zeile angepasst (Liste in EVIDENCE/ST3.md). |
| 9 | 2026-12-30 | Umsetzung ST4 und ST5: R21 berichtigt (Zahl ohne Trenner darf beliebig viele Ziffern haben; vorher fielen `1000` und `62925.75` durch, gefunden vom Eigenschaftstest); Anfrage an den Freigabedienst trägt `terms`, die Seite zeigt Terme und Belege (R22, R23); Faktenleser in `ontologygate/fakten.py`, gebaut in `proxy.baue_fakten`; Entwurf in `ontologygate/entwurf.py` mit der Annahme `POST /api/terms/draft` → `{"terme": [...]}` (die Spezifikation nennt keinen Endpunkt); echter Lauf in einem Skript `scripts/verify_realrun.py` mit Stufenargument statt einer Datei je Stufe; Mutanten für ST4 und ST5 in einem Skript. |
| 10 | 2026-12-30 | E6: Auto Ontology wird nicht angebunden. R24, R25, R26, Z6, NZ3, NZ6, A5, RIS5, T12 angepasst; der Entwurfstest der ST5 und die Konfigurationsschlüssel der Auto-Ontology-Schnittstelle entfallen; `ontologygate/entwurf.py` und `term draft` entfernt; T12 prüft jetzt den Entwurf von Hand und die Verweigerung durch `term confirm`. |
| 11 | 2026-12-30 | E7: Entwurf aus Schema lokal über einen OpenAI-kompatiblen Endpunkt. Neuer Abschnitt §9.9 mit R31 bis R34, Schlüssel K12 bis K15, Tests T20 und T21, Stufe ST6, Risiko RIS10; R25 auf die entfallene Auto-Ontology-Anbindung eingeengt. |
| 12 | 2026-12-30 | Befunde der Runde 5 eingearbeitet (2 Major, 5 Nit): R32 verlangt `https` ausserhalb von Loopback (Major), R34 ergänzt `stand` als Erzeugungsdatum, damit der Entwurf ohne Handbearbeitung zertifizierbar ist (Major); R31 nennt die Stichproben mit `LIMIT 5`; Tokenname in R32 vollständig; RIS10 ehrlich gefasst (Daten gehen an den konfigurierten Endpunkt); T20 und T21 um Kopf, `https` und leere Felder erweitert; die frei gewordenen Schlüsselnummern im Schlüsselkapitel erklärt; Prüfungsstand im Kopf aktualisiert. |
| 13 | 2026-12-31 | §8.1 gegen den Code bereinigt: die Zeile „Beleg“ nennt jetzt `core.py` und `audit.py` statt der nie angelegten Datei `src/ontologygate/beleg.py`; die Zeile „Auto-Ontology-Client“ ist durch „Entwurf aus Schema“ mit `src/ontologygate/entwurf.py` ersetzt. Kein Anforderungstext geändert. |
