# Lesson 31: six questions to the laptop in front of you. It only reads. It changes nothing, saves nothing and sends nothing.
#   powershell -ExecutionPolicy Bypass -File this_laptop.ps1
# No admin rights needed. Where Windows does not answer, it says "can't tell", never "no".
# The answers describe a real computer: keep them on your screen. An employer's laptop is not material for a post or a repository.

function Ask($question, $how) {
    try { $answer = & $how } catch { $answer = $null }
    if ($null -eq $answer -or "$answer" -eq '') { $answer = "can't tell from here" }
    '{0,-52} {1}' -f $question, $answer
}

Ask '1. Is the disk C: encrypted and protected?' {
    # The value that Windows Explorer uses for its lock symbol. Microsoft does not document it, so check it in Settings too.
    $v = (New-Object -ComObject Shell.Application).NameSpace('C:\').Self.ExtendedProperty('System.Volume.BitLockerProtection')
    @{1 = 'yes'; 2 = 'NO'; 3 = 'not yet, it is working on it'; 4 = 'NO, it is being removed'; 5 = 'encrypted, but SUSPENDED'}[[int]$v]
}
Ask '2. Does my account belong to the administrators?' {
    # The full path: another program with the name whoami may come first. And no list of groups is no answer, not a "no".
    $groups = @(& "$env:SystemRoot\System32\whoami.exe" /groups)
    if (-not ($groups -match 'S-1-')) { return }
    if ($groups -match 'S-1-5-32-544') { 'yes: a bad program could get these rights too' } else { 'no, good' }
}
Ask '3. Does App Control decide which programs start?' {
    $s = (Get-CimInstance -Namespace root\Microsoft\Windows\DeviceGuard -ClassName Win32_DeviceGuard -ErrorAction Stop).UsermodeCodeIntegrityPolicyEnforcementStatus
    if ($null -eq $s) { return }    # PowerShell makes a 0 out of nothing, and 0 means "no"
    @{0 = 'no'; 1 = 'it only watches'; 2 = 'yes'}[[int]$s]
}
Ask '4. Does AppLocker have a list for programs?' {
    $x = [xml](Get-AppLockerPolicy -Effective -Xml -ErrorAction Stop)
    if (-not $x.AppLockerPolicy) { return }
    $c = $x.AppLockerPolicy.RuleCollection | Where-Object { $_.Type -eq 'Exe' -and @($_.ChildNodes).Count -gt 0 }
    if (-not $c) { 'no' } elseif ($c.EnforcementMode -eq 'AuditOnly') { 'it only watches' } else { 'yes, there is one' }
}
Ask '5. What can it do when the lid closes?' {
    $t = (@(& "$env:SystemRoot\System32\powercfg.exe" /a) -join ' ') -split 'not available' | Select-Object -First 1
    $can = @(); if ($t -match 'S3|S0') { $can += 'sleep (the key stays in memory)' }; if ($t -match 'Hibernate') { $can += 'hibernate (the key is gone)' }
    $can -join ', '
}
Ask '6. How many days since the last Windows update?' {
    $d = (Get-HotFix -ErrorAction Stop | Where-Object InstalledOn | Sort-Object InstalledOn | Select-Object -Last 1).InstalledOn
    if ($d) { [int]((Get-Date) - $d).TotalDays }
}
''
'Now ask the person who runs your laptops: who has the recovery key of this one, and when did it report last?'
