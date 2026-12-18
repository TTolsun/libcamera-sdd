# Can a request pass validation after configuration fails?

Review copy

## What does the state after failure prove?

If a new stream entry and the previous configuration both remain after configuration fails, a subsequent request may pass the existence check.

```mermaid
flowchart TB
  v1["Configuration attempt"]
  v2["Existing streams cleared"]
  v3["Resulting state"]
  v4["New entry and previous <br/>configuration"]
  v5["Empty list"]
  v6["Existence check passed"]
  v7["Request rejected"]
  v1 -->|"Clears streams while <br/>stopping"| v2
  v2 -->|"May leave different states"| v3
  v3 -->|"Assume both remain"| v4
  v3 -->|"May leave the list empty"| v5
  v4 -->|"Passes if both exist"| v6
  v5 -->|"Rejects at the existence <br/>check"| v7
```

A configuration failure might seem certain to cause request rejection, but this check only looks for a stream list and a configuration. A configuration attempt first clears the existing stream list, and the stop handling shown does not clear the previous configuration. However, the provided code does not establish an actual path that leaves both a new entry and the previous configuration after failure, so passing the check is a conditional inference.

## What does Android check first?

Android checks the request, the output buffer array, the stream list and configuration, and then each buffer. If validation fails, processCaptureRequest returns -EINVAL.

```mermaid
flowchart TB
  v1["Request check"]
  v2["Output buffer check"]
  v3["List and configuration check"]
  v4["Handle and count check"]
  v5["Stream membership check"]
  v6["Descriptor creation"]
  v7["Return -EINVAL"]
  v1 -->|"Checks output buffers if <br/>the request is not null"| v2
  v1 -->|"Returns if the request is <br/>null"| v7
  v2 -->|"Checks the list and <br/>configuration if the count <br/>is greater than 0 and the <br/>array exists"| v3
  v2 -->|"Returns if the count is 0 <br/>or the array is missing"| v7
  v3 -->|"Checks handles and counts <br/>if the list and <br/>configuration exist"| v4
  v3 -->|"Returns if the list is <br/>empty or the configuration <br/>is missing"| v7
  v4 -->|"Checks stream membership if <br/>the handle and counts are <br/>valid"| v5
  v4 -->|"Returns if the handle or <br/>counts are invalid"| v7
  v5 -->|"Creates the descriptor if <br/>all buffers belong to <br/>listed streams"| v6
  v5 -->|"Returns if a stream is <br/>missing or does not belong"| v7
```

Each buffer must have a buffer pointer and a handle, and the file descriptor count may range from 0 to 1024. The integer count is also checked, but its exact bounds cannot be determined from the excerpt. Even if the stream pointer is not null, priv must match the address of an element in the current list. After validation, cloning request settings into the descriptor is separate from camera configuration; the excerpt does not establish whether previous settings are retained incrementally.

## Does passing validation always lead to capture?

No. Depending on control processing and device state, the code returns an error, completes the request with an error, or attempts to start.

```mermaid
flowchart TB
  v1["Control processing"]
  v2["Return control error"]
  v3["State check"]
  v4["Complete with error during <br/>flush"]
  v5["Return success"]
  v6["Attempt start while stopped"]
  v7["Other states"]
  v1 -->|"Returns on failure"| v2
  v1 -->|"Checks state on success"| v3
  v3 -->|"Handles the request during <br/>flush"| v4
  v4 -->|"Returns after completion"| v5
  v3 -->|"Attempts to start if stopped"| v6
  v3 -->|"Branches for other states"| v7
```

During a flush, the code marks the request and all buffers as errors, completes them, and returns 0 to the caller. When stopped, it clears the previous settings history and attempts to start, but the excerpt does not show the subsequent return or queueing. Meanwhile, flush returns immediately if the camera is not running; if it is running, flush changes the state to stopped without checking the camera stop result.

## Does another V4L2 file become the owner immediately?

Opening a subsequent file and becoming the proxy owner are separate steps; ownership and the result of applying a format must also be checked separately.

```mermaid
flowchart TB
  v1["Open subsequent file"]
  v2["File registration"]
  v3["Initially no owner"]
  v4["Ownership acquisition rules"]
  v5["Restrictions on other files"]
  v6["QUERYBUF exception"]
  v7["Format validation"]
  v8["Format application"]
  v9["Application error"]
  v1 -->|"Increments the reference <br/>count and registers the file"| v2
  v2 -->|"Does not assign an owner <br/>through registration alone"| v3
  v3 -->|"Comment describes <br/>acquisition conditions"| v4
  v4 -->|"Comment restricts non-owner <br/>files"| v5
  v5 -->|"Comment makes queries an <br/>exception"| v6
  v4 -->|"Distinguishes ownership <br/>from validation"| v7
  v7 -->|"Distinguishes validation <br/>from application"| v8
  v8 -->|"Returns an error on failure"| v9
```

According to the comment, there is initially no owner; the first file to call REQBUFS with a positive count or S_FMT becomes the owner. Other files are restricted from buffer operations other than QUERYBUF, as well as from setting the format and starting or stopping the stream. The excerpt does not establish the actual acquisition, per-operation checks, retry, or recovery paths after failure. Separate format validation does not apply the configuration. Camera format application rejects an Invalid configuration with -EINVAL and attempts to apply an Adjusted configuration, passing through the negative error unchanged if camera\_-\>configure fails.

## How do ownership and actual stream state differ?

Check a file's operation permissions separately from the camera's start and queue state.

```mermaid
flowchart TB
  v1["Add buffer"]
  v2["Running state check"]
  v3["Pending request"]
  v4["Immediate queueing"]
  v5["Start state check"]
  v6["Camera start"]
  v7["Queue pending requests"]
  v8["Return error"]
  v9["Completion callback"]
  v10["Return on canceled request"]
  v11["Save completion and reuse"]
  v12["Return 0 without requeueing"]
  v1 -->|"Checks state on success"| v2
  v1 -->|"Returns ENOMEM on failure"| v8
  v2 -->|"Stores the request if not <br/>running"| v3
  v2 -->|"Attempts to queue if running"| v4
  v3 -->|"Checks state when start is <br/>called"| v5
  v5 -->|"Attempts to start if not <br/>running"| v6
  v5 -->|"Returns without requeueing <br/>pending requests if already <br/>running"| v12
  v6 -->|"Attempts to queue after a <br/>successful start"| v7
  v6 -->|"Returns on failure"| v8
  v7 -->|"Returns if queueing fails"| v8
  v4 -->|"Returns if queueing fails"| v8
  v4 -->|"Receives a callback on <br/>completion"| v9
  v7 -->|"Receives a callback on <br/>completion"| v9
  v9 -->|"Returns if canceled"| v10
  v9 -->|"Processes the request if <br/>not canceled"| v11
```

If queueing a pending request fails after a successful start, the running state is already set and the code does not reach the point where it clears the pending list. Calling start again returns 0 because the camera is already running, but does not requeue the requests left pending. EACCES from start, queue, or stop is converted to EBUSY, and a failed stop also leaves the running state set. A canceled completion callback does not save metadata or reuse the request as a normal completion does.

## What error does the caller see, and what should it check?

The proxy ioctl converts an internal negative error into errno and a return value of -1, so distinguish these from the internal return value.

```mermaid
flowchart TB
  v1["Convert ioctl request number"]
  v2["Write argument check"]
  v3["Support check"]
  v4["Read argument check"]
  v5["Handler execution"]
  v6["Negative error"]
  v7["Set errno and return -1"]
  v8["Nonnegative result"]
  v1 -->|"Checks after narrowing"| v2
  v2 -->|"Checks support if <br/>validation passes"| v3
  v3 -->|"Checks the read argument if <br/>supported"| v4
  v4 -->|"Runs the handler if <br/>validation passes"| v5
  v2 -->|"Sets errno to EFAULT and <br/>returns -1 if the write <br/>argument is missing"| v7
  v3 -->|"Sets errno to ENOTTY and <br/>returns -1 if unsupported"| v7
  v4 -->|"Sets errno to EFAULT and <br/>returns -1 if the read <br/>argument is missing"| v7
  v5 -->|"May return a negative value"| v6
  v6 -->|"Converts to a positive error"| v7
  v5 -->|"Passes through nonnegative <br/>results"| v8
```

For example, if EACCES is converted internally to EBUSY, the proxy sets errno to EBUSY and returns -1. The state machine test checks return values by state using a vimc sensor and a VideoRecording configuration, but the provided material contains no execution results and does not test Android reconfiguration failure or V4L2 ownership across multiple files. Next, inspect the format setting and ownership checks in the path you use and compare the actual return values.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
