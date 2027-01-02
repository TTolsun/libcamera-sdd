# Exposure calculation and sensor control timing

Review copy

English translation · human review pending. Review states below refer to the Korean source.

When you increase exposure while watching a preview, the very next image may still look unchanged. Brightness is calculated and written to the sensor at different times, and the sensor itself needs time to apply the new values.

[RKISP1 Non-RAW Control Feedback](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-feedback) · [Creation and Use Points of Exposure Values](#d1-fig-developers-request-value-path)

## The current request and the next automatic value

In RkISP1, automatic exposure control, or AGC, uses image brightness statistics to calculate exposure time and analogue gain. Exposure time is how long the sensor gathers light, while analogue gain is the multiplier applied to the sensor signal.

RAW is the original image from the sensor. In a non-RAW capture with AGC enabled, queueRequestDevice accepts a request and then runs prepare. The prepare step reads activeState, which holds automatic state across requests, and sets values in frameContext, the record for this request.

When processStats later calculates the next automatic values from valid statistics, requests already prepared do not change. In the same call, the values sent as sensor controls are the values already set in this request's frameContext, not the newly calculated values. Missing statistics leave the previous automatic values in place, while a cancelled statistics buffer skips processStats entirely.

### <a id="d1-fig-developers-request-value-path"></a>Creation and Use Points of Exposure Values

> Creation and Use Points of Exposure Values  
> Control state recording  
> `queueRequest` applies the modes and manual values.  
> 1  
> Intake  
> Current value finalization  
> prepare fills the auto items with the auto values in  
> activeState.  
> 2  
> Prepare  
> Auto state update  
> processStats computes the next values and sends the  
> current values to metadata and sensor controls.  
> 3  
> Stats  
> Updated value use  
> A prepare that runs afterward reads the new auto  
> values.  
> 4  
> Later  
> The case where valid statistics arrive in a non-RAW configuration with  
> Agc active.  
> v1 · Intake · Control state recording · `queueRequest` applies the modes and manual values.  
> v2 v1 → v2 · Prepare · Current value finalization · prepare fills the auto items with the auto values in activeState. · v1\>v2  
> v3 v2 → v3 · Stats · Auto state update · processStats computes the next values and sends the current values to metadata and sensor controls. · v2\>v3  
> v4 v3 → v4 · Later · Updated value use · A prepare that runs afterward reads the new auto values. · v3\>v4

[Boundary between device control and image calculations](https://ttolsun.github.io/libcamera-sdd/en/ipa-loading-isolation-developers.html#call-boundary)

## Choosing automatic and manual control

Exposure time and gain have separate modes. Setting only ExposureTimeMode to Manual fixes exposure, but AGC continues to adjust gain while AnalogueGainMode is Auto, so image brightness can still change.

`Camera::patchControlList` translates AeEnable into advertised modes while preserving modes explicitly set in the same request. A manual value is accepted only when its corresponding mode is Manual, and a value sent in Auto is not saved for later.

When a request switches from Auto to Manual without a value, prepare copies the automatic value available at that point. If the switch occurs on the first request after a fresh configuration and no statistics have been processed, it copies the initial value. When switching from Manual back to Auto, it uses the stored automatic state instead of copying the last manual value, so the control contract to start from the last manual value may not hold. A RAW session advertises only Manual for both modes and does not perform automatic calculation.

### Value Copy in a Manual Transition without Values

> Value Copy in a Manual Transition without Values  
> Transition flag recording  
> `queueRequest` records in frameContext that this is a  
> transition without values.  
> 1  
> Intake  
> Auto value copy  
> prepare writes the current auto values to the manual  
> state and the current frame.  
> 2  
> Prepare  
> Manual value retention  
> Following Requests use the copied values until new  
> values are given.  
> 3  
> Next  
> A non-RAW Request that changes only the mode from the auto state  
> without supplying manual values.  
> v1 · Intake · Transition flag recording · `queueRequest` records in frameContext that this is a transition without values.  
> v2 v1 → v2 · Prepare · Auto value copy · prepare writes the current auto values to the manual state and the current frame. · v1\>v2  
> v3 v2 → v3 · Next · Manual value retention · Following Requests use the copied values until new values are given. · v2\>v3

## Frame start and sensor writes

In RkISP1, DelayedControls queues sensor controls sent by the image processing algorithm module, or IPA. Start with `PipelineHandlerRkISP1::createCamera`, which registers sensor-specific delays and connects the frame start signal to `DelayedControls::applyControls`.

For example, assume an imx219 exposure delay of two frames and a gain delay of one frame, and queue exposure 2000 and gain 200 after sequence 0 starts. The applyControls function writes exposure at sequence 1 and gain at sequence 2, so both are calculated to take effect at sequence 3.

This calculation assumes consecutive sequences and delays that match the actual sensor. It is not a device observation. Controls queued faster than frames can be applied later, and VBLANK is written separately before other values because it can affect the exposure range.

### Write and effect order of exposure 2000 and gain 200

> Write and effect order of exposure 2000 and gain 200  
> A queued  
> After start processing, 2000 and 200 wait at index 1.  
> 1  
> Seq 0  
> Exposure write  
> 2000 is written while gain 200 still waits.  
> 2  
> Seq 1  
> Gain write  
> 200 is written, along with exposure 3000 of B.  
> 3  
> Seq 2  
> A due to apply  
> Exposure 2000 and gain 200 line up on the same frame.  
> 4  
> Seq 3  
> A calculation from the code assuming imx219 delay values and consecutive  
> sequences, not an observation on a device.  
> v1 · Seq 0 · A queued · After start processing, 2000 and 200 wait at index 1.  
> v2 v1 → v2 · Seq 1 · Exposure write · 2000 is written while gain 200 still waits. · v1\>v2  
> v3 v2 → v3 · Seq 2 · Gain write · 200 is written, along with exposure 3000 of B. · v2\>v3  
> v4 v3 → v4 · Seq 3 · A due to apply · Exposure 2000 and gain 200 line up on the same frame. · v3\>v4

[Frame timing and control response](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-vendors.html#vendor-control-delay)

## Sequence numbers and history limits

The control number frame\_ connects request processing with IPA calls, while `Request::sequence` records the order in which requests enter the camera queue. A device sequence comes with frame events and buffers, and a DelayedControls history index identifies a stored entry, so these numbers are not interchangeable.

Next, inspect statBufferReady and `imageBufferReady`. In the non-RAW path, history is looked up using the device sequence of an uncancelled statistics buffer; in the RAW path, it is looked up using the device sequence of an uncancelled image buffer. If the relevant buffer is cancelled, both the lookup and the processStats call are skipped. The get function does not read the sensor again, and the returned values are inputs to processStats rather than the source of exposure and gain metadata.

If a sequence is skipped, a pending write can be missed and history can differ from the last values requested from the sensor. Pushing the same control again makes it eligible for writing, but history and sensor values can also differ if setControls fails. History is a 16-entry ring buffer, so values are not guaranteed for sequences that are too old or have not yet been filled. Neither history nor metadata alone confirms the frame where the sensor actually applied it.

### History and sensor requests diverging after skipped sequences

> History and sensor requests diverging after skipped  
> sequences  
> A and B queued  
> After start processing, the two values wait back to  
> back.  
> 1  
> Seq 0  
> A exposure write  
> Only exposure 2000 is written, and B is copied into an  
> empty entry.  
> 2  
> Seq 3  
> Nothing to write  
> The values of B and the gain of A are not requested  
> from the sensor.  
> 3  
> Seq 4  
> History read  
> get returns 3000 and 300 of B.  
> 4  
> Seq 5  
> Traced through the code for the case where the event after sequence 0 is  
> 3.  
> v1 · Seq 0 · A and B queued · After start processing, the two values wait back to back.  
> v2 v1 → v2 · Seq 3 · A exposure write · Only exposure 2000 is written, and B is copied into an empty entry. · v1\>v2  
> v3 v2 → v3 · Seq 4 · Nothing to write · The values of B and the gain of A are not requested from the sensor. · v2\>v3  
> v4 v3 → v4 · Seq 5 · History read · get returns 3000 and 300 of B. · v3\>v4

[RkISP1 completion after the image](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html#why-request-remains)
