// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, useLocation } from 'react-router';
import App from '../App';
import { useLangStore } from '@fasl-work/caos-app-shell';
import executive from '../../../content/executive.json';

vi.hoisted(() => {
  vi.stubGlobal('matchMedia', () => ({ matches: false, addEventListener() {}, removeEventListener() {} }));
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} });
});
const originalFonts = Object.getOwnPropertyDescriptor(document, 'fonts');

function Location() {
  const loc = useLocation();
  return <output data-testid="location">{loc.pathname}{loc.search}{loc.hash}</output>;
}
function mount(path: string) {
  return render(<MemoryRouter initialEntries={[path]}><App /><Location /></MemoryRouter>);
}
beforeEach(() => {
  useLangStore.setState({ lang: 'en' });
  Object.defineProperty(document, 'fonts', {
    configurable: true,
    value: { addEventListener() {}, removeEventListener() {}, ready: Promise.resolve() },
  });
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} });
  vi.stubGlobal('matchMedia', () => ({ matches: false, addEventListener() {}, removeEventListener() {} }));
  vi.stubGlobal('fetch', () => Promise.reject(new Error('No data service in navigation test')));
});
afterEach(() => {
  useLangStore.setState({ lang: 'en' });
  cleanup();
  if (originalFonts) Object.defineProperty(document, 'fonts', originalFonts);
  else Reflect.deleteProperty(document, 'fonts');
  vi.unstubAllGlobals();
});

describe('Actual product routing and document shell', () => {
  it('adversarial: root and unknown links resolve to the executive introduction', async () => {
    for (const path of ['/', '/a-route-that-does-not-exist']) {
      mount(path);
      await waitFor(() => expect(screen.getByTestId('location').textContent).toBe('/introduction'));
      expect(screen.getByRole('tab', { name: /^Executive$/ }).getAttribute('aria-selected')).toBe('true');
      expect(screen.getByRole('tab', { name: /^Technical$/ })).toBeTruthy();
      cleanup();
    }
  });
  it('renders unquantified executive causes with native bilingual notes and no magnitude bars', () => {
    for (const lang of ['en', 'es'] as const) {
      useLangStore.setState({ lang });
      const view = mount('/introduction');
      expect(view.container.querySelector('[data-executive-schema]')?.getAttribute('data-executive-schema')).toBe('2.1.0');
      const rows = [...view.container.querySelectorAll('[data-exec-item="pain.causes"]')];
      expect(rows).toHaveLength(3);
      rows.forEach((row, index) => {
        expect(row.getAttribute('data-exec-weight')).toBe('unquantified');
        expect(row.textContent).toContain(lang === 'en' ? 'Not quantified' : 'Sin cuantificar');
        expect(row.textContent).toContain(executive.pain.causes[index].weight_note[lang]);
        expect(row.querySelector('.caos-exec-bar')).toBeNull();
        expect(row.textContent).not.toMatch(/\d+%/u);
      });
      cleanup();
    }
  });
  it('adversarial: an old root app link preserves its case query and fragment', async () => {
    mount('/?case=REAL_m4_daily#forecast');
    await waitFor(() => expect(screen.getByTestId('location').textContent).toBe('/app?case=REAL_m4_daily#forecast'));
    expect(screen.getByRole('heading', { name: /^Forecasting atlas$/ })).toBeTruthy();
  });
  it('adversarial: landing choice does not change the six header destinations or their order', () => {
    const view = mount('/introduction');
    const routes = [...view.container.querySelectorAll('header a')].map(a => a.getAttribute('href'));
    expect(routes.filter(h => ['/app', '/introduction', '/methodology', '/implementation', '/experiments', '/benchmark'].includes(h ?? '')))
      .toEqual(['/app', '/introduction', '/methodology', '/implementation', '/experiments', '/benchmark']);
  });
  it('adversarial: all documentation routes retain the shared full width document boundary', () => {
    for (const path of ['/introduction', '/methodology', '/implementation', '/experiments', '/benchmark']) {
      const view = mount(path);
      const doc = view.container.querySelector('[data-doc-page]');
      expect(doc?.classList.contains('wide'), path).toBe(true);
      cleanup();
    }
  });
  it('adversarial: the atlas entry links directly to the source-preserving story without embedding another tab tree', () => {
    const view = mount('/app?source=synthetic&case=A&focus=0');
    const link = screen.getByRole('link', { name: 'Guided evidence walkthrough' });
    expect(link.getAttribute('href')).toBe('/story/system?source=synthetic&case=A');
    expect(view.container.querySelector('[data-story]')).toBeNull();
  });
  it('adversarial: story keyboard navigation preserves the selected generator and exits to the actual atlas', async () => {
    const view = mount('/story/system?source=synthetic');
    const story = view.container.querySelector('[data-story]')!;
    expect(story.getAttribute('data-story-step')).toBe('system');
    fireEvent.keyDown(story, { key: 'End' });
    await waitFor(() => expect(screen.getByTestId('location').textContent).toBe('/story/decision?source=synthetic'));
    fireEvent.keyDown(view.container.querySelector('[data-story]')!, { key: 'Home' });
    await waitFor(() => expect(screen.getByTestId('location').textContent).toBe('/story/system?source=synthetic'));
    fireEvent.click(screen.getByRole('button', { name: 'Return to exploration' }));
    await waitFor(() => expect(screen.getByTestId('location').textContent).toBe('/app?source=synthetic&view=explore'));
    expect(screen.getByRole('tab', { name: 'Explore' }).getAttribute('aria-selected')).toBe('true');
  });
  it('adversarial: linked scene selection and panel selection use the same source object', () => {
    const view = mount('/story/system?source=synthetic');
    const scene = view.container.querySelector('[data-linked-view="scene"][data-linked-id="prefix"]')!;
    const panel = view.container.querySelector('[data-linked-view="panel"][data-linked-id="prefix"]')!;
    fireEvent.click(scene);
    expect(panel.getAttribute('data-linked-selected')).toBe('true');
    fireEvent.click(view.container.querySelector('[data-linked-view="panel"][data-linked-id="target"]')!);
    expect(view.container.querySelector('[data-linked-view="scene"][data-linked-id="target"]')!.getAttribute('data-linked-selected')).toBe('true');
    fireEvent.click(panel);
    expect(scene.getAttribute('data-linked-selected')).toBe('true');
  });

});
