<#
.SYNOPSIS
    Registra a tarefa agendada "IndicesBCB_UpdateData" no Windows Task Scheduler,
    para rodar update_data.py diariamente e manter o cache de indices atualizado
    mesmo com o dashboard fechado.
#>

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$pythonExe = Join-Path $projectRoot ".venv\Scripts\python.exe"
$updateScript = Join-Path $projectRoot "update_data.py"
$taskName = "IndicesBCB_UpdateData"

if (-not (Test-Path $pythonExe)) {
    throw "Nao encontrei o Python do venv em '$pythonExe'. Rode 'python -m venv .venv' e instale requirements.txt antes de agendar."
}

$action = New-ScheduledTaskAction -Execute $pythonExe -Argument "`"$updateScript`"" -WorkingDirectory $projectRoot
$trigger = New-ScheduledTaskTrigger -Daily -At 6:00AM
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopOnIdleEnd `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 5) `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

Register-ScheduledTask -TaskName $taskName `
    -Action $action -Trigger $trigger -Settings $settings `
    -Description "Atualiza cache de indices economicos (IPCA, IPCA-15, IGP-M, IPC-Fipe, IPA-DI) via API SGS/BCB" `
    -Force | Out-Null

Write-Output "Tarefa '$taskName' registrada com sucesso. Roda diariamente as 06:00."
Write-Output "Para testar agora: Start-ScheduledTask -TaskName '$taskName'"
Write-Output "Para remover: .\scripts\unregister_task.ps1"
