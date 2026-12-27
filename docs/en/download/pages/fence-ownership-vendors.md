# Fence ownership by outcome and conditions for reclaiming the fence after a timeout

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Imagine needing to return an image buffer to the camera while the display device is still reading it. A fence passes a readiness signal that indicates the earlier operation has finished, coordinating the two devices' use of the buffer.

<details open>
<summary>Terms in this document: Buffer, FrameBuffer, File descriptor, libcamera, and 4 more</summary>

- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **FrameBuffer**: A FrameBuffer is an Object that holds the Memory layout of the Planes for a Frame together with completion Metadata. Check the storage layout and capture result separately: they describe different things.
- **File Descriptor**: A File Descriptor is a number referring to a file or device opened by a program. When sharing a dmabuf or passing an already opened device, check what the File Descriptor refers to.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **std::move**: A cast that turns an object into one that can be moved from. It does not perform the move by itself.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.
- **EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- **EEXIST**: The error code used when an operation is rejected because of an item that already exists.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

Consider a request with two buffers, each carrying a valid fence. The results of reclaiming the fences after completion differ depending on whether both signals are handled or the wait expires after only one is handled. In the latter case, even though the request is cancelled, reclaiming the fence from the buffer whose signal was handled returns null. Checking only one buffer can therefore cause you to overlook responsibility for the fence remaining on the other buffer.

**What happens to the fences if time expires after only buffer A has signaled?**

[Configuration and Request Lifetimes · FrameBuffer](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [Differing fence states of two buffers](#d1-fig-vendor-partial-signal)

[Timing difference between signal handling and confirmation of request cancellation after expiry](https://ttolsun.github.io/libcamera-sdd/en/fence-ownership-developers.html#dev-signal-cancel)

## Fence meaning and responsibility by outcome

Responsibility for cleaning up the fence is determined by the registration result and the signal result.

### Ownership relations of buffers, fences, and fds

A buffer is memory that holds image data, and a fence is a signal that indicates an earlier use has finished. The file descriptor wrapped by a fence is a number that identifies an operating system resource. One party must be responsible for cleanup so the descriptor is neither left open nor closed twice.

### Requests and buffer registration

A request is a unit of work that holds the Buffers and control values to use for capture and is queued to the camera. libcamera, the library that handles cameras, processes this request.

Registration is the call with which the application attaches a buffer to a request. A fence can be passed along at this time, and the side that calls the registration function is called the caller.

The registration function reports the result through its return value. `0` means success, and a negative number means failure.

### Fence handling on successful registration and signal arrival

In the normal case, the registration returns `0`, and the library waits for the fence signal. When the signal arrives, the library closes the fence.

The wait has a time limit, and expiry after that limit passes is called a timeout. When processing of a request ends, the library calls a function that the application registered in advance, which is called the request completion callback.

Reclaiming means taking out the fence left on the Buffer, so that the caller takes over responsibility for it. `releaseFence()` does this. If the Buffer has no fence, it returns null, a value that points to nothing.

### Fence responsibility by registration and signal outcome

Each row in the table below is one outcome. The second column is who holds the fence at that point, and the third column is what the application has to do.

| Result | Holder of the fence | Application's responsibility |
| --- | --- | --- |
| Successful registration: return value `0`, valid fence | Buffer | The passed fence is not closed separately, and the Buffer is kept until the request completes. |
| Failed registration: negative return value | The caller, if it was kept in a named variable | Reuses or closes the fence. |
| Signal arrives | The library takes it from the buffer and closes it | It does not reclaim or close that fence. |
| Timeout | An unsignaled fence remains in the buffer | Reclaims it after request completion and decides how to handle it. |

When testing the situation in which all signals arrive, the expected result is that the request completes and `releaseFence()` returns null.

However, the fact that one Buffer returned null must not by itself lead to the judgment that all signals have arrived. Even when only some signals arrive and the request is cancelled, a Buffer that received its signal returns null.

### Fences left with the caller after failed registration or invalidity

std::move() is a C++ expression that permits a move, but it does not move anything by itself. If you pass a named fence variable, the caller still owns that fence after registration fails. Even if registration succeeds, an invalid fence is not moved, so check both the return value and the fence's validity.

Even if the return value is `0`, a fence that is null or invalid is not moved to the buffer.

## Ownership contract based on registration return values

This explains the condition under which a registration call transfers ownership of the fence, that is, the responsibility for cleaning up the fence.

The buffer takes ownership of the fence only when Request::addBuffer() succeeds and the fence is valid. If registration fails, the caller can reuse or clean up the retained fence.

### Contract conditions for fence passing and buffer pointers

It is recommended that the rules for integrating an application include the following conditions. Below, a stream means one output through which the camera delivers video, and a pointer means a value that points to an object.

- The caller keeps the fence in a named variable and then passes it on.
- The caller checks the return value and also checks whether the variable is empty.
- The buffer pointer must not be null. The implementation does not check whether the buffer is null.

### Rejection conditions for -EINVAL and -EEXIST

`-EINVAL` is the case where the stream pointer is null. The implementation checks only whether the stream is null.

`-EEXIST` is a value meaning that registration was rejected because of something that already exists. It is returned when a previous fence remains on the Buffer, or when the same stream already has a Buffer.

### Destruction of unmoved temporary fences

A temporary fence is one created directly at the call site, without being stored in a named variable. If a temporary fence is not moved, it is destroyed when that call statement ends, and if its fd was valid, the fd is closed with it.

The caller cannot obtain that fence again.

### Fence fate by result and passing form

Who is responsible for the fence depends on the return value and on how the fence was passed.

> Fence fate by result and passing form  
> Application · Request fence registration  
> Buffer and fence ready  
> Registration succeeds  
> Fails, held by name  
> Fails, passed as  
> temporary  
> Buffer · Own fence  
> Returns 0, fence  
> valid  
> Application · Keep  
> fence  
> Negative return,  
> named variable  
> Temporary object ·  
> Destroyed, fd  
> closed  
> Negative return,  
> temporary fence  
> Fence responsibility depends on the return value and how the fence is  
> passed.  
> v1 · Application · Request fence registration  
> v1 → v2 · Registration succeeds  
> v1 → v3 · Fails, held by name  
> v1 → v4 · Fails, passed as temporary  
> v2 · Buffer · Own fence  
> v3 · Application · Keep fence  
> v4 · Temporary object · Destroyed, fd closed

### Fence validity check limited to the fd number

Here, "valid" only means that the fd number is 0 or greater. This check does not verify whether the fd is actually open or whether it is of a type that can be used as a fence.

Therefore, the side that creates the fence must guarantee that it passes an fd that is open and usable as a fence.

## Scope of signal waiting and timeout

Explains the intervals where the `300ms` time limit applies and where it does not apply.

When a request is queued to the camera, the library waits for the Buffer's fence signal before submitting the request to the device. Submitting to the device means handing the request to the camera device so that it is used for capture.

A pipeline handler is the part of the library responsible for the processing that differs for each kind of device. The pipeline handler applies `300ms` to this wait.

In the normal case, all signals arrive within the time limit, and the request becomes eligible for submission to the device.

The table below shows how the timer behaves for each item in the left column. A queue is a list where requests wait for their turn to be processed.

| Item | Behavior |
| --- | --- |
| Start point | It is when the request enters the queue and starts preparing to wait. |
| Scope of application | There is one timer per request, not one per fence. |
| Some signals arrive | The timer is not restarted. |
| Request without a fence | Preparation finishes immediately, without a timer. |

### Device submission or cancellation by signal

A single timer for one request limits the wait for all fences.

> Device submission or cancellation by signal  
> Library · Start fence wait  
> Request with fences  
> All signals arrive  
> Some signals missing  
> Library · Eligible for device  
> submission  
> All signals within 300 ms  
> Library · Cancel request  
> 300 ms expired  
> One timer per request limits the wait for all fences.  
> v1 · Library · Start fence wait  
> v1 → v2 · All signals arrive  
> v1 → v3 · Some signals missing  
> v2 · Library · Eligible for device submission  
> v3 · Library · Cancel request

### Limits of the 300ms fence wait bound

`300ms` is the upper bound of the fence wait. It does not limit the device's capture time or the time until the request completion callback.

Completion callbacks follow the order in which requests were queued. A callback can therefore arrive later than the expiry time.

The library determines whether a fence has signaled by whether a notification has occurred that the fence's fd is readable. There is no processing that separately queries the error state of the fence.

The side that produces the signal must take responsibility for making the signal arrive within the time limit.

## Observed outcomes of partial signaling and expiry

This explains the state in which the request and Buffer end up when only some of the signals have arrived.

Take as an example a request in which a fence is attached to each of buffers A and B of two streams. In this case, the signal for A arrives within `300ms` and the signal for B does not arrive.

In this case, the whole request completes with `RequestCancelled`, which indicates a cancelled status. Even though A received its signal, it has not yet been submitted to the device, so it is cancelled as well. The same applies if the request has additional Buffers without a fence.

In the table below, the left column is the item to observe, and the other two columns are the results for each Buffer.

| Observed item | Buffer A | Buffer B |
| --- | --- | --- |
| Fence | Closed at signal time | Remains in the buffer |
| Buffer result | Cancellation | Cancellation |
| `releaseFence()` after completion | Null | Remaining fence |

### <a id="d1-fig-vendor-partial-signal"></a>Differing fence states of two buffers

The two Buffers are cancelled together, but their remaining fences differ.

Consider A and B belonging to the same request, each with a valid fence. If A's signal is processed as a notification and its fence is released, but the 300 ms readiness timer expires while B is still waiting, both buffers are cancelled together. After the request completes, reclaiming A returns null, while B's fence can be reclaimed. The diagram below also assumes these conditions.

> Differing fence states of two buffers  
> Library · Close fence A  
> Only A signaled  
> 300 ms expired  
> Library · Cancel both buffers  
> Expired without B signal  
> Check buffer A  
> Check buffer B  
> Application · Reclaiming A  
> returns null  
> After request completion  
> Application · Reclaim fence B  
> After request completion  
> Both buffers are cancelled together, but their remaining fences differ.  
> v1 · Library · Close fence A  
> v1 → v2 · 300 ms expired  
> v2 · Library · Cancel both buffers  
> v2 → v3 · Check buffer A  
> v2 → v4 · Check buffer B  
> v3 · Application · Reclaiming A returns null  
> v4 · Application · Reclaim fence B

### Fence signals versus buffer and request completion

A fence signal is not Buffer completion. The signal satisfies one of the readiness conditions for submission to the device.

The library sends a buffer completion notification when it finishes processing one buffer. When this notification arrives first, the request may still be in `RequestPending`, the state in which it is still being processed.

Therefore, the rule is that the fence is retrieved after the request completion callback.

### Unsignaled fences retained after camera stop cancellation

Even when waiting requests are cancelled because the camera is stopped, fences that have not signaled remain on the Buffer. Therefore, the reclaim procedure must not be placed only in timeout handling; it must also be placed in cancellation handling.

## <a id="d1-vendor-recovery"></a>Conditions for fence release and buffer re-registration

This explains the conditions for reusing a cancelled request's Buffer in the next capture.

The library does not close an unsignaled fence and leaves it in the buffer. The application decides how to handle the remaining fence.

### Order of fence release and re-registration

1. Checks the cancellation status in the request completion callback.
2. The buffer pointer is kept separately.
3. `releaseFence()` is called on each Buffer. If the result is not null, responsibility for that fence passes to the caller.
4. Checks whether the earlier work has finished, or decides whether to pass the same fence again to the next registration.
5. Add the Buffer to a request whose corresponding stream is empty, and check the return value. In the normal case, `0` is returned.

### Ownership transfer of the remaining fence

Reclaiming is a transfer of responsibility. Confirming that the memory is safe to use is a separate step.

> Ownership transfer of the remaining fence  
> UML / Activity  
> Application · Confirm cancel completion  
> Request completion callback  
> \[After completion\]  
> Application · Retrieve via releaseFence  
> Fence remains  
> \[Ownership acquired\]  
> Application · Decide handling  
> Review prior work state  
> \[Wait method settled\]  
> Application · Re-add to empty request  
> Decide buffer reuse  
> Retrieval transfers responsibility; verifying memory-use safety is a  
> separate step.  
> v1 · Application · Confirm cancel completion  
> v1 → v2 · After completion  
> v2 · Application · Retrieve via releaseFence  
> v2 → v3 · Ownership acquired  
> v3 · Application · Decide handling  
> v3 → v4 · Wait method settled  
> v4 · Application · Re-add to empty request

### Release, closing, and safety confirmation

The three operations are different from one another. The table below shows the scope of what each operation means.

| Behavior | Meaning |
| --- | --- |
| Reclaiming | Responsibility moves from the Buffer to the caller. The fd remains open. |
| Close | This cleans up the caller's fd. It is not an operation that sends a signal. |
| Safety check | Determines whether the earlier work has finished using the Buffer. |

Reclaiming or closing the fence does not make the memory safe to use. If the signal has not arrived, earlier work may still be using the Buffer.

### Re-registration conditions rejected with -EEXIST

If registration is rejected with -EEXIST, check whether a previous fence remains on the buffer. Even after reclaiming it, the same error is returned if the request already has a buffer registered for the same stream.

### Reuse conditions for requests with fences

`reuse()` is a function that resets a request so that it can be used again without creating a new one. A request that uses fences either uses the default `reuse()`, which empties the Buffers, or is newly created.

`ReuseBuffers` is an option value that lets a request be used again while keeping the previously added Buffer. This approach does not go through the fence check, so the contract is that it is not used.

## Observable results in integration tests

This explains the test situations and expected results that can be used to judge whether the fence integration is working correctly.

Integration tests check externally visible results instead of the library's internal state. In the table below, the left column is the situation to create, and the right column is the expected result.

| Situation | Result to check |
| --- | --- |
| Duplicate stream registration | `-EEXIST` is returned, and the fence remains in the caller's variable. |
| All signals arrive | The request completes, and `releaseFence()` returns null. |
| Expiry after some signals | The request is cancelled, and a fence is reclaimed only from the Buffer that had not been signaled. |
| Adding again without reclaiming | `-EEXIST` is returned. |
| Adding to an empty request after reclaiming | `0` is returned. |

This must be confirmed by actually running it with the fence type and device configuration in use.

### Coverage of the bundled test code

The scope of the fence test code provided with it is narrow. This code is written to check the cancelled status of an expired request and the reclaiming of the remaining fence.

Registration failure, partial signals, and re-registration are not checked. In the path that receives a signal, the code attaches no fence.

The presence of a check in the test code is different from that check having been run and passed on the target device.

## Adoption conditions and success criteria for post-timeout fence release

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Deciding who retrieves and handles an unsignaled fence can reduce missed and duplicate resource cleanup when a cancelled buffer is reused. |
| Applicability conditions | The application must keep the Buffer pointer, keep the Buffer alive until it receives the request completion callback, and only then reclaim the fence. |
| Where to start | The integration contract specifies that the cancellation status is checked in the request completion callback, then `releaseFence()` is called on each Buffer, and the caller takes charge of any non-null return value. |
| Success criteria | After reclaiming the fence and confirming that the earlier work has finished using the Buffer, observe whether `0` is returned when the Buffer is registered with a request whose corresponding stream is empty. |
| Next checks | If `-EEXIST` is still returned after reclaiming, check whether a Buffer remains on the same stream of the request and whether `ReuseBuffers` was used. |

[Start with the relevant section](#d1-vendor-recovery)
