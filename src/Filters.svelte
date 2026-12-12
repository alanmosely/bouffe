<script lang="ts">
  export let order,
    maxMinutes,
    cats,
    section,
    tags,
    filterTags,
    visible,
    reset,
    close;
</script>

<label
  >Sort by<select bind:value={order}
    >{#each ["Featured", "Newest", "A–Z", "Quickest"] as s}<option>{s}</option
      >{/each}</select
  ></label
>
<h3>Total time</h3>
<div class="pills">
  {#each [0, 15, 30, 45, 60] as limit}
    <button
      class:chosen={maxMinutes === limit}
      on:click={() => (maxMinutes = limit)}
      >{limit ? "≤ " + limit + " min" : "Any"}</button
    >
  {/each}
</div>
{#if maxMinutes}<small
    >Uses listed times. Recipes with missing totals or extra waits are excluded.</small
  >{/if}
<h3>Categories</h3>
<div class="pills">
  {#each cats as [Icon, t]}<button
      class:chosen={section === t}
      on:click={() => (section = t)}>{t}</button
    >{/each}
</div>
<h3>Ingredients, cuisines & methods</h3>
<div class="pills">
  {#each tags as tag}<button
      class:chosen={filterTags.includes(tag)}
      on:click={() =>
        (filterTags = filterTags.includes(tag)
          ? filterTags.filter((x) => x !== tag)
          : [...filterTags, tag])}>{tag}</button
    >{/each}
</div>
<div class="line stickyBottom">
  <button class="plain" on:click={reset}>Reset</button><button
    class="primary"
    on:click={close}
    >Show {visible.length}
    {visible.length === 1 ? "result" : "results"}</button
  >
</div>
