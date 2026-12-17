import { describe, expect, it } from 'vitest';
import type { DataKinds } from '../contract/types';
import { label, wordLook } from '../src/lib/status';

describe('status words', () => {
  it('maps status words to a shape, not only a colour', () => {
    expect(wordLook('open').shape).toBe('diamond');
    expect(wordLook('answered').shape).toBe('check');
    expect(wordLook('withdrawn').shape).toBe('square');
    expect(wordLook('blocked').shape).toBe('triangle');
  });

  it('names states in plain words', () => {
    expect(label('ready-to-publish')).toBe('Accepted');
    expect(label('in-development')).toBe('In development');
    expect(label(null)).toBe('Not set');
  });
});

export type _Unused = DataKinds;
