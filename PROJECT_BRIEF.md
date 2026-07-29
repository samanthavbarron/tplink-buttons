# TP-Link Switch to Buttons — Project Brief

> Original goal: TP-Link TS25 light switches appear in Home Assistant as
> lights. Most of mine aren't wired to anything (intentionally); I want them
> to act as generic button pads for arbitrary automations instead.
>
> This brief now documents the final state of the project. User-facing
> documentation lives in [README.md](README.md).

## Status: complete ✅

The `tplink_buttons` custom integration is built, calibrated against real
hardware, deployed to the live Home Assistant instance, and distributed via
CI/CD with a HACS-installable GitHub mirror.

## What was built

A Home Assistant custom integration (`custom_components/tplink_buttons`)
that connects to each TS25 directly via python-kasa and polls it (0.5 s
default). TP-Link's local protocol has no push and no press events, so
presses are inferred from state deltas. In the default "buttons" mode the
switch is pinned to a neutral anchor state after every press so all presses
are always detectable; a passive "dial" mode exists as an alternative.

Per switch: three virtual press `button` entities, device triggers
("Brightness up/down/Toggle pressed") for automations, and a
`tplink_buttons_event` bus event carrying `button`, `count` (multi-press
inference), `delta`, and `virtual`. On setup, the core tplink integration's
`light`/`number`/`select` entities for that switch are disabled so the
device is no longer grouped with real lights.

### Hardware calibration (measured on SWITCH D)

Physical presses snap brightness to a 7-level grid: **1 / 18 / 34 / 51 /
67 / 84 / 100** (the "7 possible values"). One press = ±16–17 %. The
default anchor is 51 — on the grid — so multi-press counting from deltas is
exact. Poll round trips are ~40–180 ms; press-to-event latency is bounded
by the 0.5 s poll.

## Deployment

Live HA (hass.clamnet.io, HAOS/RPi5) runs the integration for **SWITCH B,
D, E, F**. Switches **A and C are deliberately excluded** (physical issues /
other purposes). The install is **HACS-managed**: updates appear in HACS
when a new release is tagged. No manual file copies.

Config entries were created via the "reuse core tplink entry" flow — no
credentials needed; the integration borrows host/connection
parameters/credentials-hash from the existing core tplink entries.

## Repositories & CI/CD

- **Source of truth:** https://gitlab.samantha.wiki/samantha/tplink-buttons
  (private). Issues and development happen here.
- **Distribution mirror:** https://github.com/samanthavbarron/tplink-buttons
  (public, read-only). Exists only because HACS installs exclusively from
  GitHub. HACS custom repository: `samanthavbarron/tplink-buttons`.

GitLab CI pipeline (green):

| Job | When | What |
| --- | --- | --- |
| lint | always | ruff + JSON validation |
| test | always | pytest (pytest-homeassistant-custom-component); detection-logic and config-flow tests, run against a newer HA than production as a forward-compat check |
| build_zip | tags | zip the integration, assert manifest version == tag, upload to package registry |
| release | tags | GitLab release with the zip attached |
| mirror | main + tags | push refs to the GitHub mirror (after tests pass) |
| github_release | tags | GitHub release with the zip — this is what HACS consumes |

**Release process:** bump `version` in `manifest.json` → commit → `git tag
vX.Y.Z && git push origin main vX.Y.Z` → CI does everything else → update
via HACS in HA. The GitHub token lives in the masked `GITHUB_TOKEN` CI
variable on the GitLab project.

## Operational notes

- HA box access: `ssh hass`; `ha` CLI and `SUPERVISOR_TOKEN` need a login
  shell (`ssh hass -t 'bash -lc ...'`); full core REST API available via
  `http://supervisor/core/api` with the supervisor token.
- Local tests: `python3 -m venv .venv-test && .venv-test/bin/pip install -r
  requirements_test.txt && .venv-test/bin/pytest tests`.
- This machine's git config is read-only (NixOS); for manual GitHub pushes
  use `git -c credential.helper='!gh auth git-credential' push github …`.
