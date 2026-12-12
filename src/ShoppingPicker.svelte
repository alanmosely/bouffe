<script lang="ts">
  export let current, choices, replacingItems, pickIds, busy, act, saveItems;
  import { title } from "./recipe";
</script>

<p><b>{title(current)}</b> · {choices[0]?.portion}</p>
{#if replacingItems}<p class="timing">
    This replaces the items for this recipe. Already bought items stay ticked if
    the quantity is unchanged.
  </p>{/if}
<div class="line">
  <b>{pickIds.length} of {choices.length} selected</b>
  <button
    class="plain"
    on:click={() =>
      (pickIds =
        pickIds.length === choices.length ? [] : choices.map((i) => i.id))}
    >{pickIds.length === choices.length ? "Select none" : "Select all"}</button
  >
</div>
{#each choices as choice}
  <label class="ing pickLine"
    ><input type="checkbox" bind:group={pickIds} value={choice.id} /><span
      >{choice.text}</span
    ></label
  >
{/each}
<div class="stickyBottom">
  <button
    class="primary wide"
    disabled={busy || !pickIds.length}
    on:click={() => act(saveItems)}
    >{replacingItems ? "Update list" : "Add selected items"} · {pickIds.length}</button
  >
</div>
