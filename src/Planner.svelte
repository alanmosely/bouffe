<script lang="ts">
  import { onMount, tick } from "svelte";
  import {
    Plus,
    ChevronLeft,
    ChevronRight,
    Pencil,
    Users,
    ShoppingBasket,
    ArrowLeft,
    Check,
    CalendarDays,
  } from "@lucide/svelte";
  import {
    iso,
    weekOf,
    dayName,
    dish,
    ideas,
    portions,
    weekPrefix,
    plannedItems,
    reactions,
    replaceWeek,
    type Plan,
    type Meal,
  } from "./planner";
  import { yieldInfo } from "./servings";
  import type { ShoppingState, ShoppingItem } from "./shopping";
  import Portions from "./Portions.svelte";
  export let api, navigate, openDinner;
  export let saved: any[];
  export let monday: string;
  let plan: Plan = { rev: -1, people: [], meals: [] },
    busy = false,
    error = "",
    mode = "week",
    name = "",
    likes = "",
    index = -1,
    query = "",
    person = "",
    only = false,
    tried = false,
    edit: Meal,
    shopping: ShoppingState,
    groups: { meal: Meal; items: ShoppingItem[] }[] = [],
    chosen: string[] = [],
    today = iso(new Date()),
    stale = false;
  $: days = weekOf(monday);
  $: menu = days.map((date) => ({
    date,
    m: plan.meals.find((m) => m.date === date),
  }));
  $: count = menu.filter((row) => row.m).length;
  $: recipes = new Map(saved.filter((d) => dish(d)).map((d) => [d.id, d]));
  $: changed = menu.some(
    ({ m }) =>
      m?.recipe &&
      (!recipes.has(m.recipe) ||
        (recipes.get(m.recipe)?.candidate.recipe.yield || null) !== m.source),
  );
  $: people = plan.people.filter((p) => !person || p.name === person);
  $: results =
    mode === "pick"
      ? ideas(saved, people, query).filter(
          (i) =>
            (!only || (!i.disliked && (i.ratings.length || i.hits.length))) &&
            (!tried || (!i.disliked && i.ratings.length === people.length)),
        )
      : [];
  $: foods = [...new Set(people.flatMap((p) => p.likes))].filter((f) =>
    f.toLowerCase().includes(query.trim().toLowerCase()),
  );
  $: existing =
    shopping?.items.filter((i) => i.id.startsWith(weekPrefix(monday))).length ||
    0;
  $: selected = recipes.get(edit?.recipe);
  function show(view: string) {
    mode = view;
    error = "";
    stale = false;
    tick().then(() => {
      window.scrollTo(0, 0);
      document
        .querySelector<HTMLElement>(".planner h1")
        ?.focus({ preventScroll: true });
    });
  }
  async function refresh() {
    if (busy || mode !== "week") return;
    try {
      const data: Plan = await api("planner");
      if (!busy && mode === "week" && data.rev > plan.rev) plan = data;
      if (error.startsWith("Waiting")) error = "";
    } catch {
      error = "Waiting for the cookbook. Check your connection.";
    }
  }
  onMount(() => {
    refresh();
    const id = setInterval(() => {
      if (!document.hidden) {
        today = iso(new Date());
        refresh();
      }
    }, 5000);
    return () => clearInterval(id);
  });
  function cancel() {
    show("week");
    refresh();
  }
  function changeWeek(delta: number) {
    monday = weekOf(delta ? monday : iso(new Date()), delta)[0];
    history.replaceState({ tab: "Plan" }, "", "/plan?week=" + monday);
  }
  async function commit(change: object) {
    if (busy) return;
    busy = true;
    error = "";
    try {
      plan = await api("planner", "PATCH", change);
      show("week");
    } catch (e) {
      error = e.message;
      stale = error.includes("another device");
      window.scrollTo(0, 0);
    } finally {
      busy = false;
    }
  }
  function profile(i = -1) {
    index = i;
    name = plan.people[i]?.name || "";
    likes = plan.people[i]?.likes.join("\n") || "";
    show("family");
  }
  function savePerson(remove = false) {
    const before = plan.people[index] ?? null;
    if (remove) {
      if (
        !confirm(
          "Remove " +
            plan.people[index].name +
            " and all their preferences and ratings?",
        )
      )
        return;
      commit({ kind: "profile", before, after: null });
    } else {
      const foods = likes
        .split("\n")
        .map((f) => f.trim())
        .filter(Boolean);
      if (
        !name.trim() ||
        plan.people.some(
          (p, i) =>
            i !== index && p.name.toLowerCase() === name.trim().toLowerCase(),
        )
      ) {
        error = "Choose a different name for each person.";
        return;
      }
      if (foods.length > 300 || foods.some((f) => f.length > 150)) {
        error = "Enter up to 300 foods, each up to 150 characters.";
        return;
      }
      commit({
        kind: "profile",
        before,
        after: { name: name.trim(), likes: foods },
      });
    }
  }
  function choose(date: string, m?: Meal) {
    query = "";
    person = "";
    only = false;
    tried = false;
    edit = m ? { ...m } : { date, note: "", original: 0, target: 0, batch: 1 };
    if (edit.recipe && !recipes.has(edit.recipe)) edit.recipe = null;
    if (
      edit.recipe &&
      edit.source !== (recipes.get(edit.recipe).candidate.recipe.yield || null)
    ) {
      pick(recipes.get(edit.recipe), edit.note);
      error = "The source yield changed. Check the new portions before saving.";
      return;
    }
    show(m ? "edit" : "pick");
  }
  function pick(d, food = "") {
    const source = d?.candidate.recipe.yield || null;
    const original = yieldInfo(source).base;
    edit = {
      date: edit.date,
      recipe: d?.id || null,
      note: food,
      source,
      original,
      target: original,
      batch: 1,
    };
    show("edit");
  }
  function saveMeal(remove = false) {
    commit({
      kind: "dinner",
      before: plan.meals.find((m) => m.date === edit.date) ?? null,
      after: remove ? null : { ...edit, note: edit.note.trim() },
    });
  }
  async function review() {
    busy = true;
    error = "";
    try {
      shopping = await api("shopping");
      groups = menu
        .filter((row) => row.m)
        .map(({ m }) => ({
          meal: m,
          items: m.recipe ? plannedItems(monday, m, recipes.get(m.recipe)) : [],
        }));
      chosen = groups.flatMap((g) => g.items.map((i) => i.id));
      show("review");
    } catch (e) {
      error = e.message;
    } finally {
      busy = false;
    }
  }
  async function send() {
    if (busy) return;
    busy = true;
    try {
      const included = groups
        .flatMap((g) => g.items)
        .filter((i) => chosen.includes(i.id));
      if (
        !included.length &&
        !confirm("Remove this week's ingredients from Shopping?")
      )
        return;
      await api("shopping", "PUT", {
        review: {
          week: monday,
          meals: groups.map((g) => g.meal),
          recipes: Object.fromEntries(
            groups
              .filter((g) => g.meal.recipe)
              .map((g) => [g.meal.recipe, recipes.get(g.meal.recipe).rev]),
          ),
        },
        rev: shopping.rev,
        items: replaceWeek(monday, shopping.items, included),
      });
      navigate("Shopping");
    } catch (e) {
      error = e.message;
      stale = true;
      window.scrollTo(0, 0);
    } finally {
      busy = false;
    }
  }
</script>

<div class="planner" class:narrow={mode !== "week"}>
  {#if mode !== "week"}<button class="plain" disabled={busy} on:click={cancel}
      ><ArrowLeft size={17} />Back to week</button
    >{/if}
  {#if error}<p role="alert">{error}</p>{/if}
  {#if stale}<button class="secondary" on:click={cancel}>Reload plan</button
    >{/if}
  {#if mode === "week"}
    <div class="heading">
      <h1 tabindex="-1">Meal plan</h1>
      <button class="plain" on:click={() => changeWeek(0)}>This week</button>
    </div>
    {#if plan.rev < 0}<p>Opening your plan…</p>
    {:else}
      <div class="layout">
        <section class="calendar">
          <div class="dates">
            <button aria-label="Previous week" on:click={() => changeWeek(-1)}
              ><ChevronLeft size={20} /></button
            >
            <h2>
              {dayName(monday, { day: "numeric", month: "short" })} – {dayName(
                days[6],
                { day: "numeric", month: "short", year: "numeric" },
              )}
            </h2>
            <button aria-label="Next week" on:click={() => changeWeek(1)}
              ><ChevronRight size={20} /></button
            >
          </div>
          {#each menu as { date, m }}
            {@const d = recipes.get(m?.recipe)}
            <div class="day" class:today={date === today}>
              <div class="date">
                <small>{dayName(date, { weekday: "short" })}</small><b
                  >{Number(date.slice(-2))}</b
                >
              </div>
              {#if m}
                <button
                  class="dinner"
                  on:click={() =>
                    d && (d.candidate.recipe.yield || null) === m.source
                      ? openDinner(d, m)
                      : choose(date, m)}
                >
                  {#if d?.photo}<img
                      src={"/api/assets/" + d.photo}
                      alt=""
                    />{/if}
                  <span
                    >{dish(d) || m.note || "Choose another recipe"}
                    {#if d}<small
                        >{portions(m)}{m.note ? " · " + m.note : ""}</small
                      >{/if}
                  </span>
                </button>
                <button
                  class="icon"
                  aria-label={"Edit " + dayName(date)}
                  on:click={() => choose(date, m)}><Pencil size={16} /></button
                >
              {:else}
                <button
                  class="add"
                  aria-label={"Add dinner for " + dayName(date)}
                  on:click={() => choose(date)}
                  ><Plus size={17} />{date === today
                    ? "Add tonight’s dinner"
                    : "Add dinner"}</button
                >
              {/if}
            </div>
          {/each}
        </section>
        <aside>
          <div class="panel">
            <h2><Users size={20} /> Family preferences</h2>
            {#each plan.people as p, i}
              <button class="person" on:click={() => profile(i)}
                ><b>{p.name}</b><small
                  >{p.likes.length} likes · {Object.keys(p.ratings || {})
                    .length} rated</small
                ><Pencil size={15} /></button
              >
            {/each}
            <button
              class="plain"
              disabled={plan.people.length >= 30}
              on:click={() => profile()}><Plus size={16} />Add person</button
            >
            <p>Choose a day to see recipes with familiar foods.</p>
          </div>
          <div class="panel">
            <h2><CalendarDays size={19} />{count} of 7 dinners</h2>
            <p>
              {changed
                ? "A recipe changed. Edit the affected dinner to check its portions."
                : "Review this week’s ingredients before adding them to your shared list."}
            </p>
            <button class="primary" disabled={busy || changed} on:click={review}
              ><ShoppingBasket size={18} />Shop this week</button
            >
          </div>
        </aside>
      </div>
    {/if}
  {:else if mode === "family"}
    <h1 tabindex="-1">{index < 0 ? "Add person" : "Family preferences"}</h1>
    <p>Shared with everyone paired to this cookbook.</p>
    <label>Name<input maxlength="60" bind:value={name} /></label>
    <label
      >Foods they like · one per line<textarea
        rows="11"
        bind:value={likes}
        placeholder={"Roast potatoes\nApple crumble"}
      ></textarea></label
    >
    {#if index >= 0 && Object.keys(plan.people[index].ratings || {}).length}
      <h2>Rated recipes</h2>
      {#each Object.entries(plan.people[index].ratings) as [key, rating]}
        <p>
          <b>{dish(recipes.get(key))}</b> · {reactions[
            rating.reaction
          ]}{rating.note ? " · " + rating.note : ""}
        </p>
      {/each}
    {/if}
    <div class="buttons">
      <button
        class="primary"
        on:click={() => savePerson()}
        disabled={busy || stale || !name.trim()}>Save preferences</button
      >
      {#if index >= 0}<button
          class="plain danger"
          disabled={busy || stale}
          on:click={() => savePerson(true)}>Remove person</button
        >{/if}
    </div>
  {:else if mode === "pick"}
    <h1 tabindex="-1">{dayName(edit.date)}</h1>
    <div class="tools">
      <input
        type="search"
        aria-label="Find dinner"
        placeholder="Search recipes or ingredients"
        bind:value={query}
      />
      <button
        class="secondary"
        on:click={() => pick(null, query.trim().slice(0, 200))}
        ><Plus size={16} />Write in a meal</button
      >
    </div>
    {#if plan.people.length}
      <div class="buttons">
        {#if plan.people.length > 1}<select
            aria-label="Suggestions for"
            bind:value={person}
            ><option value="">Everyone</option>{#each plan.people as p}<option
                value={p.name}>{p.name}</option
              >{/each}</select
          >{/if}
        <label class="check"
          ><input type="checkbox" bind:checked={only} />Only matches</label
        >
        <label class="check"
          ><input type="checkbox" bind:checked={tried} />{people.length > 1
            ? "Everyone liked it"
            : "Liked before"}</label
        >
      </div>
      {#if foods.length}
        <details>
          <summary>Family staples · {foods.length}</summary>
          <div class="foods">
            {#each foods as food}<button on:click={() => pick(null, food)}
                >{food}</button
              >{/each}
          </div>
        </details>
      {/if}
      <p>Ratings come first. Ingredient matches can suggest new dishes.</p>
    {/if}
    {#each results as { d, hits, ratings }}
      <button class="result" on:click={() => pick(d)}>
        <img
          src={d.photo ? "/api/assets/" + d.photo : "/bouffe.svg"}
          alt=""
          loading="lazy"
        />
        <span
          >{dish(d)}
          <small
            >{[d.candidate.recipe.total_time, d.candidate.recipe.yield]
              .filter(Boolean)
              .join(" · ")}</small
          >
          {#each ratings as r}<small
              class:danger={r.reaction === "disliked"}
              class="match"
              >{r.who} · {reactions[r.reaction]}{r.note
                ? " · " + r.note
                : ""}</small
            >{/each}
          {#each hits as hit}<small class="match"
              >{hit.who} likes {hit.food} · {hit.inTitle
                ? "title"
                : "ingredient"}</small
            >{/each}
        </span><ChevronRight size={17} />
      </button>
    {:else}<p>
        No matching recipes. Try another search or write in a meal.
      </p>{/each}
  {:else if mode === "edit"}
    <h1 tabindex="-1">{dayName(edit.date)}</h1>
    {#if selected}
      <h2>{dish(selected)}</h2>
      <Portions
        source={edit.source}
        bind:original={edit.original}
        bind:target={edit.target}
        bind:batch={edit.batch}
      />
    {/if}
    <label
      >{selected ? "Serving note (optional)" : "Dinner"}<input
        bind:value={edit.note}
        maxlength="200"
        placeholder={selected ? "e.g. Sauce on the side" : "e.g. Leftovers"}
      /></label
    >
    {#if !selected}<p>
        Write-in dinners have no ingredient list. Add groceries for these
        separately.
      </p>{/if}
    <div class="buttons">
      <button
        class="primary"
        disabled={busy ||
          stale ||
          (!selected && !edit.note.trim()) ||
          !!(
            edit.original &&
            (!Number.isInteger(edit.target) ||
              edit.target < 1 ||
              edit.target > 9999)
          )}
        on:click={() => saveMeal()}><Check size={16} />Save dinner</button
      >
      <button
        class="secondary"
        disabled={busy || stale}
        on:click={() => show("pick")}>Change meal</button
      >
      {#if plan.meals.some((m) => m.date === edit.date)}<button
          class="plain danger"
          disabled={busy || stale}
          on:click={() => saveMeal(true)}>Remove dinner</button
        >{/if}
    </div>
  {:else if mode === "review"}
    <h1 tabindex="-1">Shop this week</h1>
    <p>
      {existing
        ? "Saving replaces this week’s " +
          existing +
          " list entries, including edits. Identical checked items stay checked."
        : "Untick ingredients you already have."} Other weeks and separately added
      items stay on the list.
    </p>
    {#each groups as { meal, items }}
      <h2>
        {dayName(meal.date, { weekday: "short" })} · {dish(
          recipes.get(meal.recipe),
        ) || meal.note}
      </h2>
      {#if items.length}<p>
          {portions(meal)}{meal.note ? " · " + meal.note : ""}
        </p>{/if}
      {#each items as i}
        <label class="check"
          ><input
            type="checkbox"
            bind:group={chosen}
            value={i.id}
          />{i.text}</label
        >
      {:else}<p>Add groceries for this meal separately.</p>{/each}
    {:else}<p>No dinners planned for this week.</p>{/each}
    <div class="save">
      <button
        class="primary"
        disabled={busy || stale || (!existing && !chosen.length)}
        on:click={send}
        >{existing ? "Update shopping list" : "Add to shopping list"} · {chosen.length}</button
      >
    </div>
  {/if}
</div>

<style>
  .planner {
    margin: 36px auto 120px;
    max-width: 1020px;
    overflow-wrap: anywhere;
  }
  .narrow {
    max-width: 660px;
  }
  .heading,
  .dates,
  .buttons,
  .tools,
  .foods,
  .person,
  h2,
  .check {
    display: flex;
    gap: 12px;
    align-items: center;
  }
  .buttons,
  .foods,
  .tools {
    flex-wrap: wrap;
    margin: 14px 0;
  }
  .heading,
  .dates {
    justify-content: space-between;
  }
  h1 {
    margin: 14px 0 20px;
    font-size: clamp(30px, 4vw, 42px);
    outline: 0;
  }
  h2 {
    font-size: 22px;
    margin: 12px 0;
  }
  .narrow h2 {
    margin-top: 26px;
  }
  .layout {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(288px, 35%);
    gap: 24px;
    align-items: start;
  }
  .panel,
  .calendar {
    background: var(--paper);
    border: 1px solid var(--line);
    border-radius: 21px;
    overflow: hidden;
  }
  .panel {
    padding: 14px 20px 20px;
    margin-bottom: 16px;
  }
  .panel:last-child {
    background: #eef1e7;
    border-color: transparent;
  }
  .panel .primary {
    width: 100%;
    margin-top: 16px;
  }
  .person {
    justify-content: space-between;
    width: 100%;
    min-height: 48px;
    border-bottom: 1px solid var(--line);
  }
  .person small {
    margin-left: auto;
  }
  .panel .plain {
    margin: 8px 0;
  }
  .dates {
    padding: 10px;
    background: #eef1e7;
  }
  .dates h2 {
    font-size: 19px;
    text-align: center;
  }
  .dates button,
  .icon {
    min-width: 42px;
    min-height: 44px;
  }
  .day {
    display: flex;
    min-height: 77px;
    gap: 14px;
    align-items: center;
    padding: 7px 12px;
  }
  .day + .day,
  .result {
    border-top: 1px solid var(--line);
  }
  .date {
    min-width: 46px;
    text-align: center;
    padding: 6px 4px;
    border-radius: 14px;
  }
  .date b {
    font: 550 21px var(--serif);
  }
  .today .date {
    background: var(--rust);
    color: white;
  }
  .today .date small {
    color: white;
  }
  .date small {
    font-size: 11px;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    margin: 0;
  }
  .dinner,
  .add,
  .result {
    flex: 1;
    text-align: left;
    justify-content: flex-start;
    min-height: 56px;
    min-width: 0;
    font-size: 16px;
  }
  .result {
    width: 100%;
    padding: 12px 0;
  }
  .result span {
    flex: 1;
  }
  .result:hover,
  .dinner:hover,
  .add:hover {
    color: var(--rust);
  }
  img {
    width: 54px;
    height: 54px;
    object-fit: cover;
    border-radius: 12px;
  }
  .add,
  small,
  p {
    color: #5d6a61;
    font-size: 14px;
    font-weight: 450;
  }
  small {
    display: block;
    margin-top: 4px;
    font-size: 13px;
  }
  .match {
    color: var(--green);
    font-weight: 600;
  }
  .danger,
  [role="alert"] {
    color: var(--rust);
  }
  .planner label:not(.check) {
    display: block;
    margin: 18px 0;
    font-weight: 600;
  }
  .planner input:not([type="checkbox"]),
  textarea,
  select {
    display: block;
    width: 100%;
    margin-top: 6px;
    font-size: 16px;
    font-weight: 400;
  }
  .tools input[type="search"] {
    border: 1px solid var(--line);
    background: var(--paper);
    border-radius: 14px;
    padding: 12px;
    flex: 1 1 240px;
    margin: 0;
    min-width: 0;
  }
  select {
    width: auto;
    max-width: 100%;
  }
  .check,
  summary,
  .plain {
    min-height: 44px;
    cursor: pointer;
  }
  .check input {
    flex-shrink: 0;
  }
  details {
    margin: 14px 0;
    background: #eef1e7;
    padding: 0 14px;
    border-radius: 14px;
  }
  summary {
    padding: 12px 0;
    font-weight: 600;
  }
  .foods {
    padding-bottom: 14px;
    margin: 0;
    gap: 8px;
  }
  .foods button {
    background: white;
    border-radius: 18px;
    padding: 10px 12px;
  }
  .narrow p {
    margin: 10px 0 14px;
  }
  .save {
    position: sticky;
    bottom: 0;
    padding: 14px 0;
    background: var(--bg);
  }
  .save button {
    width: 100%;
  }
  @media (max-width: 900px) {
    .save {
      bottom: calc(64px + env(safe-area-inset-bottom));
    }
  }
  @media (max-width: 760px) {
    .planner {
      margin-top: 14px;
    }
    .layout {
      display: flex;
      flex-direction: column;
      align-items: stretch;
      gap: 16px;
    }
    .day {
      gap: 7px;
      min-height: 65px;
      padding: 4px 6px;
    }
    .dates {
      gap: 2px;
      padding: 4px;
    }
    .dates h2 {
      font-size: 17px;
    }
    .dinner {
      font-size: 14px;
    }
    .dinner img {
      width: 40px;
      height: 44px;
    }
    .heading .plain {
      font-size: 13px;
    }
  }
</style>
