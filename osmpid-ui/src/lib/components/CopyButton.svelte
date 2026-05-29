<script lang="ts">
  interface Props {
    value: string;
    label?: string;
  }

  const { value, label = 'Copy' }: Props = $props();

  let copied = $state(false);
  let timer: ReturnType<typeof setTimeout> | null = null;

  async function copy() {
    try {
      if (navigator?.clipboard?.writeText) {
        await navigator.clipboard.writeText(value);
      } else {
        // Fallback for environments without the Clipboard API
        const ta = document.createElement('textarea');
        ta.value = value;
        ta.setAttribute('readonly', '');
        ta.style.position = 'absolute';
        ta.style.left = '-9999px';
        document.body.appendChild(ta);
        ta.select();
        document.execCommand('copy');
        document.body.removeChild(ta);
      }
      copied = true;
      if (timer) clearTimeout(timer);
      timer = setTimeout(() => {
        copied = false;
      }, 1500);
    } catch (err) {
      console.error('copy failed', err);
    }
  }
</script>

<button
  type="button"
  onclick={copy}
  class="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500"
  data-testid="copy-button"
  aria-live="polite"
>
  <span aria-hidden="true">{copied ? '✓' : '⧉'}</span>
  <span>{copied ? 'Copied' : label}</span>
</button>
