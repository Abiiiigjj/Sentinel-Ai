"""
SentinelAI Box - Professional Kiosk Frontend
100% Deutsch | Touchscreen-optimiert | Fuer Kleinunternehmer

SECURITY: Alle Datenoperationen laufen ueber die Backend-API.
Kein direkter Datenbankzugriff aus dem Frontend.
"""
import streamlit as st
import os
import time
from datetime import datetime
from html import escape as html_escape

import requests

# ============== CONFIG ==============
API_BASE = os.getenv("API_BASE", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="SentinelAI Box",
    page_icon="",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ============== CUSTOM CSS (Touchscreen-optimiert) ==============
st.markdown("""
<style>
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    /* Kiosk mode */
    .stApp {
        background-color: #0a0e1a;
        font-size: 18px !important;
    }

    /* Grosse Buttons fuer Touchscreen */
    .stButton > button {
        height: 60px !important;
        font-size: 20px !important;
        font-weight: 600 !important;
        border-radius: 12px !important;
    }

    /* Primary buttons hervorheben */
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #3b82f6, #8b5cf6) !important;
        border: none !important;
        box-shadow: 0 4px 12px rgba(59, 130, 246, 0.4) !important;
    }

    /* Tabs groesser */
    .stTabs [data-baseweb="tab-list"] {
        gap: 12px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 60px;
        font-size: 20px !important;
        font-weight: 600;
        padding: 0 32px;
    }

    /* Metrics (Dashboard) */
    [data-testid="stMetricValue"] {
        font-size: 36px !important;
    }
    [data-testid="stMetricLabel"] {
        font-size: 18px !important;
    }

    /* Tables lesbar */
    .stDataFrame {
        font-size: 16px !important;
    }

    /* Header */
    .main-header {
        background: linear-gradient(135deg, #1a1f36 0%, #0d1117 100%);
        border: 2px solid #2d3748;
        border-radius: 16px;
        padding: 2rem;
        margin-bottom: 2rem;
    }
    .main-header h1 {
        background: linear-gradient(90deg, #60a5fa, #a78bfa);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 3rem !important;
        margin: 0;
    }
    .main-header p {
        color: #94a3b8;
        font-size: 1.2rem !important;
        margin: 0.5rem 0 0 0;
    }

    /* Status badges */
    .status-badge-neu {
        background: #1e40af;
        color: #93c5fd;
        padding: 6px 16px;
        border-radius: 20px;
        font-weight: 600;
        font-size: 16px;
    }
    .status-badge-pruefung {
        background: #854d0e;
        color: #fbbf24;
        padding: 6px 16px;
        border-radius: 20px;
        font-weight: 600;
        font-size: 16px;
    }
    .status-badge-erledigt {
        background: #065f46;
        color: #6ee7b7;
        padding: 6px 16px;
        border-radius: 20px;
        font-weight: 600;
        font-size: 16px;
    }

    /* PII Warning Box */
    .pii-warning {
        background: #451a03;
        border: 2px solid #f59e0b;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
        font-size: 18px;
    }

    /* Success Box */
    .success-box {
        background: #064e3b;
        border: 2px solid #10b981;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
        font-size: 18px;
    }

    /* Document Card */
    .doc-card {
        background: #1a1f36;
        border: 1px solid #2d3748;
        border-radius: 12px;
        padding: 1.2rem;
        margin: 0.8rem 0;
        transition: border-color 0.2s;
    }
    .doc-card:hover {
        border-color: #3b82f6;
    }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: #0f1629;
        border-right: 2px solid #1e293b;
    }
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 {
        font-size: 20px !important;
    }
</style>
""", unsafe_allow_html=True)


# ============== AUTHENTICATION ==============

_APP_PASSWORD = os.getenv("APP_PASSWORD", "")

def _check_login() -> None:
    """Render login gate. Calls st.stop() if not authenticated."""
    if st.session_state.get("authenticated"):
        return

    st.markdown("""
    <div style="
        max-width: 420px;
        margin: 8rem auto 0 auto;
        background: #1a1f36;
        border: 2px solid #2d3748;
        border-radius: 16px;
        padding: 2.5rem;
        text-align: center;
    ">
        <h1 style="
            background: linear-gradient(90deg, #60a5fa, #a78bfa);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            font-size: 2rem;
            margin-bottom: 0.25rem;
        ">SentinelAI Box</h1>
        <p style="color: #64748b; margin-bottom: 2rem; font-size: 0.95rem;">
            Bitte melden Sie sich an.
        </p>
    </div>
    """, unsafe_allow_html=True)

    with st.form("login_form"):
        password = st.text_input(
            "Passwort",
            type="password",
            placeholder="Ihr Zugangscode",
        )
        submitted = st.form_submit_button("Anmelden", use_container_width=True, type="primary")

    if submitted:
        if not _APP_PASSWORD:
            # No password configured — dev mode, allow access
            st.session_state["authenticated"] = True
            st.rerun()
        elif password == _APP_PASSWORD:
            st.session_state["authenticated"] = True
            st.rerun()
        else:
            st.error("Falsches Passwort. Bitte erneut versuchen.")

    st.stop()


_check_login()


# ============== API HELPER FUNCTIONS ==============

def _extract_error(resp) -> str:
    """Extract error detail from API response."""
    try:
        return resp.json().get("detail", resp.text)
    except Exception:
        return resp.text


def _show_api_error(resp) -> None:
    """Show user-friendly error with optional support details."""
    detail = _extract_error(resp)
    st.error("Ein Fehler ist aufgetreten. Bitte versuchen Sie es erneut.")
    with st.expander("Details für den Support"):
        st.code(f"HTTP {resp.status_code}: {detail}", language="text")


def _show_connection_error() -> None:
    st.error("SentinelAI Box ist nicht erreichbar. Bitte starten Sie das System mit ./start_box.sh")


def api_get(path: str, params: dict = None, timeout: int = 10) -> dict | list | None:
    """GET request to backend API. Returns parsed JSON or None on error."""
    try:
        resp = requests.get(f"{API_BASE}{path}", params=params, timeout=timeout)
        if 200 <= resp.status_code < 300:
            return resp.json() if resp.content else {}
        _show_api_error(resp)
    except requests.exceptions.ConnectionError:
        _show_connection_error()
    except requests.exceptions.Timeout:
        st.error("Zeitüberschreitung. Bitte versuchen Sie es erneut.")
    return None


def api_post(path: str, json_data: dict = None, timeout: int = 10) -> dict | None:
    """POST request to backend API."""
    try:
        resp = requests.post(f"{API_BASE}{path}", json=json_data, timeout=timeout)
        if 200 <= resp.status_code < 300:
            return resp.json() if resp.content else {}
        _show_api_error(resp)
    except requests.exceptions.ConnectionError:
        _show_connection_error()
    except requests.exceptions.Timeout:
        st.error("Zeitüberschreitung. Bitte versuchen Sie es erneut.")
    return None


def api_patch(path: str, json_data: dict = None, timeout: int = 10) -> dict | None:
    """PATCH request to backend API."""
    try:
        resp = requests.patch(f"{API_BASE}{path}", json=json_data, timeout=timeout)
        if 200 <= resp.status_code < 300:
            return resp.json() if resp.content else {}
        _show_api_error(resp)
    except requests.exceptions.ConnectionError:
        _show_connection_error()
    except requests.exceptions.Timeout:
        st.error("Zeitüberschreitung. Bitte versuchen Sie es erneut.")
    return None


def api_delete(path: str, timeout: int = 10) -> dict | None:
    """DELETE request to backend API."""
    try:
        resp = requests.delete(f"{API_BASE}{path}", timeout=timeout)
        if 200 <= resp.status_code < 300:
            return resp.json() if resp.content else {}
        _show_api_error(resp)
    except requests.exceptions.ConnectionError:
        _show_connection_error()
    except requests.exceptions.Timeout:
        st.error("Zeitüberschreitung. Bitte versuchen Sie es erneut.")
    return None


def check_backend_health() -> dict:
    """Check if backend is online."""
    try:
        resp = requests.get(f"{API_BASE}/health", timeout=2)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return {"status": "offline", "ollama_connected": False}


def format_status_badge(status: str) -> str:
    """Return HTML badge for document status."""
    status_map = {
        "Neu": "status-badge-neu",
        "In Pr\u00fcfung": "status-badge-pruefung",
        "Erledigt": "status-badge-erledigt",
        "Archiviert": "status-badge-erledigt"
    }
    css_class = status_map.get(status, "status-badge-neu")
    safe_status = html_escape(status)
    return f'<span class="{css_class}">{safe_status}</span>'


def safe_html(text: str) -> str:
    """Escape user-supplied text for safe HTML rendering."""
    return html_escape(str(text)) if text else ""


# ============== SIDEBAR: SYSTEM STATUS ==============

with st.sidebar:
    st.markdown("## System")
    st.markdown("---")

    health = check_backend_health()
    backend_ok = health.get("status") != "offline"
    ollama_ok = health.get("ollama_connected", False)

    if backend_ok:
        st.markdown("Backend **Online**")
    else:
        st.markdown("Backend **Offline**")

    if ollama_ok:
        st.markdown("KI **Bereit**")
    else:
        st.markdown("KI **Nicht verfügbar**")
        if backend_ok:
            st.caption("Dokumente können trotzdem hochgeladen werden.")

    # Disk-Warnung
    disk_used = health.get("disk_used_percent", 0)
    disk_free = health.get("disk_free_gb", 0)
    if backend_ok and disk_used >= 90:
        st.error(f"Speicher fast voll! Nur noch {disk_free:.1f} GB frei.")
    elif backend_ok and disk_used >= 75:
        st.warning(f"Speicher zu {disk_used:.0f}% belegt ({disk_free:.1f} GB frei).")

    # Stats via API
    if backend_ok:
        stats_data = api_get("/documents/stats")
    else:
        stats_data = None

    st.markdown("---")
    st.markdown("### Datenbank")
    if stats_data:
        st.metric("Dokumente", stats_data.get("total_documents", 0))
        st.metric("PII-Faelle", stats_data.get("pii_documents", 0))
        st.metric("Audit-Eintraege", stats_data.get("audit_entries", 0))
    else:
        st.metric("Dokumente", "?")
        st.caption("Backend nicht erreichbar")

    if st.button("Aktualisieren"):
        st.rerun()

    st.markdown("---")
    if st.button("Abmelden", use_container_width=True):
        st.session_state["authenticated"] = False
        st.rerun()


# ============== HEADER ==============

st.markdown("""
<div class="main-header">
    <h1>SentinelAI Box</h1>
    <p>Dokumenten-Management mit KI &bull; 100% Lokal &amp; DSGVO-konform</p>
</div>
""", unsafe_allow_html=True)


# ============== TABS ==============

tab_cockpit, tab_posteingang, tab_archiv, tab_system = st.tabs([
    "Cockpit",
    "Posteingang",
    "Archiv",
    "System"
])


# ==================== TAB A: COCKPIT ====================

with tab_cockpit:
    st.markdown("## Uebersicht")

    if not backend_ok:
        st.error(
            "Backend ist nicht erreichbar. "
            "Bitte starten Sie das System mit ./start_box.sh"
        )
    else:
        # Stats via API
        stats_data = api_get("/documents/stats") or {}
        status_counts = stats_data.get("status_counts", {})

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                label="Offene Dokumente",
                value=status_counts.get("Neu", 0),
                help="Dokumente mit Status 'Neu'"
            )
        with col2:
            st.metric(
                label="In Pruefung",
                value=status_counts.get("In Pr\u00fcfung", 0),
                help="Dokumente werden geprueft"
            )
        with col3:
            st.metric(
                label="Erledigt",
                value=status_counts.get("Erledigt", 0),
                help="Abgeschlossene Dokumente"
            )
        with col4:
            st.metric(
                label="PII-Faelle",
                value=stats_data.get("pii_documents", 0),
                help="Dokumente mit personenbezogenen Daten"
            )

        st.markdown("---")

        # Recent documents via API
        st.markdown("### Aktuelle Dokumente")

        docs_resp = api_get("/documents/list", params={"limit": 10})
        recent_docs = docs_resp.get("documents", []) if docs_resp else []

        if recent_docs:
            for doc in recent_docs:
                doc_id = doc["id"]
                filename = safe_html(doc["filename"])
                status = doc["status"]
                uploaded = doc["uploaded_at"]
                pii = doc["pii_detected"]

                try:
                    dt = datetime.fromisoformat(uploaded)
                    time_str = dt.strftime("%d.%m.%Y %H:%M")
                except Exception:
                    time_str = safe_html(uploaded)

                pii_badge = '<span style="margin-left: 12px;">PII</span>' if pii else ''

                st.markdown(f"""
                <div class="doc-card">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div>
                            <strong style="font-size: 18px;">{filename}</strong><br>
                            <small style="color: #94a3b8;">Hochgeladen: {time_str}</small>
                        </div>
                        <div style="text-align: right;">
                            {format_status_badge(status)}
                            {pii_badge}
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                col_a, col_b, col_c, col_d = st.columns([1, 1, 1, 3])
                with col_a:
                    if st.button("Pruefung", key=f"pruef_{doc_id}"):
                        if api_patch(f"/documents/{doc_id}/status", {"status": "In Pr\u00fcfung"}) is not None:
                            st.rerun()
                with col_b:
                    if st.button("Erledigt", key=f"done_{doc_id}"):
                        if st.session_state.get(f"confirm_done_{doc_id}"):
                            if api_patch(f"/documents/{doc_id}/status", {"status": "Erledigt"}) is not None:
                                st.session_state.pop(f"confirm_done_{doc_id}", None)
                                st.rerun()
                        else:
                            st.session_state[f"confirm_done_{doc_id}"] = True
                            st.warning("Nochmal klicken zum Bestätigen.")
                with col_c:
                    if st.button("Archiv", key=f"arch_{doc_id}"):
                        if st.session_state.get(f"confirm_arch_{doc_id}"):
                            if api_post(f"/documents/{doc_id}/archive") is not None:
                                st.session_state.pop(f"confirm_arch_{doc_id}", None)
                                st.rerun()
                        else:
                            st.session_state[f"confirm_arch_{doc_id}"] = True
                            st.warning("Nochmal klicken zum Bestätigen.")
        else:
            st.info("Noch keine Dokumente vorhanden. Nutze den Posteingang zum Hochladen.")


# ==================== TAB B: POSTEINGANG ====================

with tab_posteingang:
    st.markdown("## Posteingang")
    st.markdown("Dokumente hochladen und automatisch analysieren lassen.")

    uploaded_file = st.file_uploader(
        "Dokument auswaehlen",
        type=["pdf", "txt", "docx", "doc", "png", "jpg", "jpeg", "tiff", "tif"],
        help="Unterstuetzte Formate: PDF, TXT, DOCX, Bilder (max. 50MB)",
        label_visibility="collapsed"
    )

    if uploaded_file:
        file_size_mb = uploaded_file.size / 1_048_576
        safe_name = safe_html(uploaded_file.name)
        st.markdown(f"""
        <div class="doc-card">
            <strong>{safe_name}</strong><br>
            <small>Größe: {file_size_mb:.1f} MB</small>
        </div>
        """, unsafe_allow_html=True)

        if file_size_mb > 50:
            st.error("Die Datei ist zu groß (max. 50 MB). Bitte wählen Sie eine kleinere Datei.")
        else:
            col_up1, col_up2 = st.columns([1, 3])
            with col_up1:
                upload_btn = st.button("Hochladen & Analysieren", type="primary", use_container_width=True)

        if file_size_mb <= 50 and upload_btn:
            if not backend_ok:
                st.error("Backend ist offline. Bitte starten Sie das System mit ./start_box.sh")
            else:
                with st.spinner(f'"{uploaded_file.name}" wird hochgeladen ({file_size_mb:.1f} MB)...'):
                    try:
                        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                        resp = requests.post(f"{API_BASE}/documents/upload", files=files, timeout=30)

                        if resp.status_code == 413:
                            st.error("Datei ist zu gross. Maximum: 50 MB")
                            st.stop()
                        elif resp.status_code not in (200, 202):
                            st.error(f"Upload fehlgeschlagen (HTTP {resp.status_code})")
                            try:
                                err_detail = resp.json().get("detail", resp.text)
                            except Exception:
                                err_detail = resp.text
                            with st.expander("Technische Details (fuer Support)"):
                                st.code(err_detail, language="text")
                            st.stop()

                        job = resp.json()
                        job_id = job.get("job_id")

                    except requests.exceptions.ConnectionError:
                        st.error("Verbindung zum Backend fehlgeschlagen.")
                        st.stop()
                    except requests.exceptions.Timeout:
                        st.error("Upload-Timeout. Bitte erneut versuchen.")
                        st.stop()

                # Poll for job completion (outside spinner so progress is visible)
                result = None
                poll_placeholder = st.empty()
                MAX_POLLS = 300  # 10 Minuten bei 2s Intervall
                for poll in range(MAX_POLLS):
                    elapsed = poll * 2
                    minutes, seconds = divmod(elapsed, 60)
                    time_str = f"{minutes}:{seconds:02d} min" if minutes else f"{seconds}s"
                    poll_placeholder.info(
                        f"**\"{uploaded_file.name}\"** wird analysiert... ({time_str})"
                    )
                    try:
                        status_resp = requests.get(
                            f"{API_BASE}/documents/jobs/{job_id}", timeout=10
                        )
                        if status_resp.status_code == 200:
                            job_data = status_resp.json()
                            if job_data["status"] == "done":
                                result = job_data.get("result", {})
                                poll_placeholder.empty()
                                break
                            elif job_data["status"] == "error":
                                poll_placeholder.empty()
                                st.error("Das Dokument konnte nicht verarbeitet werden. Bitte prüfen Sie das Dateiformat und versuchen Sie es erneut.")
                                with st.expander("Details für den Support"):
                                    st.code(job_data.get("error", "Unbekannter Fehler"), language="text")
                                st.stop()
                    except requests.exceptions.RequestException:
                        pass
                    time.sleep(2)
                else:
                    poll_placeholder.empty()
                    st.error("Die Analyse dauert ungewöhnlich lange. Bitte prüfen Sie, ob das System noch läuft, und versuchen Sie es erneut.")
                    st.stop()

                if result is not None:
                    doc_id = result.get("id")
                    chunks = result.get("chunk_count", 0)
                    pii_detected = result.get("pii_detected", False)
                    pii_summary = result.get("pii_summary", "")

                if result is not None:
                    st.markdown("""
                    <div class="success-box">
                        <strong>Dokument erfolgreich verarbeitet!</strong>
                    </div>
                    """, unsafe_allow_html=True)

                    col_m1, col_m2, col_m3 = st.columns(3)
                    with col_m1:
                        st.metric("Dokument-ID", doc_id[:8] + "...")
                    with col_m2:
                        st.metric("Text-Abschnitte", chunks)
                    with col_m3:
                        st.metric("PII erkannt", "Ja" if pii_detected else "Nein")

                    if pii_detected:
                        safe_pii = safe_html(pii_summary) if pii_summary else "Details nicht verfuegbar"
                        st.markdown(f"""
                        <div class="pii-warning">
                            <strong>Personenbezogene Daten erkannt:</strong><br>
                            {safe_pii}
                        </div>
                        """, unsafe_allow_html=True)

                    st.markdown("---")
                    st.markdown("### Schnellaktionen")

                    col_a1, col_a2, col_a3 = st.columns(3)
                    with col_a1:
                        if st.button("Akzeptieren & Erledigen", use_container_width=True):
                            if api_patch(f"/documents/{doc_id}/status", {"status": "Erledigt"}) is not None:
                                st.success("Dokument als erledigt markiert!")
                                st.rerun()
                    with col_a2:
                        if st.button("Zur Pruefung", use_container_width=True):
                            if api_patch(f"/documents/{doc_id}/status", {"status": "In Prüfung"}) is not None:
                                st.success("Zur Pruefung markiert!")
                                st.rerun()
                    with col_a3:
                        if st.button("Archivieren", use_container_width=True):
                            if api_post(f"/documents/{doc_id}/archive") is not None:
                                st.success("Archiviert!")
                                st.rerun()

    st.markdown("---")
    st.markdown("### Offene Dokumente (Status: Neu)")

    if backend_ok:
        new_resp = api_get("/documents/list", params={"status": "Neu", "limit": 20})
        new_docs = new_resp.get("documents", []) if new_resp else []
    else:
        new_docs = []

    if new_docs:
        for doc in new_docs:
            safe_name = safe_html(doc['filename'])
            with st.expander(f"{safe_name} -- {doc['status']}", expanded=False):
                st.write(f"**Hochgeladen:** {doc['uploaded_at']}")
                st.write(f"**PII erkannt:** {'Ja' if doc['pii_detected'] else 'Nein'}")
                if doc.get('pii_summary'):
                    st.warning(f"PII: {doc['pii_summary']}")

                col_x1, col_x2 = st.columns(2)
                with col_x1:
                    if st.button("Erledigen", key=f"finish_{doc['id']}"):
                        api_patch(f"/documents/{doc['id']}/status", {"status": "Erledigt"})
                        st.rerun()
                with col_x2:
                    if st.button("Löschen (DSGVO)", key=f"del_{doc['id']}"):
                        if st.session_state.get(f"confirm_del_inbox_{doc['id']}"):
                            result = api_delete(f"/documents/{doc['id']}")
                            if result:
                                st.success("Dokument vollständig und unwiderruflich gelöscht.")
                            st.session_state.pop(f"confirm_del_inbox_{doc['id']}", None)
                            st.rerun()
                        else:
                            st.session_state[f"confirm_del_inbox_{doc['id']}"] = True
                            st.warning("Achtung: Diese Aktion ist unwiderruflich. Nochmal klicken zum Bestätigen.")
    elif backend_ok:
        st.info("Keine offenen Dokumente.")
    else:
        st.warning("Backend nicht erreichbar.")


# ==================== TAB C: ARCHIV ====================

with tab_archiv:
    st.markdown("## Archiv & Suche")

    # Search section
    st.markdown("### Semantische Suche")

    search_query = st.text_input(
        "Suche in allen Dokumenten:",
        placeholder="z.B. 'Vertragsbedingungen' oder 'Datenschutz'",
        label_visibility="collapsed"
    )

    col_search1, col_search2 = st.columns([1, 4])
    with col_search1:
        search_k = st.number_input("Ergebnisse", 1, 20, 5, label_visibility="collapsed")
    with col_search2:
        search_btn = st.button("Suchen", type="primary", use_container_width=True)

    if search_btn and search_query.strip():
        if not backend_ok:
            st.error("Backend offline. Semantische Suche nicht verfuegbar.")
        else:
            with st.spinner("Suche laeuft..."):
                try:
                    resp = requests.get(f"{API_BASE}/api/search/quality", params={
                        "query": search_query,
                        "k": search_k
                    }, timeout=60)
                    resp.raise_for_status()
                    result = resp.json()

                    results_list = result.get("results", [])

                    if results_list:
                        st.success(f"{len(results_list)} Ergebnisse gefunden")

                        for i, res in enumerate(results_list, 1):
                            distance = res.get("distance", 1.0)
                            similarity = max(0, min(1, 1.0 - distance))
                            content = res.get("content", "")[:400]
                            metadata = res.get("metadata", {})
                            filename = safe_html(metadata.get("filename", "Unbekannt"))

                            with st.expander(f"**#{i}** {filename} -- Relevanz: {similarity:.0%}"):
                                st.markdown(content)
                                st.caption(f"Dokument-ID: {metadata.get('document_id', 'N/A')[:8]}...")
                    else:
                        st.info("Keine Ergebnisse gefunden.")

                except Exception as e:
                    st.error("Suche fehlgeschlagen. Bitte versuchen Sie es erneut.")
                    with st.expander("Details für den Support"):
                        st.code(str(e), language="text")

    st.markdown("---")
    st.markdown("### Filter nach Status")

    col_filter1, col_filter2 = st.columns([1, 3])
    with col_filter1:
        filter_status = st.selectbox(
            "Status:",
            ["Alle", "Neu", "In Pr\u00fcfung", "Erledigt"],
            label_visibility="collapsed"
        )

    if backend_ok:
        params = {"limit": 50}
        if filter_status != "Alle":
            params["status"] = filter_status
        filtered_resp = api_get("/documents/list", params=params)
        filtered_docs = filtered_resp.get("documents", []) if filtered_resp else []
    else:
        filtered_docs = []

    st.markdown(f"**{len(filtered_docs)} Dokument(e) gefunden**")

    if filtered_docs:
        for doc in filtered_docs:
            filename = safe_html(doc['filename'])
            pii_text = 'PII erkannt' if doc['pii_detected'] else 'Keine PII'

            st.markdown(f"""
            <div class="doc-card">
                <strong style="font-size: 18px;">{filename}</strong> -- {format_status_badge(doc['status'])}<br>
                <small style="color: #94a3b8;">
                    Hochgeladen: {safe_html(doc['uploaded_at'])} |
                    {pii_text}
                </small>
            </div>
            """, unsafe_allow_html=True)

            col_z1, col_z2, col_z3 = st.columns([1, 1, 3])
            with col_z1:
                if st.button("Details", key=f"details_{doc['id']}"):
                    st.session_state[f"show_details_{doc['id']}"] = True
                    st.rerun()
            with col_z2:
                if st.button("Loeschen", key=f"delete_{doc['id']}"):
                    if st.session_state.get(f"confirm_delete_{doc['id']}", False):
                        result = api_delete(f"/documents/{doc['id']}")
                        if result:
                            st.success("Dokument vollstaendig geloescht (DSGVO).")
                        else:
                            st.error("Loeschung fehlgeschlagen.")
                        st.session_state.pop(f"confirm_delete_{doc['id']}", None)
                        st.rerun()
                    else:
                        st.session_state[f"confirm_delete_{doc['id']}"] = True
                        st.warning("Nochmal klicken zum Bestaetigen!")

            # Show details if requested
            if st.session_state.get(f"show_details_{doc['id']}", False):
                with st.expander("Details", expanded=True):
                    st.json({
                        "ID": doc['id'],
                        "Dateiname": doc['filename'],
                        "Typ": doc.get('file_type', 'N/A'),
                        "Status": doc['status'],
                        "Hochgeladen": doc['uploaded_at'],
                        "Letzte Aenderung": doc.get('last_modified', 'N/A'),
                        "Chunks": doc.get('chunk_count', 0),
                        "PII erkannt": "Ja" if doc['pii_detected'] else "Nein",
                        "PII-Zusammenfassung": doc.get('pii_summary', 'Keine')
                    })
                    if st.button("Schliessen", key=f"close_{doc['id']}"):
                        st.session_state[f"show_details_{doc['id']}"] = False
                        st.rerun()
    elif backend_ok:
        st.info("Keine Dokumente gefunden.")
    else:
        st.warning("Backend nicht erreichbar.")


# ==================== TAB D: SYSTEM ====================

with tab_system:
    st.markdown("## Systemstatus")

    if not backend_ok:
        st.error("Backend ist nicht erreichbar. Bitte starten Sie das System mit ./start_box.sh")
    else:
        sys_data = api_get("/health/system", timeout=5)

        if sys_data:
            # --- Uptime ---
            uptime_s = sys_data.get("uptime_seconds", 0)
            hours, remainder = divmod(int(uptime_s), 3600)
            minutes, secs = divmod(remainder, 60)
            uptime_str = f"{hours}h {minutes}m" if hours else f"{minutes}m {secs}s"

            st.markdown(f"### Laufzeit: {uptime_str}")
            st.markdown("---")

            # --- RAM ---
            st.markdown("### Arbeitsspeicher (RAM)")
            ram_pct = sys_data.get("ram_used_percent", 0)
            ram_used = sys_data.get("ram_used_gb", 0)
            ram_total = sys_data.get("ram_total_gb", 0)
            ram_available = sys_data.get("ram_available_gb", 0)

            col_r1, col_r2, col_r3 = st.columns(3)
            with col_r1:
                st.metric("Belegt", f"{ram_used} GB")
            with col_r2:
                st.metric("Verfuegbar", f"{ram_available} GB")
            with col_r3:
                st.metric("Gesamt", f"{ram_total} GB")

            st.progress(min(ram_pct / 100, 1.0))
            if ram_pct >= 90:
                st.error(f"RAM kritisch: {ram_pct:.0f}% belegt! System kann instabil werden.")
            elif ram_pct >= 75:
                st.warning(f"RAM-Auslastung hoch: {ram_pct:.0f}%")
            else:
                st.caption(f"RAM-Auslastung: {ram_pct:.0f}%")

            st.markdown("---")

            # --- Disk ---
            st.markdown("### Festplatte")
            disk_pct = sys_data.get("disk_used_percent", 0)
            disk_free = sys_data.get("disk_free_gb", 0)
            disk_total = sys_data.get("disk_total_gb", 0)
            disk_used = round(disk_total - disk_free, 1)

            col_d1, col_d2, col_d3 = st.columns(3)
            with col_d1:
                st.metric("Belegt", f"{disk_used} GB")
            with col_d2:
                st.metric("Frei", f"{disk_free} GB")
            with col_d3:
                st.metric("Gesamt", f"{disk_total} GB")

            st.progress(min(disk_pct / 100, 1.0))
            if disk_pct >= 90:
                st.error(f"Speicher fast voll: {disk_pct:.0f}%! Bitte Daten archivieren oder loeschen.")
            elif disk_pct >= 75:
                st.warning(f"Speicherbelegung: {disk_pct:.0f}%")
            else:
                st.caption(f"Speicherbelegung: {disk_pct:.0f}%")

            st.markdown("---")

            # --- Warteschlange ---
            st.markdown("### Verarbeitungswarteschlange")
            q_size = sys_data.get("queue_size", 0)
            q_processing = sys_data.get("queue_processing", False)

            col_q1, col_q2 = st.columns(2)
            with col_q1:
                st.metric("Wartend", q_size)
            with col_q2:
                if q_processing:
                    st.metric("Status", "Verarbeitet...")
                elif q_size > 0:
                    st.metric("Status", "Wartend")
                else:
                    st.metric("Status", "Leer")

            st.markdown("---")

            # --- Ollama / KI ---
            st.markdown("### KI-Modell (Ollama)")
            ollama_ok_sys = sys_data.get("ollama_connected", False)
            model_name = sys_data.get("ollama_model", "unbekannt")

            col_o1, col_o2 = st.columns(2)
            with col_o1:
                if ollama_ok_sys:
                    st.metric("Status", "Online")
                else:
                    st.metric("Status", "Offline")
            with col_o2:
                st.metric("Modell", model_name)

            if not ollama_ok_sys:
                st.warning("Ollama ist nicht erreichbar. Dokumente koennen hochgeladen werden, aber KI-Analyse und Suche sind nicht verfuegbar.")

            # --- Datenbank ---
            st.markdown("---")
            st.markdown("### Datenbank")
            if stats_data:
                col_db1, col_db2, col_db3 = st.columns(3)
                with col_db1:
                    st.metric("Dokumente", stats_data.get("total_documents", 0))
                with col_db2:
                    st.metric("PII-Faelle", stats_data.get("pii_documents", 0))
                with col_db3:
                    st.metric("Audit-Eintraege", stats_data.get("audit_entries", 0))

            # --- Aufbewahrungsfristen ---
            st.markdown("---")
            st.markdown("### Aufbewahrungsfristen (HGB / AO)")
            retention_data = api_get("/compliance/retention-overdue", timeout=10)
            if retention_data:
                overdue_count = retention_data.get("overdue_count", 0)
                retention_years = retention_data.get("retention_years", 10)
                st.caption(f"Aufbewahrungsfrist: {retention_years} Jahre (AO §147 / HGB §257)")
                if overdue_count == 0:
                    st.success("Keine Dokumente mit abgelaufener Aufbewahrungsfrist.")
                else:
                    st.warning(f"{overdue_count} Dokument(e) haben die Aufbewahrungsfrist ueberschritten.")
                    with st.expander("Betroffene Dokumente anzeigen"):
                        for od in retention_data.get("documents", []):
                            st.markdown(
                                f"- **{safe_html(od['filename'])}** — "
                                f"Hochgeladen: {safe_html(od['uploaded_at'])}, "
                                f"Alter: {od['age_years']} Jahre"
                            )
                    if st.button("Abgelaufene Dokumente loeschen", type="primary"):
                        if st.session_state.get("confirm_retention_cleanup"):
                            with st.spinner("Loeschung laeuft..."):
                                cleanup_result = api_post("/compliance/retention-cleanup", timeout=60)
                            if cleanup_result:
                                deleted = cleanup_result.get("deleted_count", 0)
                                st.success(f"{deleted} Dokument(e) geloescht (Audit-Log erstellt).")
                            st.session_state.pop("confirm_retention_cleanup", None)
                            st.rerun()
                        else:
                            st.session_state["confirm_retention_cleanup"] = True
                            st.warning(
                                "Achtung: Diese Aktion loescht alle Dokumente mit abgelaufener "
                                "Aufbewahrungsfrist unwiderruflich. Nochmal klicken zum Bestaetigen."
                            )
        else:
            st.warning("Systemdaten konnten nicht abgerufen werden.")


# ============== FOOTER ==============

st.markdown("---")
st.markdown(
    f'<div style="text-align: center; color: #475569; font-size: 16px;">'
    f'SentinelAI Box &bull; 100% Lokal &amp; DSGVO-konform &bull; '
    f'Stand: {datetime.now().strftime("%d.%m.%Y %H:%M")}'
    f'</div>',
    unsafe_allow_html=True
)
