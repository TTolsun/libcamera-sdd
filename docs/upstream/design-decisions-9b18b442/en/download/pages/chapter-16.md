# Which sensor values are used when the request is 7 but the statistics are 9?

Review copy

## Why are there two numbers for the same capture?

Even if the request is 7, when a non-cancelled statistics buffer has sequence number 9, the code uses frame 7's state and looks up control history using 9.

```mermaid
flowchart TB
  v1["Request frame 7"]
  v2["Frame state"]
  v3["Returned statistics buffer"]
  v4["Statistics sequence 9"]
  v5["Control history lookup"]
  v6["Next request number check"]
  v7["Next number 10"]
  v1 -->|"Identifies"| v2
  v2 -->|"Connects"| v3
  v3 -->|"Provides the sequence <br/>number if not cancelled"| v4
  v4 -->|"Uses for lookup"| v5
  v4 -->|"Compares with the next <br/>number"| v6
  v6 -->|"Updates if the next number <br/>is 9 or less"| v7
```

Treating the two numbers as one cannot explain how the code retains frame 7's state while looking up control history for sequence 9. Statistics follow this path if they are not cancelled, even if they have another error status. If frame\_ for the next request is 9 or less, it is updated to 10; if it is already greater than 9, it is left unchanged. No guarantee was found that the image buffer sequence matches the statistics sequence.

## What changes with RAW?

Non-RAW processing waits for statistics after computing parameters, while RAW processing looks up control history using a non-cancelled image.

```mermaid
flowchart TB
  v1["Request creation"]
  v2["Non-RAW buffer check"]
  v3["Parameter calculation"]
  v4["Parameter queue check"]
  v5["Statistics and image queue"]
  v6["RAW image queue"]
  v7["Non-cancelled statistics"]
  v8["Non-cancelled RAW image"]
  v9["IPA frame processing"]
  v1 -->|"Checks for non-RAW"| v2
  v2 -->|"Requests calculation if <br/>parameter and statistics <br/>buffers are available"| v3
  v3 -->|"Attempts to queue in the <br/>completion callback"| v4
  v4 -->|"Proceeds on success"| v5
  v5 -->|"Returns statistics without <br/>cancellation"| v7
  v7 -->|"Passes the frame number and <br/>statistics cookie"| v9
  v1 -->|"Proceeds for RAW"| v6
  v6 -->|"Returns the image without <br/>cancellation"| v8
  v8 -->|"Passes the frame number and <br/>identifier 0"| v9
```

For non-RAW, request creation fails if parameter or statistics buffers are unavailable. If the parameter calculation completion callback cannot find the frame information or parameter queueing fails, it does not reach the statistics and image queue stage; it does not check the return values of subsequent queue calls. Non-cancelled statistics pass controls looked up by statistics sequence and the statistics cookie, while a non-cancelled RAW image uses the image sequence for lookup and passes identifier 0; the IPA statistics pointer is null. Error statuses other than cancellation also follow this path. Algorithms that do not support RAW are disabled, and even if the IPA sends metadata after issuing sensor controls, that does not mean queueing or actual application succeeded.

## Does cancellation complete the request immediately?

The cancellation path also attempts completion, but the request completes only when all completion conditions are met.

```mermaid
flowchart TB
  v1["Cancelled statistics"]
  v2["Statistics metadata complete"]
  v3["Image return"]
  v4["Image status check"]
  v5["RAW metadata complete"]
  v6["Dewarper usage check"]
  v7["Image buffer completion"]
  v8["Dewarper queue check"]
  v9["Main output buffer <br/>cancellation and completion"]
  v10["Request completion check"]
  v11["Request completion"]
  v12["Wait for dewarper return"]
  v1 -->|"Marks complete"| v2
  v2 -->|"Attempts completion"| v10
  v3 -->|"Checks status"| v4
  v4 -->|"Marks complete if RAW is <br/>cancelled"| v5
  v5 -->|"Checks whether the dewarper <br/>is in use"| v6
  v4 -->|"Checks dewarper usage if <br/>not cancelled or if <br/>cancelled non-RAW"| v6
  v6 -->|"Completes if the dewarper <br/>is not in use"| v7
  v7 -->|"Attempts completion"| v10
  v6 -->|"Proceeds if the dewarper is <br/>in use and the image is <br/>cancelled"| v9
  v6 -->|"Attempts to queue if the <br/>dewarper is in use and the <br/>image is not cancelled"| v8
  v8 -->|"Proceeds if queueing fails"| v9
  v8 -->|"Waits for return if <br/>queueing succeeds"| v12
  v12 -->|"Attempts completion in the <br/>return callback"| v10
  v9 -->|"Attempts completion"| v10
  v10 -->|"Completes when all <br/>conditions are met"| v11
```

For cancelled statistics, the code marks metadata processing complete and attempts request completion without looking up control history or processing statistics in the IPA. A cancelled RAW image also marks metadata processing complete, but a cancelled non-RAW image does not. If the dewarper is not used, the code completes the image buffer and attempts request completion. If the dewarper is used and the image is cancelled or queueing fails, it cancels and completes the request's main output buffer and attempts request completion without waiting for a return. Non-cancelled images include those with other error statuses; if dewarper queueing succeeds, the code waits for the return. Completion waits if request buffers remain incomplete, metadata remains unprocessed, or non-RAW parameters have not yet returned. If the callback cannot find frame information for the buffer, it returns without attempting completion.

## What is read when the delay exceeds the sequence number?

For lookup, the code subtracts the maximum delay from the buffer sequence number, converts the result to int, and compares it with 0; writes use a separate index.

```mermaid
flowchart TB
  v1["Common delayed controls"]
  v2["Buffer sequence number"]
  v3["Lookup index comparison"]
  v4["History lookup"]
  v5["writeCount"]
  v6["Delay difference subtraction"]
  v7["Write index comparison"]
  v8["Write entry check"]
  v9["Separate priority write"]
  v10["Batch write of remaining <br/>controls"]
  v11["Exclude from write"]
  v1 -->|"Uses for lookup"| v2
  v2 -->|"Subtracts the maximum delay <br/>as unsigned, converts to <br/>int, and compares with 0"| v3
  v3 -->|"Selects an index"| v4
  v1 -->|"Uses for writing"| v5
  v5 -->|"Subtracts the difference <br/>between maximum delay and <br/>control delay"| v6
  v6 -->|"Converts to int and <br/>compares with 0"| v7
  v7 -->|"Checks updated on the <br/>selected entry"| v8
  v8 -->|"Writes if updated and <br/>priority"| v9
  v8 -->|"Collects if updated and <br/>non-priority"| v10
  v8 -->|"Excludes if not updated"| v11
```

Subtracting a maximum delay of 2 from sequence 1 first wraps the unsigned value; on implementations where conversion to int produces a negative value, the code reads history entry 0. For writes, it separately compares the result of subtracting the difference between the maximum delay and each control's delay from writeCount. Controls that take effect immediately can also be registered with delay 0 and handled together. Updated priority controls are written separately first, and the rest are written as a batch. Giving VBLANK priority is used to avoid rejecting an EXPOSURE valid in the new range because of the old range, but it is not enforced on every device. The code clears the updated flag without checking write results, so successful application must be verified separately. Each control has 16 history slots, old values can be overwritten, and there is no request count limit check. The test code compares expected history for vivid delays 0, 1, and 2, one initial-value slot, and 15 prior requests, but it does not show execution results or actual sensor application.

## How does RPi align the same controls?

RPi merges stored immediate controls into the current delivery list when they become due according to delayContext.

```mermaid
flowchart TB
  v1["RPi pipeline"]
  v2["Request controls"]
  v3["Delayed controls"]
  v4["Stored immediate controls"]
  v5["delayContext check"]
  v6["Controls to deliver"]
  v7["RPi delayed controls"]
  v8["History lookup"]
  v9["Control list and cookie"]
  v10["Incomplete request cleanup"]
  v11["Cancel and complete <br/>unreturned buffers"]
  v12["Request completion"]
  v1 -->|"Classifies"| v2
  v2 -->|"Identifies controls to delay"| v3
  v2 -->|"Stores the rest with their <br/>sequence number"| v4
  v3 -->|"Adds to the current list"| v6
  v4 -->|"Checks when due"| v5
  v5 -->|"Merges with overwrite when <br/>due"| v6
  v1 -->|"Applies at frame start"| v7
  v7 -->|"Provides lookup"| v8
  v8 -->|"Returns values at the same <br/>index"| v9
  v1 -->|"Provides a cleanup path"| v10
  v10 -->|"Processes remaining buffers <br/>if any"| v11
  v11 -->|"Completes after processing"| v12
  v10 -->|"Completes even if no <br/>buffers remain"| v12
```

Controls to be delayed go into the current delivery list, and the rest are stored with the request sequence number. When a stored sequence number is less than or equal to delayContext, the immediate controls are merged with overwrite. Front-end frame start is connected to delayed control application, and push failures are logged, but the provided pipeline excerpt does not establish a path that directly calls the history lookup. The lookup function itself returns a control list and a cookie from the same index. If immediate sensor controls contain both VBLANK and EXPOSURE, the code writes VBLANK separately first, then writes the entire list; if only one is present, it does not perform the preliminary write. Neither write is checked for success here. The excerpt alone does not establish request completion conditions in the normal processing path, but cleanup of incomplete requests cancels and completes unreturned buffers before completing the request.

## What should be checked in other IPAs?

IPU3 buffer handling and RkISP1 IPA loading must each be checked within their respective implementations.

```mermaid
flowchart TB
  v1["IPU3 parameter buffer ID"]
  v2["Mapping check"]
  v3["Return for missing ID"]
  v4["Initialize use flags"]
  v5["Algorithm preparation"]
  v1 -->|"Checks"| v2
  v2 -->|"Returns if missing"| v3
  v2 -->|"Initializes if present"| v4
  v4 -->|"Prepares"| v5
```

When IPU3 receives an unmapped parameter or statistics buffer ID, the corresponding function returns without signaling completion. For a parameter buffer, it initializes the entire use structure, then lets algorithms set the flags they need. RkISP1 requests IPA version 1 and propagates creation or initialization failures. To verify actual sensor application, check device write results and the frame-start connection. To determine when buffers are returned, also check the caller's buffer lifetime contract.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
