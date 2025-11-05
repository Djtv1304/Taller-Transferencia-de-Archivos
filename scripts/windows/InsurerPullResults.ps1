Param(
  [string]$SftpHost = $env:SFTP_HOST | ForEach-Object { if ($_ -ne $null -and $_ -ne '') { $_ } else { '127.0.0.1' } },
  [int]$SftpPort = [int]($env:SFTP_PORT | ForEach-Object { if ($_ -ne $null -and $_ -ne '') { $_ } else { '22' } }),
  [string]$SftpUser = $(if ($env:SFTP_USER) { $env:SFTP_USER } else { 'insurer' }),
  [string]$SshKey = $(if ($env:SFTP_KEY) { $env:SFTP_KEY } else { "$HOME/.ssh/id_ed25519" }),
  [string]$RemoteRoot = $(if ($env:REMOTE_ROOT) { $env:REMOTE_ROOT } else { '/' })
)

$ErrorActionPreference = 'Stop'

$LogDir = "logs"
$LogFile = Join-Path $LogDir "insurer.ps1.log"
$WorkDir = "work/insurer"
$InDir = Join-Path $WorkDir "incoming"

New-Item -ItemType Directory -Force -Path $LogDir,$InDir | Out-Null

function Log([string]$msg) { "[$(Get-Date -Format o)] $msg" | Tee-Object -FilePath $LogFile -Append }

$remoteIn = "$RemoteRoot/insurer/incoming"
$remoteProcessed = "$RemoteRoot/insurer/processed"

Log "Pull respuestas desde $SftpHost:$remoteIn"

$batchPull = Join-Path $WorkDir "pull_results.batch"
@(
  "cd $remoteIn",
  "lcd $InDir",
  "mget -p *.csv"
) | Set-Content -NoNewline -Path $batchPull

sftp -i $SshKey -P $SftpPort -b $batchPull "$SftpUser@$SftpHost" 2>&1 | Tee-Object -FilePath $LogFile -Append | Out-Null

# Mover remoto a processed/
$batchMove = Join-Path $WorkDir "move_processed.batch"
"cd $remoteIn" | Set-Content -NoNewline -Path $batchMove
Get-ChildItem -Path $InDir -Filter *.csv | ForEach-Object {
  Add-Content -Path $batchMove -Value "`nrename $remoteIn/$($_.Name) $remoteProcessed/$($_.Name)"
}

try {
  sftp -i $SshKey -P $SftpPort -b $batchMove "$SftpUser@$SftpHost" 2>&1 | Tee-Object -FilePath $LogFile -Append | Out-Null
  Log "Remotos movidos a $remoteProcessed"
} catch {
  Log "ADVERTENCIA: No se pudieron mover remotos a processed/"
}

Log "Pull completado. Archivos locales en $InDir"

