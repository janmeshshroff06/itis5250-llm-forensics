<#
.SYNOPSIS
  SHA-256 every evidence file for a trial and append it to logs\evidence_register.csv.
.DESCRIPTION
  Without -Verify: records the ORIGINAL evidence hashes.
  With -Verify:    hashes the WORKING COPY and compares each file with the original
                   hash already in the register (matched by trial ID and file name).
                   Exits with code 1 if any file is missing or does not match.
.EXAMPLE
  .\hash_evidence.ps1 -TrialId CG-C2-R1 -Path E:\LLMLab\evidence\CG-C2-R1 -Operator "Janmesh Shroff"
  .\hash_evidence.ps1 -TrialId CG-C2-R1 -Path E:\LLMLab\working\CG-C2-R1 -Operator "Harsh Bhatewara" -Verify
#>
param(
    [Parameter(Mandatory)][ValidatePattern('^(CG|OL)-C[0-3]-R[1-3]$|^PILOT')][string]$TrialId,
    [Parameter(Mandatory)][string]$Path,
    [Parameter(Mandatory)][string]$Operator,
    [switch]$Verify,
    [string]$Register = (Join-Path $PSScriptRoot '..\logs\evidence_register.csv')
)

if (-not (Test-Path $Path)) { Write-Error "Path not found: $Path"; exit 1 }

$files = Get-ChildItem -Path $Path -File -Recurse | Sort-Object FullName
if (-not $files) { Write-Error "No files in $Path"; exit 1 }

$existing = @()
if (Test-Path $Register) { $existing = Import-Csv $Register }

$role = if ($Verify) { 'working_copy' } else { 'original' }
$failed = 0
$rows = @(foreach ($f in $files) {
    Write-Host "Hashing $($f.Name) ($([math]::Round($f.Length / 1GB, 2)) GB)..."
    $h = (Get-FileHash -Algorithm SHA256 -LiteralPath $f.FullName).Hash.ToLower()
    $match = ''
    if ($Verify) {
        $orig = $existing | Where-Object { $_.trial_id -eq $TrialId -and $_.role -eq 'original' -and $_.file_name -eq $f.Name } | Select-Object -Last 1
        if (-not $orig) { $match = 'NO_ORIGINAL_RECORD'; $failed++ }
        elseif ($orig.sha256 -eq $h) { $match = 'MATCH' }
        else { $match = 'MISMATCH'; $failed++ }
        Write-Host "  $match"
    }
    [pscustomobject]@{
        trial_id      = $TrialId
        role          = $role
        file_name     = $f.Name
        full_path     = $f.FullName
        size_bytes    = $f.Length
        sha256        = $h
        hashed_at     = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
        operator      = $Operator
        verify_result = $match
    }
})

$rows | Export-Csv -Path $Register -Append -NoTypeInformation -Encoding utf8
$rows | Format-Table file_name, size_bytes, sha256, verify_result -AutoSize
Write-Host "Recorded $($rows.Count) file(s) in $Register"

if ($Verify -and $failed -gt 0) {
    Write-Error "$failed file(s) did not verify. Do NOT analyze this copy; make a new one and record it in logs\deviations.md."
    exit 1
}
