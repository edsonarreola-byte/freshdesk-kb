# Guía de uso — Base de conocimiento de tickets (freshdesk-kb)

Esta guía es para usarse **con Claude Code** — no necesitas escribir comandos
de Python ni saber programar. Solo necesitas saber abrir el Símbolo del
sistema (cmd), abrir Claude Code, y escribirle en español lo que necesitas.

**Importante:** por ahora **no está disponible la parte de inteligencia
artificial automática** (`agent.py`, que necesitaba una API key de Anthropic
que la empresa no autorizó). En su lugar, usamos **Claude Code directamente**
para buscar y redactar la recomendación — con tu propia cuenta/suscripción,
sin ninguna key adicional.

---

## Parte 1 — Configuración inicial (una sola vez)

Sigue estos pasos una sola vez, la primera vez que vayas a usar la
herramienta en tu computadora.

**Paso 1.** Pide a Edson que te comparta la carpeta `freshdesk-kb` (por
OneDrive, Teams, o USB) y guárdala en tu computadora. Por ejemplo, en el
Escritorio, de forma que quede en:
```
C:\Users\TU_USUARIO\Desktop\freshdesk-kb
```

**Paso 2.** Abre el Símbolo del sistema: presiona la tecla de Windows,
escribe `cmd` y da Enter.

**Paso 3.** En la ventana que se abrió, escribe esto y da Enter (ajusta la
ruta si guardaste la carpeta en otro lugar):
```
cd Desktop\freshdesk-kb
```

**Paso 4.** Escribe esto y da Enter, para abrir Claude Code dentro de esa
carpeta:
```
claude
```
Si es la primera vez que usas Claude Code en esa computadora, te va a pedir
iniciar sesión con tu cuenta — sigue las instrucciones que aparezcan en
pantalla o en el navegador.

**Paso 5.** Ya con Claude Code abierto, escríbele exactamente esto y da
Enter:
```
Prepara este proyecto para que pueda usarlo: crea el entorno de Python (venv) e instala las dependencias de requirements.txt
```
Claude Code va a instalar todo lo necesario automáticamente (puede tardar
unos minutos la primera vez, porque descarga un modelo de IA que corre
100% en tu computadora — no es la API de Anthropic, no tiene costo). Si te
pide confirmar algún paso o instalación, responde que sí.

**Paso 6.** Pide a Edson la carpeta `data` actualizada (contiene la base de
tickets, no viene incluida en el paso 1) y cópiala dentro de tu carpeta del
proyecto, de forma que quede así:
```
freshdesk-kb\
  data\
    freshdesk_kb.sqlite3
    chroma\
  query.py
  ...
```

**Paso 7.** Para confirmar que todo quedó bien, escríbele a Claude Code:
```
Verifica que la base de conocimiento funciona: lista las empresas disponibles
```
Si te muestra una lista de nombres de clientes, quedó listo. Este paso 7 ya
no lo vuelves a repetir — solo la primera vez.

---

## Parte 2 — Uso diario: buscar un caso parecido a un ticket nuevo

**Paso 1.** Abre el Símbolo del sistema (cmd).

**Paso 2.** Entra a la carpeta del proyecto:
```
cd Desktop\freshdesk-kb
```

**Paso 3.** Abre Claude Code:
```
claude
```

**Paso 4.** Escríbele tu problema en tus propias palabras, mencionando el
nombre o ID del cliente. Por ejemplo:
```
Busca en la base de conocimiento un caso parecido a este problema del cliente INCAN: el empleado 06-8824 tiene un movimiento de aguinaldo duplicado en la misma plaza que otro trabajador y no deja capturar al segundo
```

No necesitas ninguna palabra mágica ni comando especial — basta con pedirlo
en español, como si le explicaras el problema a un compañero.

**Paso 5.** Espera la respuesta. Claude Code va a:
1. Buscar tickets y documentos resueltos parecidos en la base de ese cliente
2. Leerlos y redactar una recomendación de solución, citando de dónde la sacó (por ejemplo "Ticket #22195")

**Paso 6.** Revisa la recomendación con tu propio criterio antes de
aplicarla:
- **No la copies literal** — adapta los datos del caso anterior (número de
  empleado, plaza, montos, claves) al caso nuevo.
- Si la recomendación incluye código SQL, **primero corre los `SELECT`** que
  te indique para confirmar que son los registros correctos, antes de correr
  cualquier `UPDATE` o `DELETE` en producción.
- Si tienes dudas o el caso no es exactamente igual, valida con el equipo
  antes de aplicar.

**Paso 7.** Si Claude Code te dice que no encontró resultados:
- Prueba a describir el problema con otras palabras, o pídele: "busca de
  forma más general".
- Si sigue sin encontrar nada, es probable que ese cliente no tenga tickets
  resueltos indexados todavía, o que sea un caso genuinamente nuevo.

---

## Preguntas frecuentes

**¿Tengo que escribir `/buscar-ticket`?**
No es obligatorio — puedes simplemente describir tu problema en español, como
en el ejemplo del Paso 4, y Claude Code entiende que debe usar la
herramienta de búsqueda. Si prefieres, también puedes escribir directamente
`/buscar-ticket` seguido del cliente y el problema.

**¿Necesito una API key de Anthropic o de Freshdesk?**
No. Para buscar y pedir recomendaciones, solo necesitas tu cuenta normal de
Claude Code (la misma con la que inicias sesión). Las API keys solo las
maneja Edson, para actualizar la base de datos por detrás.

**¿Y si Claude Code me pide instalar algo que no reconozco (Python, Git,
etc.)?**
Es normal la primera vez — díselo que sí, forma parte de dejar tu
computadora lista para usar la herramienta. Si algo falla o no estás
seguro, avísale a Edson antes de continuar.

---

## Notas importantes

- **Confidencialidad:** la carpeta `data\` contiene información de tickets
  de clientes — trátala como confidencial, no la compartas fuera de la
  empresa.
- **Actualizaciones:** Edson corre periódicamente el proceso de extracción
  para mantener la base al día y vuelve a compartir la carpeta `data\`. Si
  notas que faltan tickets recientes, pídele una actualización (Paso 6 de
  la Parte 1, pero solo reemplazando la carpeta `data`).
- Esta herramienta **no reemplaza tu criterio**: te ahorra tiempo de
  búsqueda — la decisión final de qué aplicar en cada ticket sigue siendo
  tuya.
