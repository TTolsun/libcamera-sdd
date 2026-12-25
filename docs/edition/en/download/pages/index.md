# Document guide

Review copy

English translation · human review pending. Review states below refer to the Korean source.

This document is an unofficial AI-generated SDD based on the public libcamera project. The explanations are pinned to libcamera v0.8.0, commit `9b18b442`. You can read it if you know how to run commands in a terminal.

<details open>
<summary>Terms in this document: AI, SDD, ID, Raw, and 4 more</summary>

- **AI**: Technology that enables computers to perform tasks that call for human intelligence, such as learning, reasoning, and making judgments.
- **SDD**: A design document that describes the structure of software, the relationships among its parts, how it behaves, and the reasons behind its design.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **Selection API**: A V4L2 interface for querying or setting rectangular areas such as a sensor's readable area, active area, and crop area.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.

Other terms can be found in the Glossary.

</details>

## Scope of the five chapters

| Chapter | What it covers | What you can judge after reading it |
| --- | --- | --- |
| Chapter 1 | Empty camera list and first success | Distinguish what an empty `cam -l` list can and cannot tell you. Check the first success in three separate stages: "visible in the list, acquired, frame completed". |
| Chapter 2 | Factory selection and handler lifetime | Judge whether, even with exit code 0, you must also check the attempted handlers and the list of camera IDs. Also distinguish the fact that a test exists from the fact that the risk in question has been verified. |
| Chapter 3 | External camera notifications and exclusive use | Judge that a `PRESENT` notification means the camera has been registered in the list and does not guarantee that opening it will succeed. The product must define how to handle an open failure after the notification, whether to retry, and how to inform the user. |
| Chapter 4 | Stream candidates and pipeline limits | Judge that `rkisp1` and `imx8-isi` cannot be configured to deliver Raw video and a processed video preview from the same camera at once. Even when you receive a candidate, you must separately check that the number of entries, formats, and sizes match the request. |
| Chapter 5 | Sensor configuration and the order of validation and application | Judge that a sensor appearing in the supported list does not mean integration on the target board is complete. Check the kernel driver, the helper and sensor properties, the tuning file, and the video conditions separately. Also distinguish a successful trial from a successful application of the settings. |

Chapter 3 is a static analysis of the Android adapter in public libcamera. **It was not tested on a real Android device.**

The platform behavior in Chapter 4 was confirmed by reading the code. **It was not verified by execution or on hardware.**

In Chapter 5, read the requirements stated in the official documentation separately from the conditions of the actual implementation. The official documentation makes the Selection API optional while stating that it will become mandatory in the future, but the conditions in the implementation can be stricter. **The behavior of real sensors was not verified.**

## Reading order

1. If you are deciding on adoption or support, read **For Vendors**.
2. If you want to follow the code and narrow down a cause, read on through **For Developers**.

## Kinds of evidence

The explanations rest on evidence of differing strength. In particular, read the intent written in the official documentation separately from the behavior of the actual implementation.

| Term | Meaning |
| --- | --- |
| Measured | libcamera v0.8.0 was run on WSL Ubuntu and the output was checked. |
| Code path | Implementation confirmed by reading the source of the pinned version. It does not mean that branch was executed. |
| Official documentation | The support scope and intent stated by the project. It does not mean the implementation or execution results were checked. |
| Unconfirmed | No conclusion is drawn from this material. |

## Limits of the experiments

No real camera device was tested. Successful acquisition, capture, and device connection and disconnection were not executed either. The execution results in this document alone therefore cannot establish whether a particular device is supported or works correctly.

The `hotplug-cameras` test and the `statemachine` test related to Chapter 3 were both skipped in this WSL environment (SKIP 77), so they cannot be regarded as passed. Nor are these two tests ones that verify the adapter's `PRESENT` notification, ID classification, absence of callbacks, concurrency, or removal of an open device.

The configuration tests related to Chapter 4, `configuration_default`, `configuration_set`, and `camera_reconfigure`, were also all skipped (SKIP 77). The three tests target `vimc`, so even if they passed, they would not guarantee the behavior of `rkisp1` or `imx8-isi`.

The `bayer-format` test related to Chapter 5 passed. However, this test checks the handling of Bayer formats and does not check whether settings are applied to a sensor. The `camera-sensor` test was skipped (SKIP 77), so it cannot be regarded as passed. These results cannot confirm `applyConfiguration`, the `validate` and `configure` of the two platforms, or frame time, and the behavior of real sensors and boards remains unverified.
