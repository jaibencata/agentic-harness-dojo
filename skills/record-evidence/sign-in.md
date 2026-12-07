# Signing in for a recording

Read this when the flow runs on staging or needs SSO or two-factor. The user
signs in, with a test account if one exists, otherwise as themselves. You never
type a password or a code, and never ask for one in chat.

The project's recording profile (step 1) names the URL, how sign-in works and
which test account to use. If it doesn't, ask the user.

## Save a session

1. Check that Playwright is there, without installing it:
   `npx --no-install playwright --version`. If that fails, ask the user.
2. Run this as a background command:
   `npx --no-install playwright open --save-storage <dir>/auth/state.json <url>`.
3. Tell the user the exact host you opened, and ask them to do three things in
   that window:
   - sign in;
   - approve the second factor;
   - close the window. The file is written when it closes.

   For a magic link, the user copies the link from the email into that window's
   address bar. Clicking it would open their usual browser instead.
4. Check the file without printing it:

   ```bash
   node -e "const s=require(process.argv[1]); console.log(s.cookies.length+' cookies; origins: '+s.origins.map(o=>o.origin).join(', '))" "$PWD/<dir>/auth/state.json"
   ```

The file holds cookies and localStorage only. It doesn't hold sessionStorage or
IndexedDB, where some apps keep their sign-in (Microsoft's MSAL and Firebase do
by default). Such an app opens signed out; use the user's Chrome (below).

## Record with it

Use a script in `<dir>`:

- Pass `storageState: '<dir>/auth/state.json'` to `browser.newContext`, along
  with `recordVideo` (step 3).
- Go to the project profile's URL, or the one the user gave.

Don't record with the project's tests here. Their own sign-in (globalSetup,
fixtures, a setup project) can type credentials on the identity provider's page,
and their settings can point back at localhost. Don't use Playwright MCP or
playwright-cli with a saved session either.

If the first page shows a sign-in form or an account chooser, stop: the session
didn't carry over. Never click through a sign-in page; ask the user.

## The user's own Chrome

Use this when a saved session doesn't work, or when the identity provider
refuses an automated browser (Google often does):

1. Ask the user to sign in to the app in their Chrome first.
2. Record a GIF with Claude in Chrome's `gif_creator`, staying on the app's host.
3. If a sign-in page or an account chooser appears, stop and ask the user.

Their other sessions are live in that browser, so open nothing else.

## Who is on screen

If the user signed in as themselves, their own name and email can show. A post
is allowed then only with their explicit OK in step 7.3. Customer data always
blocks a post.

## Staging

- Use the project profile's staging URL, or the one the user gives.
- Read the deployed version from the deployment itself, where the profile says
  it shows: a version endpoint, the page footer or the deploy tool. Compare it
  with the PR's commit.
  - If they differ, stop and tell the user.
  - If there's no source, ask; never assume HEAD.
- Note the URL and the version for `comment.md` (step 6).
- Staging can hold copies of real data, so the data check in step 7 matters
  more there.

## Simulator

Before signing in, confirm the build talks to localhost or the named staging
host; check its scheme or config file. With a fixture account on localhost, you
may sign in. Otherwise the user types the password and any code in the
simulator.

## Delete the session

Step 6 deletes `<dir>/auth/state.json` before the report. Delete it rather than
archive it: it's a live sign-in, and for SSO it opens every app behind it.
