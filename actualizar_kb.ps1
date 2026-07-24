# Actualiza la base de conocimiento completa: tickets nuevos de Freshdesk,
# reindexado de tickets resueltos, y documentos manuales por cliente.
# Pensado para correr manualmente o via Tarea Programada de Windows.

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$logDir = Join-Path $PSScriptRoot "logs"
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir | Out-Null }
$logFile = Join-Path $logDir ("actualizar_{0}.log" -f (Get-Date -Format "yyyyMMdd_HHmmss"))
Start-Transcript -Path $logFile -Append | Out-Null

Write-Host "=== 1/3: extract.py (tickets nuevos de Freshdesk) ==="
& ".\venv\Scripts\python.exe" extract.py

Write-Host "`n=== 2/3: embed.py (reindexar tickets resueltos) ==="
& ".\venv\Scripts\python.exe" embed.py

$docsRoot = Join-Path $PSScriptRoot "docs_por_cliente"
if (Test-Path $docsRoot) {
    Write-Host "`n=== 3/3: ingest_all.py (documentos manuales por cliente) ==="
    & ".\venv\Scripts\python.exe" ingest_all.py --root $docsRoot
} else {
    Write-Host "`n=== 3/3: se omite ingest_all.py (no existe $docsRoot) ==="
}

Write-Host "`nActualizacion completa."
Stop-Transcript | Out-Null
