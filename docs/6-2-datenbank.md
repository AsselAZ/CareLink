## 6.2 Implementierung der Datenbank

### 6.2.1 Helferprofile, Hilfskategorien und Verfügbarkeiten

Für die Umsetzung des in Abschnitt 5.3 beschriebenen Datenmodells wurde das bestehende Datenbankschema um vier Tabellen erweitert. Die Tabelle helper_profiles verwendet die Benutzer-ID als Primärschlüssel. Dadurch kann jedem Benutzer höchstens ein Helferprofil zugeordnet werden. Ein zusammengesetzter Fremdschlüssel verweist auf die Kombination aus Benutzer-ID und Rolle in der Tabelle users. Eine zusätzliche Prüfbedingung beschränkt die Rolle im Helferprofil auf den Wert „helper“.

Bei der Registrierung eines Helfers speichert das Backend das Benutzerkonto und das zugehörige Profil in einer gemeinsamen Transaktion. Für bereits vorhandene Helferkonten legt die Alembic-Migration die Profile nachträglich an.

Die in Abbildung 6 dem Helferprofil zugeordneten Standortkoordinaten werden über die Benutzeradresse aus der Tabelle addresses abgerufen. Damit genügt es, die Koordinaten bei einer Adressänderung an einer Stelle zu aktualisieren.

Die Tabelle categories enthält die sechs in Abschnitt 5.3 festgelegten Hilfskategorien. Die Zuordnungstabelle helper_categories verbindet Helferprofile mit den angebotenen Kategorien. Ihr zusammengesetzter Primärschlüssel verhindert, dass einem Helfer dieselbe Kategorie mehrfach zugeordnet wird.

Die Tabelle availabilities speichert für jedes Zeitintervall die Helfer-ID sowie den Beginn und das Ende als Zeitstempel mit Zeitzone. Eine Prüfbedingung stellt sicher, dass das Ende nach dem Beginn liegt. Ein Helfer kann mehrere Zeitintervalle hinterlegen.
