<script lang="ts">
  import type { ValidationStatus } from '$lib/api';

  interface Props {
    status: ValidationStatus;
  }

  const { status }: Props = $props();

  // Color is paired with a glyph and explicit text so the badge is readable
  // for users with colour vision deficiencies (axe / WCAG 1.4.1).
  const PALETTE: Record<ValidationStatus, { bg: string; text: string; icon: string; label: string }> = {
    unchanged: {
      bg: 'bg-green-100',
      text: 'text-green-900 border-green-300',
      icon: '✓', // check
      label: 'Unchanged'
    },
    changed: {
      bg: 'bg-amber-100',
      text: 'text-amber-900 border-amber-300',
      icon: '⚠', // warning
      label: 'Changed'
    },
    deleted: {
      bg: 'bg-red-100',
      text: 'text-red-900 border-red-300',
      icon: '✖', // cross
      label: 'Deleted'
    },
    unknown: {
      bg: 'bg-red-100',
      text: 'text-red-900 border-red-300',
      icon: '?',
      label: 'Unknown'
    },
    malformed: {
      bg: 'bg-gray-200',
      text: 'text-gray-900 border-gray-400',
      icon: '!',
      label: 'Malformed'
    }
  };

  const palette = $derived(PALETTE[status]);
</script>

<span
  class="inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-sm font-semibold {palette.bg} {palette.text}"
  data-testid="status-badge"
  data-status={status}
  role="status"
  aria-label="Validation status: {palette.label}"
>
  <span aria-hidden="true" class="font-bold">{palette.icon}</span>
  <span>{palette.label}</span>
</span>
