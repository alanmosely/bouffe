<script lang="ts">
  import { ShoppingBasket } from "@lucide/svelte";
  export let current,
    checked,
    review,
    cooking,
    busy,
    original,
    target,
    batch,
    factor,
    tickItem,
    act,
    chooseItems;
  import Portions from "./Portions.svelte";
  import { ingredientText, isPerItem } from "./servings";
  $: rec = current.candidate.recipe;
</script>

<div class="line">
  <h2>Ingredients</h2>
  {#if checked.length}<button
      class="plain"
      on:click={() => {
        checked = [];
        try {
          localStorage.removeItem("ticks-" + current.id);
        } catch {}
      }}>Clear ticks</button
    >{/if}
</div>
{#if !review && rec.ingredients.length}
  {#key current.id}<Portions
      source={rec.yield}
      bind:original
      bind:target
      bind:batch
    />{/key}
  {#if !cooking}<button
      class="secondary addShopping"
      disabled={busy}
      on:click={() => act(chooseItems)}
      ><ShoppingBasket size={18} /> Add to shopping list</button
    >{/if}
{/if}
{#each rec.ingredients as g, j}{#if g.heading}<h3>{g.heading}</h3>{/if}
  {#if factor !== 1 && isPerItem(g.heading)}<small
      >Quantities per item stay the same.</small
    >{/if}
  {#each g.items as item, i}{@const k = j + "-" + i}<label
      class="ing"
      class:done={checked.includes(k)}
      ><input
        type="checkbox"
        checked={checked.includes(k)}
        on:change={() => tickItem(k)}
      /><span>{ingredientText(item, isPerItem(g.heading) ? 1 : factor)}</span
      ></label
    >{/each}{/each}
