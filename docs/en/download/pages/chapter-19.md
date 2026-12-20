# Per-request buffer ownership and post-completion delivery boundary

Current edition · Human review pending

## Separating registration rejection from completion handling

addBuffer returns a negative value without changing the request if any of its three checks fails, but the Android and GStreamer callers do not read the return value and proceed to the next step, so the outcome for a rejected buffer diverges at completion handling.

```mermaid
flowchart TB
  v1["addBuffer call"]
  v2["Rejected, returns negative"]
  v3["Caller ignores return value"]
  v4["Direct, succeeds without <br/>map lookup"]
  v5["Internal and Mapped, source <br/>not found gives Error"]
  v1 -->|"any of three checks fails"| v2
  v2 -->|"does not read return value"| v3
  v3 -->|"Direct stream"| v4
  v3 -->|"post-processing stream"| v5
```

Before changing the map and the pending list, addBuffer checks three things in order. If the stream is null, it returns -EINVAL. If the buffer still has a previous fence attached, it returns -EEXIST. If the same stream already holds a buffer, it returns -EEXIST again. The two -EEXIST cases cannot be told apart by the return value alone, so you must check the state before the call to find the cause.

Each caller handles duplicate registration differently. Mapped avoids duplicates up front using requestedStreams, but Direct and Internal have no duplicate check before registration, so if the same stream comes in twice, the second call is rejected as is. Since all three callers ignore the return value, the rejection is recorded nowhere and processing continues to the next step.

A rejected Direct buffer never enters the request map, yet the completion callback marks it Success without a map lookup and changes it to Error only when the whole request is not RequestComplete. So an unfilled buffer can go out as OK. If the customer consumes this result as a normal frame, a blank screen is shown as is.

Internal and Mapped buffers become Error if post-processing cannot find the source buffer. However, if a buffer was registered earlier on the same stream, that buffer may be found as the source and no Error occurs. Therefore, do not conclude that no rejection happened just because no Error appeared.

First, confirm that the three callers really do not read the return value. Then log the addBuffer return value and check whether negative values actually occur.

## Request descriptor lifetime and queuing order

Android creates a descriptor per request, binding the libcamera request and the Direct frame buffer together. If it fails before queuing, it returns without a result. A descriptor that has been queued is removed only after the result callback returns.

```mermaid
flowchart TB
  v1["After descriptor creation"]
  v2["Return, no result"]
  v3["Flushing descriptor"]
  v4["Enqueue and queueRequest"]
  v5["Send results from queue <br/>front"]
  v1 -->|"buffer creation fails"| v2
  v1 -->|"control conversion fails"| v2
  v1 -->|"camera start fails"| v2
  v1 -->|"state is Flushing"| v3
  v1 -->|"any other state"| v4
  v3 -->|"after earlier descriptor <br/>completes"| v5
  v4 -->|"after completion callback"| v5
```

The processing function ends with -EINVAL if validation fails. If validation passes, it creates the descriptor and fills a StreamBuffer for each stream. If creating the Direct frame buffer fails and frameBuffer is null, it returns -ENOMEM. If control conversion fails, it returns that value. If the camera start fails, it also returns that value.

All three failures occur before the descriptor is queued, so the local descriptor disappears along with the function, and no capture result is sent at all. If the Direct frame buffer cannot be created, the local variable acquireFence closes the fence. If control conversion or camera start fails, the fence that was successfully registered has already been handed over to the buffer. To tell these two cases apart, check who owned the fence just before the failure.

If the state is Flushing, the descriptor is queued, goes through abort and complete, returns 0, and is not sent to libcamera. This path does send results, but sendCaptureResults stops when the front descriptor is pending, so results are delayed if an earlier incomplete descriptor exists.

In any other state, the descriptor is queued, queueRequest is called, and 0 is returned without reading its return value. This call does not wait for capture completion, so a 0 return does not mean the capture succeeded.

Result sending takes descriptors from the front of the queue and calls the process_capture_result callback. After the callback returns, the local variable goes out of scope, releasing the descriptor and the Direct frame buffer together. If the front descriptor is pending, later descriptors are not sent even when they complete, so first check when the front descriptor completes.

## Direct fence return responsibility and failure paths

If the Direct buffer cannot be created, the request stops without sending any result. On the other hand, if the buffer is created but only its registration is rejected, the caller does not check the error, so a result may still arrive. First check the frame buffer creation result and the addBuffer return value separately.

```mermaid
flowchart TB
  v1["Move Direct acquire fence"]
  v2["Return without result <br/>callback"]
  v3["Registration succeeds, <br/>fence attached"]
  v4["Flushing result fence is -1"]
  v5["Signaled, libcamera closes <br/>it"]
  v6["Wait expires, fence remains"]
  v7["Callback restores to <br/>buffer.fence"]
  v8["Caller continues, result <br/>possible"]
  v1 -->|"buffer creation fails"| v2
  v1 -->|"registration rejected"| v8
  v1 -->|"registration succeeds"| v3
  v3 -->|"state is Flushing"| v4
  v3 -->|"fence signaled"| v5
  v3 -->|"wait expires"| v6
  v6 -->|"if cancel reaches callback"| v7
```

The Direct acquire fence is first moved from buffer.fence into a local variable and passed to addBuffer wrapped in a Fence wrapper. Therefore, who closes it and who returns it afterward depends on the path. If frame buffer creation fails and returns -ENOMEM, the local fence is closed by the UniqueFD destructor via reset. This path sends no result, so the release fence value does not exist at all.

A release fence of -1 does not prove that registration failed. The same value appears when there was never a fence to begin with, or when libcamera closed it after a normal signal. When the result is sent even though addBuffer was rejected, the fence is closed in the local wrapper and not restored to buffer.fence. In Flushing results, the fence was moved at registration, so buffer.fence is empty. Flushing results are delayed by queue order if an earlier incomplete descriptor exists.

If Flushing, it sends an abort result without queuing. The excerpt only shows the abortRequest call, so we can only say that no step returning the attached fence is visible. Whether the fence closes when the frame buffer is destroyed also could not be confirmed, because the FrameBuffer definition is not available.

If not Flushing, libcamera waits on all fences before queuing. A signaled fence is closed through releaseFence, so there is nothing to reclaim. An invalid acquire fence is not attached, so there is nothing to wait for. If no other buffer is waiting for a signal, the request is queued immediately.

When the wait expires, timeout clears the notification target and cancels the request without closing the fence, so unsignaled buffers keep their fences. Whether the cancellation reaches the Android completion callback is an inference, since the cancellation body is not available. If it does, the callback restores the fence received as releaseFence for each Direct buffer back into buffer.fence, and abortRequest changes all buffers to Error. So the remaining fences are not left unreturned. They are passed on as the release fence.

Result sending puts -1 in the acquire fence slot and buffer.fence in the release fence slot. Because the descriptor state is Error, partial_result is not set. How the framework uses this fence is outside the code, so first check in the source that contains the cancellation body whether the completion callback is reached.

## Error branches and completion conditions in Internal and Mapped post-processing

Internal and Mapped buffers enter post-processing only when the request completes normally. The fence and pool return results differ depending on whether the Error comes from a missing source, a fence wait failure, or a destination creation failure.

```mermaid
flowchart TB
  v1["Normal completion callback"]
  v2["No source, Error, fence kept"]
  v3["Wait on fence"]
  v4["Wait fails, Error, fence <br/>kept"]
  v5["Create destination buffer"]
  v6["Creation fails, Error, <br/>fence cleared"]
  v7["Worker queue, complete when <br/>empty"]
  v1 -->|"source buffer not found"| v2
  v1 -->|"source found"| v3
  v3 -->|"timeout or error bits"| v4
  v3 -->|"wait succeeds"| v5
  v5 -->|"destination invalid"| v6
  v5 -->|"queuing succeeds"| v7
```

For Internal and Mapped, libcamera does not wait on the fences, so the completion callback handles each item directly. If the request state is not RequestComplete, this whole step is skipped and ends with abort. In that case, the acquire fences of both streams stay in buffer.fence and go out as the release fence, and no call returning the Internal pool buffer is visible.

On normal completion, each item first looks up its source buffer in the request map. If it is not found, the item is marked Error and removed. This branch does not call process, so it does not wait on the fence, buffer.fence goes out unchanged as the release fence, and there is no pool return call.

If the source is found and the fence is valid, it waits up to 300ms per poll call. A timeout returns -ETIME, and POLLERR or POLLNVAL returns -EINVAL, in which case the fence stays in buffer.fence. Success is judged only by the absence of the two error bits, so POLLIN is not checked directly. Because the 300ms restarts on each EINTR or EAGAIN retry, the total wait can be longer.

If the wait succeeds, the fence is cleared with reset and then the destination buffer is created. If the destination is invalid, it returns -EINVAL with the fence already cleared, so the release fence is -1. The pool return is only visible on a process failure. The caller, upon receiving the error, marks the buffer as Error, removes the item, and returns the internal buffer to the pool.

Marking an Error sends an error notification and also changes the overall descriptor state to Error. The queuing loop runs under the mutex, and the completion slot runs only outside it. So if all items are removed by synchronous failure, the completion callback completes the request directly. Otherwise, the request completes when the worker's completion or Error notifications remove items until the queue becomes empty.

When flushed, the worker notifies Error for the items left in the queue, but the destructor path has no such notification, and this applies only when items remain. For items that hit Error, check the release fence value in logs at each of the three locations: missing source, wait failure, and destination creation failure.

## Initialization error conditions and opening the device

The -EINVAL that the initialize body produces directly occurs in two places: when the location property is missing and facing is -1, and when the rotation property is missing and rotation is -1. The final return value is determined by capabilities\_.initialize.

```mermaid
flowchart TB
  v1["No location property, <br/>config present"]
  v2["facing is -1, so -EINVAL"]
  v3["No rotation property, <br/>config present"]
  v4["rotation is -1, so -EINVAL"]
  v5["Location and rotation <br/>settled"]
  v6["capabilities#95; return value"]
  v1 -->|"facing is -1"| v2
  v1 -->|"facing is valid"| v3
  v3 -->|"rotation is -1"| v4
  v3 -->|"rotation is valid"| v5
  v5 -->|"final call"| v6
```

The first -EINVAL occurs when the libcamera location property is missing, configuration data is present, and its facing value is -1. The second occurs when the rotation property is missing, configuration data is present, and the rotation value is -1. Location and rotation are checked independently, so one can be valid while the other still fails.

If there is neither a property nor configuration, the location is set to External and the rotation to 0, and this is not an error. When the property exists, the rotation is converted to clockwise by taking 360 minus rotation, modulo 360. Only for external cameras, if the configured facing is not -1, the configured value takes precedence over the property, and if the two differ, only a warning is logged.

Finally, it returns the return value of capabilities\_.initialize as is. The conditions under which that function produces -EINVAL or other errors could not be confirmed because its body is not available.

The constructor connects the request completion signal to requestComplete, sets the location to front, the rotation to 0, and the manufacturer and model to defaults, and returns silently if the property file cannot be opened. If acquire fails, open logs it and returns that value as is without filling camera3Device\_. No check is visible that requires initialize to be called before open.

When adding a new camera, first check that the configuration file contains both facing and rotation.

## Cookie detachment and GstBuffer reference release

The GstBuffer reference is stored in the FrameBuffer's cookie by attach, and passes to the caller exactly once, at the moment detach clears the cookie to 0. If the wrapper is destroyed before detaching, only buffers registered in the request map with a remaining cookie are released.

```mermaid
flowchart TB
  v1["attach, record cookie"]
  v2["detach, clear cookie to 0"]
  v3["Caller passes to push"]
  v4["Wrapper destroyed, cookie <br/>remains"]
  v5["Destructor unrefs"]
  v6["Rejected buffer, release <br/>path not visible"]
  v1 -->|"detach is called"| v2
  v2 -->|"reference passes once"| v3
  v1 -->|"destroyed before detach"| v4
  v4 -->|"in map with cookie"| v5
  v1 -->|"addBuffer rejects"| v6
```

attach records the GstBuffer address in the cookie regardless of the addBuffer result. detach uses the pad's stream to find the request map entry. If none exists, it returns nullptr. If one exists, it reads the cookie, clears it to 0, and returns it, so the reference passes to the caller only once. The caller, processRequest, passes that buffer or its copy to gst_pad_push, and by convention push takes the reference. If copying fails, it unrefs directly.

If the wrapper is destroyed before detaching, the destructor walks the request map and unrefs only the buffers whose cookie remains. Such destruction happens in three cases: when a cancelled request arrives at the completion callback, when queuing is abandoned due to pool acquisition failure, and when processRequest returns -EPIPE. In the last case, buffers on the pads other than those already detached are released. On normal termination, all registered pads are detached, so there is nothing to release.

Even if some pad's addBuffer is rejected, queuing continues, so buffers on the other registered pads can still be detached normally. However, a rejected FrameBuffer is not in the request map, so even if its cookie remains, it is not visible to the destructor's walk, and no path releasing that reference is present in the provided scope.

If detach is called twice on the same stream, the second call returns nullptr. Since the pad definition is not available, it could not be confirmed whether two pads can share one stream. processRequest passes the detach result to the next call without a null check, so the behavior when nullptr arrives could not be confirmed either. The path back to the pool depends on the GStreamer pool contract.

To check whether the GstBuffer reference of a rejected pad leaks, reproduce a situation where rejection actually occurs.

## Cleanup on GStreamer request creation and pool acquisition failure

If pool acquisition fails for one pad, the request is not queued and ends with -ENOBUFS, and the wrapper's destruction releases only the registered buffers from the pads before it. This differs from addBuffer rejection, which does not block queuing.

```mermaid
flowchart TB
  v1["Acquire pool per pad"]
  v2["Acquire fails, ENOBUFS"]
  v3["Release only earlier pads#39; <br/>registered buffers"]
  v4["addBuffer rejected"]
  v5["Queuing continues, rejected <br/>pad cleanup not visible"]
  v6["Register in queuedRequests#95;"]
  v1 -->|"no buffer or preparation <br/>fails"| v2
  v2 -->|"wrapper destroyed"| v3
  v1 -->|"registration rejected"| v4
  v4 -->|"return value not read"| v5
  v5 -->|"after all pads pass"| v6
```

The GStreamer source has an always-present src pad and src\_%u pads created on request. The body of the request pad creation function is not provided, so its failure handling could not be confirmed. queueRequest returns -ENOMEM if it cannot create the request.

Each pad takes a buffer from the pool. If no buffer is obtained or preparation fails, the result is GST_FLOW_ERROR. If preparation fails, the taken buffer is returned to the queue and the same error is returned, without emitting the buffer-notify signal. The caller does not distinguish the two causes and returns -ENOBUFS. As the local wrapper disappears, only the buffers attached to earlier pads that are registered in the request map with a remaining cookie are released.

Controls are applied right before queuing, after all buffers are obtained, so they are not consumed in this failure. Because it returns before queuing, no completion result for that request is produced either. How the caller recovers from the returned error is not in the provided scope.

addBuffer rejection behaves differently. Because the return value is not read, queuing continues, and the other registered pads can be detached normally after completion. For the rejected pad, the cookie remains and no cleanup path is visible.

It could not be confirmed whether this rejection actually occurs. The fact that no fence argument is passed does not prove that rejection of residual fences on pool buffers is impossible. If all pads succeed, the request is queued to libcamera and the wrapper is put into queuedRequests\_ without reading the return value. To confirm whether addBuffer rejection actually happens, check the return value logs.

## Scope verified by the multi-stream test

The multi-stream test connects two pads and tries playback, judging only whether linking, starting, and event handling succeed. It does not verify buffer ownership or failure paths.

```mermaid
flowchart TB
  v1["Link two pads"]
  v2["TestFail"]
  v3["Start and handle events"]
  v4["TestPass"]
  v1 -->|"link is not OK"| v2
  v1 -->|"all links OK"| v3
  v3 -->|"start or handling fails"| v2
  v3 -->|"both TestPass"| v4
```

run connects the static src pad and the request pad src\_%u to the sink pads of two groups, each made of a queue and a fakesink. If any link is not OK, it returns TestFail. Even if all links are OK, if the start or event handling result is not TestPass, it is also TestFail. It passes only when both are TestPass.

There is no explicit check for whether the request pad is null. If it is null, gst_pad_link may fail to return OK and the test may fail, but this has not been confirmed by running it. The order in which the base class calls init and run, the skip conditions, the wait time, the ERROR and EOS judgments, and the meaning of constructor argument 2 are all in the base class, so they could not be confirmed.

The observed values of this test do not include the addBuffer return value, cookie cleanup, pool acquisition failure, or fence handling, and no test covering the Android path was provided. Therefore, passing this test does not guarantee that those paths are correct.

To verify directly, first check whether the addBuffer call site and the attachBuffer call site in processCaptureRequest ignore the return value. Then log the return values and check whether negative values appear.
