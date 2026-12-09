---
name: macos-menubar-e2e
description: Test a macOS menu bar app end to end without Xcode, XCUITest or a VM — render real SwiftUI views off-screen, drive the status item through Accessibility and synthetic events, open a private virtual display for live runs, and verify motion from a screen recording frame by frame. Use when testing a menubar/status-item app, a SwiftUI popover or panel, or any Mac UI whose window only exists while it is open, and when the person using the Mac must keep seeing their own screen.
---

# Testing a macOS menu bar app E2E

A menu bar app is the worst case for UI testing: no window until clicked, the status item is not in the app's own AX tree, the popover closes when it loses focus, and anything you open lands wherever the person is looking. This skill is the ladder that works without Xcode, without a VM, and without hijacking the display.

Reference implementation: `~/Desktop/Projects/codecatch` — `scripts/e2e/main.swift`, `Sources/CodeCatch/Debug/Snapshot.swift`, `Tests/CodeCatchTests/`. Deep snippets in `REFERENCE.md` beside this file.

## Hard rules

1. **Never test on the main display while the person is using it.** No clicking the real status item, no recording the full screen, no windows ordered at odd coordinates (AppKit clamps them back onto a real screen). If a live test is unavoidable, stop and ask first.
2. **No `xcodebuild`, no XCUITest, no simulator.** They need a full Xcode install and a display session; a Command Line Tools SDK builds the app fine.
3. **Prefer the smallest layer that can answer the question.** Most bugs die at layer 0 or 1, seconds faster than a live run.
4. **Never trust a static render for motion and never trust a video for layout.** They are different instruments.

## The ladder

### Layer 0 — logic, no UI

Pure tests around the model, formatters, timers and layout math. Anything deciding *what* to show belongs here. In CodeCatch: masking, row layout, history, the OTP parser.

**Use when:** behaviour can be stated as a function of inputs. **Cost:** milliseconds.

### Layer 1 — render real views off-screen

`NSHostingView` in a borderless `NSWindow` at `x = -4000`, then `cacheDisplay(in:to:)`. Real SwiftUI, real environment, no display session, no screen recording permission.

Two traps, both learned the hard way:

- **AppKit clamps ordered windows onto a real screen.** A `-4000` window appears on the display. Fix: subclass `NSWindow` and override `constrainFrameRect(_:to:) -> frameRect`, then `orderFrontRegardless()`.
- **`cacheDisplay` cannot capture Core Animation.** Blurs, materials and `.symbolEffect` render differently (or not at all). If the thing under test is a material, capture the layer with `CALayer.render(in:)` instead, or accept the difference.

`ImageRenderer` is for one view with no environment: it cannot draw views that read `MenuBarExtra`/`NSApp` state, and it needs `scale` set or it renders at 1×.

**Use when:** layout, truncation, light/dark, empty and error states. **Cost:** ~0.3 s per view.

### Layer 2 — drive the UI with Accessibility and events

- Find the status item: `AXUIElementCreateApplication(pid)`, copy `AXExtrasMenuBar`, then children. Each has `AXTitle`/`AXDescription` and a frame.
- Press it: `AXUIElementPerformAction(item, kAXPressAction as CFString)`.
- Click anywhere: warp the pointer with `CGWarpMouseCursorPosition`, then `CGEvent` mouse down/up; restore the pointer afterwards.
- Hover: park the pointer and sleep; there is no synthetic `mouseMoved` that SwiftUI reliably treats as `onHover`.
- Capture a window: `screencapture -x -o -l <CGWindowID> <path>` — window-scoped, no full-screen recording, no flash.
- List windows: `CGWindowListCopyWindowInfo(.optionOnScreenOnly, kCGNullWindowID)` filtered by `kCGWindowOwnerPID`.

Permissions are inherited from the terminal/process that runs the tool: `AXIsProcessTrusted()` and `CGPreflightScreenCaptureAccess()`. Check both at startup and fail loudly.

**Use when:** the popover is open and something in it must be clicked. **Cost:** ~1 s.

### Layer 3 — a private virtual display

When the app must believe a screen exists (status item placed, popover positioned, Space active) but the person must not see it: create a `CGVirtualDisplay` (private class, used by Chromium CI and DeskPad). macOS 15.6 still ships it.

```swift
let descriptor = (NSClassFromString("CGVirtualDisplayDescriptor") as! NSObject.Type).init()
descriptor.setValue("E2E", forKey: "name")
// maxPixelsWide/High, sizeInMillimeters, productID, vendorID, serialNum
// one serial DispatchQueue per display, or all but the last come up dark
let display = (NSClassFromString("CGVirtualDisplay") as! NSObject.Type).init()
// init(descriptor:) via objc_msgSend, typed @convention(c)
// CGVirtualDisplayMode(width:height:refreshRate:) → applySettings
```

What works: displays appear with a `displayID`, windows can be moved onto them, `screencapture` of that display works, status items are *visually* replicated on its menu bar.

What does not: `AXExtrasMenuBar` still exposes only the display that is **active**; making the virtual display active relocates the person's windows and Spaces to it. Status item frames are reported for the active menu bar, so `y = -68` when the real menu bar is hidden by a full-screen app. Do not "fix" that coordinate.

**Use when:** the status item or popover geometry must be exercised live. **Cost:** seconds, plus cleanup (`display` deallocated ⇒ it disappears; don't leave it around).

### Layer 4 — verify motion from video

Static frames cannot show a bounce; a video can, but only if measured.

```bash
ffmpeg -ss 2.0 -t 0.8 -i rec.mov -vf "fps=60,crop=210:60:2440:315" frames/t%03d.png
ffmpeg -i frames/t%03d.png -filter_complex "scale=315:-2,tile=4x5" -frames:v 1 sheet.png
```

- Read the sheet: spot the direction of motion, the frames where it starts and settles.
- Measure: draw the PNG into an RGBA buffer with CoreGraphics and print the bounding box of the element per frame (blue capsule, white glyphs). That is how "the pill is 180×47 in every frame but the digits grow 116 → 149 px" was established.
- Report the curve: duration between first and last changed frame, and whether the value passes its target and comes back (overshoot = bounce).

**Use when:** an animation looks wrong and the code has more than one suspect. **Cost:** a minute of ffmpeg plus one throwaway script.

## Choosing the layer

| Question | Layer |
| --- | --- |
| Is the text correct, is the width right? | 0 |
| Does the row look right in dark mode, does it truncate? | 1 |
| Does clicking this copy the code and close the popover? | 2 |
| Does the status item open the popover where it should? | 3 |
| Does the reveal bounce? | 4 |

If a live run is needed, ask before touching the display. In CodeCatch the blocker is recorded in `TODO.md`.

## Pitfalls that cost hours

| Symptom | Cause |
| --- | --- |
| Snapshot appears on the person's screen | `NSWindow` clamped to a real screen; override `constrainFrameRect` |
| Status item at `y = -68`, no popover after `AXPress` | Menu bar hidden (full-screen app); press "succeeds", nothing opens |
| Blur/materials missing from a capture | `cacheDisplay` does not see CA layers |
| `ImageRenderer` output is blank | View reads app state, or `scale` left at 1 |
| All but one virtual display is black | One dispatch queue shared between displays |
| `CGDisplayCreateImage` will not compile | Obsoleted in macOS 15; use `screencapture -l` |
| Click does nothing | Pointer not warped first; SwiftUI hover needs a real move |
| Screenshot permission denied silently | Screen Recording is per-process, inherited from the terminal |
| Text scales on hover, capsule does not | `minimumScaleFactor` re-fitting inside a fixed frame; usually paired with a bouncy spring |
| Animation looks "childish" | Bounce on a frequent hover/unlock; see `review-animations` standards — hover is near-imperceptible or nothing |

## Checklist for a new menubar app

1. Make the model testable and get layer 0 green first.
2. Add a `--snapshot <dir>` debug flag that renders every view in light and dark. Assert on pixels only where numbers matter.
3. Build a `scripts/e2e/` driver binary: `vd`, `windows`, `status`, `press`, `click`, `hover`, `shot`, `dump`. One command per line, JSON out.
4. Check `AXIsProcessTrusted` / screen-recording permission at startup and print what is missing.
5. Never order a window without the `constrainFrameRect` override.
6. When a run needs a display, create a virtual one, move the app there, and destroy it on exit.
7. Verify motion with frame extraction, not with an eye on a live screen.
