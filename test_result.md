#====================================================================================================
# START - Testing Protocol - DO NOT EDIT OR REMOVE THIS SECTION
#====================================================================================================

# THIS SECTION CONTAINS CRITICAL TESTING INSTRUCTIONS FOR BOTH AGENTS
# BOTH MAIN_AGENT AND TESTING_AGENT MUST PRESERVE THIS ENTIRE BLOCK

# Communication Protocol:
# If the `testing_agent` is available, main agent should delegate all testing tasks to it.
#
# You have access to a file called `test_result.md`. This file contains the complete testing state
# and history, and is the primary means of communication between main and the testing agent.
#
# Main and testing agents must follow this exact format to maintain testing data. 
# The testing data must be entered in yaml format Below is the data structure:
# 
## user_problem_statement: {problem_statement}
## backend:
##   - task: "Task name"
##     implemented: true
##     working: true  # or false or "NA"
##     file: "file_path.py"
##     stuck_count: 0
##     priority: "high"  # or "medium" or "low"
##     needs_retesting: false
##     status_history:
##         -working: true  # or false or "NA"
##         -agent: "main"  # or "testing" or "user"
##         -comment: "Detailed comment about status"
##
## frontend:
##   - task: "Task name"
##     implemented: true
##     working: true  # or false or "NA"
##     file: "file_path.js"
##     stuck_count: 0
##     priority: "high"  # or "medium" or "low"
##     needs_retesting: false
##     status_history:
##         -working: true  # or false or "NA"
##         -agent: "main"  # or "testing" or "user"
##         -comment: "Detailed comment about status"
##
## metadata:
##   created_by: "main_agent"
##   version: "1.0"
##   test_sequence: 0
##   run_ui: false
##
## test_plan:
##   current_focus:
##     - "Task name 1"
##     - "Task name 2"
##   stuck_tasks:
##     - "Task name with persistent issues"
##   test_all: false
##   test_priority: "high_first"  # or "sequential" or "stuck_first"
##
## agent_communication:
##     -agent: "main"  # or "testing" or "user"
##     -message: "Communication message between agents"

# Protocol Guidelines for Main agent
#
# 1. Update Test Result File Before Testing:
#    - Main agent must always update the `test_result.md` file before calling the testing agent
#    - Add implementation details to the status_history
#    - Set `needs_retesting` to true for tasks that need testing
#    - Update the `test_plan` section to guide testing priorities
#    - Add a message to `agent_communication` explaining what you've done
#
# 2. Incorporate User Feedback:
#    - When a user provides feedback that something is or isn't working, add this information to the relevant task's status_history
#    - Update the working status based on user feedback
#    - If a user reports an issue with a task that was marked as working, increment the stuck_count
#    - Whenever user reports issue in the app, if we have testing agent and task_result.md file so find the appropriate task for that and append in status_history of that task to contain the user concern and problem as well 
#
# 3. Track Stuck Tasks:
#    - Monitor which tasks have high stuck_count values or where you are fixing same issue again and again, analyze that when you read task_result.md
#    - For persistent issues, use websearch tool to find solutions
#    - Pay special attention to tasks in the stuck_tasks list
#    - When you fix an issue with a stuck task, don't reset the stuck_count until the testing agent confirms it's working
#
# 4. Provide Context to Testing Agent:
#    - When calling the testing agent, provide clear instructions about:
#      - Which tasks need testing (reference the test_plan)
#      - Any authentication details or configuration needed
#      - Specific test scenarios to focus on
#      - Any known issues or edge cases to verify
#
# 5. Call the testing agent with specific instructions referring to test_result.md
#
# IMPORTANT: Main agent must ALWAYS update test_result.md BEFORE calling the testing agent, as it relies on this file to understand what to test next.

#====================================================================================================
# END - Testing Protocol - DO NOT EDIT OR REMOVE THIS SECTION
#====================================================================================================



#====================================================================================================
# Testing Data - Main Agent and testing sub agent both should log testing data below this section
#====================================================================================================
backend:
  - task: "Env restoration recovery: auth login/me, admin endpoints, /api/shop, gitignore, yarn.lock"
    implemented: true
    working: true
    file: "backend/server.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: false
    status_history:
        -working: true
        -agent: "testing"
        -comment: "backend_test.py: login by email and username 200 + token; wrong pw 401; /auth/me 200 (401 without token); categories, admin/products, admin/settings, settings, products, admin/orders(+stats) 200; /api/shop 200 text/html. git check-ignore shows frontend/.env & backend/.env NOT ignored (untracked in git status). frontend/yarn.lock exists, no package-lock.json, yarn install --frozen-lockfile succeeds."
  - task: "Order groups (Bekleyen/Teslim Edildi/İptal), daily reset, past orders in reports"
    implemented: true
    working: "NA"
    file: "backend/server.py, frontend/app/(tabs)/orders.tsx, frontend/app/reports.tsx"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
        -working: "NA"
        -agent: "main"
        -comment: "GET /api/admin/orders?group=pending|delivered|cancelled|all[&start&end]: pending = new/preparing/on_the_way any day; others = today Istanbul unless range; sorted order_no asc. Legacy ?status still works. Stats add pending, delivered_today, cancelled_today. Reports screen lists orders for selected range. No deletion."
  - task: "Web Push (PWA, browser closed) + full-width desktop + session persists on refresh + Android defaultChannel"
    implemented: true
    working: "NA"
    file: "backend/server.py, frontend/public/sw.js, frontend/src/webPush.ts, frontend/src/api.ts"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
        -working: "NA"
        -agent: "main"
        -comment: "VAPID web push: GET /api/webpush/public-key, POST /api/admin/webpush/subscribe|unsubscribe|test, sent in notify_new_order. sw.js + manifest at /api/panel/. Removed 820px web maxWidth. api.ts no longer signs out on 401 when no token was sent (refresh wiped session). app.json expo-notifications defaultChannel siparis-v2."
  - task: "Web panel fixes: icons (assets/vendor), remember-me on web, browser notifications; Android custom sound channel siparis-v2"
    implemented: true
    working: "NA"
    file: "frontend/app/(tabs)/_layout.tsx, frontend/scripts/build-web-panel.sh, backend/server.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
        -working: "NA"
        -agent: "main"
        -comment: "User report (production): web panel some icons missing, Beni hatırla not working on web, no notifications on web; Android plays default phone sound instead of custom. Fixes: web export moves assets/node_modules -> assets/vendor (deploy strips node_modules dirs); browser Notification API + alarm on new orders; new Android channel siparis-v2 (ORDER_CHANNEL) since channel sound is frozen."
  - task: "Opening hours auto open/close + notification email change + test email"
    implemented: true
    working: "NA"
    file: "backend/server.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
        -working: "NA"
        -agent: "main"
        -comment: "Settings: auto_hours, open_time, close_time (HH:MM, Europe/Istanbul, overnight ranges). get_settings computes is_open from schedule when auto_hours (manual_open = raw). PUT ignores is_open when auto_hours. POST /api/admin/settings/test-email sends to saved notification_email. EMERGENT_EMAIL_KEY added to backend .env. User report: after changing email in panel, emails still go to old address."
  - task: "Excel import limit 300 -> 20000 rows"
    implemented: true
    working: "NA"
    file: "backend/server.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
        -working: "NA"
        -agent: "main"
        -comment: "MAX_IMPORT_ROWS=20000, file limit 25MB, in-memory product index per job (no per-row regex), semaphore 6, batches of 500, AI only when price or category missing, job.results capped to last 200 ($slice) and GET returns last 50 + counts {added,updated,error}. Test files: /tmp/test_1500.xlsx (1500 rows with price+category+barcode), /tmp/test_20500.xlsx (20500 rows, should be truncated to 20000)."
  - task: "Web admin panel served at /api/panel (static Expo web export in backend/admin_web)"
    implemented: true
    working: "NA"
    file: "backend/server.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
        -working: "NA"
        -agent: "main"
        -comment: "GET /api/panel and /api/panel/{path} serve files from backend/admin_web; unknown paths fall back to index.html (SPA); path traversal blocked; index no-cache, _expo assets immutable. Web bundle uses window.location.origin as backend URL when path starts with /api/panel, so QR (/api/qr.png?data=<origin>/api/shop) matches the app. Web plays siparis_alarm.wav on new orders."


agent_communication:
    -agent: "testing"
    -message: "All 14 checks passed; backend is recovered and deploy-ready. No data modified; .env files and ADMIN_PASSWORD untouched."

# --- Testing agent: web admin panel (/api/panel) ---
# Result: ALL PASS. /api/panel 200 html with 3 script tags under /api/panel/_expo/static/js/web/, all JS/CSS/favicon 200; SPA routes /login,/orders -> 200 index.html (differs only by Cloudflare-injected script); siparis_alarm.a559...wav 200 (audio/x-wav, 95KB); traversal (%2F, ../, %2e%2e variants) returns index.html, no file leak; regression login/shop/qr.png OK. Playwright: login page has "Beni hatırla"; admin login -> /api/panel/orders loads; QR tab shows link == <base>/api/shop, QR img src /api/qr.png?data=<base>/api/shop; no console/page errors or HTTP>=400. No code/data modified. Test scripts: /app/panel_test.py, /app/panel_ui.py
# agent_communication (testing): Web admin panel verified working (API + browser). Minor: traversal guard uses str.startswith on PANEL_DIR (would allow sibling dir 'admin_web_x'); not exploitable now.

## Testing agent (backend) - Excel import limit 20000
- backend task "Excel import limit 20000" (server.py /admin/import): working: true, needs_retesting: false
- 1500-row import: total=1500, processed=1500, added=1500, error=0, results len=50; 'Test Ürün 1499' exists. Re-upload: updated=1500, no duplicates. 20500-row file: total truncated to 20000, completed with added=20000, error=0 in ~15s (~1300 rows/s). /api/panel 200, /api/shop 200, login OK.
- Minor: GET /admin/products and public products list are capped at .to_list(2000) so catalogs >2000 products are not fully listed (admin/products returned 1692 with 1692 existing, so not hit here, but would be at >2000).
- Cleanup done directly in mongo test_database: deleted 21500 test products (hard), categories 'Test Kategori' and 'Big', 3 import_jobs. Non-deleted product count back to 192 (pre-test), categories 10.

## Testing agent (backend) - product list cap 25000 check
- Import /tmp/test_20500.xlsx (gen_images=0): total=20000 (truncated), added=20000, error=0, done in 13s.
- GET /api/admin/products: 200, 20192 items (20000 Big + 192), 1.03s, ~7.2MB. GET /api/products (after 6s wait): 20192 items, 1.14s cold, 0.78s cached (payload transfer dominated).
- Cleanup (mongo test_database, hard delete): 20000 'Big %' products, category 'Big', 1 import job. Non-deleted products back to 192, categories 10. Script: /app/big_import_test.py

## Testing agent (backend) - settings: notification_email change + opening hours (auto_hours)
- Script /app/settings_test.py: 31/31 PASS. A) PUT notification_email=delivered@resend.dev persisted (GET shows it); test-email 200 {sent:true,to:delivered@resend.dev}; no "Email send failed" in backend.err.log; public order (TEST_ customer, cash) -> email send to integrations 202 Accepted, no failure; order cancelled, stock restored (14->14); original email cagandenizer88@gmail.com restored.
- B) auto_hours outside range -> is_open=false (admin + public after 11s), POST /orders 400 "Dükkan şu an sipariş almıyor"; inside range true; overnight/wrap ranges and 22:00-03:00 match expected (Istanbul 14:16 -> false); equal times -> open; "25:00","9:00","12:60","abc" -> 422 (open & close); auto_hours=true with is_open=false keeps manual_open unchanged; auto off -> manual value returned. Final state restored auto_hours=false, is_open=true, 09:00-23:00.
- C) /api/panel 200, /api/shop 200 (contains 'Çalışma saatleri'), login by email & username OK.
- Notes: Push notification fails with "EMERGENT_PUSH_KEY missing or invalid" (401, non-blocking, pre-existing, unrelated). Test order #1001 remains in DB as status=cancelled (no delete endpoint). Login token key is `access_token`.

## Testing agent (backend+browser) - web admin panel fixes (icons, remember-me, browser notifications)
- Script: /app/panel_fix_test.py. ALL PASS in preview.
- Icons: JS bundles reference 14 /api/panel/assets/ URLs, 0 contain node_modules; Ionicons .ttf at /api/panel/assets/vendor/@react-native-vector-icons/ionicons/fonts/Ionicons.b4eb...ttf -> 200 font/ttf; all 13 PNGs 200. Playwright: document.fonts 'Ionicons' status loaded; 15 Ionicons glyphs in DOM, tab bar icons (bag, cube, qr, settings) visually rendered (screenshot); 0 HTTP>=400 and 0 page errors.
- Remember me: login with çağandeniz + remember checked (default) -> localStorage remember_me=true, remember_login, remember_password stored. After logout (settings 'logout-button'), login fields prefilled (user + password match); new page in same context prefilled; after full browser restart with same persistent profile prefilled. Logout removes only auth_token. Works.
- Notifications: permission granted, order #1004 (TEST_ customer, cash, YENİ SERİ 70 x1) created via POST /api/orders -> window.Notification called ~9s later with title '🛎 Yeni Sipariş #1004' (body customer • total • Kapıda Nakit). Order cancelled via PATCH /admin/orders/{id}/status; stock restored 4->4. Existing real orders untouched.
- Backend: ORDER_CHANNEL == 'siparis-v2' (server.py:57); notify_new_order OK, only logged warning is non-blocking push 401 'EMERGENT_PUSH_KEY missing or invalid'.
- Minor: checkbox element has no aria-checked attribute exposed in DOM (state still works).
- Test order #1004 remains in DB as status=cancelled (no delete endpoint).

## Testing agent (browser) - web "Bildirimi Test Et" button
- Script: /app/test_notif_button.py. ALL PASS in preview (/api/panel).
- Granted: click [data-testid=test-notification-button] -> Notification ctor called with title '🛎 Test Siparişi #0000' (body 'Bildirimler çalışıyor!...'), Audio.prototype.play called with siparis_alarm.a559...wav, toast 'Test bildirimi gönderildi (sekme açık kalmalı)'; old 'telefonda çalışır' text NOT shown; no page errors.
- Denied (Notification.permission forced 'denied' via init script): toast 'Tarayıcı bildirimleri engelli: adres çubuğundaki kilit simgesinden Bildirimler → İzin ver'; no Notification call, no crash.
- Regression: 0 HTTP>=400 responses (icons OK); order #1005 (TEST_ Mehmet Demir) created -> 'Yeni Sipariş #1005' browser Notification fired after ~7s; order cancelled via PATCH (200), stock 4->4. Order #1005 remains as cancelled (no delete endpoint). No code modified.

## Testing agent (backend + web panel verification, preview)
- Layout 1920x1080: orders list/tab bar span full 1920px; login form 432px centered -> PASS
- Session persists on page.goto(/api/panel/products) and reload on /api/panel/settings; auth_token kept -> PASS
- manifest.webmanifest 200 application/manifest+json; sw.js 200 text/javascript; index.html has rel="manifest"; /api/webpush/public-key returns 87-char key; subscribe 200, test 200 {sent:0} (fake sub NOT removed: pywebpush 'Invalid EC key' -> code 0), unsubscribe removes; no-auth -> 401 -> PASS
- SW registered w/ scope /api/panel/ and 'granted'. BUG (medium): ensureWebPush awaits navigator.serviceWorker.ready; if user first enters via '/api/panel' (NO trailing slash, e.g. login page) the document's URL is outside scope '/api/panel/', so `ready` never resolves on first visit -> no subscribe / no /webpush/public-key call until a later full load of /api/panel/<something>. With entry '/api/panel/' it works. Fix: use the `reg` returned by register() and wait for reg.active (statechange) instead of serviceWorker.ready; or register with scope '/api/panel' semantics / redirect /api/panel -> /api/panel/.
- Order POST /api/orders + PATCH cancel OK; no web-push exception in logs. Test order #1006 (TEST_ Murat Kaya) left cancelled (cannot delete). webpush_subs cleaned (0 docs).

## Testing agent (backend+browser) - web push first-visit fix re-test (preview)
- Script: /app/webpush_first_visit_test.py. 
- curl: /api/panel -> 307 Location /api/panel/ ; /api/panel/ -> 200 text/html ; /api/panel/orders -> 200. PASS
- Fresh Chrome profile, notifications granted: goto /api/panel (no slash) -> lands on /api/panel/login, logo img loaded, 'Beni hatırla' + checkbox present. Login -> /orders. WITHOUT reload: GET /webpush/public-key 200 at +0.2s, then POST /api/admin/webpush/subscribe 200 at +28s, doc appeared in test_database.webpush_subs (keys: endpoint, admin_id, keys, updated_at; real FCM endpoint https://jmt17.google.com/fcm/send/...). FIX WORKS (first-visit no longer stalls) but timing exceeded ~15s: delay is Chrome's pushManager.subscribe() to FCM taking 25-31s in this container (measured standalone, independent of the app, 2 runs: 30.9s / 26.0s; SW ready only 80-200ms). Environmental, not an app bug.
- Settings -> test-notification-button: POST /api/admin/webpush/test 200 {"sent":1}; toast 'Test gönderildi. Kapalıyken bildirim de açık ✔'. PASS
- Regression: reload on /api/panel/settings keeps session; goto /api/panel/products stays logged in; Ionicons font loaded; 0 HTTP>=400 responses, 0 page errors. PASS
- Cleanup: test-created webpush_subs docs deleted by endpoint (0 remaining; 0 pre-existing). No code modified.

## Testing agent (backend + browser) - order grouping (pending/delivered/cancelled) + day reset
- Scripts: /app/group_test.py (backend 29/29 PASS), /app/group_ui_test.py (browser PASS).
- Backend: group=pending (new test order incl., only new/preparing/on_the_way, order_no asc, includes yesterday's 99002 'new'); group=delivered/cancelled = only today's Istanbul, include test orders, exclude yesterday's 99001; group=all&start=end=yesterday includes 99001+99002; delivered week range includes 99001 (not 99002); /admin/orders/stats pending/delivered_today/cancelled_today match list counts; legacy ?status=new OK; invalid start/end -> 400; bogus group -> 422; no auth -> 401.
- Browser (/api/panel/): chips 'Bekleyen (3)', 'Teslim Edildi (1)', 'İptal (n)' present with testIDs; switching filters lists correctly (pending shows 99002 + open orders, delivered only today's, cancelled only today's). Reports 'Dün' preset -> report-orders lists #99001 and #99002. 0 page errors/HTTP>=400.
- Minor: reports.tsx computes 'Dün'/'Bugün' ranges from the BROWSER/device local date, not Istanbul. With a UTC browser at 21:00-24:00 UTC (Istanbul already next day) 'Dün' queried Istanbul's 'today'-1 mismatch (first run showed 0 orders); with timezone Europe/Istanbul it works. Not an issue for devices in Istanbul.
- Cleanup: 99001/99002 injected docs deleted by id; test orders 1007 (delivered, TEST_), 1008-1012 cancelled remain (no delete endpoint; stock for delivered 1007 consumed 1 CHIVAS REGAL 18). auto_hours untouched (was false, is_open true). Real pending order #1003 untouched.

## Testing agent (browser) - reports Istanbul-time presets re-test (preview)
- Script: /app/tz_reports_test.py. ALL PASS. Browser tz 'UTC' and 'America/New_York', real time (UTC 21:43 = Istanbul already next day 00:43, so the old bug window) plus fixed clocks (UTC 22:30; NY 21:00 prev day / IST 05:00).
- Dün/Bugün/Bu Hafta: /admin/reports/sales?start=..&end=.. and /admin/orders?group=all&start=..&end=..&limit=2000 dates exactly equal Istanbul yesterday/today/Mon..today (zoneinfo) in all 4 runs; report-range label matches. 0 page errors / HTTP>=400.
- Orders tab chips: Bekleyen (default, cached), Teslim Edildi -> group=delivered, İptal -> group=cancelled requests fire OK.
- No orders created, no code modified. Previous Minor (device-timezone ranges) is FIXED.
