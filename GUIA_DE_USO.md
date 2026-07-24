# Guía de uso — Base de conocimiento de tickets (freshdesk-kb)

## ¿Qué hace esta herramienta y qué no hace?

Busca, entre los tickets ya resueltos y los documentos indexados de un cliente,
los casos **más parecidos** a un problema nuevo, para usarlos de referencia al
resolver el ticket actual.

**Importante:** por ahora **no usa inteligencia artificial para redactar la
respuesta** — la empresa no autorizó todavía una API key de Anthropic para
este propósito. La herramienta solo te muestra los tickets/documentos más
similares (con su texto de resolución y el SQL que se usó, si aplica); **tú
decides, con tu criterio, cómo adaptarlo al caso nuevo.**

---

## Qué necesitas antes de empezar

1. **Python 3.12 (64 bits) instalado** en tu computadora.
   - Descarga: [python.org/downloads](https://www.python.org/downloads/)
   - Durante la instalación, marca la casilla **"Add python.exe to PATH"**.
   - Verifica que quedó bien instalado abriendo PowerShell y corriendo:
     ```powershell
     python --version
     ```
2. **El código del proyecto** — te lo comparte quien lo administra (Edson),
   ya sea clonando el repo de GitHub o copiando la carpeta.
3. **La carpeta `data\`** (la base de tickets) — también te la comparte
   Edson. **No viene incluida en GitHub** porque contiene datos de tickets de
   clientes y pesa varios MB.

---

## Instalación (una sola vez por persona)

### 1. Obtener el código

- **Opción A — con Git** (si tienes acceso al repo de GitHub):
  ```powershell
  git clone https://github.com/edsonarreola-byte/freshdesk-kb.git
  cd freshdesk-kb
  ```
- **Opción B — sin Git**: pide que te compartan la carpeta del proyecto
  (sin las subcarpetas `venv` ni `data`, esas se arman/copian aparte) y
  colócala donde prefieras, por ejemplo:
  `C:\Users\TU_USUARIO\freshdesk-kb`

### 2. Crear tu propio entorno de Python

```powershell
cd C:\Users\TU_USUARIO\freshdesk-kb
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
```

Esto tarda unos minutos la primera vez porque descarga varias librerías,
incluido un modelo de IA que corre **100% local en tu computadora** (no es
la API de Anthropic, no tiene costo ni depende de ninguna key).

### 3. Obtener la base de datos

- Pide a Edson la carpeta `data\` actualizada (contiene el archivo
  `freshdesk_kb.sqlite3` y la carpeta `chroma\`).
- Cópiala dentro de tu carpeta del proyecto, de forma que quede así:
  ```
  freshdesk-kb\
    data\
      freshdesk_kb.sqlite3
      chroma\
    query.py
    ...
  ```

### 4. Verificar que todo funciona

```powershell
venv\Scripts\python.exe query.py --list-companies
```

Si ves una lista de clientes con su ID y nombre, quedó instalado
correctamente.

---

## Uso diario — buscar un caso parecido a un ticket nuevo

### 1. Abre PowerShell y entra a la carpeta del proyecto

```powershell
cd C:\Users\TU_USUARIO\freshdesk-kb
```

### 2. (Si no recuerdas el ID del cliente) lista las empresas

```powershell
venv\Scripts\python.exe query.py --list-companies
```

### 3. Busca casos parecidos, describiendo el problema en tus palabras

```powershell
venv\Scripts\python.exe query.py --company-id <ID_DEL_CLIENTE> "descripcion del problema" --top-k 5
```

Ejemplo real:

```powershell
venv\Scripts\python.exe query.py --company-id 52449 "apoyo para desafectar el Movimiento Especial capturado y afectado del trabajador 8543" --top-k 5
```

- `--company-id`: el ID del cliente (obligatorio, ver paso 2)
- El texto entre comillas: describe el problema como si se lo explicaras a un compañero
- `--top-k`: cuántos resultados quieres ver (por defecto 5)

### 4. (Opcional) Buscar solo casos que incluyan SQL o nombres de tablas

Útil cuando ya sabes que vas a necesitar hacer una consulta/corrección en base
de datos:

```powershell
venv\Scripts\python.exe query.py --company-id 52449 "descripcion del problema" --sql-only
```

---

## Cómo leer el resultado

Cada resultado muestra:

- **Ticket o documento fuente** (ej. `Ticket #22198` o `Doc: manual.pdf`)
- **Similitud**: número entre 0 y 1 — mientras más cerca de 1, más parecido al problema nuevo
- **Asunto y problema original** del ticket
- **Resolución aplicada**, incluyendo el SQL usado (si aplica)
- Al final, si hay coincidencias con SQL, se listan las **tablas mencionadas**

---

## Cómo aplicarlo al ticket nuevo

- Usa el o los resultados con **mayor similitud** como referencia — no los copies literal.
- Adapta los datos del caso anterior (número de empleado, plaza, montos, fechas, claves) al caso actual.
- **Antes de correr cualquier `UPDATE` o `DELETE` en producción**, corre primero los `SELECT` del ejemplo para confirmar cuántos registros hay y que son los correctos para tu caso.
- Si el caso no es exactamente igual, o tienes dudas, valida con el equipo antes de aplicar.
- Esta herramienta **no reemplaza tu criterio**: te ahorra tiempo de búsqueda: la decisión final de qué aplicar es tuya.

---

## Si no hay resultados

- Puede que ese cliente no tenga tickets resueltos indexados todavía (algunos clientes tienen 0 por ahora).
- Prueba con otras palabras o una descripción más general del problema.
- Si necesitas que se agreguen manuales o documentos de un cliente a la base (no solo tickets), pídeselo a Edson — hay un proceso para eso (`ingest_docs.py` / `ingest_all.py`).

---

## Notas importantes

- **Sin IA por ahora:** la parte que redactaba una recomendación automática (`agent.py`) requiere una API key de Anthropic que la empresa no autorizó. Por eso se usa solo la búsqueda (`query.py`), y cada persona interpreta los resultados con su propio criterio, como se explica arriba.
- **Confidencialidad:** la carpeta `data\` contiene información de tickets de clientes — trátala como confidencial, no la compartas fuera de la empresa.
- **Actualizaciones:** Edson corre periódicamente el proceso de extracción para mantener la base al día y vuelve a compartir la carpeta `data\`. Si notas que faltan tickets recientes, pídele una actualización.
