# Validating RAW formats and sizes for sensors and paths

Review copy

## Requested RAW size and sensor-returned size

You might expect a requested RAW size to remain unchanged, but the stream size can change if the sensor returns a different size. The available information does not establish which size the sensor will choose.

## Explicit sensor configuration and returned size validation

RAW path validation uses the size returned by the sensor as both the minimum and maximum stream size.

```mermaid
flowchart TB
  v1["RAW request"]
  v2["No explicit configuration"]
  v3["Explicit configuration"]
  v4["Query with constrained <br/>request"]
  v5["Query with explicit output <br/>size"]
  v6["Returned size without <br/>configuration"]
  v7["Returned size with <br/>configuration"]
  v8["Constrain to returned size"]
  v9["Invalid"]
  v1 -->|"Branch if no configuration <br/>exists"| v2
  v1 -->|"Branch if a configuration <br/>exists"| v3
  v2 -->|"Query using the selected <br/>code"| v4
  v3 -->|"Query using the selected <br/>code"| v5
  v4 -->|"Sensor returns size"| v6
  v5 -->|"Sensor returns size"| v7
  v6 -->|"Use as minimum and maximum"| v8
  v7 -->|"Use if it matches the <br/>explicit output size"| v8
  v7 -->|"Return Invalid if it <br/>differs from the explicit <br/>output size"| v9
```

Without an explicit configuration, the query uses the constrained stream request size, so the stream can be adjusted to the returned size even if it differs from the original request. With an explicit configuration, the query uses the specified output size and returns Invalid if the result differs. Both cases use the sensor-returned size as the basis, but a mismatch with an explicit output size is handled separately.

## Media topology and sensor capabilities

The media device enumerates entities and links, while the sensor provides sizes and formats by code and a control interface.

```mermaid
flowchart TB
  v1["Media device"]
  v2["Entities and links"]
  v3["Sensor factory"]
  v4["Sensor"]
  v5["Formats and controls"]
  v1 -->|"Enumerates"| v2
  v3 -->|"Accepts an entity for <br/>creation"| v2
  v3 -->|"Requests creation"| v4
  v4 -->|"References an entity"| v2
  v4 -->|"Provides"| v5
```

The sensor factory can accept a media entity and request sensor creation. Conflating link discovery with querying sensor capabilities can lead to the mistaken assumption that a link alone reveals supported sizes. The confirmed declarations do not establish the actual topology or sensor selection order.

## RAW candidates based on sensor sizes and path limits

If the sensor resolution filter completes normally, each sensor size for a matching code whose width and height do not exceed the path's respective maximum width and height becomes a fixed-size RAW candidate.

```mermaid
flowchart TB
  v1["Video format enumeration"]
  v2["Known mappings and path <br/>limits"]
  v3["Defaults for empty <br/>enumeration"]
  v4["Sensor sizes by code"]
  v5["Fixed-size RAW candidates"]
  v6["Default RAW format"]
  v7["No sizes remain after <br/>filtering"]
  v8["Normal result not guaranteed"]
  v1 -->|"Collect known mappings if <br/>results exist"| v2
  v1 -->|"Use defaults if results are <br/>empty"| v3
  v3 -->|"Provide formats and limits"| v2
  v2 -->|"Provide matching RAW <br/>formats and maximum size"| v5
  v4 -->|"Add matching sizes within <br/>limits"| v5
  v2 -->|"Select by matching format <br/>bit count"| v6
  v4 -->|"Provide matching bus codes"| v6
  v4 -->|"Leave empty if sizes for <br/>all codes are filtered out"| v7
  v7 -->|"Access the last element of <br/>the empty list"| v8
```

The path enumerates video formats without specifying a sensor bus code and uses predetermined formats and resolution limits if the result is empty. It selects the matching format with the highest bit count as the default RAW format, but does not check whether any sizes within the limits were added for that code. If filtering leaves no sizes for any code, it accesses the last element of an empty list, so neither normal candidate generation nor an error return is guaranteed. No external condition preventing this was identified.

## Fallback resizer limits for older kernels

A change that removed fixed limits and relied solely on driver queries was reverted after causing an assertion failure on older kernels. According to the record at the time, rkisp1 drivers before Linux 6.4 had no ioctl to query limits dynamically. With the limits remaining at zero, if the sensor size list was empty, the back() call in the next query failed.

To address this, fixed resizer limits were restored as a fallback while retaining driver queries. Currently, if format enumeration returns no results, the code uses a fixed format list and retains the size limits supplied to the constructor.

The record at the time explained that removing the fixed values was premature because Linux 6.1 would be supported through December 2027. The current code still has a TODO to remove the fixed formats and sizes when long-term support for kernels before 6.4 ends.

## Fallback conditions for unsupported RAW formats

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
  v8["Replacement RAW format"]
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
  v7 -->|"Return Invalid"| v10
```

Path validation checks the RAW codes supported by the sensor and, if an explicit sensor configuration exists, its bit depth. If it cannot find a valid RAW format matching the explicit configuration, it returns Invalid. Even if a format is substituted, it must still pass the subsequent size check and V4L2 test.

## Path selection and sensor format query

Overall validation first tries available paths without adjustment, then permits adjustment if needed.

```mermaid
flowchart TB
  v1["Path validation"]
  v2["First attempt without <br/>adjustment"]
  v3["Retry with adjustment"]
  v4["Selected path configuration"]
  v5["Accumulated validation size"]
  v6["Sensor format query"]
  v7["Sensor resolution fallback"]
  v8["Invalid"]
  v1 -->|"Try first"| v2
  v2 -->|"Retry if needed"| v3
  v2 -->|"Select if conditions are met"| v4
  v3 -->|"Select if conditions are met"| v4
  v3 -->|"Return Invalid if all paths <br/>fail"| v8
  v4 -->|"Accumulate validation sizes"| v5
  v5 -->|"Use the code list and main <br/>path maximum size together"| v6
  v6 -->|"Use fallback if the <br/>returned size is null"| v7
```

When using the dewarper, the first attempt does not reject a path solely because it is Adjusted; it checks the dewarper output and buffer conditions. After copying successful configurations and connecting streams, validation accumulates the path validation sizes and queries the sensor format. The complete chain that ultimately applies the stored sensor format and validated stream configurations to the remaining devices has not been confirmed.

## Comparing V4L2 format tests and actual application

A V4L2 test does not change device settings, and the returned size and format must also be checked after actual application.

```mermaid
flowchart TB
  v1["Path configuration"]
  v2["V4L2 test"]
  v3["Store first plane <br/>information"]
  v4["Test failure"]
  v5["Application succeeded"]
  v6["Application failed"]
  v7["Size and fourcc match"]
  v8["Size or fourcc mismatch"]
  v9["Configuration succeeded"]
  v10["-EINVAL"]
  v1 -->|"Request a test"| v2
  v2 -->|"Store stride and frameSize <br/>on success"| v3
  v2 -->|"Return Invalid on failure"| v4
  v1 -->|"Request actual application <br/>and succeed"| v5
  v1 -->|"Return an error if <br/>application fails"| v6
  v5 -->|"Branch if returned size and <br/>fourcc match"| v7
  v5 -->|"Branch if returned size or <br/>fourcc differs"| v8
  v7 -->|"Complete configuration"| v9
  v8 -->|"Return an error"| v10
```

Even if the test returns a different size or fourcc, path validation stores the first plane's stride and size without copying the returned size or fourcc to the stream configuration or comparing them. If the returned size or fourcc differs after actual application succeeds, it returns -EINVAL, but it does not compare every plane property. When checking a requested RAW size, inspect the returned size and fourcc, and see the next chapter for how the active path's buffer count is passed to device preparation.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`6e24360d3fc9`](https://github.com/TTolsun/libcamera-sdd/commit/6e24360d3fc91cbeecb4f5cf432cd194bc098618) · [`4c30ed47f656`](https://github.com/TTolsun/libcamera-sdd/commit/4c30ed47f656d67b619470b9091ebf6661b8a778)

Automated checks only. Human review pending.
