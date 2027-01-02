# Fence waiting and ownership transfer

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A buffer handed back for the next preview frame may not reach the camera device immediately. An earlier operation may still be using it, so libcamera waits for a fence that signals the end of that operation before submitting the request.

[Configuration and Request Lifetimes](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [addBuffer rejection and acceptance paths](#d1-fig-dev-add-buffer)

## Buffer registration and conditional ownership transfer

A Request holds the buffers and controls for one capture. `Request::addBuffer()` associates a buffer with a stream, meaning one video output, and optionally accepts a fence. It returns `-EINVAL` if the stream is null and `-EEXIST` if the buffer still has a fence or the stream is already registered.

After the checks pass, the buffer is registered, but `setFence()` transfers ownership to the `FrameBuffer` only when a fence exists and its file descriptor is valid. A return value of 0 can therefore mean that processing will proceed without a fence. If registration is rejected, the caller retains ownership of the supplied fence.

`std::move()` permits a move but does not itself transfer ownership. A temporary fence created in the call and not moved is destroyed at the end of the expression. The Request stores only a buffer pointer, so the caller must keep the buffer alive until the completion callback.

### <a id="d1-fig-dev-add-buffer"></a>addBuffer rejection and acceptance paths

> `addBuffer` rejection and acceptance paths  
> Request · Check input  
> `addBuffer` call  
> No stream  
> Existing entry  
> Checks pass  
> Request · Return  
> `EINVAL`  
> Null stream  
> Request · Return  
> EEXIST  
> Remaining fence or  
> duplicate stream  
> Request · Register  
> buffer  
> All three checks pass  
> isValid `true`  
> No fence or invalid  
> `FrameBuffer` · Own fence,  
> return 0  
> `Valid` fence  
> Request · Return 0 without  
> move  
> Null or invalid fence  
> v1 · Request · Check input  
> v1 → v2 · No stream  
> v1 → v3 · Existing entry  
> v1 → v4 · Checks pass  
> v2 · Request · Return `EINVAL`  
> v3 · Request · Return EEXIST  
> v4 · Request · Register buffer  
> v4 → v5 · isValid `true`  
> v4 → v6 · No fence or invalid  
> v5 · `FrameBuffer` · Own fence, return 0  
> v6 · Request · Return 0 without move

[Recovering fences after a partial signal](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html#vendor-partial-signal)

## Fence monitoring and the request timer

When the application queues the request, `PipelineHandler::queueRequest()`, which handles device-specific processing, adds it to `waitingRequests_` and calls prepare(300ms). For each unfinished buffer with a fence, `prepare()` creates an EventNotifier to report a read event on its file descriptor.

If there are no fences to monitor, preparation is reported complete immediately. Otherwise, one timer is started for the request and the call returns without blocking the calling thread. Signals from only some fences do not restart the timer, and the 300ms limit applies to fence waits rather than device processing.

If `prepare()` is called with 0ms, it waits for signals or cancellation without a timer. When notified that preparation is complete, `doQueueRequests()` processes requests in queue order and stops if the first request is not ready. A wait on an earlier request can therefore delay submission of later requests.

### Monitoring branches in prepare

> Monitoring branches in prepare  
> `PipelineHandler` · prepare call  
> Pass 300ms  
> No fence  
> Fence present  
> Request · Emit prepared  
> immediately  
> No watcher  
> Request · Wait for signals and  
> Timer  
> Watcher exists  
> v1 · `PipelineHandler` · prepare call  
> v1 → v2 · No fence  
> v1 → v3 · Fence present  
> v2 · Request · Emit prepared immediately  
> v3 · Request · Wait for signals and Timer

## Signal arrival, expiry and cancellation

When a fence signals, `notifierActivated()` takes it from the buffer with `releaseFence()`, closes it and removes its notifier. Once the last notifier is gone, it removes the timer and reports preparation complete. A fence signal alone does not complete the buffer, which is handled separately by `completeBuffer()`. After the prepared Request has been processed by the device, the application receives the result through the Request completion callback.

When time expires, `timeout()` removes the notifiers, calls `cancel()` and reports preparation complete. Every buffer still in pending\_ is cancelled and emits `bufferCompleted`, including buffers whose fences have already signalled and buffers without fences.

The request's final status is not set at that point. When its turn in the queue arrives, `doQueueRequest()` skips device submission and calls `completeRequest()`, after which `Private::complete()` sets `RequestCancelled`. A fence that has not signalled can also remain on a buffer when `stop()` cancels a waiting request.

### Completion paths for signal and expiry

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
> `PipelineHandler` · Finalize `RequestCancelled`  
> Cancelled request's queue turn  
> v1 · Request · Watch fence  
> v1 → v2 · Last signal  
> v1 → v3 · Timeout  
> v2 · Request · Close fences, prepared  
> v3 · Request · Cancel buffers, prepared  
> v3 → v4 · Skip device submission  
> v4 · `PipelineHandler` · Finalize `RequestCancelled`

## Recovering remaining fences and reusing buffers

After the request completes, `FrameBuffer::releaseFence()` transfers ownership of any remaining fence to the caller and returns null on a subsequent call. Recovery does not guarantee that the earlier use of the buffer has ended. Do not recover the fence while it is being monitored, as its file descriptor could be closed.

The default `reuse()` clears the buffer list, allowing the caller to recover any remaining fence and register the buffer again with `addBuffer()`. If another wait is needed, the recovered fence can be passed into the new registration. `ReuseBuffers` keeps the buffers attached and monitors a remaining fence in the next `prepare()`, but it bypasses the `addBuffer()` checks, so use the default `reuse()` when using fences.

Start with the order in which `notifierActivated()` closes the fence, then inspect the fence attachment condition in FenceTest. The supplied test does not reach the fence attachment branch in its signal scenario, so a passing result alone does not verify the signal handling path.

### Fence checks by reuse mode

> Fence checks by reuse mode  
> Application · Select reuse  
> Buffer with leftover fence  
> Buffer list cleared  
> Buffer list kept  
> Application · Retrieve, then  
> `addBuffer`  
> Default reuse  
> Request · Re-add buffers  
> without check  
> `ReuseBuffers`  
> Fence remains  
> Request · Rewatch leftover fence  
> Next prepare without retrieval  
> v1 · Application · Select reuse  
> v1 → v2 · Buffer list cleared  
> v1 → v3 · Buffer list kept  
> v2 · Application · Retrieve, then `addBuffer`  
> v3 · Request · Re-add buffers without check  
> v3 → v4 · Fence remains  
> v4 · Request · Rewatch leftover fence

[Late completion notifications and buffer reuse](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html#reuse-fence)
