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
