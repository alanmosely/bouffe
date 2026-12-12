<script lang="ts">
  import { ArrowLeft, ArrowRight, X } from "@lucide/svelte";
  export let current,
    cooking,
    stage,
    allSteps,
    activeGroups,
    moveTo,
    focusDialog,
    checklist,
    sourceNotes;
  import CookTools from "./CookTools.svelte";
  import { title } from "./recipe";
</script>

<div
  class="cook"
  role="dialog"
  aria-modal="true"
  aria-label="Cooking view"
  use:focusDialog
>
  <div>
    <div class="line">
      <b>{title(current)}</b><button
        class="round"
        aria-label="Close cooking view"
        on:click={() => (cooking = false)}><X /></button
      >
    </div>
    <CookTools recipeId={current.id} step={allSteps[stage]} />
    <div class="progress">
      <div style:width={((stage + 1) / allSteps.length) * 100 + "%"}></div>
    </div>
    <section class="step">
      <div class="eyebrow">
        {#if current.candidate.recipe.alternative_methods}{activeGroups[0]
            .heading} ·
        {/if}Step {stage + 1} of {allSteps.length}
      </div>
      <p>{allSteps[stage]}</p>
    </section>
    <div class="line stepNav">
      <button
        class="plain"
        on:click={() => (document.querySelector(".cook").scrollTop = 0)}
        >Step {stage + 1}/{allSteps.length}</button
      ><button
        class="secondary"
        disabled={!stage}
        on:click={() => moveTo(stage - 1)}><ArrowLeft size={18} /> Back</button
      ><button
        class="primary"
        on:click={() => {
          if (stage + 1 === allSteps.length) {
            moveTo(0);
            cooking = false;
          } else moveTo(stage + 1);
        }}
        >{stage + 1 === allSteps.length ? "Finish" : "Next step"}<ArrowRight
          size={18}
        /></button
      >
    </div>
    {#if stage}<button class="plain restart" on:click={() => moveTo(0)}
        >Start from step 1</button
      >{/if}
    {@render checklist()}
    {@render sourceNotes()}
  </div>
</div>
