@echo off
REM ===================================================================
REM  push.bat  -  commit local changes and push to GitHub
REM
REM  Repo : https://github.com/loveless-ppp/OnmyojiAutoScript
REM  Local branch : push-main   ->   Remote branch : main
REM
REM  Usage:
REM     push.bat                  (commit with default message "update")
REM     push.bat "commit message" (commit with your own message)
REM
REM  Handles three machine-specific quirks automatically:
REM    1. global url.<gh-proxy>.insteadof rewrites github.com URLs and
REM       breaks authenticated push  ->  temporarily removed, restored after
REM    2. TLS interception on this box requires schannel backend with
REM       schannelusesslcainfo=false
REM    3. local branch name (push-main) differs from remote (main), so an
REM       explicit refspec is mandatory
REM ===================================================================
setlocal enabledelayedexpansion
cd /d "%~dp0"

set "REMOTE_NAME=mine"
set "LOCAL_BRANCH=push-main"
set "REMOTE_BRANCH=main"
set "PROXY_KEY=url.https://gh-proxy.com/https://github.com/.insteadof"

echo.
echo ==========================================
echo  push.bat - %DATE% %TIME%
echo ==========================================
echo.

REM ---------- sanity checks ----------
if not exist ".git" (
    echo [FAIL] not a git repository: %CD%
    goto :fail
)
if not exist "pick_task.py" (
    echo [FAIL] wrong directory, pick_task.py not found in %CD%
    goto :fail
)
git rev-parse --is-inside-work-tree >nul 2>&1
if errorlevel 1 (
    echo [FAIL] git cannot read this repository
    goto :fail
)
git remote get-url %REMOTE_NAME% >nul 2>&1
if errorlevel 1 (
    echo [FAIL] remote "%REMOTE_NAME%" is not configured
    echo        expected: %REMOTE_NAME% = https://github.com/loveless-ppp/OnmyojiAutoScript.git
    goto :fail
)
echo [OK] repository and remote look fine

REM ---------- commit ----------
set "MSG=%~1"
if "%MSG%"=="" set "MSG=update"

git add -A
git diff --cached --quiet
if errorlevel 1 (
    git commit -m "%MSG%"
    if errorlevel 1 (
        echo [FAIL] git commit failed
        goto :fail
    )
    echo [OK] committed: %MSG%
) else (
    echo [INFO] no local changes, nothing to commit
)

REM ---------- temporarily drop the gh-proxy url rewrite ----------
set "OLDVAL="
for /f "delims=" %%A in ('git config --global --get "%PROXY_KEY%" 2^>nul') do set "OLDVAL=%%A"
if defined OLDVAL (
    git config --global --unset "%PROXY_KEY%"
    echo [INFO] removed url rewrite: %PROXY_KEY%
    echo        was: !OLDVAL!
) else (
    echo [INFO] no url rewrite configured, skip
)

REM ---------- push ----------
set "GIT_TERMINAL_PROMPT=0"
echo.
echo [PUSH] %LOCAL_BRANCH% -^> %REMOTE_NAME%/%REMOTE_BRANCH%
git -c http.sslBackend=schannel -c http.schannelusesslcainfo=false -c http.schannelcheckrevoke=false push %REMOTE_NAME% %LOCAL_BRANCH%:%REMOTE_BRANCH%
set "PUSH_RC=%ERRORLEVEL%"

REM ---------- verify ----------
REM Uses the local remote-tracking ref (%REMOTE_NAME%/%REMOTE_BRANCH%) instead of
REM "git ls-remote": ls-remote needs its own TLS handshake and fails on this box
REM unless the schannel flags are repeated, while the tracking ref is updated by
REM the push we just ran and needs no network round-trip.
if "%PUSH_RC%"=="0" (
    echo.
    echo [VERIFY] comparing local HEAD with %REMOTE_NAME%/%REMOTE_BRANCH%
    set "LOCAL_SHA="
    set "TRACK_SHA="
    for /f "delims=" %%L in ('git rev-parse HEAD') do set "LOCAL_SHA=%%L"
    for /f "delims=" %%R in ('git rev-parse %REMOTE_NAME%/%REMOTE_BRANCH% 2^>nul') do set "TRACK_SHA=%%R"
    echo          local   : !LOCAL_SHA!
    echo          tracking: !TRACK_SHA!
    if not defined LOCAL_SHA (
        echo          [WARN] could not read local HEAD
    ) else if not defined TRACK_SHA (
        echo          [WARN] %REMOTE_NAME%/%REMOTE_BRANCH% not found, push may not have updated it
    ) else if /i "!LOCAL_SHA!"=="!TRACK_SHA!" (
        echo          [PASS] remote tracking ref matches local HEAD
    ) else (
        echo          [WARN] tracking ref differs from local HEAD
    )
)

REM ---------- restore the gh-proxy url rewrite ----------
if defined OLDVAL (
    git config --global "%PROXY_KEY%" "!OLDVAL!"
    echo.
    echo [INFO] restored url rewrite: !OLDVAL!
)

REM ---------- result ----------
echo.
if "%PUSH_RC%"=="0" (
    echo ==========================================
    echo  SUCCESS
    echo ==========================================
    git log --oneline -1
    pause
    exit /b 0
) else (
    echo ==========================================
    echo  FAILED  ^(git push exit code %PUSH_RC%^)
    echo ==========================================
    echo  Things to check:
    echo    - network reachable?  api.github.com / github.com
    echo    - login valid?        gh auth status
    echo    - remote configured?  git remote -v
    pause
    exit /b %PUSH_RC%
)

:fail
echo.
echo ==========================================
echo  ABORTED
echo ==========================================
pause
exit /b 1
