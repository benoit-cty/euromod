<script>
  // Legislation › one instrument, read article by article: its outline on the
  // left (filtered by a few words of a citation, or to what is in force
  // today), the picked article's versions on the right, newest first, each in
  // every language the library holds. Opened from the Overview's library
  // list. Read-only.
  import { api } from '../api.js';
  import { authenticityLabel, instrumentTypeLabel, trustLabel, versionStatusLabel } from '@shared/lib/labels.js';
  import { formatCount } from '@shared/lib/format.js';
  import Icon from '@shared/components/Icon.svelte';
  import { filterUnits, originalTitle, shortCitation, versionSpan } from '../countryLibrary.js';

  let { instrumentId, onclose } = $props();

  const PAGE = 300;
  let data = $state(null);
  let error = $state('');
  let query = $state('');
  let inForceOnly = $state(false);
  let shown = $state(PAGE);
  let unitId = $state(null);
  let versions = $state(null);
  let versionsError = $state('');
  // version_id -> chosen language rendering index
  let chosen = $state({});

  const instrument = $derived(data?.instrument ?? null);
  const units = $derived(data?.units ?? []);
  const articleCount = $derived(units.filter((u) => !u.is_container).length);
  const matching = $derived(filterUnits(units, { query, inForceOnly }));
  const picked = $derived(units.find((u) => u.unit_id === unitId) ?? null);
  const cite = (u) => shortCitation(u.label, instrument?.national_id);

  $effect(() => {
    const id = instrumentId;
    data = null;
    error = '';
    unitId = null;
    versions = null;
    query = '';
    api
      .instrumentArticles(id)
      .then((d) => {
        if (id !== instrumentId) return;
        data = d;
        // a one-article instrument opens on its article
        const articles = d.units.filter((u) => !u.is_container);
        if (articles.length === 1) pick(articles[0].unit_id);
      })
      .catch((e) => (error = String(e)));
  });

  $effect(() => {
    void [query, inForceOnly];
    shown = PAGE;
  });

  async function pick(id) {
    unitId = id;
    versions = null;
    versionsError = '';
    chosen = {};
    try {
      const res = await api.unitVersions(id);
      if (id === unitId) versions = res.versions;
    } catch (e) {
      if (id === unitId) versionsError = String(e);
    }
  }

  function amendments(note) {
    if (!note || typeof note !== 'object') return [];
    return Object.entries(note).map(([k, v]) => `${k}: ${typeof v === 'string' ? v : JSON.stringify(v)}`);
  }
</script>

<section class="panel reader">
  <div class="head">
    <div class="title">
      {#if instrument}
        {@const kind = instrumentTypeLabel(instrument.instrument_type)}
        <h2>{originalTitle(instrument.title)}</h2>
        <div class="muted small">
          <span title="{kind.hint} ({instrument.instrument_type})">{kind.label}</span>
          · <span class="mono">{instrument.national_id ?? '—'}</span>
          · {instrument.jurisdiction}
          {#if instrument.adoption_date ?? instrument.publication_date}· dated {instrument.adoption_date ??
              instrument.publication_date}{/if}
          · from {instrument.source_name ?? instrument.source}
          · in the library since {instrument.ingested_on}
          {#if instrument.source_trust_class !== 'evidence'}
            <span class="badge {instrument.source_trust_class}" title={trustLabel(instrument.source_trust_class).hint}>
              {trustLabel(instrument.source_trust_class).label}
            </span>
          {/if}
        </div>
        <p class="muted small note">
          The library holds {formatCount(articleCount)} article{articleCount === 1 ? '' : 's'} of this text{#if instrument.instrument_type === 'code'}:
            a code is fetched article by article, as the assistant needs them, never whole{/if}.
        </p>
      {:else}
        <h2>Reading the text…</h2>
      {/if}
    </div>
    <button class="ghost small" onclick={onclose} title="Back to the search"><Icon name="x" size={15} /> Close</button>
  </div>

  {#if error}
    <p class="callout err">Could not read this text: {error}</p>
  {:else if !data}
    <p class="muted"><span class="spinner"></span> Reading the outline…</p>
  {:else if !units.length}
    <p class="muted">No article of this text is held.</p>
  {:else}
    <div class="body">
      <nav class="outline">
        <div class="filters">
          <input type="search" placeholder="Article…" bind:value={query} />
          <label class="inline small"><input type="checkbox" bind:checked={inForceOnly} /> In force today</label>
        </div>
        <ul>
          {#each matching.slice(0, shown) as u (u.unit_id)}
            <li style="--depth: {u.depth}">
              {#if u.is_container}
                <span class="container muted small">{cite(u)}</span>
              {:else}
                <button
                  class="unit"
                  class:active={u.unit_id === unitId}
                  class:repealed={!u.in_force_today}
                  onclick={() => pick(u.unit_id)}
                  title="{u.versions} version{u.versions === 1 ? '' : 's'} · {versionSpan(u.valid_from, u.valid_to)}"
                >
                  {cite(u)}
                  {#if u.versions > 1}<span class="muted small">· {u.versions}</span>{/if}
                </button>
              {/if}
            </li>
          {/each}
        </ul>
        {#if matching.length > shown}
          <button class="ghost small" onclick={() => (shown += PAGE)}>
            Show more ({formatCount(matching.length - shown)} left)
          </button>
        {/if}
        {#if !matching.length}<p class="muted small">No article matches.</p>{/if}
      </nav>

      <div class="article">
        {#if !picked}
          <p class="muted">Pick an article to read its text.</p>
        {:else if versionsError}
          <p class="callout err">Could not read the article: {versionsError}</p>
        {:else if !versions}
          <p class="muted"><span class="spinner"></span> Reading {cite(picked)}…</p>
        {:else}
          <h3>{cite(picked)}</h3>
          {#each versions as v, vi (v.version_id)}
            {@const texts = v.texts ?? []}
            {@const t = texts[chosen[v.version_id] ?? 0]}
            {@const status = versionStatusLabel(v.version_status)}
            <details class="version" open={vi === 0}>
              <summary>
                <strong>{versionSpan(v.valid_from, v.valid_to)}</strong>
                <span class="badge {v.version_status === 'in_force' ? 'ok' : 'warn'}" title={status.hint}>
                  {status.label}
                </span>
                {#if v.citation_label && v.citation_label !== picked.label}
                  <span class="muted small">as {v.citation_label}</span>
                {/if}
              </summary>
              {#if texts.length > 1}
                <div class="langs">
                  {#each texts as r, ri}
                    {@const auth = authenticityLabel(r.authenticity)}
                    <button
                      class="ghost small"
                      class:active={(chosen[v.version_id] ?? 0) === ri}
                      onclick={() => (chosen[v.version_id] = ri)}
                      title="{auth.hint}{r.mt_engine ? ` (${r.mt_engine})` : ''}"
                    >
                      {r.lang.toUpperCase()} · {auth.label}
                    </button>
                  {/each}
                </div>
              {/if}
              {#if t}
                <div class="text" lang={t.lang}>{t.content}</div>
              {:else}
                <p class="muted small">No text held for this version.</p>
              {/if}
              <div class="muted small meta">
                {#if v.source_version_id}<span class="mono">{v.source_version_id}</span> ·{/if}
                fetched {v.retrieved_on}
                {#if v.fetch_trigger}({v.fetch_trigger.replaceAll('_', ' ')}){/if}
                {#if v.fetched_from}
                  · <button class="link" onclick={() => api.openExternal(v.fetched_from)} title={v.fetched_from}>
                    source file
                  </button>
                {/if}
                {#each amendments(v.amendment_note) as a}<div>{a}</div>{/each}
              </div>
            </details>
          {/each}
        {/if}
      </div>
    </div>
  {/if}
</section>

<style>
  .reader {
    display: flex;
    flex-direction: column;
    gap: 0.7rem;
  }
  .head {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 1rem;
  }
  .head h2 {
    margin: 0 0 0.2rem;
  }
  .note {
    margin: 0.3rem 0 0;
  }
  .body {
    display: grid;
    grid-template-columns: minmax(14rem, 20rem) 1fr;
    gap: 1rem;
    min-height: 0;
  }
  .outline {
    display: flex;
    flex-direction: column;
    gap: 0.4rem;
    max-height: 70vh;
    overflow-y: auto;
    border-right: 1px solid var(--border);
    padding-right: 0.6rem;
  }
  .filters {
    display: flex;
    flex-direction: column;
    gap: 0.3rem;
  }
  .outline ul {
    list-style: none;
    margin: 0;
    padding: 0;
  }
  .outline li {
    padding-left: calc(var(--depth) * 0.8rem);
  }
  .container {
    display: block;
    padding: 0.3rem 0 0.1rem;
    font-weight: 600;
  }
  .unit {
    display: block;
    width: 100%;
    text-align: left;
    border: 0;
    background: none;
    padding: 0.15rem 0.35rem;
    border-radius: 4px;
    justify-content: flex-start;
  }
  .unit:hover {
    background: var(--panel-2);
  }
  .unit.active {
    background: var(--accent-soft-glass, var(--panel-2));
    font-weight: 600;
  }
  .unit.repealed {
    color: var(--muted);
  }
  .article {
    max-height: 70vh;
    overflow-y: auto;
  }
  .article h3 {
    margin: 0 0 0.5rem;
  }
  .version {
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 0.5rem 0.7rem;
    margin-bottom: 0.6rem;
  }
  .version summary {
    cursor: pointer;
    display: flex;
    gap: 0.5rem;
    align-items: center;
    flex-wrap: wrap;
  }
  .langs {
    display: flex;
    flex-wrap: wrap;
    gap: 0.3rem;
    margin: 0.5rem 0;
  }
  .langs .active {
    outline: 2px solid var(--accent);
  }
  .text {
    white-space: pre-wrap;
    line-height: 1.5;
    margin: 0.5rem 0;
  }
  .meta {
    border-top: 1px dashed var(--border);
    padding-top: 0.3rem;
  }
</style>
