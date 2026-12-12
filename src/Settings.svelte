<script lang="ts">
  import { Smartphone, Download } from "@lucide/svelte";
  export let phone, desktop, act, api, records;
  import QRCode from "qrcode";
  let code = "";
  function renderQR(node: HTMLCanvasElement, url: string) {
    QRCode.toCanvas(node, url, {
      width: 168,
      margin: 2,
      color: { dark: "#203e31" },
    }).catch(() => (node.hidden = true));
  }
</script>

<h3>Connect a phone</h3>
{#if phone}
  {#if desktop}<canvas
      class="pairQR"
      use:renderQR={phone}
      aria-label="Scan to open the private cookbook on a phone"
    ></canvas>{/if}
  <p>
    Open <a href={phone}>{phone}</a> on your private network.
  </p>{/if}
<button
  class="secondary"
  on:click={() => act(async () => (code = (await api("code")).code))}
  ><Smartphone size={18} /> Get pairing code</button
>
{#if code}<h2 class="code">{code}</h2>
  <p>Use once within 10 minutes.</p>{/if}
<h3>Ask about your recipes</h3>
<p>
  Download the cookbook for your assistant. Attach the file to your chat and ask
  a question about the saved recipes. It includes your kitchen notes.
</p>
<a class="secondary" href="/api/v1/recipes" download="bouffe-cookbook.json"
  ><Download size={17} /> Download for AI</a
>
<h3>Back up your library</h3>
<p>Keep a portable copy of recipes, files, notes and earlier versions.</p>
<a class="secondary" href="/api/export"
  ><Download size={17} /> Export cookbook ZIP</a
>
{#if !desktop}<button
    class="plain wide"
    on:click={() =>
      act(async () => {
        await api("logout", "POST");
        for (const d of records) {
          try {
            sessionStorage.removeItem("note-" + d.id);
            for (const prefix of [
              "step-",
              "kitchen-timer-",
              "ticks-",
              "portions-",
            ])
              localStorage.removeItem(prefix + d.id);
          } catch {}
        }
        location.reload();
      })}>Sign out</button
  >{/if}
