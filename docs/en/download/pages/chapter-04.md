# Why is a RAW request validated at a different size?

Review copy

## The requested size can change

If the sensor returns a different size for a RAW request, the stream size can change too.

```mermaid
flowchart TB
  v1["RAW request"]
  v2["No explicit sensor <br/>configuration"]
  v3["Explicit sensor <br/>configuration"]
  v4["Clamped request size"]
  v5["Explicit output size"]
  v6["Sensor size without <br/>configuration"]
  v7["Sensor size with <br/>configuration"]
  v8["Clamp to returned size"]
  v9["Invalid"]
  v1 -->|"Branch if no configuration <br/>exists"| v2
  v1 -->|"Branch if a configuration <br/>exists"| v3
  v2 -->|"Use as the query size"| v4
  v3 -->|"Use as the query size"| v5
  v4 -->|"Query with the selected code"| v6
  v5 -->|"Query with the selected code"| v7
  v6 -->|"Use the returned size"| v8
  v7 -->|"Use if it matches the <br/>explicit output size"| v8
  v7 -->|"Return if it differs from <br/>the explicit output size"| v9
```

The requested size may seem fixed, but the path constrains the stream using the size returned by the sensor. With an explicit sensor configuration, a returned size that differs from the specified output size yields Invalid. The provided scope does not establish which size the sensor will select.

## What do the media device and sensor provide?

The media device queries entities and links, while the sensor provides sizes and formats by code and a control interface.

```mermaid
flowchart TB
  v1["Media device"]
  v2["Entities and links"]
  v3["Sensor factory"]
  v4["Sensor"]
  v5["Formats and controls"]
  v1 -->|"Queries"| v2
  v3 -->|"Receives an entity for <br/>creation"| v2
  v3 -->|"Requests creation"| v4
  v4 -->|"References the entity"| v2
  v4 -->|"Provides"| v5
```

The sensor factory can receive a media entity and request sensor creation. Conflating link discovery with querying sensor capabilities can lead to the mistaken assumption that a link alone reveals supported sizes. The declarations examined do not establish the actual topology or sensor selection order.

## Conditions for creating RAW candidates

If sensor resolution filtering completes normally, each sensor size for a matching code that does not exceed the path's maximum width and height becomes a fixed-size RAW candidate.

```mermaid
flowchart TB
  v1["Video format enumeration"]
  v2["Known mappings and path <br/>limits"]
  v3["Defaults for empty <br/>enumeration"]
  v4["Sensor sizes by code"]
  v5["Fixed-size RAW candidates"]
  v6["Default RAW format"]
  v7["No filtered sizes"]
  v8["Normal result not guaranteed"]
  v1 -->|"Collect known mappings if <br/>results exist"| v2
  v1 -->|"Use if enumeration is empty"| v3
  v3 -->|"Provide formats and limits"| v2
  v2 -->|"Provide matching RAW <br/>formats and maximum size"| v5
  v4 -->|"Add matching sizes within <br/>the limits"| v5
  v2 -->|"Select by matching format <br/>bit count"| v6
  v4 -->|"Provide matching bus codes"| v6
  v4 -->|"Leave empty if sizes are <br/>filtered out for all codes"| v7
  v7 -->|"Access the last element of <br/>an empty list"| v8
```

The path enumerates video formats without specifying a sensor bus code and uses predefined formats and resolution limits if the result is empty. It selects the matching format with the highest bit count as the default RAW format, but does not check whether a size within the limits was added for that code. If filtering leaves no sizes for any code, the code accesses the last element of an empty list, so neither successful candidate generation nor an error return is guaranteed. No external condition preventing this was identified.

## Why fixed resizer limits remain as a fallback

A change that removed fixed limits and relied solely on driver queries caused assertion failures on older kernels and was reverted. According to the record at the time, rkisp1 drivers before Linux 6.4 lacked an ioctl to query limits dynamically. The limits remained zero, leaving the sensor size list empty and causing a subsequent back() call to fail.

To address this, the fixed resizer limits were restored as a fallback while retaining driver queries. Currently, if format enumeration returns no results, the code uses a fixed format list and retains the size limits supplied to the constructor.

The record at the time said it was too early to remove the fixed values because Linux 6.1 was supported until December 2027. The current code still contains a TODO to remove the fixed formats and sizes when long-term support for kernels before 6.4 ends.

## Alternatives for unsupported RAW requests

Depending on the conditions, an unsupported RAW request may be replaced with another RAW format or NV12.

```mermaid
flowchart TB
  v1["Unsupported RAW request"]
  v2["No explicit configuration"]
  v3["Explicit configuration"]
  v4["Supported RAW format <br/>available"]
  v5["No supported RAW format"]
  v6["Valid RAW matching bit depth"]
  v7["No valid RAW matching bit <br/>depth"]
  v8["Alternative RAW format"]
  v9["NV12"]
  v10["Invalid"]
  v1 -->|"Branch if no configuration <br/>exists"| v2
  v1 -->|"Branch if a configuration <br/>exists"| v3
  v2 -->|"Branch if supported RAW <br/>exists"| v4
  v2 -->|"Branch if no supported RAW <br/>exists"| v5
  v4 -->|"May substitute a suitable <br/>format"| v8
  v5 -->|"May switch to NV12"| v9
  v3 -->|"Branch if a matching valid <br/>format exists"| v6
  v3 -->|"Branch if no matching valid <br/>format exists"| v7
  v6 -->|"May substitute"| v8
  v7 -->|"Return"| v10
```

Path validation checks the RAW codes supported by the sensor and, if an explicit sensor configuration exists, its bit depth. If no valid RAW format matching the explicit configuration is found, the result is Invalid. Even a substituted format must pass subsequent size checks and the V4L2 test.

## When the sensor returns a different size

RAW path validation uses the size returned by the sensor as both the minimum and maximum stream size.

```mermaid
flowchart TB
  v1["RAW request"]
  v2["No explicit configuration"]
  v3["Explicit configuration"]
  v4["Query with clamped request"]
  v5["Query with explicit output <br/>size"]
  v6["Returned size without <br/>configuration"]
  v7["Returned size with <br/>configuration"]
  v8["Clamp to returned size"]
  v9["Invalid"]
  v1 -->|"Branch if no configuration <br/>exists"| v2
  v1 -->|"Branch if a configuration <br/>exists"| v3
  v2 -->|"Query with the selected code"| v4
  v3 -->|"Query with the selected code"| v5
  v4 -->|"Sensor returns size"| v6
  v5 -->|"Sensor returns size"| v7
  v6 -->|"Use as minimum and maximum"| v8
  v7 -->|"Use if it matches the <br/>explicit output size"| v8
  v7 -->|"Return if it differs from <br/>the explicit output size"| v9
```

Without an explicit configuration, the query uses the clamped stream request size, so the stream can be adjusted to the returned size even if it differs from the original request. With an explicit configuration, the query uses the specified output size and returns Invalid if the returned size differs. Both cases use the sensor's returned size, but a mismatch with an explicit output size is handled separately.

## Overall configuration validation combines path results

Overall validation first tries available paths without adjustment, then permits adjustment if necessary.

```mermaid
flowchart TB
  v1["Path validation"]
  v2["First attempt without <br/>adjustment"]
  v3["Retry with adjustment"]
  v4["Selected path configuration"]
  v5["Accumulated validation size"]
  v6["Sensor format query"]
  v7["Fallback sensor resolution"]
  v8["Invalid"]
  v1 -->|"Try first"| v2
  v2 -->|"Retry if needed"| v3
  v2 -->|"Select if conditions are met"| v4
  v3 -->|"Select if conditions are met"| v4
  v3 -->|"Return if all paths fail"| v8
  v4 -->|"Accumulate validation sizes"| v5
  v5 -->|"Use the code list and main <br/>path maximum size together"| v6
  v6 -->|"Substitute if the returned <br/>size is null"| v7
```

When using the dewarper, validation does not reject a path solely because it is Adjusted on the first attempt; it checks the dewarper output and buffer conditions. It copies the successful configuration, connects the stream, accumulates path validation sizes, and queries the sensor format. The complete chain applying the stored sensor format and validated stream configuration to the remaining devices has not been confirmed.

## Do the tested and applied values match?

The V4L2 test does not change device settings, and the returned size and format must also be checked after actual application.

```mermaid
flowchart TB
  v1["Path configuration"]
  v2["V4L2 test"]
  v3["Save first plane information"]
  v4["Test failure"]
  v5["Application succeeded"]
  v6["Application failed"]
  v7["Size and fourcc match"]
  v8["Size or fourcc mismatch"]
  v9["Configuration succeeded"]
  v10["-EINVAL"]
  v1 -->|"Request a test"| v2
  v2 -->|"Save stride and frameSize <br/>on success"| v3
  v2 -->|"Return Invalid on failure"| v4
  v1 -->|"Request application and <br/>succeed"| v5
  v1 -->|"Return an error if <br/>application fails"| v6
  v5 -->|"Branch if returned size and <br/>fourcc match"| v7
  v5 -->|"Branch if returned size or <br/>fourcc differs"| v8
  v7 -->|"Complete configuration"| v9
  v8 -->|"Return an error"| v10
```

Even if the test returns a different size or fourcc, path validation saves the first plane's stride and size without copying the returned size or fourcc to the stream configuration or comparing them. After successful application, it returns -EINVAL if the returned size or fourcc differs, but does not compare every plane property. When checking a requested RAW size, inspect the returned size and fourcc, and see the next chapter for how the active path's buffer count is passed to device preparation.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

**Design records** · [`6e24360d3fc9`](https://github.com/TTolsun/libcamera-sdd/commit/6e24360d3fc91cbeecb4f5cf432cd194bc098618) · [`4c30ed47f656`](https://github.com/TTolsun/libcamera-sdd/commit/4c30ed47f656d67b619470b9091ebf6661b8a778)

Automated checks only. Human review pending.
