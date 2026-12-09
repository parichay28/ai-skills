# Reference: macOS menubar E2E

Companion to `SKILL.md`. Every snippet below ran on macOS 15.6.1 with Command Line Tools only (`swift-driver 1.120.5`, SDK 15.5). CodeCatch paths are examples; the technique is general.

## 0. Permissions

```swift
import ApplicationServices

AXIsProcessTrusted()                    // Accessibility: AXPress, AX frames, AX dumps
CGPreflightScreenCaptureAccess()        // Screen Recording: screencapture of a window
```

Both are granted **per executable/terminal**, not per script. A driver launched from a terminal inherits the terminal's grants; a new `.app` does not. `CGRequestScreenCaptureAccess()` prompts once and is asynchronous — don't call it from a test that needs the answer immediately.

## 1. Off-screen renderer (`Snapshot.swift`)

```swift
let host = NSHostingView(rootView: view.background(Color(nsColor: .windowBackgroundColor)))
let window = SnapshotWindow(
    contentRect: NSRect(x: -4000, y: 0, width: 600, height: 600),
    styleMask: .borderless, backing: .buffered, defer: false)
window.appearance = NSAppearance(named: .darkAqua)
window.contentView = host
host.frame.size = host.fittingSize
window.setContentSize(host.fittingSize)
window.orderFrontRegardless()
RunLoop.main.run(until: Date().addingTimeInterval(0.4))   // async work: logos, layout passes

let rep = host.bitmapImageRepForCachingDisplay(in: host.bounds)!
host.cacheDisplay(in: host.bounds, to: rep)
try rep.representation(using: .png, properties: [:])?
    .write(to: URL(fileURLWithPath: "\(dir)/menu-dark.png"))
window.orderOut(nil)

private final class SnapshotWindow: NSWindow {
    override func constrainFrameRect(_ frameRect: NSRect, to screen: NSScreen?) -> NSRect { frameRect }
}
```

Why the subclass: AppKit calls `constrainFrameRect` before ordering a window and pulls it onto a real screen. Without the override, `-4000` shows up on the person's desktop. Verified with `CGWindowListCopyWindowInfo`.

Limits:

- `cacheDisplay` renders the view's backing store; Core Animation (`.blur`, `.regularMaterial`, `.symbolEffect`) is not in it. CodeCatch renders the blur sample separately with `ImageRenderer`, which also cannot draw `MenuContent()` (app state).
- Promote the app to `.accessory` and never call `activate()`; the render must not steal focus.
- A debug-only flag (`--snapshot <dir>`) keeps this out of release builds, which is why the local Release bundle silently ignores it. Build Debug via `scripts/debug.sh` when checking layout.

## 2. Accessibility: the status item

```swift
let app = AXUIElementCreateApplication(pid)
guard let bar = attribute(app, "AXExtrasMenuBar") as! AXUIElement? else { /* no status item */ }
let items = children(bar)                     // AXMenuBarItem, title/description = the label
AXUIElementPerformAction(items[0], kAXPressAction as CFString)
```

- `AXExtrasMenuBar` is a private-ish attribute name and is the only route to status items; `kAXMenuBarAttribute` is the app menu bar.
- The menu bar is presented for the **active display**. With the person in a full-screen app the menu bar is hidden, items report `y = -68`, and `AXPress` returns `.success` while no popover opens. Success here means "the action was delivered", not "a window appeared". Confirm with `CGWindowList`: no new window ⇒ the press did nothing visible.
- Status items replicate visually onto a virtual display but are not in that display's `AXExtrasMenuBar` unless it is active.

Dump the popover's AX tree (role, title, value, frame, actions) before clicking anything; SwiftUI exposes buttons as `AXButton` with the label as title, and `AXPress` on them is more reliable than a coordinate click.

## 3. Pointer: click and hover

```swift
func click(_ point: CGPoint) {
    let saved = CGEvent(source: nil)?.location ?? .zero
    CGWarpMouseCursorPosition(point)
    Thread.sleep(forTimeInterval: 0.08)                 // let hover settle first
    for type in [CGEventType.leftMouseDown, .leftMouseUp] {
        CGEvent(mouseEventSource: nil, mouseType: type,
                mouseCursorPosition: point, mouseButton: .left)?
            .post(tap: .cghidEventTap)
        Thread.sleep(forTimeInterval: 0.03)
    }
    CGWarpMouseCursorPosition(saved)                    // never leave the pointer moved
}

func hover(_ point: CGPoint, for seconds: Double) {
    let saved = CGEvent(source: nil)?.location ?? .zero
    CGWarpMouseCursorPosition(point)
    CGEvent(mouseEventSource: nil, mouseType: .mouseMoved,
            mouseCursorPosition: point, mouseButton: .left)?
        .post(tap: .cghidEventTap)
    Thread.sleep(forTimeInterval: seconds)
    CGWarpMouseCursorPosition(saved)
}
```

Posting `mouseMoved` matters: warping the cursor alone updates the pointer but not always the hover state. A click without the settle sleep lands before `onHover` has run, so a row never becomes `active` and the press goes to the wrong target.

## 4. Capturing one window

```swift
let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]] ?? []
for w in list where (w[kCGWindowOwnerPID as String] as? pid_t) == pid {
    let id = w[kCGWindowNumber as String] as! CGWindowID      // → screencapture -l
    let bounds = w[kCGWindowBounds as String] as! [String: CGFloat]
    let layer = w[kCGWindowLayer as String] as! Int
}
```

```bash
screencapture -x -o -l <windowID> shot.png     # -x: no sound, -o: no shadow
```

`.optionOnScreenOnly` excludes the `-4000` snapshot window, which is how the "renderer cannot appear on the display" fix is verified: no window in the list, and 35 PNGs produced in 28 s.

`CGDisplayCreateImage` and `CGWindowListCreateImage` are unavailable/obsoleted in macOS 15; `screencapture -l` is the replacement.

## 5. Virtual display

```swift
typealias InitMode = @convention(c) (AnyObject, Selector, Int, Int, Double) -> AnyObject?
typealias InitDisplay = @convention(c) (AnyObject, Selector, AnyObject) -> AnyObject?
let msgSendMode = unsafeBitCast(dlsym(UnsafeMutableRawPointer(bitPattern: -2), "objc_msgSend"), to: InitMode.self)
let msgSendDisplay = unsafeBitCast(dlsym(UnsafeMutableRawPointer(bitPattern: -2), "objc_msgSend"), to: InitDisplay.self)

func instance(_ name: String) -> NSObject { (NSClassFromString(name) as! NSObject.Type).init() }

let descriptor = instance("CGVirtualDisplayDescriptor")
descriptor.setValue("E2E", forKey: "name")
descriptor.setValue(width, forKey: "maxPixelsWide")
descriptor.setValue(height, forKey: "maxPixelsHigh")
descriptor.setValue(NSValue(size: NSSize(width: width / 3, height: height / 3)), forKey: "sizeInMillimeters")
descriptor.setValue(0xE2E0, forKey: "productID")
descriptor.setValue(0xE2E1, forKey: "vendorID")
descriptor.setValue(1, forKey: "serialNum")
descriptor.setValue(DispatchQueue(label: "e2e.vd.\(UUID())"), forKey: "queue")   // one per display

let modeClass = NSClassFromString("CGVirtualDisplayMode") as! NSObject.Type
let allocated = (modeClass as AnyObject).perform(NSSelectorFromString("alloc"))!.takeUnretainedValue()
let mode = msgSendMode(allocated, NSSelectorFromString("initWithWidth:height:refreshRate:"), width, height, 60)!

let settings = instance("CGVirtualDisplaySettings")
settings.setValue(scale, forKey: "hiDPI")
settings.setValue([mode], forKey: "modes")

let displayClass = NSClassFromString("CGVirtualDisplay") as! NSObject.Type
let displayAlloc = (displayClass as AnyObject).perform(NSSelectorFromString("alloc"))!.takeUnretainedValue()
let display = msgSendDisplay(displayAlloc, NSSelectorFromString("initWithDescriptor:"), descriptor)! as! NSObject
_ = display.perform(NSSelectorFromString("applySettings:"), with: settings)
// display.value(forKey: "displayID") as? CGDirectDisplayID
```

Confirmed on 15.6.1: IDs 4/5/6, `bounds = (1440, 0, 1512, 982)`, `1512x982` px. Hold a strong reference for the run; releasing removes the display.

Costs and caveats:

- Creating or destroying a display makes the window server **relocate windows and Spaces** — a full-screen app on the real display gets pulled around. This is why layer 3 is a last resort while the person is working.
- One queue per display, or only the last one shows an image.
- A virtual display can be made the active display via `CGDisplaySetActive`-equivalent, but that moves the person's UI onto it. Don't.

## 6. Motion from a recording

```bash
# 1. Frames at display rate, cropped to the element under test
ffmpeg -ss 2.0 -t 0.8 -i rec.mov -vf "fps=60,crop=210:60:2440:315" frames/t%03d.png

# 2. A contact sheet — read the direction and the settle point
ffmpeg -i frames/t%03d.png -filter_complex "scale=315:-2,tile=4x5" -frames:v 1 sheet.png
```

Then measure, don't guess. Draw each PNG into an RGBA buffer (`CGContext`, 8 bpc, `premultipliedLast`), threshold the element's colour, and print the bounding box:

```swift
let isBlue = b > 170 && r < 90 && g > 90 && g < 190
```

Report per frame: capsule `w×h` and text `w×h`. Three outcomes are distinguishable — stable capsule + growing text (a fit/scale animation), changing capsule (layout), repeating values (an interrupted or restarted animation). The CodeCatch reveal measured `180×47` capsule in every frame with the digits going `116 → 149 px` wide in ~200 ms: the capsule never moved, so the zoom could only come from the text re-fitting, i.e. `minimumScaleFactor`.

Note `ffmpeg -ss` before `-i` seeks the container (fast); after `-i` it decodes (frame-accurate). Use the latter when the first frame matters.

## 7. The driver

`scripts/e2e/main.swift`, built by `scripts/e2e/run.sh` to `.build-local/e2e`. Commands, one per invocation:

| Command | Purpose |
| --- | --- |
| `vd` | create a virtual display, hold it until killed, print `{"displayID":…,"bounds":…}` |
| `windows <pid>` | on-screen windows of the app: id, layer, bounds |
| `status <pid>` | status items in `AXExtrasMenuBar` with frames |
| `press <pid> [x]` | AX-press the status item containing x |
| `click <x> <y>` | click with pointer restore |
| `hover <x> <y> [s]` | park the pointer for s seconds, then restore |
| `dump <pid> [text]` | AX tree: role, title, value, frame, actions |
| `move <pid> <text> <x> <y>` | move the AX window whose title contains text |
| `shot <wid\|pid> <path>` | capture a window by `CGWindowID`, or the app's frontmost |
| `cursor` | print pointer position |

Everything prints to stdout and exits; no daemon, no state. Compose with shell.

## 8. CodeCatch specifics

- Debug flags: `--snapshot <dir>` (layer 1), `--preview-recovery`, `-autoCopy NO`, `-showHUD NO`, `-conceal`, `-material`.
- The local bundle is Release, where `#if DEBUG` is compiled out; use `scripts/debug.sh` for snapshot runs.
- `scripts/build-local.sh --build-only` builds and ad-hoc signs without installing; `scripts/test.sh` runs the 252-test suite.
- The popover is `MenuBarPopover` (`isOpen`/`open()`/`close()`); `MenuContent` wraps its content in `leave {}`, which is the hook a row would call to dismiss on click.
- Known blocker: while the person runs a full-screen app, the status item is unreachable and live checks must wait — tracked in `TODO.md`.
