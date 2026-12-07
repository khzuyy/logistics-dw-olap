param(
    [string]$Query = "",
    [string]$File = "",
    [string]$Server = "localhost",
    [string]$Database = "Logistics_SSAS_DW"
)

$ErrorActionPreference = "Stop"

if ($File -ne "") {
    if (-not (Test-Path $File)) { throw "Khong tim thay file: $File" }
    $Query = Get-Content -Path $File -Raw -Encoding UTF8
}

if ([string]::IsNullOrWhiteSpace($Query)) {
    Write-Host "Nhap/dan cau truy van MDX ben duoi, sau do nhan Enter 2 lan de chay:" -ForegroundColor Cyan
    $lines = @()
    while ($true) {
        $line = Read-Host
        if ($line -eq "") { break }
        $lines += $line
    }
    $Query = ($lines -join "`n").Trim()
}

if ([string]::IsNullOrWhiteSpace($Query)) {
    Write-Host "Chua co cau truy van MDX." -ForegroundColor Yellow
    exit 1
}

$conn = New-Object -ComObject ADODB.Connection
$conn.Open("Provider=MSOLAP;Data Source=$Server;Initial Catalog=$Database;")
try {
    $rs = $conn.Execute($Query)
    $rows = @()
    while (-not $rs.EOF) {
        $obj = [ordered]@{}
        for ($i = 0; $i -lt $rs.Fields.Count; $i++) {
            $name = $rs.Fields.Item($i).Name
            # Clean MDX bracketed header names for readable table output
            $cleanName = $name -replace '\[Measures\]\.\[([^\]]+)\]', '$1' `
                               -replace '\[[^\]]+\]\.\[[^\]]+\]\.\[([^\]]+)\]\.\[MEMBER_CAPTION\]', '$1'
            $val = $rs.Fields.Item($i).Value
            if ($val -is [double] -or $val -is [decimal]) {
                $val = "{0:N2}" -f $val
            }
            $obj[$cleanName] = $val
        }
        $rows += [PSCustomObject]$obj
        $rs.MoveNext()
    }
    $rs.Close()
    if ($rows.Count -eq 0) {
        Write-Host "(Khong co dong ket qua nao)" -ForegroundColor Yellow
    } else {
        $rows | Format-Table -AutoSize
    }
} finally {
    if ($conn.State -eq 1) { $conn.Close() }
}
