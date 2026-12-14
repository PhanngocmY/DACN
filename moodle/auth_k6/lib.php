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
    $raw = curl_exec($ch);
    $status = (int)curl_getinfo($ch, CURLINFO_HTTP_CODE);
    if ($raw === false || $status === 0) {
        throw new RuntimeException('K6 back-channel unavailable');
    }
    $decoded = null;
    if ($raw !== '') {
        try {
            $decoded = json_decode($raw, true, 32, JSON_THROW_ON_ERROR);
        } catch (\JsonException $e) {
            if ($status === 200) {
                throw new RuntimeException('Invalid K6 JSON response', 0, $e);
            }
        }
    }
    if ($status === 200 && !is_array($decoded)) {
        throw new RuntimeException('Invalid K6 JSON payload');
    }
    return ['status' => $status, 'body' => is_array($decoded) ? $decoded : []];
}

function auth_k6_after_require_login($courseorid, $autologinguest, $cm, $setwantsurltome, $preventredirect) {
    global $COURSE;
    \auth_k6\course_access::check($COURSE);
}
