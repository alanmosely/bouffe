<script lang="ts">
  import {
    Search,
    SlidersHorizontal,
    ArrowUpDown,
    ChevronDown,
    Check,
    X,
    Sparkles,
    Inbox,
    Clock3,
    Users,
    Heart,
    BookOpen,
  } from "@lucide/svelte";
  export let failed,
    tab,
    base,
    visible,
    cats,
    q,
    section,
    filterTags,
    order,
    maxMinutes,
    sortOpen,
    open,
    reset,
    go,
    fav,
    navigate,
    add,
    picture;
  import { title, duration, yieldText } from "./recipe";
</script>

{#if failed}<p>{failed}</p>{/if}
<div class="intro">
  <div class="title">
    <h1>{tab === "Cookbook" ? "My cookbook" : tab}</h1>
    <span>{base.length}</span>
  </div>
  <div class="searchRow">
    <label class="search"
      ><Search size={20} /><input
        type="search"
        placeholder="Recipes or ingredients"
        aria-label="Search recipes or ingredients"
        bind:value={q}
      /></label
    >
    <button
      class="secondary filters"
      class:chosen={filterTags.length > 0 || maxMinutes > 0}
      on:click={() => open("filters")}
      ><SlidersHorizontal size={18} /> Filters{filterTags.length || maxMinutes
        ? " · " + (filterTags.length + Number(!!maxMinutes))
        : ""}</button
    >
  </div>
</div>
{#if tab === "Imports"}<p class="muted">
    Review recipe drafts and recover missing pages. Open a link to continue.
  </p>{/if}
<div class="bar">
  <div class="chips">
    {#each cats as [Icon, t]}<button
        class:chosen={t === section}
        on:click={() => (section = t)}><Icon size={16} />{t}</button
      >{/each}
  </div>
  <div class="sort">
    <button class="plain" on:click={() => (sortOpen = !sortOpen)}
      ><ArrowUpDown size={16} />{order}<ChevronDown size={15} /></button
    >
    {#if sortOpen}<div class="sortMenu">
        {#each ["Featured", "Newest", "A–Z", "Quickest"] as s}<button
            on:click={() => {
              order = s;
              sortOpen = false;
            }}
            >{s}{#if order === s}<Check size={16} />{/if}</button
          >{/each}
      </div>{/if}
  </div>
</div>
{#if q || maxMinutes || filterTags.length || section !== "All"}<div
    class="results"
  >
    {visible.length}
    {visible.length === 1 ? "result" : "results"}{#if maxMinutes}<button
        on:click={() => (maxMinutes = 0)}
        >≤ {maxMinutes} min<X size={12} /></button
      >{/if}{#each filterTags as t}<button
        on:click={() => (filterTags = filterTags.filter((x) => x !== t))}
        >{t}<X size={12} /></button
      >{/each}<button class="plain" on:click={reset}>Clear all</button>
    {#if visible.length && tab !== "Imports"}<button
        class="askResults"
        on:click={() => open("compare")}
        ><Sparkles size={15} />Ask about results</button
      >{/if}
  </div>{/if}
<section class="grid" aria-label="Recipes">
  {#each visible as d (d.id)}
    <div class="card">
      <a
        class="cardlink"
        href={(d.status === "draft" ? "/review/" : "/recipe/") + d.id}
        on:click={(e) => {
          if (!e.ctrlKey && !e.metaKey) {
            e.preventDefault();
            go(d);
          }
        }}
      >
        <div class="photo">{@render picture(d)}</div>
        <div class="detail">
          <h3>{title(d)}</h3>
          <div class="meta">
            {#if d.status === "draft"}<Inbox size={15} />{d.candidate
                .extraction_status === "complete"
                ? "Ready to review"
                : "Needs extraction"}
            {:else}
              {#if duration(d.candidate.recipe)}<span
                  ><Clock3 size={15} />{duration(d.candidate.recipe)}</span
                >{/if}
              {#if yieldText(d.candidate.recipe)}<span
                  ><Users size={15} />{yieldText(d.candidate.recipe)}</span
                >{:else}<span>{d.tags[0] || "Note"}</span>{/if}
            {/if}
          </div>
        </div></a
      >
      {#if d.status === "saved"}<button
          class="heart"
          class:loved={d.favourite}
          aria-label={(d.favourite ? "Remove from favourites " : "Favourite ") +
            title(d)}
          on:click={() => fav(d)}
          ><Heart
            size={19}
            fill={d.favourite ? "currentColor" : "none"}
          /></button
        >{/if}
    </div>{/each}
</section>
{#if !visible.length}<div class="empty">
    <BookOpen size={36} />
    <h2>
      {base.length
        ? "No matches"
        : tab === "Favourites"
          ? "Your favourites will appear here"
          : tab === "Imports"
            ? "All caught up"
            : "Start your cookbook"}
    </h2>
    <p>
      {base.length
        ? "Try a different ingredient or remove a filter."
        : tab === "Favourites"
          ? "Tap the heart on a recipe to save it here."
          : "Add a recipe from a link or write your own."}
    </p>
    <button
      class="secondary"
      on:click={() =>
        base.length
          ? reset()
          : tab === "Favourites"
            ? navigate("Cookbook")
            : add()}
      >{base.length
        ? "Clear filters"
        : tab === "Favourites"
          ? "Browse recipes"
          : "Add recipe"}</button
    >
  </div>{/if}
