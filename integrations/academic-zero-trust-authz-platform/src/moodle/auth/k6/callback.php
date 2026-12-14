<?php
require_once(__DIR__ . '/../../config.php');
require_once(__DIR__ . '/lib.php');

$login = $SESSION->k6login ?? [];
unset($SESSION->k6login);
if (!is_enabled_auth('k6') || !getenv('K6_ISSUER') || !getenv('K6_BACKCHANNEL') ||
        (isloggedin() && !isguestuser()) || ($login['expires'] ?? 0) <= time() ||
        !is_string($_POST['state'] ?? null) || !hash_equals($login['state'], $_POST['state']) ||
        !is_string($_POST['code'] ?? null) || empty($_POST['code'])) {
    throw new moodle_exception('loginfailed', 'auth_k6', new moodle_url('/login/index.php'));
}

try {
    $base = getenv('K6_BACKCHANNEL') . '/protocol/openid-connect';
    // Moodle sets arg_separator.output to &amp; for HTML. OAuth form encoding needs a literal ampersand.
    $tokens = auth_k6_request($base . '/token', http_build_query([
        'grant_type' => 'authorization_code',
        'client_id' => 'k6-moodle',
        'redirect_uri' => $CFG->wwwroot . '/auth/k6/callback.php',
        'code_verifier' => $login['verifier'],
        'code' => $_POST['code'],
    ], '', '&'));
    $jwks = auth_k6_request($base . '/certs');
    $jwks['keys'] = array_filter($jwks['keys'], static function($key) {
        return ($key['use'] ?? '') === 'sig' && ($key['alg'] ?? '') === 'RS256';
    });
    $claims = \Firebase\JWT\JWT::decode($tokens['id_token'], \Firebase\JWT\JWK::parseKeySet($jwks));
    $username = $claims->preferred_username ?? '';
    $subjects = json_decode(file_get_contents('/opt/k6-subjects.json'), true, 8, JSON_THROW_ON_ERROR);
    if (!$username || ($claims->iss ?? '') !== getenv('K6_ISSUER') || ($claims->aud ?? '') !== 'k6-moodle' ||
            ($claims->azp ?? '') !== 'k6-moodle' || ($claims->exp ?? 0) <= time() ||
            !hash_equals($login['nonce'], $claims->nonce ?? '') || ($claims->email_verified ?? false) !== true ||
            !isset($subjects[$username]) || ($claims->sub ?? '') !== $subjects[$username] ||
            empty($tokens['access_token']) || empty($tokens['expires_in'])) {
        throw new RuntimeException();
    }
    $user = get_complete_user_data('username', $username, $CFG->mnet_localhost_id);
    if (!$user || $user->auth !== 'k6' || !$user->confirmed || $user->suspended || $user->deleted ||
            $user->username !== $username || $user->email !== ($claims->email ?? '') || is_siteadmin($user)) {
        throw new RuntimeException();
    }
} catch (Throwable $error) {
    throw new moodle_exception('loginfailed', 'auth_k6', new moodle_url('/login/index.php'));
}
complete_user_login($user);
$SESSION->k6access = [
    'userid' => $user->id,
    'token' => $tokens['access_token'],
    'expires' => time() + (int)$tokens['expires_in'],
];
redirect(new moodle_url('/my/'));
