# 문서 안내

검토용 문서

카메라가 목록에 보이는데도 영상이 오지 않을 수 있습니다. 이 문서는 고객사가 장치의 지원 조건과 시험 결과를 확인하고, 개발자가 동작이 갈리는 지점을 코드에서 찾도록 안내합니다. libcamera는 Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루는 Open Source Library입니다.

<details open>
<summary>이 문서의 용어: libcamera, Sensor, Kernel, Pipeline Handler 외 31개</summary>

- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **Sensor**: 빛을 받아 Pixel 값으로 바꾸어 영상 데이터를 내보내는 부품입니다.
- **Kernel**: 운영체제의 중심 부분입니다. 프로그램의 요청을 받아 Driver를 통해 Hardware를 움직입니다.
- **Pipeline Handler**: 장치 종류마다 다른 처리를 맡는 담당자입니다. 예를 들어 \`uvcvideo\` Handler는 USB 비디오 Class 카메라를 맡습니다.
- **Process**: 실행 중인 프로그램 하나입니다. 같은 프로그램을 두 번 실행하면 Process도 두 개가 됩니다.
- **Platform**: 카메라를 사용할 칩과 보드, 그 위에서 동작하는 Driver를 묶어 가리키는 말입니다.
- **Android Framework**: Android에서 Application과 HAL 사이에 있는 시스템 코드입니다. HAL에 카메라 목록 조회와 열기를 요청하고, Callback으로 상태 변화를 전달받습니다.
- **API**: 프로그램이 다른 Software의 기능을 정해진 방식으로 요청하고 사용할 수 있게 하는 접점입니다.
- **CPU**: CPU는 컴퓨터에서 프로그램의 명령을 실행하는 중앙 처리 장치입니다. 이 문맥에서는 호스트 CPU가 영상 처리 장치인 ISP를 제어하는 Platform에서만 IPA가 필요합니다.
- **CameraManager**: 프로그램이 libcamera에서 카메라를 찾고 목록을 관리할 때 사용하는 창구이며, 전용 Thread에서 동작합니다. 초기화가 성공해도 카메라 목록은 비어 있을 수 있으므로, 빈 목록이 나왔다면 장치 매칭과 카메라 등록 과정을 확인하세요.
- **V4L2**: Linux에서 프로그램이 카메라 같은 영상 장치를 제어하고 영상 데이터를 주고받을 때 사용하는 Kernel Interface입니다.
- **UVC**: 웹캠 같은 영상 장치가 범용 직렬 버스 연결을 통해 컴퓨터와 통신하는 방법을 정한 표준입니다.
- **HAL**: Android Framework와 카메라 구현 사이를 잇는 Hardware 추상화 계층입니다.
- **Buffer**: 데이터를 담아 두는 Memory 영역입니다. 영상 전체가 항상 하나의 Buffer에 담긴다고 가정하지 말고, 용도와 Format에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.
- **Thread**: Process 안에서 작업을 순서대로 실행하는 흐름입니다. 한 Process에 여러 개가 있을 수 있습니다.
- **IPA**: 카메라에서 얻은 통계를 바탕으로 노출이나 색 같은 화질 설정값을 계산하는 Module입니다. 영상 처리 Algorithm이 이 계산을 수행합니다.
- **CameraConfiguration**: CameraConfiguration은 여러 StreamConfiguration을 순서대로 담아 함께 검증하는 Object입니다. CameraConfiguration::validate가 Adjusted를 반환하면 설정이 조정된 것입니다. 적용하기 전에 바뀐 내용을 확인하세요.
- **Stream**: Stream은 카메라가 영상을 내보내는 출력 하나를 나타내는 Object입니다. Request는 이 출력에 사용할 Buffer와 Control 값을 담는 별도의 작업 단위입니다. 둘의 역할을 구분해 보세요.
- **Request**: Request는 촬영에 쓸 Buffer와 Control 값을 담아 카메라 Queue에 제출하는 작업 단위입니다. Camera::queueRequest가 0을 반환해도 촬영 처리가 끝난 것은 아닙니다. 완료 결과는 따로 확인하세요.
- **FrameBuffer**: FrameBuffer는 Frame을 담는 각 Plane의 Memory 배치와 촬영이 끝난 뒤의 Metadata를 함께 가진 Object입니다. 저장 영역의 배치와 촬영 결과는 서로 다른 정보이므로 각각 확인하세요.
- **FrameBufferAllocator**: Application이 다른 곳에서 Buffer를 구하기 어려울 때 카메라를 통해 Buffer를 만들 수 있는 선택적 할당기입니다.
- **FrameMetadata**: FrameMetadata에는 Buffer의 완료 상태와 순번, 시각, Plane별 사용 Byte가 담깁니다. Request의 상태만 보고 Frame이 유효하다고 판단하지 말고 FrameMetadata의 상태도 확인하세요.
- **USB**: 컴퓨터와 주변 장치를 연결하여 데이터를 주고받고 전원을 공급할 수 있게 하는 표준 규격입니다.
- **Format**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 흘려보낼 수 있습니다.
- **RkISP1**: Rockchip의 일부 칩 등에 들어가는 ISP와 이를 움직이는 Kernel Driver의 이름입니다. libcamera에는 이 ISP를 맡는 같은 이름의 Pipeline Handler가 있습니다.
- **RAW**: Sensor가 내보낸 데이터를 완성된 영상 Format으로 처리하기 전의 영상 데이터입니다. Sensor에 따라 Bayer 데이터나 단색 데이터 등이 될 수 있습니다.
- **CSI**: CSI는 카메라 Sensor의 영상 신호를 수신 장치로 전달하는 카메라 직렬 Interface입니다.
- **ISP**: 이미지 Sensor가 내보낸 원시 데이터를 색 보정과 잡음 제거 등을 거쳐 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.
- **RK3399**: Rockchip이 만든 프로세서 칩의 모델명으로, 연산 장치와 영상 관련 기능을 하나의 칩에 담고 있습니다.
- **Media Link**: 한 장치의 Source Pad와 다른 장치의 Sink Pad를 잇는 연결이며, 활성화 상태를 Flag로 나타냅니다.
- **DMA-BUF**: 장치와 Process가 File Descriptor를 통해 같은 Memory를 공유할 수 있게 하는 Linux Buffer Object입니다. 장치가 만든 Buffer를 내보내는 경우와 이미 있는 DMA-BUF를 가져오는 경우를 구분해 확인하세요.
- **Fence**: Fence는 앞선 작업이 끝났는지 알 수 있도록 준비 신호를 File Descriptor로 감싼 Object입니다. Buffer에 기존 Fence가 남아 있으면 Request::addBuffer()가 -EEXIST를 반환할 수 있습니다. Buffer를 다시 등록할 때 남아 있는 Fence를 확인하세요.
- **ID**: 여러 대상 가운데 특정한 하나를 구별하기 위해 붙이는 이름이나 번호입니다.
- **AI**: 학습, 추론, 판단처럼 사람의 지능이 필요한 작업을 컴퓨터가 수행하도록 만드는 기술입니다.
- **SDD**: Software의 구조, 구성 요소 사이의 관계, 동작 방식과 설계 이유를 정리한 설계 문서입니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

## Hardware 추상화와 지원 조건

구조가 복잡한 카메라는 여러 Hardware를 함께 제어해야 영상을 얻을 수 있습니다. 예를 들어 Sensor는 빛을 받아 영상 데이터를 내보내고, 수신부는 Sensor가 보낸 신호를 해석합니다. `ISP`는 Sensor의 원본 데이터를 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.

이 페이지에서 Application은 카메라를 사용하는 프로그램을 뜻합니다. libcamera는 장치마다 다른 Hardware의 처리를 담당해 Application이 같은 방식으로 카메라를 사용할 수 있도록 합니다.

예를 들어 영상 한 장을 받으려는 Application은 다음 순서를 따릅니다.

1. libcamera에서 카메라 목록을 가져옵니다.
2. 카메라 하나를 골라 사용권을 얻습니다. 이 단계를 획득이라고 합니다.
3. 받을 영상의 설정을 정하고 촬영을 요청합니다.
4. 영상을 요청한 Application이 처리를 마친 영상 한 장을 받으면 Frame 하나가 완료되었다고 합니다.

다만 libcamera가 모든 장치를 지원하는 것은 아닙니다. 지원 여부는 장치별로 다음과 같은 조건에 따라 달라집니다.

- Kernel Driver: 운영체제의 중심 부분에서 Hardware를 움직이는 코드입니다.
- Pipeline Handler: libcamera 안에서 장치 종류마다 다른 처리를 맡는 코드입니다. 줄여서 Handler라고 합니다.
- 빌드 구성: 소스 코드를 실행 파일과 Library로 만들 때 적용하는 설정입니다.

## Application 지원 기능과 연결 경로

libcamera를 쓰는 Application은 다음과 같은 기능을 사용할 수 있습니다.

- 시스템에 있는 카메라를 확인합니다. Kernel 장치가 지원하면 카메라가 연결되거나 분리될 때 알림도 받습니다.
- 카메라 한 대는 한 번에 한 Process만 사용할 수 있습니다. Process는 실행 중인 프로그램을 뜻합니다.
- 카메라 한 대에서 시스템이 허용하는 범위 안의 여러 영상 출력을 동시에 받습니다. 이 출력 하나를 Stream이라고 합니다.
- 영상 한 장마다 촬영 설정값을 지정합니다. 설정값을 얼마나 적용할 수 있는지는 Hardware와 그 아래 Software의 능력에 따라 다릅니다.
- 카메라가 어떤 기능을 지원하는지 조회합니다.
- 자동 노출, 자동 화이트 밸런스, 자동 초점을 뜻하는 `3A`의 각 기능은 Platform과 카메라에 따라 지원 여부가 다릅니다.

libcamera를 직접 호출하지 않고 다른 계층을 통해 사용하는 경로도 있습니다.

- `GStreamer`: 영상을 받고 전송하는 등의 처리를 연결해 구성하는 Framework입니다. 이 Framework에서 libcamera를 사용할 수 있습니다.
- `V4L2` 호환 계층: Linux의 영상 장치용 Kernel Interface인 `V4L2`를 쓰던 기존 Application이 libcamera를 사용할 수 있게 합니다.
- `Android Camera HAL`: Android의 시스템 코드와 카메라 구현 사이를 잇는 계층에서 사용합니다.

위의 내용은 프로젝트가 밝힌 의도와 범위입니다. 가능한 Stream 조합과 설정 항목은 장치마다 확인해야 합니다.

## 카메라 관리·장치 처리·영상 Algorithm의 분담

libcamera는 카메라 관리, 장치별 처리, 영상 Algorithm의 책임을 나눕니다. 장치마다 다른 부분을 공통 부분과 분리하려는 구조입니다.

각 부분은 다음과 같이 이어집니다.

1. `CameraManager`는 Application이 libcamera를 처음 사용하는 창구입니다. 카메라 목록을 관리하며, Kernel 장치가 지원하면 연결과 분리를 알립니다.
2. `Pipeline Handler`는 자신이 맡을 장치를 찾고, 그 장치를 카메라로 구성합니다. 맡을 장치를 찾는 일을 match라고 합니다.
3. Application은 목록에서 고른 `Camera`에 사용권 획득, 설정, 촬영을 요청합니다. `Camera`는 카메라 한 대를 나타내며, Application이 기능을 요청할 수 있는 API를 제공합니다.
4. 영상 데이터가 여러 Hardware를 거쳐 처리되는 경로를 Pipeline이라고 합니다. `Pipeline Handler`는 이 경로를 설정하고 실행합니다.
5. 필요한 Platform에서는 `IPA`가 `3A` 등의 Algorithm으로 `ISP`를 제어합니다. `IPA`는 화질 설정값을 계산하는 영상 처리 Algorithm을 담은 Module입니다. Platform은 칩, 보드, Driver를 묶어 가리킵니다.

모든 Request가 위의 구성 요소를 전부 거치는 것은 아닙니다. 특히 `IPA`는 컴퓨터의 중앙 처리 장치인 CPU가 `ISP`를 제어하는 Platform에만 필요합니다. `ISP`가 내장된 Sensor는 `IPA` Module로 제어하지 않습니다.

### Application에서 카메라까지의 연결 경로

카메라를 처음 연결할 때 어떤 Interface부터 사용해야 할지 막힐 수 있습니다. 기존 Application의 종류에 따라 libcamera까지 어떤 경로를 선택해야 할까요?

```mermaid
flowchart TB
  v1["C++ Application"]
  v2["libcamera"]
  v3["Python Application"]
  v4["Python 바인딩"]
  v5["V4L2 Application"]
  v6["V4L2 호환층"]
  v7["GStreamer Application"]
  v8["GStreamer 요소"]
  v9["Android Framework"]
  v10["Android HAL"]
  v11["Media Device"]
  v12["Video Device"]
  v13["V4L2 subdev"]
  v1 -->|"C++ 공개 API 직접 사용"| v2
  v3 -->|"Python 바인딩 사용"| v4
  v4 -->|"공개 API 연결"| v2
  v5 -->|"영상 장치 접근"| v6
  v6 -->|"호환 접근 전달"| v2
  v7 -->|"Capture 요소 사용"| v8
  v8 -->|"카메라 Capture 연결"| v2
  v9 -->|"카메라 HAL 사용"| v10
  v10 -->|"카메라 관리 연결"| v2
  v2 -->|"Media Device 제어"| v11
  v2 -->|"영상 장치 제어"| v12
  v2 -->|"하위 장치 제어"| v13
```

C++ Application은 공개 C++ Interface에서 시작합니다. Python Application은 선택적으로 제공되는 Python 바인딩의 CameraManager를 확인합니다. 기존 Video4Linux2 영상 Application에서 V4L2 호환층을 사용하려면 호환 공유 Library를 설치해야 합니다. 그리고 대상 Process를 실행할 때 LD_PRELOAD로 이 Library를 불러옵니다. 호환층은 화상회의용 UVC 카메라 수준의 기능을 목표로 가능한 범위에서 지원합니다. 따라서 모든 V4L2 기능이나 Application의 동작을 보장하지는 않습니다. GStreamer Application은 Capture 요소를, Android 카메라 Framework는 Hardware 추상화 계층인 Android HAL을 거칩니다. 호환층은 장치 번호와 Camera의 SystemDevices 속성을 대조하고 처음 일치하는 항목을 선택합니다. 따라서 여러 카메라가 Node를 공유한다면 Mapping에 주의해야 합니다. libcamera는 사용자 공간에서 Kernel의 Media Controller, V4L2 Video Device, V4L2 subdev Interface를 통해 장치를 제어합니다.

### 공개 API와 장치별 처리의 책임

카메라는 목록에 보이는데 첫 영상이 오지 않을 때가 있습니다. 공개 Interface 뒤에서 어느 구성 요소가 장치별 동작을 맡을까요?

```mermaid
flowchart TB
  v1["Application"]
  v2["공개 API"]
  v3["CameraManager"]
  v4["Camera"]
  v5["관리자 Thread"]
  v6["Pipeline Handler"]
  v7["공통 코어"]
  v8["지원 Class"]
  v9["V4L2 Driver"]
  v10["IPA"]
  v11["IPA 관리자"]
  v12["IPA Process 격리"]
  v1 -->|"카메라 기능 사용"| v2
  v2 -->|"카메라 목록 관리"| v3
  v2 -->|"설정과 촬영 접근"| v4
  v3 -->|"관리자 Thread 시작"| v5
  v3 -->|"장치별 Handler 생성"| v6
  v4 -->|"공통 카메라 처리"| v7
  v7 -->|"장치별 처리 위임"| v6
  v6 -->|"공통 지원 기능 사용"| v8
  v6 -->|"Kernel 장치 제어"| v9
  v6 -->|"영상 Algorithm 연동"| v10
  v3 -->|"IPA 관리자 초기화"| v11
  v11 -->|"서명과 강제 격리 설정에 따른 선택"| v12
```

먼저 카메라 목록을 관리하는 CameraManager::start와 CameraManager::cameras를 확인합니다. 이어서 개별 카메라를 나타내는 Camera의 설정과 Request 제출을 확인합니다. 공통 코어는 장치별 처리를 PipelineHandler에 맡기고, 지원 Class는 Kernel Interface와 Buffer 관리 같은 공통 작업을 돕습니다. CameraManager는 별도 Thread에서 초기화와 이벤트를 처리합니다. 호스트가 제어하는 영상 처리 장치가 필요한 경우에는 영상 처리 Algorithm인 IPA를 연동합니다. IPAManager::createIPA는 강제 격리가 설정되지 않고 Module 서명이 유효할 때 같은 Process의 Thread 방식을 선택합니다. 강제 격리, 공개키 부재 또는 서명 검증 실패 시에는 별도 Process의 격리 방식을 선택하며, 이때 Process 간 통신인 IPC가 필요합니다. Proxy를 불러오지 못하면 IPA 생성은 실패합니다.

### 설정과 Request Object의 참조와 수명

Request를 만들었는데 어떤 Buffer를 언제까지 유지해야 할지 헷갈릴 수 있습니다. 설정과 Stream, Request는 서로 무엇을 참조할까요?

```mermaid
flowchart TB
  v1["CameraManager"]
  v2["Camera"]
  v3["카메라 설정"]
  v4["Stream 설정"]
  v5["Stream"]
  v6["카메라 속성"]
  v7["Control 목록"]
  v8["Request"]
  v9["FrameBuffer"]
  v10["Buffer 할당자"]
  v11["Metadata"]
  v1 -->|"카메라 공유 참조"| v2
  v2 -->|"설정 후보 생성"| v3
  v3 -->|"Stream 설정 포함"| v4
  v4 -->|"적용된 Stream 연결"| v5
  v2 -->|"카메라 Stream 제공"| v5
  v2 -->|"수명 동안 정적 속성"| v6
  v2 -->|"지원 제어와 제약 제공"| v7
  v2 -->|"호출자 소유 Request 생성"| v8
  v8 -->|"Stream별 Buffer 연결"| v5
  v8 -->|"완료까지 Buffer 참조"| v9
  v10 -->|"선택적 Buffer 할당"| v9
  v8 -->|"Request 결과 정보"| v11
```

CameraManager::cameras로 얻은 Camera에서 Camera::generateConfiguration을 호출하고, CameraConfiguration에 담긴 StreamConfiguration을 검증한 뒤 적용된 Stream을 확인합니다. Camera::createRequest가 반환한 Request는 호출자가 소유하며, Request::addBuffer는 각 Stream에 최대 한 개의 FrameBuffer 참조를 연결하므로 Request 완료까지 Buffer를 유지해야 합니다. FrameBufferAllocator는 선택 사항입니다. 이 할당자가 할당한 Buffer는 해당 Stream을 free하거나 할당자를 파괴하면 무효가 됩니다. Camera의 지원 Controls와 Properties는 카메라 수명 동안 일정하고, Request의 Controls와 Metadata는 Request별 값이며 FrameBuffer의 FrameMetadata는 Buffer 완료부터 재사용 또는 삭제 전까지 유효합니다. CameraManager를 중지하기 전에는 카메라를 반환해야 하며 중지 후에는 관리자 자원을 유효하다고 간주할 수 없습니다.

### 카메라 발견부터 촬영 시작까지

카메라 목록에는 장치가 보이지만 첫 Frame이 오지 않을 수 있습니다. 발견 이후 어느 단계까지 성공했는지 어떻게 구분할까요?

```mermaid
flowchart TB
  v1["CameraManager"]
  v2["장치 열거"]
  v3["Handler 매칭"]
  v4["카메라 등록"]
  v5["독점 획득"]
  v6["설정 후보"]
  v7["설정 검증"]
  v8["설정 적용"]
  v9["Buffer 준비"]
  v10["촬영 시작"]
  v11["실패 확인"]
  v1 -->|"장치 열거 시작"| v2
  v2 -->|"Handler 매칭 시도"| v3
  v3 -->|"일치 카메라 등록"| v4
  v4 -->|"카메라 독점 획득"| v5
  v5 -->|"Stream 설정 후보 생성"| v6
  v6 -->|"후보 검증과 조정"| v7
  v7 -->|"유효한 설정 적용"| v8
  v8 -->|"Active Stream Buffer 준비"| v9
  v9 -->|"촬영 시작"| v10
  v7 -->|"유효하지 않은 후보"| v11
  v10 -->|"시작 실패 반환"| v11
```

CameraManager::start의 장치 열거와 PipelineHandler의 매칭 및 등록을 확인한 다음 Camera::acquire의 독점 획득 결과를 확인합니다. 다른 사용자가 이미 획득했거나 같은 Handler의 카메라가 다른 libcamera Instance에서 사용 중이면 획득이 실패할 수 있으며, 목록에서 카메라를 볼 수 있다는 사실만으로 사용권이 보장되지는 않습니다. 선호 Handler 목록이 존재하면 그 목록만 순서대로 시도하므로 빈 목록이나 알 수 없는 이름도 발견 결과에 영향을 줍니다. Camera::generateConfiguration으로 후보를 만든 뒤 CameraConfiguration::validate의 반환값을 확인합니다. Valid는 변경 없이 유효하다는 뜻입니다. Adjusted는 조정 후 유효하다는 뜻이고, Invalid는 조정할 수 없다는 뜻입니다. Adjusted일 때는 값이 바뀌거나 Stream이 제거될 수 있으므로 Application의 요구에 맞는지 확인합니다. 이어서 Camera::configure, Buffer 준비, Camera::start의 반환값을 차례로 확인합니다. Camera::configure는 완전히 유효한 설정만 받으며 검증을 통과한 설정도 적용 단계에서 실패할 수 있습니다. 예를 들어 USB 영상 장치 규격인 UVC에서는 검증할 때 Stream을 하나로 제한합니다. 필요한 경우 장치를 잠시 열어 Format도 시험합니다. 따라서 장치를 발견하거나 설정 후보를 만들었다고 해서 설정이 성공하는 것은 아닙니다. Request 제출 시에는 Camera::queueRequest가 생성 카메라, 대기 상태, 원래 Control 맵, Buffer와 Active Stream을 검사합니다.

### UVC의 한 Frame Request와 완료

UVC(USB Video Class)는 USB 카메라 같은 영상 장치를 위한 표준 규격입니다. 여기서는 실행 중인 UVC 카메라의 단일 Stream에 Application이 Fence 없는 Buffer 한 개를 담은 Request를 보내는 정상 사례를 따라갑니다. 첫 Frame이 오지 않을 때는 Request 접수, 장치 제출, Buffer 회수, Request 완료를 서로 다른 확인 지점으로 보아야 합니다.

```mermaid
flowchart TB
  v1["Application"]
  v2["Request"]
  v3["Camera"]
  v4["Pipeline Handler"]
  v5["V4L2 Driver"]
  v6["카메라 Hardware"]
  v7["FrameBuffer"]
  v1 -->|"Buffer를 담아 구성"| v2
  v1 -->|"Request Queue 등록"| v3
  v3 -->|"비동기 처리 전달"| v4
  v4 -->|"Buffer 제출"| v5
  v6 -->|"Capture 영상이 담김"| v7
  v5 -->|"dequeue 뒤 준비 통지"| v4
  v4 -->|"Request 완료 처리"| v3
  v3 -->|"완료 Signal 전달"| v1
```

queueRequest가 0을 반환했다는 것은 비동기 처리로 넘겼다는 뜻입니다. 장치에 제출했거나 Capture에 성공했다는 뜻은 아닙니다. Buffer 완료 Signal인 bufferCompleted와 Request 완료 Signal인 requestCompleted는 서로 다르며, Application은 통지를 받아도 Request의 상태와 FrameBuffer의 Metadata 상태에서 취소나 오류 여부를 확인해야 합니다.

통지가 없으면 먼저 Request가 준비되고 Buffer가 제출되었는지 확인합니다. 다음으로 V4L2VideoDevice가 처리된 Buffer를 dequeue로 돌려받았는지, 그 Buffer를 bufferReady Signal로 UVC의 Pipeline Handler에 중계했는지 확인합니다. 완료한 Request를 다시 제출하려면 Pending 상태와 사용할 Buffer를 다시 갖추어야 합니다.

Fence는 Buffer를 사용해도 되는 시점을 알리는 동기화 신호입니다. PipelineHandler::doQueueRequests는 Queue 선두 Request의 준비가 끝나지 않으면 뒤의 준비된 Request도 기다리게 합니다. 기다림 자체가 취소를 뜻하지는 않지만, Fence에 정상적으로 신호가 전달되지 않아 준비에 실패하거나 Timeout이 발생하면 해당 Request는 취소됩니다. 준비 실패로 FrameBuffer에 Fence가 남았다면 FrameBuffer::releaseFence로 회수하고 적절히 처리한 뒤 Buffer를 다시 사용해야 합니다. 취소된 Request도 완료 통지를 받으므로 상태를 확인합니다. Request::reuse의 ReuseBuffers는 기존 Buffer 연결을 유지하지만 Fence는 재사용하지 않으므로 Fence를 사용하는 경우에는 이 옵션을 사용하지 말고 필요한 Buffer와 Fence를 다시 추가합니다.

### RkISP1 비RAW 영상의 제어 되먹임

영상이 나오더라도 밝기나 색이 기대와 다를 수 있습니다. RkISP1의 비RAW 경로 중 Sensor 신호가 CSI 수신부를 거치고 별도의 Distortion Correction 장치 없이 영상 Buffer를 받는 경우를 살펴봅니다. 이 경로에서 영상 통계는 어떻게 다음 제어로 이어질까요?

```mermaid
flowchart TB
  v1["Sensor"]
  v2["CSI 수신부"]
  v3["영상 처리 장치"]
  v4["FrameBuffer"]
  v5["영상 통계"]
  v6["IPA"]
  v7["Request"]
  v8["처리 Parameter"]
  v9["지연 제어"]
  v10["Request Metadata"]
  v1 -->|"수신부 연결 시 Sensor 신호"| v2
  v2 -->|"수신부 연결 시 ISP 입력"| v3
  v3 -->|"처리 영상 출력"| v4
  v3 -->|"비RAW 영상 통계"| v5
  v5 -->|"통계 처리 전달"| v6
  v7 -->|"Request 제어 전달"| v6
  v6 -->|"영상 처리 값 계산"| v8
  v8 -->|"Handler가 Buffer Queue 제출"| v3
  v6 -->|"Sensor 제어 Queue"| v9
  v9 -->|"지연 고려 제어 적용"| v1
  v6 -->|"처리 Metadata 통지"| v10
  v10 -->|"Request 결과에 병합"| v7
```

PipelineHandlerRkISP1::initLinks에서 Sensor부터 영상 처리 장치인 ISP까지의 경로와 연결된 CSI 수신부가 있는지 확인합니다. 비RAW 경로에서는 통계 Buffer의 bufferReady Signal이 PipelineHandlerRkISP1::statBufferReady에 연결되고, 이 Function은 통계 Buffer와 Sensor 제어 이력을 IPA의 IPARkISP1::processStats에 전달합니다. IPARkISP1::processStats는 활성 Algorithm을 실행한 뒤 setSensorControls와 metadataReady Signal로 Sensor 제어와 Metadata를 전달합니다. 지원 기능 표는 RK3399와 RK3288에서 자동 이득 제어 통계와 자동 화이트밸런스가 지원된다고 표시하지만, 이 표만으로 특정 카메라의 자동 노출 동작이나 모든 자동 제어 기능을 보장할 수는 없습니다. DelayedControls는 Sensor별 지연과 Frame 시작을 고려해 제어를 적용합니다. 다만 IPARkISP1::setControls에는 Frame 번호가 부정확할 수 있다는 미완료 사항이 있으므로 정확한 적용 Frame을 단정할 수 없습니다. 통계 Buffer가 취소되면 Metadata 처리는 끝난 것으로 표시합니다. Request를 완료하려면 모든 Request Buffer와 Metadata의 처리를 마치고 비RAW Parameter도 회수해야 합니다.

아래 표에서 살펴볼 구성 요소에 맞는 장을 찾을 수 있습니다.

| 구성 요소 | For Vendors | For Developers |
| --- | --- | --- |
| CameraManager | [지원 첫 점검](https://ttolsun.github.io/libcamera-sdd/first-camera-check-vendors.html) | [카메라 목록과 획득](https://ttolsun.github.io/libcamera-sdd/first-camera-check-developers.html) |
| Pipeline Handler | [공급사 Handler 도입](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-vendors.html) | [Handler 매칭과 점유](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-developers.html) |
| CameraManager | [외장 카메라 알림·열기](https://ttolsun.github.io/libcamera-sdd/hotplug-exclusive-access-vendors.html) | [카메라 알림·열기](https://ttolsun.github.io/libcamera-sdd/hotplug-exclusive-access-developers.html) |
| Camera | [동시 Stream 조합](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-vendors.html) | [Stream 후보 생성·검증](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-developers.html) |
| 카메라 Hardware | [새 Sensor 도입 조건](https://ttolsun.github.io/libcamera-sdd/sensor-configuration-validation-vendors.html) | [Sensor Format 선택·적용](https://ttolsun.github.io/libcamera-sdd/sensor-configuration-validation-developers.html) |
| V4L2 Driver | [경로 설정과 재시도](https://ttolsun.github.io/libcamera-sdd/media-links-format-negotiation-vendors.html) | [Media Link 활성화·Format 전파](https://ttolsun.github.io/libcamera-sdd/media-links-format-negotiation-developers.html) |
| FrameBuffer | [DMA-BUF 공급과 회수](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-vendors.html) | [Buffer 처리](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html) |
| FrameBuffer | [Fence 책임 분담](https://ttolsun.github.io/libcamera-sdd/fence-ownership-vendors.html) | [Fence 소유권과 회수](https://ttolsun.github.io/libcamera-sdd/fence-ownership-developers.html) |
| Request | [Request 용량과 완료 순서](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html) | [Request Queue 구현](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html) |
| Request | [재시작 회수 판정](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-vendors.html) | [취소와 재사용 추적](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html) |
| Camera | [전환 실패 복구 판정](https://ttolsun.github.io/libcamera-sdd/reconfigure-request-validation-vendors.html) | [재설정 실패 추적](https://ttolsun.github.io/libcamera-sdd/reconfigure-request-validation-developers.html) |

## 설치와 첫 Frame 확인

터미널에서 명령을 실행할 줄 알면 따라 할 수 있습니다. 아래 순서는 Debian/Ubuntu를 기준으로 합니다.

1. 다음 패키지를 설치합니다.
2. 컴파일러: `g++` 또는 `clang`
3. 빌드 도구: `meson`(1.0.1 이상), `ninja-build`, `pkg-config`
4. libcamera에 필요한 패키지: `libyaml-dev`, `python3-yaml`, `python3-ply`, `python3-jinja2`
5. 시험 프로그램 `cam`에 필요한 패키지: `libevent-dev`
6. `git clone`으로 https://gitlab.freedesktop.org/camera/libcamera.git 저장소를 받고, 받은 `libcamera` 폴더로 이동합니다. 새로 받은 폴더에서 `git switch --detach 9b18b4427c28a51ceb895f92847adc5f60cfbdfd` 명령으로 문서 기준 커밋으로 전환합니다.
7. 빌드를 설정합니다.

```
meson setup build
```

1. 빌드하고 설치합니다.

```
ninja -C build install
```

1. 카메라 목록을 확인합니다. `cam`은 libcamera를 시험하는 명령행 프로그램입니다.

```
cam -l
```

`Available cameras:`만 나오고 항목이 없을 수 있습니다. 이 출력만으로는 원인이나 미지원 여부를 확정할 수 없습니다.

첫 성공의 기준으로 다음 세 단계를 차례로 확인해 기록합니다. 단계를 나누면 어디까지 성공했는지 알 수 있습니다.

1. `cam -l`의 출력에 카메라 항목이 보입니다.
2. 그 카메라의 획득이 성공합니다.
3. Frame 1개가 완료됩니다.

[획득과 Frame 완료의 상세 확인 방법](https://ttolsun.github.io/libcamera-sdd/first-camera-check-vendors.html#first-success-boundaries)

## 고객사용 도입·지원 판단

먼저 대상 장치와 구성, 필요한 사용 조건을 정합니다. 그런 다음 목록 표시부터 촬영 결과까지 관찰한 사실과 아직 확인하지 못한 조건을 구분해 판단합니다. 각 장에서 제품의 지원 여부와 시험 결과를 살펴보세요. 동작이 달라지는 원리를 알고 싶다면 해당 주제의 개발자용 설명으로 이동하세요.

도입 후보 장치가 있다면, 그 장치가 지원 범위의 어디에 속하는지 먼저 분류해야 합니다. 그래서 후보 장치가 있는 담당자는 아래 목록에서 [카메라 목록과 지원 범위를 다루는 장](https://ttolsun.github.io/libcamera-sdd/first-camera-check-vendors.html)을 먼저 읽으시면 됩니다.

- [카메라 목록이 비어 있어 지원 여부를 알 수 없을 때](https://ttolsun.github.io/libcamera-sdd/first-camera-check-vendors.html): 지원 범위를 분류하고 첫 성공의 조건을 판단할 수 있습니다. 관찰한 결과에 따라 다음에 할 행동도 정할 수 있습니다.
- [공급사가 만든 Handler를 도입하려 할 때](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-vendors.html): 도입의 성공 조건과 장치가 인식되지 않을 때의 확인 사항을 판단할 수 있습니다. 장치가 반환되는 시점도 판단할 수 있습니다.
- [외장 카메라의 제공 여부를 정하려 할 때](https://ttolsun.github.io/libcamera-sdd/hotplug-exclusive-access-vendors.html): Android에서의 외장·내장 분류와 동시 사용 범위를 판단할 수 있습니다. 카메라 알림을 받은 뒤 열기에 실패할 때의 대처도 확인할 수 있습니다.
- [원본 영상과 화면 표시용 영상을 함께 받아야 할 때](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-vendors.html): 대상 보드가 이 조합을 지원하는지와 적용을 중단할 조건을 판단할 수 있습니다. Sensor의 원본 데이터는 RAW라고 합니다.
- [새 보드에 새 Sensor를 도입하려 할 때](https://ttolsun.github.io/libcamera-sdd/sensor-configuration-validation-vendors.html): 영상 출력 외에 더 받아야 하는 자료를 판단할 수 있습니다. 도입을 결정하기 전에 남은 확인 항목도 판단할 수 있습니다.
- [Sensor에서 영상 입력 장치까지의 경로 설정이 실패할 때](https://ttolsun.github.io/libcamera-sdd/media-links-format-negotiation-vendors.html): 설정 결과를 정상으로 볼 조건과 재시도 전의 확인 사항을 판단할 수 있습니다. 시험 결과를 믿을 수 있는 범위도 판단할 수 있습니다.
- [첫 Frame이 오지 않는 상황에 대비해 인수 조건을 정할 때](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-vendors.html): USB 웹캠 같은 영상 장치의 통신 표준인 UVC를 쓰는 카메라가 대상입니다. 영상 한 장을 담는 Memory인 Buffer의 인수 조건과 실패 뒤의 회수 책임, 공급사에 요청할 실제 값을 판단할 수 있습니다.
- [영상 Memory를 써도 된다는 신호가 제때 오지 않을 때](https://ttolsun.github.io/libcamera-sdd/fence-ownership-vendors.html): 이 준비 신호인 Fence를 누가 정리해야 하는지와, Timeout으로 Request가 취소된 뒤에 영상 Memory를 다시 사용할 수 있는 조건을 판단할 수 있습니다.
- [동시 Request 수와 완료 순서를 정할 때](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html): 동시 Request 수와 완료 통지 순서를 제품 요구로 정하고 실제 장치에서 시험합니다.
- [카메라를 멈췄다가 다시 켜는 제품의 합격 여부를 정할 때](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-vendors.html): 중지 뒤 회수 누락과 반복 재시작을 판정하는 기준, 적용 보류 조건, 시험 기록을 정리합니다.
- [미리보기 설정 전환이 실패한 뒤 제품의 복구 절차와 합격 기준을 정할 때](https://ttolsun.github.io/libcamera-sdd/reconfigure-request-validation-vendors.html): 설정 전환이 실패한 뒤 Request 제출을 보류하는 조건과 안전한 복구 시험의 순서, 중단 기준, 기록 항목을 정리합니다.

## 개발자용 실행 흐름·실패 추적

카메라를 발견해 등록할 때, 설정을 적용할 때, Request를 접수해 장치에 제출할 때처럼 결과가 갈리는 경계를 찾아보세요. 각 경계에서 입력과 상태, 반환값과 통지 기록을 비교합니다. 그런 다음 해당 동작을 처음 설명한 장에서 구현과 다음 확인 지점을 따라가세요.

- [카메라 목록이 비거나 획득이 실패할 때](https://ttolsun.github.io/libcamera-sdd/first-camera-check-developers.html): 목록이 만들어지고 카메라의 사용권을 얻는 순서를 추적할 수 있습니다. 사용권을 반환할 책임이 어디에 있는지도 확인할 수 있습니다.
- [Handler가 장치를 찾고 사용하는 과정을 알아야 할 때](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-developers.html): Handler의 등록과 생성부터 장치를 차지해 쓰다가 반환하기까지를 추적할 수 있습니다. 카메라의 식별 이름인 ID가 중복될 때의 처리도 확인할 수 있습니다.
- [Android에서 외장 카메라의 알림이나 열기에 문제가 있을 때](https://ttolsun.github.io/libcamera-sdd/hotplug-exclusive-access-developers.html): 카메라의 등록, 알림, 열기, 제거 순서를 추적할 수 있습니다. 실패한 뒤의 상태와 동시 실행의 위험도 확인할 수 있습니다.
- [요청한 영상 출력의 설정이나 배정이 실패할 때](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-developers.html): 설정 후보를 생성하고 검증하는 순서와 Hardware별 출력 배정 규칙을 추적할 수 있습니다. Request의 처리 순서도 확인할 수 있습니다.
- [Sensor에 영상의 크기와 데이터 표현 방식을 적용하지 못할 때](https://ttolsun.github.io/libcamera-sdd/sensor-configuration-validation-developers.html): Platform별 선택·적용 순서와 실패 뒤에 남는 상태를 추적할 수 있습니다. 새 Sensor의 요구사항도 확인할 수 있습니다.
- [장치 사이의 연결을 켠 뒤 Format 설정이 실패할 때](https://ttolsun.github.io/libcamera-sdd/media-links-format-negotiation-developers.html): 데이터 경로를 찾고 연결을 켠 뒤 Format을 맞추는 호출 순서를 추적할 수 있습니다. Format은 영상의 크기와 데이터 표현 방식이며, 실패한 뒤에 남는 상태도 확인할 수 있습니다.
- [UVC 카메라의 Buffer 처리가 실패할 때](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html): 영상을 담을 Memory를 마련해 장치에 맡기고 돌려받는 호출 순서를 추적할 수 있습니다. 단계별 실패 원인과 실패한 뒤에 남는 상태도 확인할 수 있습니다.
- [영상 Memory의 등록이 거절되거나 준비 신호를 기다리던 Request가 취소될 때](https://ttolsun.github.io/libcamera-sdd/fence-ownership-developers.html): 앞선 작업이 Memory 사용을 끝냈음을 알리는 Fence의 등록, 대기, 회수 순서를 추적하고 결과별로 누가 정리해야 하는지 확인할 수 있습니다.
- [뒤 Request의 Buffer가 먼저 끝날 때](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html): Request를 준비해 장치에 등록하는 단계부터 Buffer가 완료되고 순서에 따라 신호를 보내기까지 코드를 따라갑니다.
- [중지 뒤 Request를 다시 제출하는 코드를 바꾸거나 실패를 추적할 때](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html): 중지 호출에 따른 상태 전이부터 대기 중인 Request의 취소, 지연된 Callback, Fence와 재제출 실패까지 관련 Function을 따라가며 추적합니다.
- [설정 실패 뒤 이전 Request의 거절 여부나 오류 코드의 원인을 추적할 때](https://ttolsun.github.io/libcamera-sdd/reconfigure-request-validation-developers.html): configure()의 실패 지점부터 queueRequest()의 검사와 V4L2CameraProxy의 오류 변환까지 따라갑니다.

## 기준 버전과 확인 한계

이 문서는 공개 libcamera v0.8.0, 커밋 `9b18b442`를 기준으로 설명합니다. AI가 생성한 비공식 SDD입니다. SDD는 Software의 구조와 동작을 정리한 설계 문서입니다. 실제 장치의 지원 여부와 동작은 적용할 제품에서 확인해야 합니다.
