# Why is a different size validated when I request a RAW size?

Review copy

## The requested size can change

If the sensor returns a different size from the requested RAW size, the stream size can change too.

```mermaid
flowchart TB
  v1["RAW request"]
  v2["No explicit sensor <br/>configuration"]
  v3["Explicit sensor <br/>configuration"]
  v4["Constrained request size"]
  v5["Explicit output size"]
  v6["Size returned by sensor <br/>without configuration"]
  v7["Size returned by sensor <br/>with configuration"]
  v8["Constrained to returned size"]
  v9["Invalid"]
  v1 -->|"Branches if there is no <br/>configuration"| v2
  v1 -->|"Branches if there is a <br/>configuration"| v3
  v2 -->|"Uses as the query size"| v4
  v3 -->|"Uses as the query size"| v5
  v4 -->|"Queries with the selected <br/>code"| v6
  v5 -->|"Queries with the selected <br/>code"| v7
  v6 -->|"Uses the returned size"| v8
  v7 -->|"Uses it if it matches the <br/>explicit output size"| v8
  v7 -->|"Returns if it differs from <br/>the explicit output size"| v9
```

The requested size might seem fixed, but the path constrains the stream based on the size returned by the sensor. With an explicit sensor configuration, the result is Invalid if the returned size differs from the specified output size. The provided information does not establish which size the sensor will select.

## What do the media device and sensor provide?

The media device looks up entities and links, while the sensor provides sizes and formats by code and control interfaces.

```mermaid
flowchart TB
  v1["Media device"]
  v2["Entities and links"]
  v3["Sensor factory"]
  v4["Sensor"]
  v5["Formats and controls"]
  v1 -->|"Looks up"| v2
  v3 -->|"Receives an entity for <br/>creation"| v2
  v3 -->|"Requests creation"| v4
  v4 -->|"References the entity"| v2
  v4 -->|"Provides"| v5
```

The sensor factory can receive a media entity and request sensor creation. Treating link discovery and sensor capability queries as one operation can lead to the mistaken assumption that a link alone reveals supported sizes. The declarations examined do not establish the actual topology or sensor selection order.

## Conditions for creating RAW candidates

If sensor resolution filtering completes normally, each size for a matching code that does not exceed the path's maximum width and height becomes a fixed-size RAW candidate.

```mermaid
flowchart TB
  v1["Video format enumeration"]
  v2["Known mappings and path <br/>limits"]
  v3["Defaults for empty <br/>enumeration"]
  v4["Sizes by sensor code"]
  v5["Fixed-size RAW candidates"]
  v6["Default RAW format"]
  v7["No filtered sizes"]
  v8["Normal outcome not <br/>guaranteed"]
  v1 -->|"Collects known mappings if <br/>results exist"| v2
  v1 -->|"Uses defaults if results <br/>are empty"| v3
  v3 -->|"Provides formats and limits"| v2
  v2 -->|"Provides matching RAW <br/>formats and maximum size"| v5
  v4 -->|"Adds matching sizes within <br/>the limits"| v5
  v2 -->|"Selects by the bit count of <br/>matching formats"| v6
  v4 -->|"Provides matching bus codes"| v6
  v4 -->|"Leaves the list empty if <br/>sizes are filtered out for <br/>every code"| v7
  v7 -->|"Accesses the last element <br/>of an empty list"| v8
```

The path enumerates video formats without specifying a sensor bus code and uses predefined formats and resolution limits if the results are empty. It selects the matching format with the highest bit count as the default RAW format, but does not check whether any size within the limits was added for that code. If no sizes remain after filtering across all codes, it accesses the last element of an empty list, so neither normal candidate creation nor an error return is guaranteed. No external condition preventing this was identified.

## Alternatives for unsupported RAW requests

Depending on the conditions, an unsupported RAW request may be replaced with another RAW format or NV12.

```mermaid
flowchart TB
  v1["Unsupported RAW request"]
  v2["No explicit configuration"]
  v3["Explicit configuration"]
  v4["Supported RAW format <br/>available"]
  v5["No supported RAW format"]
  v6["Valid RAW format matching <br/>bit depth"]
  v7["No valid RAW format <br/>matching bit depth"]
  v8["Alternative RAW format"]
  v9["NV12"]
  v10["Invalid"]
  v1 -->|"Branches if there is no <br/>configuration"| v2
  v1 -->|"Branches if there is a <br/>configuration"| v3
  v2 -->|"Branches if a supported RAW <br/>format exists"| v4
  v2 -->|"Branches if no supported <br/>RAW format exists"| v5
  v4 -->|"May substitute a suitable <br/>format"| v8
  v5 -->|"May switch to NV12"| v9
  v3 -->|"Branches if a matching <br/>valid format exists"| v6
  v3 -->|"Branches if no matching <br/>valid format exists"| v7
  v6 -->|"May substitute the format"| v8
  v7 -->|"Returns"| v10
```

Path validation checks the RAW codes supported by the sensor and, if an explicit sensor configuration exists, its bit depth. If it cannot find a valid RAW format matching the explicit configuration, the result is Invalid. Even if it substitutes a format, the result must still pass the subsequent size check and V4L2 test.

## When the sensor returns a different size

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
  v8["Constrained to returned size"]
  v9["Invalid"]
  v1 -->|"Branches if there is no <br/>configuration"| v2
  v1 -->|"Branches if there is a <br/>configuration"| v3
  v2 -->|"Queries with the selected <br/>code"| v4
  v3 -->|"Queries with the selected <br/>code"| v5
  v4 -->|"Sensor returns size"| v6
  v5 -->|"Sensor returns size"| v7
  v6 -->|"Uses as minimum and maximum"| v8
  v7 -->|"Uses it if it matches the <br/>explicit output size"| v8
  v7 -->|"Returns if it differs from <br/>the explicit output size"| v9
```

Without an explicit configuration, the query uses the constrained stream request size, so the stream can be adjusted to the returned size even if it differs from the original request. With an explicit configuration, the query uses the specified output size and returns Invalid if the result differs. Both cases use the sensor's returned size as the basis, but a mismatch with the explicit output size is handled separately.

## Overall validation combines path results

Overall validation first tries available paths without adjustment, then allows adjustment if needed.

```mermaid
flowchart TB
  v1["Path validation"]
  v2["First attempt without <br/>adjustment"]
  v3["Retry with adjustment <br/>allowed"]
  v4["Selected path configuration"]
  v5["Accumulated validation size"]
  v6["Sensor format query"]
  v7["Sensor resolution fallback"]
  v8["Invalid"]
  v1 -->|"Tries first"| v2
  v2 -->|"Retries if needed"| v3
  v2 -->|"Selects if conditions are <br/>met"| v4
  v3 -->|"Selects if conditions are <br/>met"| v4
  v3 -->|"Returns if all paths fail"| v8
  v4 -->|"Accumulates validation sizes"| v5
  v5 -->|"Uses the code list and main <br/>path maximum size together"| v6
  v6 -->|"Substitutes if the returned <br/>size is null"| v7
```

When using the dewarper, the first attempt does not reject a path solely because its result is Adjusted; it checks the dewarper output and buffer conditions. After copying a successful configuration and connecting the stream, it accumulates path validation sizes and queries the sensor format. The complete chain that ultimately applies the saved sensor format and validated stream configuration to the remaining devices has not been confirmed.

## Do the tested and applied values match?

A V4L2 test does not change the device configuration, and the returned size and format must also be checked after actual application.

```mermaid
flowchart TB
  v1["Path configuration"]
  v2["V4L2 test"]
  v3["Save first plane information"]
  v4["Test failure"]
  v5["Application succeeds"]
  v6["Application fails"]
  v7["Size and fourcc match"]
  v8["Size or fourcc differs"]
  v9["Configuration succeeds"]
  v10["-EINVAL"]
  v1 -->|"Requests a test"| v2
  v2 -->|"Saves stride and frameSize <br/>on success"| v3
  v2 -->|"Returns Invalid on failure"| v4
  v1 -->|"Requests application and <br/>succeeds"| v5
  v1 -->|"Returns an error if <br/>application fails"| v6
  v5 -->|"Branches if returned size <br/>and fourcc match"| v7
  v5 -->|"Branches if returned size <br/>or fourcc differs"| v8
  v7 -->|"Completes configuration"| v9
  v8 -->|"Returns an error"| v10
```

Even if the test returns a different size or fourcc, path validation neither copies those values into the stream configuration nor compares them; it saves the first plane's stride and size. After actual application succeeds, it returns -EINVAL if the returned size or fourcc differs, but it does not compare every plane attribute. When checking the requested RAW size, inspect the returned size and fourcc. The next chapter explains how the active path's buffer count is passed to device preparation.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.
