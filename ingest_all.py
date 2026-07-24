"""
Ingesta por lote: recorre una carpeta raíz con una subcarpeta por cliente y
llama a ingest_docs (.docx/.pdf/.txt) para cada una en una sola corrida.

Convención de nombres de subcarpeta (cualquiera de las dos):
    "1517908"                  -> company_id explícito
    "1517908 - ACME Corp"      -> company_id al inicio, seguido de " - " y texto libre
    "ACME Corp"                -> se busca por nombre exacto (sin mayúsculas/minúsculas)
                                   contra la tabla companies (requiere haber corrido extract.py)

Uso:
    venv\\Scripts\\python.exe ingest_all.py --root "C:\\ruta\\a\\carpeta_raiz"
"""
import argparse
import os
import re

import chromadb
from sentence_transformers import SentenceTransformer

import db
from config import CHROMA_PATH
from embed import MODEL_NAME
from ingest_docs import ingest_path

LEADING_ID_RE = re.compile(r"^\s*(\d+)")


def resolve_company_id(conn, folder_name):
    m = LEADING_ID_RE.match(folder_name)
    if m:
        return int(m.group(1))

    row = conn.execute(
        "SELECT company_id FROM companies WHERE LOWER(name) = LOWER(?)",
        (folder_name.strip(),),
    ).fetchone()
    return row[0] if row else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, help="Carpeta raíz con una subcarpeta por cliente")
    args = parser.parse_args()

    if not os.path.isdir(args.root):
        raise SystemExit(f"No existe la carpeta raíz: {args.root}")

    conn = db.get_conn()

    subfolders = sorted(
        f for f in os.listdir(args.root)
        if os.path.isdir(os.path.join(args.root, f))
    )
    print(f"{len(subfolders)} subcarpeta(s) encontradas en {args.root}")
    if not subfolders:
        return

    print(f"Cargando modelo de embeddings: {MODEL_NAME}")
    model = SentenceTransformer(MODEL_NAME)
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    collection = client.get_or_create_collection(
        "resoluciones", metadata={"hnsw:space": "cosine"}
    )

    total_indexed = 0
    skipped = []
    for folder_name in subfolders:
        folder_path = os.path.join(args.root, folder_name)
        company_id = resolve_company_id(conn, folder_name)
        if company_id is None:
            skipped.append(folder_name)
            print(f"\n[SKIP] '{folder_name}': no se pudo determinar el company_id "
                  f"(nombra la carpeta con el ID, 'ID - Nombre', o el nombre exacto del cliente)")
            continue

        print(f"\n=== {folder_name} -> company_id {company_id} ===")
        total_indexed += ingest_path(conn, model, collection, company_id, folder_path)

    print(f"\nListo. {total_indexed} documento(s) indexados en total.")
    if skipped:
        print(f"{len(skipped)} carpeta(s) omitida(s): {', '.join(skipped)}")


if __name__ == "__main__":
    main()
