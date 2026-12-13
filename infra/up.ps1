# One-command local start (Windows PowerShell). From the repo root:
#   .\infra\up.ps1            ledger, agents, web, postgres with demo data
#   .\infra\up.ps1 -Fixtures  web on C's built-in demo data (full demo, J-1042, no backend needed)
#   .\infra\up.ps1 -Mock      web against the Prism mock of contracts/openapi.yaml
#   .\infra\up.ps1 -Fresh     wipe the database first (reload schema and demo data)
#   .\infra\up.ps1 -Down      stop everything
param([switch]$Mock, [switch]$Fixtures, [switch]$Fresh, [switch]$Down)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
$compose = @("compose", "-f", "infra/docker-compose.yml", "--env-file", "infra/.env")

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { throw "Docker Desktop is not installed or not running." }

if ($Down) {
  if (Test-Path infra/.env) { & docker @compose --profile mock down }
  return
}

function New-Secret {
  $bytes = New-Object byte[] 24
  [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
  -join ($bytes | ForEach-Object { $_.ToString("x2") })
}

if (-not (Test-Path infra/.env)) {
  $lines = Get-Content infra/.env.example | ForEach-Object {
    if ($_ -match '^(DB_PASSWORD|JWT_SECRET|AGENT_TOKEN|CREDENTIAL_SECRET)=$') { "$($Matches[1])=$(New-Secret)" } else { $_ }
  }
  # UTF-8 without BOM and LF endings, so Docker reads the first variable correctly
  [System.IO.File]::WriteAllText((Join-Path (Get-Location) "infra/.env"), (($lines -join "`n") + "`n"), (New-Object System.Text.UTF8Encoding $false))
  Write-Host "Made infra/.env with new local secrets (never commit it)."
}

if ($Fresh) { & docker @compose --profile mock down -v }
# (an empty $env: value deletes the variable on Windows, so the mode comes from a second env file)
if ($Mock) {
  & docker @compose --env-file infra/env/mock.env --profile mock up -d --build
} elseif ($Fixtures) {
  & docker @compose --env-file infra/env/fixtures.env up -d --build
} else {
  & docker @compose up -d --build
}
if ($LASTEXITCODE -ne 0) { throw "docker compose failed; see the output above." }

Write-Host -NoNewline "Waiting for the services"
for ($i = 0; $i -lt 60; $i++) {
  try {
    Invoke-WebRequest -UseBasicParsing -TimeoutSec 4 http://localhost:8000/health | Out-Null
    Invoke-WebRequest -UseBasicParsing -TimeoutSec 4 http://localhost:3000/login | Out-Null
    Write-Host ""
    Write-Host "SonaSetu is up:"
    if ($Fixtures) { Write-Host "  web     http://localhost:3000   (C's demo data: log in as +919000000001, Ravi Jewellers)" }
    elseif ($Mock) { Write-Host "  web     http://localhost:3000   (answers come from the mock)" }
    else { Write-Host "  web     http://localhost:3000   (live ledger: screens work as A's endpoints land)" }
    Write-Host "  ledger  http://localhost:8000/docs"
    Write-Host "  agents  http://localhost:8100/status"
    if ($Mock) { Write-Host "  mock    http://localhost:4010" }
    try {
      $dblog = (& docker @compose logs postgres 2>&1 | Out-String)
      if ($dblog -match "SonaSetu WARNING") {
        Write-Host "NOTE: contracts/schema.sql loaded with errors; see docs/contract-requests/D-004.md"
      }
    } catch { }
    return
  } catch { Write-Host -NoNewline "."; Start-Sleep -Seconds 5 }
}
Write-Host ""
throw "Not up after 5 minutes. See: docker compose -f infra/docker-compose.yml --env-file infra/.env logs"
