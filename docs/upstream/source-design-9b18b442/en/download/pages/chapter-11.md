# Why don't I get a proxy for a module with a valid signature?

Review copy

## Can the caller use the requested module as soon as it is found?

Even if the requested module is found, the generated proxy must be valid before the caller can use it.

For example, requesting a specific name and versions 1 through 2 does not guarantee a proxy will be returned, even if the signature is valid. The request must first find a module, and the selected proxy must pass validation after it is created.

## When are the name and versions used?

The manager passes the name and minimum and maximum versions to the module lookup and immediately returns null if no module is found.

```mermaid
flowchart TB
  v1["Name and version request"]
  v2["Module lookup"]
  v3["Lookup failed"]
  v4["Return null"]
  v5["Module found"]
  v6["Signature check"]
  v1 -->|"Passes request"| v2
  v2 -->|"Branches if no result"| v3
  v3 -->|"Returns null"| v4
  v2 -->|"Branches if pointer exists"| v5
  v5 -->|"Checks signature"| v6
```

In this example, the name and both version values pass unchanged to the lookup. If no module is found, signature verification and proxy creation do not occur. The provided declarations alone do not establish whether the version range includes either endpoint or how a candidate is selected when multiple candidates exist.

## How do signature and proxy validity affect the result?

The manager creates a Threaded proxy if the signature is valid and an Isolated proxy otherwise. In either case, it returns the generated proxy only if it is valid.

```mermaid
flowchart TB
  v1["Found module"]
  v2["Signature check"]
  v3["Create Threaded"]
  v4["Create Isolated"]
  v5["Proxy validity check"]
  v6["Valid proxy"]
  v7["Transfer ownership to caller"]
  v8["Invalid proxy"]
  v9["Log error and return null"]
  v1 -->|"Checks signature"| v2
  v2 -->|"Creates if valid"| v3
  v2 -->|"Creates if invalid"| v4
  v3 -->|"Checks validity"| v5
  v4 -->|"Checks validity"| v5
  v5 -->|"Branches if valid"| v6
  v6 -->|"Returns proxy"| v7
  v5 -->|"Branches if invalid"| v8
  v8 -->|"Handles failure"| v9
```

In the same example, changing only the signature result to invalid selects Isolated instead, but the proxy must still be valid after creation to be returned. If the selected proxy is invalid, the manager logs an error and returns null without retrying with the other type, and the local unique_ptr is destroyed. Treating these two checks as one cannot explain a valid signature paired with an invalid generated proxy. IPAProxy has an accessor for reading the validity value, but whether a concrete proxy uses it and the conditions under which the value is set must be checked in the separate implementation. In practice, check the relevant module lookup and concrete proxy implementation to determine the version boundaries and validity conditions.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
