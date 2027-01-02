# Joining ISP Statistics and Parameters with Request Completion

Review copy

English translation · human review pending. Review states below refer to the Korean source.

The image to be shown on screen has already arrived, but the application is still waiting for the Request representing that capture to complete. On RkISP1's normal non-RAW path, the Request does not complete just because its image buffers finish.

The parameter buffer for the Image Signal Processor, or ISP, must also return. The Image Processing Algorithm module, or IPA, must finish the metadata processing that follows from the statistics. Checking all three conditions for the same Request lets the application distinguish image buffer completion from completion of the whole capture. Which condition is satisfied last depends on the order in which the callbacks arrive.

[Configuration and Request Lifetimes](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [Processing path of one non-RAW Request](#d1-fig-developers-parameter-to-metadata)

## Pending Requests after image buffer completion

The first code to open is `PipelineHandlerRkISP1::tryCompleteRequest`. For non-RAW, all three conditions below must be met. If even one remains, the function returns as is and checks again at the next callback.

The arrival of the statistics buffer is not in itself a completion condition. The parameter buffer and the statistics buffer are internal buffers of the handler, not buffers carried by the Request, so the list of remaining buffers alone does not reveal their state. `paramDequeued` tracks return of the parameter buffer and `metadataProcessed` tracks metadata processing. RAW skips the parameter buffer wait. Normal RAW image completion still needs `metadataReady`, whereas cancellation sets `metadataProcessed` immediately.

| Completion condition | Where the condition is satisfied | Notes |
| --- | --- | --- |
| No buffers remaining in the Request | Image processing that calls completeBuffer | With a dewarper, dewarpBufferReady or cancellation handling |
| paramDequeued is `true` | paramBufferReady | Not checked for RAW |
| metadataProcessed is `true` | metadataReady | Set to `true` immediately on statistics cancellation and RAW image cancellation |

## Path from parameter computation to statistics metadata

Follow one non-RAW Request that does not use the dewarper. queueRequestDevice only creates an RkISP1FrameInfo and requests computeParams. It does not yet queue the image buffers to the device.

When paramsComputed returns, the parameter buffer, statistics buffer and image buffers are queued in turn. If queuing the parameter buffer fails, the function logs an error and returns, so the later buffers are not queued either, and this function has no call that cancels the Request. The return values from queuing the statistics buffer and the image buffers are not checked.

Normal returns are assumed, and the arrival order between device callbacks is not fixed.

### <a id="d1-fig-developers-parameter-to-metadata"></a>Processing path of one non-RAW Request

> Processing path of one non-RAW Request  
> Parameter computation requested  
> None of the three completion conditions is satisfied  
> yet.  
> 1  
> Submit  
> Buffers queued to the device  
> Receiving paramsComputed does not change any  
> completion condition.  
> 2  
> Computed  
> Statistics processing requested  
> statBufferReady requests processStats and waits for  
> metadataReady.  
> 3  
> Stats in  
> IPA metadata merged  
> metadataReady sets metadataProcessed to `true`.  
> 4  
> Result  
> Normal returns are assumed, and the arrival order between device  
> callbacks is not fixed.  
> v1 · Submit · Parameter computation requested · None of the three completion conditions is satisfied yet.  
> v2 v1 → v2 · Computed · Buffers queued to the device · Receiving paramsComputed does not change any completion condition. · v1\>v2  
> v3 v2 → v3 · Stats in · Statistics processing requested · statBufferReady requests processStats and waits for metadataReady. · v2\>v3  
> v4 v3 → v4 · Result · IPA metadata merged · metadataReady sets metadataProcessed to `true`. · v3\>v4

## Completion conditions and the RAW and dewarper branches

RAW uses neither the parameter buffer nor the statistics buffer. For a normal image, `imageBufferReady` requests processStats with bufferId 0, so metadataReady is still required after the image buffer has been completed. If the image is cancelled, metadataProcessed is set to `true` immediately.

With a dewarper, the ISP output is an internal buffer, and the application buffer is completed in dewarpBufferReady. If the input image was cancelled or queuing to the dewarper fails, cancelDewarpRequest completes the main stream buffer as cancelled, but the remaining conditions are still required.

| Path | Where the application buffer finishes | Results also awaited |
| --- | --- | --- |
| Non-RAW | `imageBufferReady` | Parameter return and metadata processing |
| RAW | `imageBufferReady` | Metadata processing |
| Non-RAW with dewarper | dewarpBufferReady or cancelDewarpRequest | Parameter return and metadata processing |

## Completion join across different arrival orders

If the image finishes first, its buffer is removed from the list of remaining buffers. If the parameter return or the metadata comes first, it is kept in the state of RkISP1FrameInfo. The metadata may therefore be last, or the image buffer or the parameter return may be last after the metadata has arrived first.

Once all three conditions are met, the frameInfo\_ entry is erased to reclaim the internal buffers, and then `completeRequest` is called. This order appears intended to let the next Request reuse the internal buffers, but that explanation is inferred from the code.

A late callback that cannot find its entry after release goes into the Fatal log path. However, internal buffers are reused, so not every late or duplicate callback can be assumed to be detected. The join also does not check whether the device sequences of the image and the statistics are the same.

One possible order for non-RAW without the dewarper is assumed.

### Join case where the parameter return is last

> Join case where the parameter return is last  
> Image buffer completes  
> No buffers remain, but both states are `false`.  
> 1  
> First  
> Statistics buffer arrives  
> It only requests processStats, and the states are  
> unchanged.  
> 2  
> Second  
> IPA metadata arrives  
> Only metadataProcessed becomes `true`, so the Request  
> still remains.  
> 3  
> Third  
> Parameter buffer returns  
> paramDequeued becomes `true` and all conditions are  
> satisfied.  
> 4  
> Fourth  
> One possible order for non-RAW without the dewarper is assumed.  
> v1 · First · Image buffer completes · No buffers remain, but both states are `false`.  
> v2 v1 → v2 · Second · Statistics buffer arrives · It only requests processStats, and the states are unchanged. · v1\>v2  
> v3 v2 → v3 · Third · IPA metadata arrives · Only metadataProcessed becomes `true`, so the Request still remains. · v2\>v3  
> v4 v3 → v4 · Fourth · Parameter buffer returns · paramDequeued becomes `true` and all conditions are satisfied. · v3\>v4

## Cancelled results and results that never arrive

A result that returns in a cancelled state can satisfy a condition, but a result that never arrives cannot. paramBufferReady does not check the status, so it sets paramDequeued to `true` for a cancelled return as well.

If the statistics buffer is `FrameCancelled`, metadataProcessed is set to `true` without going through the IPA. If all application image buffers are normal, the Request can become RequestComplete even without IPA metadata, so the completion status must not be read as a guarantee that the metadata is valid.

`stopDevice` has no code that directly cancels remaining Requests, and it checks with ASSERT that `queuedRequests_` is empty. A Request can remain if a result needed for a completion condition never arrives, for example after a failure to queue the parameter buffer, a missing paramsComputed or a missing metadataReady. In that state `stop()` is not a means of recovery, and in a build with assertions enabled it can end in an assertion failure. This is inferred from the code and has not been observed on real hardware. This chapter has not verified whether IPA results still in progress at stop time are delivered or discarded, or how stream shutdown returns the buffers. It therefore does not guarantee that stopping is safe at every point in time.

| Result received | Effect on conditions | Caution |
| --- | --- | --- |
| Cancelled image buffer | Completes the buffer and marks the Request as cancelled | The other non-RAW conditions remain |
| Cancelled parameter buffer | Sets paramDequeued to `true` | No status check |
| Cancelled statistics buffer | Sets metadataProcessed to `true` | No IPA call |
| Result that has not arrived | The corresponding condition remains | Do not assume automatic cancellation |

## Timeout scope and what is not guaranteed

The 300ms in `PipelineHandler::queueRequest` applies to the preparation stage before device submission, and a timer is created only when waiting on a Fence. The code examined has no timer that watches the image buffers, parameter buffer, statistics buffer or IPA results after submission.

If all three conditions are met but the app has no notification, check the head Request on the same camera. Ordered emission can hold later notifications behind it. At RkISP1’s four-Request device limit, further submissions also stop. Delay from a silent IPA is inferred from code and has not been reproduced on hardware. · [Why the head Request holds up notifications](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html#order)

A situation is assumed in which the IPA metadata for the head Request never arrives.

### Delay propagation from the head Request

> Delay propagation from the head Request  
> Head result missing  
> The head Request stays in the `Pending` state.  
> 1  
> Start  
> Later conditions met  
> Later Requests are processed as complete but wait to  
> be reported to the application.  
> 2  
> Later  
> Device submission stalls  
> When the remaining entries reach 4, no more waiting  
> Requests are submitted.  
> 3  
> Limit  
> A situation is assumed in which the IPA metadata for the head Request  
> never arrives.  
> v1 · Start · Head result missing · The head Request stays in the `Pending` state.  
> v2 v1 → v2 · Later · Later conditions met · Later Requests are processed as complete but wait to be reported to the application. · v1\>v2  
> v3 v2 → v3 · Limit · Device submission stalls · When the remaining entries reach 4, no more waiting Requests are submitted. · v2\>v3

## Code reading to narrow down a stuck Request

First check whether the Request in question is the head Request. Then find which of the tryCompleteRequest conditions remains, and trace back to the callback that satisfies it.

If not even the image has arrived, also check the log for a queuing failure in paramsComputed. It has not been verified whether there are regression tests for missing statistics or an unresponsive IPA.

| Remaining condition | Next place to check | What to distinguish |
| --- | --- | --- |
| Application buffer | `imageBufferReady`, dewarpBufferReady | Device return and dewarper return |
| paramDequeued | paramBufferReady | Whether the parameter buffer has returned |
| metadataProcessed | statBufferReady, processStats, metadataReady | Where the break is among statistics arrival, IPA request and result return |

[Result obligations of a vendor IPA and completion checks](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-vendors.html#vendor-ipa-results) · [Request submission and completion](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html) · [Request cancellation and reuse](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html) · [IPA module selection and isolation](https://ttolsun.github.io/libcamera-sdd/en/ipa-loading-isolation-developers.html) · [Control delays](https://ttolsun.github.io/libcamera-sdd/en/frame-control-history-developers.html)

[Auto Exposure Value Decisions](https://ttolsun.github.io/libcamera-sdd/en/auto-exposure-isp-features-developers.html)
