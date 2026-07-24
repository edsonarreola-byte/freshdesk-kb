"""
Agente de IA: dado un problema nuevo de un cliente, busca tickets y documentos
resueltos similares en la base de conocimiento (via query.retrieve) y le pide a
Claude que redacte una recomendacion de solucion citando las fuentes usadas.

Requiere la variable de entorno ANTHROPIC_API_KEY (una sola vez, en tu propia
terminal, no en el chat):
    setx ANTHROPIC_API_KEY "tu_api_key_de_anthropic"
Cierra y abre una terminal nueva para que tome la variable.

Uso:
    venv\\Scripts\\python.exe agent.py --company-id 52451 "empleado no refleja dias de incapacidad"
    venv\\Scripts\\python.exe agent.py --company-id 1517908 "error en calculo de nomina" --sql-only
"""
import argparse

import anthropic

from query import retrieve

MODEL = "claude-opus-5"

SYSTEM_PROMPT = (
    "Eres un asistente de soporte tecnico para el equipo de Harweb. Te doy tickets "
    "y documentos resueltos anteriormente para un cliente, similares a un problema "
    "nuevo que acaba de reportar. Con base UNICAMENTE en ese contexto, propon los "
    "pasos de solucion mas probables, en espanol, de forma clara y accionable para "
    "un agente de soporte. Cita el ticket o documento del que sacaste cada "
    "recomendacion (por ejemplo 'Ticket #12345' o 'Doc: manual.pdf'). Si el "
    "contexto no es suficiente para responder con confianza, dilo explicitamente y "
    "sugiere escalar a un humano en vez de inventar una solucion. Si hay SQL o "
    "nombres de tablas relevantes en el contexto, incluyelos en tu respuesta."
)


def build_context(results):
    parts = []
    for r in results:
        meta = r["meta"]
        source = meta.get("source", "ticket")
        label = (
            f"Ticket #{meta.get('ticket_id')}"
            if source == "ticket"
            else f"Doc: {meta.get('file_name')} (fragmento {meta.get('chunk_index')})"
        )
        parts.append(f"--- {label} (similitud: {1 - r['distance']:.2f}) ---\n{r['document']}")
    return "\n\n".join(parts)


def ask(company_id, question, top_k=5, sql_only=False):
    results = retrieve(company_id, question, top_k=top_k, sql_only=sql_only)
    if not results:
        print("No se encontraron resultados para esta empresa" + (" con SQL/tablas" if sql_only else "") + ".")
        return

    context = build_context(results)
    client = anthropic.Anthropic()
    response = client.messages.create(
        model=MODEL,
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": (
                    f"Problema nuevo del cliente:\n{question}\n\n"
                    f"Contexto de tickets/documentos resueltos anteriormente:\n\n{context}"
                ),
            }
        ],
    )

    text = next((b.text for b in response.content if b.type == "text"), "")
    print(text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question", help="Descripcion del problema nuevo")
    parser.add_argument("--company-id", type=int, required=True)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--sql-only", action="store_true", help="Solo usar contexto que contiene SQL/nombres de tablas")
    args = parser.parse_args()

    ask(args.company_id, args.question, args.top_k, args.sql_only)
