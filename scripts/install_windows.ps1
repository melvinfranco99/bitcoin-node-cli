# Installs bitcoin-node-cli into a local virtual environment on Windows.
$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoDir = Split-Path -Parent $ScriptDir
$VenvDir = Join-Path $RepoDir ".venv"

$PythonBin = "python"
if (-not (Get-Command $PythonBin -ErrorAction SilentlyContinue)) {
    $PythonBin = "py"
}
if (-not (Get-Command $PythonBin -ErrorAction SilentlyContinue)) {
    Write-Error "Python was not found. Install Python 3.9+ from https://python.org first."
    exit 1
}

Write-Host "Creating virtual environment at $VenvDir ..."
& $PythonBin -m venv $VenvDir

Write-Host "Installing bitcoin-node-cli ..."
& "$VenvDir\Scripts\pip.exe" install --upgrade pip | Out-Null
& "$VenvDir\Scripts\pip.exe" install $RepoDir

Write-Host ""
Write-Host "Install complete."
Write-Host ""
Write-Host "Activate the environment with:"
Write-Host "    $VenvDir\Scripts\Activate.ps1"
Write-Host ""
Write-Host "Then run:"
Write-Host "    bitcoin-node-cli"
Write-Host ""
Write-Host "Or run it directly without activating:"
Write-Host "    $VenvDir\Scripts\bitcoin-node-cli.exe"
Write-Host ""
Write-Host "Make sure bitcoind is already running on this machine before using it."
