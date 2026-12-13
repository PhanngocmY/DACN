<?php
require_once(__DIR__ . '/../../config.php');
if (!confirm_sesskey() || optional_param('errorcode', 0, PARAM_INT)) {
    throw new moodle_exception('loginfailed', 'auth_k6', new moodle_url('/login/index.php'));
}
if (!is_enabled_auth('k6') || !getenv('K6_ISSUER') || (isloggedin() && !isguestuser())) {
    throw new moodle_exception('loginfailed', 'auth_k6');
}
$state = bin2hex(random_bytes(32));
$nonce = bin2hex(random_bytes(32));
$verifier = bin2hex(random_bytes(32));
$SESSION->k6login = compact('state', 'nonce', 'verifier') + ['expires' => time() + 300];
redirect(new moodle_url(getenv('K6_ISSUER') . '/protocol/openid-connect/auth', [
    'client_id' => 'k6-moodle',
    'redirect_uri' => $CFG->wwwroot . '/auth/k6/callback.php',
    'ui_locales' => current_language() === 'vi' ? 'vi' : 'en',
    'prompt' => 'login',
    'scope' => 'openid profile email',
    'response_type' => 'code',
    'response_mode' => 'form_post',
    'state' => $state,
    'nonce' => $nonce,
    'code_challenge_method' => 'S256',
    'code_challenge' => rtrim(strtr(base64_encode(hash('sha256', $verifier, true)), '+/', '-_'), '='),
]));
