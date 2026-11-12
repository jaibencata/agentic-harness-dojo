# Packaging and publishing

The deliverable is one self-contained page: no server, no API, no data fetches. Anyone with the link can open it, and it keeps working years later: three.js is bundled, so it opens offline and behind firewalls.

## What `tools/build_web.py` makes

| File | Use |
|---|---|
| `dist/week_replay.html` | The page body: the template from `web/index.html` with placeholders filled, `window.SIM_LAYOUT` (the layout JSON), `window.SIM_GLB` (the GLB as base64) and the bundled module (the app plus three.js). No `<html>` or `<head>`: artifact hosts add the skeleton. |
| `dist/dev.html` | The same as a full document, for local testing |
| `dist/csp_test.html` | The same behind a strict Content-Security-Policy like an artifact host's. If it loads and runs both weeks, the published page will too. |

The bundle comes from esbuild (`npx -y esbuild@0.24.0`, ESM, minified, licence comments kept at the end) and includes three.js r170 from the scaffold's `node_modules/`. On the first run `build_web.py` installs `three@0.170.0` there (after checking for 2 GB of free disk; it leaves no package files, and the folder is gitignored). The build fails if the page contains an absolute home path. `</script` inside the bundle or JSON is escaped.

Serve the folder over HTTP to test (`python3 -m http.server 8791 --bind 127.0.0.1`). `dist/dev.html` also opens from `file://`, since everything is inline.

## Host constraints (Claude artifacts and similar sandboxes)

- **Scripts** inline only. The app and three.js are bundled, so the page needs no CDN: artifact hosts allow a few, but firewalls and offline viewers don't. **Styles** only inline or from Google Fonts. **No fetch, XHR or WebSocket**, which is why the layout and GLB are inlined.
- **`<title>` within the first 8 KB:** the template starts with it.
- **Size:** 16 MB at most, base64 included. The example is about 2 MB. `build_web.py` warns above 15 MB.
- **No `alert`, `confirm`, `print` or downloads.** The UI uses its own popovers.
- **It must work at phone width** with no horizontal scroll.
- **It must handle light and dark themes** through the tokens.
- **Browser storage** may be missing; the page doesn't depend on it.
- **A stall gets an explanation.** An inline guard replaces "Loading…" after 20 s with a plain message: the page needs a recent browser with WebGL, which some company laptops block, and the still image can be sent instead.

## Publishing (only when the user asks for a shareable page)

1. Run the full verification first (`verification.md`).
2. With the Artifact tool:
   - load its design skill as the tool instructs;
   - copy `dist/week_replay.html` to the scratchpad if the tool needs it there;
   - publish it with an `icon` (one generic word, such as `map` or `chart`) and a one-sentence description.
3. Publishing the **same file path** again updates the **same URL**. A new path makes a new artifact, so keep the path stable across rebuilds.
4. Artifacts start **private**. Tell the user it is private until they share it. Never share it or change its visibility yourself.
5. If you can't open the published page itself (for example, the browser isn't signed in), say so. Point to the CSP test you ran instead.

Other hosts work too, since any static host can serve the page. Client facts may only go where the client relationship allows.

## Sharing hygiene

- A client build contains the client's facts and assumptions. Treat it like their files.
- For demos outside the client relationship (a portfolio, a talk, a new client), show the scaffold's fictional example, rebuilt with its own `client.json`.
- Keep the source of a client build in that client's project folder. Don't fork the skill for one client.
- **Routes, best first:**
  - a live screen-share, where you narrate;
  - the still `dist/week_result.png` (`node tools/snapshot.mjs`), for email and slides;
  - the HTML file (mail filters often quarantine HTML attachments; not tested);
  - the link, only after the client agrees that their data can sit on the host.
