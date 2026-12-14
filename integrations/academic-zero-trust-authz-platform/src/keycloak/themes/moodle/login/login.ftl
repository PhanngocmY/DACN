<#assign vi = (locale.currentLanguageTag!'vi') == 'vi'>
<!doctype html>
<html lang="${vi?then("vi", "en")}">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="robots" content="noindex, nofollow">
    <title>${vi?then("Đăng nhập", "Sign in")} · Moodle LMS</title>
    <link rel="stylesheet" href="${url.resourcesPath}/portal.css">
</head>
<body>
    <header>
        <div class="brand">
            <svg viewBox="0 0 40 40" width="40" height="40" fill="none" aria-hidden="true">
                <rect width="40" height="40" rx="11" fill="#075f61"/>
                <path d="M7 16 20 9l13 7-13 7zM12 21v6l8 4 8-4v-6l-8 4z" fill="white"/>
                <path d="M32 16v10" stroke="#ffca75" stroke-width="2"/>
            </svg>
            Moodle LMS
        </div>
        <nav aria-label="${vi?then('Ngôn ngữ', 'Language')}">
            <a href="/login/index.php?lang=vi" lang="vi" aria-label="Tiếng Việt" <#if vi>aria-current="true"</#if>>VI</a>
            <a href="/login/index.php?lang=en" lang="en" aria-label="English" <#if !vi>aria-current="true"</#if>>EN</a>
        </nav>
    </header>
    <main>
        <div class="campus">
            <div class="badge">K6 <span aria-hidden="true">/</span> ${vi?then("Môi trường thử nghiệm", "Test environment")}</div>
            <p>${vi?then("Cổng học tập", "Learning portal")}</p>
        </div>
        <section aria-labelledby="heading">
            <h1 id="heading">${vi?then("Đăng nhập", "Sign in")}</h1>
            <p>${vi?then("Dành cho sinh viên và giảng viên.", "For students and instructors.")}</p>
            <#if message?has_content>
                <p class="notice" role="alert">${vi?then("Không thể đăng nhập. Vui lòng kiểm tra tài khoản và thử lại.", "Unable to sign in. Check your account and try again.")}</p>
            </#if>
            <form action="${url.loginAction}" method="post">
                <label for="username">${vi?then("Tên tài khoản", "Username")}</label>
                <input id="username" name="username" autocomplete="username" autocapitalize="none" required>
                <label for="password">${vi?then("Mật khẩu", "Password")}</label>
                <input id="password" name="password" type="password" autocomplete="current-password" required>
                <button type="submit" class="primary">
                    ${vi?then("Đăng nhập", "Sign in")}
                    <svg width="21" height="21" viewBox="0 0 24 24" aria-hidden="true">
                        <path d="M4 12h16m-7-7 7 7-7 7"/>
                    </svg>
                </button>
            </form>
        </section>
    </main>
</body>
</html>
