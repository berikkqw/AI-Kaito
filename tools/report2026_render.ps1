$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$out = Join-Path $root '.test-data\report2026\render'
New-Item -ItemType Directory -Path $out -Force | Out-Null
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
 foreach ($file in (Get-ChildItem -LiteralPath (Join-Path $root 'reports\2026-11-24') -Filter '*.docx')) {
  $doc = $word.Documents.Open($file.FullName,$false,$false)
  try {
   $doc.Fields.Update() | Out-Null
   foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
   $doc.Content.Font.Name = 'Times New Roman'
   $doc.Content.Font.Size = 14
   $doc.Content.ParagraphFormat.LineSpacingRule = 1
   $doc.Repaginate()
   foreach ($toc in $doc.TablesOfContents) { $toc.UpdatePageNumbers() }
   $doc.Save()
   $doc.ExportAsFixedFormat((Join-Path $out ($file.BaseName + '.pdf')),17)
   Write-Output ($file.Name + ': ' + $doc.ComputeStatistics(2) + ' pages')
  } finally { $doc.Close(0) }
 }
} finally { $word.Quit() }
