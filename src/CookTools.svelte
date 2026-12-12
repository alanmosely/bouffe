<script lang="ts">
  import { onMount } from "svelte";
  import { Sun, Timer, Pause, Play, X } from "@lucide/svelte";
  export let recipeId: string;
  export let step: string;
  let wake: WakeLockSentinel = null,
    wanted = false,
    acquiring = false,
    failed = false;
  const supportsWake = !!navigator.wakeLock;
  async function requestWake() {
    if (!wanted || acquiring || wake || document.hidden) return;
    acquiring = true;
    try {
      const lock = await navigator.wakeLock.request("screen");
      if (!wanted) {
        await lock.release();
        return;
      }
      wake = lock;
      lock.addEventListener("release", () => {
        if (wake === lock) wake = null;
      });
    } catch {
      failed = true;
      wanted = false;
    } finally {
      acquiring = false;
    }
  }
  function switchWake() {
    failed = false;
    if (wake || wanted) {
      wanted = false;
      wake?.release().catch(() => {});
      wake = null;
    } else {
      wanted = true;
      requestWake();
    }
  }
  let open = false,
    minutes = 5,
    seconds = 0,
    end = 0,
    remaining = 0,
    now = Date.now();
  const key = "kitchen-timer-" + recipeId;
  $: left = end ? Math.max(0, Math.ceil((end - now) / 1000)) : remaining;
  $: suggested = step?.match(/\b(\d{1,3})\s*(?:min(?:ute)?s?)\b/i);
  function store() {
    try {
      if (end || remaining)
        localStorage.setItem(key, JSON.stringify({ end, remaining }));
      else localStorage.removeItem(key);
    } catch {}
  }
  function start(n) {
    if (!Number.isInteger(n) || n < 1 || n > 86400) return;
    now = Date.now();
    end = now + n * 1000;
    remaining = 0;
    open = false;
    store();
  }
  function pause() {
    remaining = left;
    end = 0;
    store();
  }
  function clear() {
    end = 0;
    remaining = 0;
    open = false;
    store();
  }
  function clock(n) {
    return Math.floor(n / 60) + ":" + String(n % 60).padStart(2, "0");
  }
  onMount(() => {
    try {
      const v = JSON.parse(localStorage.getItem(key) || "null");
      if (
        v &&
        Number.isSafeInteger(v.end) &&
        Number.isSafeInteger(v.remaining)
      ) {
        end = v.end;
        remaining = v.remaining;
      }
    } catch {}
    const refresh = () => {
      now = Date.now();
      if (!document.hidden) requestWake();
    };
    const handle = setInterval(() => {
      if (end) now = Date.now();
    }, 500);
    document.addEventListener("visibilitychange", refresh);
    return () => {
      clearInterval(handle);
      document.removeEventListener("visibilitychange", refresh);
      wanted = false;
      wake?.release().catch(() => {});
    };
  });
</script>

<div class="tools">
  {#if end || remaining}
    {#if left > 0}
      <strong role="timer">{clock(left)}</strong>
      <button
        class="plain"
        aria-label={end ? "Pause timer" : "Resume timer"}
        on:click={() => (end ? pause() : start(remaining))}
        >{#if end}<Pause size={16} />{:else}<Play size={16} />{/if}</button
      >
      <button
        class="plain"
        aria-label="Add one minute"
        disabled={left > 86340}
        on:click={() => start(left + 60)}>+1 min</button
      >
    {:else}<strong role="alert">Time’s up</strong>{/if}
    <button class="plain" aria-label="Clear timer" on:click={clear}
      ><X size={17} /></button
    >
  {:else}
    <button
      class="plain"
      aria-expanded={open}
      on:click={() => {
        open = !open;
        minutes = Number(suggested?.[1] || 5);
        seconds = 0;
      }}><Timer size={17} /> Timer</button
    >
  {/if}
  {#if supportsWake}<button
      class="plain"
      class:enabled={!!wake}
      aria-pressed={!!wake}
      on:click={switchWake}
      ><Sun size={17} /> {wake ? "Screen on" : "Keep awake"}</button
    >{/if}
</div>
{#if failed}<small>This browser couldn’t keep the screen awake.</small>{/if}
{#if open}
  <form
    on:submit|preventDefault={() =>
      start(Number(minutes) * 60 + Number(seconds))}
  >
    <div class="row">
      <label
        >Minutes<input
          aria-label="Minutes"
          type="number"
          min="0"
          max="1440"
          inputmode="numeric"
          bind:value={minutes}
        /></label
      >
      <label
        >Seconds<input
          aria-label="Seconds"
          type="number"
          min="0"
          max="59"
          inputmode="numeric"
          bind:value={seconds}
        /></label
      >
      <button
        class="primary"
        disabled={!(minutes * 60 + seconds > 0) ||
          minutes * 60 + seconds > 86400}>Start</button
      >
    </div>
    <small
      >Visual timer for this recipe. Keep the cooking view open to see it
      finish.</small
    >
  </form>
{/if}

<style>
  .tools {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    margin: 8px 0;
  }
  .tools button {
    min-height: 40px;
    padding: 0 6px;
    font-size: 14px;
    gap: 6px;
  }
  .tools button:last-of-type[aria-pressed] {
    margin-left: auto;
  }
  .tools strong {
    font-variant-numeric: tabular-nums;
    font-size: 22px;
  }
  [role="alert"] {
    color: var(--rust);
  }
  .tools .enabled {
    border-radius: 16px;
    background: #e0eddb;
  }
  form {
    padding: 12px;
    background: #eef1e7;
    border-radius: 14px;
    margin-bottom: 10px;
  }
  form label {
    min-width: 0;
    flex: 1;
    font-size: 13px;
  }
  .row {
    align-items: end;
  }
  small {
    display: block;
    font-size: 13px;
    line-height: 1.4;
    margin: 9px 0;
    color: #4d604e;
  }
</style>
