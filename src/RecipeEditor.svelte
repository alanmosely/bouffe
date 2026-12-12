<script lang="ts">
  export let draft, courses, act, busy, saveEdit, uploads;
  import { blank, lines, groups } from "./recipe";
  let edits = structuredClone(draft?.candidate || blank());
  edits.recipe ??= {
    title: edits.source.title || "",
    ingredients: [],
    steps: [],
  };
  let recipeTags = (draft?.tags || []).join(", ");
  let ingredients = lines(edits.recipe.ingredients);
  let steps = lines(edits.recipe.steps);
  async function save() {
    let a = structuredClone(edits);
    a.recipe.title = a.recipe.title?.trim();
    if (!a.recipe.title) throw Error("Enter a title");
    if (
      !a.source.title ||
      !draft ||
      a.record_kind !== "recipe" ||
      a.source.method === "manual"
    )
      a.source.title = a.recipe.title;
    a.recipe.ingredients = groups(ingredients);
    a.recipe.steps = groups(steps);
    if (a.record_kind !== "recipe") a.recipe = null;
    else a.reference_or_note = null;
    if (a.source.method === "unavailable") a.source.method = "supplied";
    for (let obj of [a.source, a.recipe || {}])
      for (let k in obj) if (obj[k] === "") obj[k] = null;
    a.extraction_status = "complete";
    if (!draft || draft.candidate.extraction_status !== "complete")
      a.issues = [];
    a.suggested_tags = recipeTags
      .split(",")
      .map((x) => x.trim())
      .filter(Boolean);
    await saveEdit(a);
  }
</script>

<form on:submit|preventDefault={() => act(save)}>
  <label
    >Type<select bind:value={edits.record_kind}
      ><option value="recipe">Recipe</option><option value="reference"
        >Reference</option
      ><option value="note">Note</option></select
    ></label
  >
  <label>Title<input required bind:value={edits.recipe.title} /></label>
  {#if edits.record_kind === "recipe"}
    <div class="cols">
      <label>Servings or yield<input bind:value={edits.recipe.yield} /></label
      ><label
        >Total time<input
          placeholder="45 min"
          bind:value={edits.recipe.total_time}
        /></label
      >
    </div>
    <div class="cols">
      <label>Prep time<input bind:value={edits.recipe.prep_time} /></label
      ><label>Cook time<input bind:value={edits.recipe.cook_time} /></label>
    </div>
    <label
      >Ingredients<textarea
        required
        rows="5"
        bind:value={ingredients}
        placeholder="One ingredient per line"
      ></textarea></label
    >
    <small>Use # followed by a space for section headings.</small>
    <label
      >Method<textarea
        required
        rows="6"
        bind:value={steps}
        placeholder="One step per line"
      ></textarea></label
    >
    <label class="row"
      ><input
        type="checkbox"
        bind:checked={edits.recipe.alternative_methods}
      />Each method section is a separate cooking option</label
    >
    <label
      >Additional waits<input
        bind:value={edits.recipe.extra_time}
        placeholder="Allow two hours to chill"
      /></label
    >
    <label
      >Source notes<textarea rows="3" bind:value={edits.recipe.source_notes}
      ></textarea></label
    >
  {:else}<label
      >Text<textarea required rows="7" bind:value={edits.reference_or_note}
      ></textarea></label
    >{/if}
  <label
    >Categories & tags<input
      placeholder="Mains, Italian, Pasta"
      bind:value={recipeTags}
    /></label
  >
  <div class="pills">
    {#each courses as c}<button
        type="button"
        on:click={() =>
          (recipeTags = [
            ...new Set([
              ...recipeTags
                .split(",")
                .map((t) => t.trim())
                .filter(Boolean),
              c,
            ]),
          ].join(", "))}>+ {c}</button
      >{/each}
  </div>
  <label
    >Original link<input
      type="url"
      bind:value={edits.source.original_url}
    /></label
  >
  <div class="cols">
    <label>Creator<input bind:value={edits.source.author} /></label><label
      >Publisher<input bind:value={edits.source.publisher} /></label
    >
  </div>
  {@render uploads()}
  <button class="primary wide" disabled={busy}
    >{draft?.status === "draft"
      ? "Continue to review"
      : "Save to cookbook"}</button
  >
</form>
