$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$parentDir = Split-Path -Parent (Get-Location)
$backupName = "opex-manager-backup-$timestamp"
$backupPath = Join-Path $parentDir $backupName

Write-Host "🛡️ Creating backup: $backupPath" -ForegroundColor Cyan

# Exclude large/unnecessary directories
$exclude = @("node_modules", "__pycache__", ".git", ".venv", ".agent")

# Use Robocopy for fast and reliable copying with exclusions
robocopy . $backupPath /E /XF $exclude /XD $exclude /NP /NFL /NDL

if ($LASTEXITCODE -lt 8) {
    Write-Host "✅ Backup created successfully at $backupPath" -ForegroundColor Green
} else {
    Write-Host "❌ Backup failed with exit code $LASTEXITCODE" -ForegroundColor Red
}
