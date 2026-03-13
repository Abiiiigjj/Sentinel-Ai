# Auftragsverarbeitungsvertrag (AVV)
## gemaess Art. 28 DSGVO

**Vorlage — vor Inbetriebnahme mit tatsaechlichen Daten ausfuellen**

---

## Vertragsparteien

**Verantwortlicher (Auftraggeber):**
Name / Kanzleiname: ___________________________________
Anschrift: ___________________________________
Vertreten durch: ___________________________________
Kontakt Datenschutz: ___________________________________

(nachfolgend "Verantwortlicher")

**Auftragsverarbeiter:**
SentinelAI Box — Lizenzgeber / Betreiber der Software
Kontakt: [Kontaktdaten Softwareanbieter]

(nachfolgend "Auftragsverarbeiter")

---

## § 1 Gegenstand und Dauer der Verarbeitung

### 1.1 Gegenstand
Der Auftragsverarbeiter stellt dem Verantwortlichen die Software "SentinelAI Box" zur
Verfuegung. Diese ermoeglicht die lokale, KI-gestuetzte Verarbeitung von Steuerdokumenten
und anderen Geschaeftsunterlagen.

Konkrete Verarbeitungsschritte:
- OCR-Texterkennung aus Bild- und PDF-Dokumenten
- Automatische Erkennung personenbezogener Daten (PII-Detection)
- Maskierung erkannter PII in Vektordaten
- Semantische Suche ueber Dokumentinhalte (RAG)
- Audit-Protokollierung aller Verarbeitungsvorgaenge

### 1.2 Laufzeit
Dieser Vertrag gilt ab Inbetriebnahme der Software und endet mit Beendigung der
Softwarenutzung oder auf schriftliche Kuendigung mit einer Frist von 30 Tagen.

---

## § 2 Art und Zweck der Verarbeitung

### 2.1 Art der Verarbeitung
- Erhebung: Hochladen von Dokumenten ueber die Benutzeroberflaeche
- Speicherung: SQLite-Datenbank und ChromaDB-Vektordatenbank (lokal)
- Verarbeitung: Texterkennung, PII-Analyse, semantische Einbettung
- Loeschung: DSGVO-konforme vollstaendige Loeschung auf Anfrage

### 2.2 Zweck
Unterstuetzung des Verantwortlichen bei der digitalen Verwaltung und Analyse von
Mandantendokumenten im Rahmen der steuerberatenden Taetigkeiten.

---

## § 3 Kategorien betroffener Personen und Datenkategorien

### 3.1 Betroffene Personen
- Mandanten des Verantwortlichen
- Mitarbeiter von Mandanten (soweit in Dokumenten enthalten)
- Vertragspartner des Verantwortlichen

### 3.2 Datenkategorien

**Gewoehnliche personenbezogene Daten (Art. 4 Nr. 1 DSGVO):**
- Namen (Vor- und Nachname, Firmennamen)
- Anschriften (Strasse, PLZ, Ort)
- Kontaktdaten (Telefon, E-Mail)
- Steueridentifikationsnummern
- IBAN / BIC (Bankverbindungen)

**Finanzdaten (erhoehte Schutzbeduerfnis):**
- Einkommens- und Gehaltsangaben
- Kontosalden und Transaktionsdaten
- Umsatz-, Gewinn- und Verlustangaben
- Steuerbetraege, Nachzahlungen, Erstattungen

**Besondere Kategorien (Art. 9 DSGVO):**
- Werden nicht gezielt verarbeitet; koennen in Freitext von Dokumenten enthalten sein
- Bei Erkennung: automatische Maskierung durch PII-Service

---

## § 4 Weisungsrecht

### 4.1
Die Verarbeitung personenbezogener Daten durch den Auftragsverarbeiter erfolgt
ausschliesslich auf dokumentierte Weisung des Verantwortlichen.

### 4.2
Die bestimmungsgemasse Nutzung der Software gemaess Dokumentation gilt als
dokumentierte Weisung.

### 4.3
Weisungen werden schriftlich oder per E-Mail erteilt. Der Auftragsverarbeiter
informiert den Verantwortlichen unverzueglich, wenn eine Weisung nach seiner Auffassung
gegen DSGVO oder anwendbares Datenschutzrecht verstosst.

---

## § 5 Vertraulichkeit

### 5.1
Der Auftragsverarbeiter stellt sicher, dass die zur Verarbeitung befugten Personen
zur Vertraulichkeit verpflichtet sind oder einer angemessenen gesetzlichen
Schweigepflicht unterliegen.

### 5.2
Da SentinelAI Box als lokale Software betrieben wird, erfolgt die Verarbeitung
ausschliesslich durch den Verantwortlichen selbst oder von ihm authorisierte Personen.

---

## § 6 Technische und organisatorische Massnahmen (TOMs)

Der Auftragsverarbeiter trifft folgende TOMs gemaess Art. 32 DSGVO:

### Pseudonymisierung und Verschluesselung
- Automatische Maskierung erkannter PII in Vektordatenbank ([PERSON], [IBAN], etc.)
- Originaldokumente verbleiben im verschluesselten Dateisystem des Betreibers
- Backup-Verschluesselung mit AES-256 (bei aktivierter GPG_PASSPHRASE)

### Vertraulichkeit
- Localhost-Binding (127.0.0.1): kein Zugriff von aussen
- Non-root Docker-Container
- Memory-Limits pro Container

### Integritaet
- Unveraenderliches Audit-Log (SQLite-Trigger verhindern UPDATE/DELETE)
- SHA-256-Checksummen fuer Backups
- Input-Validierung und Magic-Byte-Pruefung bei Datei-Uploads

### Verfuegbarkeit und Belastbarkeit
- Docker health checks
- Automatischer Neustart (restart: unless-stopped)
- Log-Rotation (max-size: 50m, max-file: 5)

### Loeschkonzept
- DSGVO Art. 17: Vollstaendige Loeschung aus SQLite + ChromaDB + Dateisystem
- Verifizierter Delete mit Post-Check in ChromaDB
- Audit-Eintrag bei jeder Loeschung (Nachweispflicht)

### Datensparsamkeit
- PII wird erkannt und maskiert, bevor es in Vektordaten einfliesst
- Keine Protokollierung von Dokumentinhalten in Logs

---

## § 7 Subauftragnehmer

### 7.1
Da SentinelAI Box vollstaendig lokal betrieben wird, werden **keine Subauftragnehmer**
eingesetzt. Alle Verarbeitungsschritte laufen auf der Hardware des Verantwortlichen.

### 7.2
Das KI-Modell (Mistral NeMo 12B via Ollama) wird lokal ausgefuehrt.
Es werden keine Anfragen an externe KI-APIs (OpenAI, Anthropic, etc.) gestellt.

---

## § 8 Unterstuetzung des Verantwortlichen

Der Auftragsverarbeiter unterstuetzt den Verantwortlichen angemessen bei:

- **Art. 32 DSGVO:** Sicherheit der Verarbeitung (durch bereitgestellte TOMs)
- **Art. 33/34 DSGVO:** Meldepflicht bei Datenschutzverletzungen
- **Art. 35 DSGVO:** Datenschutz-Folgenabschaetzung (auf Anfrage)
- **Betroffenenrechte (Art. 15-22 DSGVO):** Export- und Loeschfunktionen in der Software

---

## § 9 Loeschung und Rueckgabe

### 9.1
Nach Beendigung der Nutzung sind saemtliche verarbeiteten Daten auf Weisung des
Verantwortlichen zu loeschen oder zurueckzugeben.

### 9.2
Der Auftragsverarbeiter bestaetigt die vollstaendige Loeschung schriftlich.

### 9.3
Gesetzliche Aufbewahrungspflichten (HGB §257, AO §147) bleiben unbehrt.
Entsprechende Dokumente sind vor Loeschung zu pruefen.

---

## § 10 Kontrollrechte

### 10.1
Der Verantwortliche ist berechtigt, die Einhaltung der DSGVO-Anforderungen und
dieses Vertrags zu kontrollieren.

### 10.2
Als Kontrollmassnahmen gelten insbesondere:
- Einsicht in das Audit-Log ueber die Software-Oberflaeche
- Einsicht in die DSGVO-Export-Funktion (Art. 20)
- Uebermittlung von Nachweisen durch den Auftragsverarbeiter auf Anfrage

---

## § 11 Datenpannen und Meldepflichten

### 11.1
Der Auftragsverarbeiter informiert den Verantwortlichen unverzueglich (spaetestens
innerhalb von 24 Stunden nach Bekanntwerden) ueber Verletzungen des Schutzes
personenbezogener Daten.

### 11.2
Da SentinelAI Box lokal betrieben wird, liegt die Sicherung der Hardware
(Zugangssicherung, Einbruchsschutz) im Verantwortungsbereich des Verantwortlichen.

---

## § 12 Schlussbestimmungen

### 12.1
Aenderungen und Ergaenzungen dieses Vertrags beduerften der Schriftform.

### 12.2
Sollten einzelne Bestimmungen dieses Vertrags unwirksam sein, beruehrt dies nicht
die Wirksamkeit der uebrigen Bestimmungen.

### 12.3
Es gilt das Recht der Bundesrepublik Deutschland.

---

**Ort, Datum:** _______________________

**Verantwortlicher:** _______________________

**Auftragsverarbeiter:** _______________________

---

*Vorlage erstellt fuer SentinelAI Box — Anpassung an konkrete Verhaeltnisse erforderlich.*
*Rechtliche Pruefung durch einen Datenschutzbeauftragten oder Rechtsanwalt empfohlen.*
