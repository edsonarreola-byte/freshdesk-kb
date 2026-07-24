"""
Genera embeddings (100% local, sin llamadas externas) de los tickets resueltos/cerrados
y los indexa en Chroma, particionados por company_id.

Uso:
    venv\\Scripts\\python.exe embed.py
"""
import chromadb
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

import db
from config import CHROMA_PATH, RESOLVED_STATUSES
from textutil import clean_html, strip_boilerplate, extract_sql_context

MODEL_NAME = "paraphrase-multilingual-mpnet-base-v2"


def build_document(conn, ticket_row):
    ticket_id, company_id, subject, description, categoria, sintoma, tipo_ticket = ticket_row
    cur = conn.execute(
        "SELECT body_text FROM resolutions WHERE ticket_id = ? ORDER BY created_at ASC",
        (ticket_id,),
    )
    raw_notes = [r[0] for r in cur.fetchall() if r[0]]

    cleaned_notes = [strip_boilerplate(clean_html(n)) for n in raw_notes]
    cleaned_notes = [n for n in cleaned_notes if n]

    sql_lines, tables = [], set()
    for n in raw_notes:
        lines, tbls = extract_sql_context(n)
        sql_lines.extend(lines)
        tables.update(tbls)

    parts = [
        f"Asunto: {clean_html(subject)}",
        f"Problema: {clean_html(description)}",
    ]
    if categoria:
        parts.append(f"Categoria: {categoria}")
    if sintoma:
        parts.append(f"Sintoma: {sintoma}")
    if cleaned_notes:
        parts.append("Resolucion: " + " | ".join(cleaned_notes))
    if sql_lines:
        parts.append("SQL/Tablas involucradas: " + " ; ".join(sql_lines[:8]))

    doc = "\n".join(parts)
    return doc, bool(sql_lines), sorted(tables)


def main():
    conn = db.get_conn()
    print(f"Cargando modelo de embeddings local: {MODEL_NAME} (primera vez tarda, se descarga una sola vez)")
    model = SentenceTransformer(MODEL_NAME)

    client = chromadb.PersistentClient(path=CHROMA_PATH)
    collection = client.get_or_create_collection(
        "resoluciones", metadata={"hnsw:space": "cosine"}
    )

    placeholders = ",".join("?" * len(RESOLVED_STATUSES))
    cur = conn.execute(
        f"SELECT ticket_id, company_id, subject, description, categoria, sintoma, tipo_ticket "
        f"FROM tickets WHERE status IN ({placeholders})",
        tuple(RESOLVED_STATUSES),
    )
    rows = cur.fetchall()
    print(f"{len(rows)} tickets resueltos/cerrados a indexar")

    batch_docs, batch_ids, batch_meta = [], [], []
    BATCH_SIZE = 64

    def flush():
        if not batch_docs:
            return
        embeddings = model.encode(batch_docs, show_progress_bar=False).tolist()
        collection.upsert(
            ids=list(batch_ids),
            documents=list(batch_docs),
            embeddings=embeddings,
            metadatas=list(batch_meta),
        )
        batch_docs.clear()
        batch_ids.clear()
        batch_meta.clear()

    for row in tqdm(rows, desc="Indexando"):
        ticket_id, company_id = row[0], row[1]
        doc, has_sql, tables = build_document(conn, row)
        if not doc.strip():
            continue
        batch_docs.append(doc)
        batch_ids.append(f"ticket-{ticket_id}")
        batch_meta.append(
            {
                "company_id": company_id,
                "ticket_id": ticket_id,
                "source": "ticket",
                "has_sql": has_sql,
                "tables": ",".join(tables),
            }
        )
        if len(batch_docs) >= BATCH_SIZE:
            flush()
    flush()

    print("Listo. Índice vectorial en:", CHROMA_PATH)


if __name__ == "__main__":
    main()
