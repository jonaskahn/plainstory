import type { FeaturesRow } from '../../../contract/types';
import { GraphIndex } from '../query/engine';
import type { Loaded } from './loader';

export const rows = {
  features: (d: Loaded): FeaturesRow[] => d.data.features?.rows ?? [],
};

export function graphIndex(d: Loaded): GraphIndex {
  return new GraphIndex(d.data.graph?.nodes ?? [], d.data.graph?.edges ?? []);
}
