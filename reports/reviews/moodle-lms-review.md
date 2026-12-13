# Moodle Lab Review Against Public HCMUE Online-Learning Guidelines

## Access & Architecture

The Nginx gateway is the sole service publishing a host port (`8080`). It proxies HTTP traffic to Moodle Apache over the internal `backend` network. PostgreSQL, the one-time installer (`init`), and `cron` run strictly on the internal network, with dedicated named volumes for PostgreSQL (`pgdata`) and Moodle files (`moodledata`). See [Moodle Compose](../../infrastructure/moodle/docker-compose.yml).

The gateway binds to IPv4 interfaces (`MOODLE_BIND_IP=0.0.0.0`) by default, while `MOODLE_URL` fixes the canonical browser URL. Running `bash infrastructure/moodle/manage.sh network HTTP_URL` updates the bind address, port, and `MOODLE_URL` in `.env` while preserving credentials. This lab serves plain HTTP on LAN; any public deployment requires HTTPS termination and a fixed DNS hostname. See [LAN access guide](../../infrastructure/moodle/README.md#access-from-another-lan-device) and [Moodle configuration docs](https://docs.moodle.org/405/en/Configuration_file).

## Academic Workflow Alignment

This review compares the lab's source code, fixtures, and host tests against the public online training regulations and VLE workflows of Ho Chi Minh City University of Education (HCMUE). References: [HCMUE Online Training Regulation](https://panew.hcmue.edu.vn/images/Binh/Quy-dinh-dao-tao-boi-duong-truc-tuyen.pdf) · [HCMUE Course & Exam Example](https://www.hcmue.edu.vn/vi/tin-tuc-su-kien/tin-tuc/thong-tin-sinh-vien/2593-sinh-ho-t-th-i-s-quy-iv-nam-2024).

| Functional Area                        | Current Lab Coverage                                                                                                        | Remaining Verification / Future Enhancements                                                                                                           |
| :------------------------------------- | :-------------------------------------------------------------------------------------------------------------------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Accounts, Courses & Roles**          | Local Moodle login, two sample courses, administrator, instructor, and student roles, plus active and suspended enrolments. | Verify browser login across all roles and courses. Automated SIS/CTDT user & enrolment sync is not yet implemented.                                    |
| **Study Plan & Learning Materials**    | Bilingual lesson pages, study plans, and assignments in English and Vietnamese.                                             | Expand fixtures with richer multi-week schedules, milestones, and varied learning resources (Articles 5–6).                                            |
| **Assignments, Submissions & Grading** | Online-text Assignment (100-point scale) with grading instructions and gradebook view.                                      | Verify full submission, grading, feedback, and student grade visibility end-to-end in browser. File submissions and due dates can be extended further. |
| **Quizzes, Forums & Live Classes**     | Fixtures provision Study Plan, Lesson Page, Forum, Assignment, and Knowledge Check Quiz.                                    | Verify timed quiz completion, grading, and forum discussion replies in live containers. External video conferencing (Teams/Zoom/Meet) is out of scope. |
| **Monitoring, Reports & Backups**      | Scheduled cron worker, Moodle gradebook, logstore, and offline DB + `moodledata` backup script.                             | Rehearse full restore into a separate Compose project and document archival workflow (Article 11).                                                     |
| **Authorization Platform Integration** | Moodle enforces native course roles; Decision API and the 3 policy engines run in an adjacent stack.                        | Keycloak OIDC SSO (`KC-5`) and Moodle enforcement plugin (`KC-6`) are planned for Phase 2.                                                             |

## Priority Acceptance Scenarios

1. Open `MOODLE_URL` from a second LAN device and confirm login works cleanly.
2. Confirm enrolled students (`sv_01`) view lessons and submit work, while unenrolled (`sv_02`) and suspended (`sv_huy`) students are denied access.
3. Confirm assigned instructors (`gv_cntt_01`, `gv_toan_01`) grade submissions and provide feedback visible to students.
4. Complete the timed quiz and post in the course forum; verify activity completion and gradebook updates.
5. Run backup and restore into an isolated Compose project, confirming courses, submissions, and grades remain intact.

The lab provides a reproducible core LMS cycle covering materials, enrolment, submissions, and grading, with all host configuration tests passing. Live multi-device LAN walkthroughs and restore rehearsals require an active Docker daemon.
