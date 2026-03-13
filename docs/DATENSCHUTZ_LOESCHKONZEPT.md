# Datenschutz-Loeschkonzept
## SentinelAI Box — Aufbewahrungsfristen und Loeschprozesse

---

## 1. Grundlagen

Dieses Loeschkonzept beschreibt die Aufbewahrungsfristen und technischen Loeschprozesse
fuer alle in SentinelAI Box verarbeiteten personenbezogenen Daten.

Rechtsgrundlagen:
- Art. 5 Abs. 1 lit. e DSGVO (Speicherbegrenzung)
- Art. 17 DSGVO (Recht auf Loeschung)
- HGB §257 (Handelsrechtliche Aufbewahrungsfristen)
- AO §147 (Steuerrechtliche Aufbewahrungsfristen)

---

## 2. Aufbewahrungsfristen nach Datenkategorie

| Datenkategorie | Aufbewahrungsfrist | Rechtsgrundlage | Loeschbar |
|---|---|---|---|
| Steuerbescheide | 10 Jahre ab Entstehung | AO §147 Abs. 3 | Erst nach Ablauf |
| Jahresabschluesse, Lageberichte | 10 Jahre ab Entstehung | HGB §257 Abs. 1 Nr. 1 | Erst nach Ablauf |
| Buchungsbelege, Kassenberichte | 10 Jahre ab Entstehung | HGB §257 Abs. 1 Nr. 4 | Erst nach Ablauf |
| Handels- und Geschaeftsbriefe | 6 Jahre ab Entstehung | HGB §257 Abs. 1 Nr. 2 | Erst nach Ablauf |
| Sonstige fuer Besteuerung relevante Unterlagen | 6-10 Jahre | AO §147 | Erst nach Ablauf |
| Allgemeine Mandantenkommunikation | 3-6 Jahre | Verjaeahrungsfristen BGB | Bei Mandatsende |
| Audit-Logs (System) | Pseudonymisiert, kein Loeschen | Rechenschaftspflicht | Nicht loeschbar |
| Vektordaten (ChromaDB-Embeddings) | Mit Quelldokument | Art. 17 DSGVO | Mit Dokument |
| Lokale Originaldokumente | Mit Datenbankentrag | Art. 17 DSGVO | Mit Dokument |

---

## 3. Loeschprozess

### 3.1 Regulaere Loeschung (Ablauf der Aufbewahrungsfrist)

**Wer:** Verantwortlicher (Steuerberater) oder autorisierter Mitarbeiter
**Wann:** Nach Ablauf der einschlaegigen gesetzlichen Aufbewahrungsfrist
**Wie:**

1. Dokument in SentinelAI Box Archiv aufrufen
2. Schaltflaeche "Loeschen (DSGVO)" betatigen
3. Loeschbestaetigung im Dialog bestaetigen
4. System loescht automatisch:
   - Datenbank-Eintrag (SQLite)
   - Vektordaten (ChromaDB, verifizierter Delete)
   - Audit-Eintrag ueber die Loeschung wird erstellt

### 3.2 Loeschung auf Antrag (Art. 17 DSGVO)

**Ausloser:** Schriftlicher Loeschantrag der betroffenen Person
**Frist:** Unverzueglich, spaetestens innerhalb von 30 Tagen (Art. 12 Abs. 3 DSGVO)

**Pruefung vor Loeschung:**
- Besteht eine gesetzliche Aufbewahrungspflicht? (HGB, AO)
- Sind die Daten zur Rechtsverfolgung erforderlich?
- Widerspricht die Loeschung anderen rechtlichen Verpflichtungen?

Falls keine Aufbewahrungspflicht: Sofortige Loeschung ueber API `DELETE /documents/{id}`

### 3.3 Massnahmen bei Mandatsende

1. Export aller Dokumente und Audit-Logs (Art. 20 DSGVO)
2. Uebergabe an Mandanten (ZIP-Download)
3. Loeschung aus SentinelAI Box nach Bestaetigung des Mandanten
4. Dokumentation der Loeschung

---

## 4. Technische Umsetzung der Loeschung

### 4.1 Vollstaendige Dokumentenloeschung

Die Loeschung eines Dokuments triggert automatisch die Loeschung in allen Systemen:

```
DELETE /documents/{document_id}
  |
  ├── SQLite: DELETE FROM documents WHERE id = ?
  |     └── Parametrisierte Query (kein SQL-Injection-Risiko)
  |
  ├── ChromaDB: collection.delete(ids=[...])
  |     └── POST-CHECK: collection.get(where={"document_id": id})
  |           Falls Eintraege verbleiben: Exception + Fehlerprotokoll
  |
  ├── Dateisystem: Originaldokument aus data/uploads/ loeschen
  |     └── os.remove() mit Pfadvalidierung
  |
  └── Audit-Log: INSERT audit_log (action='gdpr_document_deletion')
        └── Unveraenderlicher Nachweis der Loeschung
```

### 4.2 Verifizierter ChromaDB-Delete

Nach jeder Loeschoperation in ChromaDB wird ein Post-Check durchgefuehrt:

```python
# Nach delete():
verify = collection.get(where={"document_id": doc_id})
if verify["ids"]:
    raise Exception(f"Loeschung unvollstaendig: {len(verify['ids'])} Eintraege verbleiben")
logger.info(f"ChromaDB-Loeschung verifiziert: {doc_id}")
```

### 4.3 Audit-Log — Ausnahme vom Loeschrecht

Das Audit-Log ist durch SQLite-Trigger gegen Loeschung geschuetzt:

```sql
CREATE TRIGGER prevent_audit_delete
BEFORE DELETE ON audit_log
BEGIN
    SELECT RAISE(ABORT, 'SECURITY: Audit log entries are immutable');
END;
```

Begruendung: Das Audit-Log ist eine pseudonymisierte Dokumentation der Verarbeitungshistorie.
Die Rechenschaftspflicht (Art. 5 Abs. 2 DSGVO) erfordert den Nachweis der durchgefuehrten
Massnahmen — auch rueckwirkend. Die Eintraege enthalten keine inhaltlichen Dokumentdaten,
sondern nur Aktionen (z.B. "document_upload", "gdpr_document_deletion").

### 4.4 DSGVO Art. 20 Export (vor Loeschung)

Vor einer umfassenden Loeschung kann ein vollstaendiger Export erstellt werden:

```
GET /compliance/export/download/{user_id}
  |
  └── ZIP-Archiv im Arbeitsspeicher (keine temporaeren Dateien):
        ├── daten-export.json   (Dokumenten-Metadaten)
        ├── audit-log.json      (Audit-Trail)
        └── README-DSGVO.txt    (Erklaerung)
```

---

## 5. Ausnahmen vom Loeschrecht

Folgende Daten koennen NICHT geloescht werden:

| Daten | Grund | Rechtsgrundlage |
|---|---|---|
| Audit-Log-Eintraege | Rechenschaftspflicht, technisch gesichert | Art. 5 Abs. 2 DSGVO |
| Dokumente innerhalb gesetzlicher Aufbewahrungsfristen | HGB/AO-Fristen noch nicht abgelaufen | HGB §257, AO §147 |
| Daten zur Rechtsverfolgung | Verjaeahrungsfristen noch nicht abgelaufen | BGB §195 ff. |

---

## 6. Regelmassige Loeschpruefung

Empfehlung: Jaehrliche Pruefung aller gespeicherten Dokumente auf abgelaufene
Aufbewahrungsfristen.

Pruefungsschritte:
1. Export der Dokumentenliste (Archiv-Tab)
2. Pruefung Hochladedatum vs. gesetzliche Frist
3. Loeschung abgelaufener Dokumente
4. Dokumentation der Pruefung (z.B. Eintrag im Verarbeitungsverzeichnis)

---

## 7. Aenderungshistorie

| Datum | Aenderung |
|---|---|
| 2026-03-08 | Erstanlage |

---

*Dieses Dokument ist Bestandteil des Datenschutzmanagementsystems und regelmaessig zu aktualisieren.*
