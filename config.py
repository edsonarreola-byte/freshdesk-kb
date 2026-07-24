import os
import sys

FRESHDESK_DOMAIN = os.environ.get("FRESHDESK_DOMAIN", "harweb")
FRESHDESK_API_KEY = os.environ.get("FRESHDESK_API_KEY")

if not FRESHDESK_API_KEY:
    sys.exit(
        "Falta la variable de entorno FRESHDESK_API_KEY.\n"
        "Configúrala en tu propia terminal con:\n"
        '  setx FRESHDESK_API_KEY "tu_api_key_aqui"\n'
        "y abre una terminal nueva antes de volver a correr el script."
    )

BASE_URL = f"https://{FRESHDESK_DOMAIN}.freshdesk.com/api/v2"

# Clientes excluidos del flujo de trabajo (ver memoria: freshdesk-workflow-clients)
EXCLUDED_COMPANY_IDS = {1493230, 1493232}  # MPG_PEPSICO, MPG_SSC

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "freshdesk_kb.sqlite3")
CHROMA_PATH = os.path.join(os.path.dirname(__file__), "data", "chroma")

# Estatus que se consideran "resueltos" y por lo tanto candidatos a base de conocimiento
RESOLVED_STATUSES = {4, 5}  # Resolved, Closed

# Alcance histórico inicial
HISTORY_MONTHS = 18
