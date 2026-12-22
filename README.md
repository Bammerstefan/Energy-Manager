# BamLabs Energy Manager 0.1.0
Private Vorabversion. Nur lesend, keine Schaltaktionen. Nutzt bestehende Prognosesensoren und deren Lernsystem; keine eigene Wetter-API, Datenbank oder stündliche Lernengine in dieser Version.

## Installation
1. Home Assistant sichern.
2. Ordner `custom_components/bamlabs_energy_manager` nach `/config/custom_components/` kopieren.
3. Home Assistant neu starten.
4. Einstellungen > Geräte & Dienste > Integration hinzufügen > BamLabs Energy Manager. Sensoren prüfen und bestätigen.
5. Unter Geräte & Dienste das Gerät öffnen. Die sechs Sensoren können in das bestehende Energie-Management-Dashboard eingefügt werden. Kein eigener Sidebar-Eintrag in dieser Version.

Bestehende Helfer, Automationen und InfluxDB unverändert lassen. Entfernen über Geräte & Dienste; anschließend optional Ordner löschen und neu starten.

Speicherenergie ist theoretisch, Überschuss ist PV minus Hauslast (nicht Netzeinspeisung), Heizleistung ist eine Volllastschätzung. Keine automatische Steuerung. Nicht auf einem echten HA-System getestet.

## v0.2.0
Eigenes Admin-Seitenmenü mit zehn Ansichten. Bestehende Sensoren und Lernhelfer werden gelesen; keine Geräte werden geschaltet. Nach Update HA neu starten und Browser aktualisieren. Bestehende Integration nicht löschen. Die 7-Tage-Rohprognose nutzt die vorhandenen Open-Meteo-REST-Sensoren, 5/10/5 kWp und Faktor 0,8. Keine eigenständige Datenbank oder Lernengine. Fehlende Sensorwerte erscheinen als Strich. Einstellungen sind in dieser Version nur lesbar.

## v0.4.0
Lokales Stundenarchiv (bis 17520 Vergleiche), Wetterklassen und Lernfaktoren. PV-Gesamtertragszähler in kWh oder Wh zuordnen. Faktoren werden zunächst angezeigt, nicht zur Steuerung verwendet. Bei Änderung der Anlagenparameter beginnt ein neues Lernarchiv.

## v0.5.0
Optionaler kumulativer Hausverbrauchszähler (Wh/kWh). Lokales Stundenarchiv, getrennt vom PV-Lernen. Verbrauchsprofile nach Uhrzeit und Werktag/Wochenende, bei ausreichenden Daten nach ähnlicher Modelltemperatur. Mindestens drei Vergleichswerte pro Stunde. Teilprognosen werden gekennzeichnet. Keine zusätzliche Heizlast zum gemessenen Hausverbrauch, keine Steuerung. Live-Test erforderlich.

## v0.6.0
Read-only hourly battery and fixed-tariff cost simulation, starting at the next full hour. Stops at missing load forecasts. Battery power defaults to 5 kW and round-trip efficiency to 90%; adjust both. Comparison excludes battery acquisition and wear, fixed fees and value of initial stored energy. No grid charging or appliance scheduling. Learned PV factors are used in simulation after five training hours per class. Current SOC is assumed unchanged until simulation start.

## 0.7.0
Advisory consumer planning with priority, power, duration, SOC and daily time window. No switching. Existing consumers default to non-flexible. Full hours reserved conservatively.

## 0.8.0 – experimentelle Automatik
Nur dedizierte, für automatische Netzschaltung geeignete switch-Entitäten ohne konkurrierende Automationen freigeben. Keine Heizungen, sicherheitskritischen Geräte oder Geräte mit erforderlicher Nachlaufzeit. Pro Gerät flexible/automatic aktivieren, Leistung und Laufzeiten setzen. Im Verbraucherbereich zusätzlich global freigeben. Neustart, Konfigurationsänderung und Pause deaktivieren die Steuerung; laufende Geräte bleiben dabei unverändert. Nach einem Lauf wird das Gerät bis zur erneuten Freigabe pausiert. Live-PV, Hauslast, Einspeisung und Netzbezug müssen als positive W/kW-Messwerte vorliegen; bei Speicher auch SOC. Sicherheitsbedingungen können Mindestlaufzeit übersteuern. Keine Garantie für manuelle Eingriffe zwischen Abtastungen. Keine prognosebasierte automatische Ausführung. Vor produktivem Einsatz mit ungefährlicher Testlast prüfen.

## 0.9.0 – dynamische Tarife
Optionaler HA-Tarifsensor mit Attribut `prices`, einer Liste von Objekten wie `{"start":"2026-12-09T12:00:00+01:00","price":0.24}`. Preis in EUR/kWh inklusive variabler Abgaben, Beginn jeder vollen Stunde mit UTC-Offset. Keine automatische Anbieteranbindung oder Umrechnung von Börsenpreisen. Fehlende/ungültige Preise stoppen die Simulation statt einen Festpreis zu unterstellen. Festtarif bleibt Standard. Verbraucherplanung bleibt auf PV-Überschuss begrenzt; bei mehreren geeigneten Fenstern bevorzugt sie niedrigere Bezugspreise als Risikopuffer. Keine Netzladung, keine preisgesteuerten Schaltbefehle. Bestehende Live-Automatik unverändert. HA-Livetest erforderlich.

## 1.0.0 – Release Candidate
Guided sensor/plant setup, diagnostic panel, JSON export of configuration and learning archives, configuration-only import with automatic switching disabled. Additional roof planes in panel settings. German panel; setup translations German/English. Existing installations retain their configuration. Live HA testing required before enabling control. Archive restore and full English panel are not implemented. Export includes private location and consumption data.

## 1.1.0
Grouped settings and configurable dashboard charts (bar or line). Preferences are installation-wide. Charts use existing forecast and learning data; no new history queries or control changes.

## 1.3.0
Optionaler Live-Energiefluss und historische Diagramme aus lokalen Lernarchiven (24 h bis 730 Tage). Fehlende Messstunden werden nicht als Nullwerte dargestellt. Bestehende Grafikauswahl bleibt erhalten; neue Grafiken bei Bedarf aktivieren.

## Dashboard 1.3.0
Grafiken sortieren, halbe oder volle Breite und individueller Diagrammtyp. Historische Netz- und Speicherenergie benötigt kumulative Wh/kWh-Zähler in den Sensoreinstellungen. SOC ist eine stündliche Momentaufnahme. Neue Historie beginnt nach Installation; keine rückwirkende Erfassung.

## v1.4.0
Kalenderberichte (Tag/Monat/Jahr), CSV, Energie- und Temperaturdiagramme. Bezugskosten und Einspeiseerlöse werden ab Update anhand gemessener Stundenenergie und verfügbarer Tarife archiviert. Fehlende Werte bleiben leer. Quoten sind Näherungen auf gemeinsamen Messstunden, keine abrechnungsfähigen Werte. Kein automatischer Versand.

## 1.5.0
Optionaler separater Heizstrom-Gesamtzähler und Außentemperatursensor, stündliches Heizarchiv, Temperaturgruppen, Teilprognose und theoretischer Wärmepumpenvergleich. Keine Heizungssteuerung.

## v1.6.0
Wetterzentrum mit Dachflächenprognosen, Wolkenschichten, Strahlung, Nebel-/Schneefallindikatoren und historischer Rohprognosequalität. Neue Wetterfelder nach erfolgreichem API-Abruf. Keine Änderung der Gerätesteuerung.

## v1.7.0
Adaptive hourly forecast: raw, regularized global, seasonal/hour/weather context and nearest weather analogues. Predictions are archived before the actual yield is known; selection uses the same historical test hours for all models, minimum 48 and 2% improvement over raw. Existing archives are retained. Dashboard and simulation use selected model; HA forecast entities still expose raw values. Model training uses up to 4000 eligible hours and validation up to 720 eligible hours. No measured shading attribution or guaranteed forecast accuracy. Live HA testing pending.

## 1.8.0
Adaptive Tagesprognose, vier neue Prognosesensoren und Wetterklassenfehler. Tageszähler optional; keine garantierten Unsicherheitsintervalle.

## 1.9.0
Daily forecast snapshots at 04:00, horizon-specific verification against complete hourly meter data, empirical ranges for tomorrow and day after, recurring clear-weather underperformance indicators. No control changes.

## 2.0.0
Independent ICON/GFS candidate requests, paired historical error scoring, experimental nominal cell-temperature candidate, clear-weather performance comparison and four uncertainty sensors. Unsupported API models fall back to Best Match. Candidate selection compares against raw Best Match, not the existing adaptive model; it is experimental. Temperature is estimated, not measured. No new control actions. Historical uncertainty sensors require the existing daily verification archive. API and HA runtime tests remain outstanding.

## 2.3.0
Read-only learning cockpit: matched historical errors, model usage, live correction and advisory consumer windows. Three optional sections.

## 2.4.0
Solar-position residual candidate with prospective validation, clear-weather filtering and advisory planning margin. No automatic switching changes.

## 2.5.0
Read-only 72-hour conservative scenario planning. Cost and self-use currently share dispatch; reserve scenario holds additional SOC. Missing weather/load/tariff limits coverage. No grid charging or control changes.

## 2.6.0
Read-only weather reserve and optional dynamic tariff grid-charge scenario. Heuristic, not optimal dispatch; compare final SOC and estimated wear. No inverter commands.

## 2.7.0
Optional battery dispatch optimizer (disabled by default). Simulation only; finite SOC grid, terminal SOC at least initial SOC, energy and wear costs. No device control. Existing heuristic plans remain available.

## 2.8.0
Optionales stündliches Entscheidungsarchiv, täglicher Soll-Ist-Bericht und Kostenvergleich. Standardmäßig aus. Keine automatische Anpassung der Optimierungsparameter, keine nachgewiesenen Einsparungen.

## 2.9.0
Optionales Benachrichtigungszentrum (Einstellungen, Bereich mit Entscheidungsanalyse): Master-Schalter und fünf Einzeloptionen, notify-Dienst, Grenzwerte und Versandfenster. Standardmäßig aus. Pro Meldungsart maximal eine Meldung je lokalem Kalendertag. Protokoll unter Berichte. Tagesbericht ist ein Zwischenstand, keine vollständige Tagesabrechnung. Speicherwarnung benötigt gültige Verbrauchsprognose; Tarifhinweis benötigt dynamischen Tarif. Keine neuen Schaltaktionen.

## 3.0.0
- Startseite: Live-Kennzahlen, Prognose, Saisonprofil und Ziele individuell anordnen oder ausblenden.
- Optionales Saisonprofil mit Kalenderautomatik, Sommer, Winter, Übergangszeit und Urlaub. Reine Analyse; keine automatische Änderung von Schaltzeiten oder Speicherparametern.
- Optionaler Monats-/Vorjahresvergleich mit Messstunden und Monats-/Jahreskosten ohne Grundgebühren. Teilzeiträume und Datenlücken beachten.
- Optionale monatliche Verbrauchs-, Bezugskosten- und Autarkieziele.
- Einrichtungsdialog ergänzt Netzbezugs- und Einspeise-Gesamtzähler.
- Neue Analysefunktionen standardmäßig aus; vorhandene Speicherarchive unverändert. Kein Live-Test in Home Assistant.

### 3.1.0
- Compact responsive live overview with circular energy flow, recorder-backed 24-hour power charts and battery bar.
- Keep sidebar panel registered during settings reload; preserve selected settings tab. Reload still disarms automatic control as before.
- Optional plant health: PV yield ratio, nighttime load comparison and measured battery energy totals. No per-plane diagnosis or measured round-trip efficiency without suitable data.
- No automatic maintenance notifications added in this release.

### 3.1.1
- Kompakter Energiefluss mit geschwungenen Linien, MDI-Symbolen und HA-Schrift.

## 3.1.2
Native Home Assistant entity details for live power, battery and entity-backed consumer cards; keyboard accessible.

### 3.1.6
Calendar-date forecast mapping, local timezone requests, complete hourly day validation including DST.

### 3.1.7 – Flüssigere Live-Übersicht

- Live-Messwerte, Leistungsrichtungen und Akkuladestand werden bei relevanten Sensoränderungen gebündelt (maximal einmal pro Sekunde) direkt im vorhandenen Dashboard aktualisiert.
- Energiefluss und Mini-Kurven bleiben bei Live-Updates im DOM; fremde HA-Entitäten lösen keinen Neuaufbau aus.
- 24-Stunden-Minikurven werden je Historienantwort einmal aufbereitet; beim erneuten Öffnen wird eine bis zu fünf Minuten alte Historienantwort wiederverwendet.
- Nur angezeigte Prognosediagramme werden berechnet; Sonnenstunden und Zahlenformatierung werden zwischengespeichert. Wetterabfragen überlappen sich nicht.
- Prognose-, Simulations-, Lern- und Steuerungslogik unverändert gegenüber 3.1.6.

## 3.2.0 – Intelligentes Lernzentrum

Im Tab **Lernzentrum** stehen zwei neue, unabhängig ausblendbare Bereiche zur Verfügung:

- **Lernanalyse:** Anzahl unterschiedlicher lokaler Lerntage (mindestens eine abgeschlossene PV-Messstunde ab 0,2 kWh Rohprognose), erfasste Stunden, erster/letzter Lerntag und gemeinsame Vergleichstage. Daten stammen aus dem vorhandenen lokalen Lernarchiv, nicht aus nachträglich angepassten Prognosen.
- **Prognosequalität:** 7, 30 oder 90 lokale Kalendertage einschließlich heute. Vergleich von archivierter Roh- und Lernprognose ausschließlich auf identischen Stunden. Qualitätswert = max(0, 100 − WAPE); WAPE = Summe absoluter Fehler / Summe gemessener Erträge × 100. Bei null gemessenem Gesamtertrag kein Prozentwert. Fehlerverbesserung = (Rohfehler − Lernfehler) / Rohfehler × 100; bei Rohfehler null nicht definiert. Negative Verbesserung steht für Verschlechterung. Tagesdiagramme summieren nur gemeinsame Messstunden (keine Hochrechnung); fehlende Tage sind Lücken. Keine Aussage über die Wahrscheinlichkeit einer zukünftigen Prognose.
- **Verbrauchsmuster:** medianer und mittlerer gemessener Verbrauch pro Ortsstunde, getrennt nach Montag–Freitag und Samstag–Sonntag; mindestens drei unterschiedliche Messtage pro Uhrzeit. Spitzen und niedrigste typische Stunde, Abdeckungstabelle. Doppelte Sommer-/Winterzeitstunden zählen als ein Messtag. Keine identifizierten Einzelgeräte und keine automatischen Schaltbefehle.
- Beide neuen Bereiche werden erst beim Öffnen des Lernzentrums über einen eigenen administrativen WebSocket-Befehl abgefragt und fünf Minuten im Browser zwischengespeichert. Sie können unter Einstellungen → Dashboard → Detailbereiche unabhängig voneinander deaktiviert werden; ausgeblendete Analysen werden serverseitig nicht berechnet.
- Bestehendes Lernarchiv, automatische Modellwahl, Prognosen, Simulation, Verbrauchersteuerung und Live-Optimierung aus 3.1.7 bleiben erhalten. Keine neue Modelltrainingslogik und keine Migration der gespeicherten Daten.
- Geräte-Versionsanzeige auf 3.2.0 aktualisiert.

Die reinen Python-Tests können mit `python -m unittest discover -s tests -v` ausgeführt werden.

## 3.3.0 – Intelligenter Batteriespeicher

Im Tab **Speicher** stehen zwei neue, unabhängig ausblendbare Bereiche zur Verfügung:

- **Speicherausblick:** ca. 48 Stunden ab aktuellem SOC mit PV- und Hausverbrauchsprognose. Die angebrochene Stunde wird zeitanteilig berücksichtigt; Lade-/Entladeleistung, eingestellte SOC-Grenzen und Wirkungsgrad begrenzen den Energiefluss. Erster erwarteter Zeitpunkt für die Mindestreserve, Ladegrenze und Netzbezug; Restlaufzeit bis zur Mindestreserve. Neben dem Basisverlauf wird ein vorsichtiger PV-Verlauf gezeigt (historische Tagesuntergrenze, sofern vorhanden; sonst 25 % PV-Abschlag). Die Zeitpunkte sind Schätzungen unter stündlich gleichmäßigem Verbrauch/Ertrag, keine garantierten Laufzeiten. Prognoselücken beenden den Ausblick.
- **Wetterreserve:** empfohlener Start-SOC für morgen 00:00 Uhr (Ortszeit) unter vorsichtiger PV-Prognose. Rückwärtsrechnung für den gesamten morgigen Tag mit Leistungs- und Kapazitätsgrenzen, Wirkungsgrad und unveränderter Mindestreserve; bei unmöglicher vollständiger Versorgung werden Kapazitäts-/Leistungsgrenzen angezeigt. Vergleich mit dem vorsichtig prognostizierten SOC um Mitternacht, sofern verfügbar. Sommer-/Winterzeit in der Anlagenzeitzone wird berücksichtigt. Keine Annahme automatischer Netzladung.
- Warnhinweise bei voraussichtlichem Netzbezug oder Erreichen der Reserve; als Hinweise im Speicher-Tab, kein neuer Push-Versand und keine Änderung der bisherigen Benachrichtigungen.
- Beide Ansichten lassen sich unter Einstellungen → Dashboard → Detailbereiche unabhängig voneinander ein-/ausblenden. Die Abfrage erfolgt nur im Speicher-Tab, höchstens einmal pro Minute (außer manueller Aktualisierung).
- Rein informativ: Keine Veränderung der eingestellten Mindestreserve, Wechselrichterparameter oder Schaltbefehle. Bisherige Solarprognosen, Lernanalyse, Simulation und Steuerung bleiben unverändert.

Tests: `python -m unittest discover -s tests -v`.

## 3.4.0 – Intelligenter Verbrauchermanager

- Unter **Einstellungen → Verbraucher** lassen sich je Gerät optional ein Leistungssensor (W/kW), ein Energie-Gesamtzähler (Wh/kWh) und die individuelle Stand-by-Schwelle (Standard 10 W, 0 W deaktiviert) zuordnen. Die bisherige Verbraucher-/Schaltentität sowie manuell konfigurierte Leistung und Priorität bleiben unabhängig davon erhalten. Ist die Verbraucherentität selbst ein geeigneter Sensor, wird sie ohne zusätzliche Zuordnung verwendet.
- Im Tab **Verbraucher**: aktuelle Leistung, Verbrauch der vergangenen 7 oder 30 Tage (abgeschlossene Stunden), Messabdeckung, Spitzenleistung, bestehende Priorität und Tagesdiagramm pro Gerät. Bei vorhandenen Zählerstatistiken werden nur Differenzen benachbarter Stunden-Summen verwendet. Negative Differenzen und Lücken werden nicht aufgefüllt. Falls keine solchen Zählerwerte vorhanden sind, werden verfügbare stündliche Leistungsmittel als ausdrücklich gekennzeichnete Schätzung verwendet. Nur vollständig erfasste Zähler werden im Geräte-Ranking berücksichtigt, identische Zähler werden im Ranking nicht doppelt berücksichtigt. Überlappende Messkreise nicht addieren.
- **Stand-by-Verdacht:** Abschnitte mit mindestens drei aufeinanderfolgenden Stunden, deren gemessene Minima positiv sind und Maxima die konfigurierten Wattgrenzen nicht überschreiten. Stunden und aus den Mittelwerten geschätzte Energie; keine sichere Erkennung des tatsächlichen Gerätemodus. Kleine aktiv arbeitende Geräte können dieselben Werte aufweisen. Keine automatische Abschaltung.
- **Datenquelle:** Home Assistant Recorder-Langzeitstatistik über dessen vorhandenen WebSocket-Befehl, in der jeweiligen Sensor-Anzeigeeinheit. Geeignete Sensoren benötigen Recorder-Statistiken; bei fehlender Historie bleibt die Anzeige leer. Nur bei geöffnetem Verbraucher-Tab Abfrage für den gewählten Zeitraum, in Gruppen bis 40 Sensoren und mit 15 Minuten Browser-Cache; manuell aktualisierbar. Der neue Vergleich wird nicht auf der Übersicht abgefragt.
- Verbraucheranalyse und Stand-by-Analyse einzeln ausblendbar unter Einstellungen → Dashboard → Detailbereiche. Bestehende Schaltvorschläge zeigen zusätzlich die konfigurierte Priorität; die Planungs- und Steuerungslogik bleibt unverändert. Lern-, Batterie- und Prognosefunktionen bleiben unverändert.
- Tests: `python -m unittest discover -s tests -v` und `node tests/test_consumer_stats.mjs`.


## 3.5.0 – Energie-Finanzmanager

Neue Bereiche im Tab **Berichte**, getrennt ein-/ausblendbar unter Einstellungen → Dashboard → Detailbereiche:

- **Energie-Finanzmanager:** archivierte variable Bezugskosten und Einspeiseerlöse aus den Messstunden mit zum damaligen Zeitpunkt verfügbaren Tarifen. Der Netto-Saldo wird nur auf tatsächlich identischen Stunden berechnet. Monats- und Jahresvergleich mit separater Datenabdeckung je Kennzahl. Keine rückwirkende Zuordnung heutiger Preise zu historischen Rechnungen.
- **Referenzszenario PV/Speicher:** vermiedene Bezugskosten = (gemessener Hausverbrauch − gemessener Netzbezug) × eingetragener Referenzpreis auf gemeinsamen Stunden. Rechnerischer Gesamtnutzen zusätzlich inklusive gemessener Einspeisung × eingetragener Einspeisepreis. Negative Werte sind möglich, etwa bei Netzladung. Die Berechnung ist ein hypothetischer Vergleich bei gleichem Verbrauch, keine tatsächliche Ersparnis oder Renditegarantie.
- **Monatsrechnung:** Hochrechnung auf die vollständigen Stunden des aktuellen Kalendermonats aus mindestens sieben vollständig erfassten vergangenen Kalendertagen und mindestens 80 % Abdeckung der vergangenen Monatstage. Vorrang archivierter Tarifwerte; ansonsten ausdrücklich gekennzeichnetes Referenzszenario. Strombezug und monatliche Fixkosten ergeben die geschätzte Rechnung; Einspeiseerlös separat und rechnerischer Saldo. Keine Wetter-/Tarifprognose. Nur eingetragene Kosten sind enthalten; Teilbeträge, Steuern, Rabatte oder andere Rechnungspositionen werden nicht automatisch berücksichtigt.
- **Amortisation:** Investitionskosten geteilt durch positiven Jahresnutzen abzüglich jährlich eingegebener Anlagenkosten, nur aus den letzten zwölf vollständig erfassten abgeschlossenen Kalendermonaten im Referenzszenario. Ohne ausreichende Daten oder Investitionskosten kein Ergebnis. Keine Finanzierung, Alterung, Abzinsung oder künftige Tarifänderungen berücksichtigt.
- **Einstellungen → Tarife → Finanzmanager:** Referenzpreis (-1 = eingestellter Bezugspreis), monatliche Fixkosten, Investitionskosten und jährliche laufende Anlagenkosten, Recorder-Ergänzung (optional, standardmäßig aktiv).
- Historische Energie-Zählerdaten ergänzend aus dem Recorder für die letzten 24 abgeschlossenen Kalendermonate und den aktuellen Monat. Nur benachbarte, nicht negative Stundendifferenzen; Währungswerte werden damit nicht rückwirkend ergänzt. Bestehende Archivwerte bleiben erhalten; bei PV-/Hausenergie wird vorhandener Recorder bevorzugt, bei archiviertem Netzbezug/Einspeisung bleibt der zugehörige alte Tarifwert mit dem ursprünglichen Messwert gepaart. Bei Sensorwechseln die historische Vergleichbarkeit prüfen. Fehlende Messstunden werden nicht als null ergänzt. Gemessene Null-Energie hat variable Kosten von null.
- Neue Finanzabfrage nur bei geöffnetem Berichte-Tab, Browser-Cache fünf Minuten, Recorder-Cache 30 Minuten. Bei fehlendem Recorder sind weiterhin lokale Archivwerte verfügbar. Keine zusätzliche Abfrage in der Live-Übersicht.
- Bestehende Lern-, Prognose-, Speicher- und Verbrauchersteuerung unverändert.

Tests: `python -m unittest discover -s tests -v`, `node tests/test_consumer_stats.mjs`, `node tests/test_finance_panel.mjs`.

## v3.6.0 – Intelligenter Heizungsmanager
- Heizung: drei unabhängig ein-/ausblendbare Bereiche (Einstellungen > Dashboard > Detailbereiche). Separater, nur im Heizungs-Tab geladener Endpunkt mit fünf Minuten UI-Cache.
- Wärmebedarfsprognose: heute verbleibend, morgen und übermorgen. Optional manuell angenommener Wärmeverlust kW/K × Differenz zur Heizgrenze. Ohne diese Angabe lernt das Modell den gemessenen Anteil einer direkten Elektroheizung anhand von mindestens fünf historischen Stunden pro 5-°C-Klasse. Unvollständige Tage werden nicht als vollständiger Bedarf ausgegeben.
- Heizkostenvergleich bei gleicher Nutzwärme: direkte Elektroheizung, hypothetische Wärmepumpe (eingestellte JAZ) und Pelletsofen. Pelletpreis in €/kg, Heizwert und Wirkungsgrad frei einstellbar. Fehlender Preis bleibt unbekannt. Referenzstrompreis wie Finanzmanager; variable Energiekosten, keine realen Gesamtkosten.
- PV-Heizfenster für 48 volle Stunden: vorsichtiger PV-Ertrag abzüglich erwartetem gesamten Hausverbrauch, ohne zusätzliche Heizlast oder Speicherberechnung. Keine Garantie für verfügbaren Überschuss.
- Optionaler Pelletsofen-Status (z. B. climate-Entität). Keine Steuerung oder Änderung von Thermostaten.
- Verbraucher: getrennte Sensorvorschläge für W/kW und Wh/kWh, klar bezeichnete Felder und Fehlermeldung mit erwarteter Einheit.
- Bestehende Daten und Einstellungen bleiben erhalten. Nach HACS-Update Home Assistant neu starten und Browser aktualisieren. Python- und JavaScript-Modelltests bestanden; Live-Test in Home Assistant ausstehend.

## v3.7.0 – Energiebilanz und Netzbezugsprofil
- Statistik: wählbare Zeiträume 7, 30 oder 90 abgeschlossene lokale Kalendertage. Bilanzielle Autarkie (1 − Netzbezug/Hausverbrauch) und Eigenverbrauchsquote (1 − Einspeisung/PV-Ertrag) aus jeweils gemeinsam vollständig gemessenen Tagen. Kein künstliches Auffüllen oder Begrenzen unplausibler Werte. Die Gesamtquote ist nach Energie gewichtet, kein Mittel der Tagesprozentsätze.
- Grafiken für Tagesenergien und Tagesquoten; separat ausgewiesene gemessene Speicherladung und -entladung (Durchsatz, kein Wirkungsgrad). Die bilanziellen Quoten sind keine exakte Herkunftszuordnung bei Netzladung, weiteren Erzeugern oder Speicherenergieverschiebung.
- Netzbezugsprofil pro lokaler Stunde: mittlerer Hausverbrauch und Netzbezug aus gleichzeitig vorhandenen Messstunden, Datenabdeckung und stärkste durchschnittliche Bezugsstunde (mindestens drei Messstunden und mindestens 50 % Abdeckung). Keine Messung kurzfristiger Leistungsspitzen.
- Messdatenqualität: Abdeckung für PV, Haus, Netzbezug, Einspeisung, Speicherladung und -entladung. Mehrfach zugeordnete Entitäten werden aus der Bilanz ausgeschlossen. Fehlende Werte bleiben leer.
- Datenbasis: vorhandene lokale Archive und optional Home-Assistant-Recorder (bestehende Option in Tarife). Aktuelle Zählerzuordnungen in Wh/kWh sind erforderlich. Historische lokale Archive können ältere Zählerzuordnungen enthalten. Recorder-Intervalle haben Vorrang. Wh-Import des Verbrauchsarchivs wird jetzt in kWh umgerechnet; nicht eindeutig normalisierte ältere Wh-Verbrauchswerte werden in der neuen Bilanz nicht verwendet.
- Drei neue Bereiche separat ein-/ausblendbar unter Einstellungen > Dashboard. Nur im Statistik-Tab geladen, fünf Minuten UI-Cache; Recorder-Abfrage für gleichen Zeitraum bis 30 Minuten gecacht. Keine neue Datenbank und keine automatischen Schaltbefehle.
- 27 Python- und vier JavaScript-Tests bestanden. Live-Test auf Home Assistant ausstehend. Bestehende Integration nicht löschen; wie üblich HACS-Update, Neustart und Browser-Refresh.

## v3.7.1 – Historische Netz- und Speicherdiagramme
- Historische Energiedaten greifen für Netzbezug, Einspeisung, Speicherladung und Speicherentladung auf vorhandene stündliche Recorder-Zählerstatistik zurück, sofern die zugehörigen Gesamtzähler (Wh/kWh) unter Sensoren zugeordnet und die Recorder-Auswertung unter Tarife aktiviert sind.
- Der Recorder hat je vollständig gemessener Stunde Vorrang vor dem lokalen Archiv. Keine Doppelzählung, keine künstlichen Nullen, keine Berechnung aus Momentanleistung. Lücken bleiben leer; angefangene Kalendertage sind Teiltage.
- Anzeige der verwendeten Datenquelle, Hinweise bei fehlenden oder mehrfach zugeordneten Zählern und Aktualisieren-Schaltfläche. Einstellungen werden nach dem Speichern neu geladen. Abfrage asynchron, Zwischenspeicher bis 30 Minuten für gleiche Zeitfenster.
- Keine Änderung an bestehenden Sensorzuordnungen oder Schaltautomatiken.
- 30 Python-Tests und fünf JavaScript-Funktionstests bestanden. Live-Test nach Installation erforderlich.

## v3.7.2 – Energieberichte und Amortisation
- Energieberichte beziehen die vorhandene Recorder-Zählerstatistik für PV, Hausverbrauch, Netz, Einspeisung und Speicher ein, sofern die Gesamtzähler zugeordnet sind und die Recorder-Auswertung unter Tarife aktiviert ist. Finanzmanager und Berichte teilen sich einen Recorder-Zwischenspeicher (bis 30 Minuten, bis 24 vergangene Monate plus aktueller Monat).
- Historisch erfasste Tarifkosten und separat berechnete Referenzkosten werden niemals vermischt. Bei lückenhaftem Tarifarchiv zeigt die Übersicht deutlich gekennzeichnete Referenzwerte auf Basis der eingestellten Tarife. Beide Werte sind in Tabelle, Diagrammen und CSV getrennt. Keine rückdatierten Rechnungsbeträge.
- Amortisation zeigt den Nutzen auf Basis der tatsächlich vorhandenen gemeinsamen Messstunden und deren Abdeckung. Bei mindestens 90 Tagen an Messstunden und 25 % des Jahres zusätzlich eine separate lineare Rechenannahme für Jahresnutzen und Amortisationsdauer. Saison, Datenlücken und Wetter können die Hochrechnung stark verzerren. Der vollständige Jahreswert bleibt bis zur vollständigen Messabdeckung leer; keine Renditeprognose.
- Aktualisierung und Berechnung im Hintergrund. Keine Änderung der Zählerzuordnung, Tarife oder Automatik.
- 33 Python- und sechs JavaScript-Tests bestanden. Live-Test auf Home Assistant ausstehend.

## v3.8.0 – Intelligentes Energiesparcenter
- Eigener Menüpunkt **Energiesparcenter**. Sechs unabhängige Detailbereiche unter Einstellungen > Dashboard ein-/ausblendbar; der gesamte Menüpunkt kann ebenfalls ausgeblendet werden.
- Sparempfehlungen auf Basis aktueller PV-/Hausleistung, Speicherreserve und erkannten Verbrauchsauffälligkeiten. Regelbasierte Hinweise, keine KI- oder Garantiebehauptung.
- Stand-by-Kosten: vorhandene Leistungsstatistik der letzten 168 abgeschlossenen Stunden; mindestens drei aufeinanderfolgende Stunden mit positiven niedrigen Min-/Max-Werten je Geräteschwelle. Jahreskosten zum konfigurierten Referenztarif nur bei mindestens 80 % Abdeckung, linear hochgerechnet. Niedriglast ist kein Nachweis vermeidbaren Stand-by-Verbrauchs. Doppelte Leistungssensoren werden nicht mehrfach dargestellt.
- Solar-Tagesplanung übernimmt die bestehende vorsichtige Verbraucherplanung (Speicherreserve, Priorität, Zeitfenster, Nennleistung), blendet abgelaufene Fenster und veraltete Prognosen aus. Keine zusätzlichen Schaltbefehle.
- Verbrauchsauffälligkeiten: Vergleich der letzten sieben abgeschlossenen lokalen Tage mit den vorangegangenen 28 Tagen; Median je Uhrzeit und Werktag/Wochenende, mindestens fünf Referenzstunden, mindestens 50 % und 0,5 kWh Mehrverbrauch. Nacht 22–06 Uhr. Nicht wetter-/temperaturbereinigt, kein Fehlernachweis.
- Energie-Wochenbericht im Menü, ohne automatische Zustellung: zwei abgeschlossene Siebentageszeiträume mit Datenabdeckung, nur bei vollständiger Abdeckung pro Messgröße Prozentvergleich. Bilanzielle Autarkie auf gemeinsamen Stunden; Kosten rein zum Referenztarif.
- Wöchentliche Sparziele unter Einstellungen > Dashboard > Energiesparcenter: Hausverbrauch, Referenz-Netzbezugskosten und bilanzielle Autarkie. Standard 0 (deaktiviert), Zielstatus nur bei vollständiger Datengrundlage.
- Neuer Endpunkt nur bei geöffnetem Energiesparcenter und aktivierten relevanten Bereichen; UI-Cache fünf Minuten, Recorder-Cache 30 Minuten, Stand-by-Cache 15 Minuten. Keine neue Datenbank oder Änderung der bisherigen Automatik.
- Bestehende Einstellungen und Lernarchive bleiben erhalten. 38 Python-Tests und sieben JavaScript-Funktionstests bestanden; Live-Test auf Home Assistant ausstehend.

## v3.9.0 – E-Auto und Wallbox
- Optionales, herstellerunabhängiges Menü E-Auto. Standardmäßig deaktiviert; unter Einstellungen > Dashboard > E-Auto und Wallbox aktivieren. Drei Bereiche separat ein-/ausblendbar: Wallbox-Livestatus, E-Auto-Ladeplanung und Wallbox-Verbrauch.
- Optionale Sensoren: Fahrzeug-SOC (%), Wallbox-Leistung (W/kW), Wallbox-Gesamtzähler (Wh/kWh) und Status. Manueller SOC nur ohne zugeordneten SOC-Sensor. Nutzbare Fahrzeugkapazität und angenommene Ladeleistung frei konfigurierbar, standardmäßig 0 (keine Planung); Ziel-SOC, angenommener Ladewirkungsgrad und nächste tägliche Abfahrt (HH:MM) einstellbar. Werte nach eigenen Fahrzeug-/Wallbox-Angaben eingeben.
- Rechnerischer Ladebedarf inklusive Ladeverlusten. Zwei Szenarien: nur prognostizierter PV-Überschuss bei angenommener konstanter Ladeleistung und PV/Netz-Mischung nach günstigsten bekannten Modellstunden. Nur volle Stunden zwischen aktueller Zeit und nächster Abfahrt, letzte Stunde bei Bedarf anteilig. Fehlende Prognosen/Preise und ungedeckter Ladebedarf werden angezeigt. Bei Sommerzeitänderungen konservativ früherer Zeitstempel.
- Vorsichtige PV-Prognose (vorhandenes unteres Tagesband oder 25 % Abschlag), erwartete Hauslast und Vorrang für Hausspeicher inklusive Reserve. Hauslast kann historische Fahrzeugladung enthalten; keine Garantie für realen Überschuss. Keine Prüfung von Netzanschlussleistung, Fahrzeug- oder Wallbox-Limits und keine Schalt-, Stromstärke- oder Sollwertbefehle. Modellkosten beinhalten Netzstrom und entgangene Einspeisevergütung.
- Wallbox-Verbrauch: vorhandener kumulativer Recorder-Zähler, letzte 7/30 abgeschlossene lokale Kalendertage, Messabdeckung und Tagesdiagramm. Reiner Netzpreisvergleich zum eingestellten Referenztarif, keine tatsächlichen Ladekosten oder PV-Herkunftszuordnung.
- Separate Abfrage nur im aktivierten E-Auto-Menü; UI-Cache fünf Minuten, Recorder-Cache 30 Minuten. Keine neue Datenbank. Bestehende Einstellungen und Lernarchive bleiben erhalten.
- 44 Python-Tests und acht JavaScript-Funktionstests bestanden. Live-Test auf Home Assistant und konkreter Wallbox ausstehend.

## v3.10.0 – Intelligente Anlagenüberwachung
- Optionales Menü **Anlagenüberwachung**, standardmäßig ausgeschaltet. Aktivierung unter Einstellungen > Dashboard > Intelligente Anlagenüberwachung. Sensorprüfung, PV-Ertragsüberwachung sowie Speicher- und Wechselrichterstatus separat ausblendbar.
- Automatische Prüfung der zugeordneten Hauptsensoren: fehlende Entitäten, nicht verfügbare Zustände, unpassende Einheiten, ungültige Zahlen und für die bisherigen getrennten Messgrößen unplausible Vorzeichen bzw. SOC-Bereiche. Nicht zugeordnete optionale Sensoren gelten nicht als Fehler. Klick auf vorhandene Entität öffnet HA-Sensordetails.
- Einstellbarer Hinweis auf ältere Meldungen von Leistungssensoren (Standard 15 Minuten, 0 deaktiviert), ausschließlich anhand von HA last_reported, sofern vorhanden. Keine Bewertung des Alters von unveränderten Zählerständen; auch eine alte Meldung allein beweist keinen Ausfall.
- PV-Trend: Median des Verhältnisses tatsächlicher Ertrag / archivierte Basisprognose der letzten sieben abgeschlossenen lokalen Kalendertage gegenüber den 28 davor. Mindestens 20 gemeinsame Stunden an drei verschiedenen Tagen pro Zeitraum, mindestens 0,5 kWh Basisprognose und modellierte Bewölkung bis 25 %. Einstellbare relative Rückgangsschwelle (Standard 25 %). Sieben-Tage-Tabelle mit ausschließlich gemeinsam vorliegenden Stunden (keine vollständigen Tageserträge). Wetter, Verschattung, Schnee und Messfehler können das Ergebnis beeinflussen; kein Nachweis eines Defekts.
- Speicherstand und eingestellte Mindestreserve; optionaler Originalstatus von Wechselrichter und Speicher. Nur bei explizit eingetragenem Normalstatus (Vergleich ohne Beachtung der Groß-/Kleinschreibung) wird eine Abweichung gemeldet; keine Interpretation herstellerspezifischer Fehlercodes.
- Abfrage nur im aktiven Menü, höchstens einmal pro Minute automatisch, manuell aktualisierbar. Keine zusätzliche Recorder-Abfrage, keine neuen Archive, keine Hintergrundalarme und keine Gerätebefehle. Bestehende Anlagenanalyse und Einstellungen bleiben erhalten.
- 49 Python-Tests und neun JavaScript-Funktionstests bestanden. Live-Test in Home Assistant ausstehend.

## v3.11.0 – Persönliche Dashboard-Gestaltung
- Direkt auf der Übersicht: Ansicht **Installation** (bisherige gemeinsame Konfiguration), **Kompakt** (freigegebene Live-Kennzahlen und Solarprognose, ohne Energiefluss, Diagramme und 24h-Minigrafiken) oder **Eigene Ansicht**. Standard bleibt Installation.
- Unter „Ansicht anpassen“: freigegebene Startseitenbereiche, Live-Kacheln und Diagramme einzeln ein-/ausblenden und über Pfeiltasten sortieren. Live-Kacheln und eigenständige Diagramme in halber oder voller Breite. Der Energiefluss wird bei aktiven Live-Kennzahlen dort dargestellt; er bleibt in beiden Fällen nur einmal sichtbar. Bereits global ausgeblendete Elemente werden nicht lokal wieder aktiviert.
- Eigene Ansicht: normale oder kompakte Abstände, 24h-Minigrafiken und animierten Energiefluss separat ein-/ausschalten. Bei deaktivierter Animation werden die SVG-Animationsobjekte gar nicht erzeugt. Kompaktansicht und ausgeblendete Sparklines lösen keine Live-Historienabfrage aus. Für sichtbare Sparklines werden nur benötigte Sensoren abgefragt und bereits geladene Daten fünf Minuten zwischengespeichert.
- Darstellung nach Home-Assistant-Theme, Hell oder Dunkel, unabhängig von der gewählten Ansicht. Responsive Layout-Regeln für kleinere Bildschirmbreiten, kontrastreiche Bedienelemente, Fokuszustände und horizontales Navigationsmenü. Die persönlichen Layout- und Theme-Einstellungen werden lokal pro HA-Benutzerkonto/Browser gespeichert, ohne Backend-Aufruf oder Integrations-Neustart. Bei blockiertem localStorage gelten sie nur in der laufenden Panel-Sitzung. Zurücksetzen stellt die ursprüngliche Installationsansicht wieder her; keine Änderung an der gemeinsamen Konfiguration.
- Keine Änderung an Berechnungsmodellen, Sensorzuordnungen, Lernarchiven oder Automatik. Die Installationseinstellungen gelten weiterhin für alle Geräte.
- 49 Python-Tests und zehn JavaScript-Funktionstests einschließlich Layout-Logik, Steuerelement-Ereignissen und Abfragevermeidung bestanden. Der visuelle Chromium-Test war wegen fehlender Browser-Binärdatei nicht ausführbar. Live- und Sichtprüfung in Home Assistant noch erforderlich.

## v3.12.0 – Einrichtungsassistent und Sprachauswahl
- Neue Menüseite **Einrichtung** (in Dashboard-Einstellungen ausblendbar) mit vier Schritten: PV/Haus/Netz-Leistung, Speicher, Energie-Gesamtzähler, Prüfung und Speichern. Vorhandene Zuordnungen werden als Entwurf übernommen. Keine automatische Hardwareerkennung oder Zuordnung: Vorschläge anhand eindeutiger Namensmerkmale und W/kW, Wh/kWh oder %, inklusive tatsächlicher Sensornamen und Einheiten. Mehrdeutige Lade-/Entladeleistung und tägliche Zähler werden nicht als passende Richtung bzw. Gesamtzähler vorgeschlagen.
- Manuelle Auswahl aus kompatiblen HA-Sensoren, Warnungen bei fehlenden Entitäten, unpassenden Einheiten, ungültigem SOC, nicht verfügbaren Werten und doppelter Zuordnung. Optionale Sensoren können leer bleiben; PV und Hausleistung sind Pflicht beim Assistenten. Vor dem Speichern erfolgt ein erneuter Konfigurationsabruf, Zielkonflikte werden erkannt, übrige aktuelle Einstellungen bleiben unverändert. Kein Gerätebefehl.
- Falls PV-Gesamtzähler oder Hausverbrauch-Gesamtzähler geändert werden, muss die Erneuerung des betreffenden Lernarchivs ausdrücklich bestätigt werden. Allein durch das Update werden Sensorzuordnungen und Lernarchive nicht geändert.
- Bekannte vertauschte FoxESS-Leistungssensoren werden im Assistenten und unter Einstellungen > Sensoren markiert. Ein Klick tauscht nur die beiden Leistungszuordnungen im Entwurf; anschließend bewusst speichern. Keine automatische Änderung fremder Installationen und keine Änderung von Energie-Gesamtzählern.
- Native HA-Ersteinrichtung in drei Schritten (PV/Netz, optionaler Speicher, Anlagenparameter), übersetzte Texte in Deutsch, Englisch und Italienisch und Einheitenprüfung. Neue Sensorzuordnungen werden auch beim Speichern im Backend auf kompatible Einheiten geprüft; bereits bestehende unveränderte Legacy-Zuordnungen werden dadurch nicht gesperrt.
- Sprachwahl Deutsch/Englisch/Italienisch pro Browser und HA-Benutzerkonto: Navigation, Einrichtungsassistent, zentrale Live- und Prognosebeschriftungen, Zahlenformat sowie wesentliche persönliche Ansichtsbedienelemente. Ältere Detailseiten und Meldungen bleiben teilweise deutsch (Hinweis in der Oberfläche), vollständige Übersetzung folgt in einem späteren Update. Standardsprache Deutsch.
- 52 Python-Tests und zwölf JavaScript-Funktionstests einschließlich Akku-Zuordnung, Vorschlag-/Einheitenprüfung, Sprachwechsel, Entwurf, Archivbestätigung und Konfliktprüfung. Live-Prüfung der nativen HA-Config-Flow und aller Oberflächen steht aus.

## v4.0.0 – Übersicht, Energiefluss und Performance

- Neu gezeichneter, kompakter Energiefluss: PV und Netzbezug laufen zum gemeinsamen Verteiler, Hausverbrauch und Einspeisung von ihm weg. Akku-Ladung und -Entladung haben getrennte, eindeutig gerichtete Linien. Das ist eine Darstellung der Messrichtungen, keine Aussage über den physikalischen Ursprung einzelner Energieanteile.
- Aktive Richtungen werden hervorgehoben (>20 W), optional mit Animation. Fehlende Messwerte werden als Gedankenstrich angezeigt. PV, Haus, Netz und Akku öffnen die zugeordneten HA-Sensordetails; alle einzelnen Leistungswerte bleiben in den Live-Kacheln anklickbar.
- Die Dashboard-Wetterabfrage verwendet einen eigenen reduzierten Berechnungsumfang. Ausführliche Planung, Qualitätsanalyse und Diagnose werden erst in den passenden Detailreitern angefordert. Saison und Ziele bleiben optional; der Jahresvergleich wird nicht für die Übersicht berechnet. Einstellungen und unabhängige Reiter benötigen keine Wetterabfrage. Ein Reiterwechsel während einer Abfrage übernimmt keine Antwort aus einem unpassenden Berechnungsumfang.
- Solarprognosen heute, morgen und übermorgen nutzen lokale Kalenderdaten (keine Hochrechnung fehlender Tage).
- Kontrast, Fokusmarkierung und kompakte Grafik verbessert. Deutsch/Englisch/Italienisch jetzt mit weiteren Detailüberschriften, Tabellenköpfen und Bedienelementen; dynamische Erklärungen und einige Einstellungsfelder bleiben vorerst deutsch.
- Keine Änderung von Sensorzuordnungen, Tarifen, Automatikfreigaben, Lernarchiv oder historischen Daten. Persönliche Ansichten und bisherige Einstellungen bleiben erhalten. Bei vertauschter Batterierichtung weiterhin den Einrichtungsassistenten verwenden; keine automatische Umbelegung.

Installation: bestehendes GitHub-Repository mit dem Inhalt dieses ZIPs aktualisieren, neuen Release **v4.0.0** erstellen, HACS-Update einspielen, Home Assistant neu starten und das Dashboard neu laden (gegebenenfalls Strg+F5). Kein Löschen der Integration nötig.

Validierung: Python- und JavaScript-Regressionsprüfungen einschließlich neuer Richtungs-, Übersetzungs-, Scope- und Reiterwechseltests. Kein End-to-End-Test in einer laufenden Home-Assistant-Instanz; tatsächliche Ladezeit und Geräte-Darstellung vor Ort prüfen.

## v4.1.0 – Live-Sensorcheck und Tagesbilanz

- Live-Sensorcheck im Reiter Diagnose: PV, Haus, Netzbezug, Einspeisung, bei konfiguriertem Speicher auch Akkuladung, Akkuentladung und Ladestand sowie die vier Tageszähler. Zeigt Entität, gültigen Messwert, erwartete Einheit und die letzte HA-Aktualisierung. Unterscheidet nicht zugeordnet, fehlend, nicht verfügbar, ungültige Zahl, falsche Einheit und Wertebereich. Echte Null bleibt ein gültiger Wert. Ein bekanntes vertauschtes FoxESS-Akkupaar wird als Hinweis erkannt, andere Zuordnungen werden nicht geraten oder automatisch geändert. Zeitangabe ist kein Nachweis einer aktuellen Geräteübertragung.
- Optionale Tagesbilanz mit PV-Ertrag, Hausverbrauch, Netzbezug, Einspeisung und Netzsaldo (Bezug minus Einspeisung). Liest ausschließlich zugeordnete Tageszähler (bzw. vorhandene Legacy-Tageszähler), normalisiert Wh/kWh und zeigt fehlende Werte als Gedankenstrich. Kein Hochrechnen aus Momentanleistung und kein Ersatz fehlender Tageszähler durch Gesamtzähler.
- Beide Ansichten lassen sich auf der Übersicht unter **Ansicht anpassen** unabhängig aktivieren/deaktivieren. Standardmäßig aus, im Kompaktprofil ausgeblendet. Diagnose bleibt unabhängig von der persönlichen Ansicht verfügbar. Die Präferenzen werden wie bisher lokal pro HA-Benutzer und Browser gespeichert.
- Live-Werte werden ohne zusätzliche WebSocket-Abfragen aus bereits gelieferten HA-Zuständen aktualisiert. Der Sensorcheck aktualisiert Messwerte, Status und Zeitangaben ohne vollständiges Neuzeichnen der Seite bei relevanten Zustandsänderungen. Neue UI-Labels in Deutsch, Englisch und Italienisch.
- Keine Änderung von Sensorzuordnungen, Tarifen, Automatikfreigaben, Archivformaten oder Lernarchiven.

Installation wie v4.0.0: Dateien im bestehenden GitHub-Repository aktualisieren, Release **v4.1.0** erstellen, HACS-Update einspielen, Home Assistant neu starten und das Dashboard neu laden.

Validierung: 53 Python-Tests und 14 JavaScript-Testdateien inklusive Live-Sensorcheck, fehlender Messwerte, Umrechnung, Netzsaldo, lokalen Einstellungen, Live-DOM-Updates und Sprachwechsel. Keine Prüfung in einer laufenden HA-Installation; tatsächliche Darstellung vor Ort prüfen.

## v4.2.0 – Tagesprognose-Vergleich

- Neuer Bereich im Reiter **Solarprognose**. Vergleicht archivierte Tagesvorhersagen mit tatsächlich verifizierten Tageserträgen, getrennt nach Prognosehorizont (am selben Tag, einen Tag vorher, zwei Tage vorher).
- Zeitraumwahl: letzte 7, 30 oder 90 **abgeschlossene lokale Kalendertage**. Anzeige von bestätigten, noch ausstehenden und übrigen Tagen, mittlerem absoluten Tagesfehler (MAE), mittlerer Über-/Unterschätzung (Bias), gewichtetem absoluten Prozentfehler (WAPE), Prognose- und Ist-Summe für identische Vergleichstage, Diagramm und Tagesübersicht.
- Nutzt ausschließlich das bestehende Confidence-Archiv: erste verfügbare Prognose in der lokalen Stunde von 04:00 bis 05:00; Bestätigung nur für Tage mit vollständigen stündlichen Ertragswerten. Kein rückwirkendes Erfinden von Vorhersagen, kein Nullsetzen fehlender Stunden. Bei fehlendem Vergleich bleiben Fehlerwerte leer; bei null Gesamtertrag bleibt WAPE leer. Es kann deshalb zunächst wenig oder kein Vergleichsmaterial geben.
- Wie bisher ist das Ergebnis eine historische Bewertung, keine garantierte Genauigkeit. Keine Änderung der Prognosemodelle, des Archivs, der Sensorzuordnungen oder der Automatik.
- Unter Einstellungen → Dashboard → Detailbereiche kann **Tagesprognose-Vergleich** deaktiviert werden. Separater, administrativ geschützter WebSocket-Endpunkt, nur beim geöffneten Solarprognose-Reiter, 5-Minuten-Cache und manuelles Aktualisieren. Zeitraumwechsel während einer Abfrage werden berücksichtigt. Neue Texte in Deutsch, Englisch und Italienisch.
- Installation: GitHub-Dateien aktualisieren, Release **v4.2.0** erstellen, HACS-Update installieren, Home Assistant neu starten und Browser aktualisieren. Bestehende Integration nicht löschen.

Validierung: 56 Python-Tests und 15 JavaScript-Testdateien; neue Tests für Vergleichshorizonte, Zeitgrenzen, Deduplizierung, fehlende/Null-Erträge, Kennzahlen, Cache, Sichtbarkeit, Sprachen und Zeitraumwechsel. Kein End-to-End-Test in einer laufenden HA-Installation.

## v4.3.0 – Responsive Hauptnavigation

Die bisherigen 17 Reiter sind jetzt in fünf Hauptbereiche organisiert:

- **Übersicht** (direkter Zugang).
- **Solar & Lernen**: Solarprognose, Lernzentrum.
- **Energiemanagement**: Speicher, Verbraucher, Heizung, E-Auto, Energieplanung, Energiesparcenter.
- **Auswertungen**: Statistik, Berichte, Simulation.
- **System**: Assistent, Anlagenüberwachung, Diagnose, Einrichtung, Einstellungen.

Bei mehr als 960 px verfügbarer Panel-Breite erscheinen die Hauptgruppen waagrecht mit aufklappbaren Untermenüs. Bei 960 px oder weniger erscheint ein aufklappbares Hamburger-Menü mit dem aktuellen Reiter und vertikalen Untermenüs. Maßgeblich ist die Breite innerhalb von Home Assistant, nicht die Bildschirmbreite allein. Keine horizontal scrollende Menüleiste; bei geringer Höhe kann das aufgeklappte Menü vertikal scrollen. Bei Gruppenüberlauf auf dem Desktop können die Hauptgruppen umbrechen.

Aktive Gruppe und aktiver Reiter werden hervorgehoben. Symbole stammen aus Home Assistant. Die bisherigen ausgeblendeten Reiter und optionalen Module bleiben unverändert; komplett leere Gruppen entfallen. Übersicht und Einstellungen bleiben immer zugänglich. Die Navigation ist per Tastatur bedienbar, unterstützt Escape und stellt Fokus nach Reiterwechseln wieder her. Navigationseinträge, Gruppennamen und Menüsteuerung werden auf Deutsch, Englisch und Italienisch beschriftet.

Es werden keine neuen Serveranfragen durch das bloße Öffnen oder Schließen eines Untermenüs ausgelöst; bestehende Modulabfragen starten weiterhin beim Reiterwechsel. Sensorzuordnungen, Tarife, Automatikfreigaben, Lernarchive und Ansichten bleiben unverändert.

Installation: bestehendes GitHub-Repository mit ZIP-Inhalt aktualisieren, Release **v4.3.0** erstellen, HACS-Update einspielen, Home Assistant neu starten und Browser aktualisieren.

Validierung: 56 Python-Tests und 16 JavaScript-Testdateien, einschließlich vollständiger Navigation, Tab-Sichtbarkeit, Übersetzungen, Menü-Zustand, Fokus, Escape, Klick außerhalb, vorhandener Reiteraktionen und responsiver CSS-Regeln. Der optionale echte Chromium-Test (`python tests/browser_navigation_check.py`) wurde wegen fehlendem Browser-Binary übersprungen; die Darstellung auf tatsächlichem Handy/Tablet und in Home Assistant ist noch zu prüfen.

## v4.4.0 – Intelligentes Tagescockpit

- Im Reiter **System → Assistent** steht ein neues, rein informatives Tagescockpit bereit. Unter **Übersicht → Ansicht anpassen → Tagescockpit** lässt es sich zusätzlich für den jeweiligen HA-Benutzer und Browser einschalten; im Kompaktprofil bleibt es ausgeblendet. Unter **Einstellungen → Dashboard → Detailbereiche → Tagescockpit** kann der Bereich installationsweit deaktiviert werden (bisheriger Assistent bleibt erreichbar).
- Live-PV-Überschussampel: grün bei >100 W gemessener Einspeisung und PV-minus-Hauslast >100 W, Netzbezug und Akkuentladung jeweils höchstens 20 W sowie bei konfiguriertem Speicher SOC oberhalb der Reserve. Rot bei >20 W Netzbezug; gelb bei Akkuentladung, Reserve oder geringem Überschuss; neutral bei fehlenden/ungültigen Messwerten oder einem bekannten vertauschten Akku-Sensorpaar. Momentaufnahme, keine Schaltfreigabe. Einheiten W/kW und SOC werden geprüft.
- Tagesprognose und erwarteter Verbrauch für abgedeckte zukünftige volle Stunden. Keine Hochrechnung fehlender Stunden. Verbraucherzeitfenster verwenden den vorhandenen priorisierten, vorsichtigen Planer mit demselben PV-Sicherheitsabschlag wie die bisherige Planung, beschränkt auf zusammenhängende vollständige Stunden des verbleibenden lokalen Tages. Nur als flexibel markierte Verbraucher mit konfigurierter Leistung/Laufzeit; Heizkomfort bleibt unberührt. Keine bereits begonnenen Zeitfenster als neue Startempfehlung.
- Vorsichtiger Nachtausblick bis morgen 06:00 Uhr (ab heute 18:00 Uhr oder ab jetzt, falls später), basierend auf dem bestehenden Speicherausblick. Zeigt morgendlichen Ladestand, modellierten Netzbezug und mögliches Erreichen der Reserve nur bei vollständiger Abdeckung bis zum Morgen. Modell vor zusätzlichen Verbraucherstarts, keine Garantie für Autarkie.
- Fehlende Prognosen, ungültige Ladestände, Prognoselücken und veraltete Wetterdaten werden ausgewiesen. Nach fünf Minuten ohne erfolgreiche Aktualisierung werden alte Planungsvorschläge nicht mehr angezeigt. Die Live-Ampel bleibt von der Prognose unabhängig.
- Optionaler Wetter-Abfrageumfang `overview_cockpit`, nur wenn das Cockpit auf der Übersicht aktiv ist oder der Assistent geöffnet wurde. Normale Übersicht bleibt schlank; keine zusätzliche separate Abfrage. Neue Texte in Deutsch, Englisch und Italienisch.
- Keine Änderung von Einstellungen, Sensorzuordnungen, Tarifen, Schaltfreigaben, Lernarchiven oder Automatik. Der Tagescockpit-Code ruft keine Geräteservices auf.

Installation: bestehendes GitHub-Repository mit ZIP-Inhalt aktualisieren, Release **v4.4.0** erstellen, HACS-Update einspielen, Home Assistant neu starten und Browser aktualisieren.

Validierung: 62 Python-Tests und 17 JavaScript-Testdateien, einschließlich optionaler Backend-Abfrage, Prognoselücken, fehlender SOC-Daten, Nachtausblick, Live-Ampel, abgelaufener Zeitfenster, Sichtbarkeit und Übersetzungen. Kein End-to-End-Test in einer laufenden HA-Installation; tatsächliche Darstellung und Datenabdeckung vor Ort prüfen.

## v4.5.0 – Persönliche freie Startseiten-Anordnung

- Unter **Übersicht → Ansicht anpassen → Gesamte Startseite anordnen** können jetzt alle freigegebenen und ausgewählten Startseitenbereiche in einer gemeinsamen Reihenfolge angeordnet werden: Live-Kennzahlen, Solarprognosen, Saisonprofil, Energieziele, Tagescockpit, Tagesbilanz, Live-Sensorcheck, Energiefluss, Historische Energiedaten und einzelne bisher freigegebene Dashboard-Diagramme (PV, Verbrauch, Soll/Ist, Speicher, Kosten, Sonnenstunden). Historische Energiedaten bleiben ein zusammenhängender Bereich mit gemeinsamer Zeitraumwahl.
- **Freie Anordnung aktivieren** oder einen Bereich verschieben/verkleinern. Auf PC per Drag & Drop an den Griffen in der Liste oder direkt an den Bereichen im geöffneten Bearbeitungsmodus; auf Handy, Tablet und per Tastatur auch mit Auf-/Ab-Pfeilen. Voll-/Halbbreite für jeden Bereich; bei einer Panelbreite bis 850 px erscheinen alle Bereiche in einer Spalte. Die tatsächliche Reihenfolge bleibt auch auf kleinen Bildschirmen erhalten.
- Live-Kennzahlen und Energiefluss werden in der freien Anordnung getrennt dargestellt, sodass sie unabhängig verschoben werden können. Ein Energiefluss erscheint dabei niemals doppelt. Live-Kacheln können weiterhin einzeln angeordnet werden.
- Bestehende Ansicht bleibt erhalten, bis freie Anordnung ausdrücklich aktiviert wird. Installation/Kompakt bleiben die bekannten Ansichten. Persönliche Anordnung, Größen und Sichtbarkeit werden weiterhin lokal pro HA-Benutzer und Browser gespeichert (kein geräteübergreifender Sync). Beim erneuten Aktivieren eines Bereichs bleibt seine gespeicherte Position erhalten. Über **Zurücksetzen** kann die Installationsansicht wiederhergestellt werden.
- Installationseinstellungen, Modulfreigaben, Sensorzuordnungen und Lernarchive bleiben unverändert. Ausblenden und Verschieben erzeugen keine zusätzliche Planung oder Gerätesteuerung. Die übrigen Detailreiter behalten ihr bisheriges Layout.
- Neue UI-Labels in Deutsch, Englisch und Italienisch.
- Installation: GitHub-Dateien aktualisieren, Release **v4.5.0** erstellen, HACS-Update einspielen, Home Assistant neu starten und Browser aktualisieren.

Validierung: 62 Python-Tests und 18 JavaScript-Testdateien, einschließlich freier Reihenfolge, Migration, Halbbreite, Sichtbarkeit, erneuter Aktivierung, Benutzertrennung, fehlerhafter gespeicherter Werte, Drag-&-Drop-Ereignissen und Pfeiltasten. Kein tatsächlicher End-to-End-Browsertest in Home Assistant; Touch- und Desktop-Darstellung vor Ort prüfen.

## v4.6.0 – Intelligente Energie-Benachrichtigungen

- **Einstellungen → Dashboard → Benachrichtigungszentrum**: bestehende Meldungen bleiben erhalten. Neue optionale Auslöser: anhaltende PV-Einspeisung ohne relevanten Netzbezug/Entladung, Akku-Ladeschwelle, konfigurierte Mindestreserve, PV-Prognose für morgen und ungewöhnlich hoher Verbrauch gegenüber dem gelernten Stundenprofil. Jeder Auslöser ist einzeln aktivierbar; neue Auslöser sind standardmäßig aus.
- Individuelle Schwellen und Dauer, Versandfenster (auch über Mitternacht; gleiche Stunden = ganztägig) und Mindestabstand (30–1440 Minuten) sowie 1–5 Meldungen je Live-Meldungsart und Kalendertag. Voreinstellung: eine Meldung je Art und Tag. Prognosen und Tagesbericht bleiben einmal je Kalendertag. Erfolgreiche Dienstaufrufe werden über Neustarts gespeichert; anhaltende Bedingungen müssen nach Neustart erneut beobachtet werden.
- Ein benannter vorhandener HA-Notify-Dienst, z. B. `notify.mobile_app_mein_handy`, kann gewählt (soweit dem Frontend bekannt) oder manuell eingetragen werden. Der generische Dienst `notify.send_message` mit Entitätsziel wird nicht unterstützt. Fehlgeschlagene Aufrufe werden nicht als Erfolg gespeichert und nach mindestens fünf Minuten erneut versucht, sofern die Bedingung noch gilt.
- **Berichte → Benachrichtigungszentrum** zeigt Status, Versandfenster, letzte Prüfung und bis zu 100 erfolgreiche Serviceaufrufe. Das ist keine Zustellbestätigung am Handy.
- Bei fehlenden/ungültigen Live-Daten keine entsprechende Meldung; die Abweichung vom Lernprofil setzt verfügbare Stundenprognosen mit mindestens drei passenden Lernwerten voraus. Keine Geräte werden geschaltet. Texte der versendeten Meldungen sind Deutsch.
- Installation: GitHub-Dateien aktualisieren, Release **v4.6.0** erstellen, HACS-Update einspielen, Home Assistant neu starten und Browser aktualisieren.

Validierung: 69 Python-Tests und 19 JavaScript-Testdateien, einschließlich Dauerprüfung, Messlücken, Akku-Grenzen, Lerndaten, Ruhezeit, Tagesgrenze, Wiederholungsabstand, simuliertem Serviceaufruf und Fehlerbehandlung. Kein Test mit laufendem Home Assistant oder echtem Notify-Dienst.

## v4.7.0 – Verbraucher-Lernprofile

- Unter **Einstellungen → Verbraucher** die optionalen Lernprofile aktivieren (standardmäßig aus); pro Gerät einen Leistungssensor in W/kW und die Aktivschwelle in Watt zuordnen. Standard ohne gespeicherte Aktivschwelle: mindestens 10 W bzw. die höhere Stand-by-Schwelle. Alle bisherigen Einstellungen, Schaltplanungen, Automatikfreigaben und Lernarchive bleiben unverändert.
- Unter **Verbraucher → Verbraucher-Lernprofil** Gerät auswählen und „Letzte 7 Tage analysieren“. Nur die ausgewählte Entität wird auf Abruf über vorhandene 5-Minuten-Recorder-Statistiken abgefragt. Keine zusätzliche periodische Abfrage oder eigene Datenbank. Die Anzeige ist auch über die Dashboard-Detailbereiche ausblendbar.
- Erfasst Lastphasen über der Aktivschwelle mit mindestens 15 Minuten belegter Ruhe davor und danach, mindestens zwei 5-Minuten-Intervallen und mindestens einem vollständig aktiven Intervall. Pausen unter 15 Minuten können zusammengefasst werden. Unvollständige, am Rand abgeschnittene Phasen und Messlücken werden nicht fälschlich als vollständiger Durchlauf gezählt. Angezeigt werden die Anzahl, Abdeckung, durchschnittliche Dauer, geschätzte Energie aus Leistungsstatistik, Spitzenleistung, längste Phase und die letzten zwölf erkannten Phasen. Lastphase ist nicht zwingend ein vollständiges Geräteprogramm. Das Profil ist eine rollierende Neuberechnung, kein dauerhaftes Geräte-Lernarchiv.
- Stand-by-Verdacht aus mindestens drei zusammenhängenden Stunden mit niedriger positiver Leistung unter der eingestellten Stand-by-Grenze (0 = aus). Zusätzlich statisches Rechenbeispiel für die durchschnittliche Lastphase: vollständig PV statt Netz, abzüglich entgangener Einspeisevergütung. Kein Nachweis realisierter Einsparungen.
- Bei mindestens drei erkannten Phasen und mindestens 80 % Abdeckung, aktivem „Verschiebbar“, aktueller Prognose und ausreichendem PV-Überschuss empfiehlt das Profil ein separates Startfenster. Berücksichtigt die höchste beobachtete Leistung und längste beobachtete Dauer (mindestens konfigurierte Werte), volle Stunden, Zeitfenster, PV-Sicherheitsabschlag und Akku-Mindestreserve. Keine gleichzeitige Reservierung für andere Geräte, keine automatische Übernahme von Lernwerten in die Steuerung.
- Die Recorder-Abfrage nutzt die vorhandene Statistik; fehlende oder nicht aufgezeichnete Kurzzeitstatistiken können nicht rekonstruiert werden. Bestehende stündliche Verbraucherstatistik bleibt unverändert.
- Installation: GitHub-Dateien aktualisieren, Release **v4.7.0** erstellen, HACS-Update einspielen, Home Assistant neu starten und Browser aktualisieren.

Validierung: 69 Python-Tests und 20 JavaScript-Testdateien, einschließlich vollständiger und unvollständiger Lastphasen, Messlücken, Einheiten W/kW, Niedriglast, Mindestabdeckung, PV-Sicherheitsabschlag, Akku-Reserve, deaktivierter Funktion und Abfrage nur für das gewählte Gerät. Kein Live-Test mit einem tatsächlichen Recorder oder Home-Assistant-Dashboard.

## v4.8.0 – Energieberichte PRO

- **Berichte → Energieberichte:** Tage, ISO-Kalenderwochen (Montag–Sonntag), Monate und Jahre. Ein vorhandener Zeitraum kann explizit ausgewählt werden. Die laufende Periode wird angezeigt, auch wenn noch keine Messwerte vorhanden sind. PV-Ertrag und Hausverbrauch sind zusätzlich in der Kennzahlenübersicht sichtbar.
- **Vergleich mit Vorperiode:** laufende Zeiträume werden mit gleich vielen abgeschlossenen realen Stunden ab Beginn der vorherigen Kalenderperiode verglichen (sofern verfügbar). Bei abgeschlossenen Perioden werden ganze Kalenderperioden verglichen; diese können unterschiedlich lang sein. Absolutänderungen bzw. Prozentpunkte nur bei vollständiger Abdeckung beider Messzeiträume. Messstunden werden auf beiden Seiten angezeigt. Sommer-/Winterzeit in Ganzstunden-Zeitzonen berücksichtigt. Fehlende Messwerte werden nicht als null interpretiert.
- Historische Tarifkosten und separat berechnete Kosten zum Referenztarif bleiben getrennt. Bestehende Energie-, Kosten- und Temperaturdiagramme sowie CSV-Export bleiben erhalten.
- **Größte Stromverbraucher:** für den ausgewählten Zeitraum per Klick abrufbar, keine Hintergrundabfrage. Berücksichtigt vorhandene eindeutige kumulative Wh/kWh-Sensoren der konfigurierten Verbraucher (auch direkt als Verbraucher-Entität). Nur vollständig erfasste Zähler werden gereiht; Teilwerte separat. Maximal 40 eindeutige Zähler pro Abfrage, begrenzte Recorder-Abfrage in Vierergruppen; ausgelassene Zähler werden gezählt. Keine Addition möglicherweise überlappender Messkreise. Bis zu vier Jahre alte Zeiträume abrufbar, soweit Recorder-Statistiken vorhanden. Das Modul kann unter Einstellungen → Dashboard → Detailbereiche ausgeblendet werden.
- **Monatsziele und Fortschritt:** wenn bestehende Energieziele aktiviert sind, zeigt der laufende Monatsbericht Verbrauch, archivierte Bezugskosten und Autarkie gegenüber den konfigurierten Zielwerten. Nur bei vollständigen bisherigen Messstunden; keine Hochrechnung.
- **Drucken / PDF:** separate schlichte Druckansicht für die ausgewählte Periode mit Kennzahlen, Abdeckung, Periodenvergleich, ggf. Zielen und zuvor geladener Verbraucher-Rangliste. Im neuen Fenster „Drucken / als PDF speichern“ wählen und den PDF-Drucker des Browsers verwenden. Keine serverseitige PDF-Datei oder zusätzliche Bibliothek; Pop-ups und PDF-Druck müssen vom Browser unterstützt werden. CSV für sämtliche geladenen Perioden bleibt verfügbar.
- Keine Änderung bestehender Sensorzuordnungen, Lernarchive, Benachrichtigungen oder Steuerungen. Neue UI-Kernbegriffe auch auf Englisch und Italienisch; Druckbericht Deutsch.
- Installation: GitHub-Dateien aktualisieren, Release **v4.8.0** erstellen, HACS-Update einspielen, Home Assistant neu starten und Browser aktualisieren.

Validierung: 74 Python-Tests und 21 JavaScript-Testdateien, einschließlich ISO-Wochen, 23-/25-Stunden-Tagen, Teilperioden, lückenhaften Zählerständen, Wh/kWh, Auswahl, Ziele, Verbraucher-Rangliste und sicherer Druck-HTML-Ausgabe. Kein Live-Test mit Home Assistant, echtem Recorder oder Browser-PDF-Druck.

## v4.9.0 – Persönliche Benutzerprofile

- Unter **Übersicht → Ansicht anpassen → Persönliche Profile** stehen Vorlagen (PV-Fokus, Kompakt, Analyse) und bis zu fünf benannte Favoriten zur Verfügung. Ein Favorit speichert die aktuelle Darstellung, Reihenfolge, Größen, Farbe, Sprache und Sichtbarkeit; er kann geladen, ersetzt oder entfernt werden. Die Installationseinstellungen bleiben immer maßgeblich; ausgeblendete/nicht freigegebene Module werden nicht aktiviert.
- **Ansicht exportieren/importieren:** JSON-Datei mit ausschließlich Darstellungspräferenzen und Favoriten. Keine Entitäten, Tarife, Zugangsdaten, Automatikfreigaben oder Lernarchive. Import ersetzt die lokale Ansicht; bei aktiver Synchronisierung wird die importierte Ansicht ebenfalls synchronisiert. Dateiformat und Größe werden geprüft, unbekannte Felder verworfen.
- **Geräteübergreifende Synchronisierung:** standardmäßig auf jedem Browser aus. Bestehende lokal gespeicherte Ansichten werden übernommen. Auf dem ersten Gerät „Diese Ansicht zum Serverprofil machen“ wählen, auf weiteren Geräten mit demselben HA-Konto „Serverprofil laden und synchronisieren“. Jede Wahl ersetzt ausdrücklich die jeweilige Zielansicht. Die Funktion kann pro Browser deaktiviert werden, ohne gespeichertes Serverprofil zu löschen.
- Serverprofil ausschließlich je authentifiziertem HA-Benutzer und Installation; keine mitgesendete Benutzer-ID. Das bestehende adminpflichtige Panel und seine Berechtigungen bleiben unverändert. Speicherung lokal in Home Assistant, keine externe API. Favoriten werden mitgespeichert.
- Wenn aktiviert, werden Änderungen kurz verzögert gespeichert und auf der Übersicht bei geöffnetem Dashboard ungefähr im Minutentakt abgeglichen (nicht während des Layouteditors). Bei Offline-Fehlern bleibt die lokale Ansicht erhalten; ausstehende Änderungen werden bei späterer Gelegenheit erneut versucht. Revisionsprüfung verhindert gleichzeitiges unbemerktes Überschreiben; bei Konflikt ist die automatische Synchronisierung pausiert, bis bewusst lokale oder Serveransicht gewählt wird. Die Serveransicht wird nur nach erfolgreichem Speichern als aktuell markiert.
- Responsive Darstellung bleibt wie bisher: auf schmalen Bildschirmen einspaltig, dieselbe Reihenfolge. Keine zusätzlichen Abfragen bei deaktivierter Synchronisierung.
- Installation: GitHub-Dateien aktualisieren, Release **v4.9.0** erstellen, HACS-Update einspielen, Home Assistant neu starten und Browser aktualisieren.

Validierung: 77 Python-Tests und 22 JavaScript-Testdateien, einschließlich Benutzertrennung, Neustart-Speicherung, Revisionskonflikte, Schreibfehler, Sanitizing, Opt-in, Abgleich simulierter zweier Browser, Import und Favoriten. Kein End-to-End-Test mit einem tatsächlichen HA-System oder mehreren realen Geräten.

## v5.0.0 – BamLabs Smart Energy Assistant

- Optional unter **Einstellungen → Dashboard → Smart Energy Assistant** aktivieren (standardmäßig deaktiviert). Separate Schalter für Verbraucherempfehlungen, vorausschauende Hinweise und Kostenvergleich; individueller PV-Sicherheitsabschlag (0–80 %, Standard 25 %). Der Assistent erscheint im vorhandenen Reiter **Assistent** zusätzlich zum Tagescockpit, sofern freigegeben. Keine zusätzliche Berechnung auf der schnellen Übersicht.
- 48 vollständige Stunden ab der nächsten vollen Stunde, gruppiert nach lokalen Kalendertagen. Nutzt vorhandene PV-/Wetterprognose, erlerntes stündliches Hauslastprofil, tatsächlichen Akku-Ladestand, Speicherreserve, konfiguriertes Maximum, Leistung und Wirkungsgrad. Aktueller SOC bis zur nächsten vollen Stunde als unverändert angenommen. Keine Netzladung im Modell; kein Speicher erforderlich.
- Basisszenario und vorsichtiges Szenario (PV mindestens um eingestellten Sicherheitsabschlag reduziert oder vorhandene, niedrigere Tages-Untergrenze). Hinweise auf prognostizierten Netzbezug, Mindestreserve und PV-Unterdeckung. Das vorsichtige Szenario ist kein garantierter Worst Case und keine kalibrierte Wahrscheinlichkeit.
- Vorschläge für verschiebbare, konfigurierte Geräte mit Leistung, auf volle Stunden aufgerundeter Laufzeit, Priorität, Zeitfenster und Mindest-SOC. Heizungsentität ausgenommen. Modellierter vorsichtiger Einspeiseüberschuss wird zwischen PV-Zeitfenstern reserviert, damit er nicht doppelt eingeplant wird. Keine Übernahme von Lernwerten eines Einzelgeräts aus der auf Abruf verfügbaren Verbraucher-Lernanalyse; verwendet konfigurierte Leistung/Laufzeit und gelerntes Hauslastprofil.
- Bei dynamischem Tarif und vollständiger Preisabdeckung aller zulässigen Kandidaten ggf. günstigere Netzstrom-Zeitfenster als unabhängige Rechenbeispiele gegenüber dem frühesten zulässigen Fenster. Keine Reservierung für Tarif-Alternativen; diese planen keine Akku- oder Hauslaständerungen. PV-Kostendifferenz ist vollständige PV-Nutzung statt hypothetischem Netzbezug abzüglich entgangener Einspeisevergütung; keine nachgewiesenen Einsparungen. Modellierte Nettokosten nur bei vollständiger Tarifabdeckung der jeweiligen Prognosestunden, ohne Grundgebühren. Fehlende Tarife verkürzen nicht den Energieausblick.
- Lücken in Leistungsprognosen beenden den Ausblick vor der fehlenden Stunde. Bei veralteten Wetterdaten oder ungültigem Speicher-Ladestand keine Planung. Abdeckung und Zeitpunkt der Berechnung werden angezeigt. Über fünf Minuten alte Ansichten und bereits begonnene Zeitfenster werden nicht als aktuelle Empfehlungen dargestellt.
- Ausschließlich regelbasierte lokale Modellrechnung, keine externe KI-API, keine zusätzlichen Push-Nachrichten, keine Automatikfreigaben, keine Schalt-, Heizungs- oder Speicherbefehle. Hauslastprofil kann Verbraucher bereits enthalten; Energie- und Kostenprognosen gelten vor zusätzlicher Verbraucherplanung.
- Installation: GitHub-Dateien aktualisieren, Release **v5.0.0** erstellen, HACS-Update einspielen, Home Assistant neu starten und Browser aktualisieren.

Validierung: 84 Python-Tests und 23 JavaScript-Testdateien, einschließlich 48-Stunden-Abdeckung, Prognoselücken, Akku-Grenzen, fehlender Tarife, gemeinsamer PV-Reservierung, separater Tarif-Alternativen, optionaler Funktionen, Lade-Scope und veralteter Zeitfenster. Kein Live-Test mit einem tatsächlichen HA-System.

## v5.1.0 – Intelligente Heizungsplanung

- Unter **Einstellungen → Heizung → Intelligente Heizungsplanung** optional den 72-Stunden-Heizungsplan aktivieren (standardmäßig aus). PV-Spielraum, Kostenvergleich und Heizartenvergleich separat abschaltbar. Die neue Ansicht erscheint im Reiter **Heizung → 72-Stunden-Heizungsplan** und ist über Dashboard-Detailbereiche ausblendbar. Keine zusätzliche Abfrage auf der Übersicht.
- Wetterbasierte Wärmemengen für die nächsten 72 vollständigen Stunden ab der nächsten vollen Stunde, nach lokalen Tagen gegliedert. Grundlage: konfigurierter Wärmeverlust in kW/K und Heizgrenze oder gelernter stündlicher Anteil einer direkt-elektrischen Heizung (mindestens fünf passende Messstunden pro 5-Grad-Temperaturklasse, maximal 200 jüngste Werte). Gelernte direkte Elektroheizung beschreibt nicht den Wärmebedarf weiterer Wärmequellen. Fehlende Temperatur-/Lerndaten bleiben fehlend; Teilwerte und Messabdeckung angezeigt.
- Variable Energiekosten alternativer Heizarten für denselben modellierten Wärmebedarf: direkte Elektroheizung (1 kWh Strom pro kWh Wärme), Wärmepumpe (konfigurierter angenommener COP des Prognosezeitraums, getrennt von bisheriger JAZ), Pellets (Preis, Heizwert und Wirkungsgrad). Fest- oder vorhandene dynamische Stundenpreise. Fehlende Stundenpreise und unbekannter Pelletpreis ergeben Teilwerte bzw. keine Kostenangabe; nur vollständige gleich lange Abdeckung vergleichen. Keine Anschaffung, Wartung, Hilfsenergie, Heizkurvenberechnung oder Investitionsberatung.
- Für den stündlichen Heizartenvergleich nur tatsächlich vorhandene Heizarten explizit markieren (alle drei standardmäßig aus). Thermische Leistungsgrenzen: bestehende elektrische Nennleistung bei Direktheizung sowie neue konfigurierbare Werte für Wärmepumpe und Pelletsofen; 0 = unbekannt, daher keine Auswahl als günstigstes Modell. Nur Heizarten mit ausreichend konfigurierter Leistung und vollständigen Preisen für alle geeigneten Quellen können verglichen werden. Kostenvergleich zählt Stunden des günstigsten Modells, keine Umschaltempfehlung oder Betriebsfreigabe. Optional zugeordneter Pelletsofen-Status wird lediglich angezeigt; nicht in eine Betriebsfreigabe umgedeutet.
- PV-Spielraum: vorsichtiger PV-Ertrag mit dem vorhandenen Sicherheitsabschlag aus dem Smart Energy Assistant und einer ggf. niedrigeren Prognosebandgrenze. Nach erlernter Hauslast und modellierter Akkuladung verbleibende Einspeisung. Bei ungültigem SOC oder einer PV-/Lastlücke keine Fortsetzung der Speicherrechnung. Der aktuelle SOC wird bis zur nächsten vollen Stunde als unverändert angenommen. Heizfenster nur bei modelliertem Wärmebedarf und mindestens eingestelltem Restüberschuss. Zusätzlich theoretisch abdeckbare Wärme für Elektroheizung/Pumpe, begrenzt durch stündlichen Wärmebedarf und konfigurierte thermische Leistung. Das Hauslastprofil kann die bestehende Heizung enthalten: diese zusätzliche Last wird separat betrachtet, nicht vom Netzstrom-Kostenvergleich abgezogen und nicht gleichzeitig mit Verbraucherplänen reserviert.
- Keine automatische Schaltung, Sollwert- oder Heizkurvenänderung, kein Eingriff in Sicherheitsfunktionen des Pelletsofens. Keine Aufforderung, notwendige Heizleistung zu verschieben. Alte Heizungsstatistiken, Einstellungen, Lernarchive und Automatikfreigaben bleiben erhalten.
- Installation: GitHub-Dateien aktualisieren, Release **v5.1.0** erstellen, HACS-Update einspielen, Home Assistant neu starten und Browser aktualisieren.

Validierung: 89 Python-Tests und 24 JavaScript-Testdateien, einschließlich vollständiger und unvollständiger Wetter-/Tarifdaten, Wärmemodell, Pelletkosten, Leistungsgrenzen, Akku-/PV-Bilanz, optionalem Kostenvergleich und Darstellung. Kein Live-Test mit einem tatsächlichen HA-System oder Heizgerät.

## v5.2.0 – Intelligenter Speichermanager PRO

- **Einstellungen → Speicher → Speichermanager PRO** optional aktivieren (standardmäßig aus). Nacht-/24-Stunden-Reserve, Zyklenanalyse und Tarif-Simulation getrennt schaltbar. Die neue Ansicht erscheint im Reiter **Speicher**, auch wenn der alte Speicherausblick und die Wetterreserve ausgeblendet sind. Keine Zusatzabfrage auf der Übersicht.
- 72 vollständige Stunden ab der nächsten vollen Stunde. Basismodell mit konfigurierter Mindestreserve; vorsichtiges Modell mit PV-Sicherheitsabschlag bzw. niedrigerer Tages-Untergrenze sowie saisonaler Zusatzreserve. Berücksichtigt Lade-/Entladeleistung, Ladegrenze, Kapazität und Wirkungsgrad. Aktueller SOC bis zur nächsten vollen Stunde unverändert angenommen. Prognoselücken beenden die Simulation; veraltetes Wetter oder fehlender SOC verhindern die Prognose.
- Saisonstrategie automatisch (Kalendermonate, Südhalbkugel bei negativer Breite berücksichtigt) oder manuell Sommer, Übergangszeit, Winter. Individuelle Zusatzreserve als Prozentpunkte auf die konfigurierte Mindestreserve (Standard 0/5/10), maximal bis zur konfigurierten Ladegrenze. Das ist ausschließlich eine Modellreserve, keine Änderung des realen Wechselrichters.
- Ziel-SOC für die kommende Nacht (18–06 Uhr, bei bereits begonnener Nacht verbleibende volle Stunden) und die nächsten 24 vollen Stunden aus vorsichtiger PV-/Lastprognose. Nur mit vollständiger Abdeckung; Leistungs- und Kapazitätsgrenzen können Netzbezug unvermeidbar machen. Keine Garantie für Autarkie.
- Optionaler dynamischer Tarifvergleich (standardmäßig aus): lückenlos bepreister Prognoseabschnitt ab Planbeginn mit mindestens zwei Stunden. Diskrete Simulation vergleicht PV-only-Basis und theoretische Netzladung bei **exakt gleicher Anfangs- und Endenergie**, gleicher vorsichtiger PV-/Lastannahme, Mindestreserve und Ladegrenze. Berücksichtigt Wirkungsgrad, Einspeisevergütung und konfigurierten Durchsatz-Verschleißkostensatz. Fehlende Tarife verkürzen nicht die eigentliche 72-Stunden-Prognose; der Tarifvergleich endet vorher. Ladefenster sind reine Modellresultate, ohne Prüfung von Anschlussleistung, Herstellerfreigaben, Netzbetreiberregeln oder realen Geräten. Keine Netzladung ausgelöst, keine garantierte Optimierung oder nachgewiesene Einsparung.
- Lade-/Entladeanalyse der letzten 7 und 30 × 24 abgeschlossenen Stunden aus dem lokalen vorhandenen Stundenarchiv, sofern kumulative Lade-/Entladezähler erfasst wurden. Abdeckung je Zähler und gemeinsame Messstunden ausgewiesen. Äquivalente Entladezyklen = gemessene Entladeenergie / aktuelle Kapazität; äquivalente Durchsatzzyklen = (Lade- plus Entladeenergie gemeinsamer Stunden) / (2 × aktuelle Kapazität). Teilwerte sind keine vollständigen Periodenwerte; keine SOH-, Alterungs- oder Lebensdauerprognose. Nach Zähler-/Kapazitätswechsel können historische Werte unvergleichbar sein.
- Bestehende Speicherfunktionen, Sensorzuordnungen, Vorzeichenregeln, Automatikfreigaben und Lernarchive bleiben unverändert. Keine automatische Schaltung oder Änderung von Wechselrichter-Parametern.
- Installation: GitHub-Dateien aktualisieren, Release **v5.2.0** erstellen, HACS-Update einspielen, Home Assistant neu starten und Browser aktualisieren.

Validierung: 95 Python-Tests und 25 JavaScript-Testdateien, einschließlich saisonaler Modellreserve, Nacht-/Tagesziel, Kapazitäts-/Leistungsgrenzen, Messlücken, Tarifvergleich mit gleicher Endenergie und Zyklenabdeckung. Kein Live-Test mit einem tatsächlichen HA-System oder Wechselrichter.

## v5.3.0 – Intelligenter Stromtarifmanager

- Optional unter **Einstellungen → Tarife → Stromtarifmanager aktivieren**.
- Die neue Ansicht liegt unter **Energiemanagement → Energieplanung**, ohne zusätzlichen Hauptmenüpunkt. Die Daten werden nur auf dieser Seite bei aktivem Modul geladen; fehlende oder veraltete Daten werden gekennzeichnet.
- Der konfigurierte Tarifsensor muss das Attribut `prices` als Liste von Objekten mit `start` (ISO-Stundenbeginn mit Zeitzone) und `price` (vollständiger variabler Bezugspreis EUR/kWh, einschließlich variabler Abgaben) liefern. Negative Preise sind zulässig; keine automatische Umrechnung von Börsenpreisen. Beispiel: `[{"start":"2026-12-22T14:00:00+01:00","price":0.18}]`.
- Aktueller Preis, günstigste/teuerste verfügbare Stunde, Preisverlauf der nächsten 48 vollen Stunden, bis zu drei überschneidungsfreie günstigste zusammenhängende Preisfenster (1–12 Stunden) über die nächsten 168 vollen Stunden. Nicht veröffentlichte Stunden bleiben leer.
- Optionale Tages- und 7-Tage-Kostenprognose: vorsichtiger PV-Ertrag, gelerntes Lastprofil und modellierter Speicherbetrieb ohne zusätzliche Netzladung. Gleiche modellierte Netzbezugsmengen und gleiche Einspeisung in beiden Tarifen. Festpreisreferenz aus Finanzmanager oder Bezugspreis; Grundgebühren nicht eingerechnet. Teilbeträge nur für gemeinsame Preis- und Energiestunden; keine Extrapolation fehlender Preise. Wetter-, Last- und SOC-Lücken können den Modellzeitraum begrenzen.
- Optionale Verbraucherfenster über die nächsten 48 vollen Stunden: flexible Geräte mit Leistung, Laufzeit, Zeitfenster und Mindest-SOC. PV-Fenster reservieren verbleibende Einspeisung nach Haus und Speicher in Prioritätsreihenfolge. Alternative Netzfenster vergleichen nur vollständig bepreiste, zulässige Zeitfenster; je Gerät getrennte Szenarien mit angenommenem vollständigem Netzbezug und auf volle Stunden gerundeter Laufzeit. Kein gemeinsamer Schaltplan; keine zusätzlichen Verbraucherlasten im Kostenvergleich.
- Unter **Einstellungen → Dashboard → Benachrichtigungszentrum** können die Grenzen für niedrige und hohe Preise (Vorgabe 0,12 und 0,35 EUR/kWh) eingestellt und beide Meldungen separat aktiviert werden. Benachrichtigungen setzen aktiven dynamischen Tarif, gültigen aktuellen Stundenpreis, aktiviertes Benachrichtigungszentrum und gültigen Notify-Dienst voraus. Je Art maximal einmal pro lokalem Tag im eingestellten Versandzeitfenster; keine Meldung bei fehlendem Preis. Alle neuen Meldungen sowie das Modul sind standardmäßig aus.
- Bestehende Automatik, Wechselrichtersteuerung und Geräteeinstellungen bleiben unverändert. Nur Modellrechnungen, keine garantierte Einsparung.
- Installation: GitHub-Dateien aktualisieren, Release **v5.3.0** erstellen, HACS-Update einspielen, Home Assistant neu starten und Browser aktualisieren.
