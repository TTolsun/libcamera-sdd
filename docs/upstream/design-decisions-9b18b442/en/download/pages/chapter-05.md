# Why does one stream disappear when I request RAW and processed images together?

Review copy

## What survives a mixed request?

When RAW and processed images are requested together, RkISP1 may drop one depending on the first stream's type. If it actually reduces or removes streams, the validation status becomes Adjusted.

```mermaid
flowchart TB
  v1["Requested configuration"]
  v2["Empty configuration check"]
  v3["Explicit configuration check"]
  v4["Explicit depth check"]
  v5["Path count limit"]
  v6["First stream type"]
  v7["One RAW stream"]
  v8["Processed streams only"]
  v9["Mark Adjusted"]
  v10["Invalid"]
  v1 -->|"Check configuration"| v2
  v2 -->|"Return if empty"| v10
  v2 -->|"If nonempty, validate color <br/>spaces and check"| v3
  v3 -->|"Return if the explicit <br/>configuration is invalid"| v10
  v3 -->|"Check depth if explicitly <br/>configured"| v4
  v3 -->|"Limit the count if no <br/>explicit configuration <br/>exists"| v5
  v4 -->|"Return if depth is not 8, <br/>10, or 12 bits"| v10
  v4 -->|"Limit the count if depth is <br/>allowed"| v5
  v5 -->|"Mark Adjusted if the stream <br/>count decreases"| v9
  v5 -->|"Check the type after <br/>limiting the count"| v6
  v6 -->|"Keep only one if RAW"| v7
  v6 -->|"Remove remaining RAW <br/>streams if processed"| v8
  v7 -->|"Mark Adjusted if later <br/>streams were removed"| v9
  v8 -->|"Mark Adjusted if RAW <br/>streams were removed"| v9
```

Empty configurations and invalid explicit configurations are rejected before the count is limited, and an explicit depth must be 8, 10, or 12 bits. With one path, the stream count is first reduced to one; with two paths, it is reduced to at most two. If the first stream is RAW, all later streams are removed. If the first stream is processed, only remaining RAW streams are removed, so two processed streams continue through validation when two paths are available. Even if reducing or removing streams sets the status to Adjusted, a later path validation failure makes the final result Invalid.

## Which paths do the remaining streams use?

RkISP1 first tries to assign the remaining streams without adjustment, then retries with adjustments allowed if that fails.

```mermaid
flowchart TB
  v1["Remaining streams"]
  v2["Two-stream check"]
  v3["First stream copy check"]
  v4["Validate second stream first"]
  v5["Validate in original order"]
  v6["Path trial without <br/>adjustment"]
  v7["Retry with adjustment"]
  v8["Path assignment and size <br/>accumulation"]
  v9["Final sensor query"]
  v10["Invalid"]
  v1 -->|"Check the count"| v2
  v2 -->|"Check if there are two"| v3
  v2 -->|"Keep the order if there is <br/>one"| v5
  v3 -->|"Reverse the order if Valid <br/>on every available path"| v4
  v3 -->|"Keep the order unless Valid <br/>on every path"| v5
  v4 -->|"Try available paths"| v6
  v5 -->|"Try available paths"| v6
  v6 -->|"Assign on success"| v8
  v6 -->|"Retry on failure"| v7
  v7 -->|"Assign on success"| v8
  v7 -->|"Return if all fail"| v10
  v8 -->|"Query after assigning all <br/>streams"| v9
```

With two streams, the second is validated first only if a copy of the first is Valid on every available path; otherwise, the original order is preserved. When using a dewarper, an Adjusted result from the path itself does not reject the attempt without adjustment, but dewarper output adjustments and the minimum buffer count are checked separately. Sensor-side sizes from successful paths are accumulated and the final sensor format is queried again. If the returned format's size is null, it is replaced with the sensor resolution. This final result is not checked again against the explicit depth and size, and replacing the size alone does not guarantee that the code is valid.

## What difference does an explicit sensor configuration make?

With an explicit configuration, RkISP1 checks the depth of each path's RAW candidate and the size returned by the sensor. The search may stop early at the requested processed image format and miss a candidate.

```mermaid
flowchart TB
  v1["Configuration present"]
  v2["Iterate formats with <br/>explicit configuration"]
  v3["Matching-depth RAW <br/>candidate check"]
  v4["Explicit sensor output size <br/>check"]
  v5["Returned sensor size <br/>comparison"]
  v6["Format selection without <br/>configuration"]
  v7["Size validation without <br/>configuration"]
  v8["Path and device trial"]
  v9["Retry another path"]
  v10["Final sensor query"]
  v11["Raspberry Pi candidate check"]
  v12["Invalid"]
  v1 -->|"Iterate if RkISP1 has a <br/>configuration"| v2
  v2 -->|"Check after reaching the <br/>requested format or <br/>finishing iteration"| v3
  v3 -->|"Reject the path if no <br/>candidate exists"| v9
  v3 -->|"Check size if a candidate <br/>exists"| v4
  v4 -->|"Reject a processed path if <br/>the explicit sensor output <br/>size exceeds the limit"| v9
  v4 -->|"Query for a RAW path or a <br/>processed path within the <br/>limit"| v5
  v5 -->|"Reject if the returned size <br/>differs from the explicit <br/>size"| v9
  v5 -->|"Continue validation if <br/>sizes match"| v8
  v1 -->|"Select a format if RkISP1 <br/>has no configuration"| v6
  v6 -->|"May replace unsupported RAW <br/>with a RAW candidate or <br/>NV12 if none exists"| v7
  v7 -->|"Adjust size and test"| v8
  v8 -->|"Retry if validation or <br/>testing fails"| v9
  v9 -->|"Return if all available <br/>paths fail"| v12
  v9 -->|"If configured and another <br/>path exists, restart with <br/>that path#39;s formats"| v2
  v9 -->|"If unconfigured and another <br/>path exists, restart with <br/>that path#39;s formats"| v6
  v8 -->|"Query after assigning all <br/>streams"| v10
  v1 -->|"Select a candidate for <br/>Raspberry Pi"| v11
  v11 -->|"Return if explicit depth or <br/>size differs or subsequent <br/>validation fails"| v12
```

In a mixed request with a processed stream first, a sensor RAW candidate is still needed after the RAW stream is removed. During format iteration, sensor support and explicit depth checks apply only to RAW, so iteration also stops when it encounters the requested processed format. If no RAW candidate with the right depth has been found by then, that path is rejected even if a suitable candidate appears later; the result is Invalid if all other available paths also fail. With an explicit configuration, a supported requested RAW format may be retained; otherwise, it is replaced with a matching-depth RAW candidate found during iteration. A RAW path queries the sensor size using the selected stream's code. A processed path is rejected before the query if the explicit sensor output size exceeds the sensor resolution limit; otherwise, it queries using the candidate RAW code. If the returned size differs from the explicit size or subsequent validation fails, another available path can be tried from the beginning. After all streams are assigned, the final sensor format is queried again but is not rechecked against the explicit depth and size. Without an explicit configuration, unsupported RAW may be replaced with another RAW format, or with NV12 if no candidate exists, and the RAW size is adjusted to the size returned by the sensor. A processed image's size need not match the sensor output size, but it must pass size checks and device testing. Raspberry Pi classifies RAW and processed streams separately and sorts them by size. With an explicit configuration, the selected candidate must match both depth and size. Without one, it selects a candidate by score based on the depth and size of the largest RAW stream, or the default RAW depth and the size of the largest processed image. An exact match is therefore not guaranteed, and subsequent platform validation and device testing must also pass.

## Does passing a trial guarantee successful application?

A trial refines a candidate configuration; applying it can fail separately.

```mermaid
flowchart TB
  v1["RkISP1 trial"]
  v2["Save trial results"]
  v3["Start actual configuration"]
  v4["RkISP1 link setup"]
  v5["RkISP1 sensor application"]
  v6["Pipe and ISP setup"]
  v7["RkISP1 video application"]
  v8["Raspberry Pi initialization"]
  v9["Raspberry Pi sensor <br/>application"]
  v10["Platform configuration"]
  v11["IPA configuration"]
  v12["Return error"]
  v1 -->|"Save stride and size"| v2
  v2 -->|"Start actual configuration <br/>separately after the trial"| v3
  v3 -->|"Set up links for RkISP1"| v4
  v4 -->|"Apply the sensor <br/>configuration on success"| v5
  v5 -->|"Set up the pipe, ISP, and <br/>related components if <br/>nonnegative"| v6
  v6 -->|"Apply the video device <br/>configuration on success"| v7
  v7 -->|"Return if device <br/>application fails or <br/>returned size or fourcc <br/>differs"| v12
  v3 -->|"Clean up state for <br/>Raspberry Pi"| v8
  v8 -->|"Apply the sensor <br/>configuration after <br/>clearing buffers and <br/>external flags"| v9
  v9 -->|"Configure the platform if <br/>zero"| v10
  v10 -->|"Configure IPA on success"| v11
  v4 -->|"Return on failure"| v12
  v5 -->|"Return if negative"| v12
  v6 -->|"Return if pipe, ISP, or <br/>related setup fails"| v12
  v9 -->|"Return if nonzero"| v12
  v10 -->|"Return on failure"| v12
  v11 -->|"Return on failure"| v12
```

The RkISP1 trial saves the returned plane's stride and frameSize but does not compare the size and fourcc returned by the trial. Actual video application propagates errors and returns EINVAL if the returned size or fourcc differs. Raspberry Pi releases buffers and clears external flags, then configures the sensor, platform, and IPA in that order, stopping if the sensor returns a nonzero value. RkISP1 sets up links first and stops if the sensor returns a negative value; subsequent pipe and ISP setup can also fail independently.

## When does Raspberry Pi's adjustment status change?

If the orientation or RAW Bayer order changes, or platform validation returns Adjusted, the overall status becomes Adjusted. If a subsequent device trial fails, it returns Invalid.

```mermaid
flowchart TB
  v1["Orientation validation"]
  v2["Sensor candidate check"]
  v3["RAW order adjustment"]
  v4["Platform validation"]
  v5["Device trial"]
  v6["Apply trial results"]
  v7["Invalid"]
  v8["Final status"]
  v1 -->|"Reflect orientation changes <br/>in status and check the <br/>candidate"| v2
  v2 -->|"Return if explicit depth or <br/>size differs"| v7
  v2 -->|"Check the transformed order <br/>if the check passes"| v3
  v3 -->|"Mark Adjusted if the RAW <br/>format changes, then <br/>validate"| v4
  v4 -->|"Return if Invalid"| v7
  v4 -->|"Reflect Adjusted in status <br/>and test; also test if Valid"| v5
  v5 -->|"Return on failure"| v7
  v5 -->|"Apply results on success"| v6
  v6 -->|"Return status"| v8
```

The status becomes Adjusted if the sensor's computed orientation differs from the request or the RAW pixel format changes to match the transformed Bayer order. If platform validation returns Invalid, it returns before the device trial; if Adjusted, it updates the status and then runs the trial. After the trial, if updateStreamConfig reflects a change to the pixel format, size, or color space, the status becomes Adjusted, and the first plane's stride and frameSize are also saved. Earlier color space normalization does not mark the status Adjusted solely for filling unspecified values or converting a shared YUV color space assigned to an RGB stream to an RGB color space.

## How do sensors apply an explicit configuration?

Raw and Legacy sensors find an exact output size among codes with the requested depth, then apply the format.

```mermaid
flowchart TB
  v1["Explicit sensor <br/>configuration"]
  v2["Validity check"]
  v3["Search codes by depth"]
  v4["Search for exact size"]
  v5["Apply format"]
  v6["Return output format"]
  v7["Return error"]
  v1 -->|"Check validity"| v2
  v2 -->|"Return if invalid"| v7
  v2 -->|"Search if valid"| v3
  v3 -->|"Return if no code exists"| v7
  v3 -->|"Search if a code exists"| v4
  v4 -->|"Return if no size exists"| v7
  v4 -->|"Apply if matched"| v5
  v5 -->|"Return on failure"| v7
  v5 -->|"Record the returned format <br/>on success if a pointer is <br/>provided"| v6
```

If multiple codes match the exact size, a later code may overwrite an earlier one. If setFormat fails, it returns an error; on success, it records the applied format if an output pointer is provided, but does not recheck that format's size against the request. Both implementations still omit actual size calculations using cropping and subsampling. The provided sensor test checks that a 1024x768 request returns SBGGR10 and 4096x2160, but does not show an execution result or application of an explicit configuration.

## What should you check directly in the format list?

Even if sensor codes and path formats are listed, check whether usable sizes remain for each code.

```mermaid
flowchart TB
  v1["Path format enumeration"]
  v2["Fixed formats and existing <br/>limits"]
  v3["Filter known formats"]
  v4["Per-code size filter"]
  v5["Highest-depth default format"]
  v6["Empty sizes for code"]
  v7["All-code size filter"]
  v8["Empty combined list"]
  v9["Check actual device"]
  v1 -->|"Use if enumeration is empty"| v2
  v1 -->|"Filter if enumeration has <br/>results"| v3
  v3 -->|"Filter sizes when <br/>generating RAW"| v4
  v4 -->|"Leave the list empty if all <br/>sizes for the code are <br/>filtered out"| v6
  v4 -->|"Choose the highest bit <br/>depth as default"| v5
  v6 -->|"May select the format even <br/>if its size list is empty"| v5
  v3 -->|"Collect and filter sizes <br/>across all sensor codes"| v7
  v7 -->|"Leave the list empty if all <br/>sizes are filtered out"| v8
  v8 -->|"Check the boundary for the <br/>last-element reference"| v9
  v5 -->|"Check per-code sizes and <br/>application"| v9
  v2 -->|"Check fallback formats and <br/>application"| v9
```

If enumeration is empty, RkISP1 uses a fixed format list and existing resolution limits. Otherwise, it filters known formats and sizes for each sensor code and selects the RAW format with the highest bit depth as the default. A format may be selected as the default even if all sizes for its code were filtered out. Separately, if the combined and filtered sizes from all sensor codes are empty, the size filter references the last element, so a safe fallback has not been established. Check per-code sizes and actual application results on the target device, and consult the relevant enumeration implementation and kernel documentation for older kernels' resizer fallback values and removal conditions.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
