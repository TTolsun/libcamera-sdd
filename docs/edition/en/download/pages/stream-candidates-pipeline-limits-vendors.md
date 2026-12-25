# Conditions and Stop Criteria for Simultaneous Raw and Preview Capture

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You intend to promise the same stream combination that passed with one camera for a derivative product fitted with two cameras as well. On `imx8-isi`, increasing the number of cameras can lower the upper limit of streams available to one camera.

<details open>
<summary>Terms in this document: Raw, Format, Sensor, YUV, and 8 more</summary>

- **Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **YUV**: A way of representing image color as one brightness component and two color difference components.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **SoC**: A component that gathers several functions, such as a processor, an ISP, and video input devices, into a single chip. It is short for System on Chip.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **VC4**: A name for a family of Broadcom graphics and imaging hardware found in some Raspberry Pi models, used in this chapter to identify the camera platform for that family.
- **PiSP**: The name of the image processing hardware used in the Raspberry Pi 5. libcamera handles it with a pipeline handler separate from the one for the VC4 family.
- **Buffer**: Memory that holds the data of one captured image. The app and the camera take turns using it.
- **EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.

Other terms can be found in the Glossary.

</details>

## Before deciding to apply

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Calculating the upper limits for the board configuration first makes it possible to filter out unsupported stream combinations before they are finalized as requirements. |
| Applicability conditions | The upper-limit rules concern `rkisp1` and `imx8-isi`, so you need to know the target board's platform, number of cameras, and pipe or path configuration. |
| Where to start | Write down the required number of streams and the acceptable ranges of formats and sizes, then ask the development team for the `validate()` and `configure()` results for that combination. |
| Success criteria | The configuration stage criteria are considered met if all required streams remain, formats and sizes are within the acceptable ranges, and `configure()` returns 0. |
| Next checks | If the criteria are not met, do not rely on a single status value; compare the entry count, formats, and sizes of the original request and the result to identify the condition under which they diverged. |

[Start with the relevant section](#d1-vendor-stream-limits)

## When you want Raw and preview together

Assume a product that receives Raw video and a processed-video preview from the same camera at once. The conclusion first: neither `rkisp1` nor `imx8-isi` can configure this combination. `imx8-isi` can return two candidate entries, but it either makes both entries Raw or changes the Raw entry to a processed format.

| Check | `rkisp1` | `imx8-isi` |
| --- | --- | --- |
| Stream limit for one camera | 2 if the self path exists, otherwise 1 | The smaller of 3 and the quotient of pipe count divided by camera count |
| Requested in `{Viewfinder, Raw}` order | No candidate (`nullptr`) | If the sensor supports both YUV and Bayer, the Raw entry changes to `YUYV` |
| Requested in `{Raw, Viewfinder}` order | No candidate (`nullptr`) | The preview entry's format and size are matched to the first Raw entry |
| Added directly, processed video first | The Raw entry is deleted | The Raw entry changes to `YUYV` |
| Added directly, Raw first | Only the one Raw entry remains | The format and size of all later entries are matched to Raw |
| Additional constraint | Each path accepts different formats and sizes | With 2 or more entries, input width is limited to 2048 |

The two-entry results for `imx8-isi` apply when the limit is 2 or more. If the limit is 1, a request with two roles yields `nullptr`, and a directly added second entry is truncated.

For `imx8-isi`, also check the following exceptions.

- If the sensor outputs only Raw, the candidate for the preview role is also Raw.
- If the sensor has no supported Bayer format, a request for the Raw role yields `nullptr`.
- If processed video is the first entry and the sensor cannot produce a compatible YUV/RGB output, the result is `Invalid`.
- If no suitable sensor size is found within the restricted width, the result is also `Invalid`.

If simultaneous reception is mandatory, these two configurations cannot meet the requirement. If it is not mandatory, you can consider alternating between a preview configuration and a Raw configuration. The switching time and the extent of screen interruption were not checked, so measure them on the board.

Run two kinds of tests on the board.

**Role request test**

1. Request `{Viewfinder, Raw}` and `{Raw, Viewfinder}` separately and record whether you received a candidate.
2. If you received a candidate, compare its entry count, formats, and sizes with the original request, entry by entry. The candidate has already been adjusted once, so even if calling `validate()` again gives `Valid`, this does not mean there was no adjustment.
3. If you get `nullptr`, move on to the direct-add test.

**Direct-add test**

1. Generate a candidate with one role.
2. Use `addConfiguration()` to add the entry from a candidate generated separately with the other role. Test both orders: processed video first and Raw first.
3. Record the entry count, formats, and sizes before and after `validate()`, and the returned status.
4. If the result meets the product requirements, call `configure()` and record the return value.

The function that generates candidates returns them without checking the result of its internal validation, so you must call `validate()` even if you did not change the candidate. `configure()` validates again, and if the result is not `Valid`, it rejects with `-EINVAL`.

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

## <a id="d1-vendor-stream-limits"></a>How to calculate the limit for your board

The limit is not determined by the platform name alone, so first check how your board is configured.

`rkisp1` looks for an `rkisp1_selfpath` entry in the media graph provided by the kernel. If it exists, the limit is 2; otherwise it is 1.

`imx8-isi` performs integer division of the pipe count by the camera count, then assigns each camera the smaller of that value and 3. The fraction is discarded. The numbers below are assumptions to show the calculation, not the specification of any particular SoC.

| Pipes | Cameras | Limit per camera | Interpretation |
| --- | --- | --- | --- |
| 2 | 1 | 2 | One camera uses both |
| 2 | 2 | 1 | Each camera gets only one stream |
| 8 | 1 | 3 | Never exceeds 3, even with spare pipes |
| 8 | 3 | 2 | 6 are assigned and 2 are assigned to no camera |
| 2 | 3 | None | More cameras than pipes, so device matching fails |

Note that adding a camera can lower the limit of existing cameras. A combination that passed with one camera must be checked again on a product fitted with two cameras.

Also, being within the limit only means the count condition was passed. The configuration can still be rejected because of size and format. These limits are rules of the two handlers, not a limit of libcamera as a whole.

## When adding Raw and processed video together directly on Raspberry Pi

The Raspberry Pi handler does not delete a directly added Raw entry and processed-video entry merely because they are mixed. `rkisp1` deletes one side for the same input, so changing platforms changes the number of remaining streams.

| Check | `rkisp1` | Raspberry Pi (VC4, PiSP) |
| --- | --- | --- |
| 1 Raw and 1 processed video | Deletes the other kind, based on the kind of the first entry | Passes the count check and handles the two entries separately |
| Count exceeded | Truncates later entries and marks `Adjusted` | `Invalid` with 2 or more Raw or 3 or more processed video |
| Raw size and format | No Raw entry remains if processed video is first | May be changed to match the sensor format |

Passing the count check does not mean the configuration succeeds. If the sensor configuration does not fit or the device's format test fails, the result is `Invalid`. The size and format of processed video can also be adjusted.

VC4 and PiSP correct the Raw format differently. PiSP changes Raw to a 16-bit family format. So if the customer requirements specify the Raw bit depth and packing, compare them with the values after `validate()`.

The next action is to add Raw and processed video directly on the target board, then record the `validate()` status and the format and size of each entry.

## Distinguishing counts and defining stop conditions

The meaning of "two" or "four" depends on what is being counted.

| Value | What is counted | Example in an assumed product |
| --- | --- | --- |
| Role count | Uses initially wanted | Preview and Raw, 2 |
| Stream configuration count | Outputs remaining after adjustment | Can drop to 1 |
| Buffer count (`bufferCount`) | Buffers used for one stream | At least 4 on `rkisp1` |
| Request count | `Request` objects queued for capture | Decided by the application |

Having 4 buffers does not mean you can receive 4 streams. Queuing several requests does not add streams either.

After modifying a candidate or adding an entry, call `validate()` and compare the result with the original request. An adjusted result (`Adjusted`) means "it can be configured, but may differ from the request." `configure()` validates again, and if the result is not `Valid`, it rejects with `-EINVAL`.

For a product, we recommend stopping if any of the following applies.

1. No candidate was received, or the status is `Invalid`.
2. The stream configuration count is lower than required.
3. An entry that must be Raw changed to a processed format. The same applies if an entry that must be processed became Raw.
4. The size or format is outside the product's allowed range.
5. `configure()` returns a nonzero value.

Some adjustments can be acceptable, such as when only the buffer count increased, so do not decide from the status value alone; compare the original request and the result entry by entry.

Do not rely only on the verification tool `cam` and its `--strict-formats` option either. This option may not catch values already changed at the candidate generation stage.

The next action is to check your board's limit and fill in the product's allowed sizes and formats in the five conditions above.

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
