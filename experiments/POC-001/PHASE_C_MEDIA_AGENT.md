# POC-001-C — Public Media Agent

## Objective and hypothesis

An explicitly authorized music command can request a public YouTube music
video through the Windows default browser from WSL, without accessing a
specific account or storing credentials.

## Requirements and architecture

Text -> deterministic intent -> registry -> public media agent -> fixed
Windows PowerShell executable -> Start-Process -> default URL handler.
The fixed public video is Lofi Girl, lofi hip hop mix (Part 1):
https://www.youtube.com/watch?v=CFGLoQIhmow
The default music selection is a POC decision, not a user preference.
No browser automation, arbitrary shell, arbitrary URL, public search term,
OAuth token, cookie inspection or user account enumeration is implemented.
The designated Windows executable assumes the existing C: mount.
No identity or authentication subsystem is introduced. Local trusted user
and narrowly allowlisted actions remain POC assumptions, not production
security. Browser may already be signed in; this agent neither requests
nor verifies login state. A signed-out browser is not enforced.
The browser and YouTube can perform their normal network operations.

## Implementation and constraints

One fixed launch script; no user text is interpolated into it.
The launcher timeout is 8 seconds; its output is discarded.
LAUNCH_REQUEST_ACCEPTED means Windows accepted Start-Process, not that the
page loaded or audio is playing. A timeout may occur after the launch
request was submitted. Browser lifetime and resource consumption are not
owned by the agent or measured by this POC. No cleanup attempt against the
owner's existing browser. Account-specific playlist intent remains disabled.

## Evidence and acceptance

Ten new offline unit tests, 46 total development tests passed, including
allowlisted routing, rejection of arbitrary URLs and ambiguous/negated
commands, no launch for unknown requests, mocked launch success, error,
missing executable and timeout, and CLI dispatch.

Target command:
```bash
python3 -B -m unittest -q
python3 -B albert.py "Albert, poné música en YouTube"
```

Target acceptance: the Windows launcher accepts the fixed URL request
and the owner observes the intended public video open in the browser.
Actual playback requires separate owner observation; autoplay, ads,
regional access, connectivity and browser media policies are not controlled.
The local development suite does not access Windows or YouTube.
Target smoke and actual playback are pending.

## Next steps

Review explicit identity/account linking, deterministic authorization,
privacy and audit requirements separately. After the target launch test,
review playback verification and local model intent handling. No changes
to EXP-002 formal gates.
