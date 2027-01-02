# Auto Exposure Value Decisions and Transitions

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Brightness can still change after you lock exposure time during automatic capture. In RkISP1, AGC uses image statistics to calculate whichever controls remain automatic. Exposure time is how long the sensor collects light. Analogue gain is the factor by which the sensor signal is amplified.

In RkISP1, the auto-exposure algorithm, AGC, keeps automatic values across requests in `activeState`, while `prepare` selects values for the current capture in the per-request `frameContext`. When `processStats` later calculates new automatic values from image statistics, values in already prepared requests do not change, and a subsequent `prepare` can use the new values. However, the per-request record alone does not establish which frame received those values at the sensor.

If you set only `ExposureTimeMode` to `Manual` and leave `AnalogueGainMode` on `Auto`, AGC keeps adjusting gain. Follow one Request to see when the app’s settings and the values calculated by AGC are used. Manual exposure time is converted to lines and constrained by the frame duration limits. Automatic updates require a non-RAW capture with AGC enabled and valid statistics. Missing AE or histogram data leaves the previous automatic value in place. Cancellation of the statistics buffer skips `processStats` entirely.

[Configuration and Request Lifetimes](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [Creation and Use Points of Exposure Values](#d1-fig-developers-request-value-path)

## Value Path of One Request

AGC takes as inputs the AE means and histogram, the sensor exposure and gain obtained from DelayedControls, and the controls of the Request. In non-RAW processing, queueRequestDevice calls `queueRequest` and then computeParams for one Request. The exposure and gain of the current frame are therefore decided in prepare before the statistics arrive.

The auto values newly computed by processStats are stored in activeState. The setControls in the same call sends the values already decided in the corresponding frameContext, not the new ones. If several Requests were queued in advance, the new calculation is not reflected in the Requests prepared earlier.

The case where valid statistics arrive in a non-RAW configuration with Agc active.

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

## Helper and Tuning Prerequisites

`CameraSensorHelper` converts the sensor gain code into an actual multiplier and, on output, converts the multiplier back into a code. The RkISP1 IPA returns `-ENODEV` at initialization if it cannot create the helper. Although libipa has an AgcMSV branch for a missing helper, this initialization never reaches it. If the helper exists and only the exposure margin value is missing, a warning is logged and 4 lines are used.

Initialization fails if the tuning file cannot be opened or parsed, if version is not 1, or if the algorithms entry is missing. If not a single metering mode can be read, matrix weights are used by default. The description in this chapter assumes a configuration with Agc active in tuning and does not cover the behavior of configurations where Agc is absent or disabled.

## Mode Selection and Manual Value Acceptance

`queueRequest` of AgcAlgorithm does not read AeEnable directly. Before that, `Camera::patchControlList` converts AeEnable into ExposureTimeMode and AnalogueGainMode. It fills in only modes that the camera advertises, and if the same Request has a directly specified mode, that mode is kept.

ExposureTime and AnalogueGain are stored only when the corresponding item is Manual. If a mode transition and a value are put in the same Request, that value is used immediately. A value sent in the Auto state is ignored and is not kept for later either. The manual exposure time is converted into a line count and then limited to fit the frame duration range.

## Decision Owners with One Side Manual

The exposure and gain modes are independent of each other. When processing statistics, AGC sets the upper and lower limits of a manual item to the same value and decides only the auto items within the sensor or frame duration range.

So even with the exposure time fixed, the gain can move as the scene changes. If the application must decide both values that determine brightness, set both modes to Manual together.

| Mode combination | Exposure time | Analogue gain |
| --- | --- | --- |
| Both Auto | AGC | AGC |
| Only exposure Manual | Application manual state | AGC |
| Only gain Manual | AGC | Application manual state |
| Both Manual | Application manual state | Application manual state |

## Initial Values and Transitions without Values

The initial values of the manual state are the sensor default for exposure and the sensor minimum multiplier for gain. Do not assume they equal the advertised AnalogueGain default. A configuration that does not allow auto starts in manual from these initial values.

When switching from Auto to Manual without giving a value, a transition flag is recorded, and prepare copies the auto values at that point into the manual values. If the switch happens in the first Request and no statistics have been processed yet, the copied values are also the initial values. There is no guarantee that they match the metadata the application last received.

A non-RAW Request that changes only the mode from the auto state without supplying manual values.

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

## Starting Values on Return to Auto

No code copies the manual values into the auto state when returning from Manual to Auto. prepare reads the auto values in activeState. These values are updated while statistics are processed under the manual limits.

If the statistics of the manual interval have not been processed yet, the control contract of starting from the last manual value may not hold. Because the IPA stop clears only frameContext, the modes and values in activeState remain after a restart without reconfigure. A first Request does not always mean initial values.

The case where a non-RAW session that was capturing in manual specifies Auto.

### State Dependency on Return to Auto

> State Dependency on Return to Auto  
> Check statistics  
> `Valid` statistics processed under manual limits update  
> auto values; otherwise, previous values remain.  
> 1  
> Manual  
> Record auto mode  
> `queueRequest` does not move manual values into the auto  
> state.  
> 2  
> Intake  
> Use stored values  
> prepare uses the auto values as updated up to that  
> point.  
> 3  
> Prepare  
> The case where a non-RAW session that was capturing in manual specifies  
> Auto.  
> v1 · Manual · Check statistics · `Valid` statistics processed under manual limits update auto values; otherwise, previous values remain.  
> v2 v1 → v2 · Intake · Record auto mode · `queueRequest` does not move manual values into the auto state. · v1\>v2  
> v3 v2 → v3 · Prepare · Use stored values · prepare uses the auto values as updated up to that point. · v2\>v3

## Gaps between Control Contract and Implementation

The control definitions describe the meaning an application can expect, while the AGC code determines the actual behavior of RkISP1. Points where the two descriptions diverge must be checked separately in product testing.

AgcAlgorithm places the manual gain in frameContext without range limiting it or aligning it to sensor code units. Because the sensor receives the code converted by the helper, the requested multiplier and the sensor multiplier can differ.

| Item | Control contract | Current implementation |
| --- | --- | --- |
| Metadata exposure values | Values applied to the sensor | Values decided in frameContext |
| Return to auto | Start from the last manual value | Use of the stored auto state |
| AeState | AGC state report | Not set in libipa metadata |

## Statistics Gaps and Missing Calls

If processStats is called but the AE or histogram statistics are missing, no new auto values are computed and the previous auto state is kept. Frame duration handling, metadata writing, and sensor control delivery continue.

A cancelled statistics buffer is a different case. statBufferReady only marks metadataProcessed and does not call processStats. The Request can satisfy its completion conditions, but do not assume that AGC metadata is present.

| Situation | Auto state | AGC metadata and sensor delivery |
| --- | --- | --- |
| `Valid` statistics | Newly computed | Performed |
| Missing statistics items | Previous values kept | Performed |
| Statistics buffer cancellation | No update | Call missing |

## Interpretation Limits of Exposure Metadata

ExposureTime and AnalogueGain in metadata are written from the AGC values in frameContext. The values read from DelayedControls and placed in the sensor field of frameContext are inputs to the AGC calculation and are not the source of these two metadata items. Sensor application therefore cannot be confirmed from metadata alone.

In configurations that support compression, quantizationGain is also applied to the ISP, so AnalogueGain must not be read as the gain of the whole image. In addition, the frame number passed to setControls cannot yet be taken to fully account for the sensor delay, so do not determine from this number alone which frame the values apply to.

## Manual Restrictions in RAW Sessions

A RAW session does not allow auto control and advertises only Manual for both modes. `queueRequest` puts the manual state into frameContext, and queueRequestDevice does not call computeParams.

When a video buffer that is not cancelled arrives, processStats is called without statistics to handle frame duration, metadata, and sensor controls. If the video buffer is cancelled, this call does not happen either. Do not carry over auto behavior test results from non-RAW sessions to RAW sessions.

[ISP Support Scope and Exposure and Gain Transition Tests](https://ttolsun.github.io/libcamera-sdd/en/sensor-configuration-validation-vendors.html#vendor-exposure-tests) · [Sensor modes](https://ttolsun.github.io/libcamera-sdd/en/sensor-configuration-validation-developers.html) · [IPA module selection and isolation](https://ttolsun.github.io/libcamera-sdd/en/ipa-loading-isolation-developers.html) · [Control delays](https://ttolsun.github.io/libcamera-sdd/en/frame-control-history-developers.html) · [ISP completion conditions](https://ttolsun.github.io/libcamera-sdd/en/isp-completion-conditions-developers.html)
