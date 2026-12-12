<script lang="ts">
  import { onMount } from "svelte";
  import {
    Heart,
    Smile,
    Frown,
    Users,
    ChevronDown,
    Check,
  } from "@lucide/svelte";
  import { reactions, type Reaction, type Plan, type Rating } from "./planner";
  export let recipe: string;
  export let api, navigate;
  const icons = { loved: Heart, again: Smile, disliked: Frown };
  const choices = Object.keys(reactions) as Reaction[];
  let state: Plan,
    error = "",
    busy = false,
    dirty = false,
    open = false,
    saved = false;
  $: rated = state?.people.filter((p) => p.ratings[recipe]) || [];
  let baseline: (Rating | null)[] = [];
  function accept(plan: Plan) {
    state = plan;
    baseline = plan.people.map((p) =>
      p.ratings[recipe] ? { ...p.ratings[recipe] } : null,
    );
  }
  async function load() {
    if (busy) return;
    busy = true;
    error = "";
    try {
      accept(await api("planner"));
      dirty = false;
      saved = false;
    } catch (e) {
      error = e.message;
    } finally {
      busy = false;
    }
  }
  onMount(() => {
    load();
  });
  function toggle() {
    open = !open;
    if (open && !dirty) load();
  }
  function pick(index: number, choice?: Reaction) {
    const ratings = state.people[index].ratings;
    if (choice)
      ratings[recipe] = { reaction: choice, note: ratings[recipe]?.note || "" };
    else delete ratings[recipe];
    state = { ...state };
    dirty = true;
    saved = false;
  }
  async function save() {
    if (busy) return;
    busy = true;
    error = "";
    try {
      const changes = state.people.flatMap((p, i) => {
        const before = baseline[i];
        const after = p.ratings[recipe] ?? null;
        return before?.reaction === after?.reaction &&
          before?.note === after?.note
          ? []
          : [{ person: p.name, before, after }];
      });
      accept(
        changes.length
          ? await api("planner", "PATCH", { kind: "ratings", recipe, changes })
          : await api("planner"),
      );
      saved = true;
      dirty = false;
    } catch (e) {
      error = e.message;
    } finally {
      busy = false;
    }
  }
</script>

<section class="family" aria-label="Family ratings">
  <button class="summary" aria-expanded={open} on:click={toggle}>
    <Users size={18} /><b>Family ratings</b><span
      >{dirty
        ? "Unsaved"
        : rated.length
          ? rated.length + " rated"
          : "Rate recipe"}</span
    ><ChevronDown size={17} />
  </button>
  {#if open}
    <div class="inside">
      {#if error}<p role="alert">{error}</p>
        <button class="plain" disabled={busy} on:click={load}
          >Reload saved ratings</button
        >{/if}
      {#if state?.people.length}
        <p>
          Shared with the household. These ratings guide dinner suggestions.
        </p>
        {#each state.people as p, i}
          {@const rating = p.ratings[recipe]}
          <fieldset disabled={busy}>
            <legend>{p.name}</legend>
            <div class="scale">
              {#each choices as choice}
                <button
                  class:chosen={rating?.reaction === choice}
                  aria-pressed={rating?.reaction === choice}
                  on:click={() => pick(i, choice)}
                >
                  <svelte:component this={icons[choice]} size={19} />{reactions[
                    choice
                  ]}
                </button>
              {/each}
            </div>
            {#if rating}
              <label
                >What worked for {p.name}? (optional)
                <input
                  maxlength="300"
                  placeholder="e.g. Sauce on the side"
                  value={rating.note}
                  on:input={(e) => {
                    state.people[i].ratings[recipe].note =
                      e.currentTarget.value;
                    dirty = true;
                    saved = false;
                  }}
                />
              </label>
              <button class="plain" on:click={() => pick(i)}
                >Clear rating</button
              >
            {/if}
          </fieldset>
        {/each}
        <div class="buttons">
          <button class="primary" on:click={save} disabled={!dirty || busy}
            ><Check size={16} />Save ratings</button
          >
          {#if dirty}<button class="plain" disabled={busy} on:click={load}
              >Cancel</button
            >{/if}
          {#if saved}<span role="status">Ratings saved</span>{/if}
        </div>
      {:else if state}
        <p>Add a person to your meal plan to rate this recipe.</p>
        <button class="secondary" on:click={() => navigate("Plan")}
          >Family preferences</button
        >
      {:else if busy}<p>Loading…</p>{/if}
    </div>
  {/if}
</section>

<style>
  .family {
    max-width: 720px;
    margin: 18px 0;
    border: 1px solid var(--line);
    border-radius: 16px;
    background: var(--paper);
  }
  .summary {
    width: 100%;
    min-height: 54px;
    text-align: left;
    justify-content: flex-start;
    padding: 10px 15px;
  }
  .summary span {
    margin-left: auto;
    color: var(--muted);
    font-size: 13px;
  }
  .inside {
    padding: 0 16px 18px;
  }
  p,
  label,
  .buttons span {
    font-size: 14px;
    color: var(--muted);
  }
  p {
    margin-bottom: 10px;
  }
  fieldset {
    border: 0;
    border-top: 1px solid var(--line);
    padding: 10px 0 0;
    min-width: 0;
    margin: 18px 0;
  }
  legend {
    font: 550 21px var(--serif);
    padding: 0 10px 0 0;
    overflow-wrap: anywhere;
    max-width: 100%;
  }
  .scale {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 7px;
  }
  .scale button {
    border: 1px solid var(--line);
    border-radius: 12px;
    min-height: 66px;
    flex-direction: column;
    gap: 5px;
    padding: 8px 3px;
    font-size: 13px;
  }
  .scale button.chosen {
    background: var(--green);
    color: white;
  }
  .scale button.chosen:last-child {
    background: var(--rust);
  }
  label {
    display: block;
    margin-top: 14px;
    overflow-wrap: anywhere;
  }
  input {
    display: block;
    width: 100%;
    font-size: 16px;
    margin-top: 6px;
  }
  .plain {
    min-height: 42px;
  }
  .buttons {
    display: flex;
    align-items: center;
    gap: 14px;
    flex-wrap: wrap;
  }
  [role="alert"] {
    color: var(--rust);
  }
  @media print {
    .family {
      display: none;
    }
  }
</style>
