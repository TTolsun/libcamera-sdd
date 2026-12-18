# Why is the camera missing from the list when one sensor succeeds?

Review copy

## Which kinds of success should we distinguish first?

Even if the creation path for a sensor succeeds, a new camera is not added to the list if the same ID already exists.

```mermaid
flowchart TB
  v1["Per-sensor creation"]
  v2["Registration request"]
  v3["Duplicate ID check"]
  v4["New camera added"]
  v5["Duplicate rejected"]
  v6["Match result"]
  v1 -->|"Requests registration if <br/>preparation succeeds"| v2
  v2 -->|"Passes the request to the <br/>manager"| v3
  v3 -->|"Adds the camera if there is <br/>no duplicate"| v4
  v3 -->|"Rejects the camera if the <br/>ID is a duplicate"| v5
  v2 -->|"Contributes 0 after <br/>registration returns"| v6
```

For example, if two sensors produce the same ID, the first camera may be added, but the later registration request is rejected. Because the registration request does not return whether it was rejected, a sensor's creation function returning 0 must be distinguished from a new entry appearing in the manager's list.

## Which factories are tried, and when?

Initial matching starts only if enumeration succeeds. If a preference list exists, only known factories on that list are tried, in order.

```mermaid
flowchart TB
  v1["Enumeration"]
  v2["Enumeration failure"]
  v3["Preference list check"]
  v4["List name lookup"]
  v5["All registered factories"]
  v6["Selected factory"]
  v7["New handler matching"]
  v8["Next new handler"]
  v9["Factory loop ends"]
  v1 -->|"Exits on failure"| v2
  v1 -->|"Checks the list on success"| v3
  v3 -->|"Looks up names if a list <br/>exists"| v4
  v3 -->|"Selects all factories if no <br/>list exists"| v5
  v4 -->|"Selects known names"| v6
  v5 -->|"Selects each factory"| v6
  v6 -->|"Creates a handler and <br/>matches it"| v7
  v7 -->|"Creates another handler if <br/>true"| v8
  v8 -->|"Matches the new instance"| v7
  v7 -->|"Ends if false"| v9
```

An empty list or a list containing only unknown names causes no factories to be tried; neither falls back to the full list. A factory creates a handler of its type using a manager pointer, and the manager repeats with a new instance whenever matching returns true. Later device-added signals also trigger the same selection process, but initial matching runs directly without waiting for a signal.

## Which devices reach the sensor check?

RkISP1 must acquire an available device with the specified driver and five required entities before proceeding to the sensor check.

```mermaid
flowchart TB
  v1["Enumerated devices"]
  v2["Availability check"]
  v3["Driver and entity check"]
  v4["Device acquisition"]
  v5["Revision and initialization"]
  v6["Sensor check"]
  v7["Early failure"]
  v1 -->|"Searches devices"| v2
  v2 -->|"Checks the device if it is <br/>not busy"| v3
  v3 -->|"Attempts acquisition if it <br/>matches"| v4
  v4 -->|"Checks the revision if <br/>acquisition succeeds"| v5
  v5 -->|"Proceeds if subsequent <br/>preparation succeeds"| v6
  v2 -->|"Fails if no device matches"| v7
  v3 -->|"Fails if no device matches"| v7
  v4 -->|"Returns on acquisition <br/>failure"| v7
```

The required names are rkisp1_isp, rkisp1_resizer_mainpath, rkisp1_mainpath, rkisp1_stats, and rkisp1_params; each requires a nonempty device node. The search skips devices already in use, and acquisition can still fail after a device is found. The revision 0 check and subsequent initialization are visible, but the relevant branch bodies are omitted, so the outcomes of a revision failure and the specific handling of the main path and self path cannot be determined here.

## What determines whether matching repeats when there are multiple sensors?

If creation for any sensor returns 0, RkISP1 matching returns true even if the manager rejects every registration, and the manager tries again with a new handler.

```mermaid
flowchart TB
  v1["Per-sensor preparation"]
  v2["Preparation error"]
  v3["Registration request"]
  v4["Duplicate ID check"]
  v5["Creation result 0"]
  v6["Per-sensor result <br/>aggregation"]
  v7["Match true"]
  v8["Match false"]
  v9["New handler"]
  v10["Device usage check"]
  v11["Device search"]
  v1 -->|"Returns on preparation error"| v2
  v1 -->|"Requests registration after <br/>preparation"| v3
  v3 -->|"Passes the request to the <br/>manager"| v4
  v4 -->|"Returns regardless of <br/>duplicate rejection"| v5
  v2 -->|"Passes the failure result"| v6
  v5 -->|"Passes the success result"| v6
  v6 -->|"Returns true if any result <br/>is 0"| v7
  v6 -->|"Returns false if there are <br/>no sensors or all results <br/>are nonzero"| v8
  v7 -->|"Manager creates a new <br/>handler"| v9
  v9 -->|"Checks device usage during <br/>search"| v10
  v10 -->|"Checks the pattern if the <br/>device is not in use"| v11
```

Even if preparation fails for some sensors, matching returns true if another sensor returns 0. For example, even if every registration is rejected because of duplicate IDs, the registration call does not return that result to the creation function. On retry, a device in use is excluded from the search, but if the previous handler was destroyed and returned the device, the same device may be found and acquired again. A search match and successful acquisition are separate conditions, and no upper bound on iterations is visible when matching keeps returning true.

## Who holds the handler and device if registration is rejected?

During matching, the manager's local shared pointer holds the handler, and any registered camera also holds a strong reference to it.

```mermaid
flowchart TB
  v1["Manager#39;s local reference"]
  v2["Handler"]
  v3["Camera"]
  v4["Handler#39;s weak reference"]
  v5["Manager#39;s list"]
  v6["Acquired device"]
  v7["Handler destruction"]
  v8["Device return"]
  v1 -->|"Holds the handler during <br/>the matching iteration"| v2
  v3 -->|"Holds a strong reference"| v2
  v2 -->|"Holds a weak reference to <br/>the camera"| v4
  v4 -->|"Points to the camera"| v3
  v5 -->|"Holds the camera after <br/>successful registration"| v3
  v2 -->|"Acquires and holds the <br/>device"| v6
  v2 -->|"Is destroyed when all <br/>strong references disappear"| v7
  v7 -->|"Returns the acquired device"| v8
  v8 -->|"Releases the device from use"| v6
```

If all cameras are rejected as duplicates, the manager's list holds no new cameras, and the handler's camera references are weak. Even if matching returns true, the local shared pointer goes away at the end of that iteration, so if there are no other strong references and the rejected cameras are also destroyed, the handler is destroyed and returns the device. A camera may be deleted immediately or later depending on the thread that drops the last reference, so the return time cannot be fixed uniformly. The duplicate ID test checks that the list contains one entry with the same ID for request counts of 1 and 3, but no execution results are provided. Next, check deletion timing and whether the same device is reacquired in a real environment.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
