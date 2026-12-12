<script lang="ts">
  import {
    Link2,
    FileJson,
    PenLine,
    Copy,
    ArrowRight,
    Upload,
  } from "@lucide/svelte";
  export let mode,
    text,
    payload,
    promptText,
    editor,
    pinnedUrl,
    current,
    act,
    copy,
    busy,
    prepare,
    importJSON,
    uploads;
  function file(e) {
    return e.currentTarget.files[0];
  }
</script>

<div class="tabs">
  {#each [["URL", Link2], ["JSON", FileJson], ["Manual", PenLine]] as const as opt}<button
      class:chosen={mode === opt[0]}
      on:click={() => {
        if (opt[0] === "Manual") editor(pinnedUrl ? current : null);
        else mode = String(opt[0]);
      }}><svelte:component this={opt[1]} size={17} />{opt[0]}</button
    >{/each}
</div>
{#if mode === "URL"}
  <p>
    Paste a recipe link or a list of links. Take the prompt to your preferred
    AI, then bring the JSON back for review.
  </p>
  <textarea
    rows="3"
    aria-label="Recipe URLs"
    placeholder="https://…"
    bind:value={text}
    on:input={() => (promptText = "")}
  ></textarea>
  {#if promptText}
    <textarea id="prompt" readonly rows="5" value={promptText}></textarea>
    <div class="row">
      <button class="primary" on:click={() => act(() => copy(promptText))}
        ><Copy size={17} /> Copy prompt</button
      ><button class="secondary" on:click={() => (mode = "JSON")}
        >Paste JSON</button
      >
    </div>
  {:else}<button
      class="primary wide"
      disabled={!text.trim() || busy}
      on:click={() => act(prepare)}
      >{text.trim().split(/\s+/).length > 1 ? "Queue links" : "Create prompt"}
      <ArrowRight size={17} /></button
    >{/if}
{:else}
  <p>
    Paste the result from your AI or upload a Bouffe JSON file. You can check
    the details before saving.
  </p>
  <textarea
    rows="6"
    aria-label="Recipe JSON"
    placeholder="Paste recipe JSON"
    bind:value={payload}
  ></textarea>
  <label class="plain uploadFile"
    ><Upload size={16} /> Choose JSON file<input
      type="file"
      accept=".json"
      hidden
      on:change={async (e) => (payload = await file(e).text())}
    /></label
  >
  {@render uploads()}<button
    class="primary wide"
    disabled={!payload || busy}
    on:click={() => act(importJSON)}
    >Review import <ArrowRight size={17} /></button
  >
{/if}
