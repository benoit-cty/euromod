#show: doc => article(
  title: [$title$],
  subtitle: [$subtitle$],
  doc-type: [$doc-type$],
  author: "$for(by-author)$$it.name.literal$$sep$, $endfor$",
  date: [$date$],
  lang: "$lang$",
  font: "$mainfont$",
  fontsize: $fontsize$,
  toc-depth: $toc-depth$,
  doc,
)
