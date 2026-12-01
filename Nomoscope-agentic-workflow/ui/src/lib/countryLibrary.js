// What the library holds for one country (`country_instruments`), shaped for
// the Overview's expanded country card: a type × system-year grid, then the
// list of instruments it filters. Pure functions, so they are tested.

/** The system years the grid shows: `fromYear` … next year. */
export function coverageYears(fromYear, today = new Date()) {
  const last = today.getFullYear() + 1;
  const years = [];
  for (let y = fromYear; y <= last; y++) years.push(y);
  return years;
}

const yearOf = (date) => (date ? Number(date.slice(0, 4)) : null);

/**
 * One row per instrument type: how many instruments, their dates' range, and
 * per system year how many have text in force during it. Most instruments
 * first; Country Reports (context) last.
 */
export function typeSummary(instruments, years) {
  const byType = new Map();
  for (const ins of instruments) {
    let row = byType.get(ins.instrument_type);
    if (!row) {
      row = { type: ins.instrument_type, count: 0, classes: new Set(), first: null, last: null, perYear: {} };
      for (const y of years) row.perYear[y] = 0;
      byType.set(ins.instrument_type, row);
    }
    row.count++;
    row.classes.add(ins.source_trust_class);
    const y = yearOf(ins.dated ?? ins.valid_from);
    if (y != null) {
      row.first = row.first == null ? y : Math.min(row.first, y);
      row.last = row.last == null ? y : Math.max(row.last, y);
    }
    for (const year of ins.years ?? []) if (year in row.perYear) row.perYear[year]++;
  }
  const contextOnly = (r) => r.classes.length === 1 && r.classes[0] === 'context';
  return [...byType.values()]
    .map((r) => ({ ...r, classes: [...r.classes].sort() }))
    .sort((a, b) => contextOnly(a) - contextOnly(b) || b.count - a.count || a.type.localeCompare(b.type));
}

/** Instruments matching a free-text query (title, id), a type and a system year. */
export function filterInstruments(instruments, { query = '', type = '', year = null } = {}) {
  const q = query.trim().toLowerCase();
  return instruments.filter(
    (ins) =>
      (!type || ins.instrument_type === type) &&
      (year == null || (ins.years ?? []).includes(year)) &&
      (!q || (ins.title ?? '').toLowerCase().includes(q) || (ins.national_id ?? '').toLowerCase().includes(q)),
  );
}

/** The span an instrument's versions cover, in years: "2019 → in force", "2003 – 2024". */
export function validitySpan(ins) {
  if (!ins.versions) return 'no text';
  const from = yearOf(ins.valid_from);
  if (ins.valid_to == null) return ins.in_force_today ? `${from ?? '?'} → in force` : `from ${from ?? '?'}`;
  // validity is '[)': a span ending 1 January 2025 ends in 2024
  const to = yearOf(new Date(Date.parse(ins.valid_to) - 86400000).toISOString());
  return from === to ? `${from}` : `${from ?? '?'} – ${to}`;
}

/** What is still missing for the instrument to be used by the assistant. */
export function instrumentGaps(ins) {
  const gaps = [];
  if (!ins.versions) gaps.push('no text');
  else if (ins.chunks > ins.embedded_chunks) gaps.push('not yet searchable');
  return gaps;
}
