Builds the submission .docx from Methodology_UAE_PSHA_2026.html in the format
of the author's reference paper (styles, A4, margins, three-line tables):

    python prep_html.py ..\Methodology_UAE_PSHA_2026.html word_in.html
    powershell -File build_journal_docx.ps1 -template <reference paper .docx> -html word_in.html -docx <output .docx>

Requires Microsoft Word (COM automation).
