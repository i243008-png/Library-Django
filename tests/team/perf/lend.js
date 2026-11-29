
import http from 'k6/http';
import { check, sleep } from 'k6';
import exec from 'k6/execution';

// --------------------------------------------------
// Configuration
// --------------------------------------------------

const BASE_URL = 'http://127.0.0.1:8000';
const LOGIN_URL = `${BASE_URL}/authentication/login/`;
const LEND_URL = `${BASE_URL}/order/lend/`;

const LIBRARIAN_EMAIL = 'librarian@library.com';
const LIBRARIAN_PASSWORD = 'admin123password';

const LOAN_DAYS = 14;

const WARMUP_SECONDS = 10;
const MEASURED_SECONDS = 60;
const SMOKE_SECONDS = 15;
const THINK_TIME_SECONDS = 0.5;

const VUS = Number(__ENV.VUS || 1);
const IS_SMOKE = __ENV.SMOKE === '1';

// k6 open() must be called in the init stage.
const ids = JSON.parse(open('./ids_current.json'));

export const options = {
    scenarios: {
        lend_test: {
            executor: 'constant-vus',
            vus: VUS,
            duration: IS_SMOKE
                ? `${SMOKE_SECONDS}s`
                : `${WARMUP_SECONDS + MEASURED_SECONDS}s`,
        },
    },

    thresholds: IS_SMOKE
        ? {}
        : {
            'http_req_duration{name:lend,phase:measured}': [
                'p(95)<500',
            ],
            'http_req_failed{name:lend,phase:measured}': [
                'rate<0.01',
            ],
        },
};

// --------------------------------------------------
// Helpers
// --------------------------------------------------

function getCookieValue(jar, cookieName) {
    const cookies = jar.cookiesForURL(BASE_URL);
    const cookie = cookies[cookieName];

    if (!cookie || cookie.length === 0) {
        return null;
    }

    const value = cookie[0];

    if (typeof value === 'string') {
        return value;
    }

    return value.value || null;
}

function getCsrfToken(html) {
    const match = html.match(
        /name=["']csrfmiddlewaretoken["'][^>]*value=["']([^"']+)["']/
    );

    if (match) {
        return match[1];
    }

    const reversedMatch = html.match(
        /value=["']([^"']+)["'][^>]*name=["']csrfmiddlewaretoken["']/
    );

    return reversedMatch ? reversedMatch[1] : null;
}

function decodeHtml(value) {
    return value
        .replace(/&nbsp;/g, ' ')
        .replace(/&amp;/g, '&')
        .replace(/&lt;/g, '<')
        .replace(/&gt;/g, '>')
        .replace(/&quot;/g, '"')
        .replace(/&#39;/g, "'")
        .replace(/&#x27;/g, "'");
}

function htmlToText(html) {
    return decodeHtml(
        html
            .replace(/<script[\s\S]*?<\/script>/gi, ' ')
            .replace(/<style[\s\S]*?<\/style>/gi, ' ')
            .replace(/<[^>]*>/g, ' ')
            .replace(/\s+/g, ' ')
    ).trim();
}

function extractReadableError(html) {
    const errors = [];

    const errorListRegex =
        /<ul[^>]*class=["'][^"']*errorlist[^"']*["'][^>]*>([\s\S]*?)<\/ul>/gi;

    let match;

    while ((match = errorListRegex.exec(html)) !== null) {
        const message = htmlToText(match[1]);

        if (message && !errors.includes(message)) {
            errors.push(message);
        }
    }

    const errorDivRegex =
        /<(?:div|p|span)[^>]*class=["'][^"']*(?:error|invalid)[^"']*["'][^>]*>([\s\S]*?)<\/(?:div|p|span)>/gi;

    while ((match = errorDivRegex.exec(html)) !== null) {
        const message = htmlToText(match[1]);

        if (
            message &&
            message.length < 500 &&
            !errors.includes(message)
        ) {
            errors.push(message);
        }
    }

    return errors.length > 0
        ? errors.join(' | ')
        : 'No recognizable Django errorlist found.';
}

// --------------------------------------------------
// Login
// --------------------------------------------------

function signIn() {
    const jar = http.cookieJar();

    const loginPage = http.get(LOGIN_URL, {
        jar,
        redirects: 0,
        tags: {
            name: 'login_page',
        },
    });

    if (loginPage.status !== 200) {
        throw new Error(
            `Login page failed. HTTP ${loginPage.status}`
        );
    }

    const loginToken = getCsrfToken(loginPage.body);
    const loginCsrfCookie = getCookieValue(jar, 'csrftoken');

    if (!loginToken || !loginCsrfCookie) {
        throw new Error(
            'Could not obtain login CSRF token or cookie.'
        );
    }

    const loginResponse = http.post(
        LOGIN_URL,
        {
            email: LIBRARIAN_EMAIL,
            password: LIBRARIAN_PASSWORD,
            csrfmiddlewaretoken: loginToken,
        },
        {
            jar,
            redirects: 0,
            headers: {
                'X-CSRFToken': loginToken,
                Referer: LOGIN_URL,
            },
            cookies: {
                csrftoken: loginCsrfCookie,
            },
            tags: {
                name: 'login',
            },
        }
    );

    if (loginResponse.status !== 302) {
        throw new Error(
            `Login failed. HTTP ${loginResponse.status}. ` +
            htmlToText(loginResponse.body).substring(0, 500)
        );
    }

    const sessionCookie = getCookieValue(jar, 'sessionid');
    const csrfCookie = getCookieValue(jar, 'csrftoken');

    if (!sessionCookie || !csrfCookie) {
        throw new Error(
            'Login succeeded but sessionid or csrftoken cookie is missing.'
        );
    }

    const lendPage = http.get(LEND_URL, {
        jar,
        redirects: 0,
        headers: {
            Referer: LOGIN_URL,
        },
        cookies: {
            csrftoken: csrfCookie,
            sessionid: sessionCookie,
        },
        tags: {
            name: 'lend_page',
        },
    });

    if (lendPage.status !== 200) {
        throw new Error(
            `Lend page failed. HTTP ${lendPage.status}`
        );
    }

    const lendToken = getCsrfToken(lendPage.body);
    const updatedCsrfCookie =
        getCookieValue(jar, 'csrftoken') || csrfCookie;

    if (!lendToken) {
        throw new Error(
            'Could not extract CSRF token from lending form.'
        );
    }

    return {
        token: lendToken,
        csrfCookie: updatedCsrfCookie,
        sessionCookie,
    };
}

// --------------------------------------------------
// Setup validation
// --------------------------------------------------

export function setup() {
    if (!ids.books || !ids.readers) {
        throw new Error(
            'ids_current.json must contain books and readers arrays.'
        );
    }

    if (
        ids.books.length < VUS ||
        ids.readers.length < VUS
    ) {
        throw new Error(
            `Insufficient seed data for ${VUS} VUs.`
        );
    }

    for (let i = 0; i < VUS; i++) {
        if (!ids.readers[i] || ids.readers[i].length === 0) {
            throw new Error(
                `Reader pool for VU ${i + 1} is empty.`
            );
        }
    }

    const health = http.get(
        `${BASE_URL}/api/v1/version/`,
        {
            tags: {
                name: 'setup_check',
            },
        }
    );

    if (health.status !== 200) {
        throw new Error(
            `Application unavailable. HTTP ${health.status}`
        );
    }

    return {
        books: ids.books,
        readers: ids.readers,
    };
}

// --------------------------------------------------
// Virtual user state
// --------------------------------------------------

let session = null;
let nextReader = 0;
let vuStartTime = null;

// --------------------------------------------------
// Main scenario
// --------------------------------------------------

export default function (data) {
    if (session === null) {
        session = signIn();
        vuStartTime = Date.now();
    }

    const vuIndex = exec.vu.idInInstance - 1;

    const bookId = data.books[vuIndex];
    const readerPool = data.readers[vuIndex];

    if (!bookId || !readerPool) {
        throw new Error(
            `Missing book or reader pool for VU ${vuIndex + 1}.`
        );
    }

    if (nextReader >= readerPool.length) {
        throw new Error(
            `Reader pool exhausted for VU ${vuIndex + 1}.`
        );
    }

    const readerId = readerPool[nextReader];
    nextReader++;

    const elapsedSeconds =
        (Date.now() - vuStartTime) / 1000;

    const phase = elapsedSeconds < WARMUP_SECONDS
        ? 'warmup'
        : 'measured';

    const response = http.post(
        LEND_URL,
        {
            csrfmiddlewaretoken: session.token,
            reader: readerId,
            book: bookId,
            days: LOAN_DAYS,
        },
        {
            redirects: 0,

            headers: {
                'X-CSRFToken': session.token,
                Referer: LEND_URL,
            },

            cookies: {
                csrftoken: session.csrfCookie,
                sessionid: session.sessionCookie,
            },

            tags: {
                name: 'lend',
                phase,
            },

            responseCallback: http.expectedStatuses(302),
        }
    );

    check(response, {
        'lend returns HTTP 302': (res) => res.status === 302,
    });

    if (response.status !== 302) {
        console.error(
            `LEND FAILED | ` +
            `VU: ${exec.vu.idInInstance} | ` +
            `Reader: ${readerId} | ` +
            `Book: ${bookId} | ` +
            `Status: ${response.status} | ` +
            `Location: ${response.headers.Location || 'none'} | ` +
            `Form errors: ${extractReadableError(response.body || '')}`
        );
    }

    sleep(THINK_TIME_SECONDS);
}
