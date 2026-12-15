# Are frames without a histogram still processed for automatic exposure?

Review copy

## Processing is called even without statistics

Frames without a histogram still undergo automatic exposure processing.

```mermaid
flowchart TB
  v1["Frame statistics"]
  v2["Both statistics present"]
  v3["Missing statistics or <br/>pointer"]
  v4["Common processing with <br/>measurement arguments"]
  v5["Common processing without <br/>optional measurement <br/>arguments"]
  v1 -->|"Applies when both AEC and <br/>histogram statistics are <br/>present"| v2
  v1 -->|"Applies when either <br/>statistic or a pointer is <br/>missing"| v3
  v2 -->|"Passes measurements and <br/>frame sensor values"| v4
  v3 -->|"Calls processing without <br/>optional measurement <br/>arguments"| v5
```

You might expect processing to be skipped when statistics are missing, but rkisp1 calls common processing without optional measurement arguments and records metering mode metadata. When both statistics are present, it constructs inputs from the measurements and frame sensor values. If any RAW stream is present, no statistics buffer is provided and the flag indicating whether automatic operation is allowed is passed as false, but what common processing updates internally in that case has not been verified.

## The roles of common processing and measurement

Common AGC provides the processing interface, and rkisp1 constructs inputs from hardware measurements.

```mermaid
flowchart TB
  v1["Common AGC"]
  v2["rkisp1 measurements"]
  v3["IPU3 measurements"]
  v4["Common processing inputs"]
  v1 -->|"Provides the input interface"| v4
  v2 -->|"Constructs inputs including <br/>the AEC mean and histogram <br/>when both statistics are <br/>present"| v4
  v3 -->|"Constructs inputs from AWB <br/>grid statistics"| v4
```

Common AGC provides configuration, request, preparation, and processing interfaces and state types, while rkisp1 configures measurement windows and weights. Treating these responsibilities as one makes it hard to explain why IPU3, which uses the same interface, constructs inputs from different statistics. This division works when each hardware platform can produce inputs for the interface, but a shared interface does not guarantee identical measurement results.

## Which frame's mode is used?

When both statistics are present, weights are selected using the mode recorded for that frame, even if the currently active metering mode has changed.

```mermaid
flowchart TB
  v1["Session constraints"]
  v2["Current active state"]
  v3["Frame state"]
  v4["Frame metering weights"]
  v5["Common processing"]
  v6["Gain with compression"]
  v7["Gain without compression"]
  v1 -->|"Provides sensor and frame <br/>duration constraints and <br/>whether automatic operation <br/>is allowed"| v5
  v2 -->|"Records the active metering <br/>mode during request <br/>processing"| v3
  v3 -->|"Selects weights using the <br/>recorded mode when both <br/>statistics are present"| v4
  v4 -->|"Includes weights in <br/>measurement inputs when <br/>both statistics are present"| v5
  v3 -->|"Provides frame sensor <br/>exposure when both <br/>statistics are present"| v5
  v3 -->|"Multiplies sensor gain by <br/>frame quantization gain <br/>when compression is enabled"| v6
  v3 -->|"Uses sensor gain when <br/>compression is disabled"| v7
  v6 -->|"Passes the combined gain <br/>when both statistics are <br/>present"| v5
  v7 -->|"Passes sensor gain when <br/>both statistics are present"| v5
  v2 -->|"Provides additional <br/>constraints when both <br/>statistics are present and <br/>WDR is not off"| v5
```

Even if the active mode changes after a metering mode is recorded for a frame, that frame's statistics use the weights for the recorded mode. If the request has no mode, the existing active mode is recorded. The session holds sensor and frame duration constraints and whether automatic operation is allowed, the active state holds current settings, and the frame state holds values for individual frames. This separation supports interpreting measurements when the supplied sensor values match the frame, but additional WDR constraints are selected from the active WDR state at processing time.

## Sensor gain conversion boundary

When a sensor helper is available, it converts the input gain code to a gain and the output gain to a code for sensor control.

```mermaid
flowchart TB
  v1["Input sensor gain code"]
  v2["Frame sensor gain"]
  v3["Output frame gain"]
  v4["Output sensor gain code"]
  v1 -->|"Converts using gain when a <br/>helper is available"| v2
  v1 -->|"Uses the value unchanged in <br/>the common function when no <br/>helper is available"| v2
  v3 -->|"Converts using gainCode <br/>when a helper is available"| v4
  v3 -->|"Converts to uint32#95;t in the <br/>common function when no <br/>helper is available"| v4
```

If sensor helper creation fails, rkisp1 returns -ENODEV during initialization. Conversion without a helper is a fallback path in the common function. Exposure is passed as an integer, and the output control list also includes vertical blanking, but input extraction does not read it. Sensor-specific conversion formulas and round-trip accuracy have not been verified. Check sensor control delays and the application path directly to determine whether values passed to a frame match the values actually applied, then see the next chapter for how buffers and requests are connected in different usage environments.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.
