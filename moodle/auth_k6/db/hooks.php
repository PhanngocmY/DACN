<?php
defined('MOODLE_INTERNAL') || die();

$callbacks = [
    [
        'hook' => \core\hook\after_config::class,
        'callback' => [\auth_k6\course_access::class, 'before_course_page'],
    ],
];
