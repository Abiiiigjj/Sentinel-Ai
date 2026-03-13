# Verarbeitungsverzeichnis gemaess Art. 30 DSGVO

**Vorlage — vor Inbetriebnahme mit tatsaechlichen Daten ausfuellen**
**Verantwortlicher fuehrt dieses Verzeichnis und aktualisiert es regelmaessig.**

---

## 1. Angaben zum Verantwortlichen (Art. 30 Abs. 1 lit. a DSGVO)

| Feld | Wert |
|---|---|
| Name / Kanzleiname | ___________________________ |
| Anschrift | ___________________________ |
| Telefon | ___________________________ |
| E-Mail | ___________________________ |
| Vertreten durch | ___________________________ |
| Ust-IdNr. / Steuer-Nr. | ___________________________ |

---

## 2. Datenschutzbeauftragter (Art. 30 Abs. 1 lit. a DSGVO)

| Feld | Wert |
|---|---|
| Name DSB | ___________________________ (falls vorhanden) |
| Kontakt DSB | ___________________________ |
| Bestelldatum | ___________________________ |

*Hinweis: Steuerberatungsgesellschaften mit mehr als 20 Mitarbeitern, die regelmaessig
personenbezogene Daten verarbeiten, sind zur Bestellung eines DSB verpflichtet (§ 38 BDSG).*

---

## 3. Auftragsverarbeiter (Art. 30 Abs. 1 lit. d DSGVO)

| Auftragsverarbeiter | Gegenstand | AVV vorhanden |
|---|---|---|
| SentinelAI Box Anbieter | Lokale Dokumentenanalyse (Software) | Ja — docs/AVV_SENTINELAI_TEMPLATE.md |

*Keine weiteren Auftragsverarbeiter fuer diese Verarbeitungstaetigkeit, da vollstaendig lokal.*

---

## 4. Verarbeitungstaetigkeiten

### 4.1 Verarbeitung: Digitale Dokumentenanalyse

| Feld | Beschreibung |
|---|---|
| Bezeichnung | Digitale Analyse und Verwaltung von Mandantendokumenten |
| Zweck | Effiziente Bearbeitung steuerrechtlicher Dokumente, Erkennung relevanter Informationen |
| Rechtsgrundlage | Art. 6 Abs. 1 lit. b DSGVO (Vertrag) + Art. 6 Abs. 1 lit. c DSGVO (rechtliche Pflicht) |
| Beginn | Ab Inbetriebnahme SentinelAI Box |

### 4.2 Verarbeitung: PII-Erkennung und Maskierung

| Feld | Beschreibung |
|---|---|
| Bezeichnung | Automatische Erkennung personenbezogener Daten in Dokumenten |
| Zweck | Datensparsamkeit bei KI-Verarbeitung (Grundsatz Art. 5 Abs. 1 lit. c DSGVO) |
| Rechtsgrundlage | Art. 6 Abs. 1 lit. c DSGVO (berechtigtes Interesse: Datensparsamkeit) |

### 4.3 Verarbeitung: Audit-Protokollierung

| Feld | Beschreibung |
|---|---|
| Bezeichnung | Unveraenderliches Protokoll aller Systemaktionen |
| Zweck | Nachweis datenschutzkonformer Verarbeitung, Rechenschaftspflicht Art. 5 Abs. 2 DSGVO |
| Rechtsgrundlage | Art. 6 Abs. 1 lit. c DSGVO (rechtliche Pflicht: Rechenschaftspflicht) |

---

## 5. Betroffene Personen (Art. 30 Abs. 1 lit. c DSGVO)

- Mandanten des Verantwortlichen (natuerliche Personen und deren Vertreter)
- Mitarbeiter / Gesellschafter von Mandanten-Unternehmen
- Vertragspartner (Lieferanten, Kunden) soweit in Dokumenten enthalten
- Mitarbeiter des Verantwortlichen (soweit in internen Dokumenten erwaehnt)

---

## 6. Datenkategorien (Art. 30 Abs. 1 lit. c DSGVO)

### Gewoehnliche personenbezogene Daten

| Kategorie | Konkrete Daten | Erkannt durch |
|---|---|---|
| Identifikationsdaten | Name, Vorname, Firmenname | spaCy NER [PERSON], [ORGANISATION] |
| Kontaktdaten | Adresse, PLZ, Ort, Telefon, E-Mail | Regex: [ORT], [PLZ], [TELEFON], [EMAIL] |
| Steuerliche Identifikation | Steuernummer (11-stellig), USt-IdNr. | Regex: [STEUER-ID] |
| Bankverbindung | IBAN, BIC | Regex: [IBAN], [BIC] |
| Finanzdaten | Einkommen, Gehalt, Kontostand, Umsatz, Steuerbetrag | Regex: [EINKOMMEN], [KONTOSTAND], [UMSATZ], [STEUERBETRAG] |
| Sozialversicherung | Sozialversicherungsnummer | Regex: [SOZVERS-NR] |

### Besondere Kategorien (Art. 9 DSGVO)

Keine gezielte Verarbeitung besonderer Kategorien. Diese koennen jedoch in
Freitext von Dokumenten enthalten sein (z.B. Behinderungsgrad fuer Steuerermaessigung).
Bei Erkennung: Maskierung analog zu sonstigen PII-Daten.

---

## 7. Empfaenger (Art. 30 Abs. 1 lit. d DSGVO)

**Keine externen Empfaenger.**

Alle Daten verbleiben auf der lokalen Hardware des Verantwortlichen.

| Empfaenger | Kategorie | Rechtsgrundlage |
|---|---|---|
| — | Kein Transfer | Lokale Verarbeitung (keine Weitergabe) |

---

## 8. Drittlandtransfers (Art. 30 Abs. 1 lit. e DSGVO)

**Keine Drittlandtransfers.**

SentinelAI Box ist konzipiert fuer vollstaendig lokalen Betrieb ohne Internetverbindung.
Das KI-Modell (Mistral NeMo 12B) wird lokal ausgefuehrt.

---

## 9. Loeschfristen (Art. 30 Abs. 1 lit. f DSGVO)

| Datenkategorie | Loeschfrist | Rechtsgrundlage |
|---|---|---|
| Steuerbescheide, Jahresabschluesse | 10 Jahre nach Entstehung | AO §147 Abs. 3 |
| Handelsbuecher, Inventare, Bilanzen | 10 Jahre nach Entstehung | HGB §257 Abs. 1 Nr. 1 |
| Buchungsbelege, Rechnungen | 10 Jahre nach Entstehung | HGB §257 Abs. 1 Nr. 4, AO §147 |
| Sonstige Geschaeftsbriefe, Vertraege | 6 Jahre nach Entstehung | HGB §257 Abs. 1 Nr. 2-3 |
| Audit-Logs | Pseudonymisiert, kein Loeschrecht | Rechenschaftspflicht Art. 5 Abs. 2 DSGVO |
| Vektordaten (ChromaDB) | Mit Basisdokument loeschen | Art. 17 DSGVO |

---

## 10. Technische und organisatorische Massnahmen (Art. 30 Abs. 1 lit. g DSGVO)

Verweis auf: `docs/SECURITY_CHANGELOG.md` (ausfuehrliche TOMs-Dokumentation)

Zusammenfassung:

| Schutzziel | Massnahme |
|---|---|
| Vertraulichkeit | Localhost-Binding, non-root Container, kein Cloud-Transfer |
| Integritaet | SQLite-Trigger fuer Audit-Log (kein UPDATE/DELETE), Input-Validierung |
| Verfuegbarkeit | Docker health checks, automatischer Neustart, Log-Rotation |
| Datensparsamkeit | PII-Maskierung vor Vektorisierung |
| Loeschbarkeit | DSGVO Art. 17 implementiert (DB + ChromaDB verifizierter Delete) |
| Portabilitaet | DSGVO Art. 20 Export (ZIP mit JSON) implementiert |
| Transparenz | EU AI Act Art. 50 Hinweis in Benutzeroberflaeche |

---

## 11. Aenderungshistorie

| Datum | Aenderung | Bearbeiter |
|---|---|---|
| 2026-03-08 | Erstanlage | ___________________________ |
| | | |

---

*Dieses Verzeichnis ist gemaess Art. 30 Abs. 4 DSGVO der Aufsichtsbehoerde auf Anfrage vorzulegen.*
*Empfohlene Pruefung: Jaehrlich oder bei wesentlichen Aenderungen der Verarbeitungsstruktur.*
