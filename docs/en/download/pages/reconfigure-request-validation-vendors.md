# Recovery test criteria after a failed configuration switch

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A failed switch to configuration B does not mean that the device settings and requests of preview A remain valid. A safe product criterion is to hold capture resumption until a new configure() returns 0 and new Stream, Buffer, and Request objects are ready.

<details open>
<summary>Terms in this document: Stream, Request, Format, Process, and 5 more</summary>

- **Stream**: A Stream is an Object representing one camera output. A Request is a separate unit of work that holds the Buffer and control values for that output, so distinguish the two.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **EACCES**: Camera::queueRequest returns -EACCES without queuing the Request when the camera is not in the Running state. It checks for disconnection first, however, and returns -ENODEV if the camera is disconnected.
- **ENODEV**: In Camera::queueRequest, -ENODEV is returned when the camera is disconnected. The function checks for disconnection before checking the Running state, so first check the camera connection when you receive this error.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- **ID**: A name or number assigned to distinguish one particular item from others.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

**When may a product submit requests again after stopping preview A and failing to switch to B?**

[Configuration and Request Lifetimes · Camera](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [Product recovery branches after a switch failure](#d1-fig-vendors-validity)

## Decisions remaining after the failure screen

Assume that a user stops preview A, selects configuration B, and the switch fails. Returning the screen to A may seem sufficient, but a failure return does not mean that the device has reverted to the A settings.

Under the public contract, a Stream remains valid until the next configure() or release() call, and this is not limited to successful calls. Therefore, no promise should be made that the Stream and Request objects of A remain usable after a failure. Here, a Stream is a video output flow, and a Request is an object that bundles Buffers and settings to request capture.

## Point at which request resumption is allowed

Base the product resumption condition on whether a new configuration has been committed, not on whether old requests are rejected. An old object that can pass internal checks is still no evidence that the size, format, and device state match.

### <a id="d1-fig-vendors-validity"></a>Product recovery branches after a switch failure

The product must first choose which configuration to recover to: a return to A or a retry of B. Assuming that the Camera is connected and A has finished stopping, the recommendation in either case is to start only after a new configure() returns 0 and Stream, Buffer, and Request objects are prepared again from its result. Submit requests only after start() also returns 0. Compare the output video with the size and format of the chosen configuration. This is a proposed product policy, not behavior that the library enforces in full.

> Product recovery branches after a switch failure  
> End of A capture  
> Check the return value of stop() and the retrieval  
> results of previous Request objects.  
> 1  
> Stop  
> B apply failure  
> Record the configure() error and hold capture  
> resumption.  
> 2  
> Switch  
> Success · New object setup  
> If configure() for the chosen  
> configuration, A or B,  
> returns 0, prepare Buffer and  
> Request objects with the  
> resulting Stream, then submit  
> after start() returns 0.  
> Failure · Capture kept  
> stopped  
> If configure() for the chosen  
> configuration or the following  
> start() fails, do not submit,  
> and hand over to the fault  
> response procedure.  
> 3  
> A proposed product policy for cases where the Camera remains connected  
> and the process has not terminated, not the result of an executed test.  
> v1 · Stop · End of A capture · Check the return value of stop() and the retrieval results of previous Request objects.  
> v2 v1 → v2 · Switch · B apply failure · Record the configure() error and hold capture resumption. · v1\>v2  
> v3 v2 → v3 · Success · New object setup · If configure() for the chosen configuration, A or B, returns 0, prepare Buffer and Request objects with the resulting Stream, then submit after start() returns 0. · v2\>v3  
> v4 v2 → v4 · Failure · Capture kept stopped · If configure() for the chosen configuration or the following start() fails, do not submit, and hand over to the fault response procedure. · v2\>v4

## Pass conditions and immediate stop conditions

A return value of 0 from configure() alone does not determine a pass. The completion status of the new Request and the size and format of the output video also require checking.

An internal Fatal log terminates the process, so it is not classified as a case of recovery from a received error value. Fatal means a critical error judged to make continued execution impossible.

| Observed condition | Test verdict | Follow-up action |
| --- | --- | --- |
| New configuration success and normal completion of a new Request | Pass candidate | Comparison of size and format |
| Configuration retry failure | Halt | Hold on request submission and record of cause |
| Start or submission before a successful new configure() | Fail | Correction of product state control |
| Process termination | Halt | Preservation of logs and backtrace |
| Mismatch in output size or format | Fail | Re-query of device settings |

## Test execution that protects real devices

Separate tests that induce configuration failure from tests that misuse old Request objects. Do not resubmit old Buffer or Request objects on a real device; check this counterexample on a test double that does not reach hardware.

Test revalidation rejection and device apply failure in the order of the diagram below. State rejection is a separate test that calls configure() before A is stopped; confirm -EACCES, then stop A and end the test. Device disconnection is also a separate test; once configure() returns -ENODEV, record a halt without attempting reconfiguration on the same Camera. Also check separately a device apply failure in the first configuration and a reconfiguration failure on a Camera with a history of success. Approve the failure injection method and device protection conditions on the target product first.

### Test progression with protection conditions

> Test progression with protection conditions  
> Stop condition setup  
> Define device protection conditions and record items  
> before starting the test.  
> 1  
> Prepare  
> Normal A capture  
> Record the Request completion and video format of A  
> as baseline values.  
> 2  
> Baseline  
> Induced B switch failure  
> Stop A, apply one selected failure point, and check  
> the return value.  
> 3  
> Failure  
> New configuration apply  
> Prepare new objects only when configure() returns 0,  
> and submit the new Request after start() returns 0.  
> 4  
> Recovery  
> New capture verdict  
> Compare the completion status of the new Request and  
> the video size and format.  
> 5  
> Verify  
> Applies only to revalidation rejection and device apply failure on a  
> Camera that remains connected. Assumes an approved test environment  
> capable of injecting device failures, with no submission of old objects  
> to a real device.  
> v1 · Prepare · Stop condition setup · Define device protection conditions and record items before starting the test.  
> v2 v1 → v2 · Baseline · Normal A capture · Record the Request completion and video format of A as baseline values. · v1\>v2  
> v3 v2 → v3 · Failure · Induced B switch failure · Stop A, apply one selected failure point, and check the return value. · v2\>v3  
> v4 v3 → v4 · Recovery · New configuration apply · Prepare new objects only when configure() returns 0, and submit the new Request after start() returns 0. · v3\>v4  
> v5 v4 → v5 · Verify · New capture verdict · Compare the completion status of the new Request and the video size and format. · v4\>v5

## Identifiers and observations per attempt

Assign a product-defined run number to each test to distinguish capture before the switch from capture after recovery. Observations of matching or differing Stream addresses may be recorded, but addresses alone do not determine whether configurations are identical.

When using the V4L2 compatibility path, keep both the errno received by the app and the log from before conversion. errno is a value that conveys the cause category of a failed call, and in configuration requests, different causes may be merged into EINVAL.

| Record target | Identifier | Result |
| --- | --- | --- |
| Test attempt | Run number and Camera ID | Failure point |
| Configuration call | A or B and requested format | Original return value |
| Compatibility layer call | Call name | errno and pre-conversion log |
| Stream | Observed address | Configured size and format |
| Request | cookie and run number | Return value and completion status |
| Device | Re-queried settings | A, B, or other state |

## Commitments to settle before product acceptance

Customers should define in the product contract the screen shown during a switch failure, the retry count, and the conditions for stopping capture. Do not assume in advance that release() with reacquisition, or a device restart, guarantees recovery; check this on the target device.

Refer also to chapter 4 for configuration revalidation, chapter 6 for partially applied states, chapter 9 for request submission, and chapter 10 for stop and reuse.

[Configuration stages and checks for stream combinations](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html#vendor-basics) · [Retry conditions and test coverage after setup failure](https://ttolsun.github.io/libcamera-sdd/en/media-links-format-negotiation-vendors.html#vendor-retry-and-test-trust) · [Acceptance criteria for capacity and notification order](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-vendors.html#acceptance) · [Repeated restart mixed with late follow-up work](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-vendors.html#repeat-verdict) · [Order of preceding checks in queueRequest](https://ttolsun.github.io/libcamera-sdd/en/reconfigure-request-validation-developers.html#validity)
