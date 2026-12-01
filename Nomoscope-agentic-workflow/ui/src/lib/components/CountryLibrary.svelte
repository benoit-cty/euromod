<script module>
  // One read per country until the Overview's Refresh (`forget`): the query
  // walks every version of every text, a few seconds on a large corpus.
  const cache = new Map();
  export function forget() {
    cache.clear();
  }
</script>

<script>
  // An Overview country card, expanded: what the library holds for the
  // country — per kind of instrument, how many have text in force in each
  // system year — and the instruments themselves, filtered by a click on the
  // grid, a kind, a year or a few words of the title. Read-only.
  import { api } from '../api.js';
  import { instrumentTypeLabel, trustLabel } from '@shared/lib/labels.js';
  import { formatCount } from '@shared/lib/format.js';
  import { coverageYears, filterInstruments, instrumentGaps, typeSummary, validitySpan } from '../countryLibrary.js';

  // onopen(instrumentId): read the text in the Legislation page's reader.
  let { country, onopen } = $props();

  const PAGE = 100;
  let data = $state(null);
  let error = $state('');
  let query = $state('');
  let type = $state('');
  let year = $state(null);
  let shown = $state(PAGE);

  const instruments = $derived(data?.instruments ?? []);
  const years = $derived(data ? coverageYears(data.from_year) : []);
  const summary = $derived(typeSummary(instruments, years));
  const maxCell = $derived(Math.max(1, ...summary.flatMap((r) => Object.values(r.perYear))));
  const totals = $derived(
    Object.fromEntries(years.map((y) => [y, instruments.filter((i) => i.years?.includes(y)).length])),
  );
  const matching = $derived(filterInstruments(instruments, { query, type, year }));
  const currentYear = new Date().getFullYear();

  $effect(() => {
    const cc = country;
    data = null;
    error = '';
    if (!cache.has(cc)) cache.set(cc, api.countryInstruments(cc));
    cache
      .get(cc)
      .then((d) => {
        if (cc === country) data = d;
      })
      .catch((e) => {
        cache.delete(cc);
        error = String(e);
      });
  });

  // a filter change starts the list from the top again
  $effect(() => {
    void [query, type, year];
    shown = PAGE;
  });

  function pick(t, y = null) {
    const same = type === t && year === y;
    type = same ? '' : t;
    year = same ? null : y;
  }

  const shade = (n) => (n ? 0.12 + 0.6 * (n / maxCell) : 0);
</script>

<div class="library">
  {#if error}
    <p class="callout err">Could not read the library: {error}</p>
  {:else if !data}
    <p class="muted"><span class="spinner"></span> Reading what the library holds…</p>
  {:else if !instruments.length}
    <p class="muted">Nothing ingested for this country yet.</p>
  {:else}
    <div class="grid-wrap">
      <table class="grid">
        <thead>
          <tr>
            <th>Kind of text</th>
            <th class="num" title="Instruments of this kind in the library">Texts</th>
            <th title="Earliest and latest date of the texts">Dated</th>
            {#each years as y}
              <th class="num year" class:now={y === currentYear}>
                <button
                  class="link"
                  onclick={() => (year = year === y && !type ? null : y)}
                  title="Texts in force during {y}"
                >
                  {y}
                </button>
              </th>
            {/each}
          </tr>
        </thead>
        <tbody>
          {#each summary as row (row.type)}
            {@const label = instrumentTypeLabel(row.type)}
            <tr class:active={type === row.type}>
              <td>
                <button class="link" onclick={() => pick(row.type)} title="{label.hint} ({row.type})">
                  {label.label}
                </button>
                {#each row.classes.filter((c) => c !== 'evidence') as c}
                  <span class="badge {c}" title={trustLabel(c).hint}>{trustLabel(c).label}</span>
                {/each}
              </td>
              <td class="num">{formatCount(row.count)}</td>
              <td class="muted small">
                {row.first == null ? '—' : row.first === row.last ? row.first : `${row.first}–${row.last}`}
              </td>
              {#each years as y}
                {@const n = row.perYear[y]}
                <td class="num cell" class:picked={type === row.type && year === y}>
                  {#if n}
                    <button
                      class="count"
                      style="--shade: {shade(n)}"
                      onclick={() => pick(row.type, y)}
                      title="{n} {label.label} text{n === 1 ? '' : 's'} in force during {y}"
                    >
                      {n}
                    </button>
                  {:else}<span class="muted">·</span>{/if}
                </td>
              {/each}
            </tr>
          {/each}
          <tr class="total">
            <td>All texts</td>
            <td class="num">{formatCount(instruments.length)}</td>
            <td></td>
            {#each years as y}<td class="num">{totals[y] || '·'}</td>{/each}
          </tr>
        </tbody>
      </table>
    </div>
    <p class="muted small note">
      A year counts a text when at least one of its articles has a version in force during it. Click a kind, a year or a
      number to list those texts; click a title to read its articles.
    </p>

    <div class="filters">
      <input type="search" placeholder="Title or identifier…" bind:value={query} />
      <select bind:value={type}>
        <option value="">Every kind</option>
        {#each summary as row}<option value={row.type}>
            {instrumentTypeLabel(row.type).label} ({row.count})
          </option>{/each}
      </select>
      <select bind:value={year}>
        <option value={null}>Any year</option>
        {#each years as y}<option value={y}>In force in {y}</option>{/each}
      </select>
      <span class="muted small">{formatCount(matching.length)} of {formatCount(instruments.length)}</span>
      {#if query || type || year != null}
        <button class="ghost small" onclick={() => ((query = ''), (type = ''), (year = null))}>Clear</button>
      {/if}
    </div>

    <div class="list-wrap">
      <table class="list">
        <thead>
          <tr>
            <th>Date</th>
            <th>Kind</th>
            <th>Title</th>
            <th title="The years its text covers in the library">Text covers</th>
            <th class="num" title="Articles (sections) and their versions held">Articles</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {#each matching.slice(0, shown) as ins (ins.national_id ?? ins.title)}
            {@const label = instrumentTypeLabel(ins.instrument_type)}
            <tr>
              <td class="mono small nowrap">{ins.dated ?? '—'}</td>
              <td class="nowrap" title="{label.hint} ({ins.instrument_type})">{label.label}</td>
              <td class="title">
                {#if onopen && ins.articles}
                  <button
                    class="link clamp title-link"
                    title="Read its articles: {ins.title}"
                    onclick={() => onopen(ins.id)}
                  >
                    {ins.title}
                  </button>
                {:else}
                  <div class="clamp" title={ins.title}>{ins.title}</div>
                {/if}
                <div class="muted small">
                  <span class="mono">{ins.national_id ?? '—'}</span>
                  {#if ins.jurisdiction !== country}· {ins.jurisdiction}{/if}
                  · ingested {ins.ingested_on}
                </div>
              </td>
              <td class="nowrap small">{validitySpan(ins)}</td>
              <td class="num small nowrap" title="{ins.versions} version{ins.versions === 1 ? '' : 's'}">
                {formatCount(ins.articles)}
              </td>
              <td class="flags">
                {#if ins.source_trust_class !== 'evidence'}
                  <span class="badge {ins.source_trust_class}" title={trustLabel(ins.source_trust_class).hint}>
                    {trustLabel(ins.source_trust_class).label}
                  </span>
                {/if}
                {#each instrumentGaps(ins) as gap}<span class="badge warn">{gap}</span>{/each}
                {#if ins.has_english}<span class="badge info" title="An English text is held">EN</span>{/if}
              </td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
    {#if matching.length > shown}
      <button class="ghost" onclick={() => (shown += PAGE)}>
        Show {Math.min(PAGE, matching.length - shown)} more ({formatCount(matching.length - shown)} left)
      </button>
    {/if}
  {/if}
</div>

<style>
  .library {
    display: flex;
    flex-direction: column;
    gap: 0.6rem;
    margin-top: 0.7rem;
    padding-top: 0.7rem;
    border-top: 1px solid var(--border);
  }
  .grid-wrap,
  .list-wrap {
    overflow-x: auto;
  }
  .list-wrap {
    max-height: 32rem;
    overflow-y: auto;
  }
  .grid th,
  .grid td {
    padding: 0.25rem 0.4rem;
  }
  .num {
    text-align: right;
  }
  .year.now {
    color: var(--accent);
  }
  tr.active td:first-child {
    font-weight: 700;
  }
  .cell {
    padding: 0.1rem;
  }
  .count {
    min-width: 2.2rem;
    padding: 0.1rem 0.3rem;
    border: 0;
    border-radius: 4px;
    justify-content: flex-end;
    font-variant-numeric: tabular-nums;
    background: color-mix(in srgb, var(--accent) calc(var(--shade) * 100%), transparent);
  }
  .cell.picked .count {
    outline: 2px solid var(--accent);
  }
  tr.total td {
    font-weight: 600;
    border-top: 2px solid var(--border);
  }
  .note {
    margin: 0;
  }
  .filters {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.5rem;
  }
  .filters input {
    flex: 1 1 14rem;
  }
  .list td {
    vertical-align: top;
  }
  .title {
    min-width: 18rem;
  }
  .clamp {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  .nowrap {
    white-space: nowrap;
  }
  .title-link {
    text-align: left;
    font: inherit;
  }
  .flags {
    display: flex;
    flex-wrap: wrap;
    gap: 0.25rem;
  }
</style>
