<script>
  // The confirmation before "Accept all checked": the assistant can be wrong,
  // and the person who accepts is accountable. `items` is the list as it was
  // when the button was pressed (null = closed), so what is confirmed is
  // exactly what is accepted.
  import Icon from '@shared/components/Icon.svelte';

  let { items = $bindable(null), onconfirm } = $props();

  let dialog = $state();
  const count = $derived(items?.length ?? 0);
  const changes = $derived(items?.filter((i) => i.routing !== 'unchanged').length ?? 0);

  $effect(() => {
    if (!dialog) return;
    if (items && !dialog.open) dialog.showModal();
    else if (!items && dialog.open) dialog.close();
  });

  function confirm() {
    const confirmed = items;
    items = null;
    onconfirm(confirmed);
  }
</script>

<!-- Escape closes it like Cancel; Cancel has the focus, so Enter accepts nothing. -->
<dialog
  bind:this={dialog}
  onclose={() => (items = null)}
  aria-labelledby="accept-all-title"
  aria-describedby="accept-all-text"
>
  <h2 id="accept-all-title">
    Accept {count === 1 ? 'this proposal' : `these ${count} proposals`}?
  </h2>
  <div id="accept-all-text">
    <p class="callout warn">
      <strong>The AI can make mistakes.</strong> Use this button only for parameters that a human has already reviewed.
    </p>
    <p>
      You are accountable for these decisions, not the AI assistant. Each one is recorded in the history under your
      name.
    </p>
    {#if changes}
      <p>
        <strong>{changes} of the {count}</strong>
        {changes === 1 ? 'is' : 'are'} not marked “No change”: check the proposed {changes === 1 ? 'value' : 'values'} again.
      </p>
    {/if}
  </div>
  <footer>
    <!-- svelte-ignore a11y_autofocus -->
    <button autofocus onclick={() => (items = null)}>Cancel</button>
    <button class="primary" onclick={confirm}>
      <Icon name="check" size={16} /> I have reviewed {count === 1 ? 'it' : 'them'}: accept {count}
    </button>
  </footer>
</dialog>

<style>
  dialog {
    width: min(520px, 94vw);
    padding: 1.1rem 1.2rem;
    border: 1px solid var(--border-strong);
    border-radius: var(--radius);
    background: var(--panel);
    color: var(--text);
    box-shadow: 0 8px 30px rgba(0, 0, 0, 0.3);
  }
  dialog::backdrop {
    background: rgba(0, 0, 0, 0.35);
  }
  h2 {
    margin: 0 0 0.8rem;
    font-size: 1.1rem;
  }
  p {
    margin: 0 0 0.8rem;
  }
  footer {
    display: flex;
    justify-content: flex-end;
    gap: 0.5rem;
    flex-wrap: wrap;
  }
</style>
