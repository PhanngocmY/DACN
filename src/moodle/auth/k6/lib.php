<?php
defined('MOODLE_INTERNAL') || die();

// Back-channel endpoints come exclusively from the lab deployment, never from discovery or user input.
function auth_k6_request(string $url, ?string $post = null, array $headers = []): array {
    $ch = curl_init($url);
    curl_setopt_array($ch, [
        CURLOPT_CONNECTTIMEOUT => 2,
        CURLOPT_TIMEOUT => 8,
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_FOLLOWLOCATION => false,
        CURLOPT_HTTPHEADER => $headers,
        CURLOPT_PROXY => '',
    ]);
    if ($post !== null) {
        curl_setopt($ch, CURLOPT_POSTFIELDS, $post);
    }
    $body = curl_exec($ch);
    if ($body === false || curl_getinfo($ch, CURLINFO_HTTP_CODE) !== 200) {
        throw new RuntimeException('K6 back-channel unavailable');
    }
    return json_decode($body, true, 32, JSON_THROW_ON_ERROR);
}

function auth_k6_after_require_login($courseorid, $autologinguest, $cm, $setwantsurltome, $preventredirect) {
    global $COURSE;
    \auth_k6\course_access::check($COURSE);
}
