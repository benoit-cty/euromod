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

// ---- the instrument reader (Legislation page, `instrument_articles`) ----

/** A unit's citation without the instrument's identifier in front of it:
 *  "LEGITEXT000006074228, art. R323-11" → "art. R323-11". Titled citations
 *  ("CGI, art. 197") are kept whole: the short name is the useful part. */
export function shortCitation(citation, nationalId) {
  if (!citation) return '—';
  const prefix = nationalId ? `${nationalId}, ` : null;
  return prefix && citation.startsWith(prefix) ? citation.slice(prefix.length) : citation;
}

/** The instrument's title in an original language (a machine-translated
 *  English title only when there is nothing else). */
export function originalTitle(title) {
  if (!title || typeof title !== 'object') return title ?? '—';
  const langs = Object.keys(title).sort((a, b) => (a === 'en') - (b === 'en') || a.localeCompare(b));
  return langs.length ? title[langs[0]] : '—';
}

/** The units the reader lists for a few words of a citation and, optionally,
 *  only those with a version in force today (containers are kept when one of
 *  their descendants matches, so the outline still reads). */
export function filterUnits(units, { query = '', inForceOnly = false } = {}) {
  const q = query.trim().toLowerCase();
  const hit = (u) => !u.is_container && (!inForceOnly || u.in_force_today) && (!q || u.label.toLowerCase().includes(q));
  const keep = new Array(units.length).fill(false);
  // a container is kept when any later unit deeper than it (until the next
  // unit at its depth or above) is kept
  for (let i = units.length - 1; i >= 0; i--) {
    const u = units[i];
    if (!u.is_container) keep[i] = hit(u);
    else {
      for (let j = i + 1; j < units.length && units[j].depth > u.depth; j++) {
        if (keep[j]) {
          keep[i] = true;
          break;
        }
      }
    }
  }
  return units.filter((_, i) => keep[i]);
}

/** "[2022-01-01,)" style bounds as words: "since 1 Jan 2022", "1 Jan 2016 – 31 Dec 2016". */
export function versionSpan(validFrom, validTo) {
  const fmt = (d) =>
    new Date(`${d}T00:00:00Z`).toLocaleDateString('en-GB', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
      timeZone: 'UTC',
    });
  if (!validFrom && !validTo) return 'undated';
  if (!validTo) return `since ${fmt(validFrom)}`;
  // validity is '[)': the last day is the day before the upper bound
  const last = new Date(Date.parse(`${validTo}T00:00:00Z`) - 86400000).toISOString().slice(0, 10);
  return `${validFrom ? fmt(validFrom) : '…'} – ${fmt(last)}`;
}
