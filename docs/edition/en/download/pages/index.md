# Document guide

Review copy

English translation · human review pending. Review states below refer to the Korean source.

This document is an unofficial, AI-generated SDD based on the public libcamera. Its descriptions are pinned to libcamera v0.8.0, commit `9b18b442`. You can read it if you know how to run commands in a terminal.

<details open>
<summary>Terms in this document: AI, SDD, ID, Raw and 2 more</summary>

- **AI**: Technology that enables computers to perform tasks that call for human intelligence, such as learning, reasoning, and making judgments.
- **SDD**: A design document that describes the structure of software, the relationships among its parts, how it behaves, and the reasons behind its design.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.

Other terms can be found in the Glossary.

</details>

## Scope of the four chapters

| Chapter | What it covers | What you can decide after reading |
| --- | --- | --- |
| Chapter 1 | Empty camera list and first success | Distinguish what an empty list from `cam -l` does and does not tell you. Check first success in three stages: 'visible in the list, acquired, frame completed'. |
| Chapter 2 | Factory selection and handler lifetime | Decide whether you must check both the attempted handlers and the camera ID list even when the exit code is 0. Also distinguish the existence of a test from having verified the risk in question. |
| Chapter 3 | External camera notifications and exclusive use | Conclude that a `PRESENT` notification means the camera is registered in the list and does not guarantee that opening it succeeds. The product must define how to handle an open failure after the notification, whether to retry, and what to tell the user. |
| Chapter 4 | Stream candidates and pipeline limits | Conclude that `rkisp1` and `imx8-isi` cannot be configured to deliver Raw video and a processed-video preview from the same camera at once. Even when you receive a candidate, separately check that the entry count, formats, and sizes match the request. |

Chapter 3 is a static analysis of the Android adapter in the public libcamera. **It was not tested on a real Android device.**

The platform behavior in Chapter 4 was established by reading code. **It was not verified by execution or on hardware.**

## Reading order

1. If you are deciding on adoption or support, read **For Vendors**.
2. If you want to narrow down a cause by following the code, read through **For Developers** as well.

## Types of evidence

The descriptions differ in the strength of their evidence. In particular, read the intent stated in official documentation separately from the behavior of the actual implementation.

| Term | Meaning |
| --- | --- |
| Measured | libcamera v0.8.0 was run on WSL Ubuntu and the output was checked. |
| Code path | Implementation confirmed by reading the source of the pinned version; it does not mean that the branch was executed. |
| Official documentation | The support scope and intent stated by the project; it does not mean that the implementation or execution results were checked. |
| Unconfirmed | No conclusion is drawn from the material at hand. |

## Limits of the experiments

No physical camera device was tested. Successful acquisition, capture, and device connection and disconnection were not executed either. Therefore, the execution results in this document alone cannot establish whether a particular device is supported or works correctly.

The `hotplug-cameras` test and the `statemachine` test related to Chapter 3 were both skipped in this WSL environment (SKIP 77), so they cannot be regarded as passed. Nor do these two tests verify the adapter's `PRESENT` notification, ID classification, absence of callbacks, concurrency, or removal of an open device.

The configuration tests related to Chapter 4, `configuration_default`, `configuration_set`, and `camera_reconfigure`, were also all skipped (SKIP 77). All three target `vimc`, so even if they passed, they would not guarantee the behavior of `rkisp1` or `imx8-isi`.
