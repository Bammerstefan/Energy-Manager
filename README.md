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
