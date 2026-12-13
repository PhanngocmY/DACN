"""Exercise real K6 login forms and course decisions on the isolated loopback lab only."""

import base64
import hashlib
from html.parser import HTMLParser
from http.cookiejar import CookieJar, DefaultCookiePolicy
from pathlib import Path
import re
import secrets
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPCookieProcessor, HTTPRedirectHandler, ProxyHandler, build_opener

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.verification.support import load_sample_data
from scripts.verification.verify_engines import load_keycloak_password, request

MOODLE = 'http://127.0.0.1:18080'
API = 'http://127.0.0.1:18000'
OIDC = MOODLE + '/realms/k6-lab/protocol/openid-connect'
CALLBACK = MOODLE + '/auth/k6/callback.php'
LOGIN = MOODLE + '/login/index.php'


class LocalRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith(MOODLE + '/'):
            raise RuntimeError('Unexpected redirect outside SSO lab')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Page(HTMLParser):
    def __init__(self, response):
        super().__init__()
        self.path = urlsplit(response.geturl()).path
        self.status = response.status
        self.links = []
        self.fields = {}
        self.action = ''
        self.text = response.read().decode()
        self.feed(self.text)

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == 'a':
            self.links.append(data.get('href', ''))
        if tag == 'form':
            self.action = data.get('action', '')
        if tag == 'input' and data.get('type', '').lower() == 'hidden':
            self.fields[data.get('name')] = data.get('value', '')


class LoopbackCookies(DefaultCookiePolicy):
    def return_ok_secure(self, cookie, request):
        # Keycloak sets Secure on loopback. Only emulate this for the fixed local IdP.
        return (request.full_url.startswith(MOODLE + '/realms/k6-lab/')
                or super().return_ok_secure(cookie, request))


def browser():
    return build_opener(ProxyHandler({}), LocalRedirects(), HTTPCookieProcessor(CookieJar(LoopbackCookies())))


def visit(client, url, fields=None):
    try:
        response = client.open(url, data=urlencode(fields).encode() if fields else None, timeout=30)
    except HTTPError as error:
        response = error
    with response:
        return Page(response)


def sign_in(client, url, name, password):
    login = visit(client, url)
    if login.status != 200 or not login.action.startswith(MOODLE + '/realms/k6-lab/login-actions/authenticate?'):
        raise RuntimeError(f'Keycloak login form missing at {login.path} ({login.status})')
    post = visit(client, login.action, {'username': name, 'password': password})
    if post.action != CALLBACK or not post.fields.get('code'):
        raise RuntimeError(f'Expected authorization code for {name} ({post.status})')
    return post.fields


def benchmark_tokens(users):
    """Acquire one code + PKCE token per fixture before measurement. Never export tokens."""
    password = load_keycloak_password()
    tokens = {}
    for name in sorted(users):
        verifier = secrets.token_hex(32)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
        state = secrets.token_hex(32)
        params = dict(client_id='k6-moodle', redirect_uri=CALLBACK, response_type='code',
                      response_mode='form_post', scope='openid profile email', state=state,
                      code_challenge_method='S256', code_challenge=challenge)
        fields = sign_in(browser(), OIDC + '/auth?' + urlencode(params), name, password)
        if fields.get('state') != state:
            raise RuntimeError('OIDC state mismatch')
        status, body = request(OIDC + '/token', form=dict(
            grant_type='authorization_code', client_id='k6-moodle', redirect_uri=CALLBACK,
            code=fields['code'], code_verifier=verifier))
        if status != 200 or not body.get('access_token'):
            raise RuntimeError(f'Code exchange failed ({status})')
        tokens[name] = body['access_token']
    return tokens


def audit(name):
    status, body = request(API + '/v1/audit/logs?' + urlencode(dict(subject=name, limit=10)))
    if status != 200:
        raise RuntimeError('Audit unavailable')
    return {row['request_id']: row for row in body['items']}


def verify_page(client, name, code, action, allowed, url):
    before = audit(name)
    page = visit(client, url)
    after = audit(name)
    events = [after[key] for key in after.keys() - before.keys()]
    expected = 'allow' if allowed else 'deny'
    if (len(events) != 3 or {row['engine'] for row in events} != {'cedar', 'opa', 'keycloak'}
            or not events[0].get('comparison_id') or len({row.get('comparison_id') for row in events}) != 1
            or not all(row['auth_mode'] == 'bearer_jwt' and row['action'] == action
                       and row['status'] == 'ok' and row['resource'] == {'type': 'course', 'id': code}
                       and row['decision'] == expected for row in events)):
        raise RuntimeError(f'{name} {code} {action} expected three linked {expected} results, got {len(events)}')
    marker = 'id="page-course-view-' if action == 'view' else 'id="page-course-edit"'
    if allowed:
        if page.status != 200 or marker not in page.text or 'errorbox' in page.text:
            raise RuntimeError(f'{name} {code} {action} unexpected page {page.status} {page.path}')
    elif page.status != 403 or 'data-k6-status="403"' not in page.text:
        raise RuntimeError(f'{name} {code} missing K6 access denial')
    print(name, code, action, expected, events[0]['comparison_id'])
    return page


def verify_entry_points():
    for language, label in [('vi', 'Đăng nhập'), ('en', 'Sign in')]:
        page = visit(browser(), LOGIN + '?lang=' + language)
        if (page.status != 200 or label not in page.text or 'type="password"' not in page.text
                or not page.action.startswith(MOODLE + '/realms/k6-lab/login-actions/authenticate?')
                or any('/admin/' in link or 'loginredirect=0' in link for link in page.links)):
            raise RuntimeError(f'Unexpected Moodle login for {language}, HTTP {page.status} {page.path}')
    for path in ('/admin/master/console/', '/admin/realms/', '/realms/master/', '/realms/k6-lab/account/'):
        if visit(browser(), MOODLE + path).status != 404:
            raise RuntimeError(f'Unexpected gateway route {path}')
    print('PASS Moodle VI/EN, same-origin sign-in, no Keycloak administration routes')


def main():
    verify_entry_points()
    data = load_sample_data()
    password = load_keycloak_password()
    status, _ = request(API + '/v1/authorize', payload={
        'engine': 'cedar', 'subject': 'gv_cntt_01', 'action': 'view',
        'resource': {'type': 'course', 'id': 'LMS-ATTT01'},
    })
    if status != 401:
        raise RuntimeError('SSO API accepted a subject without a bearer token')
    for name in data['users']:
        client = browser()
        fields = sign_in(client, LOGIN, name, password)
        rejected = visit(browser(), CALLBACK, fields)
        if rejected.status < 400 or rejected.path != '/auth/k6/callback.php':
            raise RuntimeError('Expected cross-session rejection')
        home = visit(client, CALLBACK, fields)
        if home.status != 200 or home.path != '/my/':
            raise RuntimeError(f'{name} login failed ({home.status} {home.path})')
        for code, course in data['courses'].items():
            teacher = name in course['instructors']
            allowed = teacher or (name in course['enrolled'] and name not in course['unenrolled'])
            page = verify_page(client, name, code, 'view', allowed, MOODLE + '/course/view.php?name=' + code)
            if allowed:
                course_id = re.search(r'\bcourse-(\d+)\b', page.text)[1]
                verify_page(client, name, code, 'edit', teacher, MOODLE + '/course/edit.php?id=' + course_id)
    print('PASS Moodle login, 16 course checks, 48 linked audit rows')


if __name__ == '__main__':
    main()
