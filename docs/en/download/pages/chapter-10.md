# Why a fence returns after a buffer is added to a request

Review copy

## Do buffers and fences finish together?

In Android Direct, a remaining fence can return with the result even after a buffer is attached to a request.

```mermaid
flowchart TB
  v1["Android Direct buffer"]
  v2["Common request"]
  v3["Valid acquire fence"]
  v4["Frame buffer"]
  v5["Result release fence"]
  v1 -->|"Creates a frame buffer"| v4
  v2 -->|"References it on successful <br/>addition"| v4
  v3 -->|"Moves to it on successful <br/>addition"| v4
  v4 -->|"Returns any remaining fence"| v5
```

It is easy to assume that adding a buffer makes the request own and handle all associated resources. But the common request references the buffer, so the caller must keep it valid until the completion callback. Even after a valid fence is added successfully, it returns in the result if it remains.

## How does each environment represent requests?

Android uses a request descriptor, while GStreamer uses pads and a request wrapper to connect to the common request.

```mermaid
flowchart TB
  v1["Android device open"]
  v2["Request descriptor"]
  v3["Common request"]
  v4["GStreamer pad"]
  v5["Request wrapper"]
  v1 -->|"Manages request state after <br/>a successful device open"| v2
  v2 -->|"Owns the request"| v3
  v4 -->|"Provides streams and buffers"| v5
  v5 -->|"Owns the request"| v3
```

Android HAL initialization initializes the manager without opening a camera. A separate successful device open returns the camera3 device's common member. The descriptor stores the frame number and per-stream buffer and result state. GStreamer has an always-present src pad and a requestable src\_%u pad, and returns an error if request creation fails. How Android request fields are populated and the GStreamer element's full startup path are not established here.

## Conditions for Direct attachment

Android Direct adds a frame buffer, whose lifetime is managed by the descriptor, to the request along with its stream. If the addition succeeds, it moves a valid acquire fence to the buffer.

```mermaid
flowchart TB
  v1["Android buffer handle"]
  v2["Descriptor#39;s frame buffer"]
  v3["Common request"]
  v4["Valid acquire fence"]
  v5["Rejected addition"]
  v1 -->|"Creates a frame buffer from <br/>dmabuf"| v2
  v3 -->|"References it on successful <br/>addition"| v2
  v4 -->|"Moves to it on successful <br/>addition"| v2
  v3 -->|"Rejects invalid or <br/>duplicate streams and other <br/>cases"| v5
```

The common request attaches one buffer per stream but does not own the buffer. Treating request attachment and descriptor lifetime management as one responsibility therefore fails to explain who keeps the buffer alive until completion. If the fence is invalid, it is not set on the buffer even if the addition succeeds. A null stream, a buffer with an existing fence, or a duplicate stream is rejected, and this Android call site does not check the return value.

## Where does a remaining fence go?

When a Direct request completes, any fence remaining on the frame buffer passes through the descriptor to the result as its release fence.

```mermaid
flowchart TB
  v1["Frame buffer"]
  v2["Descriptor"]
  v3["Result buffer"]
  v4["No remaining fence"]
  v1 -->|"Retrieves and restores any <br/>remaining fence"| v2
  v2 -->|"Transfers ownership of the <br/>remaining fence"| v3
  v1 -->|"Restores nothing if no <br/>fence remains"| v4
```

If valid fences are present, the request is queued to the device after all buffer fences signal; an unsignaled fence causes the request to fail on timeout. The completion path retrieves any remaining fence and sets the result buffer's acquire fence to -1. If no fence remains, there is nothing to restore. Fence handling in Internal and Mapped cannot be determined from this Direct example alone.

## GStreamer detachment and cleanup

GStreamer uses the frame buffer's cookie to find and detach the GstBuffer, while the wrapper cleans up references left in the request map.

```mermaid
flowchart TB
  v1["Pad#39;s GstBuffer"]
  v2["Frame buffer cookie"]
  v3["Common request map"]
  v4["Detached GstBuffer"]
  v5["Wrapper cleanup of <br/>remaining references"]
  v1 -->|"Links via a pointer"| v2
  v3 -->|"Stores the buffer on <br/>successful addition"| v2
  v2 -->|"Finds by stream, clears the <br/>cookie, and returns the <br/>buffer"| v4
  v3 -->|"Cleans up remaining cookies <br/>when the wrapper is <br/>destroyed"| v5
```

If a buffer cannot be obtained from the pad pool, an error is returned without queuing the request. Detachment returns nullptr if the stream has no buffer. When addition succeeds, detachment clears the buffer's cookie, and remaining buffers are unreferenced when the wrapper is destroyed. However, the cookie is set without checking the addition's return value, so cleanup after a failed addition is not established. The initial acquisition of the buffer reference and the buffer's delivery and lifetime after detachment also need verification.

## What to check next

After checking the lifetime and fences of attached buffers, examine how each environment handles completed requests and results.

In particular, check Android's full request and internal buffer return paths and GStreamer's buffer delivery path after detachment to determine how the attachments examined in this chapter lead to completion handling.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.
