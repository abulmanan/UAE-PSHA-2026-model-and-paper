param([string]$template, [string]$html, [string]$docx, [switch]$double)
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
            $s.AlternativeText = [System.IO.Path]::GetFileNameWithoutExtension($s.LinkFormat.SourceFullName)
            $s.LinkFormat.SavePictureWithDocument = $true
            $s.LinkFormat.BreakLink()
        }
    }
    # figures drawn for 1.5 columns are set narrower than the text
    $narrow = 'Fig7_makran_MFD'
    $maxH = 0.86 * ($doc.Sections(1).PageSetup.PageHeight - $doc.Sections(1).PageSetup.TopMargin - $doc.Sections(1).PageSetup.BottomMargin)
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
            elseif ($state -eq 'abstract' -and ($t -like '1.*' -or $t -eq 'Introduction')) { $state = 'body' }
            elseif ($state -eq 'front') { $state = 'body' }      # Acknowledgments on the title page, Online Resource
            continue
        }
        if ($inTable) { $p.Style = 'Table Text'; continue }
        if ($r.InlineShapes.Count -gt 0) {
            $p.Style = 'Figure Panel'
            $p.KeepWithNext = $true                      # figure stays with its caption
            foreach ($s in $r.InlineShapes) {
                # the aspect ratio is locked: setting the width scales the height
                $s.LockAspectRatio = -1
                $w = $textW
                if ($s.AlternativeText -match $narrow) { $w = 0.74 * $textW }
                $s.Width = $w
                if ($s.Height -gt $maxH) { $s.Height = $maxH }
            }
            continue
        }
        # captions: 'Fig. 1 text' / 'Table 1 text' with the label in bold (Springer style)
        if ($t -match '^Fig\. \d+ ' -and $r.Words.Item(1).Font.Bold -eq -1) { $p.Style = 'Figure Caption'; continue }
        if ($t -match '^Table (S?\d+) ' -and $r.Words.Item(1).Font.Bold -eq -1) { $p.Style = 'Table Caption'; $p.KeepWithNext = $true; continue }
        # display equations: linear text built up into a Word equation object
        if ($t -like 'EQMATH::*') {
            $parts = $t.Substring(8) -split '::EQNUM::'
            $p.Style = 'Normal'; $p.Alignment = 1
            $e = $p.Range; $e.MoveEnd(1, -1) | Out-Null
            $e.Text = $parts[0]
            $e = $p.Range; $e.MoveEnd(1, -1) | Out-Null
            $doc.OMaths.Add($e) | Out-Null
            $p.Range.OMaths.Item(1).BuildUp()
            if ($parts.Count -gt 1) { $e = $p.Range; $e.MoveEnd(1, -1) | Out-Null; $e.InsertAfter('     ' + $parts[1]) }
            continue
        }
        if ($state -eq 'refs') { $p.Style = 'JenniRefBody'; continue }
        if ($state -eq 'front') {
            if ($i -eq 1) { $p.Style = 'Title'; continue }
            $p.Style = 'Normal'
            $p.Alignment = 1
            $p.SpaceBefore = 0; $p.SpaceAfter = 0
            if ($t -like 'Abdul Manan*') { $p.SpaceBefore = 6 }
            elseif ($t -like '1*Structural*' -or $t -like 'Email*') { $r.Font.Size = 10; $r.Font.Italic = $true; $r.Characters(1).Font.Italic = ($t -like 'Email*') }
            elseif ($t -like '*Corresponding author*') { $r.Font.Size = 10 }
            elseif ($t -like 'ORCID*') { $r.Font.Size = 10; $p.SpaceAfter = 12 }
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
        $tb.TopPadding = 1.5; $tb.BottomPadding = 1.5; $tb.LeftPadding = 3.5; $tb.RightPadding = 3.5
        # compact rows: no paragraph spacing inside cells, single line spacing
        $pf = $tb.Range.ParagraphFormat
        $pf.SpaceBefore = 0; $pf.SpaceAfter = 0; $pf.LineSpacingRule = 0
        $pf.LeftIndent = 0; $pf.RightIndent = 0; $pf.FirstLineIndent = 0
        $pf.Alignment = 1                                                        # centred
        $nc = $tb.Columns.Count
        $tb.Range.Font.Size = $(if ($nc -ge 10) { 8 } else { 9 })
        $tb.Range.Cells.VerticalAlignment = 1                                    # middle
        # first column (row labels) left-aligned
        # short entries (numbers, ranges, names) are never broken over two lines
        foreach ($c in $tb.Range.Cells) {
            if ($c.ColumnIndex -eq 1) { $c.Range.ParagraphFormat.Alignment = 0 }
            if ($c.RowIndex -gt 1 -and $c.Range.Text.Length -le 16) { $c.WordWrap = $false }
        }
        $tb.Rows.AllowBreakAcrossPages = 0
        # a table of up to 4 rows stays on one page; a longer one may continue on the
        # next page (the header row repeats) but never leaves fewer than 3 rows behind
        $nr = $tb.Rows.Count
        if ($nr -le 4) {
            $tb.Range.ParagraphFormat.KeepWithNext = -1
            $tb.Rows.Item($nr).Range.ParagraphFormat.KeepWithNext = 0
        } else {
            foreach ($k in 1, 2, 3, ($nr - 2), ($nr - 1)) { $tb.Rows.Item($k).Range.ParagraphFormat.KeepWithNext = -1 }
        }
        # column widths from the content, then stretched to the text width
        $tb.AllowAutoFit = $true
        $tb.AutoFitBehavior(1)
        $tb.AutoFitBehavior(2)
    }
    if ($double) {
        # journal requirement: double-spaced text in a single column (tables stay single-spaced)
        foreach ($sn in 'Normal', 'List Paragraph1', 'JenniRefBody', 'Figure Caption', 'Table Caption', 'Title') {
            try { $doc.Styles.Item($sn).ParagraphFormat.LineSpacingRule = 2 } catch {}
        }
    }
    # white space at the foot of a page: a figure that does not fit on the rest of a page
    # moves to the next one. The paragraphs that follow the figure are then moved in
    # front of it, one by one, until the page is filled (the figure still comes after
    # its first citation). Tables, captions, lists and references are never moved.
    $ps2 = $doc.Sections(1).PageSetup
    $foot = $ps2.PageHeight - $ps2.BottomMargin
    $moved = 0; $shrunk = 0
    # gap (pt) left at the foot of the page before figure k; 0 when the figure follows on the same page
    function GapBefore($doc, $k, $foot) {
        $fp = $doc.InlineShapes.Item($k).Range.Paragraphs.Item(1)
        $prev = $fp.Previous()
        if ($prev -eq $null) { return 0 }
        $pe = $prev.Range; $pe.Collapse(0); $pe.Move(1, -1) | Out-Null
        if ($pe.Information(3) -eq $fp.Range.Information(3)) { return 0 }
        return ($foot - $pe.Information(6))
    }
    function Movable($q) {
        if ($q -eq $null) { return $false }
        $r = $q.Range
        if ($r.Information(12) -or $r.InlineShapes.Count -gt 0) { return $false }
        $sn = [string]$q.Style.NameLocal
        if ($sn -like '*Caption*' -or $sn -eq 'JenniRefBody') { return $false }
        $tx = $r.Text.Trim()
        return -not ($tx -eq 'References' -or $tx -eq 'Statements and Declarations')
    }
    for ($k = 1; $k -le $doc.InlineShapes.Count; $k++) {
        $blocked = $false
        for ($it = 0; $it -lt 10; $it++) {
            if ((GapBefore $doc $k $foot) -lt 110) { break }                  # gap below 4 cm
            $fp = $doc.InlineShapes.Item($k).Range.Paragraphs.Item(1)
            $cap = $fp.Next(); if ($cap -eq $null) { break }
            $cand = $cap.Next()
            if ($cand -eq $null) { break }
            $cr = $cand.Range
            $isTab = $false
            if ([string]$cand.Style.NameLocal -eq 'Table Caption') {
                # a table moves as one unit with its caption
                $n2 = $cand.Next()
                if ($n2 -ne $null -and $n2.Range.Information(12)) {
                    $cr.SetRange($cr.Start, $n2.Range.Tables.Item(1).Range.End); $isTab = $true
                }
            }
            if (-not $isTab -and -not (Movable $cand)) { $blocked = $true; break }
            if (-not $isTab -and $cand.OutlineLevel -le 3) {
                # a heading moves only together with the paragraph that follows it
                $n2 = $cand.Next()
                if (-not (Movable $n2) -or $n2.OutlineLevel -le 3) { $blocked = $true; break }
                $cr.SetRange($cr.Start, $n2.Range.End)
            }
            $len = $cr.End - $cr.Start
            $ins = $fp.Range; $ins.Collapse(1)
            $ins.FormattedText = $cr.FormattedText
            $o = $doc.InlineShapes.Item($k).Range.Paragraphs.Item(1).Next().Next().Range
            $doc.Range($o.Start, $o.Start + $len).Delete() | Out-Null
            $moved++
        }
        if ($blocked) {
            # nothing can be moved: a slightly smaller figure may still fit on the page before
            $sh = $doc.InlineShapes.Item($k); $w0 = [single]$sh.Width; $ok = $false
            foreach ($f in 0.92, 0.85, 0.78) {
                $sh.Width = [single]($w0 * $f)
                if ((GapBefore $doc $k $foot) -eq 0) { $ok = $true; $shrunk++; break }
            }
            if (-not $ok) { $sh.Width = [single]$w0 }
        }
    }
    'figures reduced to fit the page: ' + $shrunk
    'paragraphs moved in front of figures: ' + $moved
    $doc.SaveAs2([ref]$docx, [ref]16)
    'pages: ' + $doc.ComputeStatistics(2)
    'figures: ' + $doc.InlineShapes.Count + ', tables: ' + $doc.Tables.Count
    $doc.Close([ref]0)
} finally {
    $word.Quit()
}
