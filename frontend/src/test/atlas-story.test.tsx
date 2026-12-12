// @vitest-environment jsdom
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { act, cleanup, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import { useLangStore } from '@fasl-work/caos-app-shell';
import type { AtlasData } from '../state/AtlasSource';

const fixture = vi.hoisted(() => {
  vi.stubGlobal('matchMedia', () => ({ matches: false, addEventListener() {}, removeEventListener() {} }));
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} });
  return { source: null as unknown as Record<string, unknown> };
});
vi.mock('../state/AtlasSource', async importOriginal => {
  const actual = await importOriginal<typeof import('../state/AtlasSource')>();
  return { ...actual, AtlasSourceProvider: ({ children }: { children: import('react').ReactNode }) => children, useAtlasSource: () => fixture.source };
});

import App from '../App';

const history = Array.from({ length: 60 }, (_, index) => index + 1);
const data: AtlasData = {
  history,
  actual: [62, 63],
  horizon: 2,
  m: 1,
  methods: [{ name: 'SeasonalNaive', color: '#345678', point: [60, 61], lower: [59, 60], upper: [61, 62] }],
  rows: Array.from({ length: 22 }, (_, index) => ({ name: `Path${index + 1}`, family: 'test', mase: 1, coverage: 0.5 })),
};

function sourceWithPathCount(count: number) {
  const rows = [...data.rows, ...Array.from({ length: count - data.rows.length }, (_, index) => ({
    name: `LivePath${index + 1}`, family: 'linear (live)', mase: 1, coverage: 0.5,
  }))];
  return {
    activeData: data,
    allMethods: data.methods,
    allRows: rows,
    mode: 'synthetic',
    setMode: vi.fn(),
    caseId: 'synthetic-case',
    setCaseId: vi.fn(),
    index: null,
    err: '',
    combinationOrigin: null,
    knobs: { seed: 42 },
    onnxLoading: count === 22,
    onnx: count === 23 ? data.methods[0] : null,
  };
}

beforeEach(() => {
  useLangStore.setState({ lang: 'en' });
  fixture.source = sourceWithPathCount(22);
  Object.defineProperty(document, 'fonts', { configurable: true, value: { addEventListener() {}, removeEventListener() {}, ready: Promise.resolve() } });
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} });
  vi.stubGlobal('matchMedia', () => ({ matches: false, addEventListener() {}, removeEventListener() {} }));
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); useLangStore.setState({ lang: 'en' }); });

it('adversarial: comparison finding stays stable when a browser path becomes ready', () => {
  const view = render(<MemoryRouter initialEntries={['/story/decision?source=synthetic']}><App /></MemoryRouter>);
  expect(screen.getByRole('heading', { name: 'Forecast paths share 1 reserved block' })).toBeTruthy();

  act(() => { fixture.source = sourceWithPathCount(23); });
  view.rerender(<MemoryRouter initialEntries={['/story/decision?source=synthetic']}><App /></MemoryRouter>);
  expect(screen.getByRole('heading', { name: 'Forecast paths share 1 reserved block' })).toBeTruthy();
  expect(screen.queryByRole('heading', { name: '23 forecasts share 1 reserved block' })).toBeNull();

  act(() => { useLangStore.setState({ lang: 'es' }); fixture.source = sourceWithPathCount(22); });
  view.rerender(<MemoryRouter initialEntries={['/story/decision?source=synthetic']}><App /></MemoryRouter>);
  expect(screen.getByRole('heading', { name: 'Las trayectorias de pronóstico comparten 1 bloque reservado' })).toBeTruthy();
  act(() => { fixture.source = sourceWithPathCount(23); });
  view.rerender(<MemoryRouter initialEntries={['/story/decision?source=synthetic']}><App /></MemoryRouter>);
  expect(screen.getByRole('heading', { name: 'Las trayectorias de pronóstico comparten 1 bloque reservado' })).toBeTruthy();
});
