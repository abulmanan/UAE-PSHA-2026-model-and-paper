param([string]$template, [string]$html, [string]$docx)
# Builds the submission .docx in the format of the author's reference paper:
# new document from the reference docx (styles, A4, margins, page-number
# footer), its body replaced by the paper, reference styles applied.
$ErrorActionPreference = 'Stop'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Add($template)
    $doc.Content.Delete() | Out-Null
    $doc.Content.InsertFile($html)

    # pictures: embed
    foreach ($s in $doc.InlineShapes) {
        if ($s.LinkFormat -ne $null) {
            $s.LinkFormat.SavePictureWithDocument = $true
            $s.LinkFormat.BreakLink()
        }
    }
    $ps = $doc.Sections(1).PageSetup
    $textW = $ps.PageWidth - $ps.LeftMargin - $ps.RightMargin

    $state = 'front'      # front | body | refs | appendix
    $n = $doc.Paragraphs.Count
    $i = 0
    foreach ($p in $doc.Paragraphs) {
        $i++
        $r = $p.Range
        $t = $r.Text.Trim()
        $inTable = $r.Information(12)          # wdWithInTable
        $lvl = $p.OutlineLevel                 # 1..3 for headings, 10 body
        if ($lvl -le 3) {
            $p.Style = "Heading $lvl"
            $p.Range.ParagraphFormat.Reset()
            if ($t -eq 'References') { $state = 'refs' }
            elseif ($t -like 'Appendix*') { $state = 'appendix' }
            elseif ($t -eq 'Abstract') { $state = 'abstract' }
            elseif ($state -eq 'abstract' -and $t -like '1.*') { $state = 'body' }
            continue
        }
        if ($inTable) { $p.Style = 'Table Text'; continue }
        if ($r.InlineShapes.Count -gt 0) {
            $p.Style = 'Figure Panel'
            foreach ($s in $r.InlineShapes) {
                $k = $textW / $s.Width; $s.Width = $textW; $s.Height = $s.Height * $k
            }
            continue
        }
        if ($t -match '^Fig\. \d+\.') { $p.Style = 'Figure Caption'; continue }
        if ($t -match '^Table (\d+|A\d+)\.') { $p.Style = 'Table Caption'; continue }
        if ($state -eq 'refs') { $p.Style = 'JenniRefBody'; continue }
        if ($state -eq 'front') {
            if ($i -eq 1) { $p.Style = 'Title'; continue }
            $p.Style = 'Normal'
            $p.Alignment = 1
            $p.SpaceBefore = 0; $p.SpaceAfter = 0
            if ($t -like 'Abdul Manan*') { $p.SpaceBefore = 6 }
            elseif ($t -like '1*Structural*' -or $t -like 'Email*') { $r.Font.Size = 10; $r.Font.Italic = $true; $r.Characters(1).Font.Italic = ($t -like 'Email*') }
            elseif ($t -like '*Corresponding author*') { $r.Font.Size = 10; $p.SpaceAfter = 12 }
            continue
        }
        if ($p.Range.ListFormat.ListType -ne 0) {
            $lt = $p.Range.ListFormat.ListType
            $p.Style = 'List Paragraph1'
            if ($p.Range.ListFormat.ListType -eq 0) {
                if ($lt -eq 3 -or $lt -eq 4) { $p.Range.ListFormat.ApplyNumberDefault() } else { $p.Range.ListFormat.ApplyBulletDefault() }
            }
            continue
        }
        $center = ($p.Alignment -eq 1)
        $p.Style = 'Normal'
        if ($center) { $p.Alignment = 1 }       # equations
        if ($state -eq 'abstract') {
            $p.SpaceBefore = 0
            if ($t -like 'Keywords*') { $p.SpaceAfter = 12 }
        }
    }

    # three-line tables, as in the reference paper
    foreach ($tb in $doc.Tables) {
        $tb.PreferredWidthType = 2; $tb.PreferredWidth = 100     # percent
        $tb.Rows.Alignment = 1
        $tb.Borders.Enable = $false
        $tb.Borders.Item(-1).LineStyle = 1; $tb.Borders.Item(-1).LineWidth = 12   # top 1.5 pt
        $tb.Borders.Item(-3).LineStyle = 1; $tb.Borders.Item(-3).LineWidth = 12   # bottom 1.5 pt
        $hdr = $tb.Rows.Item(1)
        $hdr.HeadingFormat = $true
        $hdr.Range.Font.Bold = $true
        $hdr.Borders.Item(-3).LineStyle = 1; $hdr.Borders.Item(-3).LineWidth = 6  # 0.75 pt
        $tb.Shading.BackgroundPatternColor = -16777216                          # automatic
        $tb.TopPadding = 1.4; $tb.BottomPadding = 1.4; $tb.LeftPadding = 4.25; $tb.RightPadding = 4.25
        $tb.AutoFitBehavior(2)                                                   # fit window
    }
    $doc.SaveAs2([ref]$docx, [ref]16)
    'pages: ' + $doc.ComputeStatistics(2)
    'figures: ' + $doc.InlineShapes.Count + ', tables: ' + $doc.Tables.Count
    $doc.Close([ref]0)
} finally {
    $word.Quit()
}
