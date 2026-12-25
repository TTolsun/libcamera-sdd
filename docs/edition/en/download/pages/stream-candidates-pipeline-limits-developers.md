# Candidate Generation, Validation Order, and Stream Assignment Failures

Review copy

English translation · human review pending. Review states below refer to the Korean source.

If you directly pass two processed streams and one Raw stream to `rkisp1`, the result may retain only one processed stream. This is because entries exceeding the number of paths are truncated first, and Raw is handled afterward.

<details open>
<summary>Terms in this document: Raw, pipeline handler, dewarper, crossbar, and 6 more</summary>

- **Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.
- **crossbar**: A switching device that connects multiple sensor inputs to ISI pipes.
- **YUV**: A way of representing image color as one brightness component and two color difference components.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- **media bus code**: A value representing the data format exchanged between a sensor and hardware blocks.
- **VC4**: A name for a family of Broadcom graphics and imaging hardware found in some Raspberry Pi models, used in this chapter to identify the camera platform for that family.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.

Other terms can be found in the Glossary.

</details>

## Before changing the code

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | Separating candidate generation, adjustment by `validate()`, and revalidation by `configure()` helps narrow down the stage at which the request was changed or rejected. |
| Code to open first | Open `validate()` of `rkisp1` first, then follow the order of truncating entries that exceed the number of paths, handling Raw, and assigning paths. |
| Example change | If the priority of retained entries needs to change, review the order of truncation and Raw handling, and also check the number of paths with and without `rkisp1_selfpath`. |
| Scope of impact | Changing the cleanup order can change which entries remain in a configuration you created or modified yourself, and how the main and self paths are assigned. Role requests that exceed the number of paths, and mixed-role requests that include Raw, are rejected with `nullptr`, so do not use candidate acceptance by `cam` as the means of verifying this change. |
| Regression tests | If the current behavior is to be kept, test on a device with two paths whether `[YUV, Raw, YUV]` leaves one `YUV` and `[Raw, YUV]` leaves one Raw. |

[Start with the relevant section](#d1-dev-rkisp1-paths)

## The order in which candidates are generated and selected

What `generateConfiguration()` returns is not a finalized configuration but a candidate that serves as a starting point. Generating a candidate from roles, editing the configuration directly, and validating with `validate()` then applying with `configure()` are separate steps.

The public function of `Camera` first checks the camera state, and if the role count exceeds `streams().size()`, it returns `nullptr`. It then calls the pipeline handler. So this check runs before the limit check inside the handler. Given an empty role list, `rkisp1` and `imx8-isi` return an empty configuration, which is not a failure.

`rkisp1` and `imx8-isi` call `validate()` internally after generating a candidate and discard the returned status. So the object you get back may already reflect adjustments, and an `Invalid` object may be returned.

`cam` tries candidates in the following order.

1. If there is at least one stream option, it tries only the single role list built from those options. An entry with no role or a wrong role becomes `Viewfinder`.
2. If there are no stream options at all, it first tries one `Viewfinder`, and if that fails, one `Raw`. It does not request both roles together.
3. It accepts a configuration if one exists and its entry count equals the role count. Formats and sizes are not compared at this step.
4. It applies the orientation and stream options, then calls `validate()`.
5. It stops on `Invalid`. On `Adjusted`, it stops only if `--strict-formats` is set.

Specifying only a size still counts as having a stream option, so `Raw` is not retried. If you need Raw, specify `raw` directly in the role.

Adjustments already applied by the handler's internal `validate()` may not reappear as `Adjusted` in step 5. So passing `--strict-formats` does not mean the request was accepted as is. Compare each entry's `pixelFormat` and `size` with the original request. For example, on `imx8-isi`, a candidate whose Raw changed to `YUYV`, or one with Raw in a processed role, can be accepted if the entry count matches.

When built with support for the screen output option `--display`, `cam` allows only one `Viewfinder` stream when this option is used.

### Which candidates does cam accept?

With stream options there is one role list, and Raw is not retried.

> Which candidates does cam accept?  
> cam · A / Decide role lists  
> No options: Viewfinder, then Raw  
> Try one list  
> handler · B / Generate candidate  
> One list at a time  
> Return result  
> cam · C / Compare entry count  
> Accept only if equal to role count  
> Failed, next list exists  
> Back to B  
> Count matches  
> Go to D  
> No lists left  
> Go to F  
> cam · D / Apply options, validate  
> Accepted candidate only  
> Valid or Adjusted allowed  
> Go to E  
> Apply failure, Invalid, strict  
> Adjusted  
> Go to F  
> cam · E / Keep configuration  
> Valid or allowed Adjusted  
> cam · F / Stop  
> No candidate or rejected  
> With stream options there is one role list, and Raw is not retried.  
> v1 · cam · Decide role lists  
> v1 → v2 · Try one list  
> v2 · handler · Generate candidate  
> v2 → v3 · Return result  
> v3 · cam · Compare entry count  
> v3 → v2 · Failed, next list exists  
> v3 → v4 · Count matches  
> v3 → v6 · No lists left  
> v4 · cam · Apply options, validate  
> v4 → v5 · Valid or Adjusted allowed  
> v4 → v6 · Apply failure, Invalid, strict Adjusted  
> v5 · cam · Keep configuration  
> v6 · cam · Stop

## Judging directly added configurations and revalidation in configure

`addConfiguration()` appends an entry to the list without any check. A combination for which a role request yields no candidate can still be built directly, and the judgment happens in `validate()`.

When you add a Raw entry directly to a preview candidate, the results differ as follows.

| Condition | The added Raw entry |
| --- | --- |
| `rkisp1`, first entry is processed video | Removed |
| `imx8-isi`, camera has 1 stream | Truncated because it exceeds the limit |
| `imx8-isi`, 2 or more streams and first entry is processed video | Changed to `YUYV` |
| `imx8-isi`, 2 or more streams and first entry is Raw | Matched to the first entry's Raw format and size |

On `imx8-isi`, the preview candidate of a Bayer-only sensor can be Raw, so check the first entry's `pixelFormat` before adding. With two entries, the width limit drops to 2048, and if there is no suitable sensor size, the result is `Invalid`.

When building a configuration directly, we recommend the following order.

1. Save the entry count, formats, sizes, and buffer counts of the original request separately. `validate()` modifies the object in place.
2. Call `validate()` and stop on `Invalid`.
3. Compare the result with the saved request to decide whether to accept it.
4. Run `validate()` again on the accepted object and confirm it is `Valid`.
5. Call `configure()` on the acquired camera and check the return value.

`configure()` checks the state, clears the `Stream` association of every entry, and then calls `validate()` again. Only `Valid` passes here, and `Adjusted` also yields `-EINVAL`. libcamera's handler writing guide explains that `validate()` must not trust its input. The revalidation in `configure()` can be interpreted in the same spirit, but the guide does not directly state the reason for revalidating.

| Failure point | Result | What to check |
| --- | --- | --- |
| Camera disconnected | `-ENODEV` | Device state |
| Not yet acquired or a disallowed state | `-EACCES` | Whether `acquire()` was called |
| Revalidation result is not `Valid` | `-EINVAL` | Compare whether the object changed |
| Handler's `configure` fails | The handler's error value | Handler log and device state |
| Handler does not associate a `Stream` | Logs `Fatal` | Handler implementation error |

The active stream list and the `Configured` state are updated after the handler succeeds. However, what settings remain in the hardware when the handler fails partway was not checked. Both handlers judge an empty configuration `Invalid`.

### Where does configure reject?

Adjusted is subject to review in the application's validate, but is rejected in configure.

> Where does configure reject?  
> Application · A / Call configure  
> Acquired camera  
> State check  
> Camera · B / Check state  
> Acquired or Configured  
> Allowed state  
> Go to C  
> EACCES or ENODEV  
> Go to F  
> Camera · C / Revalidate  
> Only Valid passes  
> Valid  
> Go to D  
> Adjusted or Invalid  
> Go to F  
> handler · D / Configure hardware  
> Revalidation passed  
> Success  
> Go to E  
> Failure  
> Go to F  
> Camera · E / Update active streams  
> handler succeeded  
> Camera · F / Return error  
> Check or configuration failed  
> Adjusted is subject to review in the application's validate, but is  
> rejected in configure.  
> v1 · Application · Call configure  
> v1 → v2 · State check  
> v2 · Camera · Check state  
> v2 → v3 · Allowed state  
> v2 → v6 · EACCES or ENODEV  
> v3 · Camera · Revalidate  
> v3 → v4 · Valid  
> v3 → v6 · Adjusted or Invalid  
> v4 · handler · Configure hardware  
> v4 → v5 · Success  
> v4 → v6 · Failure  
> v5 · Camera · Update active streams  
> v6 · Camera · Return error

## <a id="d1-dev-rkisp1-paths"></a>Assigning the main and self paths in rkisp1

In `rkisp1`, entry order does not directly become the path. When generating candidates from roles, the first entry is built against the main path and the second against the self path, but `validate()` decides the final assignment again.

There are 2 usable paths if the `rkisp1_selfpath` entity exists, and 1 (the main path) otherwise. A comment in `configure()` states that the i.MX8MP has only one path. However, the code that calculates the limit checks for the presence of this entity, not the SoC revision.

`createCamera()` registers two stream pointers, main and self, on the camera even without a self path. So a `streams()` size of 2 does not mean you can receive two streams together.

Where a role request is rejected, and what is logged, depends on the role count and path count. The table below is for requests that passed the camera state check.

| Request | Where it is rejected first | `rkisp1` log |
| --- | --- | --- |
| One path and two roles | The path count check in `rkisp1`'s `generateConfiguration()` | `Too many stream roles requested` |
| Two paths, one Raw and one other role | The Raw role check in the same function | `Can't capture both raw and processed streams` |
| Three or more roles | The stream count check in `Camera::generateConfiguration()` | None, because the handler is not called |

All three cases return `nullptr`. For example, a `[Viewfinder, Raw]` request leaves the Raw mixing log on a device with two paths, but on a device with one path it is caught by the path count check first. Neither returns an adjusted candidate, so the Raw cleanup rule below applies to configurations you build or modify directly.

`validate()` first cleans up the list.

1. An empty configuration or a wrong sensor configuration is `Invalid`. Only sensor bit depths of 8, 10, and 12 are accepted.
2. Entries beyond the path count are truncated from the end and marked `Adjusted`. With one path, only the first entry remains.
3. If the first remaining entry is Raw, only that one is kept; otherwise all Raw entries are deleted.

Note that truncation comes before Raw cleanup. With two paths, if you pass `[YUV, Raw, YUV]`, the third is truncated first and Raw is deleted, leaving only one `YUV`. If you pass `[Raw, YUV]`, only Raw remains.

It then decides the evaluation order. If there are two entries and the first fits both paths, evaluation starts with the second entry, because the first can also be handled on the remaining path. If both entries fit either path, the second gets the main path and the first gets the self path.

Each entry is tried in the order main without adjustment, self without adjustment, main with adjustment, self with adjustment; without a self path, only the main path is tried. If every remaining path rejects it, the result is `Invalid`. No code backtracks on an earlier assignment to search again.

An entry with a buffer count below 4 does not pass the no-adjustment attempt; in the adjustment attempt it is raised to 4 and becomes `Adjusted`. Processed video using the dewarper is judged slightly differently: the no-adjustment attempt allows path adjustment and rejects when the dewarper output is adjusted.

### How does rkisp1 assign paths?

If there are two entries and the first fits both paths, the second entry is evaluated first.

> How does rkisp1 assign paths?  
> validate · A / Count and Raw cleanup  
> Based on first entry format  
> Remaining entries  
> B / Decide evaluation order  
> First entry fit  
> Per-entry evaluation  
> C / Try without adjustment  
> main, then self  
> Accept as is  
> Go to E  
> Neither path possible  
> Go to D  
> D / Try with adjustment  
> No-adjustment failed  
> Adjust and accept  
> Go to E  
> Reject all  
> Go to F  
> E / Path fixed  
> Acceptable  
> Next entry exists  
> Back to C  
> F / Return Invalid  
> Reject all remaining paths  
> If there are two entries and the first fits both paths, the second entry is  
> evaluated first.  
> v1 · validate · Count and Raw cleanup  
> v1 → v2 · Remaining entries  
> v2 · validate · Decide evaluation order  
> v2 → v3 · Per-entry evaluation  
> v3 · validate · Try without adjustment  
> v3 → v5 · Accept as is  
> v3 → v4 · Neither path possible  
> v4 · validate · Try with adjustment  
> v4 → v5 · Adjust and accept  
> v4 → v6 · Reject all  
> v5 · validate · Path fixed  
> v5 → v3 · Next entry exists  
> v6 · validate · Return Invalid

## imx8-isi pipe distribution and unsupportable combinations

Before checking combinations, `imx8-isi` first fixes the per-camera limit at device matching time.

The integer quotient of the pipe count divided by the camera count is each camera's share, and `ISICameraData` takes the smaller of this value and `kNumStreams` (3) and creates that many `streams_`. It gives each camera a non-overlapping starting position for crossbar outputs and registers the routing. If there are more cameras than pipes, matching fails.

When generating candidates from roles, if a processed video configuration cannot be made, for example because the sensor provides no YUV family code, a Raw configuration is inserted even for the `StillCapture`, `Viewfinder`, and `VideoRecording` roles. Check the `pixelFormat` of the candidate you receive.

`validate()` truncates entries beyond the limit and marks `Adjusted`, then selects the validation method from the format of the first remaining entry. So changing the entry order changes the result.

| Item | First entry is Raw (`validateRaw`) | First entry is processed video (`validateYuv`) |
| --- | --- | --- |
| First entry check | Adjusted to a supported Raw format; `Invalid` if there is no corresponding code | `Invalid` if the sensor has no suitable YUV or RGB code |
| Format of other entries | All take the first entry's Raw format | Raw and unsupported formats become `YUYV`; supported processed formats are kept |
| Size | The first entry's size is fitted to the limit, then all are set to the same size | Each entry is fitted to the limit separately |

If any value changes, the result is `Adjusted`. Streams are associated in entry order.

With two or more entries, the input width limit becomes 2048. Size limits apply to width and height separately, so requesting a large size may reduce only the width and leave the height unchanged. Check the aspect ratio too.

The sensor size is chosen among the media bus codes that match the first entry's format. The first size found in the list that is at least the width and height of the largest request and within the width limit is selected. If two streams are requested and all sensor output widths exceed 2048, there is no suitable size and the result is `Invalid`.

Applying the 2048 limit to "two or more entries" is based on the i.MX8MP, which has 2 channels, and remains in the code as a to-do comment. Do not generalize the same conclusion to SoCs with more channels.

### How does imx8-isi validate depending on the first entry?

The order of entries determines whether the Raw path or the processed-image path is taken.

> How does imx8-isi validate depending on the first  
> entry?  
> validate · A / Count and width limits  
> 2048 if two or more  
> First entry Raw  
> Go to B  
> First entry processed  
> Go to C  
> validateRaw · B / Match all to the first Raw  
> First entry is Raw  
> Raw code exists  
> Go to D  
> No Raw code  
> Go to F  
> validateYuv · C / Adjust processed format per entry  
> First entry is processed  
> YUV/RGB code exists  
> Go to D  
> No YUV/RGB code  
> Go to F  
> validate · D / Search sensor sizes  
> Format validation passed  
> Size exists  
> Go to E  
> No size  
> Go to F  
> validate · E / Valid or Adjusted  
> Suitable size exists  
> validate · F / Return Invalid  
> No code or size  
> The order of entries determines whether the Raw path or the  
> processed-image path is taken.  
> v1 · validate · Count and width limits  
> v1 → v2 · First entry Raw  
> v1 → v3 · First entry processed  
> v2 · validateRaw · Match all to the first Raw  
> v2 → v4 · Raw code exists  
> v2 → v6 · No Raw code  
> v3 · validateYuv · Adjust processed format per entry  
> v3 → v4 · YUV/RGB code exists  
> v3 → v6 · No YUV/RGB code  
> v4 · validate · Search sensor sizes  
> v4 → v5 · Size exists  
> v4 → v6 · No size  
> v5 · validate · Valid or Adjusted  
> v6 · validate · Return Invalid

## Request queue and buffer count

The number of requests handled after stream configuration is a value separate from the number of streams.

The application can queue as many `Request` objects as it wants. The pipeline handler holds requests in a waiting queue and sends them to the device in queued order as they become ready. Once the requests in the device reach `maxQueuedRequestsDevice_`, the rest wait. If the request at the front is not ready, later requests do not overtake it. A request that fails preparation or delivery to the device is cancelled.

`rkisp1` sets this limit to 4. The minimum buffer count is also 4, but the two constants have different roles.

| Value | `rkisp1` | `imx8-isi` |
| --- | --- | --- |
| Limit on requests sent to the device at once | 4 | Not set separately in the constructor; the default was not checked |
| Per-stream `bufferCount` | Candidates are made with 4; smaller values are raised to 4 | Candidates are made with 4. Processed video validation has no minimum check |

`imx8-isi` uses each stream's `bufferCount` as is when exporting and importing buffers. `start()` starts the active streams in turn; if one fails partway, this function returns an error without rolling back the streams started earlier. Whether the caller cleans up was not checked, so an error injection test is needed.

### When do queued requests go to the device?

The number of queued requests can differ from the number of requests being processed by the device.

> When do queued requests go to the device?  
> Application · A / Request queueing  
> App decides the count  
> Accept  
> handler · B / Hold in waiting queue  
> Keep queueing order  
> Front request  
> handler · C / Check dispatch conditions  
> Ready and capacity available  
> Not ready or limit reached  
> Back to B  
> Ready, capacity available  
> Go to D  
> Device · D / Process request  
> rkisp1 limit 4  
> The number of queued requests can differ from the number of requests being  
> processed by the device.  
> v1 · Application · Request queueing  
> v1 → v2 · Accept  
> v2 · handler · Hold in waiting queue  
> v2 → v3 · Front request  
> v3 · handler · Check dispatch conditions  
> v3 → v2 · Not ready or limit reached  
> v3 → v4 · Ready, capacity available  
> v4 · Device · Process request

## How does Raspberry Pi validation judge a Raw mix?

One directly added Raw and one processed video both pass the count checks of VC4 and PiSP. Within the code examined, no entry is deleted, which differs from `rkisp1`, which deletes Raw. However, the Raw size and format may be changed to fit the sensor format and platform constraints, in which case the result is `Adjusted`. If the device's format test then fails, it is `Invalid`.

The judgment goes through the common `validate()` and the platform-specific `platformValidate()` that it calls.

1. If the configuration is empty or the sensor configuration is wrong, the result is `Invalid`.
2. Entries are split into a Raw list and an output list, and each list is sorted from the largest size.
3. A sensor format is chosen. If there is no explicit sensor configuration and there is a Raw entry, the Raw bit depth and size become the basis. If the bit depth or size of an explicit sensor configuration differs from the selected result, the result is `Invalid`.
4. The VC4 or PiSP count check and Raw adjustment are performed.
5. The Raw and processed video formats are tried on the device, and changed values are applied to the configuration.

Because of step 3, adding a Raw entry can change the basis for choosing the sensor format. The detailed rules for sensor configuration are covered in the next chapter.

The path that generates candidates from roles also differs from `rkisp1` and `imx8-isi`. Raspberry Pi's `generateConfiguration()` does not call `validate()` before returning a candidate. So even if two `[Viewfinder, Raw]` candidate entries come back, they have not passed the platform checks. The application must call `validate()`.

The initial buffer count also differs by role: `Raw` is 2, `StillCapture` is 1, and `VideoRecording` and `Viewfinder` are 4.

The VC4 code comment says one Raw "or" two processed videos, but the count check condition itself does not reject a mix of 1 Raw and processed video. The later part of processed video adjustment was not checked for either platform.

### Raspberry Pi validation of mixed configurations

A mix of Raw and processed streams can pass the count check and still be rejected by a later check.

> Raspberry Pi validation of mixed configurations  
> validate · Basic checks  
> Configuration and sensor  
> configuration  
> Empty or invalid  
> configuration  
> Passed  
> validate · Classify entries  
> and select sensor format  
> Basic checks passed  
> Sensor configuration  
> mismatch  
> Sensor configuration matches  
> platformValidate · Count  
> check and Raw adjustment  
> VC4 or PiSP  
> Count exceeded  
> 1 Raw, at most 2 outputs  
> validate · Try device format  
> Platform checks passed  
> Format try failed  
> Success  
> validate · Valid or Adjusted  
> Try succeeded  
> validate · Invalid  
> Check failed  
> A mix of Raw and processed streams can pass the count check and still be  
> rejected by a later check.  
> v1 · validate · Basic checks  
> v1 → v6 · Empty or invalid configuration  
> v1 → v2 · Passed  
> v2 · validate · Classify entries and select sensor format  
> v2 → v6 · Sensor configuration mismatch  
> v2 → v3 · Sensor configuration matches  
> v3 · platformValidate · Count check and Raw adjustment  
> v3 → v6 · Count exceeded  
> v3 → v4 · 1 Raw, at most 2 outputs  
> v4 · validate · Try device format  
> v4 → v6 · Format try failed  
> v4 → v5 · Success  
> v5 · validate · Valid or Adjusted  
> v6 · validate · Invalid

## Does cam create requests and reuse them?

`cam` creates `nbuffers` requests, the minimum of the allocated buffer counts across streams, and reuses completed requests. Each request holds the buffer of the same index from each stream. The surplus buffers of a stream with more buffers are not placed in these requests.

The startup order is as follows.

1. Allocate buffers for each stream and determine `nbuffers`.
2. Create requests and add buffers to them. If there is a sink, map the buffers.
3. Start the sink, then start the camera.
4. Queue the requests. On failure here, stop the camera and the sink.

After completion, it judges in the following order.

| Order | Condition | Behavior |
| --- | --- | --- |
| 1 | The request was cancelled | Neither processes nor requeues it |
| 2 | The capture limit was already reached | Returns immediately |
| 3 | There is a sink | Passes the request to it and records whether the sink holds it |
| 4 | Incrementing the completion count reaches the limit | Sends `captureDone` and returns |
| 5 | The sink holds the request | Returns, and attempts requeuing in `sinkRelease()` |
| 6 | Otherwise | Attempts requeuing after `reuse(Request::ReuseBuffers)` |

Requests held by the sink are also counted as completed. So `captureDone` is sent even if the sink holds the last request.

`queueCount_` and `captureCount_` are different values. Once the number of queuings reaches the limit, `queueRequest()` queues nothing and returns 0, also when called from `sinkRelease()`. So if the limit is smaller than `nbuffers`, some requests are not queued, but this is not an error. A limit of 0 captures until the user stops it.

The return value on requeuing is not checked. `queueCount_` is also incremented before knowing whether delivery to the device succeeded. When investigating a shrinking number of requests, check these two points.

### cam completion check and request reuse

The limit check comes before the held-request check, and the queueing limit is also checked when queueing again.

> cam completion check and request reuse  
> cam · A / Queue request  
> Queue count within limit  
> Completion notification  
> cam · B / Deliver to sink, increment completion count  
> Not cancelled, limit not yet reached  
> Limit reached  
> Go to C  
> Not reached, held  
> Go to D  
> Not reached, not held  
> Go to E  
> cam · C / Emit captureDone  
> Completion count reaches limit  
> sink · D / Hold request  
> Limit not reached, returns false  
> sinkRelease  
> cam · E / Attempt reuse and queueing  
> Immediately or on sinkRelease  
> Queue count below limit  
> Back to A  
> The limit check comes before the held-request check, and the queueing limit  
> is also checked when queueing again.  
> v1 · cam · Queue request  
> v1 → v2 · Completion notification  
> v2 · cam · Deliver to sink, increment completion count  
> v2 → v3 · Limit reached  
> v2 → v4 · Not reached, held  
> v2 → v5 · Not reached, not held  
> v3 · cam · Emit captureDone  
> v4 · sink · Hold request  
> v4 → v5 · sinkRelease  
> v5 · cam · Attempt reuse and queueing  
> v5 → v1 · Queue count below limit

## When buffer delivery fails partway on imx8-isi

`imx8-isi` queues the buffers of one request to the per-stream pipes in turn and returns immediately on the first failure. This function has no code to take back the buffers queued earlier.

According to the common handler's description, a request that fails delivery to the device is cancelled. However, when buffers already in the device are returned could not be confirmed. An error injection test that fails delivery for the second of two streams is needed.

Normal completion arrives per buffer. `bufferReady()` finds the request the buffer belongs to and signals request completion once the last buffer is done. So the arrival of one stream's buffer alone does not finish the request.

The pipe is found from the following values.

| Value | Meaning |
| --- | --- |
| `xbarSourceOffset_` | The starting position: the number of previously registered cameras multiplied by the streams per camera |
| `pipeIndex()` | The stream's index plus the starting position |

Crossbar routing applies the paths of all cameras together at device acquisition when the use count is 0. If this application fails, acquisition fails. So a product using two cameras must check simultaneous capture in addition to the results of testing one at a time.

### Request buffer delivery and partial failure

Even when an error is returned, previously accepted buffers can remain in the device.

> Request buffer delivery and partial failure  
> handler · A / Deliver next buffer  
> Request's per-stream buffers  
> Success  
> Go to B  
> Failure  
> Go to C  
> Pipe · B / Buffer accepted  
> queueBuffer succeeds  
> Buffers remaining  
> Back to A  
> No buffers remaining  
> Go to D  
> handler · C / Return error  
> queueBuffer fails  
> handler · D / Wait for request completion  
> All buffers delivered  
> Even when an error is returned, previously accepted buffers can remain in  
> the device.  
> v1 · handler · Deliver next buffer  
> v1 → v2 · Success  
> v1 → v3 · Failure  
> v2 · Pipe · Buffer accepted  
> v2 → v1 · Buffers remaining  
> v2 → v4 · No buffers remaining  
> v3 · handler · Return error  
> v4 · handler · Wait for request completion

## Test coverage so far and the next action

The platform behavior in this chapter was established by reading code, not verified by execution. The three related tests run with Meson on WSL were all SKIP (exit value 77), and no hardware test was done.

| Test | Checks written | Not covered |
| --- | --- | --- |
| `configuration_default` | One `VideoRecording` and an empty role list | Multiple streams and Raw mixing |
| `configuration_set` | Rejection before acquisition, doubled size setting, `0x0` rejection | Per-platform limits |
| `camera_reconfigure` | 10 single-stream reconfigurations and file descriptor count | Path assignment and pipe distribution |

These three tests target `vimc`. So even if they passed, they would not guarantee the behavior of `rkisp1` or `imx8-isi`. Also consider that `camera_reconfigure` does not check the return value of `startAndStop()`.

The `camera-sensor` test likewise checks the `vimc` sensor's codes, sizes, resolution, and `getFormat()` selection, and does not cover the pipeline's stream judgment.

The capture tests in `lc-compliance` were only checked in code and not executed.

1. They test four single roles and four two-role combinations. `[Viewfinder, Raw]` and three-role combinations are not in the list.
2. With request counts of 1, 2, 3, 5, 8, and 89, they test capture, repeated start and stop, and stop with requests outstanding.
3. If no candidate is received, the result is SKIP. SKIP does not mean support was confirmed.
4. The candidate's entry count must equal the role count. The buffer counts are set to the largest value among the streams. So this buffer policy differs from `cam`.

The next action is to request `[Viewfinder, Raw]` on one target board and record whether there is a candidate, the entry count, formats, and sizes. Then build the same combination directly and compare the `validate()` and `configure()` results. For a product with two cameras, also check simultaneous completion of two sessions.

### Board test order for two roles

This is a test plan for a success scenario in which the app directly requests Viewfinder and Raw and receives a candidate. It does not report a test that was run. The purpose is to compare the request with the results. If there is no candidate, directly constructing the configuration is a separate test.

> Board test order for two roles  
> UML / Activity  
> Test app · Request a two-role candidate  
> Request Viewfinder and Raw on an acquired camera  
> on the target board  
> \[When a candidate is returned\]  
> Test app · Record the candidate  
> Presence, entry count, formats and sizes  
> \[After recording the candidate\]  
> Test app · Build the same combination  
> directly  
> Set the requested values to compare in the entries  
> \[After building the configuration\]  
> Test app · Compare the validate result  
> In the success case, Valid with requested values  
> kept  
> \[When the result is Valid\]  
> Test app · Compare the configure result  
> Check for a return of 0 and compare applied values  
> with the request  
> This is a test plan for a success scenario in which the app directly  
> requests Viewfinder and Raw and receives a candidate. It does not report a  
> test that was run. The purpose is to compare the request with the results.  
> If there is no candidate, directly constructing the configuration is a  
> separate test.  
> v1 · Test app · Request a two-role candidate  
> v1 → v2 · When a candidate is returned  
> v2 · Test app · Record the candidate  
> v2 → v3 · After recording the candidate  
> v3 · Test app · Build the same combination directly  
> v3 → v4 · After building the configuration  
> v4 · Test app · Compare the validate result  
> v4 → v5 · When the result is Valid  
> v5 · Test app · Compare the configure result
