<script>
  import { api } from '../api.js';
  import { formatFixed, formatPercent } from '@shared/lib/format.js';
  import DbUrlField from './DbUrlField.svelte';

  // dbUrl: the app's database, password masked; onchangedb switches the whole app.
  let { dbUrl = '', onchangedb } = $props();

  let runs = $state(null);
  let error = $state('');
  let loading = $state(false);

  let selectedPk = $state(null);
  let detail = $state(null);
  let detailError = $state('');
  let detailLoading = $state(false);
  let failuresOnly = $state(false);

  const selectedRun = $derived(runs?.find((r) => r.id === selectedPk) ?? null);

  const KPIS = [
    { key: 'routing_pct', label: 'routing' },
    { key: 'value_pct', label: 'value' },
    { key: 'date_pct', label: 'date' },
    { key: 'citation_pct', label: 'citation' },
    { key: 'supportedness_pct', label: 'supportedness' },
    { key: 'hallucination_pct', label: 'hallucination', invert: true },
    { key: 'retrieval_recall_pct', label: 'retrieval recall' },
  ];

  // The dataset a run scored (eval.run_headline.dataset). The three answer
  // different questions, so every run says which one it is.
  const DATASETS = {
    golden: {
      label: 'Golden set',
      badge: '',
      hint: 'Hand-picked parameters whose value a person verified against the law. The assistant sees the whole record: a regression test, not a measure of the yearly update.',
    },
    benchmark: {
      label: 'Country benchmark',
      badge: 'info',
      hint: "Blind yearly update of one country's parameters (all of them, a sample, or its 50 of the panel): the assistant sees EUROMOD Y-1 and is scored against EUROMOD Y.",
    },
    panel: {
      label: 'Panel',
      badge: 'info',
      hint: 'The same blind yearly update on the fixed draw of 50 parameters per country: the dataset for comparing models.',
    },
  };
  const datasetOf = (run) => DATASETS[run?.dataset] ?? { label: run?.dataset ?? '—', badge: '', hint: '' };
  // The two headline numbers exist for blind runs only (NULL counts otherwise).
  const isBlind = (run) => run?.legislative != null;
  const share = (pctValue, n, of) => (n == null || !of ? '—' : `${formatPercent(pctValue)} (${n}/${of})`);

  $effect(() => {
    if (!runs && !loading && !error) loadRuns();
  });

  async function loadRuns() {
    loading = true;
    error = '';
    try {
      runs = (await api.evalRuns()).runs;
      if (selectedPk && !runs.some((r) => r.id === selectedPk)) {
        selectedPk = null;
        detail = null;
      }
    } catch (e) {
      error = String(e);
      runs = null;
    } finally {
      loading = false;
    }
  }

  async function selectRun(pk) {
    selectedPk = pk;
    detail = null;
    detailError = '';
    detailLoading = true;
    try {
      detail = await api.evalRunDetail(pk);
    } catch (e) {
      detailError = String(e);
    } finally {
      detailLoading = false;
    }
  }

  // Target of the shell's Reload button while this tab is showing; the open
  // run's detail is re-fetched too, unless that run is gone from the list.
  export async function reload() {
    const pk = selectedPk;
    await loadRuns();
    if (pk && runs?.some((r) => r.id === pk)) await selectRun(pk);
  }

  const pct = (v) => formatPercent(v);

  function ms(v) {
    return v == null ? '—' : `${Math.round(v)} ms`;
  }

  // EcoLogits midpoint estimates over the run's Phoenix traces (NULL for mock runs).
  function energy(kwh) {
    return kwh == null ? '—' : `${formatFixed(kwh * 1000, 1)} Wh`;
  }

  function co2(kg) {
    return kg == null ? '—' : `${formatFixed(kg * 1000, 1)} g`;
  }

  function caseFailed(c) {
    return (
      c.error != null ||
      c.hallucination ||
      [c.routing_correct, c.value_correct, c.date_correct, c.citation_correct, c.supportedness, c.retrieval_hit].some(
        (v) => v === false,
      )
    );
  }

  const visibleCases = $derived((detail?.cases ?? []).filter((c) => !failuresOnly || caseFailed(c)));
</script>

{#snippet mark(v)}
  {#if v === true}<span class="tick ok">✓</span>
  {:else if v === false}<span class="tick bad">✗</span>
  {:else}<span class="muted">—</span>{/if}
{/snippet}

<section class="panel eval">
  <DbUrlField {dbUrl} {onchangedb} />
  <div><button onclick={loadRuns} disabled={loading}>{loading ? 'Loading…' : 'Refresh runs'}</button></div>

  {#if error}<p class="callout err">{error}</p>{/if}

  {#if runs}
    <h2>Evaluation runs</h2>
    {#if runs.length === 0}
      <p class="muted">
        No evaluation runs yet — run <span class="mono">nomokrisis-eval run</span> (golden set) or
        <span class="mono">nomokrisis-eval run-benchmark panel</span> first.
      </p>
    {:else}
      <table class="runs">
        <thead>
          <tr>
            <th>Run</th><th>Dataset</th><th>Created</th><th>As of</th><th>Model</th><th>Prompt</th><th>Agent</th>
            <th>Countries</th><th>Cases</th><th>Err</th>
            <th title="Blind runs only: the right value with its legal quote, over the legislation-based parameters">
              Ready to accept
            </th>
            <th title="Blind runs only: proposals the assistant stands behind whose value is wrong">Wrong proposals</th>
            {#each KPIS as k}<th>{k.label}</th>{/each}
            <th>Latency</th><th>Energy</th><th>CO₂eq</th>
          </tr>
        </thead>
        <tbody>
          {#each runs as run (run.id)}
            {@const dataset = datasetOf(run)}
            <tr class:selected={run.id === selectedPk} onclick={() => selectRun(run.id)}>
              <td class="mono" title={run.notes ?? run.run_id}>{run.run_id}</td>
              <td><span class="badge {dataset.badge}" title={dataset.hint}>{dataset.label}</span></td>
              <td class="muted">{run.created_at.slice(0, 16)}</td>
              <td>{run.as_of}</td>
              <td><strong>{run.model_provider}/{run.model_name}</strong></td>
              <td class="mono">{run.prompt_version}</td>
              <td class="mono">{run.agent_version}</td>
              <td>{run.countries.join(' ')}</td>
              <td>{run.cases}</td>
              <td>
                {#if run.errors > 0}<span class="badge fail">{run.errors}</span>{:else}0{/if}
              </td>
              <td><strong>{share(run.ready_pct, run.ready, run.legislative)}</strong></td>
              <td>{share(run.wrong_pct, run.wrong, run.proposals)}</td>
              {#each KPIS as k}<td>{pct(run[k.key])}</td>{/each}
              <td>{ms(run.avg_latency_ms)}</td>
              <td>{energy(run.energy_kwh)}</td>
              <td>{co2(run.gwp_kgco2eq)}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    {/if}
  {/if}

  {#if selectedRun}
    <h2>
      Run <span class="mono">{selectedRun.run_id}</span>
      <span class="muted">
        {selectedRun.model_provider}/{selectedRun.model_name} · prompt {selectedRun.prompt_version} · agent {selectedRun.agent_version}
        · dataset {selectedRun.dataset_version}
        {#if selectedRun.git_commit}· {selectedRun.git_commit.slice(0, 8)}{/if}
      </span>
    </h2>
    <p class="muted">
      <span class="badge {datasetOf(selectedRun).badge}">{datasetOf(selectedRun).label}</span>
      {datasetOf(selectedRun).hint}
      {#if selectedRun.blind_before}Values from {selectedRun.blind_before} on were hidden.{/if}
    </p>
    {#if selectedRun.notes}<p class="muted">{selectedRun.notes}</p>{/if}

    {#if detailError}<p class="callout err">{detailError}</p>{/if}
    {#if detailLoading}<p class="muted">Loading run detail…</p>{/if}

    {#if detail}
      {#if isBlind(selectedRun)}
        <div class="stats">
          <div class="stat headline">
            <div class="num">{pct(selectedRun.ready_pct)}</div>
            <div class="muted">
              ready to accept — {selectedRun.ready} of {selectedRun.legislative} legislation-based parameters: the right value
              with its legal quote
            </div>
          </div>
          <div class="stat headline" class:bad={selectedRun.wrong > 0}>
            <div class="num">{pct(selectedRun.wrong_pct)}</div>
            <div class="muted">
              wrong proposals — {selectedRun.wrong} of the {selectedRun.proposals} proposals the assistant stands behind
            </div>
          </div>
        </div>
      {/if}

      <div class="stats">
        {#each KPIS as k}
          {@const v = selectedRun[k.key]}
          <div class="stat" class:bad={v != null && (k.invert ? v > 0 : v < 100)}>
            <div class="num">{pct(v)}</div>
            <div class="muted">{k.label}{k.invert ? ' (want 0)' : ''}</div>
          </div>
        {/each}
        <div class="stat">
          <div class="num">{ms(selectedRun.avg_latency_ms)}</div>
          <div class="muted">avg latency</div>
        </div>
        <div class="stat">
          <div class="num">{energy(selectedRun.energy_kwh)}</div>
          <div class="muted">energy (EcoLogits)</div>
        </div>
        <div class="stat">
          <div class="num">{co2(selectedRun.gwp_kgco2eq)}</div>
          <div class="muted">emissions CO₂eq</div>
        </div>
      </div>

      <h3>By language / country</h3>
      <table>
        <thead>
          <tr>
            <th>Lang</th><th>Country</th><th>Cases</th><th>Err</th>
            {#if isBlind(selectedRun)}<th>Ready to accept</th><th>Wrong proposals</th>{/if}
            {#each KPIS as k}<th>{k.label}</th>{/each}
            <th>Latency</th><th>Energy</th><th>CO₂eq</th>
          </tr>
        </thead>
        <tbody>
          {#each detail.summary as row}
            <tr>
              <td><strong>{row.language}</strong></td>
              <td>{row.country}</td>
              <td>{row.cases}</td>
              <td>{row.errors}</td>
              {#if isBlind(selectedRun)}
                <td><strong>{share(row.ready_pct, row.ready, row.legislative)}</strong></td>
                <td>{share(row.wrong_pct, row.wrong, row.proposals)}</td>
              {/if}
              {#each KPIS as k}<td>{pct(row[k.key])}</td>{/each}
              <td>{ms(row.avg_latency_ms)}</td>
              <td>{energy(row.energy_kwh)}</td>
              <td>{co2(row.gwp_kgco2eq)}</td>
            </tr>
          {/each}
        </tbody>
      </table>

      <h3>
        Cases
        <label class="inline">
          <input type="checkbox" bind:checked={failuresOnly} />
          failures only ({detail.cases.filter(caseFailed).length}/{detail.cases.length})
        </label>
      </h3>
      {#each visibleCases as c (c.case_id)}
        <details>
          <summary>
            <strong class="mono">{c.case_id}</strong>
            <span class="badge {caseFailed(c) ? 'fail' : 'pass'}">{caseFailed(c) ? 'fail' : 'pass'}</span>
            <span class="muted">
              {c.country} · {c.language}
              {#if c.difficulty}· {c.difficulty}{/if}
              {#if c.source_class}· {c.source_class}{/if}
            </span>
            <span class="kpi-marks">
              routing {@render mark(c.routing_correct)}
              value {@render mark(c.value_correct)}
              date {@render mark(c.date_correct)}
              citation {@render mark(c.citation_correct)}
              supported {@render mark(c.supportedness)}
              retrieval {@render mark(c.retrieval_hit)}
              {#if c.hallucination}<span class="badge fail">hallucination</span>{/if}
            </span>
          </summary>
          <div class="case-body">
            <p class="muted">
              routing: expected <strong>{c.routing_expected}</strong> → actual
              <strong>{c.routing_actual ?? '—'}</strong>
              {#if c.model_target}· target <span class="mono">{c.model_target}</span>{/if}
              {#if c.confidence != null}· confidence {formatFixed(c.confidence, 2)}{/if}
              {#if c.latency_ms != null}· {c.latency_ms} ms{/if}
            </p>
            {#if c.error}<p class="error mono">{c.error}</p>{/if}
            {#if c.details}<pre class="mono">{JSON.stringify(c.details, null, 2)}</pre>{/if}
          </div>
        </details>
      {:else}
        <p class="muted">No {failuresOnly ? 'failing ' : ''}cases.</p>
      {/each}
    {/if}
  {/if}
</section>

<style>
  .eval {
    overflow: auto;
    display: flex;
    flex-direction: column;
    gap: 0.8rem;
    min-height: 0;
  }
  label {
    display: flex;
    flex-direction: column;
    gap: 0.25rem;
    color: var(--muted);
  }
  label input {
    width: 100%;
  }
  label.inline {
    display: inline-flex;
    flex-direction: row;
    align-items: center;
    gap: 0.35rem;
    font-size: 0.8rem;
    font-weight: 400;
    margin-left: 0.8rem;
  }
  label.inline input {
    width: auto;
  }
  .runs tbody tr {
    cursor: pointer;
  }
  .stat.headline {
    max-width: 22rem;
  }
  .runs tbody tr:hover {
    background: var(--panel-2);
  }
  .runs tbody tr.selected {
    background: var(--accent-soft);
  }
  .tick.ok {
    color: var(--ok);
  }
  .tick.bad {
    color: var(--err);
    font-weight: 700;
  }
  .kpi-marks {
    display: inline-flex;
    gap: 0.5rem;
    align-items: baseline;
    color: var(--muted);
    font-size: 0.85em;
  }
  details {
    border-top: 1px solid var(--border);
    padding: 0.5rem 0;
  }
  summary {
    cursor: pointer;
    display: flex;
    gap: 0.5rem;
    align-items: baseline;
    flex-wrap: wrap;
  }
  .case-body {
    padding: 0.4rem 0 0 1rem;
  }
  pre {
    background: var(--panel-2);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 0.6rem;
    overflow: auto;
    max-height: 24rem;
    white-space: pre-wrap;
  }
</style>
