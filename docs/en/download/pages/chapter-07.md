# Boundary between link activation and format negotiation

Current edition · Human review pending

## Separating path selection from format negotiation

Even when all links are connected, the path chosen, the step that fails, and the configuration left behind differ depending on the routing configuration of the intermediate device and the formats at each end of the links.

```mermaid
flowchart TB
  v1["Camera matching time"]
  v2["Path search"]
  v3["Configuration time"]
  v4["Link activation"]
  v5["Format propagation"]
  v1 -->|"calls"| v2
  v2 -->|"passes recorded path"| v4
  v3 -->|"calls"| v4
  v3 -->|"calls"| v5
```

Looking at imx8-isi, path search runs once at camera matching time, only recording the path and leaving links untouched. Link activation and format propagation then run in sequence at configuration time. Path search does not check whether links are enabled; it only consults the device's active routes. Link activation skips links that are already enabled and stops at the first failure. Format propagation only compares the code and size. Had these three responsibilities been combined, selecting candidate paths could change device state, and it would be hard to report a failure to enable a link separately from a format mismatch. This explanation is limited to the path imx8-isi calls; whether the simple handler has the same structure cannot be determined from the visible scope.

## Active routes and candidate paths

If a sink pad has at least one active route, only links from that source pad become candidates; if none exist, all source pads are candidates.

```mermaid
flowchart TB
  v1["Sensor starting point"]
  v2["Intermediate device sink pad"]
  v3["Only active route source pad"]
  v4["All source pads"]
  v5["Next device candidate"]
  v6["Parent recorded first"]
  v7["ENOLINK error"]
  v1 -->|"no sink pad so all are <br/>candidates"| v4
  v2 -->|"active route restricts"| v3
  v2 -->|"no active route or lookup <br/>fails so expand"| v4
  v3 -->|"add link end device"| v5
  v4 -->|"add link end device"| v5
  v5 -->|"keep first discovery"| v6
  v5 -->|"return when no target"| v7
```

Consider a device like a formatter with two source pads. If there is an active route from the sink pad to one source pad, links on the other source pad drop out of the candidates. If there is no active route, both source pads are candidates, and for paths with the same device count, the parent record stays with whichever was discovered first by pad and link order. There are some exceptions. If a route is inactive, it does not block candidates and instead expands to all source pads; the same happens if opening the device or querying the route fails. If the source pad the route points to does not exist, all collected candidates are discarded and it expands to all source pads. Routes are filtered only by sink pad number, not stream number. If all candidates are exhausted and no target is found, it returns ENOLINK without recording a path, and imx8-isi's match skips that sensor.

## Callers and failure handling for link activation

At configuration time, the pipeline handler calls initLinks to enable links; already enabled links are skipped, and if a disabled link fails, it stops right there.

```mermaid
flowchart TB
  v1["Camera matching time"]
  v2["Path search"]
  v3["Configuration time"]
  v4["Link iteration"]
  v5["Check active flag"]
  v6["Skip"]
  v7["Activation request"]
  v8["Update flag"]
  v9["Return error immediately"]
  v10["Configuration aborted"]
  v1 -->|"calls"| v2
  v3 -->|"calls"| v4
  v4 -->|"check each link"| v5
  v5 -->|"skip if already enabled"| v6
  v5 -->|"request if disabled"| v7
  v7 -->|"record on success"| v8
  v7 -->|"stop on failure"| v9
  v9 -->|"configuration function <br/>passes"| v10
  v8 -->|"continues to next link"| v5
  v6 -->|"continues to next link"| v5
```

A link cached as already enabled does not call setEnabled, so it cannot fail. For a disabled link, the flag is updated only after setEnabled succeeds in the kernel request; if it fails, the flag stays unchanged, and initLinks returns that value immediately when it is negative. Links enabled before it are not reverted, links after it are not attempted, and imx8-isi returns the error without reaching sensor format configuration. Since the cache is the decision basis, skipping may be wrong if it diverges from the kernel's actual state. setEnabled treats any nonzero value as an error while initLinks treats only negative values as errors; I did not verify what happens when a positive value is returned.

## Format propagation and color space comparison

Each link compares only code and size, so links differing only in color space pass without error, while a difference in code or size returns -EINVAL.

```mermaid
flowchart TB
  v1["First sensor link"]
  v2["Read source pad format"]
  v3["Set sink pad format"]
  v4["Return ioctl error"]
  v5["Reflect driver-applied <br/>values"]
  v6["Compare code and size"]
  v7["Return EINVAL"]
  v8["Only color space differs"]
  v9["Next link"]
  v1 -->|"request caller format as-is"| v3
  v2 -->|"request format read"| v3
  v3 -->|"return if ioctl fails"| v4
  v3 -->|"overwrite on success"| v5
  v5 -->|"compare result"| v6
  v6 -->|"return if different"| v7
  v8 -->|"passes, not a compared item"| v6
  v6 -->|"continue if same"| v9
  v9 -->|"re-read if not sensor"| v2
```

The first link, whose source is the sensor, requests the caller's format for the sink, and subsequent links read the active format of the source pad and request it. Even when the driver adjusts the size, setFormat succeeds and returns the adjusted value, so in tests large and zero size settings also succeed. Rejection is handled by the caller's code and size comparison. Color space is not part of this comparison, so if code and size match, it returns 0 even if color spaces differ, and the sink does not set the CSC flag. The returned color space is overwritten when the next link reads the source pad format, and the value from the last link remains with the caller, which imx8-isi writes back into the ISI sink pad configuration. Whether a call passing only a pad number is forwarded with stream 0 and the active format cannot be verified because that overload's body is not available. If the driver does not support color space, there is no value to compare.

## State left after an error

The visible code has no rollback, so links and formats applied up to the failure point remain as they are.

```mermaid
flowchart TB
  v1["Link activation failure"]
  v2["Previously enabled link"]
  v3["Format propagation failure"]
  v4["Already applied format"]
  v5["Configuration function <br/>early return"]
  v6["Previous enabledStreams list"]
  v1 -->|"left enabled"| v2
  v1 -->|"passes error"| v5
  v3 -->|"leaves applied values"| v4
  v3 -->|"passes error"| v5
  v5 -->|"not updated so it persists"| v6
```

In format propagation, a stage that fails the code or size comparison already has its sink configuration applied, and earlier stages' settings also remain. imx8-isi clears enabledStreams after format propagation, so if link activation or format propagation fails, the stream list from the previous configuration remains. If the failure happens midway through the stream loop, the list is only partially filled. One can infer that retrying the same configuration would skip already enabled links and resume from the remaining ones, but I did not verify whether callers outside these files recover from this or whether the kernel keeps the active format.

## Scope covered by tests

The provided tests check only link flags and size correction on vimc; path selection and color space comparison are not covered.

The link test observes on vimc whether the flag changes after setEnabled and whether deactivating an immutable link fails, and it is skipped if vimc is absent. The format test checks whether an unrealistic size on Scaler pad 0 is corrected and succeeds. Neither test calls init, initLinks, or configure of MediaPipeline, so candidate changes from active routes, state after a failed enable, and results for links differing only in color space are conclusions from code reading only. The simple handler's link and format configuration has no body, so the same conclusions were not applied. Two things to check directly: change only one route to inactive and compare how the path log differs. After inducing a failure, read the link and format state directly from the device to confirm.
