<#
.SYNOPSIS
  Applies config/voice-routing.json to a Microsoft Teams tenant (Direct Routing).

.DESCRIPTION
  Idempotent: each object is created if missing and updated if it exists.
  Supports -WhatIf, so you can see the plan before changing anything.

  STATUS: written against the MicrosoftTeams module cmdlets; not yet run against a real
  tenant. Always start with -WhatIf in a test tenant.

.EXAMPLE
  Connect-MicrosoftTeams
  ./Set-TeamsVoiceRouting.ps1 -WhatIf
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [string]$Path = (Join-Path $PSScriptRoot 'config/voice-routing.json')
)

$ErrorActionPreference = 'Stop'

& (Join-Path $PSScriptRoot 'Test-VoiceConfig.ps1') -Path $Path
if ($LASTEXITCODE -ne 0) { throw 'Config validation failed; nothing was changed.' }

$cfg = Get-Content -Raw -Path $Path | ConvertFrom-Json

# 1. PSTN gateways (SBCs)
foreach ($sbc in $cfg.sbcs) {
    $existing = Get-CsOnlinePSTNGateway -Identity $sbc.fqdn -ErrorAction SilentlyContinue
    $settings = @{
        SipSignalingPort      = $sbc.signalingPort
        MaxConcurrentSessions = $sbc.maxConcurrentSessions
        Enabled               = [bool]$sbc.enabled
    }
    $action = if ($existing) { 'Update PSTN gateway' } else { 'Create PSTN gateway' }
    if ($PSCmdlet.ShouldProcess($sbc.fqdn, $action)) {
        if ($existing) { Set-CsOnlinePSTNGateway -Identity $sbc.fqdn @settings | Out-Null }
        else { New-CsOnlinePSTNGateway -Fqdn $sbc.fqdn @settings | Out-Null }
    }
}

# 2. PSTN usages
if ($PSCmdlet.ShouldProcess('Online PSTN usages', 'Add missing usages')) {
    $current = (Get-CsOnlinePstnUsage).Usage
    foreach ($u in $cfg.pstnUsages) {
        if ($current -notcontains $u) { Set-CsOnlinePstnUsage -Identity Global -Usage @{ Add = $u } | Out-Null }
    }
}

# 3. Voice routes
foreach ($route in $cfg.voiceRoutes) {
    $existing = Get-CsOnlineVoiceRoute -Identity $route.name -ErrorAction SilentlyContinue
    $settings = @{
        NumberPattern         = $route.numberPattern
        Priority              = $route.priority
        OnlinePstnGatewayList = @($route.sbcs)
        OnlinePstnUsages      = @($route.pstnUsage)
    }
    $action = if ($existing) { 'Update voice route' } else { 'Create voice route' }
    if ($PSCmdlet.ShouldProcess($route.name, $action)) {
        if ($existing) { Set-CsOnlineVoiceRoute -Identity $route.name @settings | Out-Null }
        else { New-CsOnlineVoiceRoute -Identity $route.name @settings | Out-Null }
    }
}

# 4. Voice routing policies
foreach ($pol in $cfg.voiceRoutingPolicies) {
    $existing = Get-CsOnlineVoiceRoutingPolicy -Identity $pol.identity -ErrorAction SilentlyContinue
    $action = if ($existing) { 'Update voice routing policy' } else { 'Create voice routing policy' }
    if ($PSCmdlet.ShouldProcess($pol.identity, $action)) {
        if ($existing) { Set-CsOnlineVoiceRoutingPolicy -Identity $pol.identity -OnlinePstnUsages @($pol.pstnUsages) | Out-Null }
        else { New-CsOnlineVoiceRoutingPolicy -Identity $pol.identity -OnlinePstnUsages @($pol.pstnUsages) | Out-Null }
    }
}

Write-Host 'Done. Call queues are defined in the config but applied separately (they need a resource account and licence).'
