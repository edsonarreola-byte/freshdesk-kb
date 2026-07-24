"""
Extrae tickets resueltos/cerrados de Freshdesk para los clientes del flujo de trabajo
(todas las empresas excepto MPG_SSC y MPG_PEPSICO) y guarda metadata + resoluciones en SQLite.

Uso:
    venv\\Scripts\\python.exe extract.py
"""
import datetime

from tqdm import tqdm

import db
import freshdesk_api
from config import EXCLUDED_COMPANY_IDS, HISTORY_MONTHS, RESOLVED_STATUSES


def main():
    conn = db.get_conn()

    print("Obteniendo lista de empresas...")
    companies = freshdesk_api.get_companies()
    companies = [c for c in companies if c["id"] not in EXCLUDED_COMPANY_IDS]
    print(f"{len(companies)} empresas en el flujo de trabajo (excluidas: {EXCLUDED_COMPANY_IDS})")

    updated_since = (
        datetime.datetime.utcnow() - datetime.timedelta(days=HISTORY_MONTHS * 30)
    ).strftime("%Y-%m-%dT00:00:00Z")

    for company in tqdm(companies, desc="Empresas"):
        db.upsert_company(conn, company["id"], company["name"], company.get("description"))
        conn.commit()

        count = 0
        for ticket in freshdesk_api.iter_tickets_for_company(company["id"], updated_since):
            db.upsert_ticket(conn, ticket)
            count += 1
        conn.commit()
        tqdm.write(f"  {company['name']}: {count} tickets actualizados")

    print("Descargando resoluciones (conversaciones) de tickets resueltos/cerrados...")
    pending = db.tickets_pending_conversations(conn)
    print(f"{len(pending)} tickets pendientes de descargar conversaciones")

    for ticket_id in tqdm(pending, desc="Conversaciones"):
        notes = freshdesk_api.get_ticket_conversations(ticket_id)
        for note in notes:
            if note.get("body_text"):
                db.insert_resolution(conn, ticket_id, note)
        db.mark_conversations_fetched(conn, ticket_id)
        conn.commit()

    print("Listo. Base de datos en:", db.DB_PATH)


if __name__ == "__main__":
    main()
