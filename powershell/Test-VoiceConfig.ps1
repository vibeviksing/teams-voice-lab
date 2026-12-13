<#
.SYNOPSIS
  Validates config/voice-routing.json without touching Teams. Safe to run in CI.

.DESCRIPTION
  Checks structure, duplicate names, that every voice route points at a declared SBC and
  PSTN usage, and that number patterns are valid regular expressions.
  Exits with code 1 and prints each problem if anything is wrong.
#>
[CmdletBinding()]
param(
    [string]$Path = (Join-Path $PSScriptRoot 'config/voice-routing.json')
)

$ErrorActionPreference = 'Stop'
$errors = New-Object System.Collections.Generic.List[string]

try {
    $cfg = Get-Content -Raw -Path $Path | ConvertFrom-Json
}
catch {
    Write-Error "Cannot read or parse ${Path}: $_"
    exit 1
}

foreach ($section in 'sbcs', 'pstnUsages', 'voiceRoutes', 'voiceRoutingPolicies') {
    if (-not $cfg.PSObject.Properties.Name.Contains($section)) { $errors.Add("Missing section: $section") }
}

if ($errors.Count -eq 0) {
    $fqdns = @($cfg.sbcs | ForEach-Object { $_.fqdn })
    if ($fqdns.Count -ne ($fqdns | Select-Object -Unique).Count) { $errors.Add('Duplicate SBC FQDN') }
    foreach ($sbc in $cfg.sbcs) {
        if ($sbc.fqdn -notmatch '^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$') { $errors.Add("Invalid FQDN: $($sbc.fqdn)") }
        if ($sbc.signalingPort -lt 1 -or $sbc.signalingPort -gt 65535) { $errors.Add("Invalid port on $($sbc.fqdn)") }
    }

    $priorities = @($cfg.voiceRoutes | ForEach-Object { $_.priority })
    if ($priorities.Count -ne ($priorities | Select-Object -Unique).Count) { $errors.Add('Duplicate voice route priority') }

    foreach ($route in $cfg.voiceRoutes) {
        foreach ($s in $route.sbcs) {
            if ($fqdns -notcontains $s) { $errors.Add("Route $($route.name) references unknown SBC $s") }
        }
        if ($cfg.pstnUsages -notcontains $route.pstnUsage) { $errors.Add("Route $($route.name) uses undeclared PSTN usage $($route.pstnUsage)") }
        try { [void][regex]::new($route.numberPattern) }
        catch { $errors.Add("Route $($route.name) has an invalid number pattern") }
    }

    foreach ($pol in $cfg.voiceRoutingPolicies) {
        foreach ($u in $pol.pstnUsages) {
            if ($cfg.pstnUsages -notcontains $u) { $errors.Add("Policy $($pol.identity) uses undeclared PSTN usage $u") }
        }
    }
}

if ($errors.Count -gt 0) {
    $errors | ForEach-Object { Write-Host "ERROR: $_" -ForegroundColor Red }
    exit 1
}
Write-Host "Config OK: $($cfg.sbcs.Count) SBC(s), $($cfg.voiceRoutes.Count) route(s), $($cfg.voiceRoutingPolicies.Count) policy/policies."
