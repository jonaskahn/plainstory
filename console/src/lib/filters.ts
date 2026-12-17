// Filters several lists share: by group.

import { app } from './data/store.svelte';
import type { ListFilter } from './listkit';

export function groupFilter<T>(get: (row: T) => string): ListFilter<T> {
  return {
    key: 'group',
    label: 'Group',
    options: () => app.model.groupNames.map((n) => [n, n.charAt(0).toUpperCase() + n.slice(1)]),
    get,
  };
}
