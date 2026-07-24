"""
Agente de consulta por cliente: busca tickets/documentos resueltos similares a un
problema nuevo, filtrando por company_id. Opcionalmente solo entre los que contienen
SQL/nombres de tablas (--sql-only), útil para preguntas de análisis técnico.

Uso:
    venv\\Scripts\\python.exe query.py --company-id 52451 "empleado no refleja dias de incapacidad"
    venv\\Scripts\\python.exe query.py --company-id 1517908 "tablas de conceptos pagados" --sql-only
    venv\\Scripts\\python.exe query.py --list-companies
"""
import argparse

import chromadb
from sentence_transformers import SentenceTransformer

import db
from config import CHROMA_PATH
from embed import MODEL_NAME


def list_companies():
    conn = db.get_conn()
    cur = conn.execute("SELECT company_id, name FROM companies ORDER BY name")
    for company_id, name in cur.fetchall():
        print(f"{company_id}\t{name}")


def retrieve(company_id, text, top_k=5, sql_only=False):
    """Busca en el indice vectorial y devuelve una lista de resultados
    (id, document, distance, meta), sin imprimir nada. Usado por search() y por agent.py."""
    model = SentenceTransformer(MODEL_NAME)
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    collection = client.get_or_create_collection(
        "resoluciones", metadata={"hnsw:space": "cosine"}
    )

    where = {"$and": [{"company_id": company_id}, {"has_sql": True}]} if sql_only else {"company_id": company_id}

    query_embedding = model.encode([text]).tolist()
    results = collection.query(
        query_embeddings=query_embedding,
        n_results=top_k,
        where=where,
    )
    docs = results["documents"][0]
    ids = results["ids"][0]
    distances = results["distances"][0]
    metadatas = results["metadatas"][0]

    return [
        {"id": i, "document": d, "distance": dist, "meta": m}
        for i, d, dist, m in zip(ids, docs, distances, metadatas)
    ]


def search(company_id, text, top_k=5, sql_only=False):
    results = retrieve(company_id, text, top_k, sql_only)

    if not results:
        print("No se encontraron resultados para esta empresa" + (" con SQL/tablas" if sql_only else "") + ".")
        return

    all_tables = set()
    for r in results:
        doc, dist, meta = r["document"], r["distance"], r["meta"]
        source = meta.get("source", "ticket")
        label = f"Ticket #{meta.get('ticket_id')}" if source == "ticket" else f"Doc: {meta.get('file_name')} (chunk {meta.get('chunk_index')})"
        print(f"\n--- {label} (similitud: {1 - dist:.2f}) ---")
        print(doc[:800])
        tables = meta.get("tables")
        if tables:
            all_tables.update(tables.split(","))

    if all_tables:
        print("\n=== Tablas mencionadas en los resultados ===")
        print(", ".join(sorted(t for t in all_tables if t)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("query", nargs="?", help="Descripción del problema a buscar")
    parser.add_argument("--company-id", type=int, help="ID de la empresa (ver --list-companies)")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--sql-only", action="store_true", help="Solo resultados que contienen SQL/nombres de tablas")
    parser.add_argument("--list-companies", action="store_true")
    args = parser.parse_args()

    if args.list_companies:
        list_companies()
    elif args.company_id and args.query:
        search(args.company_id, args.query, args.top_k, args.sql_only)
    else:
        parser.print_help()
