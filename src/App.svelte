<script lang="ts">
  import { onMount, tick } from "svelte";
  import { filterRecipes, type SearchInfo } from "./library";
  import {
    title,
    source,
    scaledYield,
    blank,
    matching,
    normal,
    snapshotOriginal,
    differences,
  } from "./recipe";
  import RecipeHeader from "./RecipeHeader.svelte";
  import Cookbook from "./Cookbook.svelte";
  import IngredientList from "./IngredientList.svelte";
  import CookingView from "./CookingView.svelte";
  import RecipeEditor from "./RecipeEditor.svelte";
  import AddRecipe from "./AddRecipe.svelte";
  import Settings from "./Settings.svelte";
  import Ask from "./Ask.svelte";
  import HistoryPanel from "./HistoryPanel.svelte";
  import Filters from "./Filters.svelte";
  import ShoppingPicker from "./ShoppingPicker.svelte";

  import Shopping from "./Shopping.svelte";
  import Planner from "./Planner.svelte";
  import Ratings from "./Ratings.svelte";
  import { iso, weekOf } from "./planner";
  import { CalendarDays } from "@lucide/svelte";
  let monday = weekOf(iso(new Date()))[0];
  let unavailable = false;
  let pairingInput = "";
  async function restoreVersion(rev: number) {
    const d = await api("history/" + current.id + "/restore/" + rev, "POST", {
      rev: current.rev,
    });
    await reload();
    route();
    msg("Restored " + title(d) + ". You can undo this in history.");
  }
  function focusDialog(node: HTMLElement) {
    const prior = document.activeElement as HTMLElement;
    tick().then(() =>
      node
        .querySelector<HTMLElement>('button[aria-label^="Close"]')
        ?.focus({ preventScroll: true }),
    );
    return {
      destroy() {
        if (prior?.isConnected) prior.focus({ preventScroll: true });
      },
    };
  }
  import {
    recipeItems,
    itemId,
    type ShoppingItem,
    type ShoppingState,
  } from "./shopping";
  import { ShoppingBasket } from "@lucide/svelte";
  let shoppingState: ShoppingState,
    choices: ShoppingItem[] = [],
    pickIds: string[] = [],
    replacingItems = false;
  async function chooseItems() {
    const d = current;
    const portion = scaledYield(rec, original, target, factor) || "1 batch";
    const items = recipeItems(d, factor, portion);
    const state: ShoppingState = await api("shopping");
    if (current?.id !== d.id) return;
    shoppingState = state;
    choices = items;
    replacingItems = state.items.some(
      (i) => i.recipe === d.id && !i.id.startsWith("plan_"),
    );
    pickIds = choices.map((i) => i.id);
    open("pick");
  }
  async function saveItems() {
    const incoming = choices
      .filter((i) => pickIds.includes(i.id))
      .map((i) => ({ ...i, done: false }));
    if (!incoming.length) return;
    const retained = shoppingState.items.filter(
      (i) => i.recipe !== current.id || i.id.startsWith("plan_"),
    );
    const old = shoppingState.items.filter(
      (i) => i.recipe === current.id && i.done && !i.id.startsWith("plan_"),
    );
    for (const item of incoming) {
      const same = old.findIndex((i) => i.text === item.text);
      if (same !== -1) {
        item.done = true;
        old.splice(same, 1);
      }
    }
    try {
      await api("shopping", "PUT", {
        rev: shoppingState.rev,
        items: [...retained, ...incoming],
      });
    } catch (e) {
      const latest = await api("shopping");
      if (latest.rev !== shoppingState.rev) {
        shoppingState = latest;
        replacingItems = latest.items.some(
          (i) => i.recipe === current.id && !i.id.startsWith("plan_"),
        );
        throw Error(
          "The list changed elsewhere. Your selection is still here. Review and confirm it again.",
        );
      }
      throw e;
    }
    close();
    navigate("Shopping");
    msg(
      replacingItems
        ? "Updated the shopping list"
        : "Added to the shopping list",
    );
  }
  import { yieldInfo } from "./servings";
  let original = 0,
    target = 0,
    batch = 1;
  function restorePortions(d) {
    const source = d.candidate.recipe?.yield;
    original = yieldInfo(source).base;
    target = original;
    batch = 1;
    try {
      const state = JSON.parse(
        localStorage.getItem("portions-" + d.id) || "null",
      );
      if (
        state &&
        state.source === source &&
        [state.original, state.target].every(
          (n) => Number.isInteger(n) && n >= 0 && n <= 9999,
        ) &&
        state.batch >= 0.5 &&
        state.batch <= 100
      ) {
        original = state.original;
        target = state.target;
        batch = state.batch;
      }
    } catch {}
  }
  $: factor =
    original > 0
      ? Number.isInteger(target) && target > 0 && target <= 9999
        ? target / original
        : 1
      : batch;
  $: if (current?.status === "saved" && rec && (target > 0 || !original)) {
    try {
      localStorage.setItem(
        "portions-" + current.id,
        JSON.stringify({ source: rec.yield, original, target, batch }),
      );
    } catch {}
  }
  let searchInfo: SearchInfo = {},
    maxMinutes = 0,
    methodIndex = 0;
  function moveTo(step: number) {
    stage = step;
    try {
      localStorage.setItem(
        "step-" + current.id,
        JSON.stringify([step, allSteps[step], methodIndex]),
      );
    } catch {
      msg("This step will only be remembered while this page is open.");
    }
    document.querySelector(".cook")?.scrollTo(0, 0);
  }
  function resume(d) {
    methodIndex = 0;
    try {
      const [index, line, method] = JSON.parse(
        localStorage.getItem("step-" + d.id) || "[]",
      );
      const recipe = d.candidate.recipe;
      if (recipe?.alternative_methods && recipe.steps[method])
        methodIndex = method;
      const steps = recipe?.alternative_methods
        ? recipe.steps[methodIndex].items
        : recipe?.steps.flatMap((g) => g.items);
      return line && steps?.[index] === line ? index : 0;
    } catch {
      return 0;
    }
  }
  import {
    BookOpen,
    Heart,
    Inbox,
    Plus,
    ArrowLeft,
    X,
    Pencil,
    Utensils,
    Salad,
    CakeSlice,
    Soup,
    Croissant,
    CookingPot,
    LayoutGrid,
    History,
    Printer,
    Camera,
    BookMarked,
    Trash2,
    FileText,
    Menu,
    Sparkles,
  } from "@lucide/svelte";
  let records: any[] = [],
    ready = false,
    paired = true,
    desktop = false,
    phone = "",
    error = "",
    toast = "",
    busy = false;
  let tab = "Cookbook",
    section = "All",
    q = "",
    order = "Featured",
    sheet = "",
    mode = "URL",
    text = "",
    payload = "",
    image: File = null,
    capture: File = null;
  let current: any = null,
    review = false,
    draft: any = null,
    notes = "",
    oldVersions: any[] = [],
    replace = "",
    sortOpen = false;
  let cooking = false,
    checked: string[] = [],
    stage = 0,
    filterTags: string[] = [],
    promptText = "",
    pinnedUrl = "",
    submittedKey = "",
    timer: any,
    failed = "",
    returnScroll = 0;
  const nav = [
    [BookOpen, "Cookbook"],
    [Heart, "Favourites"],
    [CalendarDays, "Plan"],
    [ShoppingBasket, "Shopping"],
    [Inbox, "Imports"],
  ] as const;
  const cats = [
    [LayoutGrid, "All"],
    [Croissant, "Breakfast"],
    [CookingPot, "Mains"],
    [Salad, "Sides"],
    [Soup, "Soups"],
    [CakeSlice, "Desserts"],
    [Utensils, "Snacks"],
    [BookMarked, "Notes"],
  ] as const;
  const courses = cats.slice(1).map((c) => String(c[1]));
  $: saved = records.filter((d) => d.status === "saved");
  $: queued = records.filter((d) => d.status === "draft");
  $: base =
    tab === "Imports"
      ? queued
      : saved.filter((d) => tab !== "Favourites" || d.favourite);
  $: visible = filterRecipes(base, searchInfo, {
    section,
    filterTags,
    maxMinutes,
    q,
    order,
  });
  $: tags = [...new Set<string>(saved.flatMap((d) => d.tags))]
    .filter((x) => !courses.includes(x))
    .sort();
  $: rec = current?.candidate.recipe;
  $: activeGroups = rec?.alternative_methods
    ? [rec.steps[methodIndex] || rec.steps[0]]
    : rec?.steps || [];
  $: allSteps = activeGroups.flatMap((g) => g.items);
  $: duplicate = matching(current, saved);
  function msg(s) {
    toast = s;
    clearTimeout(timer);
    timer = setTimeout(() => (toast = ""), 3000);
  }
  async function api(
    path,
    method = "GET",
    body: any = undefined,
    headers: any = {},
  ) {
    if (body && !(body instanceof FormData)) {
      headers["Content-Type"] = "application/json";
      body = JSON.stringify(body);
    }
    let r: Response;
    try {
      r = await fetch("/api/" + path, { method, body, headers });
    } catch {
      throw Error(
        "Couldn’t reach the cookbook. Check your connection and try again.",
      );
    }
    let data = r.headers.get("content-type")?.includes("application/json")
      ? await r.json()
      : await r.text();
    if (!r.ok) {
      if (r.status === 401) {
        paired = false;
        sheet = "";
        cooking = false;
      }
      throw Error(
        r.status === 409 && path === "shopping" && typeof data.detail !== "string"
          ? "Another device changed the list. Check the latest items before trying again."
          : typeof data.detail === "string"
            ? data.detail
            : "Could not complete the request",
      );
    }
    return data;
  }
  async function act(fn) {
    if (busy) return;
    busy = true;
    error = "";
    try {
      await fn();
    } catch (e) {
      error = e.message;
    } finally {
      busy = false;
    }
  }
  async function reload() {
    let a = await api("library");
    records = a.records;
    searchInfo = a.search || {};
    desktop = a.desktop;
    phone = a.phone;
    paired = true;
    unavailable = false;
    if (current) current = records.find((x) => x.id === current.id);
  }
  function route() {
    sheet = "";
    toast = "";
    error = "";
    cooking = false;
    const [, part, id] = location.pathname.split("/");
    current = records.find((x) => x.id === id);
    review = current?.status === "draft";
    failed = id && !current ? "This item is no longer available." : "";
    if (part === "shopping") tab = "Shopping";
    else if (part === "plan") {
      tab = "Plan";
      const date = new URLSearchParams(location.search).get("week");
      if (/^\d{4}-\d{2}-\d{2}$/.test(date || "") && !isNaN(Date.parse(date)))
        monday = weekOf(date)[0];
    } else if (!id) tab = history.state?.tab || "Cookbook";
    if (current) {
      document.title = title(current) + " · Bouffe";
      notes = current.notes;
      try {
        const draft = JSON.parse(
          sessionStorage.getItem("note-" + id) || "null",
        );
        if (draft?.base === current.notes && typeof draft.value === "string")
          notes = draft.value;
      } catch {}
      checked = readTicks(current);
      stage = resume(current);
      restorePortions(current);
      replace = "";
      if (review) tab = "Imports";
    } else {
      document.title =
        (tab === "Shopping" ? "Shopping list" : tab) + " · Bouffe";
    }
    tick().then(() => window.scrollTo(0, current ? 0 : returnScroll));
  }
  function initialise() {
    act(async () => {
      try {
        await reload();
        route();
      } catch (e) {
        unavailable = paired;
        if (paired) throw e;
      } finally {
        ready = true;
      }
    });
  }
  onMount(() => {
    initialise();
    window.onpopstate = route;
  });
  function go(d) {
    if (!current) returnScroll = scrollY;
    history.pushState(
      {},
      "",
      (d.status === "draft" ? "/review/" : "/recipe/") + d.id,
    );
    route();
  }
  function back() {
    history.pushState(
      { tab },
      "",
      tab === "Shopping"
        ? "/shopping"
        : tab === "Plan"
          ? "/plan?week=" + monday
          : "/",
    );
    route();
  }
  function reset() {
    maxMinutes = 0;
    section = "All";
    filterTags = [];
    q = "";
    sortOpen = false;
  }
  function navigate(t) {
    tab = t;
    reset();
    returnScroll = 0;
    back();
    if (t !== "Shopping") act(reload);
  }
  function openDinner(d, m) {
    go(d);
    original = m.original;
    target = m.target;
    batch = m.batch;
  }
  function open(name) {
    sheet = name;
    manualCopy = "";
    toast = "";
    error = "";
    sortOpen = false;
    image = null;
    capture = null;
    replace = "";
  }
  function close() {
    sheet = "";
    manualCopy = "";
    error = "";
  }
  async function change(d, patch) {
    let v = await api("records/" + d.id, "PUT", { rev: d.rev, ...patch });
    records = records.map((x) => (x.id === v.id ? v : x));
    if (current?.id === d.id) {
      current = v;
      if (patch.candidate) checked = readTicks(v);
    }
    return v;
  }
  function fav(d) {
    act(async () => {
      await change(d, { favourite: !d.favourite });
      msg(d.favourite ? "Removed from favourites" : "Saved to favourites");
    });
  }
  function readTicks(d) {
    try {
      const store = JSON.parse(localStorage.getItem("ticks-" + d.id) || "null");
      if (!store) return [];
      const lines = d.candidate.recipe?.ingredients || [];
      if (Array.isArray(store)) {
        const old = store.filter((k) => typeof k === "string");
        localStorage.setItem(
          "ticks-" + d.id,
          JSON.stringify(
            Object.fromEntries(
              old.map((k) => {
                const [j, i] = k.split("-").map(Number);
                return [k, lines[j]?.items[i]];
              }),
            ),
          ),
        );
        return old;
      }
      return Object.keys(store).filter((k) => {
        const [j, i] = k.split("-").map(Number);
        return lines[j]?.items[i] === store[k];
      });
    } catch {
      return [];
    }
  }
  function keepNote(value: string) {
    try {
      const key = "note-" + current.id;
      if (value !== current.notes)
        sessionStorage.setItem(
          key,
          JSON.stringify({ base: current.notes, value }),
        );
      else sessionStorage.removeItem(key);
    } catch {}
  }
  function tickItem(k) {
    checked = checked.includes(k)
      ? checked.filter((x) => x !== k)
      : [...checked, k];
    try {
      localStorage.setItem(
        "ticks-" + current.id,
        JSON.stringify(
          Object.fromEntries(
            checked.map((key) => {
              const [j, i] = key.split("-").map(Number);
              return [key, rec.ingredients[j]?.items[i]];
            }),
          ),
        ),
      );
    } catch {
      msg("Ticks are only available for this visit");
    }
  }
  function editor(d = null) {
    open("edit");
    draft = d;
  }
  function add(m = "URL", fromDraft = true) {
    open("add");
    mode = m;
    text = "";
    payload = "";
    promptText = "";
    submittedKey = itemId();
    pinnedUrl =
      fromDraft && current?.status === "draft"
        ? current.candidate.source.original_url
        : "";
    text = pinnedUrl || "";
  }
  async function submit(a, key: string = itemId()) {
    return await api("v1/imports", "POST", a, { "Idempotency-Key": key });
  }
  async function upload(d, file) {
    const form = new FormData();
    form.append("file", file);
    return api("v1/imports/" + d.id + "/assets", "POST", form, {
      "If-Match": String(d.rev),
    });
  }
  async function saveEdit(a) {
    let d = draft;
    let creating = !d;
    if (!d) {
      let r = await submit(a);
      await reload();
      d = records.find((x) => x.id === r.id);
      draft = d;
    }
    if (image) {
      draft = d = await upload(d, image);
      image = null;
    }
    if (capture) {
      draft = d = await upload(d, capture);
      capture = null;
    }
    draft = d;
    let v = await change(d, {
      candidate: a,
      tags: a.suggested_tags,
      accept: d.status === "saved" || creating,
    });
    await reload();
    go(v);
    msg(v.status === "saved" ? "Saved to cookbook" : "Ready to review");
  }
  async function importJSON() {
    let a;
    try {
      a = JSON.parse(
        payload
          .trim()
          .replace(/^\x60{3}(json)?/, "")
          .replace(/\x60{3}$/, ""),
      );
    } catch {
      throw Error("Paste one valid JSON object or choose a JSON file.");
    }
    let d;
    if (pinnedUrl) {
      if (
        normal(snapshotOriginal(pinnedUrl)) !==
        normal(snapshotOriginal(a.source?.original_url))
      )
        throw Error(
          "This source differs from the queued URL. Check it or start a new import.",
        );
      d = await change(current, { candidate: a, tags: a.suggested_tags });
    } else {
      let r = await submit(a, submittedKey);
      await reload();
      d = records.find((x) => x.id === r.id);
    }
    if (image) {
      d = await upload(d, image);
      image = null;
    }
    if (capture) {
      d = await upload(d, capture);
      capture = null;
    }
    await reload();
    go(d);
  }
  async function prepare() {
    let urls = [...new Set(text.trim().split(/\s+/))];
    for (let s of urls)
      if (!/^https?:\/\//.test(s) || !new URL(s).hostname)
        throw Error("Enter a web address starting with http or https.");
    for (let u of urls) {
      if (
        !records.some(
          (x) => x.candidate.source.original_url === u && x.status === "draft",
        )
      )
        await submit(blank(u), submittedKey + "-" + urls.indexOf(u));
    }
    await reload();
    if (urls.length > 1) {
      close();
      navigate("Imports");
      msg("Links queued for extraction");
      return;
    }
    let d = records.find(
      (x) =>
        x.status === "draft" && x.candidate.source.original_url === urls[0],
    );
    go(d);
    add();
    promptText = await api("v1/prompt?url=" + encodeURIComponent(urls[0]));
  }
  let manualCopy = "";
  async function copy(t) {
    try {
      await navigator.clipboard.writeText(t);
      msg("Copied");
    } catch {
      let el = document.querySelector<HTMLTextAreaElement>("#prompt");
      if (el) {
        el.select();
        msg("Select Copy to continue");
      } else if (sheet) {
        manualCopy = t;
        await tick();
        document.querySelector<HTMLTextAreaElement>("#copyFallback")?.select();
        msg("Select Copy to continue");
      } else throw Error("Couldn’t use the clipboard.");
    }
  }
  async function accept() {
    let extra = replace
      ? { replace, replace_rev: saved.find((x) => x.id === replace).rev }
      : {};
    let d = await change(current, {
      candidate: current.candidate,
      accept: true,
      ...extra,
    });
    await reload();
    tab = "Cookbook";
    reset();
    go(d);
    msg("Saved to cookbook");
  }
  function file(e) {
    return e.currentTarget.files[0];
  }
</script>

<svelte:window
  on:keydown={(e) => {
    if (e.key === "Escape") {
      if (sheet) close();
      else if (cooking) cooking = false;
      else sortOpen = false;
    }
  }}
/>
{#snippet logo()}<img class="logo" src="/bouffe.svg" alt="" /><span class="word"
    >Bouffe</span
  >{/snippet}
{#snippet compare(before, after)}
  {#each differences(before, after) as diff}
    <div class="diff">
      <b>{diff.field}</b>
      <div><small>Earlier</small>{diff.old || "—"}</div>
      <div><small>Newer</small>{diff.fresh || "—"}</div>
    </div>
  {:else}
    <p>Recipe text and credit are unchanged.</p>
  {/each}
{/snippet}
{#snippet iconnav()}
  {#each nav as [Icon, t]}
    <button class:active={tab === t} on:click={() => navigate(t)}
      ><Icon
        size={19}
        strokeWidth={1.85}
      />{t}{#if t === "Imports" && queued.length}<span class="badge"
          >{queued.length}</span
        >{/if}</button
    >
  {/each}
{/snippet}
{#snippet picture(d)}
  {#if d.photo}<img
      class="food"
      src={"/api/assets/" + d.photo}
      loading="lazy"
      alt={title(d)}
    />
  {:else}<div class="placeholder">
      <img src="/bouffe.svg" alt="" /><span>{source(d)}</span>
    </div>{/if}
{/snippet}
{#if paired}
  <header inert={!!sheet || cooking}>
    <div class="wrap head">
      <button class="brand" on:click={() => navigate("Cookbook")}
        >{@render logo()}</button
      >
      <nav>{@render iconnav()}</nav>
      <div class="actions">
        <button class="primary" on:click={() => add("URL", false)}
          ><Plus size={19} /> Add recipe</button
        ><button
          class="round"
          aria-label="Cookbook settings"
          on:click={() => open("settings")}><Menu size={21} /></button
        >
      </div>
    </div>
  </header>
  <main class="wrap" inert={!!sheet || cooking}>
    {#if !ready}<p>Opening your cookbook…</p>
    {:else if unavailable}
      <div class="empty">
        <h2>Can’t reach Bouffe</h2>
        <p>Check that the server is awake and your device is connected.</p>
        <button class="primary" on:click={initialise}>Try again</button>
      </div>
    {:else if current}
      <div class="toolbar">
        <button class="plain" on:click={back}
          ><ArrowLeft size={18} /> {review ? "Imports" : tab}</button
        >
        <div class="row">
          {#if !review}<button
              class="round"
              aria-label="Favourite"
              on:click={() => fav(current)}
              ><Heart
                size={19}
                fill={current.favourite ? "currentColor" : "none"}
              /></button
            >
            <button
              class="round"
              aria-label="Print"
              on:click={() => window.print()}><Printer size={18} /></button
            >
            <button
              class="round"
              aria-label="Revision history"
              on:click={() =>
                act(async () => {
                  oldVersions = await api("history/" + current.id);
                  open("history");
                })}><History size={19} /></button
            >{/if}
          <button class="secondary" disabled={busy} on:click={() => editor(current)}
            ><Pencil size={16} /> Edit</button
          >
        </div>
      </div>
      {#if review}
        <div class="reviewBox">
          <div>
            <b
              >{rec || current.candidate.reference_or_note
                ? "Review import"
                : "Needs extraction"}</b
            >
            {#each current.candidate.issues as problem}<div>
                {problem}
              </div>{/each}
          </div>
          <div class="row">
            <button
              class="round"
              aria-label="Discard import"
              disabled={busy}
              on:click={() => open("discard")}><Trash2 size={17} /></button
            ><button class="secondary" disabled={busy} on:click={() => add("JSON")}
              >Import JSON</button
            >
            {#if current.candidate.extraction_status === "complete"}<button
                class="primary"
                disabled={busy}
                on:click={() => act(accept)}
                >{busy ? "Saving…" : replace ? "Save revision" : "Save recipe"}</button
              >{:else}<button class="primary" on:click={() => add()}
                >Get prompt</button
              >{/if}
          </div>
        </div>
        {#each duplicate as prev}<div class="notice">
            <p>
              Already saved as <b>{title(prev)}</b>. You can keep both or save a
              revision.
            </p>
            <label class="row"
              ><input
                type="checkbox"
                checked={replace === prev.id}
                on:change={() => (replace = replace === prev.id ? "" : prev.id)}
              /> Update the existing recipe and preserve its notes</label
            >
            <details>
              <summary>Compare changes</summary>
              {@render compare(prev, current)}
            </details>
          </div>{/each}
      {/if}
      <article>
        <RecipeHeader
          {current}
          {review}
          bind:methodIndex
          {original}
          {target}
          {factor}
          {stage}
          bind:cooking
          {moveTo}
          {picture}
        />
        {#if current.tags.length}<div class="pills">
            {#each current.tags as t}<button
                on:click={() => {
                  navigate("Cookbook");
                  if (courses.includes(t)) section = t;
                  else filterTags = [t];
                }}>{t}</button
              >{/each}
          </div>{/if}
        {#if rec && !review}
          {#key current.id}<Ratings
              recipe={current.id}
              {api}
              {navigate}
            />{/key}
        {/if}
        {#if rec}<div class="directions">
            <div>{@render checklist()}</div>
            <div>
              <h2>Method</h2>
              {#each activeGroups as g, idx}{#if g.heading}<h3>
                    {g.heading}
                  </h3>{/if}{#each g.items as item, i}
                  <div class="instruction">
                    <span
                      >{activeGroups
                        .slice(0, idx)
                        .reduce((a, b) => a + b.items.length, 0) +
                        i +
                        1}</span
                    >
                    <p>{item}</p>
                  </div>
                {/each}{/each}
            </div>
          </div>
        {:else if current.candidate.reference_or_note}<p class="note">
            {current.candidate.reference_or_note}
          </p>{/if}
        {@render sourceNotes()}
        {#if !review}<div class="annotations">
            <div class="line">
              <h2>Kitchen notes</h2>
              <button class="secondary" on:click={() => open("ask")}
                ><Sparkles size={16} /> Ask AI</button
              >
            </div>
            <textarea
              bind:value={notes}
              maxlength="32000"
              aria-label="Kitchen notes"
              on:input={(e) => keepNote(e.currentTarget.value)}
              placeholder="Substitutions, tweaks and reminders…"
              rows="3"
            ></textarea>{#if notes !== current.notes}<button
                class="primary"
                on:click={() =>
                  act(async () => {
                    await change(current, { notes });
                    keepNote(notes);
                    msg("Notes saved");
                  })}>Save notes</button
              >{/if}
          </div>{/if}
      </article>
    {:else if tab === "Plan"}
      <Planner {api} {saved} {navigate} {openDinner} bind:monday />
    {:else if tab === "Shopping"}
      <Shopping {api} {copy} {navigate} {go} {saved} />
    {:else}
      <Cookbook
        {failed}
        {tab}
        {base}
        {visible}
        {cats}
        bind:q
        bind:section
        bind:filterTags
        bind:order
        bind:maxMinutes
        bind:sortOpen
        {open}
        {reset}
        {go}
        {fav}
        {navigate}
        {add}
        {picture}
      />
    {/if}
  </main>
  {#if !current}<nav inert={!!sheet} class="bottom">
      {@render iconnav()}
    </nav>{/if}
{:else}
  <div class="login">
    <div class="brand">{@render logo()}</div>
    <h2>Open your cookbook</h2>
    <p>
      Enter your household password or a pairing code from Settings on a
      connected device.
    </p>
    <form
      on:submit|preventDefault={() =>
        act(async () => {
          await api("pair", "POST", { code: pairingInput });
          pairingInput = "";
          await reload();
          route();
        })}
    >
      <input
        type="password"
        placeholder="Pairing code or password"
        bind:value={pairingInput}
      /><button class="primary">Connect</button>
    </form>
  </div>
{/if}

{#snippet sourceNotes()}
  {#if rec?.source_notes}
    <details class="sourceNotes">
      <summary>Recipe notes from {source(current)}</summary>
      <p>{rec.source_notes}</p>
    </details>
  {/if}
{/snippet}
{#snippet checklist()}
  <IngredientList
    {current}
    bind:checked
    {review}
    {cooking}
    {busy}
    bind:original
    bind:target
    bind:batch
    {factor}
    {tickItem}
    {act}
    {chooseItems}
  />
{/snippet}
{#if cooking}
  <CookingView
    {current}
    bind:cooking
    {stage}
    {allSteps}
    {activeGroups}
    {moveTo}
    {focusDialog}
    {checklist}
    {sourceNotes}
  />
{/if}

{#snippet uploads()}
  <div class="row uploads">
    <label class="secondary"
      ><Camera size={17} />{image ? image.name : "Add photo"}<input
        type="file"
        accept="image/*"
        on:change={(e) => (image = file(e))}
        hidden
      /></label
    >
    <label class="secondary"
      ><FileText size={17} />{capture ? capture.name : "Attach source"}<input
        type="file"
        accept=".txt,.html"
        on:change={(e) => (capture = file(e))}
        hidden
      /></label
    >
  </div>
{/snippet}
{#if sheet}
  <div
    class="shade"
    role="presentation"
    on:click={(e) => {
      if (e.target === e.currentTarget) close();
    }}
  >
    <div
      class="dialog"
      role="dialog"
      aria-modal="true"
      aria-label={sheet}
      use:focusDialog
    >
      <div class="line sticky">
        <h2>
          {{
            edit: draft ? "Edit entry" : "Write a recipe",
            add: "Add a recipe",
            settings: "Cookbook settings",
            pick: "Add to shopping list",
            ask: "Ask about this recipe",
            compare: "Ask about results",
            history: "Earlier versions",
            discard: "Discard this draft?",
            filters: "Filters & sorting",
          }[sheet]}
        </h2>
        <button class="round" aria-label="Close" on:click={close}
          ><X size={19} /></button
        >
      </div>
      {#if sheet === "add"}
        <AddRecipe
          bind:mode
          bind:text
          bind:payload
          bind:promptText
          {editor}
          {pinnedUrl}
          {current}
          {act}
          {copy}
          {busy}
          {prepare}
          {importJSON}
          {uploads}
        />
      {:else if sheet === "edit"}
        <RecipeEditor {draft} {courses} {act} {busy} {saveEdit} {uploads} />
      {:else if sheet === "filters"}
        <Filters
          bind:order
          bind:maxMinutes
          {cats}
          bind:section
          {tags}
          bind:filterTags
          {visible}
          {reset}
          {close}
        />
      {:else if sheet === "pick"}
        <ShoppingPicker
          {current}
          {choices}
          {replacingItems}
          bind:pickIds
          {busy}
          {act}
          {saveItems}
        />
      {:else if sheet === "compare" || sheet === "ask"}<Ask
          {sheet}
          {visible}
          {current}
          {notes}
          {original}
          {target}
          {factor}
          {activeGroups}
          {act}
          {copy}
        />
      {:else if sheet === "settings"}
        <Settings {phone} {desktop} {act} {api} {records} />
      {:else if sheet === "history"}
        <HistoryPanel
          {current}
          {oldVersions}
          {act}
          {restoreVersion}
          {compare}
          {busy}
        />
      {:else if sheet === "discard"}<p>
          This will remove {title(current)} from the import queue.
        </p>
        <button
          class="primary"
          on:click={() =>
            act(async () => {
              await api("drafts/" + current.id, "DELETE");
              current = null;
              await reload();
              back();
            })}>Discard draft</button
        >
      {/if}
      {#if manualCopy}<textarea
          id="copyFallback"
          readonly
          rows="5"
          aria-label="Text to copy"
          value={manualCopy}
        ></textarea>{/if}
    </div>
  </div>
{/if}
{#if toast || error}<button
    class="toast"
    class:err={!!error}
    on:click={() => {
      toast = "";
      error = "";
    }}>{error || toast}<X size={16} /></button
  >{/if}
