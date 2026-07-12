# Holds the system awake (display may still sleep) while sweeps are running;
# releases automatically when no sweep processes remain. Changes no settings.
Add-Type -Name PowerState -Namespace Sys -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
[Sys.PowerState]::SetThreadExecutionState([uint32]"0x80000003") | Out-Null  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
while ($true) {
    Start-Sleep -Seconds 300
    $n = 0
    try { $n = [int](wsl -d Ubuntu -e pgrep -cf "venvs/qbound/bin/python.*scripts/run_" 2>$null) } catch { $n = 0 }
    if ($n -eq 0) { break }
}
[Sys.PowerState]::SetThreadExecutionState([uint32]"0x80000000") | Out-Null  # release
