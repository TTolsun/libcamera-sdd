# Glossary

Review copy

English translation · human review pending. Review states below refer to the Korean source.

**A collection of the meanings of the abbreviations and domain terms that appear in the documents.**

Click an underlined term in the body text to see its meaning right there. You can also search by term name in the document search.

Shortcuts: [A](#d1-term-acquisition-acquire) · [C](#d1-term-camera-list-snapshot) · [D](#d1-term-debug) · [F](#d1-term-factory-registration) · [I](#d1-term-id) · [M](#d1-term-match) · [N](#d1-term-nxp) · [P](#d1-term-pipeline-handler) · [R](#d1-term-release-release) · [U](#d1-term-usb) · [V](#d1-term-v4l2) · [W](#d1-term-wsl)

- <a id="d1-term-acquisition-acquire"></a>**Acquisition (acquire)**: The stage in which you obtain the right to use a camera chosen from the list. A camera that is visible in the list has not thereby been acquired.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- <a id="d1-term-camera-list-snapshot"></a>**Camera list (snapshot)**: A copy of the list as it was at the moment \`cameras()\` was called. It is like a photograph: if devices are added or removed later, the copy you already received does not change.
- **CameraManager**: The entry point through which a program first talks to libcamera. It finds devices, manages the camera list and works on a dedicated thread.
- **CameraSession**: The object that the \`cam\` program creates to select, acquire and configure one camera.
- <a id="d1-term-debug"></a>**DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.
- <a id="d1-term-factory-registration"></a>**Factory registration**: The state of being on the roster of handlers that can be created. Being on the roster does not mean that a device for the handler has been found.
- **Frame completion**: The state in which one requested image has finished processing and has been returned to the program.
- <a id="d1-term-id"></a>**ID**: A name or number assigned to distinguish one particular item from others.
- **IPU3**: The third generation of Intel hardware that processes camera image signals on certain processor platforms.
- **IPU6**: The sixth generation of Intel hardware that processes camera image signals on certain processor platforms.
- <a id="d1-term-match"></a>**match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **MediaDevice**: An object that represents one kernel media device inside libcamera.
- <a id="d1-term-nxp"></a>**NXP**: The name of a company that makes processors and other semiconductors for products such as vehicles and industrial equipment.
- <a id="d1-term-pipeline-handler"></a>**pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- <a id="d1-term-release-release"></a>**Release (release)**: The stage in which the acquired right of use is handed back.
- **RK3399**: A Rockchip processor model that combines computing and imaging functions on a single chip.
- <a id="d1-term-usb"></a>**USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- <a id="d1-term-v4l2"></a>**V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **vimc**: A virtual media driver used for testing without a physical camera.
- <a id="d1-term-wsl"></a>**WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
