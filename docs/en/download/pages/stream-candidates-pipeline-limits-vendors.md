# Conditions and Stop Criteria for Simultaneous Raw and Preview Capture

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Receiving Raw and preview at the same time means getting the original Sensor data and the video for on-screen display together from one camera. With this content, you can determine whether the target board can support the required video combination, and at which result you should stop the adoption.

<details open>
<summary>Terms in this document: Raw, Sensor, ISP, Format, and 12 more</summary>

- **Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **YUV**: A way of representing image color as one brightness component and two color difference components.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **VC4**: A name for a family of Broadcom graphics and imaging hardware found in some Raspberry Pi models, used in this chapter to identify the camera platform for that family.
- **PiSP**: The name of the image processing hardware used in the Raspberry Pi 5. libcamera handles it with a pipeline handler separate from the one for the VC4 family.
- **packing**: The way pixel values are stored in memory. There is a way that stores the bits contiguously with no gaps, a way that stores them in compressed form, and a way that does not group them. Even with the same bit depth, the data layout differs if this way differs.
- **Buffer**: Memory that holds the data of one captured image. The app and the camera take turns using it.
- **EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.

Other terms can be found in the Glossary.

</details>

## What you need for the judgment and the order of checks

What you judge is whether the desired image combination carries through to the actual configuration.

A Sensor is a component that receives light and outputs image data. An ISP is a processing unit that turns the raw data from the Sensor into usable images through steps such as color correction. The images changed in this way are processed images, and the preview is received as processed images.

Raw is Sensor data before it is converted to a processed video Format. This data is in Bayer Format, with red, green, and blue pixels arranged in a fixed order.

A stream is a single output through which the camera sends images. So receiving Raw and preview together requires two streams.

You request an image combination from libcamera. libcamera is an open source library that handles cameras with complex structures. Within it, each pipeline handler takes care of the processing that differs by device type. `rkisp1` and `imx8-isi` are different pipeline handlers, so the same request can give different results.

A request starts from a role, which is the intended use. For example, `Viewfinder` is the preview role and `Raw` is the Raw role. libcamera takes the roles and creates a configuration candidate. The candidate holds one configuration entry per stream, in order, and each entry has a Format and a size. If it cannot create a candidate, it returns `nullptr`, an empty value.

Check the candidate with `validate()`. This function fixes the settings as needed and reports the status.

- `Valid` is a state meaning that the settings are valid.
- `Adjusted` is a state meaning that configuration is possible but may differ from the request.
- `Invalid` is a state meaning that the settings are not valid.

Finally, `configure()` applies the configuration to the camera. This function succeeds if it returns 0 and fails if it returns a negative number.

In the normal case, all required streams remain, the formats and sizes are within the range the product allows, and `configure()` returns 0. To check, write down the original request, get the candidate, compare it before and after `validate()`, and then record the return value of `configure()`. This chapter does not cover how to write a program that calls these functions.

## Receiving Raw and preview at the same time

Here you judge whether Raw and preview can be received at once from the same camera. Neither `rkisp1` nor `imx8-isi` can set up this combination. `imx8-isi` may return a candidate with two entries. However, it either sets both entries to Raw or changes the Raw entry to a processed Format.

### Concepts for reading the comparison table

The ISP of `rkisp1` has output paths called the main path and the self path. The self path may or may not be present, depending on the configuration.

ISI is a device in the i.MX8 family that receives video input and processes its size and Format. A pipe is a processing unit inside ISI that is connected to a Sensor input.

To add an entry to the candidate, use `addConfiguration()`. Below, this is called direct addition.

Processed image formats include YUV types and RGB types, which represent the color of an image. YUV represents it with one brightness value and two color difference values, and RGB represents it with red, green, and blue. `YUYV` is the name of the processed Format that the Raw entry changes to below.

### Results of the two handlers

The left column of the table is the situation to check, and the other two columns are the results from each handler. The order inside the braces is the order in which the roles are requested.

| Check | `rkisp1` | `imx8-isi` |
| --- | --- | --- |
| Stream limit for one camera | 2 if the self path exists, otherwise 1 | The smaller of 3 and the quotient of pipe count divided by camera count |
| Requested in `{Viewfinder, Raw}` order | No candidate (`nullptr`) | If the sensor supports both YUV and Bayer, the Raw entry changes to `YUYV` |
| Requested in `{Raw, Viewfinder}` order | No candidate (`nullptr`) | The preview entry's format and size are matched to the first Raw entry |
| Added directly, processed video first | The Raw entry is deleted | The Raw entry changes to `YUYV` |
| Added directly, Raw first | Only the one Raw entry remains | The format and size of all later entries are matched to Raw |
| Additional constraint | Each path accepts different formats and sizes | With 2 or more entries, input width is limited to 2048 |

### How to check on the board

On the board, run both the role request test and the direct addition test. If the results match the table above, the two streams cannot be received at the same time.

The role request test, which you do first, follows this order.

1. Request `{Viewfinder, Raw}` and `{Raw, Viewfinder}` separately and record whether you received a candidate.
2. If you received a candidate, compare the number of entries, Format, and size with the original request, entry by entry.
3. If you get `nullptr`, move on to the direct-add test.

The candidate is a value that has already been adjusted once. So even if calling `validate()` again gives `Valid`, this does not mean that there was no adjustment. This is why you need to compare it directly with the original request.

The direct addition test, which you do next, follows this order.

1. Generate a candidate with one role.
2. Use `addConfiguration()` to add the entry from a candidate generated separately with the other role. Test both orders: processed video first and Raw first.
3. Record the entry count, formats, and sizes before and after `validate()`, and the returned status.
4. If the result meets the product requirements, call `configure()` and record the return value.

The function that creates the candidate returns it without checking the internal validation result. Therefore, you must call `validate()` even if you did not change the candidate. `configure()` validates the settings again and, if the result is not `Valid`, rejects them with `-EINVAL`. `-EINVAL` is an error meaning that the request content is not valid.

### Order of the two kinds of tests run on the board

The direct-add test still proceeds even if the role-based request returns nullptr.

> Order of the two kinds of tests run on the board  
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

### What to do depending on the result

If simultaneous reception is mandatory, these two configurations cannot meet the requirement. If it is not mandatory, you can consider alternately setting a preview configuration and a Raw configuration. The switching time and the degree of screen interruption have not been checked, so they must be measured on the board. This chapter does not cover the measurement method.

### Exceptions for `imx8-isi`

The two-entry results in the table apply when the limit is 2 or more. If the limit is 1, a request for two roles becomes `nullptr`, and a directly added second entry is cut off.

You must also check the following cases.

- If the sensor outputs only Raw, the candidate for the preview role is also Raw.
- If the sensor has no supported Bayer format, a request for the Raw role yields `nullptr`.
- If processed video is the first entry and the sensor cannot produce a compatible YUV/RGB output, the result is `Invalid`.
- If no suitable sensor size is found within the restricted width, the result is also `Invalid`.

## <a id="d1-vendor-stream-limits"></a>Calculating the stream limit of the board

Here you judge the maximum number of streams that one camera on the target board can receive. The platform name alone does not determine the limit, so you must first check how the board is set up. A platform means the chip, board, and drivers that use the camera, taken together.

### Upper limit of `rkisp1`

The Kernel is the central part of an operating system. The Kernel provides the connections between the devices that make up a camera as a media graph. `rkisp1` checks whether this graph has a `rkisp1_selfpath` entry. If it does, the limit is 2; if not, it is 1.

### Upper limit of `imx8-isi`

`imx8-isi` divides the number of pipes by the number of cameras using integer division and discards the fractional part. It assigns to each camera the smaller of that value and 3.

Read the table below this way: the assumptions in the two left columns lead to the limit in the third column. The last column is what that result means. The numbers are assumptions that show how the calculation works, not the specification of a particular chip. In the table, matching is the step where a handler finds the devices it will handle and tries to set up cameras.

| Pipes | Cameras | Limit per camera | Interpretation |
| --- | --- | --- | --- |
| 2 | 1 | 2 | One camera uses both |
| 2 | 2 | 1 | Each camera gets only one stream |
| 8 | 1 | 3 | Never exceeds 3, even with spare pipes |
| 8 | 3 | 2 | 6 are assigned and 2 are assigned to no camera |
| 2 | 3 | None | More cameras than pipes, so device matching fails |

### Checks and tasks

Check whether the board has a self path, the number of pipes, and the number of cameras, and apply them to the rules above. This chapter does not cover how to find these values on the board.

If the number of streams needed is greater than the limit, that combination does not pass the count condition. A result within the limit only means that it passed the count condition. The configuration can still be rejected because of size and Format.

In `imx8-isi`, adding a camera can lower the upper limit of an existing camera. Therefore, a combination that passed a test with one camera must be checked again on a product fitted with two cameras.

These limits are rules of the two handlers, not limits of libcamera as a whole.

## Raw and processed video on Raspberry Pi

Here you judge the result of directly adding a Raw entry and a processed image entry together on Raspberry Pi.

Raspberry Pi camera platforms are divided into the VC4 family and PiSP according to the image processing hardware. The Raspberry Pi handler does not remove an entry just because one directly added Raw entry and one processed video entry are mixed. `rkisp1` removes one side for the same input, so changing the platform changes the number of remaining streams.

The left column of the table below is the situation to check, and the other two columns are the handling on each platform. `Adjusted` and `Invalid` are statuses of `validate()`.

| Check | `rkisp1` | Raspberry Pi (VC4, PiSP) |
| --- | --- | --- |
| 1 Raw and 1 processed video | Deletes the other kind, based on the kind of the first entry | Passes the count check and handles the two entries separately |
| Count exceeded | Truncates later entries and marks `Adjusted` | `Invalid` with 2 or more Raw or 3 or more processed video |
| Raw size and format | No Raw entry remains if processed video is first | May be changed to match the sensor format |

### Checks and tasks

On the target board, add Raw and processed video directly, then record the `validate()` status and the Format and size of each entry. Compare the recorded results with the original request entry by entry.

### Platform differences and exceptions

Passing the count check does not mean the configuration succeeds. If the sensor configuration does not fit or the device's format test fails, the result is `Invalid`. The size and format of processed video can also be adjusted.

VC4 and PiSP adjust the Raw Format differently. PiSP changes Raw to a Format in the 16-bit family. A customer requirements document may state the Raw bit depth and packing. Bit depth is the number of bits that represent one pixel value, and packing is the way pixel values are stored in memory. If these two are stated, you must compare them with the values after `validate()`.

## Distinguishing the counts and stop conditions

Here you judge whether to accept the result or to stop applying it.

### What is counted

The meaning of "two" or "four" depends on what is being counted. A Buffer is memory that holds the data of one image. A request (`Request`) is a unit of work that holds Buffers and control values and is put into the camera's queue.

The table below shows what each value counts, with examples from an assumed product.

| Value | What is counted | Example in an assumed product |
| --- | --- | --- |
| Role count | Uses initially wanted | Preview and Raw, 2 |
| Stream configuration count | Outputs remaining after adjustment | Can drop to 1 |
| Buffer count (`bufferCount`) | Buffers used for one stream | At least 4 on `rkisp1` |
| Request count | `Request` queued for capture | Decided by the application |

Having 4 buffers does not mean that you can receive 4 streams. Queuing several requests does not add streams either.

### How to check

After you modify the candidate or add entries, call `validate()` and compare the result with the original request. Even if you get `Adjusted`, you can still configure it, but it may differ from the request, so you need to check each entry.

`configure()` validates the settings again. The `Camera` object, which represents one camera, rejects them with `-EINVAL` if the result of this recheck is not `Valid`.

### Configuration recheck during configure

In this hypothetical case, configure rechecks a configuration whose earlier adjustment was accepted, and gets Adjusted. Camera then rejects the request by returning -EINVAL to its caller. Adjusted from the first check is not itself a permanent failure. Valid on the recheck is only a precondition for applying the configuration and does not guarantee success.

> Configuration recheck during configure  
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

### Stop conditions

For a product, we recommend stopping if any of the following applies.

1. No candidate was received, or the status is `Invalid`.
2. The stream configuration count is lower than required.
3. An entry that must be Raw has changed to a processed Format, or an entry that must be a processed Format has become Raw.
4. The size or format is outside the product's allowed range.
5. `configure()` returns a nonzero value.

Some adjustments can be acceptable, such as when only the number of buffers increases. So do not judge by a single status value. Compare the original request and the result item by item.

Next, check the upper limit of the board, and fill in the five conditions above with the sizes and Formats that the product allows.

### Cautions when using the verification tool

`cam` is a verification tool of libcamera. The `--strict-formats` option of this tool stops progress if `validate()` adjusts the settings. However, it may not catch values that were already changed while the candidate was being created, so you must not rely on this option alone.

## Before deciding to apply

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Calculating the upper limits for the board configuration first makes it possible to filter out unsupported stream combinations before they are finalized as requirements. |
| Applicability conditions | The upper-limit rules concern `rkisp1` and `imx8-isi`, so you need to know the target board's platform, number of cameras, and pipe or path configuration. |
| Where to start | Write down the required number of streams and the acceptable ranges of formats and sizes, then ask the development team for the `validate()` and `configure()` results for that combination. |
| Success criteria | The configuration stage criteria are considered met if all required streams remain, formats and sizes are within the acceptable ranges, and `configure()` returns 0. |
| Next checks | If the criteria are not met, do not rely on a single status value; compare the entry count, formats, and sizes of the original request and the result to identify the condition under which they diverged. |

[Start with the relevant section](#d1-vendor-stream-limits)
