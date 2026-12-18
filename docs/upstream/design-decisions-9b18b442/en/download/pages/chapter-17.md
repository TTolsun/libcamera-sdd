# Why does the manual frame value differ after copying a completed exposure value?

Review copy

## Do the completed value and the next request refer to the same point in time?

Copying a completed frame's value into a manual request does not mean the same value was applied to a later frame.

```mermaid
flowchart TB
  v1["Completed frame value"]
  v2["Manual request"]
  v3["Transition preparation"]
  v4["Sensor application check"]
  v1 -->|"Copies as an explicit value"| v2
  v2 -->|"Determines per-frame values"| v3
  v3 -->|"Checks the applied result"| v4
```

For example, even if the completed value from N is specified in the manual request for N+3 and the device delay is assumed to be 2 frames, this material alone cannot establish the actual value at N+5. If the value is omitted, the common code copies the automatic value available when the transition frame is prepared, which may differ from the completed value at N. The delay test fragment compares control values but shows neither the device delay nor the execution result for this case.

## What changes when statistics are missing?

When empty input reaches common processing, it still handles frame length and completion metadata without calculating new automatic values.

```mermaid
flowchart TB
  v1["Platform statistics check"]
  v2["Mali statistics missing"]
  v3["Common processing input"]
  v4["Valid input"]
  v5["Empty input"]
  v6["Automatic state update"]
  v7["Completed frame context"]
  v8["Frame length processing"]
  v9["Completion metadata"]
  v1 -->|"Returns immediately if the <br/>pointer is missing on Mali"| v2
  v1 -->|"Passes input when common <br/>processing is reached"| v3
  v3 -->|"Uses valid statistics"| v4
  v3 -->|"Uses empty input if <br/>statistics are invalid"| v5
  v4 -->|"Uses input for automatic <br/>calculation"| v6
  v4 -->|"Processes after calculation"| v8
  v5 -->|"Processes without automatic <br/>calculation"| v8
  v7 -->|"Provides context for frame <br/>length calculation"| v8
  v8 -->|"Records metadata after <br/>processing"| v9
  v7 -->|"Provides per-frame values"| v9
```

Mali-C55 returns immediately if the statistics pointer is missing, but calls common processing with empty input if the parsed statistics are invalid. RkISP1 passes empty input if statistics are missing or either the exposure mean or histogram is missing. Automatic state updated from valid input contains values for later frames, while completion metadata comes from the context of the completed frame. Combining these responsibilities would obscure the distinction between the current result and the next calculated values.

## How does IPU3 pass brightness information?

IPU3 passes the green mean histogram and per-AWB-cell RGB values as separate inputs.

```mermaid
flowchart TB
  v1["Raw AWB cells"]
  v2["Green mean histogram"]
  v3["RGB cells"]
  v4["Candidate gain and channel <br/>limits"]
  v5["Selected AWB and Rec. 601"]
  v6["Common AGC"]
  v1 -->|"Integer-averages and <br/>accumulates the two greens"| v2
  v1 -->|"Stores RGB means"| v3
  v3 -->|"Clamps each channel to 255"| v4
  v4 -->|"Weights and normalizes"| v5
  v5 -->|"Provides a luminance <br/>estimate"| v6
  v2 -->|"Passes the histogram"| v6
```

The two green means in each cell are integer-averaged and added to the histogram. Luminance estimation applies candidate gain to each cell's RGB values, clamps each channel to 255, applies the selected automatic or manual AWB gains and Rec. 601 to the sums, and divides by the grid size and 255. Sensor exposure and gain are also passed, but null statistics are unsafe when cells are present, and whether an upstream caller can pass null and the buffer bounds have not been verified.

## Do Mali-C55 bins directly represent luminance?

Mali-C55 first decodes compressed color bins, then averages the greens and creates luminance bins.

```mermaid
flowchart TB
  v1["Collection configuration"]
  v2["Bayer plane selection"]
  v3["Compressed 16-bit bins"]
  v4["Decoded 32-bit bins"]
  v5["Integer green average"]
  v6["Rec. 601 integer bins"]
  v7["Validity check"]
  v8["Common AGC"]
  v1 -->|"Determines the plane layout"| v2
  v2 -->|"Selects bins by color"| v3
  v3 -->|"Decodes the bins"| v4
  v4 -->|"Averages the two greens"| v5
  v5 -->|"Calculates luminance with <br/>red and blue"| v6
  v6 -->|"Checks statistics validity"| v7
  v7 -->|"Passes input if valid"| v8
  v7 -->|"Passes empty input if <br/>invalid"| v8
```

The current configuration collects every third pixel horizontally and every pixel vertically, separating the four Bayer planes. It maps planes according to the Bayer order; different skip or offset values may change this mapping and channel population, and configuration fails for unsupported orders. For valid statistics, the estimate based on each color's full-quantile mean runs when the common mean luminance implementation calls the accessor. Collection settings and a weight of 1 for every zone are populated only for frame 0.

## What changes when manual values are omitted or specified?

If a value is omitted during a switch from automatic to manual, the automatic value at preparation time is copied. If it is omitted for an item already in manual mode, the existing manual value at request processing time is used.

```mermaid
flowchart TB
  v1["Individual mode and value <br/>request"]
  v2["Automatic allowed check"]
  v3["Automatic-to-manual <br/>transition check"]
  v4["Transition value check"]
  v5["Automatic value copy at <br/>preparation"]
  v6["Shared manual state"]
  v7["Current manual mode check"]
  v8["Explicit value check"]
  v9["Frame context at request <br/>processing"]
  v10["Prepared frame context"]
  v11["Completion metadata"]
  v1 -->|"Checks whether automatic <br/>mode is allowed"| v2
  v2 -->|"Checks for a transition if <br/>automatic mode is allowed"| v3
  v3 -->|"Checks the value on an <br/>automatic-to-manual <br/>transition"| v4
  v4 -->|"Copies at preparation if <br/>the value is omitted"| v5
  v5 -->|"Stores the automatic value"| v6
  v5 -->|"Copies the automatic value <br/>to the frame"| v10
  v2 -->|"Checks the current mode <br/>regardless of whether <br/>automatic mode is allowed"| v7
  v7 -->|"Checks for an explicit <br/>value in manual mode"| v8
  v8 -->|"Stores the value if present <br/>and retains it otherwise"| v6
  v6 -->|"Applies the manual value <br/>during request processing"| v9
  v9 -->|"Prepares the frame"| v10
  v10 -->|"Records per-frame values"| v11
```

Exposure and gain transitions are evaluated independently, and manual values are not stored for items in Auto mode. An explicit manual gain is stored directly in manual state. An explicit manual exposure is converted to a line count and stored, then clamped when placed in the frame during request processing. If automatic mode is not allowed and operation starts in manual mode, omitted items use their initial manual values. If a value is omitted during a transition, preparation copies the automatic value at that time directly into shared manual state and the transition frame. If a later manual request is processed from the queue before this copy, it may capture the existing manual value at that time in its own frame context, so results can depend on processing order. Whether completion metadata matches the values actually applied by the sensor must be checked separately, and AeEnable precedence and AeState cannot be determined from this code alone.

## What should you check when changing metering modes?

RkISP1 builds common AGC input from per-frame metering weights and two types of statistics, and estimates luminance when the common implementation calls the accessor.

```mermaid
flowchart TB
  v1["Metering configuration"]
  v2["Name and count check"]
  v3["Default matrix"]
  v4["Valid mode list"]
  v5["Per-frame mode"]
  v6["Weight lookup"]
  v7["Two-statistics check"]
  v8["Accessor and histogram"]
  v9["Common AGC"]
  v10["Luminance estimate"]
  v11["Empty common input"]
  v12["Automatic mode allowance"]
  v1 -->|"Checks names and counts"| v2
  v2 -->|"Creates a default if no <br/>valid modes exist"| v3
  v2 -->|"Stores valid modes"| v4
  v3 -->|"Provides the default mode"| v4
  v4 -->|"Provides modes for requests"| v5
  v5 -->|"Looks up weights during <br/>configuration or valid <br/>statistics processing"| v6
  v6 -->|"Provides weights if lookup <br/>succeeds and statistics are <br/>valid"| v8
  v5 -->|"Checks completed frame <br/>statistics"| v7
  v7 -->|"Builds input if both <br/>statistics are present"| v8
  v7 -->|"Passes empty input if <br/>either statistic is missing"| v11
  v8 -->|"Passes the accessor and <br/>histogram"| v9
  v11 -->|"Processes without automatic <br/>calculation"| v9
  v12 -->|"Forbids statistics input if <br/>automatic mode is not <br/>allowed"| v9
  v9 -->|"Estimates luminance when <br/>the mean luminance <br/>implementation calls the <br/>accessor"| v10
```

Unknown names and entries with incorrect weight counts are skipped. A matrix with all weights set to 1 is created only if no valid modes remain. The requested mode is not checked against the list in advance, so looking up its weights with at while populating the configuration or processing valid statistics may throw an exception if the mode is absent. When both statistics are present, the code passes an accessor containing cell means and weights, the histogram, sensor exposure and gain, quantization gain if applied, and active WDR constraints. When the mean luminance implementation calls the accessor, it applies candidate gain to cell means, clamps them to 255, and calculates a weighted mean. Checking the number of weights alone does not guarantee a nonzero sum. Automatic mode is not allowed for RAW, so statistics must not be supplied to common processing; doing so triggers the automatic-allowed assertion. How the upstream path ensures this has not been verified. An RGB combined histogram loses spatial information and must not be interpreted as an exact reconstruction of luminance.

## What should you check next on the device?

Match requests and completion metadata by frame number, and separately verify when sensor controls take effect.

```mermaid
flowchart TB
  v1["Request modes and values"]
  v2["Sensor control code"]
  v3["Completed frame metadata"]
  v4["Device delay comparison"]
  v1 -->|"Checks sensor conversion"| v2
  v2 -->|"Records when controls take <br/>effect"| v4
  v3 -->|"Compares per-frame results"| v4
  v1 -->|"Compares individual modes <br/>and values"| v3
```

Gain codes and multipliers are converted using the sensor helper's model, and quantization may cause the requested and actual multipliers to differ. The supplied RPi code shows only automatic switching for all channels and the passing of fixed values for valid channels, so neither the meaning of 0 nor the difference from Android AE lock can be determined. Next, record requests, sensor controls, and completed frames together on the device, and compare individual modes, exposure, gain, and delay.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
