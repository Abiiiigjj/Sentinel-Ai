# SentinelAI Box

**Lokale KI-Dokumentenverarbeitung für Kanzleien und Praxen — 100% DSGVO-konform, keine Cloud.**

---

## Das Problem

Steuerberater, Rechtsanwälte und Arztpraxen arbeiten täglich mit hochsensiblen Dokumenten: Steuerbescheide, Mandantenverträge, Patientenakten. KI-Tools wie ChatGPT könnten hier enorm helfen — aber wer lädt Mandantendaten in eine amerikanische Cloud?

Das darf man nicht. Und das muss man auch nicht.

---

## Was ist SentinelAI Box?

SentinelAI Box ist ein KI-Assistent, der **komplett lokal auf eigener Hardware läuft**. Keine Daten verlassen das Büro. Keine Cloud. Kein Abonnement bei einem externen Dienst.

Der Steuerberater wirft ein Dokument in den Posteingang-Ordner — oder lädt es direkt hoch — und die Box:

1. **Erkennt automatisch** alle personenbezogenen Daten (Namen, IBANs, Telefonnummern, Adressen)
2. **Analysiert den Inhalt** mit einem lokalen KI-Modell (Mistral NeMo 12B)
3. **Macht das Dokument durchsuchbar** — semantisch, nicht nur per Stichwort
4. **Protokolliert alles** in einem manipulationssicheren Audit-Log (DSGVO Art. 30)

---

## Für wen ist das?

| Branche | Typische Dokumente | Problem heute |
|---|---|---|
| Steuerbüro | Steuerbescheide, Jahresabschlüsse, Lohnabrechnungen | Mandantendaten dürfen nicht in die Cloud |
| Rechtsanwalt | Verträge, Schriftsätze, Urteile | Anwaltliches Berufsgeheimnis §43a BRAO |
| Arztpraxis | Befundberichte, Überweisungen, Patientenbriefe | Ärztliche Schweigepflicht §203 StGB |
| Unternehmensberatung | Businesspläne, Finanzdaten, NDA-Dokumente | Vertraulichkeitspflichten |

---

## Konkrete Use Cases

### 1. Schnelle Dokumentensuche
> "Zeig mir alle Dokumente, in denen Mandant Müller vorkommt und es um Umsatzsteuer geht."

Statt manuell durch Ordner zu suchen: semantische Suche über alle hochgeladenen Dokumente in Sekunden.

### 2. PII-Erkennung vor dem Versand
Bevor ein Dokument weitergeleitet wird: automatische Warnung wenn Namen, IBANs, Steuer-IDs oder Telefonnummern enthalten sind.

### 3. Automatischer Posteingang (Magic Inbox)
Ordner auf dem Desktop anlegen → Dokument reinziehen → SentinelAI verarbeitet es automatisch. Kein manuelles Hochladen.

### 4. DSGVO-Auskunftsrecht (Art. 15)
Mandant fragt: "Welche Daten haben Sie von mir?" → Ein Klick → vollständiger Export aller gespeicherten Informationen als JSON.

### 5. Aufbewahrungsfristen-Kontrolle
Automatische Übersicht: welche Dokumente sind nach HGB §257 / AO §147 bereits löschreif? Kein manuelles Tracking mehr.

---

## Wie funktioniert es technisch?

```
Dokument rein (PDF, DOCX, TXT, Bild)
        │
        ▼
   OCR (Tesseract)          ← gescannte Dokumente werden lesbar
        │
        ▼
   PII-Erkennung (spaCy)    ← Namen, IBANs, Telefonnummern markiert
        │
        ▼
   Chunking + Embeddings     ← Dokument wird für Suche vorbereitet
   (nomic-embed-text)
        │
        ▼
   Vektordatenbank           ← semantische Suche möglich
   (ChromaDB)
        │
        ▼
   SQLite + Audit-Log        ← DSGVO-konformes Protokoll, unveränderlich
```

Das KI-Modell (Mistral NeMo 12B) läuft lokal via Ollama. **Keine einzige Zeile Ihrer Dokumente verlässt das System.**

---

## Systemvoraussetzungen

| Ressource | Minimum | Empfohlen (getestet) |
|---|---|---|
| RAM | 16 GB | 16 GB |
| CPU | 4 Kerne (x86_64) | AMD Ryzen 7 (Beelink SER7) |
| Speicher | 50 GB frei | 100 GB SSD |
| Betriebssystem | Ubuntu 22.04+ | Ubuntu 24.04 |
| GPU | nicht nötig | nicht nötig |

Empfohlene Hardware: **Beelink SER7 Mini-PC** (~300 €) — kompakt, lautlos, stromsparend.

---

## Schnellstart

```bash
# 1. Ersteinrichtung (einmalig, braucht Internetverbindung)
./scripts/install.sh

# 2. System starten
./start_box.sh

# 3. Browser öffnet sich automatisch → http://localhost:8501
```

Das war es. Kein IT-Wissen nötig.

---

## Geschäftsmodell

| | |
|---|---|
| Hardware | 300 € einmalig (Beelink SER7) |
| Setup & Einrichtung | inklusive |
| Monatlicher Support | 79 €/Monat |

Im Support-Paket enthalten: Updates, Fernwartung, Backup-Überwachung, Ansprechpartner bei Problemen.

---

## Projektstruktur

```
SentinelAi/
├── src/
│   ├── backend/        FastAPI Backend (:8000, nur localhost)
│   ├── frontend/       Streamlit WebUI (:8501)
│   └── watcher/        Automatischer Posteingang (Ordner-Watcher)
├── deploy/             Dockerfile + docker-compose.yml
├── scripts/            install.sh, backup.sh
├── docs/               Technische Dokumentation + DSGVO-Vorlagen
├── website/            Marketing-Website (React)
├── start_box.sh        System starten
└── .env                Konfiguration (Passwort, Pfade)
```

---

## Dokumentation

| Dokument | Inhalt |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Technische Architektur, Services, API |
| [docs/OPERATIONS.md](docs/OPERATIONS.md) | Betrieb, Troubleshooting, Backup |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Entwicklungsstand, offene Punkte |
| [docs/SECURITY_CHANGELOG.md](docs/SECURITY_CHANGELOG.md) | Sicherheits-Audit-Historie |
| [docs/AVV_SENTINELAI_TEMPLATE.md](docs/AVV_SENTINELAI_TEMPLATE.md) | Auftragsverarbeitungsvertrag (Art. 28 DSGVO) |
| [docs/DATENSCHUTZ_LOESCHKONZEPT.md](docs/DATENSCHUTZ_LOESCHKONZEPT.md) | Löschkonzept nach DSGVO |
| [docs/VERARBEITUNGSVERZEICHNIS_ART30.md](docs/VERARBEITUNGSVERZEICHNIS_ART30.md) | Verarbeitungsverzeichnis Art. 30 DSGVO |

---

*SentinelAI Box — Entwickelt für den deutschen Mittelstand.*
