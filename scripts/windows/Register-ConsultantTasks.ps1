Param(
  [string]$Python = "python",
  [string]$EnvFile = "C:\\etc\\consultant_agent.env",
  [string]$IntervalMinutes = "5"
)

$ErrorActionPreference = 'Stop'

$Trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes $IntervalMinutes) -RepetitionDuration ([TimeSpan]::MaxValue)
$Action = New-ScheduledTaskAction -Execute $Python -Argument "-m consultant_agent.cli process --env $EnvFile"

Register-ScheduledTask -TaskName "Consultant-Process" -Trigger $Trigger -Action $Action -RunLevel Highest -Force
Write-Host "Tarea registrada (Consultant-Process)."

