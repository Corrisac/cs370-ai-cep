# Fills in the contents page of the report and saves a PDF next to it (needs Microsoft Word).
$f = Join-Path $PSScriptRoot 'CS370_CEP_Report_v3.docx'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
try {
  $d = $word.Documents.Open($f, $false, $false)
  $d.TablesOfContents.Item(1).Update()
  $d.Save()
  $d.ExportAsFixedFormat($f.Replace('.docx', '.pdf'), 17)
  "pages: $($d.ComputeStatistics(2)), words: $($d.ComputeStatistics(0))"
  $d.Close($false)
} finally { $word.Quit() }
