# Requesting version 1 may return no IPA proxy

Review copy

## What happens when a proxy request fails?

If a version 1 request returns no proxy, camera initialization ends early.

```mermaid
flowchart TB
  v1["Version 1 request"]
  v2["No proxy"]
  v3["Return not found error"]
  v4["Proxy obtained"]
  v5["Sensor information and <br/>initialization"]
  v1 -->|"Branch on failure"| v2
  v2 -->|"Return error"| v3
  v1 -->|"Branch on success"| v4
  v4 -->|"Continue initialization"| v5
```

The caller requests a range with both bounds set to 1 and returns -ENOENT if there is no result. Even if a result is returned, sensor information lookup or subsequent initialization can fail separately. The intermediate implementation connecting this call to the manager and the module name are not provided, so the following branches are examined at the manager's independent entry point.

## Which candidate does the manager select?

The manager selects the first candidate with an exact name match and a pipeline version within the range.

```mermaid
flowchart TB
  v1["Manager lookup request"]
  v2["Candidate with valid <br/>information"]
  v3["Name and version check"]
  v4["Matching candidate"]
  v5["Lookup failure"]
  v6["Signature check"]
  v1 -->|"Pass criteria"| v3
  v2 -->|"Provide candidate"| v3
  v3 -->|"Select first match"| v4
  v3 -->|"Return failure if no match"| v5
  v4 -->|"Proceed to check"| v6
```

Both version bounds are inclusive, so a request from 1 to 1 permits only pipeline version 1. The API version of the module information format is checked separately, and module information can be valid even without a signature file. No code selects the latest version among candidates; the first match in the list is used.

## How does the signature affect selection?

The manager creates Threaded if the signature check returns true and Isolated if it returns false.

```mermaid
flowchart TB
  v1["Selected module"]
  v2["Signature check"]
  v3["Create Threaded"]
  v4["Create Isolated"]
  v5["Proxy validity check"]
  v6["Return proxy"]
  v7["Log error and return null"]
  v1 -->|"Check signature"| v2
  v2 -->|"Select if true"| v3
  v2 -->|"Select if false"| v4
  v3 -->|"Check after creation"| v5
  v4 -->|"Check after creation"| v5
  v5 -->|"Return if valid"| v6
  v5 -->|"Return if invalid"| v7
```

The check also returns false when isolation is forced, file opening or mapping fails, or the build lacks public key support. If the created proxy is invalid, the manager logs an error, the local owner destroys the proxy, and no retry with another type occurs. The documentation describes an isolated process and IPC, but the concrete creation implementation is absent, so this excerpt alone cannot confirm actual execution.

## How do proxy and module lifetimes differ?

The caller owns a successfully created proxy, while the manager owns the module.

```mermaid
flowchart TB
  v1["Manager"]
  v2["Module"]
  v3["Proxy"]
  v4["Caller"]
  v5["Common interface"]
  v1 -->|"Owns"| v2
  v3 -->|"References by pointer"| v2
  v1 -->|"Transfers proxy ownership"| v4
  v4 -->|"Owns"| v3
  v3 -->|"Inherits"| v5
```

The proxy's raw pointer does not extend the module's lifetime, so the actual destruction order must be checked. The common base has a virtual destructor. In a separate module creation path, the C entry point returns an interface pointer, and the creation function returns null if the module is invalid or not loaded. There is no evidence that the manager directly calls this path.

## Is a valid proxy already running?

Validity and operational state are separate; immediately after construction, the base fields indicate invalid and stopped.

```mermaid
flowchart TB
  v1["Base construction"]
  v2["Validity flag"]
  v3["Operational state"]
  v4["Concrete implementation"]
  v1 -->|"Initialize to false"| v2
  v1 -->|"Initialize to stopped"| v3
  v4 -->|"Must set on success"| v2
  v4 -->|"Requires transition <br/>implementation check"| v3
```

According to the comments, while stopped, the proxy can finish existing events without accepting new work; while running, it can queue asynchronous work. The provided material omits the concrete proxy's flag setting, state transitions, and callback implementation, so it does not establish whether other combinations are possible or how state checks are enforced.

## Where are configuration files and workers found?

Tuning files and worker executables are located using different paths and checks.

```mermaid
flowchart TB
  v1["Configuration file request"]
  v2["Check module-specific <br/>environment variable"]
  v3["Return environment variable <br/>value"]
  v4["Search configuration path"]
  v5["Check for source path"]
  v6["Search source path"]
  v7["Search installation path"]
  v8["Check fallback name"]
  v9["Repeat full search with <br/>fallback name"]
  v10["Return empty string"]
  v11["Return found path"]
  v1 -->|"Check variable"| v2
  v2 -->|"Return if value is nonempty"| v3
  v2 -->|"Search if value is absent <br/>or empty"| v4
  v4 -->|"Return if a regular file is <br/>found"| v11
  v4 -->|"Check if not found"| v5
  v5 -->|"Search if source path exists"| v6
  v5 -->|"Search if source path does <br/>not exist"| v7
  v6 -->|"Return if a regular file is <br/>found"| v11
  v7 -->|"Return if a regular file is <br/>found"| v11
  v6 -->|"Check if not found"| v8
  v7 -->|"Check if not found"| v8
  v8 -->|"Search again if fallback <br/>name is nonempty"| v9
  v8 -->|"Return if fallback name is <br/>empty"| v10
  v9 -->|"Return if found"| v11
  v9 -->|"Return if not found"| v10
```

For a tuning file, a nonempty module-specific environment variable value is returned without checking whether it is a regular file. If that value is absent and the requested name is not found, the full search is repeated only if the fallback name is nonempty. If the source path exists, the installation configuration path is not searched. For the worker, the configured executable path is checked first, followed by the build path if it exists or the installation path otherwise; execute permission is required. Finding a path alone does not confirm process execution or an IPC connection. To determine whether rkisp1 selects the requested sensor-name file or the fallback file, check the paths in the relevant environment. The provided VIMC test does not fail when it prints an information mismatch, so it cannot be treated as verification of actual selection behavior.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
