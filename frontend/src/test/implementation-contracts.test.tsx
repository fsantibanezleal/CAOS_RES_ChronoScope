// @vitest-environment jsdom
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { afterEach, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import { useLangStore } from '@fasl-work/caos-app-shell';
import ImplementationCurrent from '../pages/ImplementationCurrent';

vi.hoisted(() => {
  vi.stubGlobal('matchMedia', () => ({ matches: false, addEventListener() {}, removeEventListener() {} }));
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} });
});

const catalog = readFileSync(resolve('../docs/contracts/catalog.md'), 'utf8').split('## History')[0];
const boundaries = catalog.split('\n').filter(line => line.startsWith('|')).map(line =>
  line.split('|').slice(1, -1).map(cell => cell.trim()),
).filter(cells => /^\d+\.\d+\.\d+$/.test(cells[1] ?? ''));

afterEach(() => { cleanup(); useLangStore.setState({ lang: 'en' }); });

it.each(['en', 'es'] as const)('shows every current contract, version and schema in %s', lang => {
  useLangStore.setState({ lang });
  render(<MemoryRouter><ImplementationCurrent /></MemoryRouter>);
  fireEvent.click(screen.getByRole('tab', { name: lang === 'es' ? 'Límites' : 'Boundaries' }));
  fireEvent.click(screen.getByRole('tab', { name: lang === 'es' ? 'Contratos' : 'Contracts' }));
  const table = screen.getByRole('table');
  const rows = within(table).getAllByRole('row').slice(1);
  expect(boundaries.length).toBeGreaterThan(0);
  expect(rows).toHaveLength(boundaries.length);
  for (const [id, version, , schema] of boundaries) {
    const row = within(table).getByRole('rowheader', { name: id }).closest('tr')!;
    expect(within(row).getByText(version, { exact: true })).toBeTruthy();
    expect(within(row).getByText(schema.split('/').at(-1)!, { exact: true })).toBeTruthy();
  }
});
