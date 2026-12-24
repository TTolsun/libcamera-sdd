# 용어집

검토용 문서

**문서에 나오는 약어와 분야 용어의 뜻을 모았습니다.**

본문에서 밑줄이 그어진 용어를 누르면 그 자리에서 뜻을 볼 수 있습니다. 문서 찾기에서 용어 이름으로 검색할 수도 있습니다.

바로가기: [A](#d1-term-acquisition-acquire) · [C](#d1-term-camera-list-snapshot) · [D](#d1-term-debug) · [F](#d1-term-factory-registration) · [I](#d1-term-id) · [M](#d1-term-match) · [N](#d1-term-nxp) · [P](#d1-term-pipeline-handler) · [R](#d1-term-release-release) · [U](#d1-term-usb) · [V](#d1-term-v4l2) · [W](#d1-term-wsl)

- <a id="d1-term-acquisition-acquire"></a>**Acquisition (acquire)**: 목록에서 고른 카메라를 사용하겠다고 사용권을 얻는 단계입니다. 목록에 보인다고 해서 획득까지 된 것은 아닙니다.
- **API**: 프로그램이 다른 소프트웨어의 기능을 정해진 방식으로 요청하고 사용할 수 있게 하는 접점입니다.
- <a id="d1-term-camera-list-snapshot"></a>**Camera list (snapshot)**: \`cameras()\`를 호출한 그 순간의 목록을 복사한 것입니다. 사진을 한 장 찍어 둔 것과 같아서, 이후에 장치가 늘거나 줄어도 이미 받은 복사본은 바뀌지 않습니다.
- **CameraManager**: 프로그램이 libcamera에 처음 말을 거는 창구입니다. 장치를 찾고, 카메라 목록을 관리하며, 전용 스레드에서 일합니다.
- **CameraSession**: \`cam\` 프로그램이 카메라 하나를 고르고, 획득하고, 설정하기 위해 만드는 객체입니다.
- <a id="d1-term-debug"></a>**DEBUG**: 문제의 원인을 찾을 수 있도록 프로그램의 내부 동작까지 자세히 기록하게 하는 로그 수준입니다.
- <a id="d1-term-factory-registration"></a>**Factory registration**: 담당자를 만들 수 있는 명단에 이름이 올라 있는 상태입니다. 명단에 이름이 있어도 담당할 장치를 찾았다는 뜻은 아닙니다.
- **Frame completion**: 캡처를 요청한 영상 한 장이 처리를 마치고 프로그램에 돌아온 상태입니다.
- <a id="d1-term-id"></a>**ID**: 여러 대상 가운데 특정한 하나를 구별하기 위해 붙이는 이름이나 번호입니다.
- **IPU3**: Intel의 일부 프로세서 플랫폼에서 카메라 영상 신호를 처리하는 하드웨어의 3세대 제품입니다.
- **IPU6**: Intel의 일부 프로세서 플랫폼에서 카메라 영상 신호를 처리하는 하드웨어의 6세대 제품입니다.
- <a id="d1-term-match"></a>**match**: handler가 자신이 맡을 장치를 찾아 카메라를 구성해 보는 단계입니다.
- **MediaDevice**: 커널의 미디어 장치 하나를 libcamera 안에서 나타내는 객체입니다.
- <a id="d1-term-nxp"></a>**NXP**: 자동차와 산업 기기 등에 쓰이는 프로세서와 반도체를 만드는 회사의 이름입니다.
- <a id="d1-term-pipeline-handler"></a>**pipeline handler**: 장치 종류마다 다른 처리를 맡는 담당자입니다. 예를 들어 \`uvcvideo\` handler는 USB 비디오 클래스 카메라를 맡습니다.
- <a id="d1-term-release-release"></a>**Release (release)**: 획득한 사용권을 돌려주는 단계입니다.
- **RK3399**: Rockchip이 만든 프로세서 칩의 모델명으로, 연산 장치와 영상 관련 기능을 하나의 칩에 담고 있습니다.
- <a id="d1-term-usb"></a>**USB**: 컴퓨터와 주변 장치를 연결하여 데이터를 주고받고 전원을 공급할 수 있게 하는 표준 규격입니다.
- **UVC**: 웹캠 같은 영상 장치가 범용 직렬 버스 연결을 통해 컴퓨터와 통신하는 방법을 정한 표준입니다.
- <a id="d1-term-v4l2"></a>**V4L2**: Linux에서 프로그램이 카메라 같은 영상 장치를 제어하고 영상 데이터를 주고받을 때 사용하는 커널 인터페이스입니다.
- **vimc**: 실제 카메라 없이 시험하는 데 쓰는 가상 미디어 드라이버입니다.
- <a id="d1-term-wsl"></a>**WSL**: Windows 안에서 Linux 환경과 프로그램을 실행할 수 있게 하는 Microsoft의 기능입니다.
