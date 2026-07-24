# Freshdesk KB — base de conocimiento local de resoluciones

Extrae tickets resueltos/cerrados de Freshdesk (solo clientes del flujo de trabajo,
excluye MPG_SSC y MPG_PEPSICO), los guarda en SQLite y genera un índice vectorial
local (Chroma + embeddings multilingües, sin llamadas externas) para poder consultar
por cliente posibles soluciones a un problema nuevo.

## 1. Configurar la API key (una sola vez)

En una terminal PowerShell tuya (no en el chat):

```powershell
setx FRESHDESK_API_KEY "tu_api_key_de_freshdesk"
```

Cierra y abre una terminal nueva para que tome la variable.

Tu dominio de Freshdesk (`harweb`) ya está configurado por defecto en `config.py`.
Si es distinto, define también `FRESHDESK_DOMAIN`.

## 2. Extraer tickets desde Freshdesk

```powershell
cd C:\Users\edson.arreola\freshdesk-kb
venv\Scripts\python.exe extract.py
```

Descarga tickets resueltos/cerrados de los últimos 18 meses (ajustable en
`config.py` -> `HISTORY_MONTHS`) de todas las empresas del flujo de trabajo, y
sus conversaciones (resoluciones). Guarda todo en `data/freshdesk_kb.sqlite3`.
Se puede volver a correr para actualizar (usa `updated_since` internamente vía
`ON CONFLICT` upserts, no duplica).

## 3. Generar el índice vectorial

```powershell
venv\Scripts\python.exe embed.py
```

La primera vez descarga el modelo de embeddings (`paraphrase-multilingual-mpnet-base-v2`,
~1GB, se queda en caché local). Genera el índice en `data/chroma/`.

## 4. Consultar (agente por cliente)

```powershell
venv\Scripts\python.exe query.py --list-companies
venv\Scripts\python.exe query.py --company-id 52451 "empleado no refleja dias de incapacidad"
```

## Mantenimiento

Para refrescar con tickets nuevos: volver a correr `extract.py` y luego `embed.py`
(usa `upsert`, no reprocesa lo ya indexado si no cambió).
