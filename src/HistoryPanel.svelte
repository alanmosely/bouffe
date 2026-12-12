<script lang="ts">
  import { Download } from "@lucide/svelte";
  export let current, oldVersions, act, restoreVersion, compare, busy;
  import { title } from "./recipe";
  let restoring = 0;
</script>

<a class="secondary" href={"/api/export?key=" + current.id}
  ><Download size={17} /> Export this entry and its history</a
>
{#each oldVersions as item}<details>
    <summary>{new Date(item.updated).toLocaleString()} · {title(item)}</summary>
    {#if item.capture}<a
        href={"/api/assets/" + item.capture}
        target="_blank"
        rel="noreferrer">Earlier source</a
      >{/if}
    {#if item.photo}<a
        href={"/api/assets/" + item.photo}
        target="_blank"
        rel="noreferrer">Earlier photo</a
      >{/if}
    {@render compare(item, current)}
    {#if item.status === "saved"}
      {#if restoring === item.rev}
        <p>
          Restore this text and its files? Your notes, favourite and tags stay
          as they are. The current version will remain in history.
        </p>
        <div class="row">
          <button class="secondary" on:click={() => (restoring = 0)}
            >Cancel</button
          >
          <button
            class="primary"
            disabled={busy}
            on:click={() => act(() => restoreVersion(item.rev))}
            >Confirm restore</button
          >
        </div>
      {:else}
        <button class="secondary" on:click={() => (restoring = item.rev)}
          >Restore this version</button
        >
      {/if}
    {/if}
  </details>{:else}<p>No earlier versions yet.</p>{/each}
