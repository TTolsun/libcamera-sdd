# Validating RAW formats and sizes for sensors and paths

Review copy

## Requested RAW size and sensor returned size

Even when a RAW size is requested, the stream size may change if the sensor returns a different size. The provided material does not establish which size the sensor will choose, so the returned size must be checked.

## Explicit sensor configuration and returned size validation

RAW path validation uses the size returned by the sensor as both the minimum and maximum stream size. The diagram shows how the returned size is handled with and without an explicit sensor configuration.

```mermaid
flowchart TB
  v1["RAW request"]
  v2["No explicit configuration"]
  v3["Explicit configuration"]
  v4["Query with bounded request"]
  v5["Query with explicit output <br/>size"]
  v6["Size returned without <br/>configuration"]
  v7["Size returned with <br/>configuration"]
  v8["Bound to returned size"]
  v9["Invalid"]
  v1 -->|"Branch if no configuration"| v2
  v1 -->|"Branch if configured"| v3
  v2 -->|"Query using selected code"| v4
  v3 -->|"Query using selected code"| v5
  v4 -->|"Sensor returns size"| v6
  v5 -->|"Sensor returns size"| v7
  v6 -->|"Use as minimum and maximum"| v8
  v7 -->|"Use if it matches the <br/>explicit output size"| v8
  v7 -->|"Return if it differs from <br/>the explicit output size"| v9
```

Without an explicit configuration, the sensor is queried using the selected code and the bounded stream request size. The stream can be adjusted to the returned size even if it differs from the original request.

With an explicit configuration, the sensor is queried using the selected code and specified output size. If the sensor returns a different size, validation returns Invalid without adjusting the stream.

## RAW candidates based on sensor sizes and path limits

RAW candidates are determined by both sensor supported sizes and path size limits. The diagram shows the criteria for fixed size candidates and the default RAW format, and when the size list can be empty.

```mermaid
flowchart TB
  v1["Video format enumeration"]
  v2["Known mappings and path <br/>limits"]
  v3["Empty enumeration defaults"]
  v4["Sizes by sensor code"]
  v5["Fixed size RAW candidates"]
  v6["Default RAW format"]
  v7["No sizes after filtering"]
  v8["Successful result not <br/>guaranteed"]
  v1 -->|"Collect known mappings if <br/>results exist"| v2
  v1 -->|"Use if enumeration is empty"| v3
  v3 -->|"Provide formats and limits"| v2
  v2 -->|"Provide matching RAW <br/>formats and maximum size"| v5
  v4 -->|"Add matching sizes within <br/>limits"| v5
  v2 -->|"Select by bit count of <br/>matching formats"| v6
  v4 -->|"Provide matching bus codes"| v6
  v4 -->|"Leave empty if sizes are <br/>filtered out for all codes"| v7
  v7 -->|"Access the last element of <br/>the empty list"| v8
```

The path enumerates video formats without specifying a sensor bus code. If enumeration returns results, it collects known mappings; otherwise, it uses predetermined formats and resolution limits. If sensor resolution filtering completes successfully, each size for a matching code becomes a fixed size RAW candidate when its width and height are each within the path maximum.

The default RAW format is the matching format with the highest bit count, but the code does not check whether a size within the limits was added for that code. If filtering leaves no sizes for any code, it accesses the last element of an empty list, so neither successful candidate generation nor an error return is guaranteed. No external condition preventing this was identified.

## Fallback resizer limits for older kernels

A change once removed the fixed limits and relied solely on driver queries, but it was reverted after assertion failures on older kernels. According to the record at the time, rkisp1 drivers before Linux 6.4 had no ioctl to query limits dynamically. The limits remained zero, and if the sensor size list was empty, a back() call in the next query failed.

The fix retained driver queries and restored fixed resizer limits as a fallback. Currently, an empty format enumeration triggers use of a fixed format list while preserving the size limits supplied to the constructor.

The record at the time explained that removing the fixed values was premature because Linux 6.1 was supported through December 2027. The current code retains a TODO to remove the fixed formats and sizes when long term support for kernels before 6.4 ends.

## Conditions for replacing unsupported RAW formats

Unsupported RAW formats are replaced or rejected depending on the explicit sensor configuration and available formats. The diagram compares the conditions for switching to another RAW format or NV12.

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
  v1 -->|"Branch if no configuration"| v2
  v1 -->|"Branch if configured"| v3
  v2 -->|"Branch if supported RAW <br/>exists"| v4
  v2 -->|"Branch if no supported RAW <br/>exists"| v5
  v4 -->|"May substitute a suitable <br/>format"| v8
  v5 -->|"May switch to NV12"| v9
  v3 -->|"Branch if a valid matching <br/>format exists"| v6
  v3 -->|"Branch if no valid matching <br/>format exists"| v7
  v6 -->|"May substitute"| v8
  v7 -->|"Return Invalid"| v10
```

Path validation checks the RAW codes supported by the sensor. Without an explicit configuration, it may substitute a suitable RAW format if a supported one exists, or switch to NV12 if none exists.

With an explicit configuration, validation must find a valid RAW format matching the specified bit depth; otherwise, it returns Invalid. Even after a format substitution, the configuration must pass the subsequent size check and V4L2 test.

## Path selection and sensor format query

Overall validation first tries available paths without adjustments, then retries with adjustments allowed if necessary. The diagram shows how the selected path's validation size is used to query the sensor format.

```mermaid
flowchart TB
  v1["Path validation"]
  v2["First attempt without <br/>adjustments"]
  v3["Retry with adjustments <br/>allowed"]
  v4["Selected path configuration"]
  v5["Accumulated validation size"]
  v6["Sensor format query"]
  v7["Sensor resolution fallback"]
  v8["Invalid"]
  v1 -->|"Try first"| v2
  v2 -->|"Retry if necessary"| v3
  v2 -->|"Select if conditions are met"| v4
  v3 -->|"Select if conditions are met"| v4
  v3 -->|"Return if all paths fail"| v8
  v4 -->|"Accumulate validation size"| v5
  v5 -->|"Use with code list and main <br/>path maximum size"| v6
  v6 -->|"Substitute if returned size <br/>is null"| v7
```

When using the dewarper, the first attempt does not reject a path solely because it is Adjusted; it also checks the dewarper output and buffer conditions. If all paths fail on the retry with adjustments allowed, validation returns Invalid.

After copying the successful configuration and connecting the stream, validation accumulates the path validation size. It queries the sensor format using that size, the code list, and the main path's maximum size, substituting the sensor resolution if the returned size is null. The complete chain by which the stored sensor format and validated stream configuration are ultimately applied to the remaining devices was not established.

## Media topology and sensor capabilities

To determine supported sensor sizes, distinguish media device link queries from sensor capability queries. The diagram shows how the sensor factory and sensor relate through a media entity.

```mermaid
flowchart TB
  v1["Media device"]
  v2["Media entity"]
  v3["Link"]
  v4["Sensor factory"]
  v5["Sensor"]
  v6["Sizes and formats by code"]
  v7["Control interface"]
  v1 -->|"Queries"| v2
  v1 -->|"Queries"| v3
  v4 -->|"May receive for sensor <br/>creation"| v2
  v4 -->|"May request creation"| v5
  v5 -->|"References"| v2
  v5 -->|"Provides"| v6
  v5 -->|"Provides"| v7
```

The media device queries entities and links. The sensor factory may receive a media entity and request sensor creation; the sensor references that entity and provides sizes and formats by code and a control interface.

A link alone therefore does not reveal the sensor's supported sizes. The declarations examined also do not establish the actual topology or sensor selection order.

## V4L2 format test and application

A V4L2 test does not change the device configuration, so the values returned after actual application must also be checked. The diagram compares what the test and application check and which errors they return.

```mermaid
flowchart TB
  v1["Path configuration"]
  v2["V4L2 test"]
  v3["Store first plane <br/>information"]
  v4["Test failure"]
  v5["Application succeeds"]
  v6["Application fails"]
  v7["Size and fourcc match"]
  v8["Size or fourcc differs"]
  v9["Configuration succeeds"]
  v10["-EINVAL"]
  v1 -->|"Request test"| v2
  v2 -->|"Store stride and frameSize <br/>on success"| v3
  v2 -->|"Return Invalid on failure"| v4
  v1 -->|"Request application and <br/>succeed"| v5
  v1 -->|"Return error if application <br/>fails"| v6
  v5 -->|"Branch if returned size and <br/>fourcc match"| v7
  v5 -->|"Branch if returned size or <br/>fourcc differs"| v8
  v7 -->|"Complete configuration"| v9
  v8 -->|"Return error"| v10
```

If the test fails, validation returns Invalid. If it succeeds, validation stores the first plane's stride and frameSize, but does not copy or compare a different returned size or fourcc with the stream configuration.

If actual application fails, it returns the corresponding error. Even if application succeeds, it returns -EINVAL if the returned size or fourcc differs from the request, but it does not compare every plane attribute. The next chapter explains how the active path's buffer count is passed to device preparation.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`6e24360d3fc9`](https://github.com/TTolsun/libcamera-sdd/commit/6e24360d3fc91cbeecb4f5cf432cd194bc098618) · [`4c30ed47f656`](https://github.com/TTolsun/libcamera-sdd/commit/4c30ed47f656d67b619470b9091ebf6661b8a778)

Automated checks only. Human review pending.
