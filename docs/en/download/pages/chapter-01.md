# Device search and acquisition branching

Current edition · Human review pending

## Search that skips devices in use

Even if two devices meet the same condition, the first device is not checked at all when it is in use. The result then depends on whether a usable candidate behind it passes the condition.

```mermaid
flowchart TB
  v1["Iterate device list"]
  v2["Check in-use status"]
  v3["Skip"]
  v4["Check conditions"]
  v5["Return first match"]
  v6["List exhausted nullptr"]
  v1 -->|"Check each device"| v2
  v2 -->|"Skip if in use"| v3
  v3 -->|"Move to next device"| v1
  v2 -->|"Send if not in use"| v4
  v4 -->|"Return on match"| v5
  v4 -->|"Go to next on mismatch"| v1
  v1 -->|"Return when reaching end"| v6
```

Search walks the device list in order, skips in-use devices without a match check, and returns the first matching device. It does not acquire the device at this point. So if a candidate follows the first in-use device, that candidate's match decides the result. If that candidate also fails, the search checks the next candidate or ends with nullptr. This inference is limited to the search code in the excerpt. The implementation that determines in-use status must be verified separately.

## Check order and empty entity conditions

Match checks run in this order: driver name, exact entity name, then regex. If there are no entity conditions, only the driver name is checked.

```mermaid
flowchart TB
  v1["Compare driver"]
  v2["Check exact name"]
  v3["Check regex"]
  v4["Device matches"]
  v5["Device does not match"]
  v1 -->|"Reject if names differ"| v5
  v1 -->|"Pass if same"| v2
  v2 -->|"Reject if no match with node"| v5
  v2 -->|"Pass if all conditions met"| v3
  v3 -->|"Reject if there is no valid <br/>match or the match is <br/>duplicated"| v5
  v3 -->|"Pass if all conditions met"| v4
```

For the exact-name condition, an entity whose device node is empty is skipped even if its name matches. The condition is satisfied when another entity with the same name has a node. Only when all name conditions are satisfied does the check move to the regex. If there are no entity conditions at all, both loops are empty, so a matching driver name alone is a match. However, search filters out devices in use before this step.

## Position of a match without a node in regex

If a regex match without a node comes first, it is skipped and a later valid match passes. But if an entity with a matching name appears after a valid match, it is a mismatch even if it has no node.

```mermaid
flowchart TB
  v1["Check entity name"]
  v2["Duplicate match, mismatch"]
  v3["Skip match without node"]
  v4["Record valid match"]
  v5["Confirm end of loop"]
  v6["Device matches"]
  v7["Device does not match"]
  v1 -->|"Reject when name matches <br/>and record exists"| v2
  v1 -->|"Skip when name matches, no <br/>record exists, and node is <br/>empty"| v3
  v1 -->|"Record when name matches, <br/>no record exists, and node <br/>exists"| v4
  v3 -->|"Move to next entity"| v1
  v4 -->|"Move to next entity"| v1
  v1 -->|"Pass after all entities are <br/>checked"| v5
  v5 -->|"Pass if a record exists"| v6
  v5 -->|"Reject if no record exists"| v7
```

For example, if entities partly matching the name come as no-node then with-node, the device matches. If the order is with-node then no-node, the duplicate check runs before the node check on the second entity, logs an error, and the device does not match. Having only a match without a node also makes the device a mismatch, and two valid matches also make it a mismatch. The exact-name condition has no such duplicate check, so the rules of the two conditions differ. This result is one reason search moves on to the next candidate.

## nullptr, acquisition failure, and release

Whether search returns nullptr or acquisition fails, the caller gets the same nullptr. A device acquired successfully is released not by the caller but when the handler is destroyed.

```mermaid
flowchart TB
  v1["Call search"]
  v2["No match nullptr"]
  v3["Attempt acquisition"]
  v4["Acquisition fails nullptr"]
  v5["Store then return"]
  v6["Release on handler <br/>destruction"]
  v1 -->|"Return if no match"| v2
  v1 -->|"Pass if matching device <br/>received"| v3
  v3 -->|"Return if false"| v4
  v3 -->|"Pass if true"| v5
  v5 -->|"Call release on destruction"| v6
```

On acquisition failure, the code returns nullptr right away without searching for another candidate. When the caller receives nullptr, the return value does not show whether there was no match or acquisition failed. Failure handling and cleanup are left to the caller's match implementation. A successfully acquired device goes into the handler's list, and the document states that the caller does not release it directly. A device that the caller acquires directly after calling only search is not in this list, so the caller must release it. Cleanup on a failure path where only some devices were acquired is not confirmed from the excerpt.

## Connecting the handler interface to search implementation

The handler knows the enumerator and condition classes only through pointers and references. The actual search connects through the search call inside acquireMediaDevice.

```mermaid
flowchart TB
  v1["Camera manager"]
  v2["Handler match"]
  v3["acquireMediaDevice"]
  v4["DeviceEnumerator::search"]
  v5["DeviceMatch::match"]
  v6["MediaDevice::acquire"]
  v1 -->|"Call passing enumerator"| v2
  v2 -->|"Can call with condition"| v3
  v3 -->|"Pass condition"| v4
  v4 -->|"Call for each available <br/>device"| v5
  v3 -->|"Call when matching device <br/>received"| v6
```

The header declares forward declarations of the two classes, a pure virtual match, and acquireMediaDevice, and the implementation file calls search. According to the document, when there are several instances of the same pipeline, match is called again for each instance to find remaining devices. However, the iteration code in the camera manager and the match implementations in derived handlers are not in the excerpt, so this call linkage remains a documentation description and must be verified in the actual code.

## Test coverage and the camera acquisition boundary

The test only checks the acquire and release state of MediaDevice. Search's in-use skipping and camera acquisition are outside this test.

```mermaid
flowchart TB
  v1["First acquire succeeds"]
  v2["Acquire fails before release"]
  v3["release"]
  v4["Acquire succeeds again"]
  v5["Final release"]
  v1 -->|"Then attempt"| v2
  v2 -->|"Call after failure"| v3
  v3 -->|"Then attempt"| v4
  v4 -->|"Call last"| v5
```

This sequence only shows that a device acquired once cannot be acquired again before release, and can be acquired again after release. Search results, regex rules, and release on handler destruction are not in the test setup. Camera::acquire locks the device held through PipelineHandler::acquire in a separate layer, and returns -EBUSY on failure. Next, open the busy, acquire, and lock implementations in MediaDevice and check whether these states are the same.
