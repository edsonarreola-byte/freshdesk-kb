"""
Ingesta documentos manuales del equipo de soporte (.docx, .pdf, .txt) con notas de
resolución, y los agrega al mismo índice vectorial que los tickets de Freshdesk,
para un cliente específico.

Uso:
    venv\\Scripts\\python.exe ingest_docs.py --company-id 1517908 --path "C:\\ruta\\a\\carpeta_o_archivo"

Acepta una carpeta (recorre recursivamente .docx/.pdf/.txt) o un solo archivo.
Se puede volver a correr: si el archivo no cambió (mismo hash), no se reprocesa.
"""
import argparse
import hashlib
import os

import chromadb
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

import db
from config import CHROMA_PATH
from embed import MODEL_NAME
from textutil import chunk_text, extract_sql_context

SUPPORTED_EXTS = {".docx", ".pdf", ".txt"}


def read_docx(path):
    from docx import Document

    doc = Document(path)
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def read_pdf(path):
    from pypdf import PdfReader

    reader = PdfReader(path)
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def read_txt(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


READERS = {".docx": read_docx, ".pdf": read_pdf, ".txt": read_txt}


def iter_files(path):
    if os.path.isfile(path):
        if os.path.splitext(path)[1].lower() in SUPPORTED_EXTS:
            yield path
        return
    for root, _dirs, files in os.walk(path):
        for name in files:
            if os.path.splitext(name)[1].lower() in SUPPORTED_EXTS:
                yield os.path.join(root, name)


def file_hash(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()[:12]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--company-id", type=int, required=True)
    parser.add_argument("--path", required=True, help="Carpeta o archivo .docx/.pdf/.txt")
    args = parser.parse_args()

    conn = db.get_conn()
    company = conn.execute(
        "SELECT name FROM companies WHERE company_id = ?", (args.company_id,)
    ).fetchone()
    company_name = company[0] if company else None
    if not company_name:
        print(f"Aviso: company_id {args.company_id} no está en la tabla companies "
              f"(¿corriste extract.py?). Se indexará igual con ese ID.")

    print(f"Cargando modelo de embeddings: {MODEL_NAME}")
    model = SentenceTransformer(MODEL_NAME)
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    collection = client.get_or_create_collection(
        "resoluciones", metadata={"hnsw:space": "cosine"}
    )

    files = list(iter_files(args.path))
    print(f"{len(files)} archivo(s) encontrados ({', '.join(sorted(SUPPORTED_EXTS))})")

    for path in tqdm(files, desc="Documentos"):
        ext = os.path.splitext(path)[1].lower()
        try:
            text = READERS[ext](path)
        except Exception as e:
            tqdm.write(f"  ERROR leyendo {path}: {e}")
            continue

        chunks = chunk_text(text)
        if not chunks:
            tqdm.write(f"  (vacio) {path}")
            continue

        fhash = file_hash(path)
        file_name = os.path.basename(path)

        docs, ids, metas = [], [], []
        for i, chunk in enumerate(chunks):
            sql_lines, tables = extract_sql_context(chunk)
            docs.append(chunk)
            ids.append(f"doc-{fhash}-{i}")
            metas.append(
                {
                    "company_id": args.company_id,
                    "source": "manual_doc",
                    "file_name": file_name,
                    "file_path": path,
                    "chunk_index": i,
                    "has_sql": bool(sql_lines),
                    "tables": ",".join(tables),
                }
            )

        embeddings = model.encode(docs, show_progress_bar=False).tolist()
        collection.upsert(ids=ids, documents=docs, embeddings=embeddings, metadatas=metas)
        tqdm.write(f"  {file_name}: {len(chunks)} fragmento(s) indexados")

    print("Listo.")


if __name__ == "__main__":
    main()
