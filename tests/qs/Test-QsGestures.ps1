# Copyright 2026 The KleeUI Project
# SPDX-License-Identifier: Apache-2.0
# Run on an unlocked, idle 1080x2400 cupid in portrait, with the launcher visible.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Serial,
    [string]$Adb = 'adb',
    [ValidateRange(1, 20)][int]$Repeat = 4
)
$ErrorActionPreference = 'Stop'

function Invoke-QsCommand([string]$Command) {
    $output = & $Adb -s $Serial shell $Command
    if ($LASTEXITCODE -ne 0) { throw "ADB failed for $Command" }
    $output
}

function Get-QsTrackingState {
    $state = @{}
    $lines = Invoke-QsCommand 'dumpsys activity service com.android.systemui/.SystemUIService QuickSettingsControllerImpl'
    foreach ($line in $lines) {
        if ($line -match '^\s*(mTracking|mConflictingExpansionGesture|mTrackingPointer|mExpansionHeight|mMaxExpansionHeight|mStatusBarMinHeight)=(\S+)\s*$') {
            $state[$Matches[1]] = $Matches[2]
        }
    }
    if ($state.Count -ne 6) { throw 'Missing QuickSettingsControllerImpl diagnostics' }
    return $state
}

if ((Invoke-QsCommand 'getprop ro.product.device') -ne 'cupid' -or
    (Invoke-QsCommand 'wm size' | Select-Object -Last 1) -notmatch '1080x2400$' -or
    (Invoke-QsCommand 'settings get secure long_press_timeout') -notin @('400','null') -or
    (Invoke-QsCommand 'dumpsys window policy | grep "showing=" | head -1') -notmatch 'showing=false' -or
    (Invoke-QsCommand 'dumpsys activity activities | grep topResumedActivity= | head -1') -notmatch 'com.android.launcher3/') {
    throw 'Requires unlocked cupid on Launcher3, 1080x2400 and the default long-press timeout'
}
$initial = Get-QsTrackingState
if ([int]$initial.mStatusBarMinHeight -le 95 -or [int]$initial.mMaxExpansionHeight -ne 2400) {
    throw 'Unexpected shade dimensions for these test coordinates'
}
$cases = @(
    @{ Name = 'quick drag'; Input = 'input swipe 542 95 542 1397 330' }
    @{ Name = 'drag from below status bar'; Input = 'input swipe 542 220 542 1597 600' }
)
for ($i = 1; $i -le $Repeat; ++$i) {
    $cases += @{ Name = "slow drag $i"; Input = 'input swipe 542 95 542 1897 430' }
}
$cases += @(
    @{ Name = 'stationary long press'; Input = 'input swipe 542 95 542 95 650' }
    @{ Name = 'drag after long press'; Input = 'input swipe 542 95 542 1397 330' }
)
$failures = 0
try {
    foreach ($case in $cases) {
        Invoke-QsCommand 'cmd statusbar collapse; sleep 0.7; cmd statusbar expand-notifications; sleep 0.9'
        Invoke-QsCommand $case.Input
        Start-Sleep -Milliseconds 1200
        $state = Get-QsTrackingState
        $ok = [double]$state.mExpansionHeight -eq 2400 -and
            $state.mTracking -eq 'false' -and $state.mConflictingExpansionGesture -eq 'false' -and
            $state.mTrackingPointer -eq '-1'
        if (-not $ok) { ++$failures }
        [pscustomobject]@{
            Gesture = $case.Name
            Height = $state.mExpansionHeight
            Tracking = $state.mTracking
            Conflicting = $state.mConflictingExpansionGesture
            Pointer = $state.mTrackingPointer
            Passed = $ok
        }
    }
} finally {
    Invoke-QsCommand 'cmd statusbar collapse'
}
if ($failures) { throw "$failures QS gesture checks failed" }
