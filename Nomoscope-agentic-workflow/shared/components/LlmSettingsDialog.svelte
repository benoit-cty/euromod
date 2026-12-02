<script>
  // The LLM settings, changed while everything runs (llm_settings.rs, ops.set_llm_settings):
  // the model of each role, the models the pickers offer, and the address and routing of
  // an OpenAI-compatible endpoint. Never a key (ADR 0004): keys stay in the worker's .env,
  // and an endpoint whose key is there keeps the .env's address. An empty field goes back
  // to what the worker's .env says, shown as its placeholder. A save applies to every
  // analyst's next job, within a second; jobs already running keep their settings.
  import Icon from './Icon.svelte';
  import { worker } from '../lib/worker.svelte.js';
  import {
    ENDPOINT_FIELDS,
    OFFERED,
    ROLES,
    changes,
    endpointKey,
    endpointNameProblem,
    endpointNames,
    overrideMap,
    valueProblem,
  } from '../lib/llmSettings.js';

  // load(): llm_settings; save(changes): set_llm_settings
  let { open = $bindable(false), load, save } = $props();

  let dialog = $state();
  let data = $state(null);
  let saved = $state({});
  let draft = $state({});
  let added = $state([]); // endpoints added in this sitting, before they hold a value
  let newName = $state('');
  let loading = $state(false);
  let saving = $state(false);
  let error = $state('');
  let notice = $state('');

  const doc = $derived(data?.worker?.llm_settings ?? null);
  const file = $derived(doc?.file ?? {});
  const keyed = $derived(doc?.keyed_endpoints ?? []);
  const ignored = $derived(doc?.ignored ?? {});
  const problems = $derived((data?.models ?? []).filter((m) => m.problem));
  const endpoints = $derived([...new Set([...endpointNames(file, saved, draft), ...added])].sort());
  const pending = $derived(changes(saved, draft));
  const pendingCount = $derived(Object.keys(pending).length);
  const invalid = $derived(Object.keys(draft).filter((k) => valueProblem(k, draft[k])));
  const nameProblem = $derived(newName ? endpointNameProblem(newName.trim(), endpoints) : '');

  $effect(() => {
    if (!dialog) return;
    if (open && !dialog.open) {
      dialog.showModal();
      refresh();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  });

  async function refresh() {
    loading = true;
    error = '';
    try {
      data = await load();
      saved = overrideMap(data.overrides);
      draft = { ...saved };
      added = [];
    } catch (e) {
      error = String(e);
    } finally {
      loading = false;
    }
  }

  async function submit() {
    saving = true;
    error = '';
    notice = '';
    try {
      await save(pending);
      notice =
        'Saved. The worker applies it to the next job within a second; jobs already running keep their settings.';
      // Give the worker a poll to republish, then show what it made of it.
      setTimeout(() => {
        worker.refresh();
        if (open) refresh();
      }, 1500);
      await refresh();
    } catch (e) {
      error = String(e);
    } finally {
      saving = false;
    }
  }

  function addEndpoint() {
    const name = newName.trim();
    if (!name || endpointNameProblem(name, endpoints)) return;
    added = [...added, name];
    newName = '';
  }

  function removeEndpoint(name) {
    for (const f of ENDPOINT_FIELDS) draft[endpointKey(name, f.suffix)] = '';
    added = added.filter((n) => n !== name);
  }

  function fromFile(key, fallback = 'not set') {
    return file[key] ? `worker's .env: ${file[key]}` : `worker's .env: ${fallback}`;
  }

  function close() {
    open = false;
  }
</script>

<dialog bind:this={dialog} class="llm-settings" onclose={() => (open = false)} aria-labelledby="llm-settings-title">
  <header>
    <h2 id="llm-settings-title"><Icon name="settings" size={18} /> LLM settings</h2>
    <button class="ghost" onclick={close} title="Close"><Icon name="x" size={16} /></button>
  </header>

  <div class="body">
    <p class="muted small">
      Applies to everyone’s next job, without restarting anything. An empty field uses the worker’s .env (shown in
      grey). API keys are not set here: they stay in the worker’s .env.
    </p>

    {#if error}<p class="callout err">{error}</p>{/if}
    {#if notice}<p class="callout ok">{notice}</p>{/if}
    {#if data && !doc}
      <p class="callout warn">
        No worker has published its settings yet, so the .env values are not shown. Your changes apply once a worker
        starts.
      </p>
    {:else if doc && data?.worker && !data.worker.alive}
      <p class="callout warn">The worker is offline: your changes apply when it is back.</p>
    {/if}
    {#each Object.entries(ignored) as [key, why] (key)}
      <p class="callout warn"><span class="mono">{key}</span> is not applied: {why}.</p>
    {/each}

    {#if loading && !data}
      <p class="muted"><span class="spinner"></span> Loading…</p>
    {:else if data}
      <section>
        <h3>Models</h3>
        <datalist id="llm-settings-models">
          {#each data.models as m (m.model)}<option value={m.model}></option>{/each}
        </datalist>
        <div class="grid">
          {#each ROLES as role (role.key)}
            <label class="field" title={role.hint}>
              <span>{role.label}</span>
              <input
                class="mono"
                list="llm-settings-models"
                bind:value={draft[role.key]}
                placeholder={fromFile(role.key, role.fallback)}
                class:bad={valueProblem(role.key, draft[role.key])}
              />
              <small class="muted">{role.hint}</small>
              {#if valueProblem(role.key, draft[role.key])}
                <small class="err-text">{valueProblem(role.key, draft[role.key])}</small>
              {/if}
            </label>
          {/each}
          <label class="field wide">
            <span>Offered in the pickers, after the default model</span>
            <textarea
              class="mono"
              rows="4"
              bind:value={draft[OFFERED]}
              placeholder={(file[OFFERED] ?? '').split(',').filter(Boolean).join('\n') ||
                "worker's .env: none besides the default model"}
              class:bad={valueProblem(OFFERED, draft[OFFERED])}></textarea>
            <small class="muted">
              One per line, as &lt;provider&gt;/&lt;model&gt;: jrc/gpt-6.1-sol, local/llama-4-scout.
            </small>
            {#if valueProblem(OFFERED, draft[OFFERED])}
              <small class="err-text">{valueProblem(OFFERED, draft[OFFERED])}</small>
            {/if}
          </label>
        </div>
        {#if problems.length}
          <div class="callout warn small">
            <strong>Models the worker cannot call now</strong>
            <ul>
              {#each problems as m (m.model)}
                <li><span class="mono">{m.model}</span>: {m.problem}</li>
              {/each}
            </ul>
            A missing key is added to the worker’s .env by whoever runs it.
          </div>
        {/if}
      </section>

      <section>
        <h3>Endpoints</h3>
        <p class="muted small">
          An OpenAI-compatible server (a gateway, vLLM, Ollama) named <span class="mono">&lt;name&gt;/</span>, so its
          models are <span class="mono">&lt;name&gt;/&lt;model&gt;</span>. An endpoint whose key is in the worker’s .env
          keeps the .env’s address.
        </p>
        {#each endpoints as name (name)}
          <div class="endpoint">
            <div class="row between">
              <strong class="mono">{name}/</strong>
              <span class="row">
                {#if keyed.includes(name)}<span class="badge info" title="Its API key is in the worker’s .env">
                    key in .env
                  </span>{/if}
                <button class="ghost small" onclick={() => removeEndpoint(name)} title="Clear what the app set here">
                  Clear app settings
                </button>
              </span>
            </div>
            <div class="grid three">
              {#each ENDPOINT_FIELDS as f (f.suffix)}
                {@const key = endpointKey(name, f.suffix)}
                {@const locked = f.suffix === 'BASE_URL' && keyed.includes(name)}
                <label class="field">
                  <span>{f.label}</span>
                  <input
                    class="mono"
                    bind:value={draft[key]}
                    disabled={locked && !draft[key]}
                    title={locked ? 'Its key is in the worker’s .env, so is its address: change it there.' : key}
                    placeholder={file[key] ? `worker's .env: ${file[key]}` : f.placeholder}
                    class:bad={valueProblem(key, draft[key])}
                  />
                  {#if valueProblem(key, draft[key])}
                    <small class="err-text">{valueProblem(key, draft[key])}</small>
                  {/if}
                </label>
              {/each}
            </div>
          </div>
        {:else}
          <p class="muted small">No endpoint declared.</p>
        {/each}
        <div class="row bottom">
          <label class="field">
            <span>New endpoint</span>
            <input
              class="mono"
              bind:value={newName}
              placeholder="local"
              onkeydown={(e) => e.key === 'Enter' && addEndpoint()}
            />
          </label>
          <button onclick={addEndpoint} disabled={!newName.trim() || !!nameProblem}>
            <Icon name="plus" size={14} /> Add
          </button>
          {#if nameProblem}<small class="err-text">{nameProblem}</small>{/if}
        </div>
      </section>

      {#if data.changes.length}
        <details class="more">
          <summary>Recent changes</summary>
          <table class="small">
            <thead><tr><th>When</th><th>Who</th><th>Setting</th><th>From</th><th>To</th></tr></thead>
            <tbody>
              {#each data.changes as c, i (i)}
                <tr>
                  <td>{c.changed_at.slice(0, 16)}</td>
                  <td>{c.changed_by}</td>
                  <td class="mono">{c.key}</td>
                  <td class="mono">{c.old_value ?? '.env'}</td>
                  <td class="mono">{c.new_value ?? '.env'}</td>
                </tr>
              {/each}
            </tbody>
          </table>
        </details>
      {/if}
    {/if}
  </div>

  <footer class="row between">
    <span class="muted small">
      {pendingCount ? `${pendingCount} change(s) not saved` : 'No unsaved change'}
    </span>
    <span class="row">
      <button onclick={refresh} disabled={loading || saving} title="Reload, discarding unsaved changes">
        <Icon name="refresh" size={14} /> Reload
      </button>
      <button onclick={close}>Close</button>
      <button class="primary" onclick={submit} disabled={!pendingCount || invalid.length > 0 || saving}>
        {saving ? 'Saving…' : 'Save'}
      </button>
    </span>
  </footer>
</dialog>

<style>
  .llm-settings {
    width: min(860px, 94vw);
    max-height: 90vh;
    padding: 0;
    border: 1px solid var(--border-strong);
    border-radius: var(--radius);
    background: var(--panel);
    color: var(--text);
    box-shadow: 0 8px 30px rgba(0, 0, 0, 0.3);
  }
  .llm-settings[open] {
    display: flex;
    flex-direction: column;
  }
  .llm-settings::backdrop {
    background: rgba(0, 0, 0, 0.35);
  }
  header,
  footer {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0.6rem 1rem;
    background: var(--header-bg);
  }
  header {
    border-bottom: 1px solid var(--border);
  }
  footer {
    border-top: 1px solid var(--border);
  }
  h2 {
    display: flex;
    align-items: center;
    gap: 0.4rem;
    margin: 0;
    font-size: 1.05rem;
  }
  h3 {
    margin: 0.8rem 0 0.4rem;
    font-size: 0.95rem;
  }
  .body {
    overflow: auto;
    padding: 0.4rem 1rem 1rem;
  }
  .grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.6rem 1rem;
  }
  .grid.three {
    grid-template-columns: 2fr 1.5fr 0.6fr;
  }
  .field {
    display: flex;
    flex-direction: column;
    gap: 0.2rem;
    font-size: 0.85rem;
    font-weight: 600;
  }
  .field small {
    font-weight: normal;
  }
  .field.wide {
    grid-column: 1 / -1;
  }
  .field input::placeholder,
  .field textarea::placeholder {
    color: var(--muted);
    opacity: 0.8;
  }
  .bad {
    border-color: var(--err);
  }
  .err-text {
    color: var(--err);
  }
  .endpoint {
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 0.5rem 0.7rem;
    margin-bottom: 0.6rem;
    background: var(--panel-2);
  }
  .callout ul {
    margin: 0.3rem 0;
    padding-left: 1.2rem;
  }
  button.small {
    font-size: 0.8rem;
    padding: 0.15rem 0.5rem;
  }
</style>
