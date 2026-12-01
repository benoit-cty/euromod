<script>
  // Legislation: one text read article by article (InstrumentReader, when
  // opened from the Overview), search the library (ArticleSearch), and its status per
  // country with the technical statistics folded below (LibraryStatus).
  import ArticleSearch from './ArticleSearch.svelte';
  import LibraryStatus from './LibraryStatus.svelte';
  import InstrumentReader from './InstrumentReader.svelte';

  // dbUrl: the app's database, password masked; onchangedb switches the whole app.
  // instrumentId: the text open in the reader (from the Overview's library
  // list), above the search; closing it sets it back to null.
  let { dbUrl = '', onchangedb, instrumentId = $bindable(null) } = $props();

  let searchPart = $state(null);
  let statusPart = $state(null);

  // Target of the shell's Reload button while this tab is showing: stats plus
  // the current search, so results reflect a corpus that changed under us.
  export async function reload() {
    await statusPart?.loadStats();
    await searchPart?.rerun();
  }
</script>

<div class="db">
  {#if instrumentId}
    {#key instrumentId}<InstrumentReader {instrumentId} onclose={() => (instrumentId = null)} />{/key}
  {/if}
  <ArticleSearch bind:this={searchPart} />
  <LibraryStatus bind:this={statusPart} {dbUrl} {onchangedb} />
</div>

<style>
  .db {
    overflow: auto;
    display: flex;
    flex-direction: column;
    gap: 1rem;
    min-height: 0;
  }
</style>
