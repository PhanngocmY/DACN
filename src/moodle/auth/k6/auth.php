<?php
defined('MOODLE_INTERNAL') || die();
require_once($CFG->libdir . '/authlib.php');

class auth_plugin_k6 extends auth_plugin_base {
    public function __construct() {
        $this->authtype = 'k6';
        $this->config = get_config('auth_k6');
    }

    public function user_login($username, $password) {
        return false;
    }

    public function is_internal() {
        return false;
    }

    public function prevent_local_passwords() {
        return true;
    }

    public function loginpage_hook() {
        global $CFG;
        if (!getenv('K6_ISSUER')) {
            return;
        }
        // Let Moodle handle loginredirect=0, session tests and administrator POSTs.
        // These overrides apply only to this login request in the isolated SSO lab.
        $CFG->guestloginbutton = 0;
        if (!isloggedin() || isguestuser()) {
            $CFG->alternateloginurl = (new moodle_url('/auth/k6/login.php', ['sesskey' => sesskey()]))->out(false);
        }
    }
}
