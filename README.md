# CareLink

CareLink vermittelt Nachbarschaftshilfe. Der Prototyp enthält unter anderem Registrierung, Anmeldung, Hilfsanfragen und Bewertungen. Das gewichtete Matching und die KI-Textanalyse aus Kapitel 5 sind noch offen.

## Lokale Einrichtung unter Windows (PowerShell)

Für die Entwicklung eine eigene leere PostgreSQL-Datenbank mit einem Benutzer anlegen, der Tabellen erstellen darf. Die folgenden Schritte verwenden Python 3.12 und Psycopg 3. Eine bestehende .env beibehalten und die Einstellungen abgleichen.

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Den erzeugten Wert lokal als JWT_SECRET in backend/.env eintragen. DATABASE_URL an die eigene Testdatenbank anpassen. Für den angegebenen Treiber beginnt die URL mit postgresql+psycopg://. Keine Zugangsdaten einchecken.

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

API-Dokumentation unter http://127.0.0.1:8000/docs öffnen. Für das Frontend in einem zweiten Terminal im Projektverzeichnis mit installiertem Node.js und npm starten.

```powershell
cd frontend
npm ci
npm run dev
```

Frontend unter http://localhost:3000 öffnen. Nur fiktive Adressen verwenden. Der Geocoding-Dienst sendet Adressen an Nominatim.

## Dokumentation

[Kapitel 6.1 – Entwicklungsumgebung und Projektstruktur](docs/6-1-projektstruktur.md)
