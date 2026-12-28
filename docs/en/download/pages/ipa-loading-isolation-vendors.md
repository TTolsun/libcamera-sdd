# Conditions for Shipping an IPA Module

Review copy

English translation · human review pending. Review states below refer to the Korean source.

After you add a new IPA to an RkISP1 product, an old module may be selected or the camera may not appear. IPA stands for `Image Processing Algorithm`, a module that reads camera statistics and calculates settings such as exposure and color. When you ship one, do not stop at copying the file: check the identification data, selection location, signature and run result together.

<details open>
<summary>Terms in this document: IPA, RkISP1, API, Buffer, and 8 more</summary>

- **IPA**: An image processing algorithm module that uses statistics from the camera to calculate image quality settings such as exposure and color.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **ELF**: Short for Executable and Linkable Format, the file format Linux uses for executables and shared objects. Before running an IPA module, libcamera reads the ipaModuleInfo symbol from this format to check its identification data.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Meson**: A build tool that configures the process of turning source code into executables and libraries. libcamera uses this tool to build and to run tests.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Hardware Revision**: A value that indicates the version of the hardware. It is read from the media device, and the format of the value differs from driver to driver.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

[Connection Paths from Apps to Cameras](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-stack) · [Timing of signature checks on the installed copy](#d1-fig-vendors-signature-and-isolation)

## Identification and entry point a vendor IPA module provides

A vendor must export `ipaModuleInfo` and `ipaCreate` with C linkage from the IPA shared object. `ipaModuleInfo` holds the module API version, handler version and name. In the RkISP1 example, the API version is IPA_MODULE_API_VERSION, which is 1, the handler version is 1 and the name is `rkisp1`.

`ipaCreate` must create and return an object that implements `ipa::rkisp1::IPARkISP1Interface`. This interface is generated from `rkisp1.mojom`, and IPARkISP1 is the implementation class to use as a reference.

Implement setup and execution in init, configure, start and stop, buffer mapping and unmapping in mapBuffers and unmapBuffers, and frame processing in `queueRequest`, computeParams and processStats. Results go back to the handler through the paramsComputed, setSensorControls and metadataReady signals.

Module discovery checks the ELF format, bit width, byte order, `ipaModuleInfo` and its size, the API version and the characters in the name. It does not check `ipaCreate` at this stage, so verify the entry point separately even if the module appears in the list.

## Name, version and install location matching the handler

The RkISP1 Meson build installs `ipa_rkisp1.so` in `libdir/libcamera/ipa`, where libdir is the installation library directory. Selection is based on the name and version in `ipaModuleInfo`, not on the file name.

If your product sets `ipa.module_paths`, those paths come before the install location. An old module with the same name and version left there is selected instead of the new installation, so check the paths on the target device.

## Execution mode by signature and forced isolation, with license checks

If signature verification succeeds, the IPA runs in the same process using a separate thread. If the signature is missing or verification fails, it is isolated in a separate process. It is also isolated when `ipa.force_isolation` is `true`, and a build without signature verification support always isolates it regardless of this setting.

The libcamera library embeds the public key that corresponds to the private key of its build, so a module passes verification only when signed with that same private key. Place the signature file next to the installed module, as in `ipa_rkisp1.so.sign`. Automatic re-signing after installation applies only to modules built as part of that libcamera build. A module built separately outside the tree is not signed automatically, and it is isolated if it has no matching signature.

If you use isolation, you must also deploy the `rkisp1_ipa_proxy` worker with execute permission. An installed run searches `ipa.proxy_paths` first and then IPA_PROXY_DIR. The code does not check licenses, so verify license conditions through a separate procedure.

Applies to modules built as part of a Meson build in which ipa_sign_module is `true`.

### <a id="d1-fig-vendors-signature-and-isolation"></a>Timing of signature checks on the installed copy

> Timing of signature checks on the installed copy  
> RPATH cleanup  
> The binary changes during installation, which  
> invalidates the signature made at build time.  
> 1  
> Install  
> Re-sign installed module  
> The .sign file is generated again for the installed  
> module.  
> 2  
> After  
> Compare outputs  
> If the binary was changed afterward, check that the  
> signature still matches.  
> 3  
> Package  
> Signature verification  
> The verification result decides the execution mode.  
> 4  
> Run  
> Applies to modules built as part of a Meson build in which  
> ipa_sign_module is `true`.  
> v1 · Install · RPATH cleanup · The binary changes during installation, which invalidates the signature made at build time.  
> v2 v1 → v2 · After · Re-sign installed module · The .sign file is generated again for the installed module. · v1\>v2  
> v3 v2 → v3 · Package · Compare outputs · If the binary was changed afterward, check that the signature still matches. · v2\>v3  
> v4 v3 → v4 · Run · Signature verification · The verification result decides the execution mode. · v3\>v4

## Selection results and failure signs to check on the target device

On the target device, check which file was loaded and in which mode, then check through IPA initialization and camera registration. The is signed log only means that the signature file was opened, not that verification succeeded. Many of these logs are at Debug level.

The isolated worker starts in new user and network namespaces, so also check that the target environment allows this. This alone does not guarantee a complete sandbox. The worker unsets LIBCAMERA_LOG_FILE unless its value is syslog, so collect standard error in addition to the parent's log file.

| Sign to check | Meaning | Next checks |
| --- | --- | --- |
| loading IPA from | The selected file and execution mode are recorded. | Confirm that it is the expected installation. |
| signature is not valid | Signature verification failed, so the module is to be isolated. | Check the installed signature and the worker. |
| `Failed to get proxy worker path` | The worker to run was not found. | Check the install location and execute permission. |
| IPA initialization failure | IPA initialization failed. | For isolated execution, first look at the `Call timeout!` and `Failed to call init` logs and the worker's standard error, and check that the worker runs and loads `ipaCreate`. Then check the hardware revision, sensor support and tuning file. |

[Application features and integration paths](https://ttolsun.github.io/libcamera-sdd/en/index.html#key-features) · [IPA module selection and isolation](https://ttolsun.github.io/libcamera-sdd/en/ipa-loading-isolation-developers.html)
