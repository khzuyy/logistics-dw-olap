$ErrorActionPreference = "Stop"

# Load SQL Server 2025 AMO assemblies (supports StandardDeveloper64)
Add-Type -Path "C:\Program Files\Microsoft SQL Server\170\DTS\Binn\Microsoft.AnalysisServices.Core.dll"
Add-Type -Path "C:\Program Files\Microsoft SQL Server\170\DTS\Binn\Microsoft.AnalysisServices.dll"

$asdbPath = Join-Path $PSScriptRoot "Logistics_SSAS_DW\bin\Logistics_SSAS_DW.asdatabase"
if (-not (Test-Path $asdbPath)) {
    throw "Khong tim thay file .asdatabase tai: $asdbPath. Hay Build project trong Visual Studio truoc."
}

$db = New-Object Microsoft.AnalysisServices.Database
$xr = New-Object System.Xml.XmlTextReader($asdbPath)
try {
    [Microsoft.AnalysisServices.Utils]::Deserialize($xr, $db) | Out-Null
} finally {
    $xr.Close()
}

$srv = New-Object Microsoft.AnalysisServices.Server
$srv.Connect("localhost")
try {
    $existing = $srv.Databases.FindByName($db.Name)
    if ($existing -ne $null) {
        $existing.Drop()
        Write-Host "Dropped existing database: $($db.Name)"
    }

    $srv.Databases.Add($db)
    $db.Update([Microsoft.AnalysisServices.UpdateOptions]::ExpandFull)
    Write-Host "Deployed database: $($db.Name)"

    $db.Process([Microsoft.AnalysisServices.ProcessType]::ProcessFull)
    Write-Host "ProcessFull completed successfully! State = $($db.State)"
} finally {
    $srv.Disconnect()
}
