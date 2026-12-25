#!/usr/bin/env pwsh
# Runs the tests from PowerShell. The steps live in test_suite.bat.
$env:NO_PAUSE = "1"
try { & "$PSScriptRoot\test_suite.bat" @args }
finally { Remove-Item Env:NO_PAUSE }
exit $LASTEXITCODE
