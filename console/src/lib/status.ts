// One shape language for every status. Colour never carries meaning alone.

export type MarkShape = 'circle' | 'check' | 'triangle' | 'square' | 'diamond' | 'hollow';
export type Tone = 'ok' | 'warn' | 'danger' | 'neutral' | 'accent' | 'live';

export interface Look {
  shape: MarkShape;
  tone: Tone;
  label: string;
}

const LABELS: Record<string, string> = {
  draft: 'Draft',
  'in-review': 'In review',
  'ready-to-publish': 'Accepted',
  published: 'Published',
  'ready-for-dev': 'Ready for development',
  'in-development': 'In development',
  done: 'Done',
  'not-started': 'Not started',
  planned: 'Planned',
  'in-progress': 'In progress',
  blocked: 'Blocked',
  superseded: 'Superseded',
  withdrawn: 'Withdrawn',
};

export function label(value: string | null): string {
  if (!value) return 'Not set';
  return LABELS[value] ?? value.charAt(0).toUpperCase() + value.slice(1).replace(/-/g, ' ');
}

/** Generic status words used by records, sources, tasks and registry rows. */
export function wordLook(value: string | null): Look {
  const text = label(value);
  switch (value) {
    case 'open':
    case 'proposed':
    case 'candidate':
    case 'in-review':
      return { shape: 'diamond', tone: 'warn', label: text };
    case 'answered':
    case 'accepted':
    case 'applied':
    case 'approved':
    case 'active':
    case 'ready':
    case 'done':
    case 'published':
    case 'resolved':
    case 'pass':
      return { shape: 'check', tone: 'ok', label: text };
    case 'in-progress':
    case 'in-development':
      return { shape: 'diamond', tone: 'warn', label: text };
    case 'blocked':
      return { shape: 'triangle', tone: 'danger', label: text };
    case 'not-started':
      return { shape: 'hollow', tone: 'neutral', label: text };
    case 'withdrawn':
    case 'superseded':
    case 'rejected':
    case 'raw':
      return { shape: 'square', tone: 'neutral', label: text };
    case 'fail':
    case 'missing':
    case 'unresolved':
      return { shape: 'triangle', tone: 'danger', label: text };
    default:
      return { shape: 'hollow', tone: 'neutral', label: text };
  }
}
