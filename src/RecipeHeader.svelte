<script lang="ts">
  import { ArrowUpRight, Clock3, CookingPot } from "@lucide/svelte";
  export let current,
    review,
    methodIndex,
    original,
    target,
    factor,
    stage,
    cooking,
    moveTo,
    picture;
  import { tick } from "svelte";
  import { title, source, prettyTime, scaledYield } from "./recipe";
  $: rec = current.candidate.recipe;
  $: src = current.candidate.source;
</script>

<div class="hero" class:noimage={!current.photo}>
  {#if current.photo}<div class="heroImg">
      {@render picture(current)}
    </div>{/if}
  <div class="heroText">
    <div class="eyebrow">
      {current.tags[0] || current.candidate.record_kind}
    </div>
    <h1>{title(current)}</h1>
    <div class="credit">
      {#if src.author}By {src.author} ·
      {:else if src.original_url}Author unknown ·
      {/if}
      {#if src.original_url}<a
          href={src.original_url}
          target="_blank"
          rel="noreferrer">{source(current)} <ArrowUpRight size={14} /></a
        >{:else}From my kitchen{/if}
    </div>
    {#if src.archive_url}<a
        href={src.archive_url}
        target="_blank"
        rel="noreferrer">Wayback capture · {src.archive_date}</a
      >{/if}
    {#if src.accessed_url && src.accessed_url !== src.original_url && src.accessed_url !== src.archive_url}
      <a class="small" href={src.accessed_url} target="_blank" rel="noreferrer"
        >Page used for import <ArrowUpRight size={13} /></a
      >
    {/if}
    {#if current.capture}<a
        href={"/api/assets/" + current.capture}
        target="_blank"
        rel="noreferrer"
        class="muted small">View saved source</a
      >{:else if src.original_url}<div class="small muted">
        No local page capture
      </div>{/if}
    {#if rec}<div class="stats">
        {#each rec.alternative_methods && methodIndex ? [["Makes", scaledYield(rec, original, target, factor)]] : [["Prep", rec.prep_time], ["Cook", rec.cook_time], [rec.extra_time || rec.alternative_methods ? "Listed time" : "Total", rec.total_time], ["Makes", scaledYield(rec, original, target, factor)]] as [k, v]}{#if v}<div
            >
              <span>{k}</span><b>{prettyTime(v)}</b>
            </div>{/if}{/each}
      </div>{/if}
    {#if rec?.extra_time}<div class="timing">
        <Clock3 size={16} />
        {rec.extra_time}
      </div>{/if}
    {#if !review && current.candidate.issues.length}<div class="timing">
        {current.candidate.issues.join(" ")}
      </div>{/if}
    {#if rec?.alternative_methods}
      <div>
        <b>Choose a method</b>
        {#if rec.source_notes}<p class="small">
            {rec.source_notes.split("\n")[0]}
          </p>{/if}
        <div class="pills methods">
          {#each rec.steps as group, i}<button
              class:chosen={methodIndex === i}
              on:click={async () => {
                methodIndex = i;
                await tick();
                moveTo(0);
              }}>{group.heading}</button
            >{/each}
        </div>
      </div>
    {/if}
    {#if rec && rec.steps.some((g) => g.items.length)}<button
        class="primary cookBtn"
        on:click={() => {
          cooking = true;
        }}
        ><CookingPot size={20} />
        {stage ? "Resume at step " + (stage + 1) : "Start cooking"}</button
      >{/if}
  </div>
</div>
