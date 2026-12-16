// Cover and layout of the final report (docs/final_report_economist_draft.md).
// euromod_wordmark.png is EUROMOD's own logo (EM_UI/Resources/brand_icon_EUROMOD.ico),
// euromod_star.png the brand star the Nómos applications show behind their pages.
// Colours: Nomoscope-agentic-workflow/shared/styles.css.
#let brand = rgb("#2c4491") // background of the EUROMOD logo
#let accent = rgb("#0452ac")
#let header-bg = rgb("#def0f8")
#let border = rgb("#d6d6d6")
#let muted = rgb("#5a6066")

#let cover(title, subtitle, doc-type, author, date) = page(
  margin: 0pt,
  numbering: none,
  header: none,
  footer: none,
)[
  #place(top + right, dy: 128mm, image("report/euromod_star.png", height: 157mm, alt: ""))
  #place(top + left, rect(width: 100%, height: 128mm, fill: brand, stroke: none))
  #place(bottom + left, rect(width: 100%, height: 12mm, fill: brand, stroke: none))
  #place(top + left, dx: 22mm, dy: 24mm, image("report/euromod_wordmark.png", width: 78mm, alt: "EUROMOD"))
  #place(top + left, dx: 23mm, dy: 66mm, block(width: 165mm)[
    #set par(justify: false)
    #set text(fill: white)
    #text(size: 46pt, weight: "bold", title)
    #v(7mm, weak: true)
    #text(size: 18pt, subtitle)
  ])
  #place(top + left, dx: 23mm, dy: 143mm, block(width: 62mm)[
    #set par(justify: false)
    #text(size: 15pt, weight: "bold", fill: brand, doc-type)
    #v(9mm, weak: true)
    #text(size: 14pt, author)
    #v(4mm, weak: true)
    #text(size: 11pt, fill: muted, date)
  ])
]

#let article(
  title: none,
  subtitle: none,
  doc-type: none,
  author: "",
  date: none,
  lang: "en",
  font: "Ubuntu",
  fontsize: 10pt,
  toc-depth: 2,
  doc,
) = {
  set document(title: title, author: author)
  set text(lang: lang, font: font, size: fontsize)
  set par(justify: false, leading: 0.7em, spacing: 1.1em)
  set list(spacing: 0.8em)
  set enum(spacing: 0.8em)

  cover(title, subtitle, doc-type, author, date)
  counter(page).update(1)

  show heading: set text(fill: brand)
  show heading.where(level: 1): set text(size: 17pt)
  show heading.where(level: 1): set block(above: 2em, below: 1em)
  // The conclusions open a page, so that they are read in one piece.
  show heading.where(level: 1): it => {
    if content-to-string(it.body).ends-with("Conclusions") { pagebreak(weak: true) }
    it
  }
  show heading.where(level: 2): set text(size: 12.5pt)
  show heading.where(level: 2): set block(above: 1.7em, below: 0.9em)
  show link: set text(fill: accent)

  // Figures: caption in the applications' muted grey, left-aligned.
  show figure.caption: set text(size: 0.88em, fill: muted)
  show figure.caption: set align(left)
  show figure.where(kind: "quarto-float-fig"): set block(above: 1.6em, below: 1.8em)

  // Tables: the applications' light-blue header and thin rules.
  show table: it => block(breakable: false, it)
  show table: set text(size: 0.9em)
  show table: set par(justify: false, leading: 0.6em)
  show table.cell.where(y: 0): set text(weight: "bold")

  outline(title: [Contents], depth: toc-depth, indent: 1.5em)
  pagebreak()

  doc
}

#set table(
  inset: (x: 6pt, y: 6pt),
  stroke: (_, y) => (bottom: 0.6pt + border),
  fill: (_, y) => if y == 0 { header-bg },
)
