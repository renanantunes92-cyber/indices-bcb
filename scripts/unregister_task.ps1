<#
.SYNOPSIS
    Remove a tarefa agendada "IndicesBCB_UpdateData" do Windows Task Scheduler.
#>

$ErrorActionPreference = "Stop"
$taskName = "IndicesBCB_UpdateData"

$task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if (-not $task) {
    Write-Output "Tarefa '$taskName' nao encontrada. Nada a remover."
    exit 0
}

Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
Write-Output "Tarefa '$taskName' removida."
