"""Utilidades de limpieza de texto y extracción de contexto SQL/tablas, compartidas
entre extract/embed/query/ingest."""
import re

_BOILERPLATE_PATTERNS = [
    r"estimado usuario\.?\s*buen d[ií]a\.?,?",
    r"apreciable usuario,?\s*buen d[ií]a\.?",
    r"buen d[ií]a,?\s*apreciable usuario\.?",
    r"el presente correo es para hacerle saber que hemos recibido y asignado su solicitud para su an[aá]lisis y soluci[oó]n\.?",
    r"este (?:mensaje|correo) es para (?:notificar|comentarle) que su ticket se ha recibido y asignado correctamente,?\s*por lo que procederemos a darle el tratamiento respectivo para su soluci[oó]n\.?",
    r"hemos recibido su ticket correctamente y ser[aá] canalizado al [aá]rea correspondiente para su atenci[oó]n\.?",
    r"quedamos atentos a cualquier duda o aclaraci[oó]n\.?",
    r"saludos cordiales(?:\s*atenci[oó]n a clientes)?",
    r"por favor,?\s*h[aá]ganos saber si tiene alguna instrucci[oó]n extra o puede brindarnos m[aá]s detalles\.?",
    r"estaremos atentos a sus comentarios\.?",
    r"\|?\s*apreciable usuario\b",
]
_BOILERPLATE_RE = re.compile("|".join(_BOILERPLATE_PATTERNS), re.IGNORECASE)

_SQL_LINE_RE = re.compile(r"(?:select|update|insert|delete)\b.{0,400}", re.IGNORECASE)
_TABLE_RE = re.compile(r"\bHW_[A-Za-z0-9_]+")


def clean_html(text):
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def strip_boilerplate(text):
    if not text:
        return ""
    text = _BOILERPLATE_RE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def extract_sql_context(text):
    """Devuelve (lineas_sql, tablas) encontradas en el texto crudo (antes de limpiar HTML)."""
    if not text:
        return [], []
    lines = [ln.strip() for ln in _SQL_LINE_RE.findall(text)]
    tables = sorted(set(_TABLE_RE.findall(text)))
    return lines, tables


def chunk_text(text, max_chars=1500, overlap=200):
    """Chunking simple por párrafos para documentos largos (Word/PDF)."""
    text = re.sub(r"\s+", " ", text or "").strip()
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = end - overlap
    return chunks
