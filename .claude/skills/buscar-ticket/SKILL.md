---
name: buscar-ticket
description: Busca en freshdesk-kb tickets y documentos resueltos similares a un problema nuevo de un cliente, y redacta una recomendacion de solucion citando las fuentes. Usar cuando el usuario pida ayuda para resolver un ticket, de un company_id (o nombre de cliente) y una descripcion del problema, o pida "buscar en la base de conocimiento" / "que se hizo antes con esto".
---

# Buscar ticket similar y recomendar solución

Este skill reemplaza a `agent.py` (que requiere una API key de Anthropic que
la empresa no autorizó) usando en su lugar la suscripción interactiva de
Claude Code: tú corres la búsqueda con una herramienta, y luego redactas la
recomendación directamente en la conversación, sin llamar a la API por tu
cuenta.

## Pasos

1. **Ubica el proyecto.** Verifica que el directorio de trabajo actual
   contenga `query.py` y `venv\Scripts\python.exe`. Si no los encuentras ahí,
   pregunta al usuario la ruta de su carpeta `freshdesk-kb` antes de seguir.

2. **Obtén los parámetros.** Necesitas:
   - `company_id`: si el usuario dio un nombre de cliente en vez de un ID,
     corre primero `venv\Scripts\python.exe query.py --list-companies` para
     resolverlo. Si el usuario no dio ningún identificador de cliente,
     pregúntale.
   - La descripción del problema, en las palabras que haya usado el usuario
     (no la reescribas antes de buscar).

3. **Corre la búsqueda** con la herramienta PowerShell, desde la carpeta del
   proyecto:
   ```
   venv\Scripts\python.exe query.py --company-id <ID> "<descripcion del problema>" --top-k 5
   ```
   Si el usuario menciona SQL, tablas, o que ya sabe que es una corrección de
   base de datos, agrega `--sql-only`.

4. **Si no hay resultados**, dilo directamente (puede que ese cliente no
   tenga tickets resueltos indexados todavía) y sugiere reformular la
   búsqueda con otras palabras o escalar a un compañero — no inventes una
   solución.

5. **Si hay resultados**, redacta la recomendación en español, siguiendo
   estas reglas (las mismas que usa el system prompt de `agent.py`):
   - Basarte ÚNICAMENTE en el contexto recuperado — no uses conocimiento
     externo para inventar pasos.
   - Citar el ticket o documento del que sale cada recomendación (ej.
     "Ticket #22198" o "Doc: manual.pdf").
   - Adaptar los datos del caso anterior (número de empleado, plaza, montos,
     claves) al caso nuevo, no copiarlos literal.
   - Si hay SQL en el contexto, inclúyelo, y recuerda validar con `SELECT`
     antes de correr cualquier `UPDATE`/`DELETE` en producción.
   - Si el contexto no es suficiente para responder con confianza, dilo
     explícitamente y sugiere escalar a un humano en vez de forzar una
     respuesta.

No uses la API de Anthropic ni ningún paquete `anthropic` de Python para este
skill — todo el paso de "razonar sobre el contexto" lo haces tú, Claude Code,
directamente en la conversación.
