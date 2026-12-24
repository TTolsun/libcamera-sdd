# Document guide

Review copy

English translation · human review pending. Review states below refer to the Korean source.

This chapter covers what you can and cannot learn when the camera list from `cam -l` is empty. It also verifies first success in three separate stages: "visible in the list, acquired, frame completed". You can follow it if you know how to run commands in a terminal.

<details open>
<summary>Terms in this document: WSL</summary>

- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.

Other terms can be found in the Glossary.

</details>

Read it in this order:

1. If you are evaluating adoption or support, read **For Vendors**.
2. If you want to narrow down the cause by following the code, continue through **For Developers**.

The statements in this chapter rest on evidence of differing strength.

| Term | Meaning |
| --- | --- |
| Measured | libcamera v0.8.0 was run on WSL Ubuntu and its output was checked. |
| Code path | Behavior confirmed by reading the source. It does not mean that the branch was executed. |
| Official documentation | The support scope and intent stated by the project. |
| Unverified | The material gathered this time does not support a conclusion. |

No physical camera device was tested. Successful acquisition, capture, and device connection and disconnection were not executed either.
