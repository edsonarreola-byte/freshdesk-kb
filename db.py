import sqlite3

from config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS companies (
    company_id INTEGER PRIMARY KEY,
    name TEXT,
    description TEXT
);

CREATE TABLE IF NOT EXISTS tickets (
    ticket_id INTEGER PRIMARY KEY,
    company_id INTEGER,
    subject TEXT,
    description TEXT,
    status INTEGER,
    type TEXT,
    priority INTEGER,
    sintoma TEXT,
    categoria TEXT,
    complejidad TEXT,
    tipo_ticket TEXT,
    ruta TEXT,
    tags TEXT,
    created_at TEXT,
    updated_at TEXT,
    fetched_conversations INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS resolutions (
    note_id INTEGER PRIMARY KEY,
    ticket_id INTEGER,
    body_text TEXT,
    private INTEGER,
    incoming INTEGER,
    created_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_tickets_company ON tickets(company_id);
CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets(status);
CREATE INDEX IF NOT EXISTS idx_resolutions_ticket ON resolutions(ticket_id);
"""


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA)
    return conn


def upsert_company(conn, company_id, name, description):
    conn.execute(
        "INSERT INTO companies (company_id, name, description) VALUES (?, ?, ?) "
        "ON CONFLICT(company_id) DO UPDATE SET name=excluded.name, description=excluded.description",
        (company_id, name, description),
    )


def upsert_ticket(conn, t):
    cf = t.get("custom_fields") or {}
    conn.execute(
        """
        INSERT INTO tickets (
            ticket_id, company_id, subject, description, status, type, priority,
            sintoma, categoria, complejidad, tipo_ticket, ruta, tags, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(ticket_id) DO UPDATE SET
            subject=excluded.subject, description=excluded.description, status=excluded.status,
            type=excluded.type, priority=excluded.priority, sintoma=excluded.sintoma,
            categoria=excluded.categoria, complejidad=excluded.complejidad, tipo_ticket=excluded.tipo_ticket,
            ruta=excluded.ruta, tags=excluded.tags, updated_at=excluded.updated_at
        """,
        (
            t["id"],
            t.get("company_id"),
            t.get("subject"),
            t.get("description_text") or t.get("description"),
            t.get("status"),
            t.get("type"),
            t.get("priority"),
            cf.get("sntoma"),
            cf.get("categora"),
            cf.get("cf_nivel_de_complejidad"),
            cf.get("cf_tipo_de_ticket"),
            cf.get("ruta"),
            ",".join(t.get("tags") or []),
            t.get("created_at"),
            t.get("updated_at"),
        ),
    )


def mark_conversations_fetched(conn, ticket_id):
    conn.execute("UPDATE tickets SET fetched_conversations = 1 WHERE ticket_id = ?", (ticket_id,))


def insert_resolution(conn, ticket_id, note):
    conn.execute(
        "INSERT OR REPLACE INTO resolutions (note_id, ticket_id, body_text, private, incoming, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            note["id"],
            ticket_id,
            note.get("body_text") or "",
            int(bool(note.get("private"))),
            int(bool(note.get("incoming"))),
            note.get("created_at"),
        ),
    )


def tickets_pending_conversations(conn):
    cur = conn.execute(
        "SELECT ticket_id FROM tickets WHERE status IN (4,5) AND fetched_conversations = 0"
    )
    return [row[0] for row in cur.fetchall()]
