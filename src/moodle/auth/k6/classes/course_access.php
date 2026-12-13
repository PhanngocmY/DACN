<?php
namespace auth_k6;

defined('MOODLE_INTERNAL') || die();

final class course_access {
    // Per PHP request only. A later request must check the current policy again.
    private static array $approved = [];

    /** Evaluate even the requests Moodle would redirect to enrolment before after_require_login. */
    public static function before_course_page(\core\hook\after_config $hook): void {
        global $DB, $SCRIPT;
        if (CLI_SCRIPT || !in_array($SCRIPT, ['/course/view.php', '/course/edit.php'], true) ||
                !isloggedin() || isguestuser() || is_siteadmin()) {
            return;
        }
        $id = optional_param('id', 0, PARAM_INT);
        $match = $id ? ['id' => $id] : [];
        if ($SCRIPT === '/course/view.php') {
            // Match Moodle 4.5 course/view.php lookup precedence.
            $name = optional_param('name', '', PARAM_TEXT);
            $idnumber = optional_param('idnumber', '', PARAM_RAW);
            if ($name !== '') {
                $match = ['shortname' => $name];
            } else if ($idnumber !== '') {
                $match = ['idnumber' => $idnumber];
            }
        }
        if ($match && ($course = $DB->get_record('course', $match, 'id, shortname'))) {
            self::check($course);
        }
    }

    public static function check(object $course): void {
        global $CFG, $SESSION, $USER, $SCRIPT;
        if (CLI_SCRIPT || empty($course->id) || $course->id == SITEID || is_siteadmin()) {
            return;
        }
        $action = in_array($SCRIPT, ['/course/edit.php', '/course/modedit.php'], true) ? 'edit' : 'view';
        $key = $USER->id . ':' . $course->id . ':' . $action . ':' . $course->shortname;
        if (isset(self::$approved[$key])) {
            return;
        }
        $status = 401;
        $session = $SESSION->k6access ?? [];
        if ($USER->auth === 'k6' && ($session['userid'] ?? null) == $USER->id &&
                ($session['expires'] ?? 0) > time() && !empty($session['token'])) {
            $status = 503;
            require_once($CFG->dirroot . '/auth/k6/lib.php');
            $resource = ['type' => 'course', 'id' => $course->shortname];
            try {
                $reply = auth_k6_request(getenv('K6_API_URL') . '/v1/authorize/compare',
                    json_encode(compact('action', 'resource'), JSON_THROW_ON_ERROR),
                    ['Content-Type: application/json', 'Authorization: Bearer ' . $session['token']]);
                $status = self::decision_status($reply, $USER->username, $action, $course->shortname);
                if ($status === 200) {
                    self::$approved[$key] = true;
                    return;
                }
            } catch (\Throwable $error) {
                // Do not include tokens or upstream payloads in the page error.
            }
        }
        // During after_config Moodle's exception renderer would turn a policy denial into HTTP 500.
        if (AJAX_SCRIPT || WS_SERVER || !in_array($SCRIPT, ['/course/view.php', '/course/edit.php'], true)) {
            throw new \moodle_exception('accessdenied', 'auth_k6');
        }
        http_response_code($status);
        header('Content-Type: text/html; charset=utf-8');
        header('Cache-Control: no-store');
        $message = get_string(match ($status) {
            401 => 'expired',
            403 => 'accessdenied',
            default => 'unavailable',
        }, 'auth_k6');
        echo '<!doctype html><html lang="' . s(current_language()) . '"><meta charset="utf-8">';
        echo '<meta name="viewport" content="width=device-width,initial-scale=1"><title>Moodle LMS</title>';
        echo '<main data-k6-status="' . $status . '"><h1>Moodle LMS</h1><p>' . s($message) . '</p>';
        echo \html_writer::link(new \moodle_url('/my/'), get_string('myhome')) . '</main></html>';
        exit;
    }

    public static function decision_status(array $reply, string $username, string $action, string $course): int {
        if (($reply['auth_mode'] ?? '') !== 'bearer_jwt' || ($reply['subject'] ?? '') !== $username ||
                ($reply['action'] ?? '') !== $action || ($reply['resource']['type'] ?? '') !== 'course' ||
                ($reply['resource']['id'] ?? '') !== $course || ($reply['consistent'] ?? false) !== true ||
                !is_array($reply['results'] ?? null) || count($reply['results']) !== 3) {
            return 503;
        }
        $allow = $reply['results']['keycloak']['allow'] ?? null;
        if (!is_bool($allow)) {
            return 503;
        }
        foreach (['keycloak', 'opa', 'cedar'] as $engine) {
            $result = $reply['results'][$engine] ?? [];
            if (($result['engine'] ?? '') !== $engine || ($result['status'] ?? '') !== 'ok' ||
                    ($result['allow'] ?? null) !== $allow || ($result['decision'] ?? '') !== ($allow ? 'allow' : 'deny')) {
                return 503;
            }
        }
        return $allow ? 200 : 403;
    }
}
