# Why a viewfinder request can produce Raw or two streams can disappear

Review copy

## Why can a viewfinder candidate contain Raw?

In a session where roles are omitted, ISI can put a Raw configuration in the first candidate even when a viewfinder is expected.

```mermaid
flowchart TB
  v1["Session without stream <br/>options"]
  v2["Viewfinder candidate in <br/>current order"]
  v3["Raw candidate if reordered"]
  v4["ISI candidate generation <br/>and validation"]
  v5["First candidate existence <br/>and count check"]
  v6["Next candidate generation <br/>and validation"]
  v7["Next candidate existence <br/>and count check"]
  v8["Selected configuration"]
  v9["Option application and <br/>validation"]
  v10["Exit on failure"]
  v1 -->|"Try first in the current <br/>order"| v2
  v1 -->|"Try first if reordered"| v3
  v2 -->|"Generate and validate in ISI"| v4
  v3 -->|"Generate and validate in ISI"| v4
  v4 -->|"Pass the result without <br/>checking validation status"| v5
  v5 -->|"Select if the candidate <br/>exists and has one entry"| v8
  v5 -->|"Try the next role if the <br/>candidate is absent or the <br/>count differs"| v6
  v6 -->|"Check whether the generated <br/>result exists and count its <br/>entries"| v7
  v7 -->|"Select if the candidate <br/>exists and has one entry"| v8
  v7 -->|"Exit if the candidate is <br/>absent or the count differs"| v10
  v8 -->|"Apply options and validate"| v9
  v9 -->|"Exit if application fails <br/>or validation is rejected"| v10
```

If there are no stream option entries and ISI fails to generate a processed format for the viewfinder but succeeds in generating Raw, the session selects the first candidate with the correct entry count and does not try a separate Raw candidate. ISI validates the candidate before returning it but does not check the status; if validation changes the entry count, the session's count check may yield a different result. If the candidate order is changed to try Raw first, the session selects the Raw candidate when it exists and has one entry, and tries the viewfinder if it is absent or has a different count. It exits if neither candidate meets the conditions. If stream option entries exist and only their roles are omitted, each entry has the viewfinder role, so this fallback is not used. After selection, the session exits if applying options fails or validation returns Invalid. It accepts Adjusted in normal mode but exits under strict-formats, without retrying another candidate.

## When are two roles rejected in rkisp1?

Without a self path, a request for two roles fails the limit check before the main path is assigned.

```mermaid
flowchart TB
  v1["Role request"]
  v2["Path count limit check"]
  v3["Limit exceeded"]
  v4["Role processing and default <br/>path"]
  v5["Raw failure with multiple <br/>roles"]
  v6["Post-generation validation"]
  v7["Empty and sensor <br/>configuration checks"]
  v8["Validation failure"]
  v9["Entry count and Raw <br/>adjustment"]
  v10["Per-path validation"]
  v1 -->|"Check the limit"| v2
  v2 -->|"Reject if the limit is <br/>exceeded"| v3
  v2 -->|"Process roles if within the <br/>limit"| v4
  v4 -->|"Reject Raw when processing <br/>multiple roles"| v5
  v4 -->|"Validate after generating <br/>all configurations"| v6
  v6 -->|"Check before reducing <br/>entries"| v7
  v7 -->|"Return if the configuration <br/>is empty or the sensor <br/>request is invalid"| v8
  v7 -->|"Adjust entries if the <br/>checks pass"| v9
  v9 -->|"Find paths for remaining <br/>entries"| v10
  v10 -->|"Return if all paths reject <br/>the entries"| v8
```

With a self path, the limit is two, but multiple roles including Raw fail when Raw is processed. If Raw comes later, default configurations for earlier roles may already have been generated. Default generation prefers the main path and does not check the return value of the final validation. Validation rejects an empty configuration and checks that the requested sensor configuration is valid and its bit depth is 8, 10, or 12 before reducing entries. If the first format is Raw, it keeps only one entry; otherwise, it removes Raw entries. It then tries main and self in that order without allowing adjustments, and if those fail, tries them again in the same order with adjustments allowed. When using a dewarper, however, internal path adjustments may be allowed even on the first attempt. If the first of two entries fits both paths, it evaluates the second entry first; if all paths reject an entry, the result is Invalid.

## Is an accepted configuration applied immediately?

The camera clears Stream associations and revalidates the configuration just before applying it, so an earlier validation acceptance does not guarantee success.

```mermaid
flowchart TB
  v1["Session validation passed"]
  v2["Camera state check"]
  v3["Association reset and <br/>revalidation"]
  v4["Validation failure"]
  v5["Handler configuration"]
  v6["Handler error"]
  v7["Stream check"]
  v8["Active configuration"]
  v1 -->|"Request application"| v2
  v2 -->|"Proceed if the state permits"| v3
  v2 -->|"Return if the state is wrong"| v4
  v3 -->|"Return if the result is not <br/>Valid"| v4
  v3 -->|"Call the handler if Valid"| v5
  v5 -->|"Return the error unchanged"| v6
  v5 -->|"Check on success"| v7
  v7 -->|"Return if a Stream is <br/>missing"| v4
  v7 -->|"Register if all Streams are <br/>present"| v8
```

If revalidation returns Adjusted or Invalid, the camera returns EINVAL; if the handler fails, its return value is passed through unchanged. Even if the handler succeeds, a missing Stream clears the active list and returns EINVAL. State or connection errors can occur before revalidation.

## How are stream counts and formats determined for two cameras?

ISI divides the number of pipes by the number of discovered sensors to set a per-camera stream limit, and also limits width when two or more streams remain.

```mermaid
flowchart TB
  v1["Discovered sensors and pipes"]
  v2["Per-camera share"]
  v3["Role count check"]
  v4["Generation request failure"]
  v5["Existing configuration <br/>entry count check"]
  v6["Excess entry reduction"]
  v7["Remaining entry count check"]
  v8["Multi-stream width limit"]
  v9["First entry format check"]
  v10["Input format and entry <br/>validation"]
  v11["Sensor size selection"]
  v12["Validation result"]
  v1 -->|"Divide using integer <br/>division"| v2
  v2 -->|"Use as the role limit"| v3
  v3 -->|"Reject if the role count <br/>exceeds the limit"| v4
  v3 -->|"Validate the generated <br/>configuration if within the <br/>limit"| v5
  v2 -->|"Apply the limit to existing <br/>configurations too"| v5
  v5 -->|"Reduce entries if they <br/>exceed the limit"| v6
  v5 -->|"Check the count if it does <br/>not exceed the limit"| v7
  v6 -->|"Check the count after <br/>reduction"| v7
  v7 -->|"Limit width if two or more <br/>remain"| v8
  v7 -->|"Use sensor resolution as <br/>the limit if one remains"| v9
  v8 -->|"Check the first format <br/>after limiting width"| v9
  v9 -->|"Validate according to Raw <br/>or processed format"| v10
  v10 -->|"Return Invalid if no <br/>compatible input exists"| v12
  v10 -->|"Select a size if format <br/>validation succeeds"| v11
  v11 -->|"Return Invalid if selection <br/>fails; otherwise return the <br/>validation status"| v12
```

With 5 pipes and 2 sensors, the per-camera limit is 2, with one pipe left over; with 8 pipes and 2 sensors, the per-camera limit is 4. With a limit of 2, a generation request for 3 roles fails, but 3 existing entries are reduced to 2 and yield Adjusted only if the remaining checks also pass. With two entries remaining, the maximum width is the smaller of the sensor width and 2048; if no suitable sensor size fits within that limit, the result is Invalid. This multi-stream width limit does not apply when only one entry remains. If the first entry is Raw, all entries are set to the same Raw format and size. If it is a processed format, ISI finds a compatible input and then adjusts Raw or unsupported entries to YUYV. If no compatible input is found, it returns Invalid before adjustment.

## Why consider input routing and output configuration separately?

ISI sets a shared input format on all of a camera's pipes and applies individual output settings only to active streams.

```mermaid
flowchart TB
  v1["Sensor inputs and assigned <br/>outputs"]
  v2["Per-camera route entries"]
  v3["Link reset during <br/>configuration"]
  v4["Sensor format propagation"]
  v5["All pipe input pads"]
  v6["Active streams and pipe <br/>selection"]
  v7["Input pad compose"]
  v8["Pipe source pad"]
  v9["Corresponding capture device"]
  v10["Error return"]
  v1 -->|"Create active entries in <br/>match"| v2
  v2 -->|"Reset links during separate <br/>configuration"| v3
  v3 -->|"Set and propagate the <br/>sensor format on success"| v4
  v3 -->|"Return on failure"| v10
  v4 -->|"Configure all input pads on <br/>success"| v5
  v4 -->|"Return on failure"| v10
  v5 -->|"Select a pipe for each <br/>active stream on success"| v6
  v5 -->|"Return on failure"| v10
  v6 -->|"Set compose to match the <br/>size"| v7
  v7 -->|"Set the output format on <br/>success"| v8
  v7 -->|"Return on failure"| v10
  v8 -->|"Set the capture format on <br/>success"| v9
  v8 -->|"Return on failure"| v10
  v9 -->|"Return if configuration <br/>fails"| v10
```

match creates active route entries from each sensor input to its assigned output. A separate configuration step resets links, propagates the sensor format, and configures every pipe input pad for that camera. A comment explains that output links are immutable, so unused pipes are also part of the media pipeline and their input pads are needed for link validation during streaming. For each active stream, ISI configures the corresponding pipe's input compose, source pad format, and capture device format in sequence, returning on an error at any step. Treating input and output as one setting cannot explain why an unused pipe's input is configured while its output is not. The provided implementation does not establish when routes are actually applied during initial acquisition.

## Does queueing buffers mean both cameras will complete?

Successful queueing does not mean completion, and the supplied material contains no test observing both cameras complete concurrently.

```mermaid
flowchart TB
  v1["Active configuration"]
  v2["Buffer export check"]
  v3["Actual allocation per stream"]
  v4["Minimum number of requests"]
  v5["Camera start"]
  v6["Limit check"]
  v7["Queue request check"]
  v8["Asynchronous pipeline <br/>handoff"]
  v9["Buffer completion callback"]
  v10["Request completion"]
  v11["Event loop processing"]
  v1 -->|"Check state and ownership"| v2
  v2 -->|"Export if checks pass"| v3
  v3 -->|"Create requests up to the <br/>minimum count"| v4
  v4 -->|"Attach buffers and start"| v5
  v5 -->|"Check requests on success"| v6
  v6 -->|"Forward if below the limit"| v7
  v7 -->|"Queue if checks pass"| v8
  v8 -->|"Receive a callback on <br/>completion"| v9
  v9 -->|"Complete when all buffers <br/>are deemed complete"| v10
  v10 -->|"Defer processing if not <br/>cancelled"| v11
```

The session allocates buffers for each stream, creates as many requests as the smallest actual allocation count, and attaches one buffer from each stream to each request. Camera checks that it is Configured and that the stream belongs to it and is active before forwarding buffer export; it checks the running state, request, and buffers when queueing a request. When the limit is reached, the session returns success without queueing the request, and it does not immediately requeue a completed request held by the sink. In deployment, check the allocator's rules for duplicate and external buffer lifetimes and the application of shared routing, then start both cameras together and directly verify completion of new requests and each buffer.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
