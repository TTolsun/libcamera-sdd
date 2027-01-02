# Output configuration, external buffer recovery, and capture restart

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A preview on screen does not guarantee that the requested raw output is also available or that memory used by the display is ready for capture. The libcamera library configures outputs and handles buffers for each device, while the product must define and check acceptable results and external memory recovery conditions.

[Configuration and Request Lifetimes](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [Test paths by candidate and check results](#d1-fig-vendor-raw-and-preview)

## Accepting preview and RAW outputs

Receiving preview alongside RAW, the unprocessed sensor data, requires both outputs. If libcamera returns `nullptr` because it cannot create a configuration candidate for the combination, stop using that combination. The direct-addition test shown in the diagram can proceed only after candidates for every required individual role have been obtained; skip it if any candidate is unavailable.

Compare the stream count, formats and sizes before and after `CameraConfiguration` `validate()` against the original request. Stop if the result is `Invalid` or a required output is missing. For `Adjusted`, check the changed values against product requirements and then confirm that `Camera::configure()` returns 0.

The current RkISP1 and imx8-isi configurations do not provide processed video and RAW simultaneously. If the combination is mandatory, inspect device path support and the relevant implementation in `PipelineHandlerRkISP1::configure()` or `PipelineHandlerISI::configure()`.

### <a id="d1-fig-vendor-raw-and-preview"></a>Test paths by candidate and check results

> Test paths by candidate and check results  
> Tester · A / Request role combinations in both orders  
> Camera is acquired  
> Candidate exists  
> Go to B  
> `nullptr`  
> Go to C  
> B / Compare candidate with original request, entry by entry  
> Candidate received  
> After comparison recorded  
> C / Directly add another entry to a single-role candidate  
> Role request results recorded  
> Each of the two orders  
> D / Call `validate()` on each configuration and compare  
> Entry added  
> Requirements met  
> Go to E  
> `Invalid` or requirements not met  
> Go to F  
> E / Call `configure()`  
> Result meets product requirements  
> Return value is not 0  
> F / Stop test for that configuration  
> `Invalid`, requirements not met, or `configure()` failed  
> v1 · Tester · Request role combinations in both orders  
> v1 → v2 · Candidate exists  
> v1 → v3 · `nullptr`  
> v2 · Tester · Compare candidate with original request, entry by entry  
> v2 → v3 · After comparison recorded  
> v3 · Tester · Directly add another entry to a single-role candidate  
> v3 → v4 · Each of the two orders  
> v4 · Tester · Call `validate()` on each configuration and compare  
> v4 → v5 · Requirements met  
> v4 → v6 · `Invalid` or requirements not met  
> v5 · Tester · Call `configure()`  
> v5 → v6 · Return value is not 0  
> v6 · Tester · Stop test for that configuration

[RkISP1 output path assignment](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-developers.html#dev-rkisp1-paths)

## <a id="d1-vendor-plane-layout"></a>External buffer plane layout

Before handing a display buffer to the camera, confirm that the previous use has ended or pass a signal that indicates when it ends. Agree with the supplier on who provides and deletes buffers. Specify in the supply contract who takes external buffers back and when. Recovering a Fence is separate from returning the memory. Before returning memory to the supplier, confirm that the camera and all other users are done with the buffer and that the contractual return conditions are met. If either is unclear, defer the return.

Compare each plane, a region of image memory, with the device format using its fd, starting offset and length. If the buffer has two planes and the device requires one, the first offset must be 0, the second must equal the first length, and both fd values must refer to the same memory.

If the device also requires two planes, the contiguity check is skipped, but offsets are not passed when the buffer is queued. Ask the supplier for the actual plane values, the device plane count and support for nonzero offsets.

### Memory positions of planes and a gap within one fd

> Memory positions of planes and a gap within one fd  
> UML / Activity  
> Plane 0 · offset 0  
> length 307200  
> \[Adjacent in memory\]  
> Gap · offset 307200  
> length 4096  
> \[Adjacent in memory\]  
> Plane 1 · offset 311296  
> length 153600  
> v1 · Plane 0 · offset 0  
> v1 → v2 · Adjacent in memory  
> v2 · Gap · offset 307200  
> v2 → v3 · Adjacent in memory  
> v3 · Plane 1 · offset 311296

[Plane positions and memory contiguity](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-developers.html#dev-offset-contiguity)

## Recovering fences after a partial signal

Pass the fence, which signals the end of the previous buffer use, to `Request::addBuffer()` in a named variable. The buffer takes responsibility only when the call returns 0 and the fence is valid. If the call is rejected, the caller retains the fence and must reuse or close it.

If only one of the two buffers signals within 300 ms after the Request begins waiting for its fences, the entire Request is cancelled. The 300 ms limit applies to fence waiting, not to delivery of the completion notification. The library closes the signalled fence, and the application calls `releaseFence()` on each buffer after Request completion to recover any unsignalled fence.

Clear the Request with the default `reuse()` or create a new Request before registering the buffer again. If the previous use is still active, pass the recovered valid fence with it. Before writing to the memory directly, confirm that the buffer has returned and its previous use has ended.

### Differing fence states of two buffers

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
> v1 · Library · Close fence A  
> v1 → v2 · 300 ms expired  
> v2 · Library · Cancel both buffers  
> v2 → v3 · Check buffer A  
> v2 → v4 · Check buffer B  
> v3 · Application · Reclaiming A returns null  
> v4 · Application · Reclaim fence B

[Who takes back external buffers?](#d1-vendor-plane-layout)

[Signal arrival, expiry and cancellation](https://ttolsun.github.io/libcamera-sdd/en/fence-ownership-developers.html#dev-signal-cancel)

## Capture success and concurrent capacity

A return value of 0 from `Camera::queueRequest()` means the capture Request was accepted. Count a usable image only after the completion notification shows both RequestComplete and FrameSuccess for the buffer being used.

Device registration can fail after acceptance, causing the Request to be cancelled. Do not use metadata other than the status of a `FrameCancelled` buffer, and do not treat a FrameError image as valid.

Measure concurrent capacity using the number of Requests registered with the device at the same time and their valid frame results, not the number accepted. The UVC default of four buffers and the common pipeline limit of 32 Requests are different resources and do not establish that a device accepts 32.

### Two Outcomes After Acceptance

> Two Outcomes After Acceptance  
> Request Acceptance  
> `Camera::queueRequest()` returns 0 if the request passes  
> the upper-level checks.  
> 1  
> Accept  
> Register · Successful  
> Device Registration  
> If the device accepts the  
> buffer, wait for buffer  
> completion.  
> Register · Failed Device  
> Registration  
> If registration fails, the  
> common pipeline cancels the  
> request.  
> 2  
> Result Check  
> Check the request status and frame status separately  
> in the completion notification.  
> 3  
> Complete  
> A request accepted at the upper level subsequently succeeds or fails at  
> device registration.  
> v1 · Accept · Request Acceptance · `Camera::queueRequest()` returns 0 if the request passes the upper-level checks.  
> v2 v1 → v2 · Register · Successful Device Registration · If the device accepts the buffer, wait for buffer completion. · v1\>v2  
> v3 v1 → v3 · Register · Failed Device Registration · If registration fails, the common pipeline cancels the request. · v1\>v3  
> v4 · v2 → v4 · v3 → v4 · Complete · Result Check · Check the request status and frame status separately in the completion notification. · v2\>v4 · v3\>v4

[Buffer completion and request notification order](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html#order)

## Restart after stopping or changing configuration

Before restarting preview, check the `stop()` result and device error logs, then confirm completion and recover any remaining fences for each accepted Request. If stopping or recovery is uncertain, hold off on reuse. Prepare the Requests again and submit them only after `start()` returns 0.

Store the capture run identifier with work placed on the product's queue at submission time. Immediately before resubmission, discard work whose identifier differs from the current run so that delayed work from an earlier capture cannot enter the new preview.

A failed configuration change does not mean the device returned to its previous configuration. Keep capture stopped and check the logs. If applying the configuration failed, read back the affected links and formats and correct the cause if the path differs from the intended one. If the camera was disconnected, do not retry with the old Camera; find the reconnected camera and obtain access with `acquire()`. Choose and revalidate a recovery configuration and check its required outputs. Once `configure()` returns 0, prepare new streams, buffers and Requests, then confirm that `start()` succeeds.

In the product recovery test after a failed switch, withhold Request submission if either `configure()` or `start()` fails. Check that each required output is produced and compare its actual size and pixel format with its own applied configuration. Treat recovery as unsuccessful if any required output is missing or its size or pixel format does not match, even if the Request completes.

### Two ways of handling work from a previous run

> Two ways of handling work from a previous run  
> Holding of follow-up work  
> The product, having received the completion  
> notification, places the request resubmission work in  
> its own queue.  
> 1  
> Stopping  
> Start of a new capture run  
> The camera returns to the running state.  
> 2  
> Restart  
> No check · Resubmission by  
> previous work  
> If the other acceptance  
> conditions are met, a previous  
> request can be mixed into the  
> new capture.  
> Checked · Discarding of  
> previous work  
> The product detects the run  
> mismatch and reclaims  
> resources without  
> resubmission.  
> 3  
> Assumes that the product defers resubmission after notification to  
> separate work. This does not mean that libcamera provides a run check.  
> v1 · Stopping · Holding of follow-up work · The product, having received the completion notification, places the request resubmission work in its own queue.  
> v2 v1 → v2 · Restart · Start of a new capture run · The camera returns to the running state. · v1\>v2  
> v3 v2 → v3 · No check · Resubmission by previous work · If the other acceptance conditions are met, a previous request can be mixed into the new capture. · v2\>v3  
> v4 v2 → v4 · Checked · Discarding of previous work · The product detects the run mismatch and reclaims resources without resubmission. · v2\>v4

[Streams retained after reconfiguration failure](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html#configure-failures)
