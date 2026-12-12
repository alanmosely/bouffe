<script lang="ts">
  import { onMount } from "svelte";
  import {
    ShoppingBasket,
    Check,
    Copy,
    Plus,
    Trash2,
    ChevronRight,
    Undo2,
    Pencil,
    ListChecks,
  } from "@lucide/svelte";
  import {
    itemId,
    listSections,
    copyList,
    grouped,
    type ShoppingState,
    type ShoppingItem,
  } from "./shopping";
  export let api, copy, go, navigate;
  export let saved: any[];
  let state: ShoppingState = { rev: -1, items: [] },
    busy = false,
    error = "",
    extra = "",
    filter = "",
    previous: ShoppingState = null,
    editing: ShoppingItem = null,
    entry = "",
    confirm = false;
  $: visible = state.items.filter(
    (i) => !filter || (filter === "extras" ? !i.recipe : i.recipe === filter),
  );
  $: pending = listSections(visible.filter((i) => !i.done));
  $: bought = grouped(visible.filter((i) => i.done));
  $: sources = [
    ...new Set(state.items.filter((i) => i.recipe).map((i) => i.recipe)),
  ];
  $: recipes = new Map(saved.map((d) => [d.id, d]));
  function title(id) {
    return recipes.get(id)?.candidate.recipe?.title || "Recipe";
  }
  function sizes(items, key) {
    return [
      ...new Set(items.filter((i) => i.recipe === key).map((i) => i.portion)),
    ].join(" / ");
  }
  async function load() {
    if (busy) return;
    try {
      const next = await api("shopping");
      if (!busy && next.rev > state.rev) {
        state = next;
        previous = null;
        editing = null;
        confirm = false;
        if (
          filter &&
          !state.items.some((i) => (i.recipe || "extras") === filter)
        )
          filter = "";
      }
      if (error.startsWith("Waiting")) error = "";
    } catch {
      error = "Waiting for the cookbook. Changes need a connection.";
    }
  }
  onMount(() => {
    load();
    const id = setInterval(() => {
      if (!document.hidden && !editing && !confirm) load();
    }, 5000);
    return () => clearInterval(id);
  });
  async function save(items: ShoppingItem[], undo = false) {
    if (busy) return false;
    busy = true;
    error = "";
    try {
      const old = state;
      state = await api("shopping", "PUT", { rev: old.rev, items });
      previous = undo ? null : old;
      editing = null;
      confirm = false;
      if (filter && !items.some((i) => (i.recipe || "extras") === filter))
        filter = "";
      return true;
    } catch (e) {
      error = e.message;
      return false;
    } finally {
      busy = false;
      if (error) await load();
    }
  }
  async function add() {
    const text = extra.trim();
    if (
      text &&
      (await save([{ text, id: itemId(), done: false }, ...state.items]))
    ) {
      extra = "";
      filter = "";
    }
  }
  function toggle(row) {
    save(
      state.items.map((i) =>
        row.items.includes(i) ? { ...i, done: !i.done } : i,
      ),
    );
  }
  function edit(i) {
    editing = i;
    entry = i.text;
  }
</script>

<div class="shopping">
  <div class="line">
    <h1>Shopping list</h1>
    {#if previous}<button
        class="plain"
        disabled={busy}
        on:click={() => save(previous.items, true)}
        ><Undo2 size={16} /> Undo</button
      >{/if}
  </div>
  <p class="muted">Shared with paired devices</p>
  {#if error}<p role="alert">{error}</p>{/if}
  <form class="quick" on:submit|preventDefault={add}>
    <input
      aria-label="Extra item"
      placeholder="Add an item…"
      required
      maxlength="500"
      bind:value={extra}
    />
    <button disabled={busy || state.rev < 0 || !extra.trim()} class="primary"
      ><Plus size={19} /> Add</button
    >
  </form>
  {#if state.rev < 0}<p>Opening the list…</p>
  {:else if !state.items.length}
    <div class="start">
      <ShoppingBasket size={42} strokeWidth={1.3} />
      <h2>What’s for dinner?</h2>
      <p>
        Choose servings in a recipe, then add the ingredients you need. You can
        also type an item above.
      </p>
      <button class="secondary" on:click={() => navigate("Cookbook")}
        >Browse recipes <ChevronRight size={16} /></button
      >
    </div>
  {:else}
    <label class="visuallyHidden" for="list-filter">Filter by recipe</label>
    <div class="actionsRow">
      <select
        id="list-filter"
        bind:value={filter}
        on:change={() => {
          confirm = false;
          editing = null;
        }}
      >
        <option value="">All items</option>
        {#each sources as key}<option value={key}
            >{title(key)} · {sizes(state.items, key)}</option
          >{/each}
        {#if state.items.some((i) => !i.recipe)}<option value="extras"
            >Extra items</option
          >{/if}
      </select>
      <button
        class="secondary"
        disabled={!pending.length}
        on:click={async () => {
          try {
            await copy(copyList(visible));
          } catch {
            error = "Clipboard unavailable. Use the browser’s copy command.";
          }
        }}><Copy size={16} /> Copy</button
      >
    </div>
    {#if filter && recipes.get(filter)}
      <button class="plain origin" on:click={() => go(recipes.get(filter))}
        >View {title(filter)} <ChevronRight size={16} /></button
      >
    {/if}
    <div class="progressRow">
      <ListChecks size={19} />
      {visible.filter((i) => !i.done).length} left · {visible.filter(
        (i) => i.done,
      ).length} bought
    </div>
    {#each pending as section}
      <section>
        <h3>{section.aisle}</h3>
        {#each section.rows as row (row.items[0].id)}{@render line(row)}{/each}
      </section>
    {:else}
      <div class="finished"><Check size={22} /> Everything’s ticked off.</div>
    {/each}
    {#if bought.length}
      <section>
        <h3>Bought</h3>
        {#each bought as row (row.items[0].id)}{@render line(row)}{/each}
      </section>
    {/if}
    <div class="clear">
      {#if confirm}
        <p>
          Remove {filter ? "these items" : "everything"} from the shared list?
        </p>
        <div class="row">
          <button class="secondary" on:click={() => (confirm = false)}
            >Cancel</button
          >
          <button
            class="primary"
            disabled={busy}
            on:click={() =>
              save(state.items.filter((i) => !visible.includes(i)))}
            >Remove items</button
          >
        </div>
      {:else}
        {#if bought.length}<button
            class="plain"
            disabled={busy}
            on:click={() =>
              save(state.items.filter((i) => !i.done || !visible.includes(i)))}
            >Clear bought</button
          >{/if}
        <button
          class="plain remove"
          disabled={busy}
          on:click={() => (confirm = true)}
          ><Trash2 size={16} />
          {filter ? "Remove selection" : "Clear list"}</button
        >
      {/if}
    </div>
  {/if}
</div>
{#snippet line(row)}
  <div class="product">
    <label>
      <input
        type="checkbox"
        checked={row.items[0].done}
        disabled={busy}
        on:change={() => toggle(row)}
      />
      <span class:done={row.items[0].done}>{row.label}</span>
    </label>
    {#if row.items.length === 1}<button
        class="round"
        aria-label={"Edit " + row.label}
        on:click={() => edit(row.items[0])}><Pencil size={15} /></button
      >{/if}
  </div>
  {#if row.items.length > 1}
    <details>
      <summary>Combined from {row.items.length} items</summary>
      {#each row.items as i}
        <button class="plain breakdown" on:click={() => edit(i)}
          ><Pencil size={14} />{i.text} · {i.recipe
            ? title(i.recipe)
            : "Extra"}</button
        >
      {/each}
    </details>
  {/if}
  {#if editing && row.items.includes(editing)}
    <form
      class="edit"
      on:submit|preventDefault={() =>
        save(
          state.items.map((i) =>
            i === editing ? { ...i, text: entry.trim() } : i,
          ),
        )}
    >
      <label
        >{editing.recipe
          ? title(editing.recipe) + " · " + editing.portion
          : "Extra item"}
        <textarea rows="2" required maxlength="20000" bind:value={entry}
        ></textarea>
      </label>
      <div class="row">
        <button
          type="button"
          class="plain remove"
          disabled={busy}
          on:click={() => save(state.items.filter((i) => i !== editing))}
          >Remove</button
        >
        <button type="button" class="plain" on:click={() => (editing = null)}
          >Cancel</button
        >
        <button class="primary" disabled={busy || !entry.trim()}>Save</button>
      </div>
    </form>
  {/if}
{/snippet}

<style>
  .shopping {
    max-width: 720px;
    margin: 38px auto 120px;
    overflow-wrap: anywhere;
  }
  h1 {
    font-size: clamp(30px, 6vw, 44px);
  }
  h2 {
    font-size: 29px;
  }
  h3 {
    font-size: 21px;
    font-family: var(--serif);
    margin: 23px 0 4px;
  }
  .muted {
    margin: 5px 0 18px;
    font-size: 14px;
  }
  .quick,
  .actionsRow,
  .progressRow,
  .finished,
  .clear,
  .product,
  .product label {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .quick,
  .actionsRow {
    margin-bottom: 12px;
  }
  .quick button,
  .actionsRow button {
    flex-shrink: 0;
  }
  .quick input,
  select {
    min-width: 0;
    flex: 1;
  }
  .progressRow {
    background: #eaf0e5;
    padding: 12px 15px;
    border-radius: 13px;
    font-weight: 600;
    margin: 16px 0 10px;
  }
  .finished {
    color: var(--green);
    margin: 30px auto;
    justify-content: center;
  }
  .clear {
    gap: 20px;
    justify-content: flex-end;
    flex-wrap: wrap;
    margin: 24px 0;
  }
  .product {
    border-bottom: 1px solid var(--line);
  }
  .product label {
    min-height: 56px;
    flex: 1;
    cursor: pointer;
    padding: 10px 0;
    line-height: 1.45;
  }
  .product button {
    border: 0;
    flex-shrink: 0;
    background: transparent;
  }
  details {
    margin: 6px 0 8px 31px;
    font-size: 14px;
    color: var(--muted);
  }
  .breakdown,
  .origin {
    text-align: left;
    height: auto;
    padding: 9px 0;
  }
  .origin {
    color: var(--green);
  }
  .edit {
    padding: 16px;
    border-radius: 16px;
    background: #eff1e9;
  }
  .edit .row {
    justify-content: space-between;
    margin-top: 8px;
  }
  .remove,
  [role="alert"] {
    color: var(--rust);
  }
  .start {
    text-align: center;
    background: var(--paper);
    border: 1px solid var(--line);
    border-radius: 20px;
    padding: 44px 20px;
    margin-top: 25px;
  }
  .start p {
    max-width: 380px;
    margin: 12px auto 22px;
    color: var(--muted);
    line-height: 1.5;
  }
  .start button {
    margin: auto;
  }
  .start h2 {
    margin-top: 12px;
  }
  .visuallyHidden {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
  }
  @media (max-width: 680px) {
    .shopping {
      margin-top: 24px;
    }
  }
  @media print {
    button,
    form,
    .actionsRow,
    .muted,
    .clear {
      display: none;
    }
  }
</style>
