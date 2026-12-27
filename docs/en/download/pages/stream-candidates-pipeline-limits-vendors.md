# Conditions and stop criteria for simultaneous Raw and preview capture

Review copy

English translation · human review pending. Review states below refer to the Korean source.

During board testing, a request for preview and Raw together may return no configuration candidate. Raw is the original image data from the sensor. This chapter examines when a product that needs both images at the same time can continue testing and when it must stop pursuing the configuration.

<details open>
<summary>Terms in this document: Raw, Sensor, RkISP1, ISP, and 14 more</summary>

- **RAW**: RAW is image data from a Sensor before it is processed into a finished image format. Depending on the Sensor, it may contain Bayer or monochrome data.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **YUV**: A way of representing image color as one brightness component and two color difference components.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- **EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **VC4**: A name for a family of Broadcom graphics and imaging hardware found in some Raspberry Pi models, used in this chapter to identify the camera platform for that family.
- **PiSP**: The name of the image processing hardware used in the Raspberry Pi 5. libcamera handles it with a pipeline handler separate from the one for the VC4 family.
- **Packing**: The way pixel values are stored in memory. There is a way that stores the bits contiguously with no gaps, a way that stores them in compressed form, and a way that does not group them. Even with the same bit depth, the data layout differs if this way differs.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

In rkisp1, even if a combined role request is rejected, you can continue with additional tests if you obtain a candidate for each role separately. Even if you add processed video and Raw directly to a configuration with two paths, validation removes either Raw or processed video according to the first entry if the preliminary checks pass. A product that requires both outputs at the same time must not adopt the configuration merely because a candidate can be created.

**Should testing stop if there is no candidate for the preview and Raw combination?**

[From Camera Discovery to Capture Start · Config validation](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-discovery) · [Test paths by candidate and check results](#d1-fig-vendor-raw-and-preview)

[Candidate rejection for combined roles and removal of a directly added Raw entry](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-developers.html#dev-rkisp1-paths)

## Configuration stages and checks for stream combinations

What is being determined is whether the desired video combination carries through to an actual camera configuration.

The raw data from the sensor goes through the ISP. The ISP is a processing unit that turns this data into a usable image through steps such as color correction. The image converted this way is the processed image, and the preview is received as a processed image.

Raw is sensor data before it is converted to a processed image format. This data is in Bayer format. In the Bayer format, red, green and blue pixels are arranged in a fixed order.

A stream is a single output through which the camera sends images. So receiving Raw and preview together requires two streams.

You request a video combination from libcamera. libcamera is an open source library that handles cameras with complex structures.

Within libcamera, a pipeline handler takes care of the processing that differs for each kind of device. Below, it is also called a handler for short. `rkisp1` and `imx8-isi` are different handlers, so their results can differ even for the same request.

A request starts from a role. A role means the intended use. For example, `Viewfinder` is the preview role and `Raw` is the Raw role.

libcamera takes roles and creates a candidate configuration. The candidate holds configuration entries in order, one per stream, and each entry has a format and a size. If a candidate cannot be created, it returns the empty value `nullptr`.

The candidate is checked with `validate()`. This function fixes the settings as needed and reports one of the following statuses.

- `Valid`: The configuration is valid.
- `Adjusted`: It can be configured, but it may differ from the request.
- `Invalid`: The configuration is not valid.

Finally, `configure()` applies the configuration to the camera. This function succeeds if it returns 0 and fails if it returns a negative number.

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

Formats for processed video include YUV types and RGB types. YUV represents color as one brightness value and two color differences. RGB represents color as red, green, and blue.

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

On the board, run both the role request test and the direct addition test. If the results match the table above, the two streams cannot be received at the same time.

First, run the role request test in the following order.

1. Request `{Viewfinder, Raw}` and `{Raw, Viewfinder}` separately and record whether you received a candidate.
2. If you received a candidate, compare the number of entries, Format, and size with the original request, entry by entry.
3. If you get `nullptr`, move on to the direct-add test.

The candidate received from a role request is a value that has already been adjusted once. So even if `validate()`, called again, is `Valid`, that does not mean there was no adjustment. For this reason, you must compare it directly with the original request.

Next, run the direct-addition test in the following order.

1. Generate a candidate with one role.
2. Use `addConfiguration()` to add the entry from a candidate generated separately with the other role. Test both orders: processed video first and Raw first.
3. Record the entry count, formats, and sizes before and after `validate()`, and the returned status.
4. If the result meets the product requirements, call `configure()` and record the return value.

Even if you have not changed the candidate, you must call validate() and check the result. If the camera state check passes, configure() validates it again and rejects any result other than Valid with -EINVAL, indicating an invalid request.

### <a id="d1-fig-vendor-raw-and-preview"></a>Test paths by candidate and check results

The direct-add test still proceeds even if the role-based request returns nullptr.

Even if the role combination request returns nullptr, if candidates for all required individual roles can be obtained, directly add an entry from one candidate to the other and test both orders. If a required individual role candidate is also nullptr, this direct-addition test cannot be performed. If validate() returns Invalid or the result does not meet the requirements, stop testing that configuration. The direct-addition path in the diagram below also applies only when candidates for all required individual roles have been obtained.

> Test paths by candidate and check results  
> Tester · A / Request role combinations in both orders  
> Camera is acquired  
> Candidate exists  
> Go to B  
> nullptr  
> Go to C  
> B / Compare candidate with original request, entry by entry  
> Candidate received  
> After comparison recorded  
> C / Directly add another entry to a single-role candidate  
> Role request results recorded  
> Each of the two orders  
> D / Call validate() on each configuration and compare  
> Entry added  
> Requirements met  
> Go to E  
> Invalid or requirements not met  
> Go to F  
> E / Call configure()  
> Result meets product requirements  
> Return value is not 0  
> F / Stop test for that configuration  
> Invalid, requirements not met, or configure() failed  
> The direct-add test still proceeds even if the role-based request returns  
> nullptr.  
> v1 · Tester · Request role combinations in both orders  
> v1 → v2 · Candidate exists  
> v1 → v3 · nullptr  
> v2 · Tester · Compare candidate with original request, entry by entry  
> v2 → v3 · After comparison recorded  
> v3 · Tester · Directly add another entry to a single-role candidate  
> v3 → v4 · Each of the two orders  
> v4 · Tester · Call validate() on each configuration and compare  
> v4 → v5 · Requirements met  
> v4 → v6 · Invalid or requirements not met  
> v5 · Tester · Call configure()  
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

## <a id="d1-vendor-stream-limits"></a>Per-camera stream limits by board configuration

Here we determine the maximum number of streams that one camera on the target board can receive.

The upper limit is not determined by the platform name alone, so you must check the board's setup first. Platform is a term that refers to the chip, board and drivers that use the camera, taken together. A driver is software that operates hardware.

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

Here you judge the result of directly adding a Raw entry and a processed image entry together on Raspberry Pi.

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

Here you judge whether to accept the result or to stop applying it.

### Role, stream configuration, buffer, and Request counts

The meaning of "two" or "four" depends on what is being counted.

A buffer is memory that holds the data of one image frame. A `Request` is a unit of work that holds buffers and control values and is put into the camera's queue.

The table below shows what each value counts, with examples from an assumed product.

| Value | What is counted | Example in an assumed product |
| --- | --- | --- |
| Role count | Uses initially wanted | Preview and Raw, 2 |
| Stream configuration count | Outputs remaining after adjustment | Can drop to 1 |
| Buffer count (`bufferCount`) | Buffers used for one stream | At least 4 on `rkisp1` |
| Request count | `Request` queued for capture | Decided by the application |

Having 4 buffers does not mean you can receive 4 streams. Adding several `Request` objects does not increase the number of streams either.

### validate result comparison and configure revalidation

If validate() returns Adjusted, compare the changed entries with the original request to determine whether they meet the product requirements.

### Configuration adjustment and Adjusted result on recheck

In this hypothetical case, configure rechecks a configuration whose earlier adjustment was accepted, and gets Adjusted. Camera then rejects the request by returning -EINVAL to its caller. Adjusted from the first check is not itself a permanent failure. Valid on the recheck is only a precondition for applying the configuration and does not guarantee success.

> Configuration adjustment and Adjusted result on recheck  
> UML / Sequence  
> Camera  
> Config  
> Call validate · Recheck when access is allowed  
> \[When the check makes an adjustment\]  
> Return Adjusted · Camera rejects its caller with  
> -EINVAL  
> In this hypothetical case, configure rechecks a configuration whose earlier  
> adjustment was accepted, and gets Adjusted. Camera then rejects the  
> request by returning -EINVAL to its caller. Adjusted from the first  
> check is not itself a permanent failure. Valid on the recheck is only a  
> precondition for applying the configuration and does not guarantee success.  
> v1 · Camera · Call validate  
> v1 → v2 · When the check makes an adjustment  
> v2 · Config · Return Adjusted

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

## Adoption checks for the target board

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Calculating the upper limits for the board configuration first makes it possible to filter out unsupported stream combinations before they are finalized as requirements. |
| Applicability conditions | The upper-limit rules concern `rkisp1` and `imx8-isi`, so you need to know the target board's platform, number of cameras, and pipe or path configuration. |
| Where to start | Write down the required number of streams and the acceptable ranges of formats and sizes, then ask the development team for the `validate()` and `configure()` results for that combination. |
| Success criteria | The configuration stage criteria are considered met if all required streams remain, formats and sizes are within the acceptable ranges, and `configure()` returns 0. |
| Next checks | If the criteria are not met, do not rely on a single status value; compare the entry count, formats, and sizes of the original request and the result to identify the condition under which they diverged. |

[Start with the relevant section](#d1-vendor-stream-limits)
