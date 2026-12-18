# Why configuration fails at an intermediate pad after finding a path

Review copy

## Does finding a path complete configuration?

Even after finding a path from the sensor to the crossbar switch, you must configure the intermediate links and pad formats separately.

```mermaid
flowchart TB
  v1["Sensor"]
  v2["Path search"]
  v3["Selected path"]
  v4["Link activation"]
  v5["Pad format configuration"]
  v1 -->|"Provides the starting point"| v2
  v2 -->|"Records the path if found"| v3
  v3 -->|"Uses it in separate <br/>configuration"| v4
  v4 -->|"Proceeds through sensor <br/>configuration after success"| v5
```

The search records a path without checking whether its links are currently active. Treating search and activation as a single responsibility cannot explain finding a path with inactive links and then failing to activate them.

## Which source pads become candidates?

If active routes connected to an intermediate entity's entry sink have valid source pads, only those pads become candidates.

```mermaid
flowchart TB
  v1["Intermediate sink reached"]
  v2["Active route lookup"]
  v3["Valid results found"]
  v4["Matching source pads"]
  v5["Empty result"]
  v6["All source pads"]
  v7["Downstream link search"]
  v1 -->|"Queries active routes"| v2
  v2 -->|"Checks the results"| v3
  v3 -->|"Restricts candidates if <br/>found"| v4
  v2 -->|"Checks for an empty result"| v5
  v5 -->|"Selects all if empty"| v6
  v4 -->|"Searches for connections"| v7
  v6 -->|"Searches for connections"| v7
```

The search treats the result as empty and examines all source pads not only when there are no active routes, but also when it cannot open the device or read routes, or when a route's source pad is invalid. The starting point has no entry sink, so it uses the same fallback. The search returns an error if it cannot find the target.

## Who enables the selected links, and how are failures handled?

The ISI configuration caller requests activation of the path's links, skipping those already enabled and enabling the rest.

```mermaid
flowchart TB
  v1["Path links"]
  v2["Active state check"]
  v3["Already active"]
  v4["Inactive link"]
  v5["Activation request"]
  v6["Next link"]
  v7["Return error"]
  v1 -->|"Checks the state"| v2
  v2 -->|"Branches if active"| v3
  v3 -->|"Proceeds without a request"| v6
  v2 -->|"Branches if inactive"| v4
  v4 -->|"Requests activation"| v5
  v5 -->|"Proceeds on success"| v6
  v5 -->|"Returns a negative error"| v7
```

If the request fails, the link object returns the error without updating its flags, and the loop does not undo links enabled earlier. The provided scope does not show whether cleanup occurs elsewhere afterward.

## What happens if an intermediate sink's format differs?

Even if sink configuration succeeds, a returned code or size that differs from the preceding source causes an error. A difference in color space alone passes this comparison.

```mermaid
flowchart TB
  v1["Source format"]
  v2["Sink format request"]
  v3["Configuration result check"]
  v4["Return configuration error"]
  v5["Code and size comparison"]
  v6["Mismatch error"]
  v7["Next link after match"]
  v8["Read intermediate source"]
  v1 -->|"Copies the format and <br/>requests it"| v2
  v2 -->|"Checks the result"| v3
  v3 -->|"Returns a negative result"| v4
  v3 -->|"Compares on success"| v5
  v5 -->|"Returns an error on mismatch"| v6
  v5 -->|"Proceeds on match"| v7
  v7 -->|"Reads the next source"| v8
```

After the sensor, the code rereads each intermediate entity's source pad format, so it does not assume that the preceding sink format is identical to the next source format. On success, the configuration accessor updates its argument with the format returned by the driver. However, the provided material lacks the relevant overload declaration and body, so it cannot confirm whether a pad-number call is converted to stream 0 and the active format.

## What should you check after an error?

The visible error paths do not restore previously configured links and formats, so check the actual device state before retrying.

In particular, if sink configuration succeeds but the subsequent code or size comparison fails, no action to undo that configuration is visible. The provided VIMC test checks link flags and adjusted sizes, but it does not verify the state after this failure or differences in color space. Check whether recovery occurs on your device and in higher-level error handling.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
