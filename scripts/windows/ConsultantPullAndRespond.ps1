Param(
  [string]$SftpHost = $env:SFTP_HOST | ForEach-Object { if ($_ -ne $null -and $_ -ne '') { $_ } else { '127.0.0.1' } },
  [int]$SftpPort = [int]($env:SFTP_PORT | ForEach-Object { if ($_ -ne $null -and $_ -ne '') { $_ } else { '22' } }),
  [string]$SftpUser = $(if ($env:SFTP_USER) { $env:SFTP_USER } else { 'consultant' }),
  [string]$SshKey = $(if ($env:SFTP_KEY) { $env:SFTP_KEY } else { "$HOME/.ssh/id_ed25519" }),
  [string]$RemoteRoot = $(if ($env:REMOTE_ROOT) { $env:REMOTE_ROOT } else { '/' })
)

$ErrorActionPreference = 'Stop'

$LogDir = "logs"
$LogFile = Join-Path $LogDir "consultant.ps1.log"
$WorkDir = "work/consultant"
$ClaimsDir = Join-Path $WorkDir "claims"
$RespDir = Join-Path $WorkDir "responses"
$Ledger = Join-Path $WorkDir ".processed.claims"

New-Item -ItemType Directory -Force -Path $LogDir,$ClaimsDir,$RespDir | Out-Null
if (-not (Test-Path $Ledger)) { New-Item -ItemType File -Path $Ledger | Out-Null }

function Log([string]$msg) { "[$(Get-Date -Format o)] $msg" | Tee-Object -FilePath $LogFile -Append }

$remoteInsOut = "$RemoteRoot/insurer/outgoing"
$remoteInsIn = "$RemoteRoot/insurer/incoming"
$remoteConOut = "$RemoteRoot/consultant/outgoing"

Log "Pull reclamos desde $SftpHost:$remoteInsOut"

$batchPull = Join-Path $WorkDir "pull_insurer.batch"
@(
  "cd $remoteInsOut",
  "lcd $ClaimsDir",
  "mget -p *.csv"
) | Set-Content -NoNewline -Path $batchPull

sftp -i $SshKey -P $SftpPort -b $batchPull "$SftpUser@$SftpHost" 2>&1 | Tee-Object -FilePath $LogFile -Append | Out-Null

$processed = Get-Content $Ledger -ErrorAction SilentlyContinue
Get-ChildItem -Path $ClaimsDir -Filter *.csv | ForEach-Object {
  $base = $_.Name
  if ($processed -contains $base) { return }
  $out = Join-Path $RespDir ("response_" + $base)
  Log "Procesando $base -> $(Split-Path $out -Leaf)"
  python scripts/consultant_validate.py $_.FullName $out 2>&1 | Tee-Object -FilePath $LogFile -Append | Out-Null
  $batchPush = Join-Path $WorkDir "push_response.batch"
  @(
    "cd $remoteConOut",
    "put `"$out`"",
    "cd $remoteInsIn",
    "put `"$out`""
  ) | Set-Content -NoNewline -Path $batchPush
  sftp -i $SshKey -P $SftpPort -b $batchPush "$SftpUser@$SftpHost" 2>&1 | Tee-Object -FilePath $LogFile -Append | Out-Null
  Add-Content -Path $Ledger -Value $base
}

Log "Ciclo completado"

