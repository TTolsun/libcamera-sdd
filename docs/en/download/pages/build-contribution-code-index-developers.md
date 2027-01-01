# Build Choices and a Code Index for Change Responsibility

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You have rebuilt the configuration handling code, but configuration_set is missing from the test list. The public API index also describes a function differently from the current code. First, pin the target commit and Meson configuration, then check test registration and the index version separately.

[Configuration and Request Lifetimes](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [Configuration Change Responsibility Handoff](#d1-fig-developers-responsibility-and-code-index)

## Target Version and Build Choices

This guide uses a public libcamera source tree that declares project version 0.8.0. Check the commit and options adopted by your product separately. Even at version 0.8.0, implementation and documentation can differ between commits, so record the full commit identifier and whether the working tree has changes.

The example follows a change to configuration handling in `Camera::configure()`. Set test to `true` in Meson, build the project, and check Sources, Enabled pipelines, Enabled IPA modules, and Unit tests in the configuration summary. test defaults to `false`; enabling it adds the test vimc handler and IPA to the selection.

For pipelines, auto selects handlers for the target architecture and all selects every handler. An IPA named in ipas is included only if its corresponding handler is also selected. For feature options such as android, gstreamer, and tracing, auto depends on the available dependencies, so check both the requested value and the actual summary.

| Check | Judgment |
| --- | --- |
| test | If `false`, tests are not registered. Set it to `true` and reconfigure. |
| pipelines and ipas | Compare the requested names with the actual Enabled entries. |
| Feature options | auto does not guarantee inclusion. Check dependencies and the actual summary. |

## API and ABI Impact and Index Version

An API is the contract for functions and data types that a program calls from source code. An ABI is the binary contract that aligns function calls and data layout between a compiled program and a library. Check source recompilation and the operation of existing executables with a new library separately.

For 0.y.z, the rule is to increment y when an API or ABI breaks and increment z for continuing development. API and ABI compatibility between releases is not guaranteed. The current shared library soname uses the major version and y.

The public index covers APIs used by applications, while the internal index is for developers examining the implementation. Compare the version shown in both indexes with Meson's Sources and verify the full commit in the build records. Even if the displayed versions match, regenerate the documentation from the target commit if the commit match is not proven. Without Git information, the displayed version may fall back to the project version.

documentation defaults to auto. If Doxygen and dot are available, targets for generating the public and internal APIs are prepared. Building the full documentation also requires Sphinx and the necessary modules, including doxylink 1.6.1 or later. Install the tools and dependencies, build the documentation, and inspect the generated indexes.

## Change Responsibility and Code Index to Related Chapters

For a configuration change, the application obtains a configuration with `Camera::generateConfiguration()`, modifies it, and examines the result of `CameraConfiguration::validate()`. The application decides whether to accept adjusted values. `Camera::configure()` checks the acquired state and configuration validity before passing processing to `PipelineHandler::configure()`.

The handler implementation applies the validated configuration to the device and associates a Stream with each configuration. First distinguish whether to change the application's acceptance decision, a common check, or a specific handler's application of the configuration. If adding an API that borrows a single-owner object for an extended period, document in detail in the API how long the owner guarantees validity and how the borrower may use it.

Continue examining each behavior in Discovery, Registration, Access Rights, and Initial Checks; Factory and Handler Selection and Lifetime; Image Path; Frame Lifetime; Recovery; Compatibility Layer; Algorithms; GStreamer; and Configuration Priority, Tracing, and Latency Comparison. For a compatibility application's device open issue, start with V4L2CompatManager::openat; for a frame processing issue, start with CameraStream::process. For delayed RkISP1 request completion, examine PipelineHandlerRkISP1::tryCompleteRequest; for a GStreamer format negotiation failure, examine gst_libcamera_src_negotiate.

This example assumes the application has acquired the camera and is preparing a configuration.

| Class and function | Related behavior | Tests and limitations |
| --- | --- | --- |
| `CameraManager::start()` | [Camera discovery](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-developers.html) | configuration_set is skipped if the specified virtual camera is unavailable. |
| `Camera::configure()` and `PipelineHandler::configure()` | [Stream candidates and paths](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-developers.html) | configuration_set covers default, modified, and invalid configurations but does not guarantee product-specific behavior. |
| `Camera::queueRequest()` and `PipelineHandler::queueRequest()` | [Request submission and completion](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html) | capture compares completion counts but does not check the requeue return value in the completion callback. |
| `Request::addBuffer()` | [Buffer allocation and registration](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-developers.html) | buffer_import covers the external buffer path but does not check the requeue return value in the completion callback. |

### <a id="d1-fig-developers-responsibility-and-code-index"></a>Configuration Change Responsibility Handoff

> Configuration Change Responsibility Handoff  
> Default configuration generation  
> The application obtains a configuration with  
> `Camera::generateConfiguration()`.  
> 1  
> Generate  
> Configuration validation and acceptance  
> The application checks the validation result and  
> adjusted values.  
> 2  
> Decide  
> Public function checks  
> `Camera::configure()` checks the state and  
> configuration.  
> 3  
> Call  
> Handler configuration  
> The `PipelineHandler::configure()` implementation  
> applies the configuration and connects the streams.  
> 4  
> Apply  
> This example assumes the application has acquired the camera and is  
> preparing a configuration.  
> v1 · Generate · Default configuration generation · The application obtains a configuration with `Camera::generateConfiguration()`.  
> v2 v1 → v2 · Decide · Configuration validation and acceptance · The application checks the validation result and adjusted values. · v1\>v2  
> v3 v2 → v3 · Call · Public function checks · `Camera::configure()` checks the state and configuration. · v2\>v3  
> v4 v3 → v4 · Apply · Handler configuration · The `PipelineHandler::configure()` implementation applies the configuration and connects the streams. · v3\>v4

## Existing Test Coverage and Regression Tests

After changing the configuration, check that configuration_set is registered in the camera group of the Meson test list and run it. If it is missing, check the test setting and the reconfigured build directory separately from build success.

Even when the test is registered, CameraTest returns skip if the specified vimc camera is unavailable. Failure to start `CameraManager` or a camera with no streams is a failure. A skip is not a pass; prepare the virtual device environment and run the test again.

configuration_set checks the default configuration, a configuration with a changed size, the unacquired state, and an invalid configuration. Add a regression case that directly checks the changed condition, and check expected results and return values. Run separate tests with the actual product sensor and options.

camera_reconfigure compares file descriptor counts before and after repeated runs of an isolated vimc IPA, but it does not check the return value of `startAndStop()`. A pass on this test alone therefore cannot establish successful repeated capture.

| Result | Next action |
| --- | --- |
| Not registered | Check the test setting and build configuration. |
| skip | Prepare the specified virtual camera and run the test again. |
| Failure | Examine the output and environment, fix the cause, and rerun the affected test. |
| Passed | Check the test's coverage and limitations, and add cases required by the change. |

## Contribution Requirements and Human Review

Summarize the reason for the change, its behavior, and test results so a person can understand them, and run checkstyle.py on the relevant commits. The tool reports potential problems and suggested fixes. Because `false` positives are possible, a person must compare the code with the style rules and exercise judgment rather than applying every suggested change automatically.

libcamera patches are reviewed on the public libcamera-devel mailing list. Contributors must prepare a commit message explaining the change and a Signed-off-by for each patch, and confirm their authority to submit under the Developer's Certificate of Origin. Passing automated checks does not mean the change has been reviewed or accepted by a person.

The project does not accept contributions intended for people, including code, documentation, commit messages, and bug reports, if any part was written using generative AI. AI agents are also prohibited from interacting with project infrastructure such as mailing lists, chat, and Git repositories. Language translation tools used on text written by a person are outside the scope of this policy. This draft was written by AI and cannot be used as a contribution.

For the configuration change example, record the test results for the target commit and the product execution results, then continue to Configuration Priority, Tracing, and Latency Comparison.

[Product Version and Build Choices and Change Impact](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-vendors.html#vendor-build-impact) · [Handler selection](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-developers.html) · [Reconfiguration failure](https://ttolsun.github.io/libcamera-sdd/en/reconfigure-request-validation-developers.html) · [Settings and latency measurement](https://ttolsun.github.io/libcamera-sdd/en/runtime-diagnostics-developers.html)
