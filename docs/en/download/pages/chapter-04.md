# Stream candidate selection and per-pipeline stream limit

Current edition · Human review pending

## Role candidate selection and trial order

If the role is omitted and there are no stream options, cam tries the Viewfinder candidate first. If it is accepted, Raw is not tried. If there is at least one option, the candidate list is fixed to one candidate, and the Raw fallback disappears.

```mermaid
flowchart TB
  v1["No stream options"]
  v2["Stream options present"]
  v3["Try Viewfinder candidate"]
  v4["Try Raw candidate"]
  v5["Accept candidate"]
  v6["Return after failure message"]
  v1 -->|"try first"| v3
  v3 -->|"non-null, count matches"| v5
  v3 -->|"acceptance not met"| v4
  v4 -->|"non-null, count matches"| v5
  v4 -->|"Raw also not met"| v6
  v2 -->|"whole list is one candidate"| v5
  v2 -->|"that candidate not met"| v6
```

With no options, the candidate list holds a one-entry Viewfinder list and a one-entry Raw list, in that order. Since each candidate has only one role, this path requests only a single stream.

A candidate is accepted immediately if its setting is not null and its item count equals the number of candidate roles. This condition does not include the validate result. If Viewfinder meets the condition, Raw is not tried. If you change the order, Raw is accepted first. However, changing the order only changes the role of the single stream and does not affect the format of multiple streams.

Multiple streams are possible only when stream options exist and the candidate list is fixed to one candidate. In that case, each item's role is read, and items without a role key are filled with Viewfinder. Even with several items, the whole list is one candidate. Specifying only the resolution does not add a Raw fallback. If that candidate does not meet the condition, it is not reduced to a single stream and retried.

An unknown role name becomes an error during option parsing, so it never reaches this filling path. If all candidates fail, the constructor prints the default stream configuration failure message and returns. I did not confirm how the caller handles a session without configuration.

This section covers only candidate acceptance. Pre-validation after acceptance and the effect of strict-formats are explained in sections 2 and 4. Customers or new engineers who need Raw should not expect Raw to be selected without options. They must specify role raw directly.

## Pre-validation and re-validation in the configure call

cam pre-validation accepts Adjusted only when strict-formats is absent. However, the configure call that applies the settings calls validate again internally. If the result is not Valid, it returns -EINVAL even for Adjusted.

```mermaid
flowchart TB
  v1["Pre-validation"]
  v2["Settings confirmed"]
  v3["Constructor returns"]
  v4["Re-validate in configure <br/>call"]
  v5["Return -EINVAL"]
  v6["Handler configure"]
  v7["Switch to Configured"]
  v1 -->|"Valid or adjustment allowed"| v2
  v1 -->|"Invalid or strict"| v3
  v2 -->|"configure call"| v4
  v4 -->|"if not Valid"| v5
  v4 -->|"if Valid"| v6
  v6 -->|"all Streams connected"| v7
```

Pre-validation decides in the cam session constructor whether to confirm the settings. Valid proceeds as is. Adjusted prints a message and returns if strict-formats is present; if it is absent, it prints only an adjustment message and proceeds. Invalid prints a message and returns, and on return the session's settings remain empty.

However, if the handler's generateConfiguration already adjusted the settings with validate at the end, cam pre-validation can report Valid. In that case, strict-formats may not necessarily detect that adjustment.

A separate configure call applies the settings to the camera. This call opens only in the Acquired or Configured state, and if the access check fails, it returns that error as is. If the check passes, it clears all Stream connections, calls validate again, and returns -EINVAL if the result is not Valid. This re-validation has no strict branch, so Adjusted also yields the same error.

Because validate fixes settings in place, I infer that settings already fixed by pre-validation usually become Valid at re-validation, but I did not confirm this for every handler. If re-validation passes, handler configure is called and failure values are passed through as is. The switch to Configured occurs only after all checks. If you consider adopting this, run a request that yields Adjusted with strict-formats present and absent to compare.

## rkisp1 path limit and Raw mixing

In rkisp1, if the item count exceeds the path count, validate truncates the items and marks the result Adjusted. After that, the handling of the remaining items depends on whether the first stream is Raw.

```mermaid
flowchart TB
  v1["Item count exceeds path <br/>count"]
  v2["Truncate to path count, <br/>Adjusted"]
  v3["Determine first stream type"]
  v4["Keep only one Raw, Adjusted"]
  v5["Delete Raw items, Adjusted"]
  v6["Try path"]
  v1 -->|"truncate if exceeded"| v2
  v1 -->|"within limit"| v3
  v2 -->|"after truncation"| v3
  v3 -->|"first Raw, two or more"| v4
  v3 -->|"first not Raw, Raw present"| v5
  v3 -->|"proceed without state change"| v6
  v4 -->|"try path with remaining <br/>items"| v6
  v5 -->|"try path with remaining <br/>items"| v6
```

The path limit is 2 if a self path exists, otherwise 1. If the application adds items and exceeds the limit, validate truncates to the path count and marks the result Adjusted. Truncation happens first, so if YUV, YUV, Raw is requested with path count 2, Raw disappears through truncation.

After truncation, the type of the first stream is the fork. If the first stream is Raw and there are two or more items, only one is kept and the state becomes Adjusted. If there is only one item, this step does not change the state. Color space validation may have already set the state to Adjusted before this step, so keeping the state means leaving that value as is.

If the first stream is not Raw, Raw items are removed. The state becomes Adjusted only when items are actually removed; otherwise the state stays the same. Therefore, Raw followed by YUV and YUV followed by Raw give different results.

Customers or new engineers who want to use Raw together must first decide whether Raw goes before or after the other items in the request. The path that returns nullptr when the role list exceeds the limit, bufferCount handling, and path evaluation order are outside this section's scope. The rest of the adjustment attempt and the final Invalid condition could not be confirmed because the excerpt was cut off.

## imx8-isi pipe distribution and output combination

In imx8-isi, the allowed output combinations are determined by validate, which checks the first stream's actual pixel format and the width limit for multiple streams. They are not determined by the number of pipes and cameras. The generation step does not check that result.

```mermaid
flowchart TB
  v1["Width limit and first <br/>format check"]
  v2["All streams to first RAW <br/>format and size"]
  v3["RAW or unsupported to YUYV"]
  v4["Select sensor format and <br/>size"]
  v5["Invalid"]
  v6["First stream RAW path"]
  v7["First stream non-RAW path"]
  v1 -->|"first format is RAW"| v6
  v1 -->|"first format not RAW"| v7
  v6 -->|"RAW code present"| v2
  v7 -->|"YUV code present"| v3
  v2 -->|"validation continues after <br/>adjustment"| v4
  v3 -->|"validation continues after <br/>adjustment"| v4
  v6 -->|"RAW code absent"| v5
  v7 -->|"YUV code absent"| v5
  v4 -->|"no matching sensor size"| v5
```

match returns false if there is no sensor, the pipe is not found, or there are more cameras than pipes. If it passes, it passes the quotient of pipe count divided by sensor count to the ISICameraData constructor. The constructor sets the stream count to the smaller of that quotient and the constant 3. With 8 pipes and 2 cameras, 3 pipes are used per camera and two pipes go unused. With 5 pipes and 2 cameras, 2 pipes are used per camera and one pipe goes unused.

If a role list requests 3 items, the count check rejects it with nullptr for 5 pipes and 2 cameras, and passes it for 8 pipes and 2 cameras. If you add items directly so that the limit is exceeded, validate truncates them by size and marks the result Adjusted.

If you assign 3 streams each to two cameras, the first camera uses pipes 0 to 2 and the second uses pipes 3 to 5. match sets the start position xbarSourceOffset\_ by multiplying the number of cameras already registered by the streams per camera. The input pad connected to the sensor is xbarSinkIndex. The output pad is found by adding the start position and the stream index to xbarFirstSource.

When a request is submitted, queueRequestDevice finds the pipe with pipeFromStream and hands the buffer to the capture node. On completion, there is no need to search pipes in the reverse direction. The handler that receives the bufferReady signal from the capture node finds the request from the buffer, and when the last buffer finishes, it reports request completion.

On the first device acquisition, when the use count is 0, the shares for all cameras are applied at once. The configure call sets the same format on all pipe input pads of this camera, but sets output only on the streams present in the settings.

The combination is determined by the actual format of the first stream, not by the role name. If the first format is RAW, only the first stream is limited to the maximum resolution, and then all streams are matched to that format and size. If it is not RAW, each stream whose format is RAW or is missing from the conversion table is changed to YUYV, and its size is limited. If the first stream is not RAW and the sensor outputs only Bayer, there is no YUV code, so the result is Invalid. Therefore, the second stream of a Viewfinder followed by Raw becomes YUYV only when the first stream was built with a YUV setting. If the sensor outputs only Bayer and the first stream becomes Raw, the second stream also follows that Raw format and size.

Finishing format adjustment does not end validation. After the sensor media bus code is chosen from the first stream's format, the first sensor size that is at least the largest stream size and within the width limit is selected. If no matching size exists, the result is Invalid. The line with this failure condition is cut off in the excerpt, so I relied only on the message and the return. With two or more streams, the sensor resolution width lowered to 2048 or less becomes the maximum resolution used for size limits and sensor size selection. With one stream, this limit does not apply.

The generation step calls validate but does not check the result, so an Invalid setting may be returned. In that case, an adjustment already applied may not be reported again as Adjusted in cam pre-validation, so strict-formats may not necessarily detect it. The actual formats supported by the sensor and conversion table, and whether the stream width actually drops, could not be confirmed because the body is absent. The compatibility test uses at most 2 roles, so it does not guarantee a 3-request case or the width 2048 boundary. Before adoption, request the needed combinations on the target board, including the actual format of the first stream and the width 2048 boundary.

## Distinguishing request count and buffer policy

When the queue count reaches the limit, cam skips only additional queuing, and requests already in the queue continue to complete. captureDone is emitted once, only for the request where the completion count first reaches the limit.

```mermaid
flowchart TB
  v1["Request completion callback"]
  v2["Ignore cancelled request"]
  v3["processRequest"]
  v4["Emit captureDone"]
  v5["Call queueRequest"]
  v6["Skip extra queuing"]
  v7["End arrivals after limit"]
  v1 -->|"cancelled state"| v2
  v1 -->|"other states"| v3
  v3 -->|"completion count reaches <br/>limit"| v4
  v3 -->|"below limit, no sink held"| v5
  v3 -->|"already at or above limit"| v7
  v5 -->|"queue count at or above <br/>limit"| v6
```

If the queue count is at or above the limit, queueRequest queues nothing and returns 0, but it does not end the capture. Therefore, if the limit is less than nbuffers, some requests are not queued, and this is not treated as an error. If the count is below the limit, it is incremented before the handler call result is checked.

Completion is delivered through a callback, not through the return value of the queue call. Cancelled requests and requests that return after the limit is reached are not requeued, and the return value of the requeue is not checked. captureDone is emitted only for the request where the completion count first reaches the limit, and requests that arrive afterward return silently at the start of processRequest. If a sink holds a request, cam does not requeue it; sinkRelease requeues it when the sink returns it.

cam uses the minimum allocated count across streams as nbuffers, creates that many requests, and puts the buffer at the same index from each stream into each request. When request creation returns nullptr because of a state check failure, cam reports only ENOMEM. The buffer count of 4 in rkisp1 and the queue limit of 4 are different configuration values. How the base class applies the limit, and whether the allocated count follows bufferCount, could not be confirmed because the body is absent.

imx8-isi stops at the first queue failure, and no code is visible that returns buffers already queued. lc-compliance uses at most 2 roles per camera, and the reconfiguration test compares only fd counts, so simultaneous completion of two cameras is not guaranteed for either. On the target board, start two sessions at the same time and directly confirm that each session completes as many requests as its request count.
