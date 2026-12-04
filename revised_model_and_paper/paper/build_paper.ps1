# Builds the files of the revised paper (run from this folder, PowerShell):
#   figures\Fig*.png / .tif      python figures\make_*.py
#   build\Manuscript_revised.docx  python build_manuscript.py
#   build\ESM_1.html             python make_esm.py
# and converts with Microsoft Word:
#   Manuscript_revised.docx -> Manuscript_revised.pdf
#   ESM_1.html -> ESM_1.docx -> ESM_1.pdf
param([switch]$SkipFigures)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$py = Join-Path $env:LOCALAPPDATA 'Programs\OpenQuake Engine\python3\python.exe'
$env:PYTHONIOENCODING = 'utf8'
Set-Location -LiteralPath $here
if (-not $SkipFigures) {
    Push-Location figures
    & $py make_map_figures.py;    if ($LASTEXITCODE) { throw 'make_map_figures.py failed' }
    & $py make_block_diagram.py;  if ($LASTEXITCODE) { throw 'make_block_diagram.py failed' }
    & $py make_result_figures.py; if ($LASTEXITCODE) { throw 'make_result_figures.py failed' }
    Pop-Location
}
& $py build_manuscript.py; if ($LASTEXITCODE) { throw 'build_manuscript.py failed' }
& $py make_esm.py;         if ($LASTEXITCODE) { throw 'make_esm.py failed' }

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open((Join-Path $here 'build\Manuscript_revised.docx'), $false, $true)
    $doc.SaveAs2((Join-Path $here 'build\Manuscript_revised.pdf'), 17)
    'Manuscript: ' + $doc.ComputeStatistics(2) + ' pages'
    $doc.Close($false)

    $doc = $word.Documents.Open((Join-Path $here 'build\ESM_1.html'), $false, $true)
    $doc.PageSetup.TopMargin = 56.7; $doc.PageSetup.BottomMargin = 56.7
    $doc.PageSetup.LeftMargin = 56.7; $doc.PageSetup.RightMargin = 56.7
    foreach ($t in $doc.Tables) { $t.AutoFitBehavior(2) }      # fit to the window
    $doc.SaveAs2((Join-Path $here 'build\ESM_1.docx'), 16)
    $doc.SaveAs2((Join-Path $here 'build\ESM_1.pdf'), 17)
    'Online Resource 1: ' + $doc.ComputeStatistics(2) + ' pages'
    $doc.Close($false)
} finally {
    $word.Quit()
}
