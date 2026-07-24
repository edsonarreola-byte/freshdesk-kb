import time

import requests

from config import BASE_URL, FRESHDESK_API_KEY

session = requests.Session()
session.auth = (FRESHDESK_API_KEY, "X")
session.headers.update({"Content-Type": "application/json"})


def _request(method, path, **kwargs):
    url = f"{BASE_URL}{path}"
    while True:
        resp = session.request(method, url, timeout=30, **kwargs)
        if resp.status_code == 429:
            retry_after = int(resp.headers.get("Retry-After", "10"))
            print(f"  Rate limited, esperando {retry_after}s...")
            time.sleep(retry_after)
            continue
        resp.raise_for_status()
        return resp


def get_companies():
    companies = []
    page = 1
    while True:
        resp = _request("GET", "/companies", params={"page": page, "per_page": 100})
        batch = resp.json()
        if not batch:
            break
        companies.extend(batch)
        page += 1
    return companies


def iter_tickets_for_company(company_id, updated_since):
    page = 1
    while True:
        resp = _request(
            "GET",
            "/tickets",
            params={
                "company_id": company_id,
                "updated_since": updated_since,
                "order_by": "updated_at",
                "order_type": "asc",
                "per_page": 100,
                "page": page,
                "include": "description",
            },
        )
        batch = resp.json()
        if not batch:
            return
        for t in batch:
            yield t
        if len(batch) < 100:
            return
        page += 1


def get_ticket_conversations(ticket_id):
    notes = []
    page = 1
    while True:
        resp = _request(
            "GET",
            f"/tickets/{ticket_id}/conversations",
            params={"page": page, "per_page": 100},
        )
        batch = resp.json()
        if not batch:
            break
        notes.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return notes
