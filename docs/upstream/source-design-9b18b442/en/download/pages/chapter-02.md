# Why requesting two streams can leave one stream or cause configuration to fail

Review copy

## Why isn't a two-stream request applied as requested?

Even if you request two streams and a 10-bit sensor configuration, only one stream remains when there is one path, and sensor configuration may fail later.

```mermaid
flowchart TB
  v1["Two-stream request"]
  v2["Empty list check"]
  v3["Sensor configuration <br/>presence check"]
  v4["Configuration validity and <br/>bit depth check"]
  v5["Return Invalid"]
  v6["Adjustment to path count"]
  v7["Subsequent configuration <br/>and link initialization"]
  v8["Configuration presence check"]
  v9["Direct format application"]
  v10["Explicit configuration <br/>application"]
  v11["CameraSensorRaw support <br/>check"]
  v12["Return configuration error"]
  v1 -->|"Check"| v2
  v2 -->|"Return if empty"| v5
  v2 -->|"Proceed if not empty"| v3
  v3 -->|"Check if a configuration <br/>exists"| v4
  v3 -->|"Proceed if no configuration <br/>exists"| v6
  v4 -->|"Return if invalid or the <br/>bit depth is not allowed"| v5
  v4 -->|"Proceed if both checks pass"| v6
  v6 -->|"Can be applied separately <br/>after validation passes"| v7
  v7 -->|"If link initialization <br/>succeeds, check for a <br/>configuration"| v8
  v8 -->|"Call if no configuration <br/>exists"| v9
  v8 -->|"Call if a configuration <br/>exists"| v10
  v10 -->|"If the sensor is <br/>CameraSensorRaw, check <br/>support"| v11
  v11 -->|"Return if the bit depth or <br/>output size is unsupported"| v12
```

An empty stream configuration is Invalid. If an explicit sensor configuration is present, it must pass both basic validity checks and the 8, 10, or 12-bit restriction before proceeding to the stream count limit. Trimming excess streams sets the status at this stage to Adjusted. For example, if the first stream is a processed image stream and a valid 10-bit configuration is requested, RkISP1 with one path trims the second stream. During a separate application step later, configuration may fail if the sensor is CameraSensorRaw and does not support a code for that bit depth or the exact output size.

## Do two paths preserve both streams?

With two paths, the count limit alone does not reduce two streams, but the first stream's type and path compatibility still matter.

```mermaid
flowchart TB
  v1["Stream count limit passed"]
  v2["First stream type check"]
  v3["Keep one RAW stream"]
  v4["Remove remaining RAW streams"]
  v5["Remaining stream count check"]
  v6["First stream compatibility <br/>check on both paths"]
  v7["Evaluate the second stream <br/>first"]
  v8["Evaluate in original order"]
  v1 -->|"Proceed"| v2
  v2 -->|"Reduce to one if the first <br/>stream is RAW"| v3
  v2 -->|"Remove remaining RAW <br/>streams if the first stream <br/>is a processed image stream"| v4
  v4 -->|"Proceed"| v5
  v5 -->|"Check if two remain"| v6
  v6 -->|"Change the order if valid <br/>on both without changes"| v7
  v6 -->|"Keep the order if either <br/>requires changes or is <br/>invalid"| v8
```

If the first stream is RAW, only one stream remains. If it is a processed image stream, the remaining RAW entries are removed. If two processed image streams remain and the first is valid on both paths without changes, evaluation starts with the second stream. Path checks use copies of the configuration, and the supplied excerpt alone does not establish the final path assignment or validation result.

## What does the sensor check again after validation?

If the sensor is CameraSensorRaw, it rechecks the supported bit depth and exact output size when applying an explicit configuration.

```mermaid
flowchart TB
  v1["RkISP1 link initialization"]
  v2["Sensor configuration <br/>presence check"]
  v3["Explicit configuration <br/>application"]
  v4["Direct format application"]
  v5["Sensor return value check"]
  v6["Internal pipeline <br/>configuration"]
  v7["Return error"]
  v1 -->|"Proceed on success"| v2
  v1 -->|"Return on failure"| v7
  v2 -->|"Call if a configuration <br/>exists"| v3
  v2 -->|"Call if no configuration <br/>exists"| v4
  v3 -->|"Pass the result"| v5
  v4 -->|"Pass the result"| v5
  v5 -->|"Proceed if nonnegative"| v6
  v5 -->|"Return if negative"| v7
```

CameraSensorRaw validates the configuration, finds a code with the matching bit depth and an exact output size, and then applies the format. Applying the format itself can fail even if a supported code and size exist. On success, if an output pointer is provided, it returns the format actually applied. Size selection currently considers only the output size. Treating path compatibility and sensor support as one check cannot explain cases where a path is compatible but the sensor lacks the requested size. Check other sensor implementations for their configuration requirements.

## Do other pipelines apply configuration in the same order?

Raspberry Pi configuration starts separately and cleans up buffers and external stream state before configuring the sensor.

```mermaid
flowchart TB
  v1["Raspberry Pi configuration <br/>start"]
  v2["Buffer and flag cleanup"]
  v3["Sensor configuration <br/>presence check"]
  v4["Explicit configuration <br/>application"]
  v5["Direct format application"]
  v6["Sensor return value check"]
  v7["Platform configuration and <br/>result check"]
  v8["IPA configuration"]
  v9["Return error"]
  v1 -->|"Clean up"| v2
  v2 -->|"Proceed"| v3
  v3 -->|"Call if a configuration <br/>exists"| v4
  v3 -->|"Call if no configuration <br/>exists"| v5
  v4 -->|"Pass the return value"| v6
  v5 -->|"Pass the return value"| v6
  v6 -->|"Proceed if zero"| v7
  v6 -->|"Return if nonzero"| v9
  v7 -->|"Proceed on success"| v8
  v7 -->|"Return on failure"| v9
```

Even if sensor configuration fails, buffer release and flag initialization have already run. IPA configuration proceeds only if both sensor configuration and platform configuration succeed, and this implementation checks for a nonzero return value from the sensor call. RkISP1 treats only negative values from that call as errors. To predict the result on an actual device, check the sensor implementation and whether it supports the requested bit depth and output size.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
