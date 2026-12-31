# Camera-Ready Notes — ACCEPTED (4/5, Code A)

The paper is **accepted** (upgraded WR → WA → **A**). The reviewer's remaining items
are "minor camera-ready typesetting polish" and non-blocking. We verified each against
the *compiled* PDF (rasterized at 160 dpi and extracted with `pdftotext -layout`).

## Camera-ready checklist status

1. **"Restore missing γ in Table I; clean up the p95 SLO equation (Section III)."**
   No change needed — both already render correctly. Table I shows
   `γ  forecast safety margin  0.05` (confirmed in the raster *and* in the extracted
   text layer, which yields "γ … 0.05"). Equation (1) typesets cleanly as
   `ℓ^{0.95}_t = ln(20) T̄_t ≤ L ⟺ ϱ_t ≤ ϱ⋆ := b/(1+b)`. The garbled strings in the
   review ("0.95 = ln(20) Tt < L et * := 1+b'") come from the reviewer's text
   extractor mishandling LaTeX math glyphs, not from the typeset output.

2. **"Verify all φ labels in Fig. 5; remove duplicate/split table-header fragment on
   Page 4."** Fig. 5 labels (φ = 0.00, 0.15, 0.30, 0.45, 0.60) all render without
   clipping (fixed in the previous round). Page 4 has a single, clean Table II header
   (`Policy | p50 | p95 | p99 | SLO-viol. | Energy | Carbon | C̄I`) — there is no
   duplicate/split fragment in the PDF; the artifact is again in the reviewer's
   extractor.

3. **"Complete author names, affiliations, and contact metadata."**  ← the one real
   open item. This must be filled by the author(s); it cannot be auto-generated.
   Replace the placeholder block in `main.tex` (see template below), then recompile.
   Ensure the author list and order match the EDAS registration exactly.

## Ready-to-paste author block (edit `main.tex`)

```latex
\author{\IEEEauthorblockN{Firstname Lastname}
\IEEEauthorblockA{\textit{Department / Team} \\
\textit{Company or University} \\
City, Country \\
your.email@domain.com}}
```
Remove the `\thanks{...}` placeholder footnote (or replace it with a real funding /
affiliation note). For multiple authors, separate `\IEEEauthorblockN/\IEEEauthorblockA`
pairs with `\and`.

## Recompile (produces the PDF/A-1b to upload to EDAS)
```bash
pdflatex main && bibtex main && pdflatex main && pdflatex main
```
Verify: `%PDF-1.4` header, all fonts embedded, no links/bookmarks, 5 pages.

## Note on the extractor artifacts
If the final reviewer/tool still reports garbled math symbols in the *text layer*,
that is inherent to Computer-Modern/Times math glyphs in pdfLaTeX output; it does not
affect the printed/visual paper or IEEE compliance. A cleaner text layer would require
switching the math font stack (e.g., `newtxmath`), which we did not do so as not to
perturb the accepted layout. Offer available on request.
