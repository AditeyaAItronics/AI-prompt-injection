# Starts the API (port 8000) and the web app (port 5173) on this PC.
# Secrets come from your Windows user environment variables; nothing secret is stored in this file.
# Usage (from the repo root): powershell -File scripts/run_local.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Stop-Setup($message) {
    Write-Host "Cannot start: $message" -ForegroundColor Red
    Write-Host "See README.md, section 'Run it locally'."
    exit 1
}

$help = @{
    "GROQ_API_KEY"   = "your Groq key (console.groq.com/keys)"
    "API_KEY_SECRET" = "a long random string, e.g. `$b = New-Object byte[] 48; (New-Object Security.Cryptography.RNGCryptoServiceProvider).GetBytes(`$b); [Environment]::SetEnvironmentVariable('API_KEY_SECRET', [Convert]::ToBase64String(`$b), 'User')"
    "CLERK_JWKS_URL" = "your Clerk development instance's JWKS URL (https://<frontend-api>/.well-known/jwks.json)"
}
foreach ($name in "GROQ_API_KEY", "API_KEY_SECRET", "CLERK_JWKS_URL") {
    $v = [Environment]::GetEnvironmentVariable($name, "User")
    if (-not $v) { Stop-Setup "set the $name user environment variable first: $($help[$name]). Then open a new terminal." }
    Set-Item "env:$name" $v
}
if (-not (Test-Path ".venv\Scripts\python.exe")) { Stop-Setup "no .venv found. Create it and run: pip install -e "".[dev,server,ml]""" }
if (-not $env:CLASSIFIER_MODEL) { $env:CLASSIFIER_MODEL = "models/firewall-deberta" }
if (-not (Test-Path $env:CLASSIFIER_MODEL)) { Stop-Setup "the classifier is missing: $env:CLASSIFIER_MODEL (see CLAUDE.md, things not in git)." }
if (-not (Test-Path "web\.env.local")) { Stop-Setup "web\.env.local is missing. Copy web\.env.example and fill in the Clerk publishable key." }
if (-not (Test-Path "web\node_modules")) { Stop-Setup "web packages are not installed. Run: cd web; npm install" }
foreach ($port in 8000, 5173) {
    if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) { Stop-Setup "port $port is already in use. Stop whatever is running there first." }
}

$env:PYTHONUTF8 = "1"
if (-not $env:DATABASE_URL) { $env:DATABASE_URL = "sqlite:///./local.db" }
$env:WEB_ORIGIN = "http://localhost:5173"
$env:CLERK_AUTHORIZED_PARTIES = "http://localhost:5173"

.venv\Scripts\python.exe -m alembic upgrade head
if ($LASTEXITCODE -ne 0) { Stop-Setup "database migration failed (see the error above)." }

# The API runs in its own window (it inherits the variables set above); close that window to stop it.
Start-Process powershell -ArgumentList "-NoExit", "-Command", ".venv\Scripts\python.exe -m uvicorn server.main:create_app --factory --port 8000"
Write-Host "API starting in a new window on http://localhost:8000 (the classifier takes a few seconds to load)."
Write-Host "Web app: http://localhost:5173  (Ctrl+C here stops it)"
Set-Location web
npm run dev -- --port 5173 --strictPort
