# Output Combinations and Stream Configuration

Review copy

English translation · human review pending. Review states below refer to the Korean source.

When an app requests preview and RAW together, libcamera tries to build a configuration for both outputs. A null pointer (`nullptr`) means there is no candidate. Even with a candidate, validation may remove an output or change its format.

Stop if there is no candidate. Also stop if `validate()` returns `Invalid`, even if the entries look suitable. For `Adjusted`, check the resulting combination against product requirements.

Save the original request. Compare stream count, format and size in the `CameraConfiguration` before and after `validate()`. Check that both required outputs remain, then verify that `Camera::configure()` returns 0.

The current RkISP1 and imx8-isi configurations cannot receive processed video and RAW at the same time.

If the first stream is RAW, `RkISP1CameraConfiguration::validate()` keeps only that stream. If the first stream is processed, it removes the RAW entries. `ISICameraConfiguration::validate()` calls `validateRaw()` or `validateYuv()` according to the type of the first stream. This makes all streams either RAW or processed.

If this combination is essential, you need to examine the platform's internal code. The code that applies the configuration to the device is in `PipelineHandlerRkISP1::configure()` and `PipelineHandlerISI::configure()`. An application does not call these functions directly. They are the code you open when modifying the platform.

Do not assume that changing validation alone is enough. Also check the device's path support and the code that applies the configuration. Nor should you conclude that the desired combination is supported merely because the candidate has two entries or is within the stream limit.

[From Camera Discovery to Capture Start · Config validation](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-discovery) · [Test paths by candidate and check results](#d1-fig-vendor-raw-and-preview)

[Stream candidates and paths](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-developers.html)

## Configuration stages and checks for stream combinations

What is being determined is whether the desired video combination carries through to an actual camera configuration.

The raw data from the sensor goes through the ISP. The ISP is a processing unit that turns this data into a usable image through steps such as color correction. The image converted this way is the processed image, and the preview is received as a processed image.

Raw is sensor data before conversion to a processed image format. It uses the Bayer format, in which red, green, and blue pixels are arranged in a fixed order.

Receiving Raw and preview together requires two streams, one camera output for each.

You request a video combination from libcamera. libcamera is an open source library that handles cameras with complex structures.

Within libcamera, a pipeline handler takes care of the processing that differs for each kind of device. Below, it is also called a handler for short. `rkisp1` and `imx8-isi` are different handlers, so their results can differ even for the same request.

A request starts from a role. A role means the intended use. For example, `Viewfinder` is the preview role and `Raw` is the Raw role.

libcamera takes roles and creates a candidate configuration. The candidate holds configuration entries in order, one per stream, and each entry has a format and a size. If a candidate cannot be created, it returns the empty value `nullptr`.

Check the candidate with `validate()`. It adjusts the settings as needed and reports one of the following statuses.

- `Valid`: The configuration is valid.
- `Adjusted`: It can be configured, but it may differ from the request.
- `Invalid`: The configuration is not valid.

Finally, `configure()` applies the configuration to the camera. A return value of 0 indicates success; a negative value indicates failure.

If all is normal, every required stream remains. The Format and size are within the product's allowed range, and `configure()` returns 0.

Check in the following order.

1. Write down the original request.
2. Receive the candidate.
3. Compare the configuration before and after calling `validate()`.
4. Record the return value of `configure()`.

## Simultaneous Raw and preview restrictions on rkisp1 and imx8-isi

Here we determine whether Raw and preview can be received at once from the same camera. The conclusion is that neither `rkisp1` nor `imx8-isi` can configure this combination.

`imx8-isi` can return a candidate with two entries. However, it either makes both entries Raw or changes the Raw entry to a processed image format. So you must not conclude from the number of entries alone that simultaneous reception works.

### Output paths, ISI pipes, and video formats

The ISP of `rkisp1` has output paths called the main path and the self path. The self path may or may not be present, depending on the configuration.

ISI is a device in the i.MX8 family that receives video input and processes its size and Format. A pipe is a processing unit inside ISI that is connected to a Sensor input.

To add an entry to the candidate, use `addConfiguration()`. Below, this is called direct addition.

Among processed video formats, YUV represents color as one brightness value and two color differences, while RGB represents it as red, green, and blue.

`YUYV` is the name of one processed image format, and it is the format that Raw entries change to in the table.

### Adjustments by request order and addition method

The left column of the table is the situation to check, and the other two columns are the results from each handler. The order inside the braces is the order in which the roles are requested.

| Check | `rkisp1` | `imx8-isi` |
| --- | --- | --- |
| Stream limit for one camera | 2 if the self path exists, otherwise 1 | The smaller of 3 and the quotient of pipe count divided by camera count |
| Requested in `{Viewfinder, Raw}` order | No candidate (`nullptr`) | If the sensor supports both YUV and Bayer, the Raw entry changes to `YUYV` |
| Requested in `{Raw, Viewfinder}` order | No candidate (`nullptr`) | The preview entry's format and size are matched to the first Raw entry |
| Added directly, processed video first | The Raw entry is deleted | The Raw entry changes to `YUYV` |
| Added directly, Raw first | Only the one Raw entry remains | The format and size of all later entries are matched to Raw |
| Additional constraint | Each path accepts different formats and sizes | With 2 or more entries, input width is limited to 2048 |

### Board tests for role requests and direct additions

On the board, first test the role combination. Run the direct-addition test only if candidates are available for all required individual roles. If the results match the table above, the two streams cannot be received at the same time.

1. Request `{Viewfinder, Raw}` and `{Raw, Viewfinder}` separately and record whether you received a candidate.
2. If you received a candidate, compare the number of entries, Format, and size with the original request, entry by entry.
3. If the role combination request returns `nullptr`, check the candidate for each role.

The handler may already have adjusted the candidate. Even if the next validation returns `Valid`, compare both outputs with the original request. Even when the candidate for the two roles meets the requirements, check the return value of `configure()` and both outputs. Run a separate direct addition test with an independent configuration after safely stopping and reclaiming resources.

Regardless of the role combination request result, generate a candidate for each required individual role. If any candidate is `nullptr`, skip the direct-addition test. If all candidates are available, test in the following order.

1. Use the candidate for one role as the starting point.
2. Use `addConfiguration()` to add the entry from a candidate generated separately with the other role. Test both orders: processed video first and Raw first.
3. Record the entry count, formats, and sizes before and after `validate()`, and the returned status.
4. If the result meets the product requirements, call `configure()` and record the return value.

Run `validate()` even on an unchanged candidate. After the camera state check, `configure()` revalidates it and rejects any result other than `Valid` with `-EINVAL`. · [Revalidation of manually added entries](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-developers.html#dev-configure-revalidation)

### <a id="d1-fig-vendor-raw-and-preview"></a>Test paths by candidate and check results

Even if the role combination request fails, candidates for each role can be tested in both orders by directly adding an entry from one candidate to the other. The diagram below explains this process.

If `validate()` returns `Invalid` or the result does not meet the requirements, stop testing that configuration.

> Test paths by candidate and check results  
> Tester · A / Request role combinations in both orders  
> Camera is acquired  
> Candidate exists  
> Go to B  
> `nullptr`  
> Go to C  
> B / Check candidate, meet original, then configure()  
> Candidate received  
> After comparison recorded  
> C / Add directly only if both single-role candidates exist  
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
> v2 · Tester · Check candidate, meet original, then configure()  
> v2 → v3 · After comparison recorded  
> v3 · Tester · Add directly only if both single-role candidates exist  
> v3 → v4 · Each of the two orders  
> v4 · Tester · Call `validate()` on each configuration and compare  
> v4 → v5 · Requirements met  
> v4 → v6 · `Invalid` or requirements not met  
> v5 · Tester · Call `configure()`  
> v5 → v6 · Return value is not 0  
> v6 · Tester · Stop test for that configuration

### Responses based on the need for simultaneous capture

If simultaneous reception is mandatory, these two setups cannot meet the requirement.

If it is not mandatory, you can consider alternating between setting the preview configuration and the Raw configuration. In that case, the switching time and the extent of the interruption on screen must be measured on the board.

### Stream limit and sensor output exceptions on imx8-isi

The two-entry results in the table are the results when the stream limit is 2 or more. If the limit is 1, a request with two roles becomes `nullptr`, and a directly added second entry is cut off.

You must also check the following cases.

- If the sensor outputs only Raw, the candidate for the preview role is also Raw.
- If the sensor has no supported Bayer format, a request for the Raw role yields `nullptr`.
- If processed video is the first entry and the sensor cannot produce a compatible YUV/RGB output, the result is `Invalid`.
- If no suitable sensor size is found within the restricted width, the result is also `Invalid`.

## Per-camera stream limits by board configuration

Check the maximum number of streams that one camera on the target board can receive.

The upper limit is not determined by the platform name alone, so you must check the board's setup first. Platform refers collectively to the chip, board, and drivers that use the camera. A driver is software that controls hardware.

### rkisp1 limit by self path availability

The Kernel is the central part of the operating system. The Kernel provides the connections between the devices that make up a camera as a media graph.

`rkisp1` checks whether this graph has a `rkisp1_selfpath` entry. If it does, the upper limit is 2; if not, it is 1.

### imx8-isi allocation by pipe and camera counts

`imx8-isi` divides the number of pipes by the number of cameras using integer division and discards the fractional part. It assigns to each camera the smaller of that value and 3.

Read the table below as follows: the assumptions in the two left columns lead to the upper limit in the third column. The last column is the meaning of that result. The numbers are assumptions that show the calculation method, not the specification of any particular chip.

In the table, matching is the step where a handler finds the devices it will take charge of and tries to assemble a camera.

| Pipes | Cameras | Limit per camera | Interpretation |
| --- | --- | --- | --- |
| 2 | 1 | 2 | One camera uses both |
| 2 | 2 | 1 | Each camera gets only one stream |
| 8 | 1 | 3 | Never exceeds 3, even with spare pipes |
| 8 | 3 | 2 | 6 are assigned and 2 are assigned to no camera |
| 2 | 3 | None | More cameras than pipes, so device matching fails |

### Scope of count checks and multi-camera retesting

Check whether the board has a self path, the number of pipes and the number of cameras, and apply them to the rule above.

If the number of streams needed is greater than the limit, that combination does not pass the count condition. A result within the limit only means that it passed the count condition. The configuration can still be rejected because of size and Format.

In `imx8-isi`, adding a camera can lower the upper limit of an existing camera. Therefore, a combination that passed a test with one camera must be checked again on a product fitted with two cameras.

These limits are rules of the two handlers, not limits of libcamera as a whole.

## Raw and processed stream mixing on Raspberry Pi

Check the result of directly adding a Raw entry and a processed image entry together on Raspberry Pi.

Raspberry Pi camera platforms are divided into the VC4 family and PiSP, depending on the image processing hardware. VC4 is a family of Broadcom image processing hardware found in some models. PiSP is the image processing hardware used in the Raspberry Pi 5.

The Raspberry Pi handler does not remove an entry just because you mixed one directly added Raw entry with one processed image entry. `rkisp1` removes one of the two for the same input. So the number of remaining streams differs when you change the platform.

In the table below, the left column is the situation to check, and the other two columns are the handling on each platform. `Adjusted` and `Invalid` are states reported by `validate()`.

| Check | `rkisp1` | Raspberry Pi (VC4, PiSP) |
| --- | --- | --- |
| 1 Raw and 1 processed video | Deletes the other kind, based on the kind of the first entry | Passes the count check and handles the two entries separately |
| Count exceeded | Truncates later entries and marks `Adjusted` | `Invalid` with 2 or more Raw or 3 or more processed video |
| Raw size and format | No Raw entry remains if processed video is first | May be changed to match the sensor format |

### Requested and resulting mixed configurations

On the target board, add Raw and processed images directly. Then record the `validate()` status and the format and size of each entry. Compare the recorded results with the original request, entry by entry.

### Raw adjustments and failure conditions on VC4 and PiSP

Passing the count check does not mean the configuration succeeds. If the sensor configuration does not fit or the device's format test fails, the result is `Invalid`. The size and format of processed video can also be adjusted.

VC4 and PiSP adjust the Raw format differently. PiSP changes Raw to a 16-bit family format.

A customer requirements document may specify the Raw bit depth and packing. Bit depth is the number of bits that represent one pixel value. Packing is the way pixel values are stored in memory. If the document includes these two, you must compare them with the values after `validate()`.

## Count meanings and adoption stop decisions

Decide whether to accept the result or stop applying it.

### Role, stream configuration, buffer, and Request counts

The meaning of "two" or "four" depends on what is being counted.

A `Request` is a unit of work that holds buffers and control values and is put into the camera's queue.

| Value | What is counted | Example in an assumed product |
| --- | --- | --- |
| Role count | Uses initially wanted | Preview and Raw, 2 |
| Stream configuration count | Outputs remaining after adjustment | Can drop to 1 |
| Buffer count (`bufferCount`) | Buffers used for one stream | At least 4 on `rkisp1` |
| Request count | `Request` queued for capture | Decided by the application |

Having 4 buffers does not mean you can receive 4 streams. Adding several `Request` objects does not increase the number of streams either.

### validate result comparison and configure revalidation

If `validate()` returns `Adjusted`, compare the changed entries with the original request to determine whether they meet the product requirements.

### Configuration adjustment and Adjusted result on recheck

When the first check returns `Adjusted`, the adjustment can be accepted. `Adjusted` from that first check is not itself a permanent failure.

Even if the app accepts the first adjustment, a second `Adjusted` during validation inside `configure()` makes that call return `-EINVAL`. The rejected item is the stream configuration. The app has not yet reached capture Request submission. `Valid` allows configuration to proceed, but you still need to check the return value to confirm that it succeeded.

If `configure()` fails, compare the return value with the Camera log for that call. The camera checks the connection and its state before it revalidates the stream configuration.

At this check, `-ENODEV` means the camera has disconnected. After reconnection, find the camera again and call `acquire()` on the new camera object. Do not retry on the disconnected object.

If `-EACCES` accompanies `state trying configure() requiring state between`, check the current state in that log entry. You can configure the camera only after acquiring it (`Acquired`) or after a successful configuration (`Configured`). If capture is running, wait for `stop()` to succeed and return the camera to `Configured` before retrying. Rejection at the state check precedes stream revalidation. Missing log messages alone do not identify the failing stage.

The error code `-EINVAL` alone does not identify the failing stage. In the Camera log for that call, `Can't configure camera with invalid configuration` indicates rejection during revalidation. If you see `configuring streams:`, validation passed. Check the handler logs that follow.

Rejection during revalidation occurs before device setup. Compare the adjusted values with the requested outputs again. If the handler failed during setup, do not assume the previous state was restored. For example, imx8-isi enables the connections along the image path (media links) before setting the sensor format. The links can remain enabled if setting the format fails.

Keep capture stopped. Locate the failing call in the log and read back the links and formats changed by earlier calls from the device. If they differ from the intended path, identify and correct the discrepancy before validating the configuration again. Prepare for capture only when `configure()` returns zero and all required outputs are still present.

> Configuration adjustment and `Adjusted` result on recheck  
> UML / Sequence  
> Camera  
> Config  
> Call validate · Recheck when access is allowed  
> \[When the check makes an adjustment\]  
> Return `Adjusted` · Camera rejects its caller with  
> `-EINVAL`  
> v1 · Camera · Call validate  
> v1 → v2 · When the check makes an adjustment  
> v2 · Config · Return `Adjusted`

### Stop criteria for stream results and configure failures

For a product, we recommend stopping if any of the following applies.

1. No candidate was received, or the status is `Invalid`.
2. The stream configuration count is lower than required.
3. An entry that should be Raw has changed to a processed image format, or an entry that should be in a processed image format has become Raw.
4. The size or format is outside the product's allowed range.
5. `configure()` returns a nonzero value.

Some adjustments can be acceptable, such as when only the number of buffers increases. So do not judge by a single status value. Compare the original request and the result item by item.

Next, check the upper limit of the board, and fill in the five conditions above with the sizes and Formats that the product allows.

### Limits of the --strict-formats check

`cam` is a libcamera verification tool. The `--strict-formats` option of this tool stops it from proceeding if `validate()` adjusts the configuration.

However, it may fail to catch values that had already changed at the candidate creation step. So you must not rely on this option alone.

## GStreamer output combination and renegotiation tests

Specify the camera with camera-name, the purpose with stream-role on each source pad, and the output conditions with a caps filter after the pad. Use src\_%u request pads for additional outputs. Write format, width, height, colorimetry and framerate for each pad, and specify the same frame rate value for all pads.

Before testing, decide the range of adjustment the product will allow. Judge by the actual caps of each pad and the arrival of consecutive frames, not by the acceptance query or whether a call was made. In change tests, also confirm that the change method in use actually triggers renegotiation.

| Test | Pass criterion | Action on failure |
| --- | --- | --- |
| Initial output combination | Video with allowed caps keeps arriving on all pads | Record bus errors but also check whether the process stopped without any error, then reduce outputs one at a time to identify the failing combination and check that the configuration count is preserved after validate |
| Condition causing adjustment | Actual caps after the adjustment message are within the allowed range | If outside the range, treat the combination as unsupported or revise the requested values |
| Runtime change | New conditions are applied to all pads and video resumes | Take down the pipeline and build it again with a verified combination |
| Change to caps to be rejected | The product detects the error or video interruption and recovers | Recreate the pipeline if the set wait time is exceeded |

[GStreamer renegotiation](https://ttolsun.github.io/libcamera-sdd/en/gstreamer-negotiation-developers.html)
