# Công cụ thực nghiệm
param([ValidateRange(1,65535)][int]$Port = 8000)
$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$pythonPath = Join-Path $repoRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) {
    $pythonPath = Join-Path (Split-Path -Parent $repoRoot) '.venv/Scripts/python.exe'
}
if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Tạo môi trường ảo và cài requirements.txt trước.' }
Push-Location $repoRoot
try {
    & $pythonPath -X utf8 manage.py check
    if ($LASTEXITCODE -ne 0) { throw 'Django check failed.' }
    & $pythonPath -X utf8 manage.py migrate --noinput
    if ($LASTEXITCODE -ne 0) { throw 'Migration failed.' }
    & $pythonPath -X utf8 manage.py runserver "127.0.0.1:$Port"
} finally { Pop-Location }
