# Recording evidence: `<app name>`

<!-- A recording profile for the record-evidence skill. Save it as
     .claude/record-evidence.md in the project and commit it for the team.
     Never write a password, token, cookie or a URL that carries one here:
     only where a secret lives. Delete any line that doesn't apply. -->

## Where it runs

- Local: started with `<command>`; use the URL it prints
- Staging: `<scheme://host/path>`; deployed version shown at `<a version endpoint, the page footer or the deploy tool>`
- Never record: `<production hosts, pages or fields>`

## Sign-in

- How: `<the app's own login page, SSO through a provider, a magic link, or a VPN first>`
- Test account: `<name>`; the user signs in with it, and its password lives in `<a Keychain item or .env variable>`
- Local fixture users: `<the file with the seed users>`
- Second factor: `<none, a code or a push>`; the user approves it

## Data

- Staging data is: `<synthetic, anonymized copies, or real copies, so record nothing that shows them>`
- Never show: `<pages or fields>`

## After posting

- Tickets live in: `<GitHub issues, Linear, Jira, another tracker, or none>`
- The user shares the PR link in: `<a channel, or nowhere>`
