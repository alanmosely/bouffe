<script lang="ts">
  import { Plus, Minus, RotateCcw } from "@lucide/svelte";
  import { yieldInfo, formatAmount } from "./servings";
  export let source: string;
  export let original: number;
  export let target: number;
  export let batch: number;
  let editing = false;
  $: info = yieldInfo(source);
  $: valid = Number.isInteger(original) && original > 0 && original <= 9999;
  $: changed = valid ? target !== original : batch !== 1;
  $: amount = valid ? target : batch;
  function step(delta: number) {
    if (valid)
      target = Math.min(9999, Math.max(1, (target || original) + delta));
    else batch = Math.min(100, Math.max(0.5, (batch || 1) + delta / 2));
  }
  function reset() {
    original = info.base;
    target = original;
    batch = 1;
    editing = false;
  }
</script>

<section class="portions" aria-label="Adjust quantities">
  <div class="portionRow">
    <div>
      <b>{valid ? info.label : "Batches"}</b>
      <button
        class="portionBase"
        on:click={() => (editing = !editing)}
        aria-expanded={editing}
      >
        {valid ? "Based on " + original : "Set servings"}
      </button>
    </div>
    <div class="stepper">
      <button
        aria-label={valid ? "Decrease servings" : "Decrease batches"}
        disabled={amount <= (valid ? 1 : 0.5)}
        on:click={() => step(-1)}><Minus size={18} /></button
      >
      {#if valid}
        <input
          aria-label="Desired servings"
          bind:value={target}
          type="number"
          min="1"
          max="9999"
          inputmode="numeric"
          on:focus={(e) => e.currentTarget.select()}
          on:blur={() => {
            if (!Number.isInteger(target) || target < 1 || target > 9999)
              target = original;
          }}
        />
      {:else}
        <span aria-live="polite">{formatAmount(batch)}×</span>
      {/if}
      <button
        aria-label={valid ? "Increase servings" : "Increase batches"}
        disabled={amount >= (valid ? 9999 : 100)}
        on:click={() => step(1)}><Plus size={18} /></button
      >
    </div>
  </div>
  {#if editing}
    <div class="portionEdit">
      <p>
        {source
          ? "Source yield · " + source
          : "The recipe has no stated yield."} Enter how many servings the original
        quantities make.
      </p>
      <label
        >Original servings<input
          type="number"
          min="1"
          max="9999"
          inputmode="numeric"
          value={original || ""}
          on:input={(e) => {
            let n = e.currentTarget.valueAsNumber;
            if (Number.isInteger(n) && n > 0 && n <= 9999) {
              original = n;
              target = n;
              batch = 1;
            } else {
              original = 0;
              target = 0;
            }
          }}
        /></label
      >
      <button class="plain" on:click={() => (editing = false)}>Done</button>
    </div>
  {:else if info.range && !changed}
    <small
      >Source range · {source}. Tap “Based on” to change the starting count.</small
    >
  {/if}
  {#if changed || info.base !== original}
    <div class="portionHint">
      <small aria-live="polite"
        >{valid && (!Number.isInteger(target) || target < 1 || target > 9999)
          ? "Enter a whole number from 1 to 9999."
          : "Ingredient list adjusted. Instructions and notes keep the original amounts."}</small
      >
      <button class="plain" aria-label="Reset servings" on:click={reset}
        ><RotateCcw size={14} /> Reset</button
      >
    </div>
  {/if}
</section>

<style>
  .portions {
    margin: 4px 0 12px;
    padding: 12px 14px;
    background: #eef1e7;
    border-radius: 16px;
    color: var(--ink);
  }
  .portionRow,
  .portionHint,
  .portionEdit label,
  .stepper {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .portionBase {
    background: transparent;
    padding: 0;
    text-decoration: underline;
    text-underline-offset: 3px;
    font-size: 13px;
    min-height: 26px;
    color: var(--green);
    border: none;
  }
  b {
    font-size: 16px;
    display: block;
  }
  small,
  .portionEdit p {
    display: block;
    font-size: 13px;
    line-height: 1.46;
    color: #495e50;
    margin: 7px 0 2px;
  }
  .portionHint {
    border-top: 1px solid #d9dfd1;
    margin-top: 7px;
  }
  .portionHint button {
    flex-shrink: 0;
    font-size: 13px;
  }
  .stepper {
    gap: 0;
    border: 1px solid #d5decf;
    background: var(--paper);
    border-radius: 24px;
  }
  .stepper button {
    height: 44px;
    width: 44px;
    flex-shrink: 0;
    background: transparent;
    border: 0;
    justify-content: center;
    padding: 0;
    border-radius: 50%;
  }
  .stepper button:last-child {
    background: var(--green);
    color: white;
  }
  .stepper button:disabled {
    opacity: 0.42;
  }
  .stepper span,
  .portions input {
    font-size: 18px;
    font-weight: 650;
    max-width: 60px;
    padding: 5px 0;
    appearance: textfield;
    text-align: center;
    line-height: 1.2;
    border: 0;
    border-radius: 5px;
    background: var(--paper);
    font-variant-numeric: tabular-nums;
  }
  .stepper span,
  .stepper input[type="number"] {
    width: 48px;
    min-height: 38px;
    padding: 0 2px;
  }
  .portions input::-webkit-inner-spin-button,
  .portions input::-webkit-outer-spin-button {
    appearance: none;
    margin: 0;
  }
  .portions input:focus-visible {
    outline: 2px solid var(--green);
  }
  .portionEdit label {
    font-size: 14px;
    margin-top: 9px;
  }
  .portionEdit button {
    margin: 2px auto 0;
  }
  @media (max-width: 360px) {
    .portions {
      padding: 10px;
    }
    .stepper button {
      width: 39px;
    }
    .portions input {
      max-width: 48px;
    }
  }
  @media print {
    .portions {
      padding: 0;
    }
    .portions button,
    .portionEdit,
    .portionHint {
      display: none;
    }
    .stepper {
      border: 0;
    }
  }
</style>
