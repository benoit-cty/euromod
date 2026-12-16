
## PDF from Markdown

Download Quarto from https://quarto.org/docs/download/

Convert it_needs_for_deployment.md:

```sh
cd docs
sed 's/^```mermaid$/```{mermaid}/' it_needs_for_deployment.md > it_needs_for_deployment.qmd
quarto render it_needs_for_deployment.qmd --to typst \
  -M toc:true -M toc-depth:2 -M papersize:a4 \
  -M shift-heading-level-by:-1 -M date:2026-12-15
rm it_needs_for_deployment.qmd
```

Convert Param_Schema/parameter_report.md:

```sh
cd Param_Schema
sed 's/^```mermaid$/```{mermaid}/' parameter_report.md > parameter_report.qmd
quarto render parameter_report.qmd --to typst \
  -M toc:true -M toc-depth:2 -M papersize:a4 \
  -M shift-heading-level-by:-1 -M date:2026-07-29
rm parameter_report.qmd
```

Convert Nomotheca-RAG/RAG_architecture_and_implementation.md:
```sh
cd Nomotheca-RAG
quarto render RAG_architecture_and_implementation.md --to typst \
  -M toc:true -M toc-depth:2 -M papersize:a4 \
  -M shift-heading-level-by:-1 -M date:2026-09-29
```

### Final report

The report for economists, `nomos_final_report.pdf`, with its cover page:

```sh
python3 docs/econ_report_figures.py      # only if a figure changes
cd docs
quarto render final_report.md
```

Title, author, date and layout are in the header of the Markdown file. The cover
(EUROMOD logo, title, author) is `report/typst-template.typ`. The text is set in
Ubuntu, the font the application shows on Linux: without it installed, the PDF
falls back to another font.

### Full technical report

The report for technical readers, `2026-12-16-nomos_full_report.pdf`, with the
same cover and layout:

```sh
python3 docs/full_report_figures.py      # only if a figure changes
cd docs
quarto render full_report.md
```

It also uses figures of `econ_report_figures.py`. The PDF's name is
`output-file` in the header of the Markdown file.

## Debugging a run

To understand why a pipeline run failed, copy its Phoenix trace id and ask the skill:

`/debug-phoenix-trace <trace-id>`
