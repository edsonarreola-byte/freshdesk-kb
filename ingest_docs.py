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


def ingest_path(conn, model, collection, company_id, path):
    """Indexa un archivo o carpeta para un company_id dado. Devuelve el numero
    de documentos indexados (0 si la carpeta esta vacia o no hay archivos soportados)."""
    company = conn.execute(
        "SELECT name FROM companies WHERE company_id = ?", (company_id,)
    ).fetchone()
    if not company:
        print(f"Aviso: company_id {company_id} no está en la tabla companies "
              f"(¿corriste extract.py?). Se indexará igual con ese ID.")

    files = list(iter_files(path))
    print(f"{len(files)} archivo(s) encontrados ({', '.join(sorted(SUPPORTED_EXTS))})")

    indexed = 0
    for file_path in tqdm(files, desc="Documentos"):
        ext = os.path.splitext(file_path)[1].lower()
        try:
            text = READERS[ext](file_path)
        except Exception as e:
            tqdm.write(f"  ERROR leyendo {file_path}: {e}")
            continue

        chunks = chunk_text(text)
        if not chunks:
            tqdm.write(f"  (vacio) {file_path}")
            continue

        fhash = file_hash(file_path)
        file_name = os.path.basename(file_path)

        docs, ids, metas = [], [], []
        for i, chunk in enumerate(chunks):
            sql_lines, tables = extract_sql_context(chunk)
            docs.append(chunk)
            ids.append(f"doc-{fhash}-{i}")
            metas.append(
                {
                    "company_id": company_id,
                    "source": "manual_doc",
                    "file_name": file_name,
                    "file_path": file_path,
                    "chunk_index": i,
                    "has_sql": bool(sql_lines),
                    "tables": ",".join(tables),
                }
            )

        embeddings = model.encode(docs, show_progress_bar=False).tolist()
        collection.upsert(ids=ids, documents=docs, embeddings=embeddings, metadatas=metas)
        tqdm.write(f"  {file_name}: {len(chunks)} fragmento(s) indexados")
        indexed += 1

    return indexed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--company-id", type=int, required=True)
    parser.add_argument("--path", required=True, help="Carpeta o archivo .docx/.pdf/.txt")
    args = parser.parse_args()

    conn = db.get_conn()
    print(f"Cargando modelo de embeddings: {MODEL_NAME}")
    model = SentenceTransformer(MODEL_NAME)
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    collection = client.get_or_create_collection(
        "resoluciones", metadata={"hnsw:space": "cosine"}
    )

    indexed = ingest_path(conn, model, collection, args.company_id, args.path)
    print(f"Listo. {indexed} documento(s) indexados.")


if __name__ == "__main__":
    main()
