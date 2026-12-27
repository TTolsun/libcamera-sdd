# Fence waiting and reclamation

Review copy

English translation · human review pending. Review states below refer to the Korean source.

When you try to add a completed Buffer again, addBuffer() may reject it because a previous Fence remains. A Fence is a signal that an earlier operation has finished, so you need to know who owns it now in order to clean it up safely.

<details open>
<summary>Terms in this document: Fence, Request, FrameBuffer, EEXIST, and 7 more</summary>

- **Fence**: An object that wraps, as an fd, the ready signal announcing that earlier work has finished.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.
- **FrameBuffer**: A FrameBuffer is an Object that holds the Memory layout of the Planes for a Frame together with completion Metadata. Check the storage layout and capture result separately: they describe different things.
- **EEXIST**: The error code used when an operation is rejected because of an item that already exists.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **fd**: An fd is a number a program uses to refer to an open file or device.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **File Descriptor**: A File Descriptor is a number referring to a file or device opened by a program. When sharing a dmabuf or passing an already opened device, check what the File Descriptor refers to.
- **UniqueFD**: An object that solely owns one fd and closes it when destroyed.
- **std::unique_ptr**: A C++ smart pointer that solely owns one object.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

Request::addBuffer() moves ownership of the Fence to the FrameBuffer when its checks pass and the Fence is valid. If it rejects the call with -EEXIST, the newly passed Fence remains with the caller. PipelineHandler::queueRequest() puts the Request in a queue and calls prepare() to watch the Fence. When the signal arrives, the Library closes the Fence and submits prepared Requests to the device in order. A Request whose wait has expired is cancelled without being sent to the device. A Fence left in a Buffer after expiry or cancellation must be reclaimed with releaseFence(), and you must confirm that the earlier use of the Buffer has finished.

[Configuration and Request Lifetimes · Request](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [Completion paths for signal and expiry](#d1-fig-dev-signal-cancel)

[External Buffers and Fences](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-vendors.html)

## Objects around a fence and the normal flow

In libcamera, FrameBuffer represents an image buffer, and Request represents a capture request containing buffers and control values for each stream. A stream is one image output, and an application can optionally attach a Fence when registering a buffer. The pipeline handler, which handles device-specific operations, submits a request to the device when fence preparation succeeds. If the wait expires and the request is cancelled, it completes the request without submitting it to the device.

The order of normal operation is as follows.

1. The application creates a fence from the fd.
2. When a Buffer is registered with a request, the fence moves into the Buffer.
3. The application places the request in the camera's queue.
4. When the fence is signaled, the library closes the fence.
5. When all fences are signaled, the request is submitted to the device according to queue order.
6. When processing finishes, the application receives the request completion callback (a function registered in advance that is called when a state changes).

## Buffer registration checks and conditional move

`addBuffer()` of a `Request` object is a function that takes a stream, a Buffer, and an optional fence, and registers the Buffer in the request. It returns `0` on success, and returns a negative error value when it rejects the call.

### Order of checks and registration

1. If the stream pointer `stream` is null (a value that points to no object), it returns the error `-EINVAL`, which means that a value is invalid.
2. If a fence remains on the Buffer, it returns the error `-EEXIST`, which means rejection because an entry already exists.
3. If the same stream already exists in `bufferMap_`, where a request holds the buffer for each stream, it returns `-EEXIST`.
4. It sets the request on the Buffer and inserts the Buffer into `pending_`, the collection of buffers that have not completed.
5. If the fence is not null and has a valid fd, the fence is moved with the Buffer's `setFence()` function. After that, `0` is returned.

The reason for checking for a remaining fence is to avoid waiting on a stale fence, as the code comment states. In the case of rejection, `bufferMap_`, `pending_`, and the fence are not changed.

```
if stream is null, reject with EINVAL
if a fence remains on the Buffer, reject with EEXIST
if the same stream is already registered, reject with EEXIST
register the Buffer in the request
if the fence is valid, move it into the Buffer
return 0
```

### Conditions for ownership transfer

`std::unique_ptr` is a C++ smart pointer that solely owns one object. The type of the fence argument of `addBuffer()` is `std::unique_ptr<Fence> &&`. The `std::move()` used when passing a value here is only a cast that permits a move, and does not move anything by itself.

The actual move happens only when execution reaches `setFence(std::move(fence))` inside the function. Therefore, if the caller receives `-EEXIST`, the caller's `fence` variable is not emptied and continues to own the fence.

### addBuffer rejection and acceptance paths

Successfully adding a Buffer and moving the fence are separate conditions.

> addBuffer rejection and acceptance paths  
> Request · Check input  
> addBuffer call  
> No stream  
> Existing entry  
> Checks pass  
> Request · Return  
> EINVAL  
> Null stream  
> Request · Return  
> EEXIST  
> Remaining fence or  
> duplicate stream  
> Request · Register  
> buffer  
> All three checks pass  
> isValid true  
> No fence or invalid  
> FrameBuffer · Own fence,  
> return 0  
> Valid fence  
> Request · Return 0 without  
> move  
> Null or invalid fence  
> Successful buffer registration and fence transfer are separate conditions.  
> v1 · Request · Check input  
> v1 → v2 · No stream  
> v1 → v3 · Existing entry  
> v1 → v4 · Checks pass  
> v2 · Request · Return EINVAL  
> v3 · Request · Return EEXIST  
> v4 · Request · Register buffer  
> v4 → v5 · isValid true  
> v4 → v6 · No fence or invalid  
> v5 · FrameBuffer · Own fence, return 0  
> v6 · Request · Return 0 without move

### Cases without a move and input limitations

If a temporary object created with `std::make_unique<Fence>()` in the call argument position is not moved, it is destroyed when the full expression ends, and a valid fd is closed.

`0` can be returned even when a null or invalid fence is passed. In that case, the Buffer is processed without fence watching.

The comment describes `-EINVAL` as the case where the Buffer does not reference a valid stream, but the implementation filters out only the case where `stream` is null. There is no null check for the Buffer pointer `buffer`.

A request stores only the pointer to a Buffer. Therefore, the caller must keep the Buffer alive until the request completion callback.

If `setFence()` is moved ahead of the checks, the caller loses ownership even on a failed call. If the `isValid()` condition that checks the validity of the fence is changed, the owner after `0` is returned becomes different.

## Fence monitoring and the request timer

`PipelineHandler` is the base class of pipeline handlers. `queueRequest()` of this class puts the request into the waiting queue `waitingRequests_` and calls `prepare(300ms)`. `prepare()` is a function that sets up the fence wait so that the request becomes ready to be handed to the device.

### Notifier and timer creation

1. For each Buffer in `pending_` that has a fence, it creates an `EventNotifier`. This object is a notifier that reports when a read event occurs on the fd.
2. If there are no watchers, it sets the ready state `prepared_` and immediately emits the `prepared` signal, which announces that preparation is complete. The time value is not used in this case.
3. If there are watchers and the time value is not `0ms`, it starts a `Timer`, which gives notice when the set time has passed.

`prepare()` returns without blocking the calling Thread (a flow that runs tasks in order) to wait for a signal. The timer is created in `prepare()`, not in the constructor, in order to bind it to the pipeline handler Thread.

```
add request to waiting queue
create watcher for each buffer with fence
if no watcher, notify ready immediately
if watchers exist, start 300ms timer
return without waiting for signal
```

### Monitoring branches in prepare

The timer starts only when there is a watcher.

> Monitoring branches in prepare  
> PipelineHandler · prepare call  
> Pass 300ms  
> No fence  
> Fence present  
> Request · Emit prepared  
> immediately  
> No watcher  
> Request · Wait for signals and  
> Timer  
> Watcher exists  
> Timer starts only when a watcher exists.  
> v1 · PipelineHandler · prepare call  
> v1 → v2 · No fence  
> v1 → v3 · Fence present  
> v2 · Request · Emit prepared immediately  
> v3 · Request · Wait for signals and Timer

The `prepared` signal is connected to the `doQueueRequests()` function. This function processes requests in queue order, and stops if the request at the front is not ready.

### Scope of the timeout

There is one timer per request, and it does not restart even if only some fences are signaled. `300ms` applies only to the fence wait, not to device processing time.

If `0ms` is passed to `prepare()`, there is no timer. In this case, it waits until the fence is signaled or the request is cancelled.

When moving the place where the timer is created, the executing Thread must be reviewed as well. Changing the time value also changes the contract with the side that produces the fence signal.

## State changes on signal, expiry, and cancellation

A watched request emits the `prepared` signal when the last fence is signaled or the timer expires.

### Signaled fences

`notifierActivated()` is a function that handles the one corresponding Buffer when a notifier signals.

1. The Buffer's `releaseFence()` function takes out the fence. The return value is discarded, so the fence is destroyed and the fd is closed.
2. The corresponding watcher is removed.
3. If watchers remain, it returns while keeping the timer.
4. If it is the last signal, it removes the timer and emits `prepared`.

A fence signal does not reduce the number of Buffers in `pending_`. The `completeBuffer()` function handles Buffer completion separately.

### Expired timeouts

`timeout()` is a function that runs when the timer expires. It deletes the notifiers, goes through `cancel()`, which cancels the request, and emits `prepared`.

`doCancelRequest()`, which `cancel()` calls, cancels every Buffer in `pending_` and emits the `bufferCompleted` signal for each Buffer. This includes Buffers whose fence has already signaled and Buffers without a fence.

### Timing of final request status

`cancel()` immediately performs the Buffer cancellation described earlier and emits the `bufferCompleted` signal. It then leaves the cancellation mark `cancelled_` on the request and clears `pending_`, the notifiers, and the timer. However, this function does not finalize the completion state of the request. The completion state is finalized in the following order.

1. `doQueueRequests()` takes requests out in queue order.
2. `doQueueRequest()`, which takes over a single request, calls `completeRequest()` without device submission if the request is marked as cancelled.
3. In this process, the `Private::complete()` function sets the request status to `RequestCancelled`, which means cancelled.

Therefore, expiry handling and finalization of the status can happen at different times.

### <a id="d1-fig-dev-signal-cancel"></a>Completion paths for signal and expiry

Expiry handling and finalization of the request status can happen at different times.

On expiry, the buffers are cancelled and prepared is emitted. Later, when the cancelled request reaches its turn in the queue, device submission is skipped and RequestCancelled is finalized. These can occur at different times.

> Completion paths for signal and expiry  
> Request · Watch fence  
> EventNotifier registration  
> Last signal  
> Timeout  
> Request · Close fences,  
> prepared  
> All signals arrived  
> Request · Cancel buffers,  
> prepared  
> Timer expiry  
> Skip device submission  
> PipelineHandler · Finalize RequestCancelled  
> Cancelled request's queue turn  
> Timeout handling and request status finalization can occur at different  
> times.  
> v1 · Request · Watch fence  
> v1 → v2 · Last signal  
> v1 → v3 · Timeout  
> v2 · Request · Close fences, prepared  
> v3 · Request · Cancel buffers, prepared  
> v3 → v4 · Skip device submission  
> v4 · PipelineHandler · Finalize RequestCancelled

### Remaining fences by cancellation cause

The `stop()` function, which stops capture, also does not call `releaseFence()` when it cancels pending requests. So a fence that was not signaled remains in the Buffer.

In contrast, a request canceled because submission to the device failed has already finished waiting on its fences. Do not judge from the canceled status alone whether a fence remains; check the return value of `releaseFence()`.

## Fence retrieval and request reuse

Reclaiming means that the application takes out the fence remaining in the Buffer. The `releaseFence()` of `FrameBuffer` transfers the fence's `std::unique_ptr` to the caller. Calling it again returns null.

### Ownership of return values and fds

`UniqueFD` is an object that solely owns one fd and closes it when destroyed. A fence keeps its fd in this object. Responsibility for closing the fd differs as follows, depending on which function is used.

| Code | Result |
| --- | --- |
| Return value of `releaseFence()` kept | The caller owns the fence. |
| Return value of `releaseFence()` discarded | The fence is destroyed and the fd is closed. |
| `Fence::release()` | It returns a `UniqueFD`, and the fd is closed when that object is destroyed. |
| `UniqueFD::release()` | The integer fd is handed over without being closed, so the caller must close it. |
| `fd().get()` | It is a borrowed number, so it must not be closed separately. |

Reclaiming does not signal the fence. Nor is there any guarantee that earlier work has finished using the Buffer. To wait again, the reclaimed fence can be passed to a new registration.

`releaseFence()` has no check that prevents taking back a fence from a Buffer that is still waiting. It must be called after the request has completed, so that an fd being watched is not closed.

### Reuse modes

The default reuse() call clears the buffer list when it resets a completed request, so buffers saved in advance must be registered again with addBuffer(). Any remaining fence must be reclaimed before registration. If ReuseBuffers is selected, the buffers are added again without the addBuffer() check, and the remaining fence is monitored by the next prepare(). However, the source explicitly says not to use ReuseBuffers when fences are used.

### Fence checks by reuse mode

ReuseBuffers does not go through the leftover-fence check in addBuffer.

> Fence checks by reuse mode  
> Application · Select reuse  
> Buffer with leftover fence  
> Buffer list cleared  
> Buffer list kept  
> Application · Retrieve, then  
> addBuffer  
> Default reuse  
> Request · Re-add buffers  
> without check  
> ReuseBuffers  
> Fence remains  
> Request · Rewatch leftover fence  
> Next prepare without retrieval  
> ReuseBuffers bypasses addBuffer's leftover fence check.  
> v1 · Application · Select reuse  
> v1 → v2 · Buffer list cleared  
> v1 → v3 · Buffer list kept  
> v2 · Application · Retrieve, then addBuffer  
> v3 · Request · Re-add buffers without check  
> v3 → v4 · Fence remains  
> v4 · Request · Rewatch leftover fence

### Restrictions on using ReuseBuffers

After `ReuseBuffers`, a Buffer for the same stream is already present. So even if `addBuffer()` is called after the fence is taken back, the caller receives `-EEXIST`. A code comment also advises against using this value when fences are used.

Adding fence release to `reuse()` changes when the fd is closed and who is responsible for closing it.

## Fence owner by outcome

The owner of the fence is determined by the results of registration and waiting.

| Result | Code location | Owner | Responsibility for closing and reclaiming |
| --- | --- | --- | --- |
| Addition succeeds | `setFence()` in `addBuffer()` | Buffer | Processing moves on to the library's wait handling. |
| Addition fails | Early return from `addBuffer()` | Object passed as an argument | The caller cleans up. A temporary object is destroyed automatically. |
| Signal | `notifierActivated()` | None | The library takes it out with `releaseFence()` and closes it. |
| Expiry | `timeout()` | Buffer | The application reclaims it. |

When a fence is created, ownership of the file descriptor moves from UniqueFD to Fence and does not return to the original UniqueFD even if registration fails. If registration succeeds and the fence is valid, the std::unique_ptr that owns the fence moves to the buffer; the Fence object itself is neither copied nor moved.

## <a id="d1-dev-fence-test"></a>Coverage of the fence test code

`FenceTest` is a test class that checks fence handling. It creates two `eventfd` instances as stand-ins for fences. An `eventfd` is a Linux fd that produces a read event when a value is written to it.

The expiry scenario is written to check the following items.

- `addBuffer()` returns `0`.
- The status of the expired request is `RequestCancelled`.
- `releaseFence()` returns a valid fence.
- The reclaimed fd number is the same as the original one.

### Branch not reached by the signal scenario

The signal scenario does not go through the intended path. The cause lies in the completion numbers used by the two scenarios. A completion number counts, starting from 1, the order in which a request completed.

The test stores the number of buffers in `nbuffers_`. `expiredRequestId_`, the completion number at which expiry is checked, has the same value as `nbuffers_`. `signalledRequestId_`, the completion number at which the signal is checked, is twice that value.

The code that attaches the fence is inside the `requestRequeue()` function, which queues a request again. This code attaches the fence when the completion number is `signalledRequestId_ - nbuffers_`. Evaluating this value gives `nbuffers_`, so it is equal to `expiredRequestId_`.

However, the test's request completion callback performs the expiry check and returns from the function immediately if the completion number is `expiredRequestId_`. `requestRequeue()` is not called for this number. Therefore, at the moment when the condition for attaching a fence holds, the code that checks that condition does not run.

As a result, the second fd, `eventFd2_`, is not moved into a fence, and the test's timer only writes a value to that fd. So even if this test passes after the signal handling is fixed, it is hard to consider the modified path verified.

When modifying signal handling, first strengthen the test so that it reaches the branch that attaches the fence, and strengthen the assertions (code that checks whether an expected condition holds) that check the completion count.

### Other test limitations

`requestRequeue()` does not check the return values of `addBuffer()` and `queueRequest()`.

The test's loop does not check the completion count, even when it ends because of the time limit. Therefore, a passing result alone does not show that the expiry check was performed.

It does not check addition failure, temporary objects, the case where only some fences are signaled, cancellation due to stopping, re-adding, or `ReuseBuffers`.

## Fence handling change impact and regression tests

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | The library closes a fence whose signal has arrived, and a fence that receives no signal before expiry remains on the Buffer. Therefore, close errors and missed reclamation can be checked separately for each path. |
| Code to open first | First check the order in which `notifierActivated()` closes the fence and deletes the notifier, and then look at the fence attachment condition in `FenceTest`. |
| Example change | Before changing signal handling, fix the condition so that the test reaches the fence attachment branch, and add assertions that check the return values of `addBuffer()` and `queueRequest()` and the completion count. |
| Scope of impact | Changing how the last signal is determined would change when the timer is released and when the `prepared` signal is emitted, which can also affect the processing of requests later in the queue. |
| Regression tests | We suggest adding a test that signals the fence of only one of two Buffers, and checking that the request becomes `RequestCancelled` and that, after completion, `releaseFence()` returns null for the signaled Buffer and the remaining fence for the other Buffer. |

[Start with the relevant section](#d1-dev-fence-test)
