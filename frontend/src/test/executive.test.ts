import { EXECUTIVE_SCHEMA_VERSION, validateExecutive } from '@fasl-work/caos-app-shell';
import { describe, expect, it } from 'vitest';
import executive from '../../../content/executive.json';
import pkg from '../../package.json';

describe('Demand-planning executive brief', () => {
  it('validates the sourced bilingual brief', () => {
    expect(validateExecutive(executive)).toEqual([]);
  });

  it('adversarial: rejects cause weights that exceed the whole', () => {
    const planted = structuredClone(executive) as unknown as { pain: { causes: { weight: number | null }[] } };
    planted.pain.causes[0].weight = 100;
    planted.pain.causes[1].weight = 1;
    expect(validateExecutive(planted).length).toBeGreaterThan(0);
  });
});

describe('Published executive schema adoption', () => {
  it('pins the exact published shell and executive schema', () => {
    expect(pkg.dependencies['@fasl-work/caos-app-shell']).toBe('0.26.4');
    expect(EXECUTIVE_SCHEMA_VERSION).toBe('2.1.0');
  });
  it('preserves native Spanish notes and explicit missing quantification', () => {
    expect(executive.pain.causes.map(cause => cause.weight)).toEqual([null, null, null]);
    const notes = executive.pain.causes.map(cause => cause.weight_note.es).join(' ');
    for (const word of ['análisis', 'proporción', 'aquí', 'históricas', 'contribución', 'está', 'población']) expect(notes).toContain(word);
    expect(notes).not.toMatch(/[ÂÃ]/u);
    expect(validateExecutive(executive)).toEqual([]);
  });
  it('rejects missing or insufficient bilingual evidence for null causes', () => {
    const missing = structuredClone(executive) as unknown as { pain: { causes: { weight: null; weight_note?: { en: string; es: string } }[] } };
    delete missing.pain.causes[0].weight_note;
    expect(validateExecutive(missing).some(problem => problem.path.includes('weight_note'))).toBe(true);
    const short = structuredClone(executive);
    short.pain.causes[0].weight_note.es = 'No medida';
    expect(validateExecutive(short).some(problem => problem.path.includes('weight_note.es'))).toBe(true);
  });
});
