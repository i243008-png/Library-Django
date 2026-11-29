import { expect, test, Page } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';
import { LIBRARIAN, READER, apiList, idOfBook, idOfUser, signIn } from './helpers';

// Access matrix: what each role gets from the pages and API endpoints of the two workflows.
// The expected values are the rules written in the code (decorators and permission classes):
//   pages:  not signed in -> redirect to the sign-in page; signed in without the role -> 404
//   API:    not signed in -> 401; signed in without the role -> 403; another reader's loan -> 404
// The requests only read, or send an empty body that is refused or rejected, so no data changes.
// Start from the baseline: `npm run reset`, then `npm run security`.
// Results: tests/team/evidence/security/access-matrix-results.json and access-matrix.md.

type Role = 'anonymous' | 'reader' | 'librarian';

let ownLoan = 0; // reader@library.com's Kobzar loan
let otherLoan = 0; // alice@library.com's 1984 loan: another reader's loan for reader@library.com

type Case = {
  label: string;
  method: 'GET' | 'POST' | 'PATCH' | 'DELETE';
  path: () => string;
  expected: Record<Role, number>;
};

const NOBODY = 999999; // a loan id that does not exist

const CASES: Case[] = [
  { label: 'GET /order/lend/', method: 'GET', path: () => '/order/lend/', expected: { anonymous: 302, reader: 404, librarian: 200 } },
  { label: 'GET /order/all/', method: 'GET', path: () => '/order/all/', expected: { anonymous: 302, reader: 404, librarian: 200 } },
  { label: 'GET /order/my/', method: 'GET', path: () => '/order/my/', expected: { anonymous: 302, reader: 200, librarian: 200 } },
  { label: 'GET /order/close/{id}/', method: 'GET', path: () => `/order/close/${otherLoan}/`, expected: { anonymous: 302, reader: 404, librarian: 200 } },
  { label: 'GET /order/update/{id}/', method: 'GET', path: () => `/order/update/${otherLoan}/`, expected: { anonymous: 302, reader: 404, librarian: 200 } },
  { label: 'GET /order/reservations/desk/', method: 'GET', path: () => '/order/reservations/desk/', expected: { anonymous: 302, reader: 404, librarian: 200 } },
  { label: 'GET /book/', method: 'GET', path: () => '/book/', expected: { anonymous: 302, reader: 200, librarian: 200 } },
  { label: 'GET /api/v1/order/', method: 'GET', path: () => '/api/v1/order/', expected: { anonymous: 401, reader: 200, librarian: 200 } },
  { label: 'POST /api/v1/order/ (empty body)', method: 'POST', path: () => '/api/v1/order/', expected: { anonymous: 401, reader: 403, librarian: 400 } },
  { label: 'PATCH /api/v1/order/{missing id}/', method: 'PATCH', path: () => `/api/v1/order/${NOBODY}/`, expected: { anonymous: 401, reader: 403, librarian: 404 } },
  { label: 'DELETE /api/v1/order/{missing id}/', method: 'DELETE', path: () => `/api/v1/order/${NOBODY}/`, expected: { anonymous: 401, reader: 403, librarian: 404 } },
  { label: "GET /api/v1/order/{own loan}/", method: 'GET', path: () => `/api/v1/order/${ownLoan}/`, expected: { anonymous: 401, reader: 200, librarian: 200 } },
  { label: "GET /api/v1/order/{another reader's loan}/", method: 'GET', path: () => `/api/v1/order/${otherLoan}/`, expected: { anonymous: 401, reader: 404, librarian: 200 } },
  { label: 'GET /api/v1/user/', method: 'GET', path: () => '/api/v1/user/', expected: { anonymous: 401, reader: 403, librarian: 200 } },
  { label: 'GET /api/v1/book/', method: 'GET', path: () => '/api/v1/book/', expected: { anonymous: 401, reader: 200, librarian: 200 } },
  { label: 'POST /api/v1/book/ (empty body)', method: 'POST', path: () => '/api/v1/book/', expected: { anonymous: 401, reader: 403, librarian: 400 } },
  { label: 'GET /api/v1/version/', method: 'GET', path: () => '/api/v1/version/', expected: { anonymous: 200, reader: 200, librarian: 200 } },
];

type Result = { role: Role; request: string; expected: number; actual: number; ok: boolean; note: string };
const results: Result[] = [];

async function csrfToken(page: Page): Promise<string> {
  const cookies = await page.context().cookies();
  return cookies.find((c) => c.name === 'csrftoken')?.value ?? '';
}

async function runCases(page: Page, role: Role) {
  for (const c of CASES) {
    const options: Parameters<Page['request']['fetch']>[1] = { method: c.method, maxRedirects: 0, failOnStatusCode: false };
    if (c.method !== 'GET') {
      options.headers = { 'X-CSRFToken': await csrfToken(page), 'Content-Type': 'application/json' };
      if (c.method !== 'DELETE') options.data = {};
    }
    const response = await page.request.fetch(c.path(), options);
    const actual = response.status();
    let note = '';
    if (actual === 302) {
      note = `redirects to ${response.headers()['location'] ?? '(no location)'}`;
      expect.soft(response.headers()['location'] ?? '', `${role}: ${c.label}`).toContain('/authentication/login/');
    }
    results.push({ role, request: c.label, expected: c.expected[role], actual, ok: actual === c.expected[role], note });
    expect.soft(actual, `${role}: ${c.label}`).toBe(c.expected[role]);
  }
}

function markdown(): string {
  const roles: Role[] = ['anonymous', 'reader', 'librarian'];
  const lines = [
    '# Access matrix (results)',
    '',
    `Run: ${new Date().toISOString()}. Each cell: expected, then actual. Expected values are the rules written in the code.`,
    '',
    '| Request | Anonymous | Reader | Librarian |',
    '| --- | --- | --- | --- |',
  ];
  for (const c of CASES) {
    const cells = roles.map((role) => {
      const r = results.find((x) => x.role === role && x.request === c.label);
      if (!r) return 'not run';
      return `${r.expected} / ${r.actual} ${r.ok ? 'OK' : 'MISMATCH'}`;
    });
    lines.push(`| ${c.label} | ${cells.join(' | ')} |`);
  }
  return lines.join('\n') + '\n';
}

test.describe.configure({ mode: 'serial' });

test.afterAll(() => {
  const dir = path.resolve(__dirname, '..', '..', 'evidence', 'security');
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, 'access-matrix-results.json'), JSON.stringify({ run: new Date().toISOString(), results }, null, 2));
  fs.writeFileSync(path.join(dir, 'access-matrix.md'), markdown());
});

test.describe('Access matrix', () => {
  test('set-up: find the ids of two baseline loans', async ({ page }) => {
    await signIn(page, LIBRARIAN);
    const oleh = await idOfUser(page, 'reader@library.com');
    const alice = await idOfUser(page, 'alice@library.com');
    const kobzar = await idOfBook(page, 'Kobzar');
    const nineteen = await idOfBook(page, '1984');
    const loans = await apiList(page, '/api/v1/order/');
    ownLoan = loans.find((l) => l.user === oleh && l.book === kobzar)?.id;
    otherLoan = loans.find((l) => l.user === alice && l.book === nineteen)?.id;
    expect(ownLoan, "reader@library.com's Kobzar loan is needed").toBeTruthy();
    expect(otherLoan, "alice@library.com's 1984 loan is needed").toBeTruthy();
  });

  test('anonymous (not signed in)', async ({ page }) => {
    await runCases(page, 'anonymous');
  });

  test('reader (reader@library.com)', async ({ page }) => {
    await signIn(page, READER);
    await runCases(page, 'reader');
  });

  test('librarian (librarian@library.com)', async ({ page }) => {
    await signIn(page, LIBRARIAN);
    await runCases(page, 'librarian');
  });

  test('a signed-in librarian request without the CSRF token is refused', async ({ page }) => {
    await signIn(page, LIBRARIAN);
    const response = await page.request.fetch('/api/v1/order/', { method: 'POST', data: {}, failOnStatusCode: false });
    results.push({ role: 'librarian', request: 'POST /api/v1/order/ without CSRF token', expected: 403, actual: response.status(), ok: response.status() === 403, note: '' });
    expect(response.status()).toBe(403);
  });

  test('security headers of the sign-in page', async ({ page }) => {
    const response = await page.request.get('/authentication/login/', { failOnStatusCode: false });
    const headers = response.headers();
    const wanted = ['x-content-type-options', 'x-frame-options', 'content-security-policy', 'strict-transport-security', 'referrer-policy'];
    const dir = path.resolve(__dirname, '..', '..', 'evidence', 'security');
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(
      path.join(dir, 'security-headers.json'),
      JSON.stringify({ run: new Date().toISOString(), url: '/authentication/login/', headers: Object.fromEntries(wanted.map((h) => [h, headers[h] ?? null])) }, null, 2),
    );
    expect.soft(headers['x-content-type-options']).toBe('nosniff');
    expect.soft(headers['x-frame-options']).toBeTruthy();
  });
});
