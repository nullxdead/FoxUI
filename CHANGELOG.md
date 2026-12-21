# Changelog

## 3.6.1 — 2026-12-21
- Remove recursive migration and duplicate helper launches. Bound retries and respect GNOME recovery.
- Restore TB330FU display, pen mapping and startup components. Lock without DPMS power-off.
- Add offline migration, verified snapshots, interrupted-write recovery and versioned rollback.
- [Migration and hardware test checklist](docs/3.6.1.md). Hardware validation pending.

## 3.6.0 — 2026-04-10
- Redesigned FoxUI shell home screen: cleaner layout, refined icon grid sizing/spacing/labels, portrait/landscape-friendly proportions, lighter animations.
- Redesigned dock/navigation area with clearer touch targets and compact adaptive layout.
- Redesigned top status bar with consistent spacing and clearer battery/time/notification indicators.
- Redesigned notification center sheet and toast styling for better hierarchy and readability.
- Redesigned quick settings panel with calmer surfaces, consistent controls, and clearer power/actions layout.
- Redesigned app switcher as touch-friendly window cards with direct open/close actions.
- Improved lock screen/PIN visuals and keypad spacing; preserved existing lock/PIN/security behavior.
- Refined system settings layout for tablet/landscape use, improved controls and typography.
- Refined virtual keyboard appearance (contrast, spacing, key shapes) while preserving input behavior.
- Improved window open/close transition timing for lighter feel; preserved Sway/Wayland behavior.
- Preserved hardware support, physical keyboard support, FoxBoot, auto-restart, and update/rollback mechanisms.

## 3.5.1
- Fixed supervisor checksum.

## 3.5.0
- Auto-restart FoxShell/background services after update, Sway config reload on config changes, FoxBoot redesign, Lucide icon refresh, physical keyboard improvements.
