$procs = Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%slate_discord_bot%'"
foreach ($p in $procs) {
    try {
        Stop-Process -Id $p.ProcessId -Force -ErrorAction Stop
        Write-Output "Killed PID: $($p.ProcessId)"
    } catch {
        Write-Output "PID $($p.ProcessId) already gone"
    }
}
Write-Output "All bot processes stopped"
