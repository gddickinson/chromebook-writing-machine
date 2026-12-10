# Writing machine: build PDFs; use XeLaTeX when the document loads fontspec or unicode-math.
$pdf_mode = 1;
$bibtex_use = 2;          # run biber/bibtex when needed, delete .bbl on clean
for my $a (@ARGV) {
  my $f = -f $a ? $a : (-f "$a.tex" ? "$a.tex" : next);
  open(my $h, '<', $f) or next; local $/; my $t = <$h>; close $h;
  $pdf_mode = 5 if $t =~ /\\usepackage(\[[^\]]*\])?\{(fontspec|unicode-math)\}/;
}
