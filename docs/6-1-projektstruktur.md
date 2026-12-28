# 6 Implementierung

Dieses Kapitel beschreibt die Umsetzung des in Kapitel 5 entwickelten Systementwurfs. Ausgangspunkt ist ein bestehender Prototyp von CareLink, der bereits die Registrierung, die Anmeldung und die Verwaltung von Hilfsanfragen unterstützt.

## 6.1 Entwicklungsumgebung und Projektstruktur

Der Quellcode von CareLink wird mit Git verwaltet. Das gemeinsame Repository enthält die Verzeichnisse `frontend`, `backend` und `docs`. Die Trennung von Benutzeroberfläche und serverseitiger Verarbeitung ermöglicht es, beide Komponenten während der Entwicklung unabhängig voneinander zu starten.

Das Frontend basiert auf Next.js und React. Die in TypeScript implementierten Seiten befinden sich unter `frontend/src/app`. Für die Anmeldung sendet das Frontend über das Modul `auth.ts` eine HTTP-Anfrage an den Endpunkt `/auth/login` des Backends.

Im Backend führt das Modul `app/main.py` die einzelnen FastAPI-Router zusammen. Das Verzeichnis `api` enthält die Endpunkte. Die Pydantic-Schemata in `schemas` legen fest, welche Daten die Schnittstellen erwarten. Die SQLAlchemy-Modelle in `models` bilden die Datenbanktabellen ab. Für die Geokodierung von Adressen und die Berechnung räumlicher Entfernungen stehen gesonderte Funktionen im Verzeichnis `services` zur Verfügung.

Für die Überprüfung des Backends wurde eine isolierte Python-3.12-Umgebung eingerichtet. Die direkten Abhängigkeiten wurden in `requirements.txt` erfasst. Die Anwendung liest die Datenbankverbindung und den Schlüssel für die Signatur der Anmeldetoken aus Umgebungsvariablen. Eine Beispieldatei dokumentiert die erforderlichen Einstellungen.

Zur Überprüfung des Datenbankaufbaus wurde aus den vorhandenen Alembic-Migrationen ein SQL-Skript erzeugt und in einer leeren PostgreSQL-Testdatenbank ausgeführt. Dabei entstanden zehn Anwendungstabellen sowie eine Tabelle zur Verwaltung des Migrationsstands. Der Test überprüfte den Aufbau des bestehenden Schemas. Der Abgleich mit dem Datenmodell aus Abschnitt 5.3 folgt in Abschnitt 6.2.
