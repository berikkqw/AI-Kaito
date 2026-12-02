$ErrorActionPreference = 'Stop'
$reportRoot = $PSScriptRoot
$inputPath = Join-Path $reportRoot 'DoAI_Практикалық_жұмыс_6_Есеп.docx'
$outputPath = Join-Path $reportRoot 'rendered\report.pdf'
$word = $null
$document = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $word.AutomationSecurity = 3
    $document = $word.Documents.Open($inputPath, $false, $true)
    $document.Repaginate()
    $pages = $document.ComputeStatistics(2)
    $document.ExportAsFixedFormat($outputPath, 17)
    Write-Output "Rendered pages: $pages"
    Write-Output $outputPath
} finally {
    if ($null -ne $document) { $document.Close(0); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($document) }
    if ($null -ne $word) { $word.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($word) }
}
