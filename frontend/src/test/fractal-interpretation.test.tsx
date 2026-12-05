// @vitest-environment jsdom
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import { useLangStore } from '@fasl-work/caos-app-shell';
import App from '../App';
import * as api from '../api/artifacts';
import type { CaseIndex, CaseManifest, Trace } from '../lib/contract.types';
import type { Reevaluation } from '../lib/reevaluation.types';

vi.hoisted(() => {
  vi.stubGlobal('matchMedia', () => ({ matches: false, addEventListener() {}, removeEventListener() {} }));
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} });
});
vi.mock('../api/artifacts', () => ({ loadIndex: vi.fn(), loadReevaluation: vi.fn(), loadManifest: vi.fn(),
  loadTrace: vi.fn(), loadAnalysis: vi.fn(), loadStreaming: vi.fn(), loadCombinationCase: vi.fn() }));
vi.mock('../lib/useNLinearForecast', () => ({ useNLinearForecast: () => ({ status: 'unavailable' }) }));
// Canvas interaction is outside these text assertions; the actual route/provider/panel remain rendered.
vi.mock('../render/UPlotChart', () => ({ UPlotChart: (props: { ariaSummary?: string }) => <div aria-label={props.ariaSummary} /> }));

const source = JSON.parse(readFileSync(resolve('../data/derived/fresh-reevaluation.json'), 'utf8')) as Reevaluation;
const admitted = source.cases.find(row => row.case_id === 'BRKV_level_shift')!;
const comparison = { ...admitted, methods: [] };
const caseManifest = JSON.parse(readFileSync(resolve('../data/derived/manifests/BRKV_level_shift.json'), 'utf8')) as CaseManifest;
const caseTrace = JSON.parse(readFileSync(resolve('../data/derived/BRKV_level_shift/trace.json'), 'utf8')) as Trace;
const rawInterpretation = 'anti-persistent (mean-reverting; H < 0.5)';
const bakedAnalysis = { fractal: { hurst: { rs: 0.29, dfa_alpha: 1.13, interpretation: rawInterpretation } } };
const limitations = {
  en: 'Finite-sample estimates; they do not establish population memory or stationarity.',
  es: 'Estimaciones de muestra finita; no demuestran memoria poblacional ni estacionariedad.',
};
const contexts = (['en', 'es'] as const).flatMap(lang => [false, true].map(focus => ({ lang, focus })));

beforeEach(() => {
  vi.resetAllMocks();
  sessionStorage.clear();
  window.history.replaceState(null, '', '/');
  useLangStore.setState({ lang: 'en' });
  vi.mocked(api.loadIndex).mockResolvedValue({ cases: [{ case_id: admitted.case_id }] } as CaseIndex);
  vi.mocked(api.loadReevaluation).mockResolvedValue({ ...source, cases: [comparison] });
  vi.mocked(api.loadManifest).mockResolvedValue({ ...caseManifest, artifact: { ...caseManifest.artifact, path: 'trace.fixture.json' },
    analysis_artifact: { ...caseManifest.analysis_artifact!, path: 'analysis.fixture.json' } });
  vi.mocked(api.loadTrace).mockResolvedValue(caseTrace);
  vi.mocked(api.loadAnalysis).mockResolvedValue(structuredClone(bakedAnalysis));
  vi.mocked(api.loadCombinationCase).mockRejectedValue(new Error('No combination evidence in this fixture'));
});
afterEach(() => { cleanup(); sessionStorage.clear(); useLangStore.setState({ lang: 'en' }); });

async function openVerdicts(lang: 'en' | 'es', focus: boolean) {
  useLangStore.setState({ lang });
  render(<MemoryRouter initialEntries={[`/app?case=${admitted.case_id}&view=explore`]}><App /></MemoryRouter>);
  if (focus) {
    const enter = await waitFor(() => {
      const button = document.querySelector<HTMLButtonElement>('[data-focus-enter]');
      expect(button).not.toBeNull();
      return button!;
    });
    fireEvent.click(enter);
    await waitFor(() => expect(document.querySelector('[data-focus-shell]')).not.toBeNull());
  }
  fireEvent.click(await screen.findByRole('tab', { name: lang === 'es' ? 'Veredictos' : 'Verdicts' }));
  const baked = await screen.findByText(/^Hurst R\/S =/u, { selector: 'p' });
  const title = screen.getByText(lang === 'es' ? 'Memoria y escalamiento (en vivo)' : 'Memory and scaling (live)', { exact: true });
  const live = title.closest('.cs-panel')!;
  expect(api.loadAnalysis).toHaveBeenCalledWith('analysis.fixture.json');
  expect(bakedAnalysis.fractal.hurst).toEqual({ rs: 0.29, dfa_alpha: 1.13, interpretation: rawInterpretation });
  return { baked, live };
}

describe.each(contexts)('Actual rendered finite-sample fractal interpretation ($lang, focus=$focus)', ({ lang, focus }) => {
  it('adversarial: baked estimates retain values and bounded language', async () => {
    const { baked } = await openVerdicts(lang, focus);
    expect([...baked.querySelectorAll('b')].map(node => node.textContent)).toEqual(lang === 'es' ? ['0,29', '1,13'] : ['0.29', '1.13']);
    expect(baked.textContent).toContain(limitations[lang]);
    expect(baked.textContent).not.toContain(rawInterpretation);
  });
  it('adversarial: live DFA retains its estimate without identifying population memory', async () => {
    const { live } = await openVerdicts(lang, focus);
    // This unchanged admitted history computes alpha 1.0102855763735232 in the real TS diagnostic.
    expect(live.querySelector('b')?.textContent).toBe(lang === 'es' ? '1,01' : '1.01');
    expect(live.textContent).toContain(limitations[lang]);
    expect(live.textContent).not.toContain('persistent memory');
    expect(live.textContent).not.toContain('memoria persistente');
    expect(live.querySelector('.cs-badge')?.textContent).toBe(lang === 'es' ? 'Estimación de escalamiento en muestra finita' : 'Finite-sample scaling estimate');
  });
});
