Param(
  [string]$Python = "python",
  [string]$EnvFile = "C:\\etc\\insurer_agent.env",
  [string]$IntervalMinutes = "5"
)

$ErrorActionPreference = 'Stop'

$Trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes $IntervalMinutes) -RepetitionDuration ([TimeSpan]::MaxValue)
$Action1 = New-ScheduledTaskAction -Execute $Python -Argument "-m insurer_agent.cli produce-claims --env $EnvFile"
$Action2 = New-ScheduledTaskAction -Execute $Python -Argument "-m insurer_agent.cli ingest-results --env $EnvFile"

Register-ScheduledTask -TaskName "Insurer-Produce" -Trigger $Trigger -Action $Action1 -RunLevel Highest -Force
Register-ScheduledTask -TaskName "Insurer-Ingest" -Trigger $Trigger -Action $Action2 -RunLevel Highest -Force
Write-Host "Tareas registradas (Insurer-Produce, Insurer-Ingest)."

