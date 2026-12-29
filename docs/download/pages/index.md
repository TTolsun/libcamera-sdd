# 문서 안내

검토용 문서

이 문서는 libcamera 공개 예제를 대상으로, 카메라가 발견되고 설정되어 프레임이 돌아오기까지의 동작과 그 사이에서 확인할 지점을 설명합니다.

<details open>
<summary>이 문서의 용어: libcamera, 센서, 커널, 파이프라인 핸들러 외 31개</summary>

- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 오픈 소스 라이브러리입니다.
- **센서**: 빛을 받아 픽셀 값으로 바꾸어 영상 데이터를 내보내는 부품입니다.
- **커널**: 운영체제의 중심 부분입니다. 프로그램의 요청을 받아 드라이버를 통해 하드웨어를 움직입니다.
- **파이프라인 핸들러**: 장치 종류마다 다른 처리를 맡는 담당자입니다. 예를 들어 \`uvcvideo\` 핸들러는 USB 비디오 클래스 카메라를 맡습니다.
- **프로세스**: 실행 중인 프로그램 하나입니다. 같은 프로그램을 두 번 실행하면 프로세스도 두 개가 됩니다.
- **플랫폼**: 카메라를 사용할 칩과 보드, 그 위에서 동작하는 드라이버를 묶어 가리키는 말입니다.
- **API**: 프로그램이 다른 소프트웨어의 기능을 정해진 방식으로 요청하고 사용할 수 있게 하는 접점입니다.
- **CPU**: CPU는 컴퓨터에서 프로그램의 명령을 실행하는 중앙 처리 장치입니다. 이 문맥에서는 호스트 CPU가 영상 처리 장치인 ISP를 제어하는 플랫폼에서만 IPA가 필요합니다.
- **`CameraManager`**: 프로그램이 libcamera에서 카메라를 찾고 목록을 관리할 때 사용하는 창구이며, 전용 스레드에서 동작합니다. 초기화가 성공해도 카메라 목록은 비어 있을 수 있으므로, 빈 목록이 나왔다면 장치 매칭과 카메라 등록 과정을 확인하세요.
- **V4L2**: Linux에서 프로그램이 카메라 같은 영상 장치를 제어하고 영상 데이터를 주고받을 때 사용하는 커널 인터페이스입니다.
- **UVC**: 웹캠 같은 영상 장치가 범용 직렬 버스 연결을 통해 컴퓨터와 통신하는 방법을 정한 표준입니다.
- **HAL**: Android 프레임워크와 카메라 구현 사이를 잇는 하드웨어 추상화 계층입니다.
- **버퍼**: 데이터를 담아 두는 메모리 영역입니다. 영상 전체가 항상 하나의 버퍼에 담긴다고 가정하지 말고, 용도와 포맷에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.
- **스레드**: 프로세스 안에서 작업을 순서대로 실행하는 흐름입니다. 한 프로세스에 여러 개가 있을 수 있습니다.
- **IPA**: 카메라에서 얻은 통계를 바탕으로 노출이나 색 같은 화질 설정값을 계산하는 모듈입니다. 영상 처리 알고리즘이 이 계산을 수행합니다.
- **`CameraConfiguration`**: `CameraConfiguration`은 여러 `StreamConfiguration`을 순서대로 담아 함께 검증하는 객체입니다. `CameraConfiguration::validate`가 `Adjusted`를 반환하면 설정이 조정된 것입니다. 적용하기 전에 바뀐 내용을 확인하세요.
- **스트림**: 스트림은 카메라가 영상을 내보내는 출력 하나를 나타내는 객체입니다. Request는 이 출력에 사용할 버퍼와 제어 값을 담는 별도의 작업 단위입니다. 둘의 역할을 구분해 보세요.
- **Request**: Request는 촬영에 쓸 버퍼와 제어 값을 담아 카메라 큐에 제출하는 작업 단위입니다. `Camera::queueRequest`가 0을 반환해도 촬영 처리가 끝난 것은 아닙니다. 완료 결과는 따로 확인하세요.
- **`FrameBuffer`**: `FrameBuffer`는 프레임을 담는 각 플레인의 메모리 배치와 촬영이 끝난 뒤의 메타데이터를 함께 가진 객체입니다. 저장 영역의 배치와 촬영 결과는 서로 다른 정보이므로 각각 확인하세요.
- **`FrameBufferAllocator`**: 앱이 다른 곳에서 버퍼를 구하기 어려울 때 카메라를 통해 버퍼를 만들 수 있는 선택적 할당기입니다.
- **`FrameMetadata`**: `FrameMetadata`에는 버퍼의 완료 상태와 순번, 시각, 플레인별 사용 바이트가 담깁니다. Request의 상태만 보고 프레임이 유효하다고 판단하지 말고 `FrameMetadata`의 상태도 확인하세요.
- **USB**: 컴퓨터와 주변 장치를 연결하여 데이터를 주고받고 전원을 공급할 수 있게 하는 표준 규격입니다.
- **포맷**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 패드의 포맷이 맞아야 영상을 흘려보낼 수 있습니다.
- **RkISP1**: Rockchip의 일부 칩 등에 들어가는 ISP와 이를 움직이는 커널 드라이버의 이름입니다. libcamera에는 이 ISP를 맡는 같은 이름의 파이프라인 핸들러가 있습니다.
- **RAW**: 센서가 내보낸 데이터를 완성된 영상 포맷으로 처리하기 전의 영상 데이터입니다. 센서에 따라 베이어 데이터나 단색 데이터 등이 될 수 있습니다.
- **CSI**: CSI는 카메라 센서의 영상 신호를 수신 장치로 전달하는 카메라 직렬 인터페이스입니다.
- **ISP**: 이미지 센서가 내보낸 원시 데이터를 색 보정과 잡음 제거 등을 거쳐 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.
- **RK3399**: Rockchip이 만든 프로세서 칩의 모델명으로, 연산 장치와 영상 관련 기능을 하나의 칩에 담고 있습니다.
- **미디어 링크**: 한 장치의 소스 패드와 다른 장치의 싱크 패드를 잇는 연결이며, 활성화 상태를 플래그로 나타냅니다.
- **DMA-BUF**: 장치와 프로세스가 파일 디스크립터를 통해 같은 메모리를 공유할 수 있게 하는 Linux 버퍼 객체입니다. 장치가 만든 버퍼를 내보내는 경우와 이미 있는 DMA-BUF를 가져오는 경우를 구분해 확인하세요.
- **Fence**: Fence는 앞선 작업이 끝났는지 알 수 있도록 준비 신호를 파일 디스크립터로 감싼 객체입니다. 버퍼에 기존 Fence가 남아 있으면 `Request::addBuffer()`가 `-EEXIST`를 반환할 수 있습니다. 버퍼를 다시 등록할 때 남아 있는 Fence를 확인하세요.
- **libcamerify**: libcamerify는 V4L2 호환 계층을 미리 불러온 상태로 앱을 실행하는 스크립트입니다.
- **match**: 핸들러가 자신이 맡을 장치를 찾아 카메라를 구성해 보는 단계입니다.
- **AI**: 학습, 추론, 판단처럼 사람의 지능이 필요한 작업을 컴퓨터가 수행하도록 만드는 기술입니다.
- **SDD**: 소프트웨어의 구조, 구성 요소 사이의 관계, 동작 방식과 설계 이유를 정리한 설계 문서입니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

고객사 개발자는 구현하려는 기능에서 출발해 제품의 기본 제공 범위와 맡을 부분을 찾으시고, 신입 개발자는 한 프레임의 흐름을 따라가며 책임을 나눈 이유를 익혀 주십시오.

## 하드웨어 추상화와 지원 조건

구조가 복잡한 카메라는 여러 하드웨어를 함께 제어해야 영상을 얻을 수 있습니다. 예를 들어 센서는 빛을 받아 영상 데이터를 내보내고, 수신부는 센서가 보낸 신호를 해석합니다. `ISP`는 센서의 원본 데이터를 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.

하드웨어 구성은 장치마다 달라 장치에 맞춘 처리가 필요한 경우가 많습니다. libcamera는 이런 차이를 감추고 카메라를 사용하는 앱에 일관된 사용 방법을 제공합니다.

예를 들어 영상 한 장을 받으려는 앱은 다음 순서를 따릅니다.

1. libcamera에서 카메라 목록을 가져옵니다.
2. 카메라 하나를 골라 사용권을 얻습니다. 이 단계를 획득이라고 합니다.
3. 받을 영상의 설정을 정하고 촬영을 요청합니다.
4. 영상을 요청한 앱이 처리를 마친 영상 한 장을 받으면 프레임 하나가 완료되었다고 합니다.

다만 libcamera가 모든 장치를 지원하는 것은 아닙니다. 지원 여부는 장치별로 다음과 같은 조건에 따라 달라집니다.

- 커널 Driver: 운영체제의 중심 부분에서 하드웨어를 움직이는 코드입니다.
- 파이프라인 Handler: libcamera 안에서 장치 종류마다 다른 처리를 맡는 코드이며, 줄여서 핸들러라고 합니다.
- 빌드 구성: 소스 코드를 실행 파일과 라이브러리로 만들 때 적용하는 설정입니다.

## 앱 지원 기능과 연결 경로

libcamera를 쓰는 앱은 다음과 같은 기능을 사용할 수 있습니다.

- 시스템에 있는 카메라를 확인합니다. 커널 장치가 지원하면 카메라가 연결되거나 분리될 때 알림도 받습니다.
- 카메라 한 대는 한 번에 한 프로세스만 사용합니다.
- 카메라 한 대에서 시스템이 허용하는 범위 안의 여러 영상 출력을 동시에 받습니다. 이 출력 하나를 스트림이라고 합니다.
- 영상 한 장마다 촬영 설정값을 지정합니다. 설정값을 얼마나 적용할 수 있는지는 하드웨어와 그 아래 소프트웨어의 능력에 따라 다릅니다.
- 카메라가 어떤 기능을 지원하는지 조회합니다.
- 자동 노출, 자동 화이트 밸런스, 자동 초점을 뜻하는 `3A`의 각 기능은 플랫폼과 카메라에 따라 지원 여부가 다릅니다.

libcamera를 직접 호출하지 않고 다른 계층을 통해 사용하는 경로도 있습니다.

- `GStreamer`: 영상을 받고 전송하는 등의 처리를 연결해 구성하는 프레임워크입니다. 이 프레임워크에서 libcamera를 사용할 수 있습니다.
- `V4L2` 호환 계층: Linux의 영상 장치용 커널 인터페이스인 `V4L2`를 쓰던 기존 앱이 libcamera를 사용할 수 있게 합니다.
- `Android Camera HAL`: Android의 시스템 코드와 카메라 구현 사이를 잇는 계층에서 사용합니다.

위의 내용은 프로젝트가 밝힌 의도와 범위입니다. 가능한 스트림 조합과 설정 항목은 장치마다 확인해야 합니다.

## 카메라 관리·장치 처리·영상 알고리즘의 분담

libcamera는 카메라 관리, 장치별 처리, 영상 알고리즘의 책임을 나눕니다. 장치마다 다른 부분을 공통 부분과 분리하려는 구조입니다.

각 부분은 다음과 같이 이어집니다.

1. `CameraManager`는 앱이 libcamera를 처음 사용하는 창구입니다. 카메라 목록을 관리하며, 커널 장치가 지원하면 연결과 분리를 알립니다.
2. `Pipeline Handler`는 자신이 맡을 장치를 찾고, 그 장치를 카메라로 구성합니다. 맡을 장치를 찾는 일을 match라고 합니다.
3. 앱은 목록에서 고른 `Camera`에 사용권 획득, 설정, 촬영을 요청합니다. `Camera`는 카메라 한 대를 나타내며, 앱이 기능을 요청할 수 있는 API를 제공합니다.
4. 영상 데이터가 여러 하드웨어를 거쳐 처리되는 경로를 파이프라인이라고 합니다. `Pipeline Handler`는 이 경로를 설정하고 실행합니다.
5. 필요한 플랫폼에서는 `IPA`가 `3A` 등의 알고리즘으로 `ISP`를 제어합니다. `IPA`는 화질 설정값을 계산하는 영상 처리 알고리즘을 담은 모듈입니다. 플랫폼은 칩, 보드, 드라이버를 묶어 가리킵니다.

모든 Request가 위의 구성 요소를 전부 거치는 것은 아닙니다. 특히 `IPA`는 컴퓨터의 중앙 처리 장치인 CPU가 `ISP`를 제어하는 플랫폼에만 필요합니다. `ISP`가 내장된 센서는 `IPA` 모듈로 제어하지 않습니다.

### 앱에서 카메라까지의 연결 경로

카메라를 처음 연결할 때 어떤 인터페이스부터 사용해야 할지 막힐 수 있습니다. 기존 앱의 종류에 따라 libcamera까지 어떤 경로를 선택해야 할까요?

```mermaid
flowchart TB
  v1["C++ 앱"]
  v2["libcamera"]
  v3["Python 앱"]
  v4["Python 바인딩"]
  v5["V4L2 앱"]
  v6["V4L2 호환층"]
  v7["GStreamer 앱"]
  v8["GStreamer 요소"]
  v9["Android 프레임워크"]
  v10["Android HAL"]
  v11["미디어 장치"]
  v12["영상 장치"]
  v13["V4L2 subdev"]
  v1 -->|"C++ 공개 API 직접 사용"| v2
  v3 -->|"Python 바인딩 사용"| v4
  v4 -->|"공개 API 연결"| v2
  v5 -->|"영상 장치 접근"| v6
  v6 -->|"호환 접근 전달"| v2
  v7 -->|"캡처 요소 사용"| v8
  v8 -->|"카메라 캡처 연결"| v2
  v9 -->|"카메라 HAL 사용"| v10
  v10 -->|"카메라 관리 연결"| v2
  v2 -->|"미디어 장치 제어"| v11
  v2 -->|"영상 장치 제어"| v12
  v2 -->|"하위 장치 제어"| v13
```

C++ 앱이라면 공개 C++ 인터페이스에서 시작하고, Python 앱이라면 선택적 Python 바인딩의 `CameraManager`를 확인합니다.

기존 Video4Linux2 영상 앱에서 V4L2 호환층을 사용하려면 호환 공유 라이브러리를 설치하고 대상 프로세스를 실행할 때 `LD_PRELOAD`로 불러와야 합니다.

호환층은 화상회의용 UVC 카메라 수준의 기능을 목표로 가능한 범위에서 지원하므로 모든 V4L2 기능이나 앱의 동작을 보장하지는 않습니다. 호환층은 장치 번호와 Camera의 SystemDevices 속성을 대조해 첫 일치를 선택하므로 노드를 여러 카메라가 공유할 때 매핑에 주의해야 합니다.

GStreamer 앱은 캡처 요소를, Android 카메라 프레임워크는 하드웨어 추상화 계층인 Android HAL을 거칩니다.

libcamera 아래에서는 사용자 공간과 커널의 경계를 넘어 Media Controller, V4L2 영상 장치, V4L2 subdev 인터페이스로 장치를 제어합니다.

### 공개 API와 장치별 처리의 책임

카메라는 목록에 보이는데 첫 영상이 오지 않을 때가 있습니다. 공개 인터페이스 뒤에서 어느 구성 요소가 장치별 동작을 맡을까요?

```mermaid
flowchart TB
  v1["앱"]
  v2["공개 API"]
  v3["CameraManager"]
  v4["Camera"]
  v5["관리자 스레드"]
  v6["파이프라인 핸들러"]
  v7["공통 코어"]
  v8["지원 클래스"]
  v9["V4L2 드라이버"]
  v10["IPA"]
  v11["IPA 관리자"]
  v12["IPA 프로세스 격리"]
  v1 -->|"카메라 기능 사용"| v2
  v2 -->|"카메라 목록 관리"| v3
  v2 -->|"설정과 촬영 접근"| v4
  v3 -->|"관리자 스레드 시작"| v5
  v3 -->|"장치별 핸들러 생성"| v6
  v4 -->|"공통 카메라 처리"| v7
  v7 -->|"장치별 처리 위임"| v6
  v6 -->|"공통 지원 기능 사용"| v8
  v6 -->|"커널 장치 제어"| v9
  v6 -->|"영상 알고리즘 연동"| v10
  v3 -->|"IPA 관리자 초기화"| v11
  v11 -->|"서명과 강제 격리 설정에 따른 선택"| v12
```

공통 코어는 장치별 `PipelineHandler`에 처리를 맡기고, 지원 클래스는 커널 인터페이스와 버퍼 관리 같은 공통 작업을 돕습니다. `CameraManager`는 별도 스레드에서 초기화와 이벤트를 처리하며, 호스트가 제어하는 영상 처리 장치가 필요한 경우 영상 처리 알고리즘을 구현하는 IPA를 연동합니다.

`IPAManager::createIPA`는 강제 격리가 설정되지 않고 모듈 서명이 유효하면 같은 프로세스의 스레드 방식을 선택합니다. 강제 격리, 공개키 부재 또는 서명 검증 실패 시에는 프로세스 간 통신인 IPC가 필요한 별도 프로세스 격리 방식을 선택하며, 프록시를 불러오지 못하면 IPA 생성이 실패합니다.

먼저 관리자를 시작하는 `CameraManager::start`와 카메라 목록을 조회하는 `CameraManager::cameras`를 확인합니다. 이어서 개별 카메라를 나타내는 Camera의 설정과 Request 제출 흐름을 살펴봅니다.

### 설정과 Request 객체의 참조와 수명

Request를 만들었는데 어떤 버퍼를 언제까지 유지해야 할지 헷갈릴 수 있습니다. 설정과 스트림, Request는 서로 무엇을 참조할까요?

```mermaid
flowchart TB
  v1["CameraManager"]
  v2["Camera"]
  v3["카메라 설정"]
  v4["스트림 설정"]
  v5["스트림"]
  v6["카메라 속성"]
  v7["제어 목록"]
  v8["Request"]
  v9["FrameBuffer"]
  v10["버퍼 할당자"]
  v11["메타데이터"]
  v1 -->|"카메라 공유 참조"| v2
  v2 -->|"설정 후보 생성"| v3
  v3 -->|"스트림 설정 포함"| v4
  v4 -->|"적용된 스트림 연결"| v5
  v2 -->|"카메라 스트림 제공"| v5
  v2 -->|"수명 동안 정적 속성"| v6
  v2 -->|"지원 제어와 제약 제공"| v7
  v2 -->|"호출자 소유 Request 생성"| v8
  v8 -->|"스트림별 버퍼 연결"| v5
  v8 -->|"완료까지 버퍼 참조"| v9
  v10 -->|"선택적 버퍼 할당"| v9
  v8 -->|"Request 결과 정보"| v11
```

`CameraManager::cameras`로 얻은 Camera에서 `Camera::generateConfiguration`을 호출합니다. `CameraConfiguration`에 담긴 `StreamConfiguration`을 검증한 뒤 적용된 스트림을 확인합니다.

`Camera::createRequest`가 반환한 Request는 호출자가 소유합니다. `Request::addBuffer`는 각 스트림에 최대 한 개의 `FrameBuffer` 참조를 연결합니다. 따라서 Request가 완료될 때까지 버퍼를 유지해야 합니다.

`FrameBufferAllocator`는 선택 사항입니다. 이 할당자가 할당한 버퍼는 해당 스트림을 free하거나 할당자를 파괴하면 무효가 됩니다.

Camera가 지원하는 Controls와 Properties는 카메라 수명 동안 일정합니다. Request의 Controls와 메타데이터는 Request마다 다릅니다. `FrameBuffer`의 `FrameMetadata`는 버퍼가 완료된 때부터 재사용하거나 삭제하기 전까지 유효합니다.

`CameraManager`를 중지하기 전에는 카메라를 반환해야 하며 중지 후에는 관리자 자원을 유효하다고 간주할 수 없습니다.

### 카메라 발견부터 촬영 시작까지

카메라 목록에는 장치가 보이지만 첫 프레임이 오지 않을 수 있습니다. 발견 이후 어느 단계까지 성공했는지 어떻게 구분할까요?

```mermaid
flowchart TB
  v1["CameraManager"]
  v2["장치 열거"]
  v3["핸들러 매칭"]
  v4["카메라 등록"]
  v5["독점 획득"]
  v6["설정 후보"]
  v7["설정 검증"]
  v8["설정 적용"]
  v9["버퍼 준비"]
  v10["촬영 시작"]
  v11["실패 확인"]
  v1 -->|"장치 열거 시작"| v2
  v2 -->|"핸들러 매칭 시도"| v3
  v3 -->|"일치 카메라 등록"| v4
  v4 -->|"카메라 독점 획득"| v5
  v5 -->|"스트림 설정 후보 생성"| v6
  v6 -->|"후보 검증과 조정"| v7
  v7 -->|"유효한 설정 적용"| v8
  v8 -->|"활성 스트림 버퍼 준비"| v9
  v9 -->|"촬영 시작"| v10
  v7 -->|"유효하지 않은 후보"| v11
  v10 -->|"시작 실패 반환"| v11
```

`CameraManager::start`는 장치를 열거하고 `PipelineHandler`는 장치를 매칭해 등록합니다.

`Camera::acquire`는 카메라를 독점 획득합니다. 다른 사용자가 이미 획득했거나 같은 핸들러의 카메라가 다른 libcamera 인스턴스에서 사용 중이면 획득이 실패할 수 있으므로, 목록에 보이는 것만으로 사용권이 보장되지는 않습니다.

선호 핸들러 목록이 존재하면 그 목록만 순서대로 시도하므로 빈 목록이나 알 수 없는 이름도 발견 결과에 영향을 줍니다.

`Camera::generateConfiguration`으로 후보를 만든 뒤 `CameraConfiguration::validate`가 반환한 결과를 확인합니다.

`Valid`는 변경 없이 유효함을, `Adjusted`는 조정 후 유효함을, `Invalid`는 조정할 수 없음을 뜻합니다. `Adjusted`일 때는 값이 바뀌거나 스트림이 제거될 수 있으므로 앱의 요구에 맞는지 확인합니다.

이어서 `Camera::configure`, 버퍼 준비, `Camera::start`의 반환값을 차례로 확인합니다.

`Camera::configure`는 완전히 유효한 설정만 받으며, 검증을 통과한 설정도 적용 단계에서 실패할 수 있습니다. 예를 들어 USB 영상 장치 규격인 UVC의 검증은 스트림을 하나로 제한하고 필요하면 장치를 잠시 열어 포맷을 시험하므로, 발견이나 후보 생성만으로 설정 성공을 보장하지 않습니다.

Request 제출 시에는 `Camera::queueRequest`가 생성 카메라, 대기 상태, 원래 제어 맵, 버퍼와 활성 스트림을 검사합니다.

### UVC의 한 프레임 Request와 완료

UVC(USB Video Class)는 USB 카메라 같은 영상 장치를 위한 표준 규격입니다. 실행 중인 UVC 카메라의 단일 스트림에 앱이 Fence 없는 버퍼 한 개를 담은 Request를 보내는 정상 사례를 따라갑니다.

첫 프레임이 오지 않을 때는 Request 접수, 장치 제출, 버퍼 회수, Request 완료를 서로 다른 확인 지점으로 보아야 합니다.

```mermaid
flowchart TB
  v1["앱"]
  v2["Request"]
  v3["Camera"]
  v4["파이프라인 핸들러"]
  v5["V4L2 드라이버"]
  v6["카메라 하드웨어"]
  v7["FrameBuffer"]
  v1 -->|"버퍼를 담아 구성"| v2
  v1 -->|"Request 큐 등록"| v3
  v3 -->|"비동기 처리 전달"| v4
  v4 -->|"버퍼 제출"| v5
  v6 -->|"캡처 영상이 담김"| v7
  v5 -->|"dequeue 뒤 준비 통지"| v4
  v4 -->|"Request 완료 처리"| v3
  v3 -->|"완료 신호 전달"| v1
```

`queueRequest`가 0을 반환했다는 것은 비동기 처리로 넘겼다는 뜻입니다. 장치에 제출했거나 캡처에 성공했다는 뜻은 아닙니다.

`bufferCompleted`는 버퍼 완료 신호이고 `requestCompleted`는 Request 완료 신호입니다. 앱은 통지를 받아도 Request의 상태와 `FrameBuffer`의 메타데이터 상태에서 취소나 오류 여부를 확인해야 합니다.

통지가 없으면 Request 준비와 버퍼 제출을 살펴본 뒤, `V4L2VideoDevice`가 처리된 버퍼를 dequeue로 돌려받아 `bufferReady` 신호로 UVC의 파이프라인 핸들러에 중계했는지 확인합니다.

완료한 Request를 다시 제출하려면 `Pending` 상태와 사용할 버퍼를 다시 갖추어야 합니다.

Fence는 버퍼를 사용해도 되는 시점을 알리는 동기화 신호입니다. `PipelineHandler::doQueueRequests`는 큐 선두 Request의 준비가 끝나지 않으면 뒤의 준비된 Request도 기다리게 합니다. 기다림 자체가 취소를 뜻하지는 않지만, Fence가 정상적으로 신호되지 않아 준비에 실패하거나 시간 초과가 발생하면 해당 Request는 취소됩니다.

준비 실패로 `FrameBuffer`에 Fence가 남았다면 `FrameBuffer::releaseFence`로 회수하고 적절히 처리한 뒤 버퍼를 다시 사용해야 합니다. 취소된 Request도 완료 통지를 받으므로 상태를 확인합니다.

`Request::reuse`의 `ReuseBuffers`는 기존 버퍼 연결을 유지하지만 Fence는 재사용하지 않으므로 Fence를 사용하는 경우에는 이 옵션을 사용하지 말고 필요한 버퍼와 Fence를 다시 추가합니다.

### RkISP1 비RAW 영상의 제어 되먹임

영상이 나오더라도 밝기나 색이 기대와 다를 수 있습니다. RkISP1의 비RAW 경로 중 센서 신호가 CSI 수신부를 거치고 별도의 왜곡 보정 장치 없이 영상 버퍼를 받는 경우를 살펴봅니다. 이 경로에서 영상 통계는 어떻게 다음 제어로 이어질까요?

```mermaid
flowchart TB
  v1["센서"]
  v2["CSI 수신부"]
  v3["영상 처리 장치"]
  v4["FrameBuffer"]
  v5["영상 통계"]
  v6["IPA"]
  v7["Request"]
  v8["처리 매개변수"]
  v9["지연 제어"]
  v10["Request 메타데이터"]
  v1 -->|"수신부 연결 시 센서 신호"| v2
  v2 -->|"수신부 연결 시 ISP 입력"| v3
  v3 -->|"처리 영상 출력"| v4
  v3 -->|"비RAW 영상 통계"| v5
  v5 -->|"통계 처리 전달"| v6
  v7 -->|"Request 제어 전달"| v6
  v6 -->|"영상 처리 값 계산"| v8
  v8 -->|"핸들러가 버퍼 큐 제출"| v3
  v6 -->|"센서 제어 큐"| v9
  v9 -->|"지연 고려 제어 적용"| v1
  v6 -->|"처리 메타데이터 통지"| v10
  v10 -->|"Request 결과에 병합"| v7
```

비RAW 경로에서는 통계 버퍼의 `bufferReady` 신호가 `PipelineHandlerRkISP1::statBufferReady`에 연결됩니다. 이 함수는 통계 버퍼와 센서 제어 이력을 IPA의 `IPARkISP1::processStats`에 전달합니다.

`IPARkISP1::processStats`는 활성 알고리즘을 실행한 뒤 setSensorControls와 metadataReady 신호로 센서 제어와 메타데이터를 전달합니다.

DelayedControls는 센서별 지연과 프레임 시작을 고려해 제어를 적용합니다. 다만 `IPARkISP1::setControls`에는 프레임 번호가 부정확할 수 있다는 미완료 사항이 있으므로 정확한 적용 프레임을 단정할 수 없습니다.

Request가 완료되려면 모든 Request 버퍼와 메타데이터 처리, 비RAW 매개변수 회수가 필요합니다.

통계 버퍼가 취소되면 메타데이터 처리를 완료한 것으로 표시합니다. RAW 경로에서는 영상 버퍼가 취소되지 않았을 때만 통계 버퍼 없이 센서 제어 이력을 processStats에 전달하며, 영상 버퍼가 취소되면 메타데이터 처리를 완료한 것으로 표시합니다.

`PipelineHandlerRkISP1::initLinks`에서 센서부터 영상 처리 장치인 ISP까지의 경로와 연결된 CSI 수신부가 있는지 확인합니다.

지원 기능 표에는 RK3399와 RK3288이 자동 이득 제어 통계와 자동 화이트밸런스를 지원한다고 나와 있습니다. 하지만 이 표만으로 특정 카메라의 자동 노출 동작이나 모든 자동 제어 기능을 보장할 수는 없습니다.

아래 표에서 살펴볼 구성 요소에 맞는 장을 찾을 수 있습니다.

| 구성 요소 | For Vendors | For Developers |
| --- | --- | --- |
| `CameraManager` | [지원 첫 점검](https://ttolsun.github.io/libcamera-sdd/first-camera-check-vendors.html) | [카메라 목록과 획득](https://ttolsun.github.io/libcamera-sdd/first-camera-check-developers.html) |
| 파이프라인 핸들러 | [공급사 핸들러 도입](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-vendors.html) | [핸들러 매칭과 점유](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-developers.html) |
| IPA | [공급사 IPA의 구현과 탑재](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-vendors.html#vendor-ipa) | [서명 확인 결과에 따른 스레드·격리 프록시 결정](https://ttolsun.github.io/libcamera-sdd/ipa-loading-isolation-developers.html#proxy-decision) |
| `CameraManager` | [외장 카메라 알림·열기](https://ttolsun.github.io/libcamera-sdd/hotplug-exclusive-access-vendors.html) | [카메라 알림·열기](https://ttolsun.github.io/libcamera-sdd/hotplug-exclusive-access-developers.html) |
| Camera | [동시 스트림 조합](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-vendors.html) | [스트림 후보 생성·검증](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-developers.html) |
| 카메라 하드웨어 | [새 센서 도입 조건](https://ttolsun.github.io/libcamera-sdd/sensor-configuration-validation-vendors.html) | [센서 포맷 선택·적용](https://ttolsun.github.io/libcamera-sdd/sensor-configuration-validation-developers.html) |
| V4L2 드라이버 | [경로 설정과 재시도](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-vendors.html#vendor-path-overview) | [미디어 링크 활성화·포맷 전파](https://ttolsun.github.io/libcamera-sdd/media-links-format-negotiation-developers.html) |
| `FrameBuffer` | [DMA-BUF 공급과 회수](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-vendors.html) | [버퍼 처리](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html) |
| `FrameBuffer` | [Fence 책임 분담](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-vendors.html#vendor-fence-responsibility) | [Fence 소유권과 회수](https://ttolsun.github.io/libcamera-sdd/fence-ownership-developers.html) |
| Request | [Request 용량과 완료 순서](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html) | [Request 큐 구현](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html) |
| Request | [재시작 회수 판정](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html#restart-case) | [취소와 재사용 추적](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html) |
| Camera | [전환 실패 복구 판정](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html#preview-switch) | [재설정 실패 추적](https://ttolsun.github.io/libcamera-sdd/reconfigure-request-validation-developers.html) |

## 설치와 첫 프레임 확인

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
3. 프레임 1개가 완료됩니다.

[획득과 프레임 완료의 상세 확인 방법](https://ttolsun.github.io/libcamera-sdd/first-camera-check-vendors.html#first-success-boundaries)

## 구현할 기능에서 출발하는 경로

고객사 개발자께서는 먼저 제품 구조와 첫 프레임에서 기본 제공 동작과 보드 확장의 경계를 확인해 주십시오. 그다음에는 필요한 기능을 고르시면 됩니다.

장치를 연결하려면 파이프라인 핸들러와 센서 항목을 읽어 주십시오. 영상 출력과 메모리를 맞추려면 스트림 설정과 외부 버퍼 항목을 읽어 주십시오. 제품 플랫폼에 붙이려면 Request 처리와 Android 카메라 항목을 읽어 주십시오. 모든 장을 차례대로 읽지 않으셔도 됩니다.

- [제품 구조와 첫 프레임](https://ttolsun.github.io/libcamera-sdd/first-camera-check-vendors.html) — libcamera의 기본 제공 범위를 파악하고 새 보드에서 첫 프레임의 성공 기준을 확인합니다.
- [새 보드·핸들러·IPA](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-vendors.html) — 새 보드에서 핸들러가 시도되고 카메라를 등록하는 조건과, 공급사 IPA를 구현하고 탑재할 때 확인할 사항을 안내합니다.
- [센서 연결과 튜닝](https://ttolsun.github.io/libcamera-sdd/sensor-configuration-validation-vendors.html) — 센서 드라이버가 갖춰야 할 정보와 게인 변환을 구현할 위치를 찾습니다.
- [출력 조합과 스트림](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-vendors.html) — 제품에 필요한 출력 조합이 검증과 적용을 통과하는지 판단합니다.
- [외부 버퍼와 Fence](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-vendors.html) — 외부 버퍼를 연결하고 Fence의 책임과 만료 뒤 회수 방법을 정합니다.
- [Request 처리와 복구](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html) — 접수와 완료를 구분하고 중지나 설정 실패 뒤의 재개 조건을 정합니다.
- [Android 알림과 열기](https://ttolsun.github.io/libcamera-sdd/hotplug-exclusive-access-vendors.html) — Android에서 연결 알림과 열기 성공을 나누어 시험하고 실패 대응을 정합니다.
- [V4L2 앱 연결](https://ttolsun.github.io/libcamera-sdd/v4l2-buffer-request-pool-vendors.html) — 기존 V4L2 앱을 libcamerify로 연결할 때 먼저 확인할 호출 지점, 정상 순서, 해제와 오류 점검을 안내합니다.

## 한 프레임의 흐름을 따라가는 경로

처음 합류하셨다면 한 프레임을 따라가 보시기를 권합니다. 카메라 발견과 첫 프레임에서 출발해 스트림 후보와 경로 배정을 살피고, 버퍼 할당과 등록을 거쳐 Request 제출과 완료까지 이어서 읽으시면 전체 흐름이 잡힙니다.

나머지 장은 이 흐름에서 궁금한 지점이 생기거나 중지와 오류를 다루게 될 때 찾아 읽으시면 됩니다.

[카메라 발견](https://ttolsun.github.io/libcamera-sdd/first-camera-check-developers.html) → [스트림 후보와 경로](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-developers.html) → [버퍼 할당과 등록](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html) → [Request 제출과 완료](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html)

- [카메라 발견](https://ttolsun.github.io/libcamera-sdd/first-camera-check-developers.html) — 카메라 관리자가 시작되고 카메라가 등록되는 과정을 따라가며 목록을 조회하는 방법을 알아봅니다.
- [핸들러 선택](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-developers.html) — `match()`의 반환값에 따라 핸들러 생성이 반복되거나 끝나는 이유를 이해합니다.
- [연결 알림과 사용권](https://ttolsun.github.io/libcamera-sdd/hotplug-exclusive-access-developers.html) — Android에서 카메라 추가와 열기, 제거가 서로 다른 단계인 이유를 이해합니다.
- [스트림 후보와 경로](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-developers.html) — 설정 후보가 검증을 거쳐 적용되는 분기와 거절 지점을 찾습니다.
- [센서 모드](https://ttolsun.github.io/libcamera-sdd/sensor-configuration-validation-developers.html) — 센서 포맷을 누가 고르고 실제 적용 결과를 어디서 확인하는지 익힙니다.
- [미디어 링크와 포맷](https://ttolsun.github.io/libcamera-sdd/media-links-format-negotiation-developers.html) — 구성이 중간에 실패했을 때 장치에 남는 상태를 추적합니다.
- [버퍼 할당과 등록](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html) — 영상 한 장을 담는 버퍼가 할당에서 반환까지 이동하는 과정을 따라갑니다.
- [Fence 대기와 회수](https://ttolsun.github.io/libcamera-sdd/fence-ownership-developers.html) — 결과에 따라 Fence를 누가 소유하고 정리해야 하는지 판단합니다.
- [Request 제출과 완료](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html) — Request의 접수와 완료를 구분하고 완료 통지의 순서를 이해합니다.
- [Request 취소와 재사용](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html) — 중지할 때의 취소 책임과 Request를 다시 사용할 조건을 확인합니다.
- [재설정 실패](https://ttolsun.github.io/libcamera-sdd/reconfigure-request-validation-developers.html) — 설정 적용이 실패한 뒤 내부 검사 통과와 객체 유효성을 구분합니다.
- [파일별 제어 권한과 공유 풀](https://ttolsun.github.io/libcamera-sdd/v4l2-buffer-request-pool-developers.html) — 파일 객체, 소유권, 풀의 생성과 해제를 따라가며 부분 실패 뒤에 남는 상태를 설명합니다.
- [IPA 선택과 격리](https://ttolsun.github.io/libcamera-sdd/ipa-loading-isolation-developers.html) — RkISP1을 따라 IPA 선택, 프록시 결정, 실패 반환을 추적합니다.
- [제어 적용 지연](https://ttolsun.github.io/libcamera-sdd/frame-control-history-developers.html) — 센서 제어 값이 쌓이고, 쓰이고, 프레임별로 다시 읽히는 과정과 그 한계를 설명합니다.

## 기준 버전과 확인 한계

이 문서는 공개 libcamera v0.8.0, 커밋 `9b18b442`를 기준으로 설명합니다. AI가 생성한 비공식 SDD입니다. SDD는 소프트웨어의 구조와 동작을 정리한 설계 문서입니다. 실제 장치의 지원 여부와 동작은 적용할 제품에서 확인해야 합니다.
