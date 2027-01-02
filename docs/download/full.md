# Camera HAL SDD · 전체 문서

32편

- **원본 사이트**: [https://ttolsun.github.io/libcamera-sdd/](https://ttolsun.github.io/libcamera-sdd/)

저장 시점의 문서입니다. 자동 검사 통과와 사람의 검토 승인은 별개입니다.

## 목차

1. 시작하기

   1. [문서 안내](#doc-1)
   2. [용어집](#doc-2)
2. For Vendors

   1. [제품 구조와 첫 프레임](#doc-3)
   2. [새 보드의 핸들러와 IPA](#doc-4)
   3. [새 센서 연결과 튜닝](#doc-5)
   4. [출력 조합과 스트림 설정](#doc-6)
   5. [외부 버퍼와 Fence](#doc-7)
   6. [Request 처리와 중지·복구](#doc-8)
   7. [Android 카메라 알림과 열기](#doc-9)
   8. [기존 V4L2 앱의 libcamera 연결](#doc-10)
3. For Developers

   1. [카메라 발견과 첫 프레임](#doc-11)
   2. [핸들러 선택과 장치 점유](#doc-12)
   3. [연결 알림과 카메라 사용권](#doc-13)
   4. [설정 우선순위와 재현 가능한 지연 측정](#doc-14)
   5. [빌드 선택과 변경 책임의 코드 색인](#doc-15)
   6. [스트림 후보와 경로 배정](#doc-16)
   7. [센서 모드의 선택과 적용](#doc-17)
   8. [미디어 링크와 포맷 전파](#doc-18)
   9. [버퍼 할당과 등록](#doc-19)
   10. [Fence 대기와 회수](#doc-20)
   11. [Request 제출과 완료](#doc-21)
   12. [cam의 촬영 완료와 파일 저장](#doc-22)
   13. [Request 취소와 재사용](#doc-23)
   14. [재설정 실패 후의 Request 유효성](#doc-24)
   15. [호환 계층의 파일별 버퍼 제어 권한과 공유 Request 풀](#doc-25)
   16. [Android 요청 기술자와 스트림별 결과 수명](#doc-26)
   17. [IPA 로드와 격리 경계](#doc-27)
   18. [센서 제어의 적용 지연과 프레임 이력](#doc-28)
   19. [ISP 통계·매개변수와 Request 완료의 합류](#doc-29)
   20. [자동 노출 값의 결정과 전환](#doc-30)
   21. [GStreamer caps와 스트림 재협상](#doc-31)
   22. [GStreamer 샘플이 유지하는 메모리의 수명](#doc-32)

<a id="doc-1"></a>

시작하기

# 문서 안내

검토용 문서

카메라 하드웨어가 달라져도 앱은 libcamera가 제공하는 일관된 방법으로 사진 한 장을 요청할 수 있습니다. 이 문서는 libcamera 공개 예제에서 카메라 발견과 설정부터 처리된 프레임이 앱에 돌아오기까지의 동작과 확인할 지점을 살펴봅니다.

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

## <a id="d1-key-features"></a>앱 지원 기능과 연결 경로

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

## <a id="d1-architecture"></a>카메라 관리·장치 처리·영상 알고리즘의 분담

libcamera는 카메라 관리, 장치별 처리, 영상 알고리즘의 책임을 나눕니다. 장치마다 다른 부분을 공통 부분과 분리하려는 구조입니다.

각 부분은 다음과 같이 이어집니다.

1. `CameraManager`는 앱이 libcamera를 처음 사용하는 창구입니다. 카메라 목록을 관리하며, 커널 장치가 지원하면 연결과 분리를 알립니다.
2. `Pipeline Handler`는 자신이 맡을 장치를 찾고, 그 장치를 카메라로 구성합니다. 맡을 장치를 찾는 일을 match라고 합니다.
3. 앱은 목록에서 고른 `Camera`에 사용권 획득, 설정, 촬영을 요청합니다. `Camera`는 카메라 한 대를 나타내며, 앱이 기능을 요청할 수 있는 API를 제공합니다.
4. 영상 데이터가 여러 하드웨어를 거쳐 처리되는 경로를 파이프라인이라고 합니다. `Pipeline Handler`는 이 경로를 설정하고 실행합니다.
5. 필요한 플랫폼에서는 `IPA`가 `3A` 등의 알고리즘으로 `ISP`를 제어합니다. `IPA`는 화질 설정값을 계산하는 영상 처리 알고리즘을 담은 모듈입니다. 플랫폼은 칩, 보드, 드라이버를 묶어 가리킵니다.

모든 Request가 위의 구성 요소를 전부 거치는 것은 아닙니다. 특히 `IPA`는 컴퓨터의 중앙 처리 장치인 CPU가 `ISP`를 제어하는 플랫폼에만 필요합니다. `ISP`가 내장된 센서는 `IPA` 모듈로 제어하지 않습니다.

### <a id="d1-fig-stack"></a>앱에서 카메라까지의 연결 경로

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

### <a id="d1-fig-architecture"></a>공개 API와 장치별 처리의 책임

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

### <a id="d1-fig-objects"></a>설정과 Request 객체의 참조와 수명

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

Camera의 Controls와 Properties는 카메라가 지원하는 항목을 나타내며, Request의 Controls와 메타데이터는 Request별 값을 담습니다. ScalerCropMaximum은 설정에 성공한 뒤에만 유효하며, 설정이 바뀌면 달라질 수 있으므로 다시 확인해야 합니다. `FrameBuffer`의 `FrameMetadata`는 버퍼가 완료된 때부터 재사용하거나 삭제하기 전까지 유효합니다.

`CameraManager`를 중지하기 전에는 카메라를 반환해야 하며 중지 후에는 관리자 자원을 유효하다고 간주할 수 없습니다.

### <a id="d1-fig-discovery"></a>카메라 발견부터 촬영 시작까지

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

### <a id="d1-fig-frame"></a>UVC의 한 프레임 Request와 완료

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
| `CameraManager` | [지원 첫 점검](#doc-3) | [카메라 목록과 획득](#doc-11) |
| 파이프라인 핸들러 | [공급사 핸들러 도입](#doc-4) | [핸들러 매칭과 점유](#doc-12) |
| IPA | [공급사 IPA의 구현과 탑재](#d4-vendor-ipa) | [서명 확인 결과에 따른 스레드·격리 프록시 결정](#d27-proxy-decision) |
| `CameraManager` | [외장 카메라 알림·열기](#doc-9) | [카메라 알림·열기](#doc-13) |
| Camera | [동시 스트림 조합](#doc-6) | [스트림 후보 생성·검증](#doc-16) |
| 카메라 하드웨어 | [새 센서 도입 조건](#doc-5) | [센서 포맷 선택·적용](#doc-17) |
| V4L2 드라이버 | [경로 설정과 재시도](#d4-vendor-path-overview) | [미디어 링크 활성화·포맷 전파](#doc-18) |
| `FrameBuffer` | [DMA-BUF 공급과 회수](#doc-7) | [버퍼 처리](#doc-19) |
| `FrameBuffer` | [Fence 책임 분담](#d7-vendor-fence-responsibility) | [Fence 소유권과 회수](#doc-20) |
| Request | [Request 용량과 완료 순서](#doc-8) | [Request 큐 구현](#doc-21) |
| Request | [재시작 회수 판정](#d8-restart-case) | [취소와 재사용 추적](#doc-23) |
| Camera | [전환 실패 복구 판정](#d8-preview-switch) | [재설정 실패 추적](#doc-24) |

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

첫 시험에서는 `cam -l`로 대상 카메라가 몇 번인지 확인합니다. 1번이라면 `cam -c 1`에서 `Using camera … as cam0`가 나오는지 봅니다. 여기까지는 획득과 세션 구성에 성공한 것입니다. `cam -c 1 --capture=1`에서 `seq:`와 `bytesused:`가 있는 완료 줄을 확인하십시오. 캡처 시작 안내만으로는 프레임 완료를 판단할 수 없습니다. 다음 세 결과를 따로 기록합니다.

1. `cam -l`의 출력에 카메라 항목이 보입니다.
2. 그 카메라의 획득이 성공합니다.
3. 프레임 1개가 완료됩니다.

[획득과 프레임 완료의 상세 확인 방법](#d3-first-success-boundaries)

## 구현할 기능에서 출발하는 경로

고객사 개발자께서는 먼저 제품 구조와 첫 프레임에서 기본 제공 동작과 보드 확장의 경계를 확인해 주십시오. 그다음에는 필요한 기능을 고르시면 됩니다.

장치를 연결하려면 파이프라인 핸들러와 센서 항목을 읽어 주십시오. 영상 출력과 메모리를 맞추려면 스트림 설정과 외부 버퍼 항목을 읽어 주십시오. 제품 플랫폼에 붙이려면 Request 처리와 Android 카메라 항목을 읽어 주십시오. 모든 장을 차례대로 읽지 않으셔도 됩니다.

- [제품 구조와 첫 프레임](#doc-3) — libcamera의 기본 제공 범위를 파악하고 새 보드에서 첫 프레임의 성공 기준을 확인합니다.
- [새 보드·핸들러·IPA](#doc-4) — 새 보드에서 핸들러가 시도되고 카메라를 등록하는 조건과, 공급사 IPA를 구현하고 탑재할 때 확인할 사항을 안내합니다.
- [센서 연결과 튜닝](#doc-5) — 센서 드라이버가 갖춰야 할 정보와 게인 변환을 구현할 위치를 찾습니다.
- [출력 조합과 스트림](#doc-6) — 제품에 필요한 출력 조합이 검증과 적용을 통과하는지 판단합니다.
- [외부 버퍼와 Fence](#doc-7) — 외부 버퍼를 연결하고 Fence의 책임과 만료 뒤 회수 방법을 정합니다.
- [Request 처리와 복구](#doc-8) — 접수와 완료를 구분하고 중지나 설정 실패 뒤의 재개 조건을 정합니다.
- [Android 알림과 열기](#doc-9) — Android에서 연결 알림과 열기 성공을 나누어 시험하고 실패 대응을 정합니다.
- [V4L2 앱 연결](#doc-10) — 기존 V4L2 앱을 libcamerify로 연결할 때 먼저 확인할 호출 지점, 정상 순서, 해제와 오류 점검을 안내합니다.

## 한 프레임의 흐름을 따라가는 경로

처음 합류하셨다면 한 프레임을 따라가 보시기를 권합니다. 카메라 발견과 첫 프레임에서 출발해 스트림 후보와 경로 배정을 살피고, 버퍼 할당과 등록을 거쳐 Request 제출과 완료까지 이어서 읽으시면 전체 흐름이 잡힙니다.

나머지 장은 이 흐름에서 궁금한 지점이 생기거나 중지와 오류를 다루게 될 때 찾아 읽으시면 됩니다.

[카메라 발견](#doc-11) → [스트림 후보와 경로](#doc-16) → [버퍼 할당과 등록](#doc-19) → [Request 제출과 완료](#doc-21)

- [카메라 발견](#doc-11) — 카메라 관리자가 시작되고 카메라가 등록되는 과정을 따라가며 목록을 조회하는 방법을 알아봅니다.
- [핸들러 선택](#doc-12) — `match()`의 반환값에 따라 핸들러 생성이 반복되거나 끝나는 이유를 이해합니다.
- [연결 알림과 사용권](#doc-13) — Android에서 카메라 추가와 열기, 제거가 서로 다른 단계인 이유를 이해합니다.
- [설정과 지연 측정](#doc-14) — 공개 libcamera에서 적용 후보와 실제 사용처를 확인하고 같은 입력과 구간으로 지연을 비교합니다.
- [빌드와 기여·코드 색인](#doc-15) — 설정 변경 한 건을 따라 빌드 선택, 코드 책임, 회귀 시험과 사람의 검토를 연결합니다.
- [스트림 후보와 경로](#doc-16) — 설정 후보가 검증을 거쳐 적용되는 분기와 거절 지점을 찾습니다.
- [센서 모드](#doc-17) — 센서 포맷을 누가 고르고 실제 적용 결과를 어디서 확인하는지 익힙니다.
- [미디어 링크와 포맷](#doc-18) — 구성이 중간에 실패했을 때 장치에 남는 상태를 추적합니다.
- [버퍼 할당과 등록](#doc-19) — 영상 한 장을 담는 버퍼가 할당에서 반환까지 이동하는 과정을 따라갑니다.
- [Fence 대기와 회수](#doc-20) — 결과에 따라 Fence를 누가 소유하고 정리해야 하는지 판단합니다.
- [Request 제출과 완료](#doc-21) — Request의 접수와 완료를 구분하고 완료 통지의 순서를 이해합니다.
- [cam 호출과 파일 저장](#doc-22) — cam의 호출 순서와 버퍼 반환을 따라가며 파일 저장 실패가 드러나는 위치를 찾습니다.
- [Request 취소와 재사용](#doc-23) — 중지할 때의 취소 책임과 Request를 다시 사용할 조건을 확인합니다.
- [재설정 실패](#doc-24) — 설정 적용이 실패한 뒤 내부 검사 통과와 객체 유효성을 구분합니다.
- [파일별 제어 권한과 공유 풀](#doc-25) — 파일 객체, 소유권, 풀의 생성과 해제를 따라가며 부분 실패 뒤에 남는 상태를 설명합니다.
- [Android 요청과 결과](#doc-26) — libcamera Request가 완료된 뒤 Android 결과가 전달되기까지 버퍼와 Fence를 누가 책임지는지 따라갑니다.
- [IPA 선택과 격리](#doc-27) — RkISP1을 따라 IPA 선택, 프록시 결정, 실패 반환을 추적합니다.
- [제어 적용 지연](#doc-28) — 센서 제어 값이 쌓이고, 쓰이고, 프레임별로 다시 읽히는 과정과 그 한계를 설명합니다.
- [ISP 완료 조건](#doc-29) — 영상이 끝난 뒤에도 남는 완료 조건을 콜백별로 추적합니다.
- [자동 노출 값 결정](#doc-30) — RkISP1의 한 Request를 따라 노출과 게인의 출처, 자동·수동 전환의 조건을 추적합니다.
- [GStreamer 재협상](#doc-31) — libcamerasrc가 caps를 스트림 설정으로 바꾸고 재협상과 Request 제출을 이어 가는 흐름과 실패 지점을 설명합니다.
- [GStreamer 샘플 수명](#doc-32) — 샘플에서 할당자까지의 참조를 따라가며 프레임 재사용과 메모리 해제를 구분합니다.

## 기준 버전과 확인 한계

이 문서는 공개 libcamera v0.8.0, 커밋 `9b18b442`를 기준으로 설명합니다. AI가 생성한 비공식 SDD입니다. SDD는 소프트웨어의 구조와 동작을 정리한 설계 문서입니다. 실제 장치의 지원 여부와 동작은 적용할 제품에서 확인해야 합니다.

<a id="doc-2"></a>

시작하기

# 용어집

검토용 문서

**문서에 나오는 약어와 분야 용어의 뜻을 모았습니다.**

본문에서 밑줄이 그어진 용어를 누르면 그 자리에서 뜻을 볼 수 있습니다. 문서 찾기에서 용어 이름으로 검색할 수도 있습니다.

바로가기: [A](#d2-term-abi) · [B](#d2-term-bayer-pattern) · [C](#d2-term-cache) · [D](#d2-term-d-phy) · [E](#d2-term-eacces) · [F](#d2-term-facing) · [G](#d2-term-범용-handler) · [H](#d2-term-hal) · [I](#d2-term-id) · [J](#d2-term-jea) · [K](#d2-term-커널) · [L](#d2-term-lc-compliance) · [M](#d2-term-매크로) · [N](#d2-term-ndebug) · [O](#d2-term-object) · [P](#d2-term-packing) · [Q](#d2-term-qbuf) · [R](#d2-term-raw) · [S](#d2-term-s_fmt) · [T](#d2-term-스레드) · [U](#d2-term-udev) · [V](#d2-term-v4l2) · [W](#d2-term-weak-reference) · [X](#d2-term-xdg_config_home) · [Y](#d2-term-yuv)

- <a id="d2-term-abi"></a>**ABI**: Application Binary Interface의 약자로, 컴파일된 프로그램과 Library가 Function 호출 방식, 데이터 배치, 심볼 이름을 맞추는 이진 수준의 Interface 규약입니다.
- <a id="d2-term-acquisition-acquire"></a>**Acquisition (acquire)**: 목록에서 고른 카메라를 사용할 수 있도록 사용권을 얻는 단계입니다. 목록에 카메라가 보여도 아직 사용권을 얻은 것은 아닙니다.
- <a id="d2-term-active-route"></a>**Active Route**: 한 subdev 내부에서 Sink 쪽 Stream과 Source 쪽 Stream이 현재 이어지도록 설정된 Route입니다.
- <a id="d2-term-activeformat"></a>**ActiveFormat**: V4L2 Subdevice에서 실제로 적용된 Format을 조회하거나 설정할 때 쓰는 선택값입니다. 이를 사용하면 시험용 상태인 TryFormat 대신 활성 Format을 확인하거나 변경합니다.  
  관련 용어 · [TryFormat](#d2-term-tryformat) · [Format](#d2-term-형식)  
  코드 · `V4L2Subdevice::setFormat`
- <a id="d2-term-adapter"></a>**Adapter**: 서로 다른 Interface나 구성 요소가 함께 동작하도록 연결하는 구성 요소입니다.
- <a id="d2-term-af"></a>**AF**: AF는 Auto Focus의 약자로, 피사체가 선명하게 보이도록 초점을 자동으로 맞추는 기능입니다.
- <a id="d2-term-agc"></a>**AGC**: 장면 밝기에 맞춰 노출 시간과 Sensor 게인을 정하는 자동 노출 Algorithm입니다.
- <a id="d2-term-ai"></a>**AI**: 학습, 추론, 판단처럼 사람의 지능이 필요한 작업을 컴퓨터가 수행하도록 만드는 기술입니다.
- <a id="d2-term-algorithm"></a>**Algorithm**: 문제를 해결하거나 결과를 계산하는 절차입니다. libcamera의 영상 Algorithm은 예를 들어 촬영 상태에 맞는 화질 설정값을 계산합니다.
- <a id="d2-term-analog-crop"></a>**Analog Crop**: Pixel Array의 활성 영역 가운데 Sensor가 읽어 내는 부분을 고르는 것입니다.
- <a id="d2-term-android-프레임워크"></a>**Android Framework**: Android에서 Application과 HAL 사이에 있는 시스템 코드입니다. HAL에 카메라 목록 조회와 열기를 요청하고, Callback으로 상태 변화를 전달받습니다.
- <a id="d2-term-api"></a>**API**: 프로그램이 다른 Software의 기능을 정해진 방식으로 요청하고 사용할 수 있게 하는 접점입니다.
- <a id="d2-term-application"></a>**Application**: 사용자의 작업을 수행하는 프로그램입니다. 카메라 Application은 영상을 촬영하거나 처리할 수 있습니다.
- <a id="d2-term-argument"></a>**Argument**: Function을 호출할 때 전달하는 값입니다.
- <a id="d2-term-assert"></a>**ASSERT**: 조건이 거짓이면 Fatal 로그를 남기고 Process를 중단하는 디버그 검사 Macro이며, NDEBUG를 정의한 빌드에서는 조건을 평가하지 않습니다.  
  관련 용어 · [NDEBUG](#d2-term-ndebug) · [LOG](#d2-term-log)
- <a id="d2-term-awb"></a>**AWB**: AWB는 Auto White Balance의 약자로, 조명의 색에 맞춰 화이트 밸런스를 자동으로 조정하는 기능입니다.
- <a id="d2-term-bayer-pattern"></a>**Bayer Pattern**: RAW Sensor에서 빨강, 초록, 파랑 Pixel이 배열되는 순서입니다.
- <a id="d2-term-bgr888"></a>**BGR888**: libcamera의 Pixel Format 이름으로, Pixel 하나를 파랑·초록·빨강 각 8비트로 나타냅니다. 이름의 순서는 Memory의 Byte 순서와 반대이므로 GStreamer의 RGB Format에 대응합니다.
- <a id="d2-term-bind"></a>**bind**: 장치를 Kernel Driver에 연결하는 일입니다. Hotplug 시험은 카메라를 실제로 다시 꽂는 대신 이 동작을 사용합니다.
- <a id="d2-term-binning"></a>**Binning**: 같은 색의 인접 Pixel 값을 평균하거나 합해 영상 크기를 줄이는 방식입니다.
- <a id="d2-term-bit-depth"></a>**Bit Depth**: Pixel 값 하나를 나타내는 데 쓰는 비트 수입니다.
- <a id="d2-term-bridge"></a>**Bridge**: Sensor와 영상 수신부 사이에 놓여 영상 데이터를 이어 주는 중간 장치입니다. Raspberry Pi의 구성에서는 여러 개가 이어져 있을 수 있습니다.
- <a id="d2-term-버퍼"></a>**Buffer**: 데이터를 담아 두는 Memory 영역입니다. 영상 전체가 항상 하나의 Buffer에 담긴다고 가정하지 말고, 용도와 Format에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.  
  관련 용어 · [FrameBuffer](#d2-term-framebuffer) · [Fence](#d2-term-fence)  
  코드 · `FrameBufferAllocator::allocate`
- <a id="d2-term-buffer-cache"></a>**Buffer Cache**: V4L2 Buffer Index와 DMA-BUF의 연결 및 사용 여부를 기록하는 자료 구조입니다.
- <a id="d2-term-buffercount"></a>**bufferCount**: Stream 하나에 사용할 Buffer의 수를 나타내는 설정 값입니다.
- <a id="d2-term-byte"></a>**Byte**: 데이터의 크기나 위치를 나타내는 단위입니다. Buffer에서는 Plane의 시작 위치나 길이를 Byte 단위로 표현합니다.
- <a id="d2-term-cache"></a>**Cache**: 다시 확인하거나 사용하기 쉽도록 정보를 보관하는 곳입니다. Buffer Cache에는 장치의 Buffer 번호에 연결된 DMA-BUF와 사용 여부가 기록됩니다.
- <a id="d2-term-callback"></a>**Callback**: 상태가 바뀌었을 때 호출하도록 미리 등록하는 Function입니다.
- <a id="d2-term-camera-list-snapshot"></a>**Camera List (Snapshot)**: `cameras()`를 호출한 그 순간의 목록을 복사한 것입니다. 사진을 한 장 찍어 둔 것과 같아서, 이후에 장치가 늘거나 줄어도 이미 받은 복사본은 바뀌지 않습니다.
- <a id="d2-term-cameraconfiguration"></a>**CameraConfiguration**: CameraConfiguration은 여러 StreamConfiguration을 순서대로 담아 함께 검증하는 Object입니다. CameraConfiguration::validate가 Adjusted를 반환하면 설정이 조정된 것입니다. 적용하기 전에 바뀐 내용을 확인하세요.  
  관련 용어 · [StreamConfiguration](#d2-term-streamconfiguration) · [CameraConfigured](#d2-term-cameraconfigured)  
  코드 · `CameraConfiguration::validate`
- <a id="d2-term-cameraconfigured"></a>**CameraConfigured**: Camera 설정이 완료되어 시작할 수 있음을 나타내는 내부 상태입니다. start는 이 상태에서 진행하며 실행 중인 Camera의 stop이 완료되면 다시 이 상태가 됩니다.  
  관련 용어 · [CameraRunning](#d2-term-camerarunning) · [CameraConfiguration](#d2-term-cameraconfiguration)  
  코드 · `Camera::start`
- <a id="d2-term-cameramanager"></a>**CameraManager**: 프로그램이 libcamera에서 카메라를 찾고 목록을 관리할 때 사용하는 창구이며, 전용 Thread에서 동작합니다. 초기화가 성공해도 카메라 목록은 비어 있을 수 있으므로, 빈 목록이 나왔다면 장치 매칭과 카메라 등록 과정을 확인하세요.  
  관련 용어 · [CameraSession](#d2-term-camerasession) · [Pipeline Handler](#d2-term-pipeline-handler)  
  코드 · `CameraManager::start`
- <a id="d2-term-camerarunning"></a>**CameraRunning**: Camera의 Pipeline이 시작된 내부 상태입니다. start에서 Pipeline 시작이 성공하면 이 상태가 되며 stop을 호출하면 중지 절차가 시작됩니다.  
  관련 용어 · [Capture](#d2-term-capture) · [Request](#d2-term-request)  
  코드 · `Camera::start`
- <a id="d2-term-camerasensorhelper"></a>**CameraSensorHelper**: Sensor별 gain code와 실제 게인 배율을 서로 변환하는 구성 요소입니다.
- <a id="d2-term-camerasession"></a>**CameraSession**: CameraSession은 cam 프로그램에서 카메라 하나를 선택하고 사용권을 얻어 설정하는 Object입니다. 카메라를 선택하는 단계와 선택한 카메라의 사용권을 얻는 단계는 서로 다릅니다. 오류 Message를 보고 어느 단계에서 실패했는지 확인하세요.  
  관련 용어 · [CameraManager](#d2-term-cameramanager) · [Request](#d2-term-request)  
  코드 · `CameraSession::start`
- <a id="d2-term-camerastopping"></a>**CameraStopping**: 실행 중이던 Camera가 중지 절차를 진행하는 내부 상태입니다. Pipeline의 stop이 끝나면 CameraConfigured로 바뀝니다.  
  관련 용어 · [CameraRunning](#d2-term-camerarunning) · [CameraConfigured](#d2-term-cameraconfigured)  
  코드 · `Camera::stop`
- <a id="d2-term-candidate-path"></a>**Candidate Path**: 경로 탐색에서 살펴보는 연결입니다. Media Link가 켜졌거나 데이터가 흐른다는 뜻은 아닙니다.
- <a id="d2-term-capture"></a>**Capture**: Camera 등에서 영상 데이터를 받아 오는 동작입니다.
- <a id="d2-term-channel"></a>**Channel**: 데이터를 구분해 전달하거나 처리하는 경로 또는 단위입니다.
- <a id="d2-term-class"></a>**Class**: Object가 가질 데이터와 동작을 정의하는 프로그램 구성 요소입니다.
- <a id="d2-term-color-space"></a>**Color Space**: 색의 원색, 전달 Function, YCbCr 인코딩, 값의 범위를 정하는 정보입니다.
- <a id="d2-term-경쟁-링크"></a>**Competing Link**: 사용할 경로의 장치에 이어져 있지만 그 경로에는 쓰지 않는 다른 Media Link입니다. 어떤 장치는 여러 Media Link를 함께 켤 수 없어서 이런 Media Link를 먼저 꺼야 합니다.
- <a id="d2-term-constant"></a>**Constant**: 프로그램에서 바뀌지 않는 정해진 값입니다.
- <a id="d2-term-constructor"></a>**Constructor**: Object가 만들어질 때 초기화에 사용되는 특별한 Function입니다.
- <a id="d2-term-control"></a>**Control**: 카메라의 동작이나 촬영 설정을 나타내고 조정하는 데 쓰는 값입니다.
- <a id="d2-term-controllist"></a>**ControlList**: Object가 제공하는 Control과 각 Control의 값을 함께 담는 목록입니다. Request에 사용할 때는 해당 Camera가 지원하는 Control을 넣어야 합니다. 지원하지 않는 항목을 추가하면 동작이 정의되지 않습니다.  
  관련 용어 · [Control](#d2-term-control) · [Request](#d2-term-request)  
  코드 · `Request::controls`
- <a id="d2-term-cpu"></a>**CPU**: CPU는 컴퓨터에서 프로그램의 명령을 실행하는 중앙 처리 장치입니다. 이 문맥에서는 호스트 CPU가 영상 처리 장치인 ISP를 제어하는 Platform에서만 IPA가 필요합니다.
- <a id="d2-term-crossbar"></a>**Crossbar**: 여러 Sensor 입력을 ISI Pipe에 연결하는 전환 장치입니다.
- <a id="d2-term-csc"></a>**CSC**: Color Space 변환을 뜻합니다. 여기에서는 Source Pad에 Color Space 지정을 요청하는 Flag와 관련됩니다.
- <a id="d2-term-csi"></a>**CSI**: CSI는 카메라 Sensor의 영상 신호를 수신 장치로 전달하는 카메라 직렬 Interface입니다.
- <a id="d2-term-d-phy"></a>**D-PHY**: 카메라와 칩 사이에서 영상 신호를 주고받는 물리 계층의 표준입니다. MIPI가 정한 여러 물리 계층 가운데 하나입니다.
- <a id="d2-term-deadlock"></a>**Deadlock**: 둘 이상의 실행 흐름이 서로 상대의 작업이 끝나기를 기다려 진행하지 못하는 상태입니다.
- <a id="d2-term-debug"></a>**DEBUG**: 문제의 원인을 찾을 수 있도록 프로그램의 내부 동작까지 자세히 기록하게 하는 로그 수준입니다.
- <a id="d2-term-전용-handler"></a>**Dedicated Handler**: 특정 Hardware Platform을 위해 따로 만든 Pipeline Handler입니다. 공식 문서의 지원 목록에 대상 Platform과 함께 적혀 있습니다.
- <a id="d2-term-deferred-deletion"></a>**Deferred Deletion**: Object를 바로 삭제하지 않고 소속 Thread가 나중에 삭제하도록 요청하는 방식입니다.
- <a id="d2-term-delayedcontrols"></a>**DelayedControls**: 설정 효과가 즉시 나타나지 않는 Sensor Control의 처리를 돕는 Class입니다. Control이 적용되기까지 걸리는 시간과 Frame의 시작 시점을 고려해 설정과 Frame의 관계를 관리합니다.  
  관련 용어 · [Control](#d2-term-control) · [Frame](#d2-term-frame)  
  코드 · `DelayedControls`
- <a id="d2-term-의존-노드"></a>**Dependency Node**: Media Device를 사용하기 전에 먼저 준비되어야 하는 Device Node입니다. Media Device의 구성 요소마다 대응하는 Node가 있을 수 있으며, 아직 없는 Node가 있으면 libcamera는 그 Media Device의 추가를 미룹니다.
- <a id="d2-term-descriptor"></a>**Descriptor**: 대상이나 자원의 속성을 설명하거나 프로그램이 자원을 참조하는 데 쓰는 값입니다.
- <a id="d2-term-destructor"></a>**Destructor**: Object의 수명이 끝날 때 정리에 사용되는 특별한 Function입니다.
- <a id="d2-term-device-lock"></a>**Device Lock**: 카메라를 사용하는 동안 다른 libcamera Process의 사용을 막으려고 거는 잠금입니다. 같은 방식을 따르는 참여자 사이에서 유효합니다.
- <a id="d2-term-device-node"></a>**Device Node**: entity를 열어 사용할 수 있게 운영체제가 제공하는 장치 접근 지점입니다.
- <a id="d2-term-devicematch"></a>**DeviceMatch**: Driver 이름과 entity 조건으로 원하는 Media Device를 설명하는 검색 조건입니다.
- <a id="d2-term-dewarper"></a>**Dewarper**: 렌즈 Distortion Correction 등을 위해 ISP 출력 뒤에서 영상을 다시 처리하는 장치입니다.
- <a id="d2-term-digital-crop"></a>**Digital Crop**: 영상 데이터에서 필요한 일부 영역을 잘라 내는 것입니다.
- <a id="d2-term-dma"></a>**DMA**: 직접 Memory 접근(Direct Memory Access). 장치가 CPU의 개입을 최소화하며 Memory의 데이터를 주고받는 방식입니다. 이 문서의 CPU Debayer 측정에는 DMA 동기화 구간이 포함됩니다.
- <a id="d2-term-dmabuf"></a>**DMA-BUF**: 장치와 Process가 File Descriptor를 통해 같은 Memory를 공유할 수 있게 하는 Linux Buffer Object입니다. 장치가 만든 Buffer를 내보내는 경우와 이미 있는 DMA-BUF를 가져오는 경우를 구분해 확인하세요.  
  관련 용어 · [FrameBuffer::Plane](#d2-term-framebuffer-plane) · [File Descriptor](#d2-term-파일-디스크립터)  
  코드 · `FrameBuffer::Plane`
- <a id="d2-term-dng"></a>**DNG**: Digital Negative의 약자로, Adobe가 공개한 TIFF 기반의 원시 영상 파일 형식이며 Sensor의 원시 데이터와 해석에 필요한 Metadata를 담습니다.
- <a id="d2-term-dqbuf"></a>**DQBUF**: DQBUF는 처리가 끝난 영상 Buffer의 정보를 Application이 돌려받는 호출입니다.
- <a id="d2-term-driver"></a>**Driver**: 운영체제에서 Hardware 장치를 제어하는 Software입니다. libcamera는 Driver에 Buffer를 요청하거나 등록해 영상 장치와 데이터를 주고받습니다.
- <a id="d2-term-dup"></a>**dup**: dup은 이미 열린 대상을 함께 가리키는 새 fd를 만드는 호출입니다.
- <a id="d2-term-dw100"></a>**DW100**: 렌즈 때문에 휘거나 비틀린 영상의 형태를 바로잡는 데 쓰는 Hardware 장치의 모델 이름입니다.
- <a id="d2-term-eacces"></a>**EACCES**: Camera::queueRequest는 카메라가 Running 상태가 아니면 Request를 Queue에 넣지 않고 -EACCES를 반환합니다. 다만 연결이 끊겼는지를 상태보다 먼저 확인하므로, 연결이 끊긴 카메라에는 -ENODEV를 반환합니다.  
  관련 용어 · [ENODEV](#d2-term-enodev) · [CameraRunning](#d2-term-camerarunning)  
  코드 · `Camera::queueRequest`
- <a id="d2-term-eagain"></a>**EAGAIN**: EAGAIN은 논블로킹으로 연 장치에서 DQBUF로 가져올 영상이 아직 없을 때 받을 수 있는 오류입니다.
- <a id="d2-term-ebusy"></a>**EBUSY**: EBUSY는 현재 상태에서 Request를 처리할 수 없을 때 전달되는 오류입니다. Android 카메라 열기 경로에서는 카메라가 Available 상태가 아니거나 PipelineHandler가 카메라 획득에 실패했을 때 아래 계층에서 전달됩니다. V4L2 호환 계층에서는 예를 들어 Buffer 제어 권한이 없는 파일이 QBUF를 호출하거나, 더 높은 우선순위의 파일이 있는 상태에서 S_FMT을 호출하거나, Mapping이나 실행 상태가 남은 채 count 0의 REQBUFS를 호출할 때 받을 수 있습니다.
- <a id="d2-term-eexist"></a>**EEXIST**: 이미 존재하는 항목 때문에 작업을 거절할 때 쓰는 오류 코드입니다.
- <a id="d2-term-egl"></a>**EGL**: 그래픽 처리와 디스플레이 환경을 연결하는 Interface입니다. 이 문서에서는 GPU를 이용하는 Debayer 처리 경로와 관련되며, EGL 지원이 있어도 실제 경로를 확인해야 합니다.
- <a id="d2-term-einval"></a>**EINVAL**: Function에 전달한 값이나 요청 내용이 올바르지 않을 때 이를 알리는 오류 이름이며, 반환값에는 음수 부호를 붙여 나타내기도 합니다.
- <a id="d2-term-elf"></a>**ELF**: Executable and Linkable Format의 줄임말로, Linux에서 실행 파일과 공유 Object에 쓰는 파일 형식입니다. libcamera는 IPA를 실행하기 전에 이 Format에서 ipaModuleInfo 심벌을 읽어 식별 정보를 확인합니다.
- <a id="d2-term-encoded"></a>**ENCODED**: GstVideoFormat 값의 하나로, Pixel 배치를 직접 기술하지 않는 압축 영상 Format을 나타냅니다. 이 장에서는 Format이 ENCODED이면 Stride가 달라도 복사용 video pool을 만들지 않습니다.
- <a id="d2-term-enobufs"></a>**ENOBUFS**: Buffer 공간이 부족함을 뜻하는 오류 코드입니다. 이 장의 Request 제출 과정에서는 풀에서 Buffer를 얻지 못해 Request를 제출하지 않을 때 음수 값으로 반환합니다. 완료 Request 처리에서는 바로 처리할 다음 완료 Request가 없다는 뜻으로도 씁니다.
- <a id="d2-term-enodev"></a>**ENODEV**: Camera::queueRequest에서 -ENODEV는 카메라 연결이 끊어졌을 때 반환되는 오류입니다. 연결 상태를 Running 상태보다 먼저 확인하므로, 이 오류를 받았다면 먼저 카메라 연결을 살펴보세요.  
  관련 용어 · [EACCES](#d2-term-eacces) · [Hotplug](#d2-term-hotplug)  
  코드 · `Camera::queueRequest`
- <a id="d2-term-enoent"></a>**ENOENT**: ENOENT는 필요한 대상을 찾거나 얻지 못했음을 나타내는 오류 코드입니다. Request에 맞는 Buffer나 Cache, 빈 Buffer Index가 없을 때와 RkISP1CameraData::loadIPA가 IPA Proxy를 받지 못했을 때에도 반환됩니다.
- <a id="d2-term-enolink"></a>**ENOLINK**: `MediaPipeline::init`이 목표 장치까지의 경로를 찾지 못했을 때 음수로 반환하는 오류 값입니다.
- <a id="d2-term-enomem"></a>**ENOMEM**: 필요한 Memory나 Buffer를 확보하지 못했음을 나타내는 오류 코드입니다.
- <a id="d2-term-enotty"></a>**ENOTTY**: ENOTTY는 호환 계층이 지원하지 않는 ioctl 요청을 받았을 때 반환하는 오류입니다.
- <a id="d2-term-enuminput"></a>**ENUMINPUT**: 이 호환 계층에서 ENUMINPUT(VIDIOC_ENUMINPUT)은 Index 0인 입력 하나만 카메라 유형(V4L2_INPUT_TYPE_CAMERA)으로, QUERYCAP의 card 값을 이름으로 하여 알려 주며, 그 밖의 Index에는 EINVAL로 실패합니다.
- <a id="d2-term-환경-변수"></a>**Environment Variable**: 프로그램을 실행할 때 이름과 값으로 전달하는 설정입니다.
- <a id="d2-term-error"></a>**ERROR**: ERROR Flag는 돌려받은 Buffer의 영상에 오류가 있어 정상 결과로 쓰면 안 된다는 표시입니다.
- <a id="d2-term-eshutdown"></a>**ESHUTDOWN**: 정지 중인 대상에 작업을 요청했음을 나타내는 오류 코드입니다.
- <a id="d2-term-eusers"></a>**EUSERS**: EUSERS는 Android 열기 진입점이 EBUSY를 받았을 때 바꾸어 반환하는 오류이며, 다른 Process가 카메라를 사용 중이라는 원인을 확정하지는 않습니다.
- <a id="d2-term-이벤트-루프"></a>**Event Loop**: Event Loop는 Thread에 도착한 Event와 Message를 반복해서 꺼내 처리합니다. Event Loop가 실행되지 않으면 그 Thread에 맡긴 지연 삭제도 자동으로 처리되지 않습니다. 따라서 종료 순서를 확인하세요.  
  관련 용어 · [Thread](#d2-term-스레드) · [Deferred Deletion](#d2-term-deferred-deletion)  
  코드 · `Thread::exec`
- <a id="d2-term-eventfd"></a>**eventfd**: 값을 쓰면 읽기 이벤트가 생기는 Linux의 fd이며, 시험에서 Fence 대용으로 씁니다.
- <a id="d2-term-exdev"></a>**EXDEV**: 여기서는 Request를 만든 Camera와 Request를 제출받은 Camera가 다름을 나타내는 오류 코드입니다.  
  관련 용어 · [Request](#d2-term-request) · [EACCES](#d2-term-eacces)  
  코드 · `Camera::queueRequest`
- <a id="d2-term-종료-코드"></a>**Exit Code**: 프로그램이 끝나면서 돌려주는 숫자입니다. 보통 0은 오류 없이 끝났다는 뜻입니다.
- <a id="d2-term-expbuf"></a>**EXPBUF**: EXPBUF는 영상 Buffer를 다른 처리부에 넘길 수 있도록 별도의 fd를 요청하는 호출입니다.
- <a id="d2-term-export"></a>**Export**: 장치가 만든 Buffer를 다른 곳에서 쓸 수 있도록 DMA-BUF로 내보내는 작업입니다.
- <a id="d2-term-external"></a>**EXTERNAL**: 카메라가 기기의 앞면이나 뒷면이 아니라 기기 바깥에 연결된 것으로 분류됨을 나타내는 방향 값입니다.
- <a id="d2-term-facing"></a>**Facing**: 카메라가 기기의 앞면, 뒷면, 외장 중 어디에 있는 것으로 보고되는지 나타내는 값입니다.
- <a id="d2-term-factory"></a>**Factory**: 필요한 Object를 만드는 역할을 맡은 Object입니다. libcamera에서는 등록된 Factory가 장치에 맞는 Pipeline Handler를 만드는 데 쓰입니다.
- <a id="d2-term-factory-registration"></a>**Factory Registration**: 담당자를 만들 수 있도록 명단에 이름을 올리는 일입니다. 이름이 올라 있어도 담당할 장치를 찾았다는 뜻은 아닙니다.
- <a id="d2-term-fd"></a>**fd**: fd는 프로그램이 열어 둔 파일이나 장치를 가리키는 번호입니다.
- <a id="d2-term-fence"></a>**Fence**: Fence는 앞선 작업이 끝났는지 알 수 있도록 준비 신호를 File Descriptor로 감싼 Object입니다. Buffer에 기존 Fence가 남아 있으면 Request::addBuffer()가 -EEXIST를 반환할 수 있습니다. Buffer를 다시 등록할 때 남아 있는 Fence를 확인하세요.  
  관련 용어 · [ReuseBuffers](#d2-term-reusebuffers) · [FrameBuffer](#d2-term-framebuffer)  
  코드 · `Request::addBuffer`
- <a id="d2-term-화각"></a>**Field of View**: 카메라가 한 번에 담는 장면의 범위입니다. 같은 출력 크기라도 Sensor에서 읽는 영역이 다르면 이 범위가 달라질 수 있으므로, Resolution만 보고 원하는 장면이 담긴다고 판단하지 마세요.  
  관련 용어 · [Digital Crop](#d2-term-digital-crop) · [Sensor](#d2-term-센서)  
  코드 · `SensorConfiguration`
- <a id="d2-term-파일-디스크립터"></a>**File Descriptor**: File Descriptor는 프로그램이 연 파일이나 장치를 가리키는 번호입니다. 예를 들어 DMA-BUF를 공유하거나 이미 열린 장치를 전달할 때 이 번호가 무엇을 가리키는지 확인하세요.  
  관련 용어 · [DMA-BUF](#d2-term-dmabuf) · [Fence](#d2-term-fence)  
  코드 · `UniqueFD`
- <a id="d2-term-flag"></a>**Flag**: 상태나 선택 여부를 나타내는 값 또는 표시입니다.
- <a id="d2-term-flip"></a>**Flip**: 영상을 좌우 또는 상하로 뒤집는 동작입니다. Sensor에 따라 Bayer 순서가 바뀔 수 있습니다.
- <a id="d2-term-형식"></a>**Format**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 흘려보낼 수 있습니다.
- <a id="d2-term-포매터"></a>**Formatter**: Sensor에서 영상 입력 장치로 가는 경로 중간에서 Pixel 데이터의 Format을 맞추는 장치입니다. 제품 구성에 따라 없을 수 있습니다.
- <a id="d2-term-fourcc"></a>**FourCC**: Pixel Format을 네 문자로 식별하는 코드입니다.
- <a id="d2-term-frame"></a>**Frame**: 카메라가 촬영한 영상 한 장입니다. 연속해서 전달되는 Frame들이 영상이 됩니다.
- <a id="d2-term-frame-completion"></a>**Frame Completion**: Capture를 요청한 Frame 한 장의 처리가 끝나 프로그램에 결과가 돌아온 상태입니다.
- <a id="d2-term-frame-length"></a>**Frame Length**: 한 Frame의 전체 길이를 line 단위로 나타낸 값이며, 출력 높이와 VBLANK의 합입니다.
- <a id="d2-term-frame-rate"></a>**Frame Rate**: 초당 촬영하거나 전달하는 Frame의 수입니다.
- <a id="d2-term-framebuffer"></a>**FrameBuffer**: FrameBuffer는 영상 한 장을 담는 메모리 구획(Plane)의 배치와 촬영이 끝난 뒤의 결과 정보(Metadata)를 함께 보관합니다. 저장 영역의 배치와 촬영 결과는 서로 다른 정보이므로 각각 확인하세요.  
  관련 용어 · [FrameBuffer::Plane](#d2-term-framebuffer-plane) · [FrameMetadata](#d2-term-framemetadata) · [Fence](#d2-term-fence)  
  코드 · `FrameBuffer::planes`
- <a id="d2-term-framebuffer-plane"></a>**FrameBuffer::Plane**: FrameBuffer::Plane은 Frame의 한 Plane을 저장할 영역을 DMA-BUF File Descriptor, 시작 Offset, Length로 나타냅니다. 여러 Plane이 같은 DMA-BUF를 쓴다면 Offset이 서로 달라야 하고, Offset과 Length로 정한 영역도 겹치지 않아야 합니다.  
  관련 용어 · [FrameMetadata::Plane](#d2-term-framemetadata-plane) · [DMA-BUF](#d2-term-dmabuf)  
  코드 · `FrameBuffer::planes`
- <a id="d2-term-framebufferallocator"></a>**FrameBufferAllocator**: Application이 다른 곳에서 Buffer를 구하기 어려울 때 카메라를 통해 Buffer를 만들 수 있는 선택적 할당기입니다.
- <a id="d2-term-framecancelled"></a>**FrameCancelled**: Frame이 완성되기 전에 촬영이 중단되었음을 나타내는 FrameMetadata 상태입니다. 이때 영상 데이터와 status를 제외한 모든 Metadata 필드는 유효하지 않습니다.  
  관련 용어 · [FrameMetadata](#d2-term-framemetadata) · [Frame](#d2-term-frame)  
  코드 · `FrameMetadata`
- <a id="d2-term-frameerror"></a>**FrameError**: Frame 데이터가 일부 또는 전부 손상되거나 누락되는 등 유효하지 않음을 나타내는 FrameMetadata 상태입니다. 이때 status, sequence, timestamp는 유효하지만 다른 Metadata 필드는 유효하지 않을 수 있습니다.  
  관련 용어 · [FrameMetadata](#d2-term-framemetadata) · [Frame](#d2-term-frame)  
  코드 · `FrameMetadata`
- <a id="d2-term-framemetadata"></a>**FrameMetadata**: FrameMetadata에는 Buffer의 완료 상태와 순번, 시각, Plane별 사용 Byte가 담깁니다. Request의 상태만 보고 Frame이 유효하다고 판단하지 말고 FrameMetadata의 상태도 확인하세요.  
  관련 용어 · [FrameSuccess](#d2-term-framesuccess) · [FrameError](#d2-term-frameerror) · [FrameCancelled](#d2-term-framecancelled) · [FrameStartup](#d2-term-framestartup)  
  코드 · `FrameBuffer::metadata`
- <a id="d2-term-framemetadata-plane"></a>**FrameMetadata::Plane**: FrameMetadata::Plane의 bytesused는 Line Padding을 포함해 해당 Plane의 데이터가 차지하는 Byte 수입니다. 압축 Format에서는 Frame마다 달라질 수 있습니다. 저장 영역을 나타내는 FrameBuffer::Plane과 구분하세요. 또한 FrameMetadata의 status에서 해당 Metadata 필드가 유효한지, FrameBuffer가 아직 재사용되거나 삭제되지 않았는지 확인하세요.  
  관련 용어 · [FrameBuffer::Plane](#d2-term-framebuffer-plane) · [FrameMetadata](#d2-term-framemetadata)  
  코드 · `FrameMetadata::planes`
- <a id="d2-term-framestartup"></a>**FrameStartup**: Frame은 촬영되었지만 IPA가 초기 시작 또는 재설정 단계에 있음을 나타내는 FrameMetadata 상태입니다. Metadata 필드는 모두 유효하지만 영상 품질 때문에 해당 Frame을 사용하지 않도록 권장합니다.  
  관련 용어 · [FrameMetadata](#d2-term-framemetadata) · [IPA](#d2-term-ipa)  
  코드 · `FrameMetadata`
- <a id="d2-term-framesuccess"></a>**FrameSuccess**: Frame이 성공적으로 촬영되어 유효한 데이터를 담고 있음을 나타내는 FrameMetadata 상태입니다. 이 상태에서는 FrameMetadata의 모든 필드가 유효합니다.  
  관련 용어 · [FrameMetadata](#d2-term-framemetadata) · [Frame](#d2-term-frame)  
  코드 · `FrameMetadata`
- <a id="d2-term-framework"></a>**Framework**: Software를 만들거나 실행할 때 공통 기능과 구조를 제공하는 기반입니다.
- <a id="d2-term-function"></a>**Function**: 특정 작업을 수행하도록 묶어 이름을 붙인 코드입니다.
- <a id="d2-term-범용-handler"></a>**Generic Handler**: 특정 Platform 하나가 아니라 USB 카메라처럼 같은 방식으로 다룰 수 있는 여러 장치를 맡는 Pipeline Handler입니다.
- <a id="d2-term-globalconfiguration"></a>**GlobalConfiguration**: libcamera의 전역 설정을 읽고 관리하는 구성 요소입니다. 사용자 위치부터 설정 파일을 찾으며, 처음 찾은 파일만 사용하고 다른 파일과 병합하지 않습니다. 해당 설정에 비어 있지 않은 Environment Variable이 지정되어 있으면 파일의 값을 덮어쓸 수 있습니다.  
  관련 용어 · [Environment Variable](#d2-term-환경-변수) · [Preferred Pipeline List](#d2-term-preferred-pipeline-list)  
  코드 · `GlobalConfiguration`
- <a id="d2-term-gpu"></a>**GPU**: 그래픽 처리 장치(Graphics Processing Unit). 이미지처럼 많은 데이터를 병렬로 처리하는 장치입니다. 이 문서에서는 Debayer 처리에 사용될 수 있지만, gpu 설정만으로 실제 사용을 증명할 수는 없습니다.
- <a id="d2-term-graph"></a>**Graph**: 요소와 그 사이의 연결 관계를 나타낸 구조입니다.
- <a id="d2-term-hal"></a>**HAL**: Android Framework와 카메라 구현 사이를 잇는 Hardware 추상화 계층입니다.
- <a id="d2-term-handler"></a>**Handler**: 특정 장치나 작업의 처리를 맡는 Object입니다. 예를 들어 Pipeline Handler는 카메라 장치별 동작을 처리합니다.
- <a id="d2-term-hardware"></a>**Hardware**: 컴퓨터나 카메라를 이루는 물리적인 장치입니다.
- <a id="d2-term-하드웨어-리비전"></a>**Hardware Revision**: Hardware의 버전을 나타내는 값입니다. Media Device에서 읽으며, 값의 형식은 Driver마다 다릅니다.
- <a id="d2-term-hblank"></a>**HBLANK**: 한 줄에서 보이는 Pixel 뒤에 더해지는 수평 여백입니다.
- <a id="d2-term-home"></a>**HOME**: 사용자의 홈 디렉터리 경로를 나타내는 Environment Variable입니다. 이 문서에서는 XDG_CONFIG_HOME이 정의되지 않았을 때 HOME/.config가 사용자 설정 탐색에 사용됩니다.
- <a id="d2-term-hotplug"></a>**Hotplug**: 시스템이 동작하는 중에 장치를 연결하거나 분리하는 것입니다.
- <a id="d2-term-id"></a>**ID**: 여러 대상 가운데 특정한 하나를 구별하기 위해 붙이는 이름이나 번호입니다.
- <a id="d2-term-immutable-link"></a>**Immutable Link**: 사용자 공간에서 활성화 상태를 바꿀 수 없는 Media Link입니다.  
  관련 용어 · [MEDIA_LNK_FL_ENABLED](#d2-term-media_lnk_fl_enabled)
- <a id="d2-term-import"></a>**Import**: 이미 있는 DMA-BUF를 장치가 받아 쓸 수 있도록 Buffer 관리를 준비하는 작업입니다.
- <a id="d2-term-index"></a>**Index**: 여러 항목 가운데 특정 항목을 구별하기 위해 붙이는 번호입니다. Buffer Cache에서는 장치의 Buffer 번호를 Index로 사용해 연결된 DMA-BUF와 사용 여부를 관리합니다.
- <a id="d2-term-info"></a>**INFO**: 일반적인 실행 정보를 나타내는 로그 수준입니다. 이 문서의 Benchmark:INFO는 Benchmark 범주에 INFO 수준을 지정하는 예이며, 디렉터리 경로를 나타내는 Environment Variable인 HOME과 다릅니다.
- <a id="d2-term-상속"></a>**Inheritance**: 이미 있는 Class의 기능을 물려받아 새 Class를 만드는 C++의 방법입니다.
- <a id="d2-term-inode"></a>**inode**: 파일 Object를 식별하는 번호이며, 서로 다른 fd가 같은 Object를 가리키는지 비교할 때 사용합니다.
- <a id="d2-term-instance"></a>**Instance**: 어떤 프로그램이나 Object가 실제로 만들어져 동작하는 개별 단위입니다. 여러 libcamera Instance가 같은 장치에 접근하려 할 수 있어 장치 사용권을 확인합니다.
- <a id="d2-term-interface"></a>**Interface**: 구성 요소들이 기능을 사용하거나 정보를 주고받는 방법을 정의한 경계입니다.
- <a id="d2-term-내부-pipe"></a>**Internal Pipe**: RkISP1에서 영상 데이터가 Sensor부터 ISP까지 지나가는 장치와 Media Link의 묶음입니다. Pipeline Handler는 Sensor에 설정한 Format을 이 경로를 따라 ISP까지 전달합니다.
- <a id="d2-term-ioctl"></a>**ioctl**: ioctl은 프로그램이 장치에 설정이나 제어 요청을 보낼 때 쓰는 호출입니다.
- <a id="d2-term-ipa"></a>**IPA**: 카메라에서 얻은 통계를 바탕으로 노출이나 색 같은 화질 설정값을 계산하는 Module입니다. 영상 처리 Algorithm이 이 계산을 수행합니다.
- <a id="d2-term-ipu3"></a>**IPU3**: Intel의 일부 프로세서 Platform에서 카메라 영상 신호를 처리하는 Hardware의 3세대 제품입니다.
- <a id="d2-term-ipu6"></a>**IPU6**: Intel의 일부 프로세서 Platform에서 카메라 영상 신호를 처리하는 Hardware의 6세대 제품입니다.
- <a id="d2-term-isi"></a>**ISI**: i.MX8 계열에서 영상 입력을 받아 크기와 Format을 처리하는 Image Sensing Interface입니다.
- <a id="d2-term-isi-채널"></a>**ISI Channel**: ISI 안에서 영상 입력을 처리하는 Hardware 단위입니다. i.MX8MP의 ISI에는 2개가 있습니다.
- <a id="d2-term-isp"></a>**ISP**: 이미지 Sensor가 내보낸 원시 데이터를 색 보정과 잡음 제거 등을 거쳐 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.
- <a id="d2-term-jea"></a>**JEA**: ChromeOS 빌드에서 EncoderJea가 JPEG 인코딩에 사용하는 CrOS 경로입니다. EncoderJea는 cros::JpegCompressor를 호출합니다.
- <a id="d2-term-jpeg"></a>**JPEG**: 이미지를 압축해 저장하는 Format입니다. 이 장에서는 Capture한 원본을 후처리로 인코딩해 Android 목적지 Buffer에 쓰는 사진 출력을 가리킵니다.
- <a id="d2-term-커널"></a>**Kernel**: 운영체제의 중심 부분입니다. 프로그램의 요청을 받아 Driver를 통해 Hardware를 움직입니다.
- <a id="d2-term-lc-compliance"></a>**lc-compliance**: 카메라가 libcamera에서 기대하는 대로 동작하는지 시험하는 libcamera의 명령행 프로그램입니다.
- <a id="d2-term-libcamera"></a>**libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- <a id="d2-term-libcamera_log_levels"></a>**LIBCAMERA_LOG_LEVELS**: libcamera의 로그 수준을 범주별로 지정하는 Environment Variable입니다. 범주와 수준을 지정하면 문제 조사에 필요한 상세 로그를 선택해 볼 수 있습니다.  
  관련 용어 · [Environment Variable](#d2-term-환경-변수) · [DEBUG](#d2-term-debug)
- <a id="d2-term-libcamerify"></a>**libcamerify**: libcamerify는 V4L2 호환 계층을 미리 불러온 상태로 Application을 실행하는 스크립트입니다.
- <a id="d2-term-library"></a>**Library**: 다른 프로그램이 사용할 수 있도록 기능을 모아 둔 Software입니다.
- <a id="d2-term-line-length"></a>**Line Length**: Sensor가 한 줄을 처리하는 길이를 Pixel 단위로 나타낸 값이며, 출력 너비와 HBLANK의 합입니다.
- <a id="d2-term-linux"></a>**Linux**: 컴퓨터의 장치와 자원을 관리하는 운영체제 Kernel입니다.
- <a id="d2-term-lockf"></a>**lockf**: 파일이나 장치에 잠금을 걸거나 푸는 Function입니다. libcamera는 여러 libcamera Instance가 같은 Media Device를 함께 사용하지 못하게 하려고 씁니다.
- <a id="d2-term-log"></a>**LOG**: 심각도에 따라 Message를 기록하는 Macro이며, Fatal 심각도는 디버그 검사와 달리 NDEBUG 정의 여부와 관계없이 Process를 중단합니다.  
  관련 용어 · [ASSERT](#d2-term-assert) · [NDEBUG](#d2-term-ndebug)
- <a id="d2-term-매크로"></a>**Macro**: 전처리 단계에서 정의에 따라 토큰으로 확장되는 이름입니다. C와 C++에서 사용하며, 값이나 코드 조각을 나타내거나 Argument를 받을 수 있습니다.
- <a id="d2-term-main-path-self-path"></a>**Main Path / Self Path**: RkISP1 ISP의 두 출력 경로이며, 받을 수 있는 Format과 크기가 다를 수 있습니다.
- <a id="d2-term-mapping"></a>**Mapping**: Buffer를 프로그램이나 출력 장치가 사용할 수 있도록 연결하는 일입니다. 예를 들어 cam이 Buffer의 내용을 파일로 저장할 때는 내용을 읽을 수 있도록 Buffer를 프로그램의 Memory 주소에 연결합니다.
- <a id="d2-term-match"></a>**match**: Handler가 자신이 맡을 장치를 찾아 카메라를 구성해 보는 단계입니다.
- <a id="d2-term-media-bus-code"></a>**Media Bus Code**: Sensor와 Hardware 블록 사이에서 주고받는 데이터 Format을 나타내는 값입니다.
- <a id="d2-term-media-device"></a>**Media Device**: 영상 장치와 그 연결 구성을 관리하는 Linux의 장치입니다.
- <a id="d2-term-media-entity"></a>**Media Entity**: Media Device의 Graph를 이루는 구성 요소입니다.
- <a id="d2-term-media-graph"></a>**Media Graph**: 카메라를 이루는 장치와 Pad, Media Link의 연결 관계를 나타낸 Graph입니다.
- <a id="d2-term-media-link"></a>**Media Link**: 한 장치의 Source Pad와 다른 장치의 Sink Pad를 잇는 연결이며, 활성화 상태를 Flag로 나타냅니다.
- <a id="d2-term-media_lnk_fl_enabled"></a>**MEDIA_LNK_FL_ENABLED**: Media Link가 활성화되어 있음을 나타내는 Flag입니다. 영상 경로를 구성할 때 이 Flag로 해당 Link가 켜져 있는지 확인할 수 있습니다.  
  관련 용어 · [Media Link](#d2-term-media-link) · [Flag](#d2-term-flag)  
  코드 · `MediaLink::setEnabled`
- <a id="d2-term-mediadevice"></a>**MediaDevice**: Kernel의 Media Device 하나를 libcamera 안에서 나타내는 Object입니다.
- <a id="d2-term-memory"></a>**Memory**: 프로그램과 장치가 데이터와 작업에 필요한 값을 저장하는 공간입니다. 영상 Buffer의 Memory는 영상 데이터를 담으며, DMA-BUF를 통해 장치와 Process가 공유할 수 있습니다.
- <a id="d2-term-meson"></a>**Meson**: 소스 코드를 실행 파일과 Library로 만드는 과정을 설정하는 빌드 도구입니다. libcamera는 이 도구로 빌드하고 시험을 실행합니다.
- <a id="d2-term-message"></a>**Message**: 프로그램이나 구성 요소 사이에서 전달하는 정보입니다.
- <a id="d2-term-metadata"></a>**Metadata**: 영상 데이터 자체가 아니라 영상에 딸린 정보를 뜻합니다. 예를 들어 촬영 시각이나 Frame의 처리 상태가 여기에 담길 수 있습니다.
- <a id="d2-term-mipi"></a>**MIPI**: 카메라나 화면 같은 모바일 기기 부품 사이의 연결 표준을 정하는 업계 단체이며, 그 단체가 정한 표준을 가리킬 때도 씁니다.
- <a id="d2-term-mmap"></a>**MMAP**: V4L2 Driver가 할당한 Buffer를 사용하는 Memory 방식입니다.
- <a id="d2-term-mode"></a>**Mode**: 장치나 프로그램이 동작하는 조건 또는 방식입니다.
- <a id="d2-term-module"></a>**Module**: 특정 기능을 담당하도록 나눈 Software 구성 요소입니다.
- <a id="d2-term-mutex"></a>**Mutex**: 공유 자원에 여러 Thread가 동시에 접근하지 못하도록 하는 동기화 장치입니다.
- <a id="d2-term-ndebug"></a>**NDEBUG**: 정의하면 ASSERT의 디버그 검사를 비활성화하지만 LOG의 Fatal 중단 동작은 끄지 않는 빌드 Macro입니다.  
  관련 용어 · [ASSERT](#d2-term-assert) · [LOG](#d2-term-log)
- <a id="d2-term-node"></a>**Node**: 연결 관계를 나타내는 Graph의 구성 요소입니다. Device Node는 운영체제에서 장치에 접근하는 지점을 뜻하기도 합니다.
- <a id="d2-term-not_present"></a>**NOT_PRESENT**: 카메라가 없어졌다고 Framework에 알리는 상태 값입니다.
- <a id="d2-term-null"></a>**null**: 값이나 참조 대상이 없음을 나타내는 표현입니다.
- <a id="d2-term-nv12"></a>**NV12**: 밝기와 색차를 두 논리 Plane에 나누어 담는 YUV 4:2:0 Pixel Format입니다. 색차 Plane에는 Cb와 Cr이 교대로 배열되며, 색차는 가로와 세로 방향으로 표본을 줄입니다. 실제 Buffer에서 Plane이 어떻게 저장되는지는 별도로 확인해야 합니다.  
  관련 용어 · [Pixel Format](#d2-term-pixel-format) · [YUV](#d2-term-yuv)  
  코드 · `StreamConfiguration`
- <a id="d2-term-nxp"></a>**NXP**: 자동차와 산업 기기 등에 쓰이는 프로세서와 반도체를 만드는 회사의 이름입니다.
- <a id="d2-term-object"></a>**Object**: 데이터와 그 데이터를 다루는 동작을 함께 가진 프로그램의 구성 요소입니다. 예를 들어 video 장치 Object는 V4L2 영상 장치 하나를 다룹니다.
- <a id="d2-term-offset"></a>**Offset**: 기준 위치에서 특정 위치까지의 거리입니다. Buffer에서는 보통 Byte 단위로 나타냅니다.
- <a id="d2-term-ok"></a>**OK**: Android 결과의 Buffer 상태 CAMERA3_BUFFER_STATUS_OK입니다. Adapter가 해당 Buffer를 성공으로 기록했다는 뜻이며, 데이터가 온전하다는 보장은 아닙니다.
- <a id="d2-term-open-source"></a>**Open Source**: 소스 코드를 공개하고 정해진 license에 따라 사용과 수정을 허용하는 방식입니다.
- <a id="d2-term-packing"></a>**Packing**: Pixel 값을 Memory에 담는 방식입니다. 비트를 빈틈없이 이어 담는 방식, 압축해 담는 방식, 따로 묶지 않는 방식이 있습니다. Bit Depth가 같아도 이 방식이 다르면 데이터의 배치가 다릅니다.
- <a id="d2-term-pad"></a>**Pad**: 장치에서 데이터가 들어오거나 나가는 연결 지점입니다. 들어오는 쪽이 Sink Pad이고 나가는 쪽이 Source Pad입니다.
- <a id="d2-term-parameter"></a>**Parameter**: 동작 조건이나 설정을 나타내는 값입니다.
- <a id="d2-term-params"></a>**params**: RkISP1의 ISP에 처리 설정값을 전달하는 Device Node입니다.
- <a id="d2-term-params-block"></a>**Params Block**: RkISP1의 ISP에 전달하는 처리 설정값을 기능별로 나눈 묶음입니다. Driver가 지원하는 묶음의 종류는 다를 수 있습니다.
- <a id="d2-term-pipe"></a>**Pipe**: 데이터를 한 곳에서 다른 곳으로 전달하는 통로입니다.
- <a id="d2-term-pipeline"></a>**Pipeline**: Sensor에서 나온 영상 데이터가 여러 장치를 거쳐 처리되고 전달되는 흐름입니다. libcamera에서는 장치별로 다른 이 흐름을 Pipeline Handler가 관리합니다.
- <a id="d2-term-pipeline-handler"></a>**Pipeline Handler**: Pipeline Handler는 장치 종류에 맞게 Pipeline을 처리하는 Object입니다. 예를 들어 UVC 카메라는 PipelineHandlerUVC가 처리합니다. 동작을 조사할 때는 해당 장치를 맡는 Handler부터 확인하세요.  
  관련 용어 · [Factory Registration](#d2-term-factory-registration) · [REGISTER_PIPELINE_HANDLER](#d2-term-register_pipeline_handler)  
  코드 · `PipelineHandler::match`
- <a id="d2-term-pisp"></a>**PiSP**: Raspberry Pi 5에 쓰이는 영상 처리 Hardware의 이름입니다. libcamera는 VC4 계열과 별도의 Pipeline Handler로 다룹니다.
- <a id="d2-term-pixel"></a>**Pixel**: 영상을 구성하는 작은 단위로, 위치에 따른 색이나 밝기 정보를 나타냅니다.
- <a id="d2-term-pixel-array"></a>**Pixel Array**: Sensor에 놓인 전체 Pixel의 격자입니다. 영상에 쓰지 않는 Pixel도 포함합니다.
- <a id="d2-term-pixel-format"></a>**Pixel Format**: Pixel Format은 영상의 Pixel 값을 데이터로 표현하는 방식입니다. Format에 따라 색 성분이 Buffer의 Plane에 배치되는 방식이 달라지므로, 영상 크기만 보고 Memory 배치를 가정하지 마세요.  
  관련 용어 · [YUYV](#d2-term-yuyv) · [NV12](#d2-term-nv12)  
  코드 · `StreamConfiguration`
- <a id="d2-term-pixel-rate"></a>**Pixel Rate**: Sensor 출력의 타이밍 계산에 쓰는 초당 Pixel 수입니다.
- <a id="d2-term-plane"></a>**Plane**: 영상 한 장의 데이터를 나누어 담는 Memory 영역 하나입니다. 밝기와 색을 서로 다른 영역에 담는 Format은 Plane이 여러 개입니다.
- <a id="d2-term-플랫폼"></a>**Platform**: 카메라를 사용할 칩과 보드, 그 위에서 동작하는 Driver를 묶어 가리키는 말입니다.
- <a id="d2-term-pointer"></a>**Pointer**: Memory에 있는 Object를 가리키는 값입니다. 예를 들어 Stream Pointer가 null이면 아무 Object도 가리키지 않습니다.
- <a id="d2-term-ppm"></a>**PPM**: Portable Pixmap의 약자로, 짧은 텍스트 헤더 뒤에 RGB Pixel 값을 저장하는 단순한 컬러 영상 파일 형식입니다.
- <a id="d2-term-preferred-pipeline-list"></a>**Preferred Pipeline List**: 시도할 Handler의 이름과 순서를 정하는 설정입니다. 값이 있으면 목록 밖의 Handler는 시도하지 않습니다.
- <a id="d2-term-present"></a>**PRESENT**: Android Adapter가 카메라가 존재한다고 Framework에 알리는 상태 값입니다. 열기 성공을 보장하지는 않습니다.
- <a id="d2-term-프로세스"></a>**Process**: 실행 중인 프로그램 하나입니다. 같은 프로그램을 두 번 실행하면 Process도 두 개가 됩니다.
- <a id="d2-term-qbuf"></a>**QBUF**: V4L2에서 Buffer를 Queue에 넣도록 요청하는 동작입니다. 호환 계층은 Buffer를 Request에 담아 바로 제출하거나 시작 전까지 보관합니다.  
  관련 용어 · [V4L2](#d2-term-v4l2) · [STREAMON](#d2-term-streamon)
- <a id="d2-term-querybuf"></a>**QUERYBUF**: QUERYBUF는 Buffer의 길이, 위치 값, 상태를 확인하는 호출입니다.
- <a id="d2-term-querycap"></a>**QUERYCAP**: QUERYCAP은 장치의 Driver 이름과 지원 기능을 확인하는 호출입니다.
- <a id="d2-term-queryctrl"></a>**QUERYCTRL**: QUERYCTRL(VIDIOC_QUERYCTRL)은 V4L2에서 Control 정보를 조회하는 ioctl이지만, 이 호환 계층의 지원 목록에는 없어 호환 계층이 연 카메라 fd에 호출하면 ENOTTY로 실패합니다.
- <a id="d2-term-queue"></a>**Queue**: 나중에 처리할 항목을 모아 두는 대기열입니다. 예를 들어 Buffer를 장치의 Queue에 등록하면 장치가 이를 사용해 영상 데이터를 처리합니다.
- <a id="d2-term-queueing"></a>**Queueing**: 항목을 나중에 처리할 수 있도록 Queue에 넣는 동작입니다.
- <a id="d2-term-raw"></a>**RAW**: Sensor가 내보낸 데이터를 완성된 영상 Format으로 처리하기 전의 영상 데이터입니다. Sensor에 따라 Bayer 데이터나 단색 데이터 등이 될 수 있습니다.
- <a id="d2-term-reentrancy"></a>**Reentrancy**: Reentrancy는 한 동작이 끝나기 전에 같은 Function이나 같은 Object의 다른 Function을 다시 호출해 진입하는 일입니다. 예를 들어 CameraHalManager가 Mutex를 잡은 채 Callback을 호출했다고 가정해 보세요. 그 Callback이 같은 Manager의 open이나 getCameraInfo를 호출하면 같은 Mutex를 기다리다가 Deadlock이 생길 수 있습니다.  
  관련 용어 · [Mutex](#d2-term-mutex) · [Deadlock](#d2-term-deadlock) · [Callback](#d2-term-callback)  
  코드 · `CameraHalManager::open`
- <a id="d2-term-register"></a>**Register**: 장치의 설정이나 상태 값을 저장하는 Hardware의 작은 저장 공간입니다.
- <a id="d2-term-register_pipeline_handler"></a>**REGISTER_PIPELINE_HANDLER**: Pipeline Handler 구현을 libcamera에 등록하는 Macro입니다. 새 구현을 등록하면 해당 Handler를 생성하는 Factory가 목록에 포함됩니다.  
  관련 용어 · [Pipeline Handler](#d2-term-pipeline-handler) · [Factory Registration](#d2-term-factory-registration)  
  코드 · `PipelineHandler`
- <a id="d2-term-정규식"></a>**Regular Expression**: 찾으려는 문자열의 모양을 기호로 나타내는 표기입니다.
- <a id="d2-term-release-release"></a>**Release (release)**: 획득한 사용권을 돌려주는 단계입니다.
- <a id="d2-term-reqbufs"></a>**REQBUFS**: REQBUFS는 영상 Buffer를 요청하는 호출이며, 개수를 0으로 지정하면 해제를 요청합니다.
- <a id="d2-term-request"></a>**Request**: Request는 촬영에 쓸 Buffer와 Control 값을 담아 카메라 Queue에 제출하는 작업 단위입니다. Camera::queueRequest가 0을 반환해도 촬영 처리가 끝난 것은 아닙니다. 완료 결과는 따로 확인하세요.  
  관련 용어 · [Stream](#d2-term-stream) · [FrameBuffer](#d2-term-framebuffer) · [RequestComplete](#d2-term-requestcomplete) · [RequestCancelled](#d2-term-requestcancelled)  
  코드 · `Camera::queueRequest`
- <a id="d2-term-requestcancelled"></a>**RequestCancelled**: 촬영 중단으로 Request가 취소되어 완료되었음을 나타내는 상태입니다. 연결된 Buffer 중 취소된 것이 있으면 완료 상태가 RequestComplete 대신 이 값으로 설정됩니다.  
  관련 용어 · [RequestComplete](#d2-term-requestcomplete) · [FrameCancelled](#d2-term-framecancelled)  
  코드 · `Request::status`
- <a id="d2-term-requestcomplete"></a>**RequestComplete**: 취소된 Buffer 없이 Request 처리가 완료되었음을 나타내는 상태입니다. 이 상태만으로 영상의 유효성이 보장되지는 않으므로 각 Frame의 상태를 확인해야 합니다.  
  관련 용어 · [FrameMetadata](#d2-term-framemetadata) · [FrameError](#d2-term-frameerror)  
  코드 · `Request::status`
- <a id="d2-term-requeueing"></a>**Requeueing**: 처리가 끝난 항목을 다시 사용하도록 Queue에 넣는 동작입니다.
- <a id="d2-term-resizer"></a>**Resizer**: RkISP1의 출력 경로에서 ISP가 보낸 영상을 자르거나 크기를 바꾸는 장치입니다. 영상을 받는 Video Node 앞에 있습니다. i.MX8MP처럼 여기에서 자르기를 지원하지 않는 칩도 있습니다.
- <a id="d2-term-resolution"></a>**Resolution**: 영상의 가로와 세로 크기를 Pixel 수로 나타낸 값입니다.
- <a id="d2-term-자원-비용"></a>**Resource Cost**: 카메라를 사용할 때 드는 공유 Hardware의 사용량을 0부터 100까지로 추정한 값이며, 클수록 많이 씁니다. HAL이 카메라마다 보고합니다. 함께 쓸 수 없는 장치로 보고되지 않은 카메라들의 합이 100 이하이면 Android는 동시에 열 수 있다고 봅니다.
- <a id="d2-term-reusebuffers"></a>**ReuseBuffers**: Request를 재사용할 때 addBuffer()로 이전에 등록한 Buffer를 그대로 유지하는 선택값입니다. Fence는 재사용되지 않지만 취소 후에도 Buffer에 남아 있을 수 있습니다. 따라서 Fence를 사용할 때는 이 선택값을 쓰지 않아야 합니다.  
  관련 용어 · [Request](#d2-term-request) · [Fence](#d2-term-fence)  
  코드 · `Request::reuse`
- <a id="d2-term-rgb"></a>**RGB**: 빨강, 초록, 파랑의 세 가지 색 성분을 조합하여 Pixel의 색을 나타내는 방식입니다.
- <a id="d2-term-rk3399"></a>**RK3399**: Rockchip이 만든 프로세서 칩의 모델명으로, 연산 장치와 영상 관련 기능을 하나의 칩에 담고 있습니다.
- <a id="d2-term-rkisp1"></a>**RkISP1**: Rockchip의 일부 칩 등에 들어가는 ISP와 이를 움직이는 Kernel Driver의 이름입니다. libcamera에는 이 ISP를 맡는 같은 이름의 Pipeline Handler가 있습니다.
- <a id="d2-term-root-권한"></a>**Root Privileges**: Linux에서 시스템의 모든 설정과 장치를 바꿀 수 있는 최고 관리자 권한입니다.
- <a id="d2-term-route"></a>**Route**: Subdevice 내부에서 Sink Pad의 Stream과 Source Pad의 Stream을 연결하는 설정입니다. 현재 사용하도록 설정된 Route를 Active Route라고 합니다.
- <a id="d2-term-s_fmt"></a>**S_FMT**: V4L2에서 영상 Format의 설정을 요청하는 동작이며, 호환 계층은 Format을 확인한 뒤 Camera의 configure()로 적용합니다.  
  관련 용어 · [V4L2](#d2-term-v4l2) · [Format](#d2-term-형식)
- <a id="d2-term-scalercropmaximum"></a>**ScalerCropMaximum**: Sensor의 유효 Pixel 배열에서 controls::ScalerCrop에 사용할 수 있는 최대 사각형을 나타내는 Camera 속성입니다. Camera 설정이 성공한 뒤에만 유효하며 새 설정을 적용하면 값이 바뀔 수 있습니다.  
  관련 용어 · [Digital Crop](#d2-term-digital-crop) · [Sensor](#d2-term-센서)  
  코드 · `properties::ScalerCropMaximum`
- <a id="d2-term-sdd"></a>**SDD**: Software의 구조, 구성 요소 사이의 관계, 동작 방식과 설계 이유를 정리한 설계 문서입니다.
- <a id="d2-term-보안-실행-환경"></a>**Secure Execution Environment**: 실행 파일을 실행한 사용자보다 높은 권한으로 동작할 때처럼 Linux가 보안을 위해 일부 기능을 제한하는 상태입니다. 이때 libcamera는 일부 Environment Variable을 읽지 않을 수 있습니다. Android처럼 이 상태를 검사하지 않는 환경에서는 평소처럼 읽습니다.
- <a id="d2-term-selection-api"></a>**Selection API**: Sensor의 읽기 가능 영역, 활성 영역, crop 영역 같은 사각형 범위를 조회하거나 지정하는 V4L2 Interface입니다.
- <a id="d2-term-센서"></a>**Sensor**: 빛을 받아 Pixel 값으로 바꾸어 영상 데이터를 내보내는 부품입니다.  
  관련 용어 · [SensorTimestamp](#d2-term-sensortimestamp) · [SensorConfiguration](#d2-term-sensorconfiguration)
- <a id="d2-term-sensorconfiguration"></a>**SensorConfiguration**: Application이 Sensor의 Bit Depth, crop, 축소 방식, 출력 크기를 지정하는 설정 묶음입니다.  
  관련 용어 · [Sensor](#d2-term-센서) · [ScalerCropMaximum](#d2-term-scalercropmaximum)
- <a id="d2-term-sensortimestamp"></a>**SensorTimestamp**: Sensor의 유효 Pixel 배열에서 첫 번째 행이 노출되는 시각을 나타내며 Metadata로 반환되는 값입니다. 시스템 부팅 이후의 시간을 Nanosecond로 표현하며, 취소된 Buffer의 timestamp를 복사한 경우 그 값은 유효하지 않을 수 있습니다.  
  관련 용어 · [Metadata](#d2-term-metadata) · [Sensor](#d2-term-센서)  
  코드 · `Request::metadata`
- <a id="d2-term-공유-포인터"></a>**Shared Pointer**: Shared Pointer는 여러 곳에서 Object의 소유권을 나누어 갖게 하는 C++ 도구입니다. 공유 소유자가 하나라도 남아 있으면 Object가 유지됩니다. 마지막 소유자가 사라지면 삭제 작업이 실행됩니다. Object가 예상보다 오래 유지되는 이유를 조사할 때는 보관된 Shared Pointer를 확인하세요.  
  관련 용어 · [Weak Reference](#d2-term-weak-reference) · [std::unique_ptr](#d2-term-std-unique_ptr)  
  코드 · `std::shared_ptr`
- <a id="d2-term-signal"></a>**Signal**: 이벤트가 발생했음을 연결된 Slot에 알리는 수단입니다.
- <a id="d2-term-sink"></a>**Sink**: 데이터를 받는 쪽입니다. Media Graph에서 Sink Pad는 데이터가 들어오는 연결 지점입니다.
- <a id="d2-term-sink-pad"></a>**Sink Pad**: 영상 데이터가 장치 안으로 들어오는 연결 지점입니다. Link는 앞 장치의 Source Pad와 다음 장치의 Sink Pad를 연결합니다.
- <a id="d2-term-skip"></a>**SKIP**: 시험 결과가 건너뜀(SKIP)으로 표시되면 성공도 실패도 아닙니다. 건너뛴 시험은 어느 동작의 검증 근거로도 사용하지 않습니다.
- <a id="d2-term-skipping"></a>**Skipping**: 인접한 일부 Pixel을 읽지 않고 건너뛰어 영상 크기를 줄이는 방식입니다.
- <a id="d2-term-slot"></a>**Slot**: 연결된 Signal이 발생했을 때 호출되는 Function 또는 동작입니다.
- <a id="d2-term-soc"></a>**SoC**: 프로세서와 ISP, 영상 입력 장치 같은 여러 기능을 칩 하나에 모은 부품입니다. System on Chip의 약자입니다.
- <a id="d2-term-software"></a>**Software**: Hardware에서 실행되어 작업을 수행하는 프로그램입니다.
- <a id="d2-term-source-pad"></a>**Source Pad**: 영상 데이터가 장치 밖으로 나가는 연결 지점입니다. Link를 통해 다음 장치의 Sink Pad로 데이터를 전달할 수 있습니다.
- <a id="d2-term-stats"></a>**stats**: RkISP1의 ISP가 만든 영상 통계를 받는 Device Node입니다. IPA는 이 통계를 보고 다음 설정값을 계산합니다.
- <a id="d2-term-std-move"></a>**std::move**: Object를 이동할 수 있는 대상으로 바꾸는 형변환이며, 그 자체로는 이동을 수행하지 않습니다.
- <a id="d2-term-std-unique_ptr"></a>**std::unique_ptr**: Object 하나를 단독으로 소유하는 C++ 스마트 Pointer입니다.
- <a id="d2-term-stream"></a>**Stream**: Stream은 카메라가 영상을 내보내는 출력 하나를 나타내는 Object입니다. Request는 이 출력에 사용할 Buffer와 Control 값을 담는 별도의 작업 단위입니다. 둘의 역할을 구분해 보세요.  
  관련 용어 · [StreamConfiguration](#d2-term-streamconfiguration) · [Request](#d2-term-request)  
  코드 · `Camera::generateConfiguration`
- <a id="d2-term-streamconfiguration"></a>**StreamConfiguration**: 하나의 영상 Stream에 적용할 설정을 담는 구조입니다. Pixel Format과 크기, Stride, frameSize, bufferCount를 확인해 적용된 설정과 필요한 Buffer 구성을 파악할 수 있습니다.  
  관련 용어 · [Stream](#d2-term-stream) · [CameraConfiguration](#d2-term-cameraconfiguration)  
  코드 · `StreamConfiguration`
- <a id="d2-term-streaming"></a>**Streaming**: 영상 같은 데이터를 연속해서 주고받는 동작입니다.
- <a id="d2-term-streamoff"></a>**STREAMOFF**: STREAMOFF는 영상 Streaming을 멈춰 달라고 요청하는 호출입니다.
- <a id="d2-term-streamon"></a>**STREAMON**: V4L2에서 영상 Stream의 시작을 요청하는 동작이며, 호환 계층은 Camera를 시작한 뒤 대기 중인 Request를 제출합니다.  
  관련 용어 · [QBUF](#d2-term-qbuf) · [Request](#d2-term-request)
- <a id="d2-term-streamrole"></a>**StreamRole**: 미리보기, 녹화, 정지 영상, RAW처럼 원하는 용도를 알려 주는 값입니다.  
  관련 용어 · [StreamConfiguration](#d2-term-streamconfiguration)
- <a id="d2-term-stride"></a>**Stride**: Memory에서 영상 한 줄의 시작부터 다음 줄의 시작까지의 Byte 수입니다.
- <a id="d2-term-struct"></a>**Struct**: 관련된 여러 값을 하나로 묶어 표현하는 자료형입니다.
- <a id="d2-term-subdev"></a>**subdev**: Sensor처럼 영상 장치를 구성하는 부품을 사용자 공간에서 개별로 제어하도록 드러낸 V4L2 장치입니다.
- <a id="d2-term-subdev-stream"></a>**Subdev Stream**: subdev의 Pad 하나를 지나는 데이터 흐름을 구별하는 단위입니다. Pad 번호와 Stream 번호를 묶어 가리킵니다.
- <a id="d2-term-sync_file"></a>**sync_file**: Linux Kernel이 Fence를 fd로 전달하는 방식입니다.
- <a id="d2-term-systemdevices"></a>**SystemDevices**: Camera 동작에 사용되는 시스템 장치의 Major 및 Minor 번호 목록을 담는 속성입니다. V4L2 호환 계층은 이 번호로 Device Node를 Camera에 연결하며 여러 Camera가 같은 장치를 보고할 수 있습니다.  
  관련 용어 · [Device Node](#d2-term-device-node) · [V4L2](#d2-term-v4l2)  
  코드 · `CameraManager`
- <a id="d2-term-스레드"></a>**Thread**: Process 안에서 작업을 순서대로 실행하는 흐름입니다. 한 Process에 여러 개가 있을 수 있습니다.
- <a id="d2-term-tiff"></a>**TIFF**: Tag Image File Format의 약자로, 영상 데이터와 그 속성을 태그 구조로 저장하는 파일 형식이며 DNG의 바탕이 됩니다.
- <a id="d2-term-timeout"></a>**Timeout**: 정해 둔 대기 시간이 지나 만료되는 상황입니다.
- <a id="d2-term-transform"></a>**Transform**: 회전이나 뒤집기처럼 영상의 방향에 적용할 변환입니다.
- <a id="d2-term-tryformat"></a>**TryFormat**: 활성 상태를 바꾸지 않고 subdev가 어떤 Format을 받아들이는지 시험하는 설정 방식입니다.  
  관련 용어 · [ActiveFormat](#d2-term-activeformat)
- <a id="d2-term-tuning-file"></a>**Tuning File**: 특정 Sensor와 Platform의 영상 처리를 조정하는 값을 담은 파일입니다.
- <a id="d2-term-udev"></a>**udev**: Linux에서 장치가 연결되거나 분리되는 것을 감지하고, 장치에 접근할 Node를 관리하는 시스템 구성 요소입니다. libcamera는 이를 이용해 장치를 찾고 변화를 통지받습니다.
- <a id="d2-term-unbind"></a>**unbind**: Kernel Driver와 장치의 연결을 끊는 일입니다. Hotplug 시험은 카메라를 실제로 뽑는 대신 이 동작을 사용합니다.
- <a id="d2-term-uniquefd"></a>**UniqueFD**: fd 하나를 단독으로 소유하고 소멸할 때 닫는 Object입니다.
- <a id="d2-term-usb"></a>**USB**: 컴퓨터와 주변 장치를 연결하여 데이터를 주고받고 전원을 공급할 수 있게 하는 표준 규격입니다.
- <a id="d2-term-userptr"></a>**USERPTR**: USERPTR은 Application이 마련한 Memory를 영상 Buffer로 쓰는 방식이며, 이 호환 계층은 지원하지 않습니다.
- <a id="d2-term-uvc"></a>**UVC**: 웹캠 같은 영상 장치가 범용 직렬 버스 연결을 통해 컴퓨터와 통신하는 방법을 정한 표준입니다.
- <a id="d2-term-v4l2"></a>**V4L2**: Linux에서 프로그램이 카메라 같은 영상 장치를 제어하고 영상 데이터를 주고받을 때 사용하는 Kernel Interface입니다.  
  관련 용어 · [V4L2 Control](#d2-term-v4l2-control) · [Device Node](#d2-term-device-node)
- <a id="d2-term-v4l2-control"></a>**V4L2 Control**: 노출이나 게인처럼 Driver의 설정값을 읽거나 바꾸는 V4L2의 항목입니다.
- <a id="d2-term-v4l2_colorspace_default"></a>**V4L2_COLORSPACE_DEFAULT**: V4L2에서 기본 Color Space를 나타내는 값입니다. Subdevice가 이 값을 반환하면 libcamera는 명시적인 Color Space가 없는 것으로 표현합니다.  
  관련 용어 · [V4L2](#d2-term-v4l2) · [Color Space](#d2-term-color-space)  
  코드 · `V4L2Subdevice::getFormat`
- <a id="d2-term-variable"></a>**Variable**: 프로그램에서 값을 저장하고 이름으로 참조하는 공간입니다.
- <a id="d2-term-vblank"></a>**VBLANK**: 한 Frame에서 보이는 줄 뒤에 더해지는 수직 여백입니다.
- <a id="d2-term-vc4"></a>**VC4**: 라즈베리 파이의 일부 모델에 들어 있는 브로드컴 영상 처리 Hardware 계열을 가리키는 이름이며, 이 장에서는 해당 계열용 카메라 Platform을 구분할 때 씁니다.
- <a id="d2-term-video-node"></a>**Video Node**: 프로그램이 영상 데이터를 주고받을 때 여는 V4L2 Device Node입니다.
- <a id="d2-term-vimc"></a>**vimc**: 실제 카메라 없이 시험하는 데 쓰는 가상 미디어 Driver입니다.
- <a id="d2-term-virtual-function"></a>**Virtual Function**: 기반 Class에서 선언하고 파생 Class에서 동작을 재정의할 수 있는 Function입니다.
- <a id="d2-term-weak-reference"></a>**Weak Reference**: Weak Reference는 대상을 가리키지만 대상의 수명을 늘리지 않는 참조입니다. 다른 곳에 강한 참조가 남아 있지 않으면 대상이 사라질 수 있습니다. Weak Reference가 있다는 이유만으로 대상이 계속 살아 있다고 가정하지 마세요.  
  관련 용어 · [Shared Pointer](#d2-term-공유-포인터)  
  코드 · `std::weak_ptr`
- <a id="d2-term-xdg_config_home"></a>**XDG_CONFIG_HOME**: 사용자별 설정 디렉터리 위치를 지정하는 Environment Variable입니다. libcamera는 이 Variable이 존재하면 해당 값을 사용자 설정 위치로 사용하고, 없으면 HOME을 기준으로 위치를 정합니다.  
  관련 용어 · [Environment Variable](#d2-term-환경-변수) · [libcamera](#d2-term-libcamera)  
  코드 · `GlobalConfiguration::load`
- <a id="d2-term-yuv"></a>**YUV**: 영상의 색을 밝기 성분 하나와 색 차이 성분 두 개로 나누어 나타내는 방식입니다.
- <a id="d2-term-yuyv"></a>**YUYV**: 두 Pixel이 색차 한 쌍을 공유하며 밝기와 색차를 하나의 논리 Plane에 함께 담는 YUV 4:2:2 Pixel Format입니다. Pixel 두 개가 한 묶음이므로 홀수 폭의 마지막 묶음에는 추가 밝기 표본을 채워야 합니다.  
  관련 용어 · [Pixel Format](#d2-term-pixel-format) · [YUV](#d2-term-yuv)

<a id="doc-3"></a>

For Vendors

# 제품 구조와 첫 프레임

검토용 문서

앱은 libcamera를 통해 카메라를 찾고 사용권을 얻은 뒤 스트림을 설정하고 Request를 제출해 영상을 받습니다. 장치 종류에 따라 달라지는 처리는 파이프라인 핸들러가 맡습니다. `CameraSensorHelper`와 튜닝 파일은 센서별 게인 변환과 화질 튜닝을 뒷받침합니다.

따라서 새 보드에서는 모든 것을 새로 만들기보다 기존 핸들러와 센서 지원으로 대상 장치를 처리할 수 있는지 먼저 확인하고, 부족한 부분을 확장하면 됩니다.

`CameraManager`는 카메라 목록을 관리합니다. 목록이 비었다면 커널 드라이버와 장치 접근 권한을 확인하십시오. 빌드에 포함된 핸들러도 시도 대상을 제한하는 목록(`pipelines_match_list`)에서 빠지면 실행되지 않습니다. 이 제한은 목록에 값이 있을 때만 적용됩니다.

첫 실행에서는 cam -l로 목록을 확인하고 cam -c 1로 획득과 기본 설정을 시도한 뒤 cam -c 1 `--capture=1`로 프레임 한 개의 완료 줄을 확인합니다.

첫 완료 줄은 Request 한 개가 취소되지 않고 처리되었다는 것까지만 보여 주므로 영상 내용, 화면 표시, 연속 촬영은 따로 확인해 주십시오.

[카메라 발견부터 촬영 시작까지 · 카메라 등록](#d1-fig-discovery) · [cam -l의 시작과 목록 결과](#d3-fig-empty-list-verdict)

- [새 보드·핸들러·IPA](#doc-4) — 새 보드에서 핸들러가 시도되고 카메라를 등록하는 조건과, 공급사 IPA를 구현하고 탑재할 때 확인할 사항을 안내합니다.
- [센서 연결과 튜닝](#doc-5) — 센서 드라이버가 갖춰야 할 정보와 게인 변환을 구현할 위치를 찾습니다.
- [출력 조합과 스트림](#doc-6) — 제품에 필요한 출력 조합이 검증과 적용을 통과하는지 판단합니다.
- [외부 버퍼와 Fence](#doc-7) — 외부 버퍼를 연결하고 Fence의 책임과 만료 뒤 회수 방법을 정합니다.
- [Request 처리와 복구](#doc-8) — 접수와 완료를 구분하고 중지나 설정 실패 뒤의 재개 조건을 정합니다.
- [Android 알림과 열기](#doc-9) — Android에서 연결 알림과 열기 성공을 나누어 시험하고 실패 대응을 정합니다.
- [V4L2 앱 연결](#doc-10) — 기존 V4L2 앱을 libcamerify로 연결할 때 먼저 확인할 호출 지점, 정상 순서, 해제와 오류 점검을 안내합니다.

[카메라 발견](#doc-11)

## cam·카메라 관리자·핸들러의 역할 관계

libcamera는 Linux와 Android 등에서 카메라를 다루는 오픈 소스 라이브러리이며, 프로그램이 기능을 요청하는 공통 접점인 API를 제공합니다. 실제 하드웨어는 운영체제의 중심인 커널에서 장치별 드라이버를 통해 다룹니다.

libcamera에서는 파이프라인 핸들러가 장치 종류마다 다른 처리를 맡습니다. 아래에서는 이를 핸들러라고 부릅니다. 핸들러가 담당할 장치를 찾아 카메라를 구성해 보는 단계를 match라고 합니다.

`cam`은 libcamera로 카메라를 조회하고 시험하는 명령행 프로그램입니다. `cam`은 먼저 장치를 찾고 카메라 목록을 관리하는 카메라 관리자(`CameraManager`)를 시작합니다. 이후 `cam`은 조회 시점의 목록을 관리자에게서 받아 출력합니다.

목록에 카메라가 보이면 그 카메라를 골라 획득합니다. 획득은 카메라를 사용하겠다고 사용권을 얻는 단계입니다. 그다음에 영상을 받을 방식을 설정하고 프레임을 받습니다. 프레임은 영상 한 장입니다.

### 카메라 조회의 역할 분담

```mermaid
flowchart TB
  v1["cam"]
  v2["카메라 관리자"]
  v3["핸들러"]
  v1 -->|"시작하고 목록 조회"| v2
  v2 -->|"장치별 처리 분담"| v3
```

## <a id="d3-first-success-boundaries"></a>목록·획득·프레임의 성공 기준

여기에서는 첫 성공에 도달했는지 판단합니다. 첫 성공은 **목록에 카메라가 1개 이상 보이고, 획득에 성공하고, 프레임 1개가 완료되는 것**입니다. 앞 단계의 성공이 다음 단계의 성공을 보장하지 않으므로 세 단계는 따로 기록해야 합니다.

카메라를 획득한 뒤에는 선택한 카메라에서 영상을 받도록 세션을 구성합니다. 이때 카메라가 영상을 내보내는 출력인 스트림의 기본 설정을 만듭니다.

아래 표의 열은 차례로 단계, 실행할 명령, 성공의 신호입니다. 명령의 `-c 1`은 1번 카메라를 고른다는 뜻이고, `--capture=1`은 프레임 1개를 캡처한다는 뜻입니다.

| 단계 | 확인 방법 | 성공의 신호 |
| --- | --- | --- |
| 1. 목록 | `cam -l` | 번호가 붙은 카메라 항목 |
| 2. 획득 | `cam -c 1` | 획득 성공 |
| 3. 프레임 | `cam -c 1 --capture=1` | 프레임 1개의 완료 줄 |

목록이 비어 있으면 캡처 단계로 넘어가지 않습니다.

### 획득 성공과 설정 실패의 구별 문구

`cam -c 1`은 카메라를 고른 뒤 획득과 기본 설정까지 시도합니다. 프로그램에서 API를 직접 쓰면 획득 함수 `acquire()`가 0을 반환하는 것이 성공입니다. `cam`에는 획득 성공만 알리는 메시지가 없으므로 다음 문구로 구분합니다.

- `Using camera … as cam0`는 획득과 세션 구성이 모두 성공했다는 뜻입니다. `cam0`는 `cam`이 첫 번째로 고른 카메라에 붙이는 이름입니다.
- `Failed to get default stream configuration`은 획득에는 성공했고 세션 구성에서 실패했다는 뜻입니다. 이때 2단계는 "획득 성공, 설정 실패"로 나누어 기록합니다.

`Using camera …`는 설정 내용을 담는 대상이 준비되었을 때 출력됩니다. 이 출력은 설정을 카메라에 적용했거나 프레임을 받았다는 뜻은 아닙니다.

아래 그림의 `CameraSession`은 `cam`이 카메라 하나를 고르고, 획득하고, 설정하기 위해 만드는 객체입니다. ID는 여러 카메라 가운데 하나를 구별하는 이름이나 번호입니다.

### cam -c 1의 선택·획득·구성

조건에 따라 선택되는 분기이며 동시 실행이 아닙니다.

```mermaid
flowchart TB
  v1["CameraSession · 번호 또는 ID로 카메라 탐색"]
  v2["CameraSession · 선택 실패 메시지 출력"]
  v3["CameraSession · acquire#40;#41; 호출"]
  v4["CameraSession · 획득 실패 메시지 출력"]
  v5["CameraSession · 구성 실패 메시지 출력"]
  v6["CamApp · Using camera 안내 출력"]
  v1 -->|"객체 없음"| v2
  v1 -->|"객체 있음"| v3
  v3 -->|"획득 실패"| v4
  v3 -->|"획득 성공, 구성 실패"| v5
  v3 -->|"획득 성공, 구성 성공"| v6
```

### 캡처 프레임의 완료 줄

캡처에서는 Request라는 작업 단위를 카메라에 넣습니다. Request에는 영상을 담을 메모리인 버퍼와 설정 값을 넣습니다.

3단계에서는 `cam -c 1 --capture=1`을 실행하고 완료 줄이 나오는지 확인합니다. 완료 줄은 다음 형태입니다.

```
<seconds>.<6-digit microseconds> (<fps> fps) cam0-stream0 seq: <6-digit number> bytesused: <byte count>
```

`bytesused:` 뒤에는 바이트 수가 나옵니다. 영상 한 장의 데이터를 나누어 담는 메모리 영역 하나를 플레인이라고 합니다. 플레인이 여러 개이면 바이트 수를 `/`로 구분합니다.

`cam0: Capture 1 frames`는 캡처를 시작했다는 안내이므로 완료 줄로 세지 않습니다. 취소된 Request(`RequestCancelled`)도 프레임 완료로 세지 않습니다.

세션 구성에 성공해도 캡처를 시작하지 못할 수 있습니다. 캡처를 시작한 뒤에도 완료 줄이 나오지 않을 수 있습니다. 두 경우는 관찰 결과에 따라 기록합니다. 시작 안내 뒤 완료 줄이 없다면 대기 시간을 기록하고, 앱 로그에서 요청이 접수됐는지부터 확인하십시오. 접수됐다면 같은 요청의 완료 통지가 왔는지, 취소됐는지를 구분합니다.

### 완료 줄과 실패 메시지의 증명 한계

첫 완료 줄은 취소되지 않은 Request 1개가 완료되어 `cam`이 이를 처리했다는 사실까지만 보여 줍니다. 이 줄만으로 영상 내용이 정상인지 알 수 없습니다. 파일 저장, 화면 표시 또는 연속 촬영이 성공했는지도 알 수 없습니다. 이 출력을 처리하는 과정에서는 버퍼의 오류 상태도 검사하지 않습니다.

`Failed to create camera session`만으로는 선택, 획득, 설정 중 어느 단계가 실패했는지 알 수 없습니다. 따라서 전체 출력에서 앞뒤의 원인 메시지를 함께 확인해야 합니다.

실행할 때는 원인 메시지가 먼저 나옵니다. 다만 `cam`은 메시지를 `cerr`와 `cout`이라는 두 출력 통로로 내보냅니다. 두 통로를 합쳐 수집하면 순서가 바뀌어 보일 수 있습니다.

## 장치별 핸들러 기재 범위

여기에서는 **대상 장치를 맡을 핸들러가 있는지**를 판단합니다. libcamera는 장치마다 다른 처리를 핸들러에 맡기므로 도입을 검토할 때에는 이것부터 확인합니다.

전용 핸들러는 특정 하드웨어 플랫폼을 위해 따로 만든 핸들러입니다. 플랫폼은 카메라를 사용할 칩과 보드, 그 위에서 동작하는 드라이버를 묶어 가리키는 말입니다. 범용 핸들러는 같은 방식으로 다룰 수 있는 여러 장치를 맡습니다.

아래 표에서 대상 장치의 이름을 찾습니다. 첫째 열은 분류이고, 둘째 열은 공식 문서에 기재된 대상이며, 셋째 열은 판단입니다.

둘째 열의 영문 이름은 회사, 칩, 보드, 영상 처리 하드웨어 등을 가리킵니다. 예를 들어 IPU3와 IPU6는 Intel의 일부 플랫폼에서 카메라 영상 신호를 처리하는 하드웨어입니다. USB 비디오 클래스는 웹캠 같은 영상 장치가 USB 연결로 컴퓨터와 통신하는 방법을 정한 표준입니다. 괄호 안의 `uvcvideo`와 `simple`은 해당 대상을 맡는 처리의 이름입니다.

| 분류 | 공식 문서에 기재된 대상 | 판단 |
| --- | --- | --- |
| 전용 핸들러 | Arm Mali-C55, Intel IPU3, NXP i.MX8MP, Raspberry Pi 3·4·Zero, Rockchip RK3399 | 실제 장치에서 확인합니다. |
| 범용 핸들러 | USB 비디오 클래스 카메라(`uvcvideo`), i.MX7·IPU6·Allwinner Sun6i(`simple`) | 실제 장치에서 확인합니다. |
| 미기재 | 위에 없는 대상 | **추가 확인**이 필요합니다. |

도입 후보 장치의 이름이 표에 보이지 않더라도 곧바로 제외하지 않습니다. 이런 장치는 추가 확인이 필요한 대상으로 분류합니다.

장치를 지원하는지 확정하려면 다음 조건을 함께 확인해야 합니다. 빌드는 소스 코드를 실행 파일과 라이브러리로 만드는 과정이나 그 결과물입니다.

1. 대상 장치와 커널 드라이버가 시스템에 있는지 확인합니다.
2. 사용하는 빌드에 해당 핸들러가 포함되어 있는지 확인합니다.
3. 시도할 핸들러를 제한하는 설정(`pipelines_match_list`)이 있는지 확인합니다. 이 설정에 값이 있으면 목록 밖의 핸들러는 시도하지 않습니다.
4. 실행 계정이 장치에 접근할 수 있는지 확인합니다.

문서에 기재되어 있다는 사실은 특정 장치의 동작을 보장하지 않습니다. `vimc`는 실제 카메라 없이 시험하는 데 쓰는 가상 드라이버이므로 제품 지원 대상과 구분합니다. `vimc`에서 성공해도 실제 하드웨어 지원이 증명되지는 않습니다. libcamerify를 통한 성공은 해당 호환 경로의 결과이므로 제품의 네이티브 직접 획득과 첫 프레임은 별도로 확인하십시오.

## 빈 목록과 미지원 판정의 구분

`cam -l`의 목록이 비었다는 이유만으로 장치를 **미지원으로 판정할 수 없습니다**.

확인할 때에는 카메라 목록을 요청하는 `cam -l`을 실행합니다. 정상이라면 `Available cameras:`라는 머리말 아래에 번호가 붙은 카메라 항목이 나옵니다. 목록이 비어 있으면 다음처럼 머리말 아래에 항목이 없습니다.

```
Available cameras:
```

위 예시는 로그 줄을 제외한 목록 부분입니다.

이 예시에서 종료 코드 0은 카메라 관리자가 시작됐다는 뜻입니다. 조회할 때 등록된 카메라는 없었습니다.

아래 그림의 `CamApp`은 `cam` 프로그램의 실행을 맡는 부분입니다. 호출 스레드는 시작과 조회를 요청하는 실행 흐름입니다. `start()`는 카메라 관리자를 시작하는 함수입니다.

### <a id="d3-fig-empty-list-verdict"></a>cam -l의 시작과 목록 결과

조건에 따라 선택되는 분기이며 동시 실행이 아닙니다. 시작에 성공해도 목록은 비어 있을 수 있고, 이 그림은 비어 있는 원인을 나타내지 않습니다.

```mermaid
flowchart TB
  v1["CamApp#40;호출 스레드#41; · start#40;#41; 호출"]
  v2["CamApp#40;호출 스레드#41; · 시작 오류 출력과 실패 종료"]
  v3["CamApp#40;호출 스레드#41; · 머리말 출력과 목록 조회"]
  v4["CamApp#40;호출 스레드#41; · 항목 없는 빈 목록"]
  v5["CamApp#40;호출 스레드#41; · 항목별 번호와 이름 출력"]
  v1 -->|"시작 실패"| v2
  v1 -->|"시작 성공, -l 지정"| v3
  v3 -->|"항목 없음"| v4
  v3 -->|"항목 있음"| v5
```

먼저 장치 연결을 확인하고, 대상 핸들러가 빌드에 포함됐는지와 실제로 시도됐는지를 대조하십시오. · [종료 코드와 카메라 ID 대조](#d4-same-exit-code)

## 관찰 출력별 후속 조치

여기에서는 관찰한 출력에 따라 다음에 할 일을 정합니다.

먼저 상세 로그를 남기면서 목록을 다시 확인합니다. 아래 명령의 `LIBCAMERA_LOG_LEVELS`는 libcamera의 로그 수준을 정하는 값입니다. `DEBUG`는 원인을 찾을 수 있도록 내부 동작까지 자세히 기록하는 수준입니다.

```
LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l
```

아래 표의 왼쪽 열에서 관찰한 내용을 찾고 오른쪽 열의 행동을 따릅니다. `cam`을 중단할 때는 Ctrl-C를 누릅니다.

| 관찰한 내용 | 다음 행동 |
| --- | --- |
| `Failed to start camera manager`가 출력됩니다. | 시작 단계의 오류 문구를 보존하고 장치 탐색 환경을 확인합니다. |
| 목록이 비어 있습니다. | 캡처 단계로 넘어가지 않습니다. 장치와 드라이버, 핸들러 포함 여부와 설정, 접근 권한, 매칭 로그를 차례로 확인합니다. |
| `Camera 1 not found`가 출력됩니다. | 획득 문제로 보지 말고 목록부터 해결합니다. |
| `Failed to acquire camera …`가 출력됩니다. | 전체 출력에서 앞뒤의 원인 메시지를 함께 전달합니다. 다른 프로세스가 점유했다고 단정하지 않습니다. |
| `Failed to get default stream configuration`이 출력됩니다. | 획득 호출은 성공했고 기본 설정 생성에서 실패했습니다. 2단계는 "획득 성공, 설정 실패"로 나누어 기록합니다. |
| `Failed to update configuration`이나 `Camera configuration invalid`처럼 다른 설정 오류가 출력됩니다. | 획득 이후의 세션 구성 실패로 기록하고, 사용한 옵션과 오류 문구를 보존합니다. |
| `Using camera … as cam0`가 출력됩니다. | 획득과 세션 구성에 성공한 것입니다. 프레임 완료를 별도로 확인합니다. 목록에 카메라가 있으면 `cam -c 1 --capture=1`을 실행합니다. |
| `Failed to configure camera`가 출력됩니다. | "획득과 세션 구성 성공, 캡처 설정 적용 실패"로 기록하고, 사용한 명령과 전체 출력을 보존합니다. |
| `Failed to start camera session`이 출력됩니다. 전체 출력의 앞뒤에서 `Can't allocate buffers`, `Can't create request`, `Can't set buffer for request`, `Failed to start capture`, `Can't queue request` 같은 원인 메시지를 확인합니다. | "획득과 세션 구성 성공, 3단계 실패"로 기록하고, 원인 메시지를 포함한 전체 출력을 보존합니다. |
| `cam0: Capture 1 frames`가 출력된 뒤 완료 줄 없이 끝나지 않거나, Ctrl-C를 눌러 `Exiting`이 출력됩니다. | "프레임 미완료"로 기록하고, 시험자가 정한 대기 시간을 함께 기록합니다. Ctrl-C로 끝낸 경우의 종료 코드 0은 성공으로 보지 않습니다. |
| `seq:`와 `bytesused:`가 담긴 완료 줄이 출력됩니다. | 프레임 1개가 완료된 것으로 기록합니다. 취소된 Request는 프레임 완료로 세지 않습니다. |

지원을 문의할 때에는 다음 자료를 함께 전달합니다.

- 실행한 명령
- 전체 출력
- 종료 코드
- 장치 모델
- 빌드에 포함한 핸들러

위의 확인 순서는 원인을 좁히기 위한 제안이며, 원인 판정표가 아닙니다.

## <a id="d3-vendor-save-test"></a>통합 언어·버전과 저장 시험

통합 언어를 고를 때는 사용할 libcamera 버전도 함께 고정합니다. 확인한 소스의 선언 버전은 0.8.0이며, 릴리스 사이의 ABI와 API 호환은 보장되지 않습니다.

저장 시험은 매번 이름이 겹치지 않는 새 폴더에서 합니다. 아래 명령은 폴더를 만들지 못하면 촬영을 실행하지 않습니다. 카메라 번호와 폴더 이름은 대상 환경에 맞게 정합니다.

mkdir cam-save-test-01 && cam -c 1 `--capture=1` `--file=cam-save-test-01/frame-`#.bin

완료 줄과 종료 코드만으로 합격을 판정하지 않습니다. 오류 출력에 열기, 쓰기, 크기 관련 메시지가 없는지 보고, 스트림마다 파일이 생겼는지와 크기가 해당 bytesused의 플레인 합계와 맞는지 확인합니다. 마지막으로 설정한 해상도와 픽셀 포맷으로 파일을 해석해 내용을 확인합니다. 하나라도 어긋나면 저장 실패로 기록하고 원인을 조사합니다.

| 통합 방식 | 확인한 사항 | 정할 일 |
| --- | --- | --- |
| C++ | libcamera는 C++20으로 빌드 | 버전 고정과 갱신 시 재빌드 및 재검증 |
| Python | 바인딩은 작업 중이며 API 변경 가능, 완료 Request는 eventfd와 get_ready_requests로 수신 | 버전 고정과 완료 처리 및 저장 확인 |

[cam 호출과 파일 저장](#doc-22)

## <a id="d3-vendor-latency-test"></a>설정 고정과 지연 수용 시험

첫 프레임 시험에서 고객사가 측정 시작과 끝, 반복 횟수와 제품 수용 기준을 시험 전에 정하십시오. 예를 들어 앱의 촬영 시작 요청부터 첫 정상 프레임을 앱이 관찰할 때까지를 정의할 수 있습니다. 앱에서 양쪽 시각을 같은 시계로 기록하고 취소나 오류 프레임은 첫 정상 프레임으로 세지 않습니다.

대상 제품의 설정과 실제 처리 경로를 확인한 뒤 같은 조건으로 반복합니다. 공개 libcamera의 결과만으로 사내 HAL 검증을 대신하거나 libcamera가 제품 수용 수치를 정한다고 해석하지 마십시오. 설정 선택과 측정 경계의 상세 내용은 개발자 문서 설정 우선순위와 재현 가능한 지연 측정을 참조하십시오.

| 시험 항목 | 기록과 판정 |
| --- | --- |
| 조건 고정 | 제품과 빌드, 카메라, 해상도, 포맷, 프레임 속도, 입력 장면, 노출, 버퍼 수, 전원과 온도 조건을 기록합니다. |
| 설정 확인 | 선택된 설정 파일, 관련 환경 변수와 적용을 확인한 근거를 기록합니다. |
| 실제 경로 | 요청한 처리 방식과 실제 CPU 또는 EGL 경로를 각각 확인합니다. 확인하지 못하면 미확인으로 기록합니다. |
| 측정 구간 | 앱의 시작점과 첫 정상 프레임 관찰점을 정의하고 시계와 측정 방법을 기록합니다. |
| 실패 분리 | 설정 오류, 취소, 프레임 오류와 처리 실패의 횟수와 원인을 성공 측정값과 따로 기록합니다. |
| 반복과 판정 | 사전에 정한 횟수로 측정하고 개별 값과 요약값을 보관한 뒤 고객사가 정한 제품 수용 기준과 비교합니다. |

[설정과 지연 측정](#doc-14)

## <a id="d3-vendor-build-impact"></a>제품 버전·빌드 선택과 변경 영향

첫 프레임을 확인할 제품의 libcamera 버전, 전체 커밋, 제품 패치와 Meson 옵션을 먼저 고정하세요. 설정 요약에서 실제 포함된 핸들러와 IPA를 기록하고 제품 이미지에 들어간 결과와 대조합니다. 고객사는 제품별 합격 기준을 사전에 정하고 실제 시험 결과를 기준과 비교하세요. 필수 확인 항목이 실패하거나 확인되지 않으면 채택을 보류하고 원인을 해결한 뒤 다시 시험합니다. 이는 고객사의 제품 채택 판단이며 libcamera 정책이 아닙니다.

제품 변경의 공개 프로젝트 반영 여부는 공개 프로젝트의 대상 브랜치와 커밋에서 해당 커밋의 조상 관계를 확인하고, 체리픽 등 커밋이 다른 경우 패치 내용의 동등성을 대조하세요. 공개 변경의 제품 적용 여부는 제품 기준 커밋의 조상 관계와 제품 패치를 별도로 확인하세요. 양쪽 모두 이후 변경이나 되돌리기까지 살펴보고, 증거가 불충분하면 확인되지 않은 것으로 기록합니다.

| 변경 | 제품에서 할 일 |
| --- | --- |
| API 변경 | 영향받는 앱의 소스를 수정하고 다시 빌드한 뒤 첫 프레임과 변경 동작을 실행 시험합니다. |
| ABI 변경 | 영향받는 바이너리를 새 라이브러리에 맞춰 다시 빌드하고 연결 및 실행 시험을 합니다. |
| API·ABI가 유지된 동작 변경 | 재빌드 필요성을 제품 구성에 따라 판단하고 첫 프레임과 변경 동작을 실행 시험합니다. |

[빌드와 기여·코드 색인](#doc-15)

<a id="doc-4"></a>

For Vendors

# 새 보드의 핸들러와 IPA

검토용 문서

파이프라인 핸들러는 장치별 제어를 맡습니다. 영상 알고리즘 모듈인 `IPA`는 화질 관련 계산을 맡습니다. 예를 들어 RkISP1의 IPA는 영상 통계를 이용해 노출을 계산합니다. 새 보드의 장치를 기존 핸들러가 맡을 수 있다면 그 핸들러를 시도합니다. 맡을 핸들러가 없다면 `PipelineHandler`를 상속해 구현하고 등록합니다.

빌드에 넣은 핸들러가 시도됐는지 보려면 먼저 현재 환경에서 `LIBCAMERA_LOG_LEVELS=Camera:DEBUG cam -l`을 실행합니다. 로그와 카메라 목록을 함께 보관하고, 설정을 바꾸기 전에 `printenv LIBCAMERA_PIPELINES_MATCH_LIST`로 선호 목록도 기록합니다.

`Found listed`는 선호 목록에서, `Found registered`는 전체 등록 목록에서 시도할 핸들러를 찾았다는 뜻입니다. 어느 쪽도 카메라 등록을 보장하지 않습니다. 이름이 빠졌다면 빌드와 선호 목록을, 이름이 보인다면 장치 매칭과 카메라 등록 결과를 확인합니다. 등록 이름이 겹치면 먼저 선택된 팩토리가 어느 구현을 만드는지도 확인합니다.

기존 핸들러가 대상 장치를 맡을 수 있다면 `LIBCAMERA_PIPELINES_MATCH_LIST`나 설정 파일의 `pipelines_match_list`로 시도할 이름과 순서를 정합니다. 목록이 있으면 목록 밖의 핸들러는 시도하지 않습니다.

장치를 맡을 핸들러가 없다면 libcamera의 `PipelineHandler`를 상속한 클래스에서 `match()`를 구현하고 `REGISTER_PIPELINE_HANDLER`로 등록합니다.

`match()`는 필요한 미디어 장치를 찾아 점유하고 카메라 구성에 성공하면 `true`를, 더 맡을 대상이 없거나 구성하지 못하면 `false`를 반환해야 합니다. `true`이면 새 핸들러 객체로 다시 시도합니다.

대상 핸들러가 `matched`를 기록했더라도 `cam -l`의 목록에 기대한 카메라 ID가 있는지 확인합니다. 핸들러가 장치를 찾은 것과 관리자가 그 카메라를 등록한 것은 별개의 결과입니다. 여러 핸들러가 매칭됐다면 `Adding camera`로 시작하는 메시지 한 줄에서 카메라 ID와 `for pipeline handler` 뒤의 이름을 함께 확인합니다.

[카메라 발견부터 촬영 시작까지 · 핸들러 매칭](#d1-fig-discovery) · [목록 유무와 반환값에 따른 팩토리 반복](#d4-fig-preferred-list)

[핸들러 선택](#doc-12) · [미디어 링크와 포맷](#doc-18)

## 공급사 핸들러의 등록과 반환 조건

여기에서는 공급사 핸들러가 시도 대상이 될 수 있는지와 `match()`가 올바르게 반환하는지를 판단합니다.

공급사 핸들러가 매칭 대상이 되려면 `PipelineHandler`를 상속해 구현하고 `REGISTER_PIPELINE_HANDLER`로 이름과 함께 등록해야 합니다. 등록하면 해당 핸들러를 만드는 팩토리가 목록에 들어갑니다.

### 빌드 포함·등록 이름·카메라 ID 점검

아래 표는 위에서부터 차례로 확인합니다. 가운데 열은 확인할 것이고, 마지막 열은 해당 항목에 문제가 있을 때 보이는 모습이나 관련 동작입니다.

| 확인 순서 | 확인할 것 | 관련 모습과 동작 |
| --- | --- | --- |
| 1 | 핸들러가 빌드에 포함되었는지 확인합니다. | 목록 없이 실행해도 `Found registered` 로그에 이름이 없습니다. |
| 2 | 등록 이름이 다른 핸들러와 겹치지 않는지 확인합니다. | 이름 검색은 처음 일치한 팩토리만 고릅니다. |
| 3 | 선호 목록을 쓴다면 같은 이름을 넣었는지 확인합니다. | 시도 로그 없이 지나갑니다. |
| 4 | `matched` 로그와 카메라 ID를 확인합니다. | 시도는 했지만 조건에 맞는 장치가 없거나 초기화에 실패한 것일 수 있습니다. |

이름이 겹치는지는 코드가 검사하지 않으므로 공급사가 관리해야 합니다.

### match()의 true·false 반환 계약

공급사의 `match()`는 반환값에 맞는 일을 해야 합니다. 관리자는 `false`가 반환될 때까지 새 핸들러를 만들어 호출을 반복하기 때문입니다.

성공해서 `true`를 반환하려면 핸들러가 필요한 장치를 점유하고, 카메라를 만들어 등록해야 합니다. 그러면 같은 팩토리의 새 핸들러가 다시 시도합니다.

핸들러는 카메라를 만들지 못했으면 `false`를 반환해야 합니다. 그러면 반복이 끝나고 핸들러가 소멸하면서 점유한 장치를 반환합니다.

### 반복 지속을 일으킬 수 있는 true 반환

- 장치를 점유하지 않고 `true`를 반환하면, 다음 핸들러도 같은 조건에서 다시 `true`를 반환할 수 있습니다.
- 카메라를 만들지 않고 `true`를 반환하면, 핸들러가 소멸하면서 장치를 반환하므로 다음 핸들러가 같은 장치를 다시 점유할 수 있습니다.
- 등록한 카메라가 중복 ID로 모두 거절되어도 같은 현상이 생길 수 있습니다.

### RkISP1 핸들러의 실패·성공 반환 조건

`PipelineHandlerRkISP1::match`는 먼저 조건에 맞는 장치를 점유하고 하드웨어 리비전을 확인한 뒤 장치 노드와 출력 경로를 초기화합니다. 이 단계 중 하나라도 실패하면 `false`를 반환합니다. 초기화가 끝나면 연결된 센서마다 카메라를 만들려고 시도하고, 하나 이상 만들면 `true`를 반환합니다.

## <a id="d4-vendor-ipa"></a>공급사 IPA의 구현과 탑재

IPA는 영상 통계로 노출과 색 등을 계산합니다. 대상 핸들러와 이름·버전이 맞고 하드웨어·센서·화질 요구를 충족하면 기존 모듈을 사용합니다. 센서만 바뀌었다면 센서 헬퍼와 튜닝 파일로 지원 가능한지 먼저 확인하십시오. 호환되는 IPA가 없거나 필요한 계산이 빠졌을 때 해당 핸들러의 인터페이스에 맞춰 구현하거나 수정합니다.

기존 모듈을 평가할 때는 대상 센서의 게인 변환과 튜닝 파일을 확인하고, 같은 장면에서 노출과 색이 제품 기준에 맞는지 측정하십시오. 격리 실행이면 실행 가능한 워커와 사용자·네트워크 네임스페이스를 만들 수 있는 환경도 필요합니다. 초기화와 등록 후에는 요청마다 결과 신호와 완료 통지가 돌아오는지 확인합니다. 완료만으로 영상과 통계가 같은 프레임인지, 메타데이터가 정확한지는 알 수 없습니다. · [게인 변환과 튜닝 파일 확인](#d5-vendor-helper-tuning)

### 공급사 IPA가 갖출 식별 정보와 진입점

공급사는 IPA 공유 객체에서 `ipaModuleInfo`와 `ipaCreate`를 C 언어의 심벌 연결 규약에 따라 내보내야 합니다. `ipaModuleInfo`에는 모듈 API 버전, 핸들러 버전, 이름을 담습니다. RkISP1 예시의 API 버전은 IPA_MODULE_API_VERSION, 즉 1이고 핸들러 버전은 1이며 이름은 `rkisp1`입니다.

`ipaCreate`는 `ipa::rkisp1::IPARkISP1Interface`를 구현한 객체를 만들어 반환해야 합니다. 이 인터페이스는 `rkisp1.mojom`에서 생성되며, 참고할 구현 클래스는 IPARkISP1입니다.

준비와 실행은 init, configure, start, stop에, 버퍼 연결과 해제는 mapBuffers와 unmapBuffers에, 프레임 처리는 `queueRequest`, computeParams, processStats에 구현하십시오. 처리 결과는 paramsComputed, setSensorControls, metadataReady 신호로 핸들러에 전달합니다.

| 연결 지점 | 기존·신규 인터페이스별 작업 |
| --- | --- |
| 인터페이스와 생성 대상 | 기존 것은 해당 mojom의 인터페이스를 구현합니다. 새것은 mojom에 정의합니다. 새 핸들러라면 둘 중 어느 쪽이든 IPA 헤더용 meson.build의 pipeline_ipa_mojom_mapping에 핸들러 이름과 mojom 파일을 등록합니다. |
| IPA 빌드 선택 | IPA 소스 최상위 meson.build의 supported_ipas에 핸들러와 IPA 이름을 연결합니다. 새 IPA 이름은 meson_options.txt의 ipas 선택지에도 추가하고 빌드에서 선택되게 합니다. |
| 모듈 설치와 서명 대상 | 새 모듈의 meson.build에서 shared_module을 ipa_install_dir에 설치하고 ipa_names에 모듈 이름을 추가합니다. ipa_sign_module이 참이면 서명용 custom_target도 둡니다. ipa_names는 설치 후 재서명 목록에 쓰입니다. |
| 핸들러의 IPA 요청 | createIPA의 템플릿 인자에 프록시 클래스를 지정하고 최소 버전, 최대 버전 순으로 넘깁니다. 모듈 이름은 프록시 클래스의 `name()` 값과 같아야 합니다. IPA 이름을 첫 번째 인자로 받는 오버로드는 지원 중단 예정이므로 새 핸들러에서는 절대 사용하면 안 됩니다. 예시인 `RkISP1CameraData::loadIPA`는 템플릿 인자로 `ipa::rkisp1::IPAProxyRkISP1`을 지정하고, 최소 버전 1과 최대 버전 1을 넘깁니다. |
| 신호 연결 순서 | 프록시가 없는지 먼저 확인한 뒤 이벤트 인터페이스의 신호를 연결하고 init을 호출합니다. RkISP1은 setSensorControls, paramsComputed, metadataReady를 연결합니다. |

### 모듈 설치와 선택 위치

RkISP1의 Meson 빌드는 `ipa_rkisp1.so`를 `libdir/libcamera/ipa` 경로에 설치합니다. 여기서 libdir은 설치 라이브러리 디렉터리입니다. 선택 기준은 파일 이름이 아니라 `ipaModuleInfo`의 이름과 버전입니다.

`ipa.module_paths`를 설정한 제품이라면 그 경로가 설치 위치보다 먼저입니다. 같은 이름과 버전의 예전 모듈이 남아 있으면 새 설치본 대신 선택되므로 대상 장치의 경로를 확인하십시오.

### 서명 및 워커 준비

서명 검증에 성공하면 IPA는 같은 프로세스의 별도 스레드 방식으로 실행됩니다. 서명이 없거나 검증에 실패하면 별도 프로세스로 격리합니다. `ipa.force_isolation`이 참이어도 격리하며, 서명 검증을 지원하지 않는 빌드는 이 설정과 관계없이 항상 격리합니다.

libcamera 라이브러리에는 해당 빌드의 개인키에 대응하는 공개키가 들어가므로, 같은 개인키로 서명해야 검증을 통과합니다. 서명 파일은 `ipa_rkisp1.so.sign`처럼 설치된 모듈 옆에 두십시오. 설치 후 자동 재서명은 그 libcamera 빌드에서 함께 빌드한 모듈에만 적용됩니다. 트리 밖에서 따로 빌드한 모듈은 자동 서명되지 않으며, 일치하는 서명이 없으면 격리됩니다.

격리를 사용한다면 실행 권한이 있는 `rkisp1_ipa_proxy` 워커도 배포해야 합니다. 설치 실행에서는 `ipa.proxy_paths`를 먼저 찾고 다음으로 IPA_PROXY_DIR를 찾습니다. 코드는 라이선스를 검사하지 않으므로 라이선스 조건은 별도 절차로 확인하십시오.

ipa_sign_module이 참인 Meson 빌드에서 함께 빌드한 모듈이 대상입니다.

### 설치본의 서명 확인 시점

```mermaid
flowchart TB
  v1["설치 · RPATH 정리 · 설치 중 바이너리가 바뀌어 빌드 때의 서명이 무효가 됩니다."]
  v2["설치 후 · 설치본 재서명 · 설치된 모듈을 대상으로 .sign 파일을 다시 만듭니다."]
  v1 --> v2
  v3["패키징 · 산출물 대조 · 이후 바이너리를 바꿨다면 서명이 여전히 맞는지 확인합니다."]
  v2 --> v3
  v4["실행 · 서명 검증 · 검증 결과가 실행 방식을 정합니다."]
  v3 --> v4
```

### 대상 장치에서 확인할 선택 결과와 실패 징후

대상 장치에서 선택된 모듈과 실행 방식을 기록한 다음 IPA 초기화 성공과 대상 카메라 ID 등록을 각각 확인합니다.

| 판정할 상황 | 합격 근거와 다음 확인 |
| --- | --- |
| 진입점 누락 | 모듈 목록에 올라도 ipaCreate는 확인되지 않은 상태입니다. C 연결 규약으로 내보냈는지 보고, 실행 방식에 맞게 ipaCreate 로드 오류나 워커의 표준 오류를 확인합니다. |
| 일치하는 모듈 없음 | createIPA는 별도 로그 없이 `nullptr`를 반환하고 RkISP1은 `-ENOENT`로 처리합니다. ipaModuleInfo의 이름과 버전, 모듈 탐색 경로를 대조합니다. |
| 서명 파일 발견과 검증 성공 | is signed는 서명 파일을 열었다는 뜻일 뿐입니다. 스레드 실행을 기대한다면 DEBUG 로그의 signature is valid를 확인합니다. not valid이면 설치본 서명을 다시 확인합니다. |
| 격리 워커의 실행 조건 | 실행 권한이 있는 워커를 배포하고 대상 환경이 새 사용자·네트워크 네임스페이스를 허용하는지 확인합니다. LIBCAMERA_LOG_FILE이 syslog가 아니면 워커에서 해제되므로 표준 오류를 수집합니다. |
| 초기화와 카메라 등록 | 프록시 생성이나 워커의 successfully initialized 로그만으로 합격시키지 않습니다. IPA의 init 성공을 확인하고, 기대한 카메라 ID가 등록됐는지도 따로 확인합니다. |

[서명 확인 결과에 따른 스레드·격리 프록시 결정](#d27-proxy-decision) · [로드와 격리 로그의 해석](#d27-ipa-diagnostics)

## <a id="d4-vendor-ipa-results"></a>공급사 IPA의 결과 반환 의무와 완료 확인

공급사 IPA가 계산을 마치고도 결과 신호를 내지 않으면 Request가 완료되지 않을 수 있습니다. 참조 구현인 IPARkISP1처럼 정상 경로마다 요청받은 프레임 번호로 결과를 반환하는지 확인해야 합니다.

아래 시험은 인수할 때 수행할 항목이며, 이미 통과했다는 기록이 아닙니다. 신호 반환과 Request 완료를 확인해도 메타데이터 값의 정확성, 같은 프레임의 영상과 통계라는 사실, 모든 시점의 중지 안전성까지 증명되지는 않습니다.

| 상황 | 반환 신호와 프레임 | 시험과 판정 한계 |
| --- | --- | --- |
| 비RAW의 computeParams | 같은 프레임의 paramsComputed와 bytesused | 버퍼 등록으로 이어지는지 확인하며 매개변수 값의 정확성은 별도 판정 |
| 비RAW의 processStats | 같은 프레임의 metadataReady와 메타데이터 | Request 완료까지 확인하며 메타데이터 유효성은 별도 판정 |
| RAW의 processStats | 같은 프레임의 metadataReady와 메타데이터 | 통계 버퍼 없이 bufferId 0을 처리하는지 확인 |
| 통계 버퍼 취소 | IPA 호출과 metadataReady 없음 | RequestComplete만으로 IPA 처리를 통과 판정하지 않음 |
| 결과 신호 누락 주입 | 정상 반환이 없는 실패 사례 | `Pending` 지속과 후속 통지 정체를 관찰하며 자동 복구는 기대하지 않습니다. Request가 남은 채 중지하면 assertion이 활성화된 빌드에서 실패할 수 있으므로(코드 추론, 실장치 미관찰), 프로세스가 중단되어도 되는 격리된 시험 환경에서 수행합니다. |
| 반복 촬영 | 각 Request의 프레임에 한 번씩 반환하는지 기록 | 누락과 중복을 확인하되 핸들러가 모든 중복을 검출한다고 보지 않음 |

[ISP 완료 조건](#doc-29)

## 선호 목록이 정하는 시도 범위

공급사 핸들러가 빌드에 포함돼 있어도 선호 목록에서 빠지면 관리자가 시도하지 않습니다. 먼저 앱에 실제로 적용되는 목록을 확인하십시오.

목록은 환경 변수 `LIBCAMERA_PIPELINES_MATCH_LIST`나 설정 파일의 `pipelines_match_list` 항목으로 지정합니다. 환경 변수에 값이 있으면 설정 파일의 목록보다 우선합니다.

목록을 지정했다면 공급사 핸들러의 등록 이름이 있는지 확인하십시오. 관리자는 목록 순서대로 등록된 이름만 시도하며, 모르는 이름은 건너뜁니다. 목록을 지정하지 않으면 등록된 모든 팩토리가 대상입니다.

### <a id="d4-fig-preferred-list"></a>목록 유무와 반환값에 따른 팩토리 반복

어느 경우든 `match()`가 `true`를 반환하면 같은 팩토리에서 새 핸들러를 만들어 다시 시도합니다. `false`를 반환해야 다음 대상으로 넘어갑니다.

```mermaid
flowchart TB
  v1["관리자 · 선호 목록 값을 확인합니다."]
  v2["관리자 · 목록의 다음 이름을 찾습니다."]
  v3["관리자 · 등록된 다음 팩토리를 고릅니다."]
  v4["관리자 · 선택한 팩토리로 새 핸들러를 만든 뒤 match#40;#41;를 호출합니다."]
  v5["관리자 · 탐색을 마칩니다."]
  v1 -->|"목록 있음"| v2
  v1 -->|"목록 없음"| v3
  v2 -->|"모르는 이름 건너뛰기"| v2
  v2 -->|"아는 이름"| v4
  v2 -->|"남은 이름 없음"| v5
  v3 -->|"팩토리 있음"| v4
  v3 -->|"남은 팩토리 없음"| v5
  v4 -->|"true면 반복"| v4
  v4 -->|"false, 목록 있음"| v2
  v4 -->|"false, 목록 없음"| v3
```

### 환경 변수와 설정 파일의 조회 경로

환경 변수를 바꾸지 말고, 앱과 같은 실행 환경에서 아래 순서로 확인해 주십시오.

1. `LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?`를 실행해 어떤 방식으로 시도했는지 봅니다. `Found listed`는 목록으로 시도했다는 뜻이고, `Found registered`는 전체 등록 목록에서 해당 팩토리를 찾았다는 뜻입니다. 이 줄은 매칭을 시도하기 전에 출력되므로 전체 순회나 카메라 등록이 끝났다는 증거가 아닙니다. 둘 다 없으면 목록의 이름이 모두 등록되어 있지 않은지 확인합니다.
2. `printenv LIBCAMERA_PIPELINES_MATCH_LIST; echo $?`를 실행해 환경 변수의 상태를 봅니다. 설정하지 않았으면 종료 코드가 1입니다. 빈 문자열이면 빈 줄이 출력되고 종료 코드가 0입니다.
3. 사용자 설정 파일 `$XDG_CONFIG_HOME/libcamera/configuration.yaml`을 확인합니다. `XDG_CONFIG_HOME`은 사용자 설정 파일의 위치를 정하는 환경 변수입니다. 이 변수가 설정되어 있지 않으면 `~/.config/libcamera/configuration.yaml`을 확인합니다.
4. 사용자 설정 파일이 없으면 시스템 설정 파일을 확인합니다. `XDG_CONFIG_HOME`이 빈 문자열이어도 사용자 설정 파일은 읽지 않습니다.

시스템 설정 파일의 위치는 빌드의 설치 위치 설정(`prefix`, `sysconfdir`, `datadir`)에 따라 달라집니다. 예를 들어 설치 위치 아래의 `etc`와 `share` 디렉터리를 사용하는 빌드는 `etc` 아래의 `libcamera/configuration.yaml`을 먼저 찾고, 파일이 없으면 `share` 아래의 `libcamera/configuration.yaml`을 찾습니다.

첫 번째 파일이 있으면, 열기나 해석에 실패하거나 `version`이 1이 아니어도 두 번째 파일로 넘어가지 않습니다.

실제 위치를 알려면 앱이 사용하는 libcamera를 만든 빌드의 생성 설정을 아래 명령으로 조회해 주십시오. 빌드 디렉터리가 `build`가 아니면 명령에 적힌 경로를 바꿔야 합니다.

```
grep -E "LIBCAMERA_(SYSCONF|DATA)_DIR" build/config.h
```

출력된 `LIBCAMERA_SYSCONF_DIR` 아래의 `configuration.yaml`을 먼저 찾고, 파일이 없으면 `LIBCAMERA_DATA_DIR` 아래의 `configuration.yaml`을 찾습니다.

설정 파일은 아래 형식으로 작성합니다.

```
version: 1
configuration:
  pipelines_match_list:
    - vimc
    - uvcvideo
```

### 목록 상태별 팩토리 시도 동작

아래 표에서는 현재 상태와 같은 줄을 찾아 읽습니다. '동작'은 관리자가 하는 일이고, '주의할 점'은 판단할 때 놓치기 쉬운 내용입니다.

| 설정 상태 | 동작 | 주의할 점 |
| --- | --- | --- |
| 목록 값 없음 | 등록된 팩토리를 모두 시도합니다. | 등록 순서를 사양으로 가정하지 않습니다. |
| 목록 값 있음 | 목록의 순서대로 시도합니다. | 목록 밖의 팩토리는 시도하지 않습니다. |
| 모르는 이름 | 건너뜁니다. | 경고 로그가 없습니다. |
| 같은 이름의 반복 | 적은 횟수만큼 다시 시도합니다. | 중복을 제거하지 않습니다. |
| 환경 변수가 빈 문자열 | 덮어쓰지 않습니다. | 설정 파일에 목록이 있으면 그 목록이 유지됩니다. |

공급사 핸들러가 시도 범위에 들어 있지 않으면 목록의 이름 철자와 환경 변수의 값을 확인해 주십시오.

### 오타·빈 목록·보안 실행의 예외

모든 이름에 오타가 있어도 전체 시도로 되돌아가지 않습니다.

반면 설정 파일의 목록이 이름이 하나도 없는 `[]`이고 환경 변수에 값이 없으면, 등록된 팩토리를 모두 시도합니다. 이때도 환경 변수에 값이 있으면 그 값을 따릅니다.

사용자 설정 파일이 있으면, 해석에 실패하거나 `version`이 1이 아니어도 시스템 설정 파일로 넘어가지 않습니다. 이때는 `Configuration` 오류 로그를 확인해 주십시오.

보안 실행 환경에서는 환경 변수를 읽지 않을 수 있습니다. 보안 실행 환경은 실행한 사용자보다 높은 권한으로 동작할 때처럼 Linux가 일부 기능을 제한하는 상태입니다.

## <a id="d4-same-exit-code"></a>종료 코드 0과 카메라 ID의 합격 기준

서로 다른 핸들러를 시도한 두 실행이 모두 0으로 끝나도 한쪽에는 카메라가 하나도 없을 수 있습니다.

보드 인수 시험에서는 종료 코드와 **카메라 ID 목록**을 함께 기록하고, 대상 ID가 있는지 확인하십시오. · [시작 성공 뒤 빈 목록이 나오는 경로](#d11-empty-snapshot-path)

### 선호 목록 값별 시험 명령

선호 목록은 환경 변수 `LIBCAMERA_PIPELINES_MATCH_LIST`로 지정할 수 있습니다. 환경 변수는 프로그램을 실행할 때 이름과 값으로 전달하는 설정입니다.

아래 명령에서 `uvcvideo`는 USB 비디오 클래스 카메라를, `vimc`는 실제 카메라 없이 시험하는 가상 미디어 드라이버를 맡는 핸들러입니다. `invalid`는 등록되지 않은 이름을 시험하기 위한 값입니다.

표의 왼쪽 열은 실행할 명령이고, 오른쪽 열은 기대하는 시도 범위입니다. 위에서부터 차례로 실행해 주십시오. 두 핸들러는 빌드에 포함되어 있어야 시도됩니다.

| 실행 명령 | 기대하는 시도 범위 |
| --- | --- |
| `unset LIBCAMERA_PIPELINES_MATCH_LIST; LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | 설정 파일에 목록이 없으면 등록된 핸들러 전체 |
| `LIBCAMERA_PIPELINES_MATCH_LIST=invalid LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | 시도 없음 |
| `LIBCAMERA_PIPELINES_MATCH_LIST=invalid,uvcvideo LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | `uvcvideo` |
| `LIBCAMERA_PIPELINES_MATCH_LIST=vimc,uvcvideo,uvcvideo LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | `vimc`, `uvcvideo`, `uvcvideo` 순서 |
| `LIBCAMERA_PIPELINES_MATCH_LIST= LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | 설정 파일에 목록이 있으면 그 목록, 없으면 등록된 핸들러 전체 |

### matched 로그 누락의 불합격 판정

실행할 때마다 `Found` 로그, `matched` 로그, `Available cameras:` 아래의 목록, 종료 코드를 적어 주십시오.

성공을 기대하는 시험에서 `matched` 로그가 한 번도 없으면 어떤 `match()`도 성공하지 않았다고 해석하며, 종료 코드가 0이어도 합격으로 판정하지 마십시오. invalid만 사용하는 음성 대조에서는 시도가 없는 것이 정상입니다. 로그 수집과 필터를 확인할 수 없으면 판정을 보류하십시오.

### 설정 파일 상태의 동반 기록

시도 범위는 설정 파일의 목록에 따라서도 달라집니다. 따라서 실행 결과와 함께 설정 파일의 상태도 남겨 두어야 결과를 비교할 수 있습니다.

## <a id="d4-vendor-path-overview"></a>실제 경로의 판정

정상이라고 판단하려면 필요한 미디어 링크가 켜져 있어야 합니다. 각 패드에서 다시 읽은 포맷도 요구와 맞아야 합니다. 이 값들은 정해지는 시점이 서로 다르므로 알맞은 시점에 읽어야 합니다.

경로 설정이 한 번 실패한 뒤 다시 시도해도 필요한 미디어 링크가 꺼져 있을 수 있습니다. 그러므로 재시도 횟수를 늘리기 전에 장치의 실제 상태를 확인해야 합니다.

[센서에서 ISI까지의 연결 요소와 처리 순서](#d18-parts-and-connections)

## 후보 경로와 실제 장치 상태의 대조

찾은 경로가 실제 장치 상태와도 맞는지 판단해야 합니다.

### 후보 경로와 미디어 링크 활성화의 구분

경로 탐색에 성공했다는 사실만으로는 라우트가 올바르게 설정되었다고 판정할 수 없습니다. 탐색이 도달한 싱크 패드에 활성 라우트가 없으면, 다른 싱크 패드에 활성 라우트가 있어도 모든 소스 패드가 후보가 됩니다.

[센서 경로 탐색과 활성 라우트](#d18-dev-route-candidates-and-call-order)

### 보드의 미디어 링크와 포맷 시험

예를 들어 경로 중간에 포매터가 있는 보드라면, 카메라 획득과 구성에 성공한 뒤 라우트, 미디어 링크, 각 패드의 포맷을 장치에서 다시 조회해 의도한 값과 대조하십시오. 공통 포맷 전달은 코드와 크기만 비교하므로, 구성이 성공해도 색 공간이 요구와 다를 수 있습니다. 의도하지 않은 경로가 켜져 있거나 포맷이 요구와 다르면 불합격으로 판정하십시오.

### ISI 라우트, 미디어 링크, 포맷의 확정 시점

라우트 표 적용이 실패하면 카메라 획득도 실패합니다. 이미 획득한 카메라가 있으면 라우트 표를 다시 적용하지 않습니다.

따라서 `crossbar`의 라우트는 획득 성공 후에, 미디어 링크와 포맷은 `configure` 성공 후에 읽어 판정합니다. `configure` 전에 미디어 링크가 꺼져 있다는 사실만으로는 결함이라고 판정할 수 없습니다.

### 라우트와 포맷의 적용 시점

```mermaid
flowchart TB
  v1["탐색 · 경로 기록과 표 작성 · 이때 미디어 링크와 라우트를 바꾸거나 라우트 표를 장치에 쓰지 않습니다."]
  v2["처음 · 첫 획득의 표 적용 · 라우트 표 적용에 실패하면 카메라 획득도 실패합니다."]
  v1 --> v2
  v3["이후 · 이미 획득한 경우 · 이미 획득한 카메라가 있으면 라우트 표를 다시 적용하지 않습니다."]
  v1 --> v3
  v4["구성 · 미디어 링크와 포맷 설정 · 미디어 링크를 먼저 켜고 센서 포맷을 뒤의 장치들에 전달합니다."]
  v2 --> v4
  v3 --> v4
  v5["확인 · 성공 뒤 상태 판정 · 라우트는 획득 성공 뒤에, 미디어 링크와 포맷은 구성 성공 뒤에 확인합니다."]
  v4 --> v5
```

### 라우트, 미디어 링크, 실제 포맷의 판정 항목

커널은 운영체제의 중심 부분이며 드라이버를 통해 하드웨어를 움직입니다. `media-ctl -p`처럼 커널에 다시 조회하는 방법을 쓰면 실제 미디어 링크 상태를 알 수 있습니다.

`MEDIA_LNK_FL_ENABLED` 플래그는 미디어 링크가 켜진 상태를, `MEDIA_LNK_FL_IMMUTABLE` 플래그는 프로그램에서 켜짐 상태를 바꿀 수 없음을 나타냅니다.

포맷에는 데이터 표현 방식을 나타내는 값인 코드가 들어 있습니다. 색 공간은 색의 기준과 값의 범위 등을 정하는 정보입니다.

아래 표의 첫 열은 확인할 값이고, 둘째 열은 그 값에서 볼 내용입니다.

| 확인할 값 | 볼 내용 |
| --- | --- |
| 라우트 상태 | 장치 안에서 활성으로 이어진 싱크 패드와 소스 패드 |
| 미디어 링크 상태 | 장치 사이 미디어 링크의 두 플래그 |
| 실제 포맷 | 각 패드에서 다시 읽은 코드, 크기, 색 공간 |

필요한 경로가 이어져 있고 포맷이 요구와 맞아야 합니다. 결과가 다르면 경로 탐색에 성공했더라도 정상으로 판정하지 않습니다.

### 포맷 전달에서 빠지는 색 공간 비교

요구하는 색 공간이 있다면 패드마다 포맷을 읽어 비교해야 합니다. 이때 읽는 대상은 장치에 적용 중인 포맷이며, 코드에서는 `ActiveFormat`으로 가리킵니다.

### 색 공간의 확인

색 공간 값이 비어 있거나, libcamera가 알 수 없는 코드여서 RGB 인코딩으로 가정했다는 경고가 남는 경우에는 요구한 색 공간이 확인된 것으로 판정하지 말고 드라이버의 지원 내용과 실제 출력을 확인하십시오.

[포맷 전파의 코드·크기·색 공간 처리](#d18-dev-format-propagation-and-color-space)

## 설정 실패 후 재시도 조건과 시험 범위

여기에서 판단할 것은 같은 설정을 그대로 다시 시도해도 되는지입니다.

### 부분 적용된 설정과 미디어 링크 상태 캐시

실패 전에 켜진 링크와 적용된 포맷은 남을 수 있습니다. 같은 설정을 다시 시도하기 전에 커널이 보고하는 상태와 핸들러가 기억하는 값을 대조하십시오.

[구성 실패 후의 잔존 설정](#d18-dev-state-after-configure-failure)

libcamera는 미디어 링크 상태를 따로 저장해 두며, 이 저장된 값을 여기에서는 캐시라고 부릅니다. `flags()`는 장치를 다시 조회하지 않고 캐시의 미디어 링크 상태를 반환합니다.

캐시는 libcamera가 미디어 링크를 켜거나 끄는 데 성공하면 갱신됩니다. 그러므로 `flags()`만 확인해서는 다른 주체가 바꾼 장치 상태를 발견할 수 없습니다.

### 실패 단계 식별과 장치 상태 재조회

다음 순서로 확인하십시오.

1. 실패한 단계를 로그와 반환값으로 구분합니다. 예를 들어 ISI를 맡는 핸들러는 미디어 링크를 켜지 못하면 `Failed to set up pipe links`라는 로그를 남깁니다.
2. `media-ctl -p`처럼 커널에 다시 조회하는 방법으로 실제 미디어 링크 상태를 확인합니다. 라우트와 활성 포맷도 장치에서 다시 조회합니다.
3. 조회한 미디어 링크 상태를 `flags()` 값과 비교합니다.
4. 사용하는 핸들러가 재시도 때 미디어 링크를 어떻게 다루는지 확인합니다.

### 커널 조회, 캐시 대조, 복구 검토의 순서

권장하는 점검 순서이며 코드가 자동으로 수행하는 복구 절차가 아닙니다.

특히 커널에서는 꺼진 링크를 `flags()`가 켜진 것으로 표시하는지 확인하십시오.

```mermaid
flowchart TB
  v1["개발자 · 실패한 단계와 반환값 확인"]
  v2["개발자 · 미디어 링크와 라우트와 포맷을 커널에서 다시 조회"]
  v3["개발자 · 조회한 미디어 링크 상태와 flags#40;#41; 캐시 비교"]
  v4["개발자 · 핸들러의 미디어 링크 재설정 방식 확인"]
  v1 -->|"장치 재조회"| v2
  v2 -->|"캐시 대조"| v3
  v3 -->|"복구 방법 검토"| v4
```

### 캐시와 장치의 미디어 링크 상태 불일치 복구

`initLinks`는 캐시에 켜짐으로 기록된 미디어 링크를 건너뜁니다. 그러므로 캐시는 켜짐인데 장치는 꺼짐이면, `initLinks`만 재시도해서는 그 미디어 링크가 다시 켜지지 않을 수 있습니다.

이때는 `rkisp1` 핸들러의 방식을 검토합니다. 이 핸들러는 Rockchip의 영상 처리 장치를 맡습니다.

이 방식은 `disableLinks`로 변경 가능한 미디어 링크를 모두 꺼서 장치 상태와 캐시를 맞춘 뒤, 필요한 미디어 링크를 다시 켭니다.

다만 `disableLinks`는 미디어 장치 전체에 적용됩니다. 미디어 장치는 커널이 관련 장치와 연결을 묶어 관리하는 단위입니다. 따라서 같은 미디어 장치를 다른 카메라가 사용 중인지 먼저 확인해야 합니다.

### 시험별 검증 범위와 미수행 항목

시험마다 확인하는 범위가 다르므로, 시험 결과는 그 범위 안에서만 믿어야 합니다. 예를 들어 `color-space` 시험은 색 공간 값과 문자열 사이의 변환만 검사합니다. 이 시험은 패드 사이에서 포맷을 맞추는 과정을 검사하지 않습니다.

필요한 조건이 갖추어지지 않으면 시험이 검사를 수행하지 못할 수 있습니다. 이런 결과는 통과로 보지 않아야 합니다. 예를 들어 미디어 링크 플래그 변경을 검사하는 `media_device_link_test`가 검사를 수행하지 못하면 그 동작은 검증되지 않은 것입니다. 크기 보정을 검사하는 `test_formats`도 마찬가지입니다.

자사 보드에서는 다음 세 가지를 각각 시험 항목으로 두어야 합니다.

- 활성화 실패
- 비활성 라우트
- 색 공간만 다른 포맷

### 핸들러별 잔여 상태와 객체 상태의 한계

`configure()`가 실패해도 이전의 `Configured` 표시가 남을 수 있습니다. 이 표시만으로 장치가 원래 구성으로 복구됐다고 판정하지 마십시오.

<a id="doc-5"></a>

For Vendors

# 새 센서 연결과 튜닝

검토용 문서

다른 프로그램에서는 영상이 나오던 센서가 libcamera에서는 초기화 단계에서 멈출 수 있습니다. libcamera가 장치별 처리를 맡아 앱이 드라이버 차이를 직접 다루는 일을 덜어 주지만, 영상 포맷뿐 아니라 노출, 게인, 타이밍, 영역 정보도 드라이버에서 읽기 때문입니다. 고객사는 사용하는 센서 구현의 요구사항에 맞게 드라이버가 이 정보를 제공하는지 확인해야 합니다.

같은 센서라도 libcamera가 선택한 구현에 따라 검사 항목이 다릅니다. 먼저 RAW 센서용 `CameraSensorRaw`와 기존 방식의 `CameraSensorLegacy` 중 어느 쪽인지 구분합니다.

`LIBCAMERA_LOG_LEVELS=CameraSensor:DEBUG cam -l`을 실행하고 대상 센서 이름이 있는 줄에서 `matched by` 뒤의 구현 이름을 읽습니다. `matched by CameraSensorRaw`가 보이면 아래의 RAW 센서 검사 기준을 적용합니다.

초기화 중에 실패하면 이 성공 로그가 남지 않을 수 있습니다. `Failed to create sensor`가 보이면 같은 센서의 앞선 오류를 확인합니다. `CameraSensorRaw::match()`는 카메라 센서로 등록된 V4L2 서브디바이스에서 내부 입력 단자(패드)가 한두 개이고 출력 패드가 하나인지 검사합니다. 이 조건을 통과해도 `init()`이 실패할 수 있습니다.

`CameraSensorHelper`는 센서마다 다른 게인 코드와 실제 배율의 변환을 맡으므로, 사용할 libcamera 버전에 해당 모델이 없으면 추가 구현이 필요합니다.

화질 튜닝은 게인 변환과 별개이며 대상 플랫폼과 센서에 맞는 튜닝 파일로 준비합니다.

`CameraSensorRaw`의 현재 포맷 선택에는 아날로그 크롭과 축소 계수 요청이 반영되지 않습니다. 초기화에 성공한 뒤에는 요청한 크기, 실제 화각과 프레임 간격을 보드에서 측정해야 합니다.

`CameraSensorRaw`를 쓰는 보드에서는 드라이버 공급자에게 CROP_BOUNDS(픽셀 배열 크롭 경계), CROP_DEFAULT(기본 영역), CROP(현재 영역)의 조회와 여섯 제어 항목의 지원 여부를 확인합니다. 여섯 항목은 아날로그 게인, 노출, 수평·수직 여백, 픽셀 속도, 배치 정보입니다. 노출 단위가 영상의 줄 수인지도 확인합니다.

[카메라 발견부터 촬영 시작까지 · 설정 적용](#d1-fig-discovery) · [요청 기록부터 프레임 간격 실측까지](#d5-fig-vendor-device-comparison)

[센서 모드](#doc-17)

## 드라이버 정보 부족과 센서 초기화 실패

드라이버가 libcamera의 센서 초기화에 필요한 정보를 제공하는지 확인합니다. 다른 프로그램에서 영상이 나온 드라이버라도 필요한 정보를 모두 제공한다고 단정할 수 없습니다. libcamera는 포맷 외의 정보도 읽어야 하기 때문입니다.

필요한 정보에는 센서가 빛을 받는 시간에 관한 설정인 노출과 센서 신호를 키우는 배율에 관한 설정인 게인이 있습니다.

출력 타이밍에 관한 정보도 필요합니다. 수평 여백은 한 줄에서 보이는 픽셀 뒤에 더해지는 길이입니다. 수직 여백은 한 장에서 보이는 줄 뒤에 더해지는 줄 수입니다. 픽셀 속도는 타이밍 계산에 쓰는 초당 픽셀 수입니다.

배치 정보는 카메라가 기기의 어디에 놓였는지 알리는 값입니다.

영역 정보에서 픽셀 배열은 센서에 놓인 전체 픽셀의 격자를 뜻합니다. 크롭 영역은 그 격자에서 잘라 사용하는 사각형 범위입니다.

RAW는 영상 처리 장치를 거치기 전의 센서 데이터입니다. RAW 센서를 다루는 구현은 `CameraSensorRaw`이며, 아래 여섯 제어를 필수로 검사합니다. 표의 왼쪽 열은 제어의 이름이고, 오른쪽 열은 그 제어의 쓰임입니다.

| 제어 | 쓰임 |
| --- | --- |
| `V4L2_CID_ANALOGUE_GAIN` | 아날로그 게인 |
| `V4L2_CID_EXPOSURE` | 노출 |
| `V4L2_CID_HBLANK` | 수평 여백 |
| `V4L2_CID_VBLANK` | 수직 여백 |
| `V4L2_CID_PIXEL_RATE` | 픽셀 속도 |
| `V4L2_CID_CAMERA_ORIENTATION` | 카메라의 배치 정보 |

정상이라면 `CameraSensorRaw`는 픽셀 배열 크롭 경계, 기본 영역, 현재 영역을 읽습니다. 그리고 여섯 제어를 모두 확인한 뒤 다음 초기화를 진행합니다.

제어가 하나라도 없으면 오류를 반환하고 커널 드라이버를 수정해야 한다는 안내를 로그에 남깁니다. 세 영역 조회 중 하나라도 실패하면 초기화를 중단합니다.

### RAW 센서의 영역 조회와 필수 제어 검사

영역 조회나 필수 제어 검사에서 실패하면 센서 초기화가 진행되지 않습니다.

```mermaid
flowchart TB
  v1["CameraSensorRaw · 크롭 경계 기본 현재 조회"]
  v2["CameraSensorRaw · 필수 제어 확인"]
  v3["CameraSensorRaw · 초기화 실패"]
  v4["CameraSensorRaw · 다음 초기화 진행"]
  v5["CameraSensorRaw · 오류 반환"]
  v1 -->|"조회 성공"| v2
  v1 -->|"조회 실패"| v3
  v2 -->|"모두 있음"| v4
  v2 -->|"하나라도 없음"| v5
```

드라이버 공급자에게 다음을 확인하세요.

- 어느 센서 구현 경로를 사용하는지
- 여섯 제어와 영역 조회를 지원하는지
- 노출 값의 단위가 무엇인지

노출 값의 단위는 영상의 줄 수를 뜻하는 image line이어야 합니다. 이 단위를 지키지 않는 드라이버는 잘못된 결과를 냅니다. 위 검사는 제어가 있는지만 살피고 단위는 판별하지 않습니다. 따라서 검사를 통과해도 값이 올바르다고 볼 수는 없습니다.

영상의 상하좌우 반전이 필요하면 확인할 것이 더 있습니다. 반전 제어에 값을 쓸 수 있어야 합니다.

RAW 센서에서 색 픽셀이 배열되는 순서를 베이어 패턴이라고 합니다. 반전으로 이 배열이 바뀌면 드라이버가 그 변화를 올바르게 알려야 합니다.

문서와 구현 사이에는 차이가 있습니다. 드라이버 요구사항 문서는 `V4L2_CID_CAMERA_ORIENTATION`과 Selection API를 선택 요구사항으로 분류합니다. Selection API는 크롭 같은 사각형 범위를 조회하거나 지정하는 접점입니다. 그러나 `CameraSensorRaw`는 위와 같이 문서보다 엄격하게 검사합니다.

센서 구현에는 `CameraSensorLegacy`라는 다른 종류도 있습니다. 이 구현은 드라이버에 배치 제어가 없으면 경고를 남기고 내부 오류 변수에 반영하지만, 그 자체로 실패를 반환하지 않으며 Location 속성을 설정하지 않습니다. 영역을 읽지 못하면 기본값으로 대신합니다.

## <a id="d5-vendor-helper-tuning"></a>센서별 게인 변환과 플랫폼별 화질 조정

필수 제어 항목 외에도 밝기와 화질을 위해 준비할 항목이 있습니다. 제어 항목을 마련하고, 그 값을 올바르게 해석하고, 화질을 조정하는 일은 각각 따로 준비해야 합니다.

아날로그 게인의 제어 값은 게인 코드라고 하며, 센서마다 단위가 다릅니다. 예를 들어 code가 100이라고 해서 게인이 100배라는 뜻은 아닙니다.

`CameraSensorHelper`는 센서별 게인 코드와 실제 배율을 양방향으로 변환합니다.

튜닝 파일은 대상 플랫폼의 영상 처리에 맞아야 합니다. 다른 플랫폼에서 같은 센서를 지원해도 호환 여부를 확인하십시오.

| 점검 항목 | 공급자에게 요청할 확인 자료 |
| --- | --- |
| helper | 해당 센서 모델의 등록 여부와 게인 변환 규칙 |
| tuning | 대상 플랫폼과 센서 모델에 맞는 파일 |
| 화질 | 대상 조명과 모드에서 평가한 결과 |

사용할 libcamera 버전에서 센서 모델 이름으로 helper와 튜닝 파일을 확인하세요. 파일이 있더라도 대상 보드에서 화질을 평가해야 합니다.

[공급사 IPA의 구현과 탑재](#d4-vendor-ipa)

## 센서 모드 요청의 반영 범위

이 절에서는 요청한 센서 모드가 그대로 선택된다고 볼 수 있는지 설명합니다.

앱은 `SensorConfiguration`이라는 설정 묶음에 센서 모드의 조건을 적을 수 있습니다. 이는 센서를 잘 아는 앱을 위한 방법입니다. 적을 수 있는 항목은 다음과 같습니다.

- bit depth: 픽셀 값 하나를 나타내는 비트 수입니다.
- analog crop: 센서의 픽셀 중에서 읽어 낼 부분을 고르는 것입니다.
- binning: 같은 색의 인접 픽셀 값을 평균하거나 합해 영상 크기를 줄이는 방식입니다.
- skipping: 인접한 일부 픽셀을 읽지 않고 건너뛰어 크기를 줄이는 방식입니다.
- 출력 크기: 센서가 내보내는 영상의 가로와 세로 크기입니다.

적은 항목이 모두 실제 선택에 쓰이는 것은 아닙니다. 먼저 `SensorConfiguration`의 `isValid`가 기본 검사를 합니다. 이 검사는 비트 깊이, 비닝 계수, 스키핑 증분이 0이 아닌지와 출력 크기가 비어 있지 않은지를 봅니다.

그다음 센서 구현의 `applyConfiguration`이 설정을 적용합니다. `CameraSensorRaw`와 `CameraSensorLegacy` 모두 기본 검사 후 비트 깊이가 맞는 포맷을 고릅니다. 그리고 출력 크기의 폭과 높이가 정확히 같은 포맷을 찾습니다.

일치하는 포맷이 있으면 센서 구현은 반전과 포맷 설정을 시도합니다. 기본 검사에 실패하거나 일치하는 포맷이 없으면 `-EINVAL`을 반환합니다. 이 값은 전달한 값이나 요청이 올바르지 않다는 오류입니다.

### 비트 깊이·출력 크기 대조와 포맷 적용

포맷 선택은 비트 깊이와 출력 크기를 대조하며, 아날로그 크롭과 축소 계수는 반영하지 않습니다.

```mermaid
flowchart TB
  v1["센서 구현 · 기본 유효성 검사"]
  v2["센서 구현 · 비트 깊이와 출력 크기 대조"]
  v3["센서 구현 · 유효성 검사 실패로 -EINVAL 반환"]
  v4["센서 구현 · 반전과 포맷 설정 시도"]
  v5["센서 구현 · 일치 항목이 없어 -EINVAL 반환"]
  v1 -->|"통과"| v2
  v1 -->|"거부"| v3
  v2 -->|"일치"| v4
  v2 -->|"불일치"| v5
```

아날로그 크롭은 검사하지 않습니다. 비닝과 스키핑은 0이 아닌지만 확인하며, 포맷을 고르거나 센서에 적용할 때는 사용하지 않습니다.

따라서 크롭이나 비닝이 달라도 출력 크기가 같은 모드는 이 단계에서 구분되지 않습니다. `isValid`가 참이라는 결과도 센서가 그 조합을 지원한다는 뜻은 아닙니다.

그러므로 출력 크기만 승인 기준으로 삼지 마세요. 필요한 화각과 크롭, 축소 방식을 요구사항에 적으세요. 화각은 카메라가 한 번에 담는 장면의 범위입니다. 그런 다음 드라이버 공급자에게 해당 모드의 근거를 요청하세요.

앱이 센서 설정을 지정하지 않으면 파이프라인 핸들러가 모드를 고릅니다. 파이프라인 핸들러는 장치 종류별 처리를 맡는 구성 요소이며, 고르는 규칙은 플랫폼에 따라 다릅니다.

Raspberry Pi는 가장 큰 RAW 출력을 기준으로 삼습니다. RAW 출력이 없으면 기본 비트 깊이와 가장 큰 출력의 크기를 기준으로 삼습니다. 이 기준으로 포맷을 고르는 함수는 `findBestFormat`입니다.

RkISP1은 Rockchip의 일부 칩 등에 들어가는 ISP와 그 드라이버의 이름입니다. ISP는 센서의 원시 데이터를 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.

libcamera에서는 같은 이름의 파이프라인 핸들러가 이 ISP를 맡습니다. 이 핸들러는 영상이 나갈 경로를 배정한 뒤에 센서 포맷을 고릅니다.

## 설정 검증 성공과 적용 결과의 차이

이 절에서는 설정 검증을 통과한 결과를 적용 성공으로 볼 수 있는지 설명합니다.

`Camera`는 libcamera에서 카메라를 다루는 객체입니다. 설정 처리에는 설정을 검증하는 `validate` 단계가 있습니다. 검증한 설정을 적용하는 단계는 `configure`입니다.

`Camera`의 `configure`는 접근 상태를 확인하고 `validate`를 호출합니다. 검증 결과에는 그대로 유효하다는 `Valid`와 값이 조정되었다는 `Adjusted` 등이 있습니다. 결과가 `Valid`가 아니면 `Adjusted`인 경우에도 `-EINVAL`을 반환합니다.

`Valid`이면 이어서 파이프라인 핸들러의 `configure`를 호출합니다. 여기에서 실패하면 그 오류 값이 그대로 전달됩니다.

### Camera의 검증 결과와 파이프라인 적용 오류

검증을 통과한 뒤에도 파이프라인 적용 단계에서 별도의 오류가 반환될 수 있습니다.

```mermaid
flowchart TB
  v1["Camera · validate 호출"]
  v2["Camera · 파이프라인 configure 호출"]
  v3["Camera · -EINVAL 반환"]
  v4["Camera · 적용 오류 반환"]
  v1 -->|"Valid"| v2
  v1 -->|"그 밖의 결과"| v3
  v2 -->|"적용 실패"| v4
```

포맷 시험을 통과해도 실제 적용은 반전 설정 단계에서 실패할 수 있습니다. 이후 포맷 적용이 실패하면 이미 변경된 반전 값이 남을 수 있으므로 대상 보드에서 실패 후 상태도 확인합니다.

성공을 반환하더라도 요청과 결과가 같다는 뜻은 아닙니다. 드라이버는 크기와 포맷 code를 바꾸어 돌려줄 수 있습니다. 포맷 code는 데이터 포맷을 나타내는 값입니다.

센서 설정을 적용하는 `applyConfiguration`은 돌려받은 값을 요청과 다시 비교하지 않고 성공을 반환합니다. 반전에 따라 베이어 패턴 순서가 달라질 수도 있습니다.

실패하면 로그에서 `validate`, 반전 설정, 포맷 설정 중 어느 단계에서 실패했는지 확인하세요. 성공한 경우에도 반환된 크기와 포맷을 요청값과 비교하세요.

플랫폼에 따라서는 적용에 실패한 뒤에 부작용이 남을 수 있습니다.

RkISP1 파이프라인 핸들러는 센서보다 미디어 링크를 먼저 설정합니다. 미디어 링크는 장치와 장치를 잇는 연결입니다. `configure`에는 미디어 링크를 되돌리는 코드가 보이지 않으므로, 센서 단계가 실패하면 바뀐 미디어 링크가 남을 수 있습니다. 영상 출력 경로의 설정 단계에서 실패하면 센서와 ISP의 설정은 이미 끝난 상태입니다.

Raspberry Pi는 센서를 설정하기 전에 버퍼를 해제합니다. 버퍼는 영상 한 장의 데이터를 담는 메모리입니다. 또한 영상 출력에 붙어 있던 `External` 표시를 지웁니다. 실패한 뒤에 이를 복원하는 코드는 보이지 않으므로, 해제되고 지워진 상태가 남을 수 있습니다.

## 여백과 픽셀 전송률에 따른 프레임 시간

이 절에서는 출력 크기가 같은 모드의 프레임 속도가 같다고 볼 수 있는지 설명합니다.

프레임은 영상 한 장이고, 프레임 시간은 한 장을 내보내는 데 걸리는 시간입니다. 프레임 시간은 보이는 픽셀에 여백까지 더한 총 길이와 픽셀 전송률로 정해집니다. 픽셀 전송률은 앞에서 설명한 픽셀 속도입니다.

다음은 계산 방법을 보이기 위해 **가정한 값**이며, 특정 센서의 사양이나 측정 결과가 아닙니다. 목록의 디지털 크롭은 축소한 영상에서 일부를 다시 잘라 내는 것입니다.

- analog crop: 3840×2160
- binning: 가로와 세로 각각 2
- skipping: 1(건너뛰지 않음)
- 별도의 디지털 크롭은 적용하지 않습니다.
- 출력 크기: 1920×1080
- 수평 여백: 280 픽셀
- 수직 여백: 45줄
- 픽셀 rate: 초당 74,250,000 픽셀

이 예에서는 스키핑과 디지털 크롭이 크기를 바꾸지 않습니다. 따라서 크롭의 가로와 세로를 각각 2로 나눈 값이 출력 크기입니다.

- 출력 폭 = 3840 ÷ 2 = 1920
- 출력 높이 = 2160 ÷ 2 = 1080
- 총 줄 길이 = 1920 + 280 = 2200 픽셀
- 총 프레임 길이 = 1080 + 45 = 1125 줄
- 프레임 시간 = 2200 × 1125 ÷ 74,250,000 = 약 0.03333초(33.33 ms)
- 프레임 속도 = 약 30 FPS

FPS는 1초당 프레임 수를 뜻합니다.

### 가정한 크롭·비닝 모드의 프레임 시간 계산

별도의 디지털 크롭이 없다고 가정한 계산입니다.

```mermaid
flowchart TB
  v1["검토자 · 크롭 3840×2160 가정"]
  v2["검토자 · 출력 1920×1080 계산"]
  v3["검토자 · 총 길이 2200×1125 계산"]
  v4["검토자 · 약 33.33 ms 계산"]
  v1 -->|"크기 축소"| v2
  v2 -->|"여백 추가"| v3
  v3 -->|"픽셀 전송률로 나눔"| v4
```

한 줄의 시간은 2200 ÷ 74,250,000초로 약 29.63 µs입니다. 노출을 줄 수로 표현하는 드라이버에서는 이 시간을 기준으로 노출 시간을 해석합니다. 출력 크기가 같아도 여백이나 픽셀 전송률이 다르면 결과가 달라집니다.

따라서 실제 장치에서 현재 `V4L2_CID_HBLANK`, `V4L2_CID_VBLANK`, `V4L2_CID_PIXEL_RATE` 값을 읽어 다시 계산하세요.

`CameraSensorRaw`가 만드는 센서 타이밍 정보를 볼 때는 주의가 필요합니다. 이 정보의 총 길이 범위는 여백의 최솟값과 최댓값으로 만든 것입니다. 지금 적용 중인 여백을 나타내지 않습니다.

## 적용 조건과 프레임 시간의 실측 대조

이 절에서는 계산한 프레임 시간과 실제 장치의 값이 다를 때의 확인 순서를 설명합니다. 계산식을 의심하기 전에, 계산에 넣은 조건이 장치에 실제로 적용되었는지부터 확인해야 합니다.

1. 요청한 비트 깊이, 크롭, 비닝·스키핑, 출력 크기를 기록합니다.
2. 적용 후 돌려받은 출력 크기와 포맷 code를 기록합니다.
3. 현재 아날로그 크롭을 읽습니다. 비닝·스키핑은 드라이버 설정 자료로 따로 확인합니다.
4. 현재 수평·수직 여백과 픽셀 전송률을 읽어 프레임 시간을 다시 계산합니다.
5. 연속 프레임의 간격을 측정해 계산값과 비교합니다.

### <a id="d5-fig-vendor-device-comparison"></a>요청 기록부터 프레임 간격 실측까지

도입 시 수행할 비교 순서입니다.

요청값과 적용된 포맷 및 영역을 확인한 뒤 현재 타이밍 값으로 다시 계산합니다. 영상 출력 중 프레임 간격을 측정해 계산값과 비교합니다.

```mermaid
flowchart TB
  v1["검토자 · 요청값 기록"]
  v2["검토자 · 적용 포맷과 영역 확인"]
  v3["검토자 · 현재 타이밍 값으로 계산"]
  v4["검토자 · 프레임 간격 측정·비교"]
  v1 -->|"적용 후"| v2
  v2 -->|"조건 확인"| v3
  v3 -->|"실측 대조"| v4
```

차이가 나면 앞 단계의 기록부터 대조하세요. 크롭이나 축소 방식이 요청과 다르면 화각이 달라질 수 있습니다. 여백이나 픽셀 전송률이 다르면 프레임 시간이 달라집니다.

노출 설정처럼 프레임 길이에 영향을 줄 수 있는 조건도 함께 기록해 두면 원인을 좁히는 데 도움이 됩니다.

libcamera의 `camera-sensor` 시험은 센서 설정의 적용을 확인하는 근거로 삼을 수 없습니다. 이 시험 코드에는 `applyConfiguration` 호출이 없기 때문입니다. 따라서 센서 설정이 적용되는지는 위 순서에 따라 대상 보드에서 확인하세요.

## 지원 센서 목록의 보장 범위

이 절에서는 지원 목록에 센서 이름이 있을 때 판단할 수 있는 범위를 설명합니다.

지원 목록은 libcamera가 지원하는 센서를 제조사와 모델별로 적은 것입니다. 특정 보드에서 통합한 결과를 적은 목록은 아닙니다.

아래 표에서는 왼쪽 열에서 제조사를 찾고, 오른쪽 열에서 도입하려는 센서의 모델 이름을 찾습니다.

| 제조사 | 목록에 있는 모델 |
| --- | --- |
| Sony | `IMX214`, `IMX219`, `IMX258`, `IMX283`, `IMX290`, `IMX296`, `IMX327`, `IMX335`, `IMX415`, `IMX462`, `IMX477`, `IMX519`, `IMX708` |
| Omnivision | `OV2685`, `OV2740`, `OV4689`, `OV5640`, `OV5647`, `OV5670`, `OV5675`, `OV5693`, `OV7251`, `OV8858`, `OV8865`, `OV9281`, `OV13858`, `OV64A40` |
| On-Semi | `AR0144`, `AR0521` |
| ST-Microelectronics | `VD56G3` |
| Galaxy Core | `GC05A2`, `GC08A3` |

공식 설명에 따르면 물리적 연결이 올바르게 처리되면 지원 플랫폼에서 사용할 수 있습니다. 다만 통합 작업이 필요할 수 있다는 설명도 함께 있습니다.

따라서 목록에 이름이 있어도 다음 세 가지는 알 수 없습니다.

- 원하는 센서 모드
- 화질을 조정하는 tuning의 상태
- 대상 플랫폼에서 검증했는지 여부

목록에서 이름을 찾았더라도 앞의 다섯 가지 점검 항목을 각각 확인하세요.

목록에 없는 센서도 Linux 커널이 지원하면 확장할 수 있다고 안내되어 있습니다. 이때 필요한 작업량은 따로 확인해야 합니다.

## <a id="d5-vendor-control-delay"></a>센서 제어의 반영 지연 확인과 제품 시험

센서 지연값은 CameraSensorProperties의 센서 모델별 항목에 있는 sensorDelays로 제공합니다. 값 N은 프레임에 쓴 뒤 N프레임 후부터 반영된다는 뜻입니다. 항목이 없거나 네 값이 모두 0이면 노출 2, 게인 1, VBLANK 2, HBLANK 2를 쓰고 경고를 남깁니다. 이 기본값은 검증된 값이 아니며, 일부만 0이면 표의 값을 그대로 씁니다. RkISP1은 이 가운데 HBLANK를 지연 제어에 등록하지 않습니다.

제품의 허용 지연을 먼저 정합니다. 조명과 다른 자동 제어를 고정하고 노출과 게인을 한 번에 하나씩 바꾸십시오. 영상 버퍼의 `sequence`로 밝기가 달라진 프레임을 찾고, 요청 시점과 센서 쓰기 시도 시점에서 각각 얼마나 걸렸는지 측정합니다.

요청부터 쓰기 시도까지 길다면 통계 처리와 제어 전달 시점을 추적하십시오. 쓰기 뒤 밝기가 바뀔 때까지 걸린 프레임 수가 반복해서 다르면 쓰기 성공 여부부터 확인합니다. 센서 사양과 실측이 일치하면 해당 모델의 `exposureDelay` 또는 `gainDelay`를 그 프레임 수에 맞추고 같은 조건에서 다시 시험하십시오. 제품 허용치나 요청부터 잰 전체 지연을 이 값에 넣으면 안 됩니다. 재시험에서는 요청부터 밝기 변화까지의 전체 지연을 제품 허용치와 비교합니다.

RkISP1은 요청 N의 `processStats`가 값을 보낸 뒤에야 센서에 쓸 수 있습니다. 노출·게인 메타데이터는 요청값과 계산값을 확인하는 데만 쓰고, 영상과 값이 바뀌는 시점이 다르다는 이유만으로 불합격시키지 마십시오. RPi의 `rpi::ControlListSequence`도 적용된 것으로 처리한 Request 번호이며 센서 실측값은 아닙니다.

`DelayedControls`의 DEBUG 로그에서 프레임 N started, Queuing, Setting, Reading을 따라갑니다. 쓰기 시도의 장치 순번은 Setting 직전의 프레임 N started에서 읽습니다. at은 이력 색인이고 Setting은 쓰기 성공이나 실측값을 보장하지 않습니다. · [장치 순번과 제어 이력의 대응](#d28-history-read)

| 시험 조건 | 합격 확인 기준 | 관찰 한계 |
| --- | --- | --- |
| 노출 또는 게인 한 가지 변경 | 밝기가 바뀐 순번이 허용 지연 안인지 확인 | RkISP1의 노출·게인 메타데이터로는 반영 프레임을 판정할 수 없음 |
| 연속 요청 | 요청한 변화가 빠지거나 더 늦어지지 않는지 확인 | 제어 번호 frame\_과 장치 순번은 다를 수 있음 |
| 프레임 누락 | 누락 뒤 영상 sequence별 밝기 변화를 요청 시점 및 Setting 로그와 대조해 허용 지연 안인지 확인 | 대기 값이 쓰이지 않을 수 있음 |
| 정지 후 재시작 | 첫 프레임부터 영상 sequence별 밝기를 요청 시점 및 Setting 로그와 대조 | RkISP1은 재시작할 때 이력을 다시 초기화하지 않음 |
| 모드 재설정 | 새 모드에서 지연 판정을 다시 수행 | 이전 이력이 남을 수 있음 |

[제어 적용 지연](#doc-28)

## <a id="d5-vendor-exposure-tests"></a>ISP 지원 범위와 노출·게인 전환 시험

기능 표에서 RK3399·RK3288은 Auto Gain 제어 Stats와 AWB가 지원이지만 AF는 개발 필요입니다. Raspberry Pi 4는 AF도 지원으로 표시됩니다. 플랫폼 수준의 표시이므로 특정 카메라나 제품의 동작을 보장하지 않습니다.

RkISP1의 AGC 경로를 쓰는 제품은 앞에서 준비한 helper와 tuning을 바탕으로 대상 카메라를 시험합니다. 카메라의 튜닝 파일이 없으면 uncalibrated.yaml이 선택될 수 있으므로 실제로 읽은 파일을 기록합니다. 시험 전에는 Camera의 controls에서 두 모드의 선택지와 ExposureTime, AnalogueGain, FrameDurationLimits의 범위를 저장합니다.

아래 시험은 별도 표시가 없으면 AGC가 활성인 비RAW 구성에서 수행합니다. 장면, 조명, FrameDurationLimits를 고정하고 수동 값은 광고 범위와 프레임 시간 안에서 고릅니다. 메타데이터는 Request별로 기록합니다.

| 시험 | 입력 | 관찰할 합격 경계 |
| --- | --- | --- |
| 한쪽 수동 | 두 모드가 Auto인 상태에서 ExposureTimeMode만 Manual로 바꾸고 ExposureTime을 함께 넣은 뒤 조명을 바꿉니다. 게인만 수동인 조합도 반복합니다. | 수동 항목은 Manual이고 값이 고정되어야 합니다. 노출 시간은 라인 단위 변환 오차를 허용합니다. 다른 항목은 Auto여야 하며 값의 변화는 필수가 아닙니다. |
| 값 없는 전환 | 두 모드가 Auto인 상태에서 두 모드만 Manual로 바꾸고 노출값과 게인은 넣지 않습니다. | 전환 Request부터 두 모드가 Manual이고 이후 Request의 값이 같아야 합니다. 앱이 직전에 받은 메타데이터와의 일치는 요구하지 않습니다. |
| 자동 복귀 | 명시한 값으로 수동 촬영해 통계가 처리된 Request를 여러 개 확보한 뒤 두 모드를 Auto로 바꿉니다. | 두 모드가 Auto여야 합니다. 마지막 수동 값과 첫 자동 보고값의 원래 값과 차이를 모두 기록합니다. 시험 전에 정한 라인 변환 허용 오차와 해당하는 게인 코드 허용 오차로 비교합니다. 허용 오차를 넘는 경우에만 권장 시작점과 구현을 대조합니다. 첫 보고값 하나만으로는 위반을 입증할 수 없습니다. |
| RAW 수동 | RAW 세션에서 광고 모드를 확인하고 ExposureTime과 AnalogueGain을 넣습니다. | 광고 모드는 Manual뿐이어야 합니다. 취소되지 않은 Request의 메타데이터도 Manual과 지정 값을 보여야 하며 라인 단위 변환 오차는 허용합니다. |
| 실측 응답 | RAW 세션에서 조명과 노출 시간을 고정하고 포화되지 않는 범위에서 게인만 바꿉니다. | 후속 영상의 측정 밝기가 게인 변화 방향을 따라야 합니다. 허용 지연과 오차는 시험 전에 정합니다. 메타데이터 일치만으로는 센서 적용을 합격 처리하지 않습니다. |
| 메타데이터 없음 | 위 시험에서 판정할 Request에 AGC 메타데이터가 없는 경우입니다. | 판정 불가로 기록하고 다시 시험합니다. 이전 Request의 값으로 채우거나 합격 처리하지 않습니다. |

[자동 노출 값 결정](#doc-30)

<a id="doc-6"></a>

For Vendors

# 출력 조합과 스트림 설정

검토용 문서

앱이 미리보기와 RAW를 함께 요청하면 libcamera는 두 출력을 담을 설정 후보를 만듭니다. 후보가 없으면 빈 포인터(`nullptr`)가 돌아옵니다. 후보를 받아도 검증 과정에서 출력 하나가 사라지거나 포맷이 바뀔 수 있습니다.

후보가 없으면 이 조합을 중단하십시오. 후보가 있어도 `validate()` 결과가 `Invalid`면 중단합니다. `Adjusted`라면 바뀐 조합이 제품 요구를 충족하는지 판단합니다.

원래 요청을 저장하고 `CameraConfiguration`의 `validate()` 전후에 스트림 수, 포맷, 크기를 대조하십시오. 필요한 출력이 모두 남았는지 확인한 뒤 `Camera::configure()`의 반환값이 0인지 확인합니다.

RkISP1과 imx8-isi의 현재 구성에서는 처리 영상과 RAW를 동시에 받을 수 없습니다.

첫 스트림이 RAW면 `RkISP1CameraConfiguration::validate()`는 그 하나만 남깁니다. 첫 스트림이 처리 영상이면 RAW 항목을 지웁니다. `ISICameraConfiguration::validate()`는 첫 스트림의 종류에 따라 `validateRaw()`나 `validateYuv()`를 호출합니다. 이렇게 모든 스트림을 RAW 또는 처리 영상 한 종류로 맞춥니다.

이 조합이 필수라면 플랫폼 내부 코드를 살펴야 합니다. 장치에 설정을 적용하는 코드는 `PipelineHandlerRkISP1::configure()`와 `PipelineHandlerISI::configure()`입니다. 앱이 직접 호출하는 함수가 아니라 플랫폼을 수정할 때 여는 코드입니다.

검증만 바꾸면 된다고 가정하지 말고 장치가 해당 경로를 지원하는지와 설정을 적용하는 코드까지 확인해 주십시오. 후보의 항목이 둘이거나 스트림 상한 이내라는 사실만으로 원하는 조합을 지원한다고 판단해서도 안 됩니다.

[카메라 발견부터 촬영 시작까지 · 설정 검증](#d1-fig-discovery) · [후보 유무와 검사 결과에 따른 시험 분기](#d6-fig-vendor-raw-and-preview)

[스트림 후보와 경로](#doc-16)

## 영상 조합의 설정 단계와 확인 순서

판단 대상은 원하는 영상 조합이 실제 카메라 설정까지 이어지는지입니다.

센서의 원시 데이터는 ISP를 거칩니다. ISP는 색 보정 등을 적용해 이 데이터를 사용할 수 있는 영상으로 바꾸는 처리 장치입니다. 이렇게 바뀐 영상이 처리 영상이며, 미리보기는 처리 영상으로 받습니다.

RAW는 처리 영상 포맷으로 바꾸기 전의 센서 데이터로, 빨강, 초록, 파랑 픽셀이 정해진 순서로 배열된 베이어 포맷입니다.

RAW와 미리보기를 함께 받으려면 카메라가 영상을 내보낼 스트림이 각각 하나씩, 총 두 개 필요합니다.

영상 조합은 libcamera에 요청합니다. libcamera는 구조가 복잡한 카메라를 다루는 오픈 소스 라이브러리입니다.

libcamera 안에서는 파이프라인 핸들러가 장치 종류마다 다른 처리를 맡습니다. 아래에서는 줄여서 핸들러라고도 부릅니다. `rkisp1`과 `imx8-isi`는 서로 다른 핸들러이므로 같은 요청에도 결과가 다를 수 있습니다.

요청은 역할에서 시작합니다. 역할은 원하는 용도를 뜻합니다. 예를 들어 `Viewfinder`는 미리보기 역할이고 `Raw`는 RAW 역할입니다.

libcamera는 역할을 받아 설정의 후보를 만듭니다. 후보에는 스트림마다 하나씩 설정 항목이 순서대로 담기며, 각 항목은 포맷과 크기를 가집니다. 후보를 만들 수 없으면 빈 값인 `nullptr`을 돌려줍니다.

`validate()`로 후보를 검사합니다. 설정을 필요에 따라 고치고 다음 상태 가운데 하나를 알려 줍니다.

- `Valid`: 설정이 유효합니다.
- `Adjusted`: 구성할 수는 있지만 요청과 다를 수 있습니다.
- `Invalid`: 설정이 유효하지 않습니다.

마지막으로 `configure()`가 설정을 카메라에 적용합니다. 반환값이 0이면 성공이고 음수이면 실패입니다.

정상이라면 필요한 스트림이 모두 남습니다. 포맷과 크기는 제품의 허용 범위 안에 있고, `configure()`는 0을 반환합니다.

확인은 다음 순서로 합니다.

1. 원래 요청을 적습니다.
2. 후보를 받습니다.
3. `validate()`를 호출하기 전과 후의 설정을 비교합니다.
4. `configure()`의 반환값을 기록합니다.

## RkISP1·imx8-isi의 RAW·미리보기 동시 구성 제약

여기에서는 같은 카메라에서 RAW와 미리보기를 한 번에 받을 수 있는지를 판단합니다. 결론은 `rkisp1`과 `imx8-isi` 모두 이 조합을 구성할 수 없다는 것입니다.

`imx8-isi`는 항목이 두 개인 후보를 돌려줄 수 있습니다. 그러나 두 항목을 모두 RAW로 맞추거나 RAW 항목을 처리 영상 포맷으로 바꿉니다. 따라서 항목 수만 보고 동시 수신이 된다고 판단하면 안 됩니다.

### 출력 경로, ISI 파이프와 영상 포맷

`rkisp1`의 ISP에는 Main Path와 Self Path라는 출력 경로가 있습니다. Self Path는 구성에 따라 있을 수도 있고 없을 수도 있습니다.

ISI는 i.MX8 계열에서 영상 입력을 받아 크기와 포맷을 처리하는 장치입니다. 파이프는 ISI 안에서 센서 입력을 연결받는 처리 단위입니다.

후보에 항목을 더할 때는 `addConfiguration()`을 사용합니다. 아래에서는 이 방법을 직접 추가라고 부릅니다.

처리 영상의 포맷 중 YUV는 색을 밝기 하나와 색 차이 둘로, RGB는 빨강, 초록, 파랑으로 나타냅니다.

`YUYV`는 처리 영상 포맷 하나의 이름이며, 표에서 RAW 항목이 바뀌는 포맷입니다.

### 요청 순서와 추가 방식별 조정 결과

표의 왼쪽 열은 확인할 상황이며, 나머지 두 열은 각 핸들러의 결과입니다. 중괄호 안의 순서는 역할을 요청하는 순서입니다.

| 확인 항목 | `rkisp1` | `imx8-isi` |
| --- | --- | --- |
| 카메라 한 대의 스트림 상한 | Self Path가 있으면 2, 없으면 1입니다 | 파이프 수를 카메라 수로 나눈 몫과 3 가운데 작은 값입니다 |
| `{Viewfinder, Raw}` 순서로 요청 | 후보를 받지 못합니다(`nullptr`) | 센서가 YUV와 베이어를 모두 지원하면 RAW 항목이 `YUYV`로 바뀝니다 |
| `{Raw, Viewfinder}` 순서로 요청 | 후보를 받지 못합니다(`nullptr`) | 미리보기 항목의 포맷과 크기가 첫 RAW 항목에 맞춰집니다 |
| 직접 추가한 뒤 처리 영상이 첫 항목인 경우 | RAW 항목이 삭제됩니다 | RAW 항목이 `YUYV`로 바뀝니다 |
| 직접 추가한 뒤 RAW가 첫 항목인 경우 | RAW 항목 하나만 남습니다 | 뒤 항목의 포맷과 크기가 모두 RAW에 맞춰집니다 |
| 추가 제약 | 경로마다 받을 수 있는 포맷과 크기가 다릅니다 | 항목이 2개 이상이면 입력 폭이 2048로 제한됩니다 |

### 역할 요청과 직접 추가의 보드 시험

보드에서 먼저 역할 조합을 시험합니다. 각 역할의 후보를 모두 확보한 경우에만 직접 추가 시험을 할 수 있습니다. 결과가 위 표와 같으면 두 스트림을 동시에 수신할 수 없습니다.

1. `{Viewfinder, Raw}`와 `{Raw, Viewfinder}`를 각각 요청하고 후보를 받았는지 기록합니다.
2. 후보를 받았다면 항목 수, 포맷, 크기를 원래 요청과 항목별로 비교합니다.
3. 조합 요청 결과가 `nullptr`이면 역할별 후보를 확인하십시오.

역할을 요청해 받은 후보는 이미 조정됐을 수 있습니다. 다시 검증해 `Valid`가 나와도 원래 요청한 두 출력이 그대로 남았는지 직접 대조해야 합니다. 두 역할 조합의 후보 자체가 요구를 만족하더라도 `configure()`의 반환값과 두 출력을 확인합니다. 별도의 직접 추가 시험은 독립된 구성으로, 안전하게 중지하고 자원을 회수한 뒤 진행합니다.

역할 조합 요청의 결과와 관계없이 필요한 각 단일 역할로 후보를 생성하십시오. 후보 중 하나라도 `nullptr`이면 직접 추가 시험을 건너뛰십시오. 모든 후보를 확보했다면 다음 순서로 시험하십시오.

1. 한 역할의 후보를 기준으로 삼습니다.
2. 다른 역할로 따로 만든 후보의 항목을 `addConfiguration()`으로 추가합니다. 처리 영상이 첫 항목인 순서와 RAW가 첫 항목인 순서를 모두 시험합니다.
3. `validate()` 전후의 항목 수, 포맷, 크기와 반환된 상태를 기록합니다.
4. 결과가 제품 요구를 충족하면 `configure()`를 호출하고 반환값을 기록합니다.

수정하지 않은 후보도 `validate()`로 확인하십시오. 카메라 상태 검사를 통과한 뒤 `configure()`가 다시 검증하면 `Valid` 외의 결과는 `-EINVAL`로 거절됩니다. · [직접 추가한 항목의 재검증](#d16-dev-configure-revalidation)

### <a id="d6-fig-vendor-raw-and-preview"></a>후보 유무와 검사 결과에 따른 시험 분기

역할 조합 요청이 실패하더라도 각 역할의 후보가 있으면 한 후보에 다른 후보의 항목을 직접 추가해 두 순서로 시험할 수 있습니다. 아래 그림은 이 과정을 설명합니다.

`validate()` 결과가 `Invalid`이거나 요구를 충족하지 못하면 해당 구성의 시험을 중단합니다.

```mermaid
flowchart TB
  v1["시험 담당자 · 두 순서의 역할 조합을 요청합니다"]
  v2["시험 담당자 · 후보검증 원요청 충족 configure()"]
  v3["시험 담당자 · 두 단일 후보가 있을 때만 직접 추가합니다"]
  v4["시험 담당자 · 구성마다 validate#40;#41;를 호출하고 비교합니다"]
  v5["시험 담당자 · configure#40;#41;를 호출합니다"]
  v6["시험 담당자 · 해당 구성의 시험을 중단합니다"]
  v1 -->|"후보 있음"| v2
  v1 -->|"nullptr"| v3
  v2 -->|"비교 기록 후"| v3
  v3 -->|"두 순서 각각"| v4
  v4 -->|"요구 충족"| v5
  v4 -->|"Invalid 또는 요구 미충족"| v6
  v5 -->|"반환값이 0이 아님"| v6
```

### 동시 수신의 필수 여부에 따른 대응

동시 수신이 필수라면 이 두 구성으로는 요구를 충족할 수 없습니다.

필수가 아니라면 미리보기 구성과 RAW 구성을 번갈아 설정하는 방안을 검토할 수 있습니다. 이때 전환 시간과 화면이 끊기는 정도는 보드에서 측정해야 합니다.

### imx8-isi의 스트림 상한·센서 출력 예외

표의 두 항목 결과는 스트림 상한이 2 이상일 때의 결과입니다. 상한이 1이면 역할 두 개의 요청은 `nullptr`이 되고, 직접 추가한 둘째 항목은 잘립니다.

다음 경우도 확인해야 합니다.

- 센서가 RAW만 출력하면 미리보기 역할의 후보도 RAW가 됩니다.
- 센서에 지원되는 베이어 포맷이 없으면 RAW 역할의 요청은 `nullptr`이 됩니다.
- 처리 영상이 첫 항목인데 센서가 호환되는 YUV/RGB 출력을 만들 수 없으면 `Invalid`가 됩니다.
- 제한된 폭 안에서 알맞은 센서 크기를 찾지 못해도 `Invalid`가 됩니다.

## 보드 구성별 카메라당 스트림 상한

대상 보드의 카메라 한 대가 받을 수 있는 최대 스트림 수를 확인합니다.

상한은 플랫폼 이름만으로 정해지지 않으므로 보드의 구성을 먼저 확인해야 합니다. 플랫폼은 카메라를 사용하는 칩, 보드, 드라이버를 묶어 가리키는 말입니다. 드라이버는 하드웨어를 제어하는 소프트웨어입니다.

### Self Path 유무에 따른 RkISP1 상한

커널은 운영체제의 중심 부분입니다. 커널은 카메라를 이루는 장치들의 연결 관계를 미디어 그래프로 제공합니다.

`rkisp1`은 이 그래프에 `rkisp1_selfpath` 항목이 있는지를 봅니다. 있으면 상한이 2이고, 없으면 1입니다.

### 파이프·카메라 수에 따른 imx8-isi 배정

`imx8-isi`는 파이프 수를 카메라 수로 정수 나눗셈하며 소수점 아래는 버립니다. 그 값과 3 가운데 작은 값을 카메라마다 배정합니다.

아래 표에서 왼쪽 두 열의 가정을 적용하면 셋째 열의 상한이 나옵니다. 마지막 열은 그 상한이 뜻하는 바를 설명합니다. 숫자는 계산 방식을 보여 주기 위한 가정이며 특정 칩의 사양이 아닙니다.

표의 매칭은 핸들러가 맡을 장치를 찾아 카메라를 구성해 보는 단계입니다.

| 파이프 수 | 카메라 수 | 카메라 한 대의 상한 | 해석 |
| --- | --- | --- | --- |
| 2 | 1 | 2 | 한 카메라가 두 개를 모두 씁니다 |
| 2 | 2 | 1 | 카메라마다 스트림 하나만 받습니다 |
| 8 | 1 | 3 | 파이프가 남아도 3을 넘지 않습니다 |
| 8 | 3 | 2 | 6개를 배정하고 2개는 어느 카메라에도 배정하지 않습니다 |
| 2 | 3 | 없음 | 카메라가 파이프보다 많아 장치 매칭이 실패합니다 |

### 개수 판정의 범위와 다중 카메라 재확인

보드의 Self Path 유무, 파이프 수, 카메라 수를 확인해 위 규칙에 넣습니다.

필요한 스트림 수가 상한보다 많으면 그 조합은 개수 조건을 통과하지 못합니다. 상한 이내라는 결과는 개수 조건을 통과했다는 뜻일 뿐입니다. 크기와 포맷 때문에 구성이 거절될 수 있습니다.

`imx8-isi`에서는 카메라를 추가하면 기존 카메라의 상한이 줄 수 있습니다. 따라서 카메라 한 대로 시험해 통과한 조합은 카메라 두 대를 장착한 제품에서 다시 확인해야 합니다.

이 상한들은 두 핸들러의 규칙이며 libcamera 전체의 한계가 아닙니다.

## Raspberry Pi의 RAW·처리 영상 혼합

Raspberry Pi에서 RAW 항목과 처리 영상 항목을 직접 함께 넣었을 때의 결과를 확인합니다.

Raspberry Pi의 카메라 플랫폼은 영상 처리 하드웨어에 따라 VC4 계열과 PiSP로 나뉩니다. VC4는 일부 모델에 들어 있는 브로드컴 영상 처리 하드웨어 계열입니다. PiSP는 Raspberry Pi 5에 쓰이는 영상 처리 하드웨어입니다.

Raspberry Pi 핸들러는 RAW 항목 하나와 처리 영상 항목 하나를 직접 추가했을 때, 두 종류를 섞었다는 이유로 항목을 지우지 않습니다. `rkisp1`은 같은 입력에서 한쪽을 지웁니다. 따라서 플랫폼을 바꾸면 남는 스트림 수가 달라집니다.

아래 표의 왼쪽 열은 확인할 상황이며, 나머지 두 열은 플랫폼별 처리입니다. `Adjusted`와 `Invalid`는 `validate()`가 알려 주는 상태입니다.

| 확인 항목 | `rkisp1` | Raspberry Pi (VC4, PiSP) |
| --- | --- | --- |
| RAW 1개와 처리 영상 1개 | 첫 항목의 종류에 맞춰 다른 종류를 지웁니다 | 개수 검사를 통과하고 두 항목을 나누어 다룹니다 |
| 개수 초과 | 뒤 항목을 잘라 `Adjusted`로 만듭니다 | RAW가 2개 이상이거나 처리 영상이 3개 이상이면 `Invalid`입니다 |
| RAW의 크기와 포맷 | 처리 영상이 첫 항목이면 RAW 항목이 남지 않습니다 | 센서 포맷에 맞춰 바뀔 수 있습니다 |

### 혼합 설정의 요청·결과 비교

대상 보드에서 RAW와 처리 영상을 직접 추가합니다. 그다음 `validate()` 상태와 항목별 포맷 및 크기를 기록합니다. 기록한 결과는 원래 요청과 항목별로 비교합니다.

### VC4·PiSP의 RAW 조정과 실패 조건

개수 검사 통과가 구성 성공을 뜻하지는 않습니다. 센서 설정이 맞지 않거나 장치의 포맷 시험이 실패하면 `Invalid`가 됩니다. 처리 영상의 크기와 포맷도 조정될 수 있습니다.

VC4와 PiSP는 RAW의 포맷을 서로 다르게 고칩니다. PiSP는 RAW를 16비트 계열 포맷으로 바꿉니다.

고객 요구서에는 RAW의 비트 깊이와 패킹이 적혀 있을 수 있습니다. 비트 깊이는 픽셀 값 하나를 나타내는 비트 수입니다. 패킹은 픽셀 값을 메모리에 담는 방식입니다. 요구서에 이 두 가지가 적혀 있다면 `validate()` 뒤의 값과 비교해야 합니다.

## 개수의 의미와 적용 중단 판단

결과를 받아들일지 적용을 중단할지 결정합니다.

### 역할·스트림 설정·버퍼·Request 수

"두 개"나 "네 개"라는 말은 무엇을 세는지에 따라 뜻이 달라집니다.

`Request`는 버퍼와 제어 값을 담아 카메라의 큐에 넣는 작업 단위입니다.

| 값 | 세는 대상 | 가정한 제품에서의 예 |
| --- | --- | --- |
| 역할 수 | 처음에 원하는 용도 | 미리보기와 RAW, 2개입니다 |
| 스트림 설정 수 | 조정을 거친 뒤 남은 출력 | 1개로 줄 수 있습니다 |
| 버퍼 수(`bufferCount`) | 스트림 하나에 쓸 버퍼 | `rkisp1`은 최소 4개입니다 |
| Request 수 | 캡처를 위해 큐에 넣는 `Request` | 앱이 정합니다 |

버퍼가 4개라고 해서 스트림을 4개 받을 수 있는 것은 아닙니다. `Request`를 여러 개 넣어도 스트림은 늘지 않습니다.

### validate 결과 비교와 configure 재검증

`validate()`가 `Adjusted`를 반환하면 바뀐 항목을 원래 요청과 비교해 제품 요구를 충족하는지 판단합니다.

### 재검사의 설정 조정과 Adjusted 반환

첫 검사에서 `Adjusted`가 나온 설정은 조정을 수용할 수 있으며, `Adjusted` 자체가 영구 실패를 뜻하지는 않습니다.

앱이 첫 조정을 받아들였더라도 `configure()`의 재검사에서 다시 `Adjusted`가 나오면 `configure()`는 `-EINVAL`을 반환합니다. 이때 거절된 것은 스트림 설정입니다. 아직 촬영용 Request를 제출하는 단계에 이르지 않았습니다. `Valid`가 나오면 설정 적용을 시도할 수 있지만 실제 적용 결과는 반환값으로 확인해야 합니다.

`configure()`가 실패하면 먼저 같은 호출의 반환값과 Camera 로그를 함께 확인하십시오. 설정을 다시 검증하기 전에 카메라 연결과 사용 상태부터 검사합니다.

이 검사에서 `-ENODEV`가 반환되면 연결이 끊긴 것입니다. 이전 카메라 객체로 재시도하지 말고 다시 연결된 카메라를 찾아 `acquire()`로 사용권을 얻으십시오.

`-EACCES`와 함께 `state trying configure() requiring state between`이 보이면 로그의 현재 상태를 확인하십시오. 사용권을 얻은 직후(`Acquired`)나 설정을 마친 상태(`Configured`)에서만 설정할 수 있습니다. 촬영 중이라면 `stop()`이 성공해 `Configured`로 돌아온 뒤 재시도하십시오. 상태 검사에서 거절됐다면 스트림 설정은 아직 재검증하지 않았습니다. 로그가 없다는 이유만으로 실패 단계를 단정하지 마십시오.

`-EINVAL`만으로 실패 단계를 단정하지 마십시오. 같은 호출의 Camera 로그에서 `Can't configure camera with invalid configuration`이 보이면 재검사에서 거절된 것입니다. `configuring streams:`까지 나왔다면 재검사를 통과했으므로 이어지는 핸들러 로그를 확인합니다.

재검사에서 거절됐다면 아직 장치 설정을 시작하지 않았습니다. 요청한 출력과 조정된 값을 다시 비교하십시오. 반면 핸들러가 설정 도중 실패했다면 이전 상태로 돌아갔다고 가정하지 마십시오. 예를 들어 imx8-isi는 영상 경로의 연결(미디어 링크)을 먼저 켜고 센서 포맷을 설정합니다. 포맷 설정이 실패해도 링크는 켜져 있을 수 있습니다.

촬영을 멈춘 상태에서 실패한 호출을 로그로 찾고, 그 전에 바꾼 링크와 포맷을 장치에서 다시 읽으십시오. 의도한 경로와 다르면 원인을 확인해 바로잡은 뒤 설정을 다시 검증합니다. `configure()`가 0을 반환하고 필요한 출력이 모두 남았을 때만 그 설정으로 촬영을 준비하십시오.

```mermaid
flowchart TB
  v1["Camera · validate 호출"]
  v2["설정 · Adjusted 반환"]
  v1 -->|"검사에서 조정이 발생한 경우"| v2
```

### 스트림 결과와 configure 실패의 중단 기준

제품에서는 다음 중 하나라도 해당하면 작업을 중단하기를 권합니다.

1. 후보를 받지 못했거나 상태가 `Invalid`입니다.
2. 스트림 설정 수가 필요한 수보다 적습니다.
3. RAW여야 하는 항목이 처리 영상 포맷으로 바뀌었거나, 처리 영상 포맷이어야 하는 항목이 RAW가 되었습니다.
4. 크기나 포맷이 제품의 허용 범위를 벗어났습니다.
5. `configure()`가 0이 아닌 값을 반환합니다.

버퍼 수만 늘어난 경우처럼 허용할 수 있는 조정도 있습니다. 따라서 상태 값 하나로 판단하지 말고 원래 요청과 결과를 항목별로 비교합니다.

다음으로 보드의 상한을 확인하고, 위 다섯 조건에 제품의 허용 크기와 포맷을 채워 넣습니다.

### --strict-formats 검사의 한계

`cam`은 libcamera의 검증 도구입니다. 이 도구의 `--strict-formats` 옵션은 `validate()`가 설정을 조정하면 진행을 막습니다.

그러나 후보를 만드는 단계에서 이미 바뀐 값은 잡아내지 못할 수 있습니다. 따라서 이 옵션에만 기대어서는 안 됩니다.

## <a id="d6-vendor-gst-test"></a>GStreamer 출력 조합과 재협상 시험

카메라는 camera-name, 용도는 각 소스 패드의 stream-role, 출력 조건은 패드 뒤의 caps 필터에서 지정합니다. 추가 출력은 src\_%u 요청 패드를 사용합니다. 패드마다 포맷, width, height, colorimetry, framerate를 적고, 프레임 속도는 모든 패드에 같은 값을 지정하세요.

시험 전에 제품이 허용할 조정 범위를 정합니다. 수락 조회나 호출 여부가 아니라 패드별 실제 caps와 연속된 프레임 도착으로 판정합니다. 변경 시험에서는 사용하는 변경 방식이 실제로 재협상을 일으키는지도 확인하세요.

| 시험 | 합격 기준 | 실패 시 대처 |
| --- | --- | --- |
| 최초 출력 조합 | 모든 패드에 허용한 caps의 영상이 계속 도착 | 버스 오류를 기록하되 오류 없이 프로세스가 중단되었는지도 확인하고, 출력을 하나씩 줄여 원인 조합과 validate 뒤 설정 수가 유지되는지 확인 |
| 조정 발생 조건 | 조정 메시지 뒤 실제 caps가 허용 범위 안 | 범위를 벗어나면 조합을 미지원으로 처리하거나 요청값 수정 |
| 실행 중 변경 | 모든 패드에 새 조건이 반영되고 영상 재개 | 파이프라인을 내린 뒤 검증한 조합으로 다시 구성 |
| 거절할 caps로 변경 | 제품이 오류나 영상 중단을 감지하고 복구 | 정한 대기 시간을 넘기면 파이프라인 재생성 |

[GStreamer 재협상](#doc-31)

<a id="doc-7"></a>

For Vendors

# 외부 버퍼와 Fence

검토용 문서

화면 장치가 읽던 영상 메모리(버퍼)를 카메라에 넘길 때는 이전 작업의 종료를 알리는 신호(Fence)를 기다려야 합니다. 촬영 한 건을 묶은 Request에 버퍼 두 개를 넣었는데 한쪽 신호만 오고 시간이 만료되면 Request는 취소됩니다. 이때 회수할 Fence는 버퍼마다 다릅니다.

앱은 외부 버퍼를 제공하거나 `FrameBufferAllocator`를 사용할 수 있습니다. 영상의 각 메모리 구획(플레인)을 가리키는 파일 디스크립터(fd), 시작 위치(offset), 길이(length)를 장치의 영상 형식과 대조하십시오. 플레인 수만으로는 판정할 수 없습니다. 핸들러가 조정한 개수와 실제 확보한 수량도 비교합니다. UVC에서는 드라이버가 요청보다 적게 할당하면 `-ENOMEM`으로 실패합니다.

`Request::addBuffer()`가 0을 반환하고 Fence가 유효할 때만 Fence의 책임이 버퍼로 옮겨집니다. Fence를 이름 있는 변수로 전달하고 반환값과 변수의 상태를 확인해 주십시오.

300ms 상한은 Fence 신호 대기에만 적용됩니다. 촬영이나 완료 통지까지 걸리는 시간은 별개입니다. 시간이 만료되면 Request 완료 뒤 버퍼마다 `releaseFence()`로 남은 Fence를 확인합니다. 앞선 사용이 끝나기 전에 다시 등록하려면 회수한 유효한 Fence도 함께 넘깁니다. 앱이 메모리에 직접 쓰려면 버퍼를 돌려받고 앞선 사용이 끝났는지 확인해야 합니다.

[카메라 발견부터 촬영 시작까지 · 촬영 시작](#d1-fig-discovery) · [큐 등록에 필요한 버퍼 확보와 스트림 시작](#d7-fig-vendor-first-frame)

[버퍼 할당과 등록](#doc-19) · [Fence 대기와 회수](#doc-20)

## 첫 프레임 대기의 성립 조건과 버퍼 책임

이 절은 설정에 성공한 뒤 첫 프레임을 기다릴 수 있는 조건과 버퍼를 맡을 책임자를 설명합니다. 프레임은 촬영한 영상 한 장입니다.

### 스트림 설정값과 버퍼 메모리의 구분

앱은 먼저 스트림의 해상도와 픽셀 포맷을 설정합니다.

설정에 성공하면 포맷과 크기, 버퍼 개수가 정해집니다. 영상을 담을 메모리까지 장치에 전달된 것은 아니므로 설정에 성공해도 첫 프레임이 도착하지 않을 수 있습니다.

`StreamConfiguration`은 버퍼 수(`bufferCount`), 행 간 바이트 간격(`stride`), 프레임 크기(`frameSize`)를 담습니다.

실제 메모리는 별도의 `FrameBuffer`가 가리키며, 영상 데이터를 나눈 각 플레인에는 메모리 번호 fd, 시작 위치 오프셋, 구간 길이 length가 있습니다.

### UVC의 슬롯 준비, 스트림 시작, 큐 등록

UVC 카메라는 `UVC Handler`가 맡습니다. 핸들러는 장치 종류에 맞는 처리를 담당하는 libcamera의 구성 요소이며, libcamera는 카메라를 다루는 라이브러리입니다.

첫 프레임을 기다리려면 다음 세 단계가 차례로 성공해야 합니다.

1. 가져오기 슬롯을 준비합니다. 가져오기는 이미 있는 버퍼를 장치가 받아 쓰게 하는 작업이고, 슬롯은 그 버퍼가 들어갈 자리입니다.
2. 스트림을 시작합니다. 영상 데이터를 주고받는 영상 장치가 동작을 시작하는 단계입니다.
3. 큐 등록을 합니다. 확보해 둔 버퍼의 `fd`를 장치에 전달하고, 해당 버퍼에 영상이 채워질 차례를 기다리는 단계입니다.

`FrameBufferAllocator`는 앱이 버퍼를 만들 때 쓸 수 있는 선택적 할당기입니다. 이 할당기로 만든 버퍼를 사용해도 UVC는 시작할 때 `DMABUF`용 슬롯을 개수만큼 준비할 뿐입니다. `DMABUF`는 `fd`로 공유하는 메모리를 장치가 받아 쓰는 방식입니다. 각 버퍼의 `fd`는 큐 등록 때 전달됩니다. 따라서 할당과 시작이 성공해도 버퍼 자체의 문제는 큐 등록에서 드러날 수 있습니다.

### <a id="d7-fig-vendor-first-frame"></a>큐 등록에 필요한 버퍼 확보와 스트림 시작

버퍼 확보와 스트림 시작이 모두 갖춰진 뒤 큐 등록까지 성공해야 첫 프레임을 기다릴 수 있습니다.

버퍼를 확보하고 가져오기 슬롯을 준비한 뒤 스트림 시작에 성공해야 합니다. 그 뒤 fd 전달과 큐 등록까지 성공해야 첫 프레임을 기다릴 수 있습니다.

```mermaid
flowchart TB
  v1["앱 · 설정 적용"]
  v2["버퍼 공급자 · 버퍼 확보"]
  v3["UVC 핸들러 · 가져오기 슬롯 준비"]
  v4["영상 장치 · 스트림 시작"]
  v5["UVC 핸들러 · fd 전달과 큐 등록"]
  v1 -->|"포맷 확정"| v2
  v1 -->|"설정 성공"| v3
  v3 -->|"성공"| v4
  v4 -->|"성공"| v5
  v2 -->|"버퍼 필요"| v5
```

### 단계별 반환값과 오류 로그

Request는 영상 캡처에 사용할 버퍼와 제어 값을 담은 작업 단위입니다. 앱은 `Camera::queueRequest`로 Request를 넣습니다. 이 호출은 Request를 핸들러에 넘기고 바로 반환하므로 0을 반환해도 장치 큐에 등록되었다는 뜻은 아닙니다.

공급사에는 할당, 가져오기, 시작, 큐 등록의 반환값과 오류 로그를 요청합니다. 각 단계가 성공해야 첫 프레임을 기다릴 수 있습니다. 실패한 기록이 있으면 어느 단계에서 실패했는지를 구분합니다.

### 버퍼의 공급, 삭제, 회수 주체

공급사와는 다음 세 가지를 먼저 정합니다.

1. 버퍼 공급자를 정합니다. 앱은 외부 장치나 외부 할당기의 버퍼를 제공할 수 있습니다. 버퍼를 구할 방법이 없을 때는 `FrameBufferAllocator`를 선택할 수 있습니다.
2. 삭제 주체를 정합니다. 할당기가 만든 버퍼는 앱이 소유합니다. 큐에 등록되어 아직 완료되지 않은 버퍼는 삭제하지 않아야 합니다. 할당기의 해제 함수 `free`는 버퍼가 사용 중인지 검사하지 않으므로 앱이 직접 확인해야 합니다.
3. 외부 버퍼의 회수 주체를 정합니다. 이 내용은 공급 측 계약에 명시해야 합니다.

## 장치가 수용할 수 있는 플레인 배치

외부 버퍼를 받으면 공급사가 넘긴 플레인 배치와 장치 포맷이 요구하는 플레인 수를 함께 확인합니다. 예를 들어 버퍼가 두 플레인이고 장치가 하나를 요구하면 첫 offset은 0, 두 번째는 첫 length여야 하며 두 fd가 같은 메모리를 가리켜야 합니다. 장치도 두 플레인을 요구하면 큐에 fd만 전달되고 offset은 빠지므로 두 번째 시작 위치를 따로 확인합니다.

### 첫 오프셋, 누적 길이, 공유 메모리의 연속성 조건

여러 플레인은 같은 `fd`를 쓰면서 `offset`으로 위치를 나눌 수 있습니다. `FrameBuffer`의 플레인은 픽셀 포맷의 색 성분에 대응합니다. 장치 포맷이 요구하는 V4L2 플레인 수는 이와 다를 수 있습니다. V4L2는 Linux에서 프로그램이 영상 장치를 다루는 인터페이스입니다.

아래 표는 밝기 성분 Plane(0)과 색 차이 성분 Plane(1)을 가진 640×480 영상의 단순화한 예시입니다. `offset`은 시작 위치, `length`는 길이이며, 끝 위치는 둘을 더한 값입니다. 단위는 바이트입니다.

| 배치 | 플레인 | `fd` | `offset` | `length` | 끝 위치 |
| --- | --- | --- | --- | --- | --- |
| 붙은 배치 | 0 | 10 | 0 | 307200 | 307200 |
| 붙은 배치 | 1 | 10 | 307200 | 153600 | 460800 |
| 틈이 있는 배치 | 0 | 10 | 0 | 307200 | 307200 |
| 틈이 있는 배치 | 1 | 10 | 311296 | 153600 | 464896 |

연속 배치의 첫 offset은 0입니다. 이후 각 offset은 앞선 length의 합과 같아야 합니다. fd는 모두 같거나 같은 메모리 객체를 가리키는 동일한 inode를 가져야 합니다.

붙은 배치는 이 조건을 만족하지만 틈이 있는 배치는 4096 바이트가 비어 있어 비연속입니다. 판정은 버퍼에 저장되며 비연속이라는 이유만으로 생성이 실패하지는 않습니다.

### 같은 fd 안의 플레인과 틈의 메모리 위치

연결선은 처리 순서나 시간 순서가 아니라 같은 fd 10 안에서의 메모리 위치 순서를 나타냅니다. 플레인 1은 464896에서 끝납니다. 이 값들은 설명용 예시이며 실제 장치에서 측정한 값은 아닙니다.

```mermaid
flowchart TB
  v1["플레인 0 · 오프셋 0"]
  v2["틈 · 오프셋 307200"]
  v3["플레인 1 · 오프셋 311296"]
  v1 -->|"메모리에서 인접"| v2
  v2 -->|"메모리에서 인접"| v3
```

### V4L2 플레인 수에 따른 검사와 오프셋 전달 한계

그다음 결과는 장치 포맷의 V4L2 플레인 수에 따라 달라집니다.

- 장치 포맷의 플레인이 하나이면, 틈이 있는 두 플레인 버퍼는 큐 검사에서 `-EINVAL`(잘못된 값이나 요청을 알리는 오류)로 거절됩니다.
- 장치 포맷의 플레인이 둘이면, 개수가 같으므로 연속성 검사를 거치지 않습니다. 그러나 큐 등록 코드는 장치에 `fd`만 넣고 `offset`은 전달하지 않습니다.

검사를 통과해도 두 번째 플레인의 위치를 드라이버가 올바르게 해석했는지는 별도로 확인하십시오. · [플레인 연속성 판정 코드](#d19-dev-offset-contiguity)

### 공급사의 플레인 값과 오프셋 지원 확인

공급사에는 다음 세 가지를 확인해 달라고 요청합니다.

1. 플레인별 `fd`, `offset`, `length`의 실제 값
2. 장치 포맷의 플레인 수
3. 0이 아닌 `offset`의 지원 여부

장치 포맷의 플레인이 하나인데 버퍼에 틈이 있으면 큐 등록이 거절됩니다. 플레인이 둘이면 0이 아닌 `offset`의 지원 여부까지 확인한 뒤에 판단합니다.

## 핸들러별 버퍼 요청 개수의 처리

이 절은 요청한 버퍼 개수가 그대로 쓰이는지를 판단하는 기준을 설명합니다. 결과는 카메라를 맡는 핸들러에 따라 다릅니다.

### RkISP1의 최소 4개 조건

숫자 4는 모든 카메라에 적용되는 최소값이 아닙니다. 이 값은 RkISP1의 `kRkISP1MinBufferCount`입니다. RkISP1은 Rockchip의 일부 칩에 들어가는 영상 처리 장치와 그 드라이버의 이름입니다.

RkISP1 경로는 처리 설정값을 담는 매개변수 버퍼와 영상 통계를 담는 통계 버퍼를 내부에서 씁니다. 이 두 버퍼의 쌍이 4개 있어야 프레임 누락 없이 원활하게 동작한다는 설명이 코드에 붙어 있습니다.

RkISP1에 3개를 요청하면 설정 검증은 그대로는 유효하다고 인정하지 않고, 조정할 때 4로 올립니다. 4개나 5개는 이 조건으로 조정하지 않습니다. 기본 설정을 생성할 때에도 4를 넣습니다.

### UVC의 요청 개수와 드라이버 확보 수

UVC 경로에서는 스트림 설정을 검증할 때 `bufferCount`를 4로 다시 정합니다. 스트림 시작과 프레임 버퍼 내보내기에는 검증 및 적용된 스트림 설정값을 사용합니다. 이 값과 드라이버가 실제로 확보한 버퍼 수는 구분해야 합니다. 장치에 버퍼 자리를 요청했을 때의 결과는 다음과 같습니다.

- 드라이버가 요청보다 적게 확보하면 `-ENOMEM`(버퍼나 메모리를 확보하지 못했다는 오류)으로 실패합니다.
- 드라이버가 요청보다 많이 확보하면 통과합니다.

가져오기에 성공하면 버퍼 번호와 메모리의 연결을 기록할 자리는 요청한 개수만큼 만들어집니다.

### 공급사의 개수 지원 범위 대조

공급사에는 지원하는 최소 개수와 최대 개수, 실제 확보 수를 확인해 달라고 요청합니다. 확보 수가 요청보다 적으면 `-ENOMEM` 실패가 발생하므로 요청 개수를 공급사의 지원 범위와 대조합니다.

## 완료 버퍼의 영상과 메타데이터 사용 조건

이 절은 완료된 버퍼의 영상과 부가 정보를 사용해도 되는지를 판단하는 기준을 설명합니다. 완료 알림을 받았다고 해서 둘 다 사용할 수 있는 것은 아닙니다.

### status별 유효 필드와 영상 처리

버퍼에는 영상과 함께 완료 정보인 메타데이터가 있습니다. `status`는 완료 상태, `sequence`는 프레임 순번, `timestamp`는 촬영 시각입니다. `bytesused`는 플레인에서 데이터가 차지한 바이트 수입니다.

`status`를 가장 먼저 확인합니다. 아래 표에서 첫 열의 상태에 따라 둘째 열의 값만 믿을 수 있고, 셋째 열은 영상의 처리 방법입니다.

| `status` | 사용할 수 있는 값 | 영상 처리 |
| --- | --- | --- |
| `FrameSuccess` | 모든 필드 | 사용할 수 있습니다. |
| `FrameError` | `status`, `sequence`, `timestamp` | 정상 영상으로 취급하지 않습니다. |
| `FrameCancelled` | `status` | 사용하지 않습니다. |
| `FrameStartup` | 모든 필드 | 소비하지 않도록 권고합니다. |

### Request 완료와 버퍼 성공의 구분

정상 영상의 버퍼는 `status`가 `FrameSuccess`입니다. 다른 상태이면 표의 처리 방법을 따릅니다.

Request가 완료되었다는 통지만으로 버퍼가 성공적으로 처리되었다고 판단하지 않도록 공급사와 앱 담당자에게 확인합니다.

### 촬영 시각의 유효성, 수명, bytesused 범위

`SensorTimestamp`는 Request의 메타데이터에 담기는 촬영 시각입니다. UVC는 `status`를 확인하지 않고 버퍼의 `timestamp`를 이 항목에 채웁니다. 따라서 값이 있어도 유효하다고 판단하지 말고, 버퍼의 `status`를 먼저 확인한 뒤에 사용합니다.

버퍼 메타데이터는 버퍼 완료 시점부터 유효합니다. 버퍼를 새 Request에 다시 사용하거나 삭제하면 더는 유효하지 않습니다.

`bytesused`에는 영상의 각 줄에 덧붙는 여백 바이트(줄 패딩)가 포함됩니다. 압축 포맷에서는 이 값이 프레임마다 달라질 수 있습니다.

## 실패 뒤의 잔존 상태와 버퍼 회수 책임

이 절은 실패 지점별로 무엇이 남는지와 누가 언제 버퍼를 회수해야 하는지를 설명합니다. 지점마다 남는 상태가 다르므로 책임도 지점별로 정합니다.

### 캐시, 큐 기록, 통지의 실패 지점별 책임

캐시는 장치의 버퍼 번호(인덱스)와 메모리의 연결, 그리고 사용 여부를 기록한 것입니다. `memoryType_`은 장치 객체가 기억하는 메모리 방식 값입니다. 큐 기록은 장치 큐에 들어간 버퍼의 목록입니다.

`VIDIOC_QBUF`는 드라이버에 버퍼를 큐에 넣도록 요청하는 호출이고, `queueBuffer`는 이 호출로 버퍼 하나를 등록하는 함수입니다. `streamOff`는 장치의 스트림을 정지합니다. Request 완료 통지는 `requestCompleted`이며, 취소된 버퍼의 상태는 `FrameCancelled`입니다.

| 실패 지점 | UVC에서 남는 상태 | 확인할 책임 |
| --- | --- | --- |
| 가져오기: 기존 캐시 있음 | 기존 캐시와 `memoryType_`이 그대로 남습니다. | 기존 캐시를 만든 쪽이 해제해야 합니다. |
| 가져오기: 개수 요청 실패 | 캐시는 없고 `memoryType_`은 `DMABUF`입니다. | 재시도 조건을 정해야 합니다. |
| 스트림 시작 실패 | 캐시를 해제하며 `memoryType_`은 되돌리지 않습니다. | 해제 요청의 실패 여부를 확인해야 합니다. |
| 큐 등록 실패 (플레인 검사의 `-EINVAL`, `VIDIOC_QBUF` 오류 등) | `queueBuffer`가 음수를 반환합니다. 캐시에서 잡은 인덱스는 반환되고 캐시는 유지됩니다. 공통 처리 코드가 Request를 취소합니다. | 앱은 `requestCompleted`를 받은 뒤에 버퍼를 회수해야 합니다. |
| 스트림 정지 실패 | 캐시는 해제되지만 큐에 남은 버퍼가 있으면 큐 기록이 남습니다. 남은 버퍼의 `FrameCancelled` 완료 통지는 `streamOff`에서 발생하지 않습니다. | 완료 통지에 의존하지 않는 버퍼 회수 조건과 장치를 다시 열지 등의 복구 절차를 정해야 합니다. 장치를 다시 열면 복구된다고 전제해서는 안 됩니다. |

### 가져오기, 시작, 큐 등록, 정지의 실패별 잔존 상태

네 갈래는 서로 다른 실패이며 순서대로 일어나는 단계가 아닙니다.

```mermaid
flowchart TB
  v1["UVC 버퍼 수명주기 · 실패 지점 판별"]
  v2["UVC 버퍼 수명주기 · 해제 호출 없이 반환, 기존 캐시나 DMABUF 잔존"]
  v3["UVC 버퍼 수명주기 · 캐시 해제와 방식 유지"]
  v4["UVC 버퍼 수명주기 · 인덱스 반환과 캐시 유지"]
  v5["UVC 버퍼 수명주기 · 캐시 해제, 큐 기록 잔존, 취소 통지 없음"]
  v1 -->|"가져오기"| v2
  v1 -->|"시작"| v3
  v1 -->|"큐 등록"| v4
  v1 -->|"정지"| v5
```

### 큐 등록 실패의 버퍼 및 Request 완료 통지

큐 등록 실패는 `Camera::queueRequest`의 반환값으로 알 수 없습니다. 핸들러가 Request를 장치에 넣다가 오류를 반환하면, 모든 핸들러가 함께 쓰는 공통 처리 코드가 Request를 취소하고 다음 순서로 통지합니다.

1. 아직 완료되지 않은 버퍼를 취소 상태로 바꾸고, 버퍼마다 버퍼 완료 통지인 `bufferCompleted`를 보냅니다.
2. Request의 상태를 `RequestCancelled`로 정합니다.
3. 앞서 넣은 Request가 모두 끝난 뒤에 `requestCompleted`를 보냅니다. Request 완료는 넣은 순서대로 전달되기 때문입니다.

따라서 버퍼 완료 통지를 먼저 받았더라도, 해당 Request의 `requestCompleted`를 받을 때까지는 Request와 버퍼를 유지합니다. 앞 Request가 남아 있으면 그만큼 통지가 늦어집니다.

### streamOff의 취소 범위와 정지 실패의 복구 한계

큐 등록 실패의 취소는 `streamOff`의 취소와 다릅니다. 큐 등록이 실패하면 스트림을 정지하지 않아도 공통 처리 코드가 해당 Request를 취소하지만, `streamOff`는 정지할 때 장치 큐에 이미 등록된 버퍼를 직접 취소합니다.

UVC는 `streamOff`의 결과를 확인하거나 기록하지 않습니다. 따라서 카메라를 정지하는 `Camera::stop`이 0을 반환해도 장치가 정상적으로 정지했다고 판단하기에는 부족합니다.

또한 `Camera::stop`은 반환하기 전에 남은 Request가 없어야 한다는 검사를 합니다. Request가 남으면 정상적으로 반환하지 못할 수 있습니다.

장치를 다시 여는 것은 효과가 보장된 복구 수단이 아닙니다. 따라서 인수 절차에서는 다시 열기만으로 복구된다고 간주하지 않습니다.

## 인수 판단에 필요한 실제 장치 기록

이 절은 인수를 판단하기 위해 공급사에서 받을 기록을 설명합니다. 코드의 동작을 아는 것과 실제 장치에서 결과를 확인하는 것은 구분해야 합니다.

다음 값을 실제 장치의 기록으로 요청합니다.

1. 플레인별 `fd`, `offset`, `length`와 장치 포맷의 플레인 수
2. 설정에 요청한 `bufferCount`, 조정된 개수, 드라이버의 확보 수
3. 할당, 가져오기, 시작, 큐 등록, 정지의 반환값과 오류 로그
4. 완료 버퍼의 `status`, `sequence`, `timestamp`, `bytesused`

실패 기록이 있으면 실패 지점을 구분하고 앞서 정한 회수 책임을 적용합니다. 큐 등록이 실패한 경우 버퍼는 Request 완료 통지인 `requestCompleted`를 받은 뒤에 회수합니다.

시험 결과가 건너뜀(SKIP)으로 표시되면 성공도 실패도 아닙니다. 건너뛴 시험은 어느 동작의 검증 근거로도 사용하지 않습니다.

## <a id="d7-vendor-fence-responsibility"></a>Fence의 의미와 결과별 책임

Fence를 정리할 책임은 등록 결과와 신호 결과에 따라 정해집니다.

### 버퍼, Fence, fd의 책임 관계

버퍼는 영상 데이터를 담는 메모리이고, Fence는 앞선 사용이 끝났음을 알리는 신호입니다. Fence가 감싼 파일 디스크립터는 운영체제 자원을 가리키는 번호이며, 빠뜨리거나 중복해 닫지 않도록 정리 책임자를 한쪽으로 정해야 합니다.

### Request와 버퍼 등록의 관계

Request는 촬영에 사용할 버퍼와 제어 값을 담아 카메라에 넣는 작업 단위입니다. libcamera가 이 Request를 처리합니다.

앱은 등록 호출로 버퍼를 Request에 연결하고 Fence를 함께 넘길 수 있습니다.

등록 함수는 결과를 반환값으로 알려 줍니다. `0`은 성공이고 음수는 실패입니다.

### 등록 성공과 신호 도착 시의 Fence 처리

정상이라면 등록이 `0`을 반환하고, 라이브러리는 Fence의 신호를 기다립니다. 신호가 도착하면 라이브러리가 Fence를 닫습니다.

대기에는 시간 제한이 있으며, 제한 시간이 지나 만료되는 상황을 시간 초과라고 합니다. Request의 처리가 끝나면 라이브러리는 앱이 미리 등록해 둔 함수를 호출하는데, 이를 Request 완료 콜백이라고 합니다.

회수는 버퍼에 남은 Fence를 꺼내어 그 책임을 호출자가 가져오는 일입니다. `releaseFence()`가 이 일을 하며, 버퍼에 Fence가 없으면 아무것도 가리키지 않는 값인 null을 반환합니다.

### 등록 및 신호 결과별 Fence 책임

등록할 때는 반환값과 Fence의 유효성을, 완료 뒤에는 버퍼별 회수 결과를 기록하십시오.

| 확인 시점 | 관측 결과 | 앱에서 할 일 |
| --- | --- | --- |
| 등록 직후 | 반환값 `0`과 유효한 Fence | 버퍼로 넘어간 Fence를 따로 닫지 않습니다. Request가 완료될 때까지 버퍼를 유지합니다. |
| 등록 직후 | 음수 반환값 | 이름 있는 변수로 넘긴 Fence는 호출자에게 남습니다. 다시 쓰거나 닫습니다. |
| 완료 뒤 | 신호가 온 버퍼 | 라이브러리가 Fence를 꺼내 닫았으므로 다시 닫지 않습니다. |
| 시간 초과로 취소된 뒤 | 신호가 오지 않은 버퍼 | Request 완료 뒤 버퍼에서 Fence를 회수합니다. 앞선 사용이 끝날 때까지 메모리를 다시 쓰지 않습니다. |

모든 Fence가 신호를 보내면 완료 뒤 각 버퍼에서 `releaseFence()`가 null을 반환합니다. 한 버퍼의 null만 보고 전체가 성공했다고 판단하지 마십시오.

### 등록 실패나 무효 Fence의 호출자 잔류

`std::move()`는 C++에서 이동을 허용하는 표현이지만 그 자체로 이동하지는 않습니다. 이름 있는 Fence 변수를 넘겼다면 등록 실패 뒤에도 호출자가 그 Fence를 갖고 있습니다. 등록에 성공해도 Fence가 유효하지 않으면 이동하지 않으므로 반환값과 Fence의 유효성을 함께 확인합니다.

반환값이 `0`이어도 Fence가 null이거나 유효하지 않으면 버퍼로 옮겨지지 않습니다.

## 등록 반환값에 따른 소유권 계약

등록 호출에서 Fence의 소유권, 곧 Fence를 정리할 책임이 옮겨지는 조건을 설명합니다.

`Request::addBuffer()`가 성공하고 Fence도 유효할 때만 버퍼가 Fence를 맡습니다. 실패하면 호출자는 보관한 Fence를 다시 사용하거나 정리할 수 있습니다.

### Fence 전달과 버퍼 포인터의 계약 조건

앱 연동 규칙에 다음 조건을 넣기를 권장합니다.

- 호출자는 Fence를 이름 있는 변수에 보관한 뒤 넘깁니다.
- 호출자는 반환값을 확인하고, 변수가 비었는지도 확인합니다.
- 버퍼 포인터는 null이 아니어야 합니다. 구현은 버퍼가 null인지 검사하지 않습니다.

### -EINVAL과 -EEXIST의 거절 조건

`-EINVAL`은 스트림 포인터가 null인 경우입니다. 구현은 스트림이 null인지만 검사합니다.

`-EEXIST`는 이미 있는 것 때문에 등록을 거절했다는 값입니다. 버퍼에 이전 Fence가 남았거나, 같은 스트림에 버퍼가 이미 있는 경우에 반환됩니다.

### 이동되지 않은 임시 Fence의 파괴

임시 Fence는 이름 있는 변수에 담지 않고 호출 자리에서 바로 만든 Fence입니다. 임시 Fence가 이동하지 않으면 그 호출 문장이 끝날 때 파괴되고, Fence가 가진 fd가 유효했다면 함께 닫힙니다.

호출자는 그 Fence를 다시 얻을 수 없습니다.

### 등록 결과와 전달 형태별 Fence 책임

이 그림은 유효한 Fence를 전달한 예시입니다. Fence의 책임자는 반환값과 전달 형태에 따라 달라집니다. `Request::addBuffer()`가 0을 반환해도 Fence가 null이거나 무효이면 Fence 소유권은 버퍼로 이전되지 않습니다.

```mermaid
flowchart TB
  v1["앱 · 유효한 Fence 등록 요청"]
  v2["버퍼 · Fence 소유"]
  v3["앱 · Fence 유지"]
  v4["임시 객체 · 파괴와 fd 닫힘"]
  v1 -->|"등록 성공"| v2
  v1 -->|"실패, 이름 보관"| v3
  v1 -->|"실패, 임시 전달"| v4
```

### fd 번호에 한정된 Fence 유효성 검사

"유효하다"는 fd 번호가 0 이상이라는 뜻일 뿐입니다. 이 검사는 fd가 실제로 열려 있는지, Fence로 쓸 수 있는 종류인지 확인하지 않습니다.

따라서 Fence를 생성하는 쪽은 열려 있고 Fence로 쓸 수 있는 fd를 넘기도록 보장해야 합니다.

## 신호 대기와 시간 초과의 적용 범위

`300ms` 시간 제한이 적용되는 구간과 적용되지 않는 구간을 설명합니다.

Request를 카메라에 넣으면 라이브러리는 장치에 제출하기 전에 버퍼의 Fence 신호를 기다립니다. 장치에 제출한다는 것은 Request를 카메라 장치에 넘겨 촬영에 쓰게 하는 일입니다.

파이프라인 핸들러는 장치 종류마다 다른 처리를 맡는 라이브러리의 담당자입니다. 파이프라인 핸들러는 이 대기에 `300ms`를 적용합니다.

정상이라면 제한 시간 안에 모든 신호가 도착하고, Request는 장치에 제출할 대상이 됩니다.

| 항목 | 동작 |
| --- | --- |
| 시작 시점 | Request가 큐에 들어와 대기 준비를 시작할 때입니다. |
| 적용 단위 | Fence마다가 아니라 Request 하나에 타이머 하나입니다. |
| 일부 신호 도착 | 타이머를 다시 시작하지 않습니다. |
| Fence가 없는 Request | 타이머 없이 바로 준비를 마칩니다. |

### 신호 도착 여부에 따른 장치 제출과 Request 취소

Request 하나의 타이머가 모든 Fence의 대기를 제한합니다.

```mermaid
flowchart TB
  v1["라이브러리 · Fence 대기 시작"]
  v2["라이브러리 · 장치 제출 대상"]
  v3["라이브러리 · Request 취소 처리"]
  v1 -->|"모든 신호 도착"| v2
  v1 -->|"일부 신호 없음"| v3
```

### 300ms Fence 대기 상한의 적용 한계

`300ms`는 Fence 대기의 상한입니다. 장치의 촬영 시간이나 Request 완료 콜백까지의 시간을 제한하지 않습니다.

완료 콜백은 Request를 넣은 순서를 따릅니다. 따라서 만료 시점보다 늦게 올 수 있습니다.

라이브러리는 Fence의 fd를 읽을 수 있다는 알림이 생겼는지를 보고 신호를 판단합니다. Fence의 오류 상태를 따로 조회하는 처리는 없습니다.

신호를 만드는 쪽은 제한 시간 안에 신호가 도착하도록 책임져야 합니다.

## <a id="d7-vendor-partial-signal"></a>일부 신호와 만료의 관측 결과

일부 신호만 도착했을 때 Request와 버퍼가 어떤 상태로 완료되는지 설명합니다.

스트림 두 개의 버퍼 A와 B에 각각 Fence를 붙인 Request를 예로 듭니다. A의 신호는 `300ms` 안에 도착하고 B의 신호는 도착하지 않는 경우입니다.

이 경우 Request 전체는 취소 상태를 뜻하는 `RequestCancelled`로 완료됩니다. A는 신호를 받았어도 장치에 제출되기 전이므로 함께 취소됩니다. Fence가 없는 버퍼가 Request에 더 있어도 마찬가지입니다.

아래 표의 왼쪽 열은 관측할 항목이고, 나머지 두 열은 버퍼별 결과입니다.

| 관측 항목 | 버퍼 A | 버퍼 B |
| --- | --- | --- |
| Fence | 신호 시점에 닫힘 | 버퍼에 남음 |
| 버퍼 결과 | 취소 | 취소 |
| 완료 뒤 `releaseFence()` | null | 남은 Fence |

### 두 버퍼의 서로 다른 Fence 상태

두 버퍼는 함께 취소되지만 남은 Fence는 다릅니다.

A와 B가 같은 Request에 속하고 각각 유효한 Fence를 가진 경우를 봅니다. A의 신호를 알림으로 처리해 Fence가 해제된 뒤에도 B가 기다리고 있다면, 준비 타이머 300ms가 만료될 때 두 버퍼가 함께 취소됩니다.

A만 신호가 온 채 시간이 만료되면 Request 완료 뒤 A에서는 null이, B에서는 Fence가 반환됩니다. 같은 Request에 속해도 두 버퍼의 회수 결과는 다릅니다.

```mermaid
flowchart TB
  v1["라이브러리 · A Fence 닫기"]
  v2["라이브러리 · 두 버퍼 취소"]
  v3["앱 · A 회수 결과 null"]
  v4["앱 · B Fence 회수"]
  v1 -->|"300ms 만료"| v2
  v2 -->|"버퍼 A 확인"| v3
  v2 -->|"버퍼 B 확인"| v4
```

### Fence 신호와 버퍼·Request 완료의 구분

Fence 신호는 버퍼 완료가 아닙니다. 신호는 장치에 제출할 준비 조건 하나를 채운 것입니다.

라이브러리는 버퍼 하나의 처리가 끝나면 버퍼 완료 알림을 보냅니다. 이 알림이 먼저 올 때에는 Request가 아직 처리 중 상태인 `RequestPending`일 수 있습니다.

따라서 Request 완료 콜백이 호출된 뒤 Fence를 회수하기로 정합니다.

### 카메라 정지 취소 시의 미신호 Fence 잔류

카메라를 정지해 대기 Request가 취소될 때에도 신호가 오지 않은 Fence는 버퍼에 남습니다. 따라서 회수 절차는 시간 초과에만 두지 말고 취소 처리에도 두어야 합니다.

## 남은 Fence의 회수와 재등록 조건

누가 Fence를 갖고 있습니까? 신호가 오지 않으면 버퍼에 남습니다. Request 완료 뒤 앱이 `releaseFence()`로 회수해 처리합니다.

### 회수와 재등록의 순서

1. Request 완료 콜백에서 취소 상태를 확인합니다.
2. 버퍼 포인터를 따로 보관합니다.
3. 각 버퍼에 `releaseFence()`를 호출합니다. null이 아니면 그 Fence의 책임이 호출자에게 넘어옵니다.
4. 앞선 작업이 끝났는지 확인하거나, 같은 Fence를 다음 등록에 다시 넘길지 정합니다.
5. 해당 스트림이 비어 있는 Request에 버퍼를 추가하고 반환값을 확인합니다. 정상이라면 `0`이 반환됩니다.

### 남은 Fence의 책임 이동

```mermaid
flowchart TB
  v1["앱 · 취소 완료 확인"]
  v2["앱 · releaseFence 회수"]
  v3["앱 · 처리 방법 결정"]
  v4["앱 · 빈 Request에 재등록"]
  v1 -->|"완료 뒤"| v2
  v2 -->|"소유권 확보"| v3
  v3 -->|"대기 방법 확정"| v4
```

### 회수, 닫기, 안전 확인의 차이

| 동작 | 의미 |
| --- | --- |
| 회수 | 책임이 버퍼에서 호출자로 옮겨집니다. fd는 열린 채입니다. |
| 닫기 | 호출자의 fd를 정리합니다. 신호를 보내는 동작이 아닙니다. |
| 안전 확인 | 앞선 작업이 버퍼 사용을 끝냈는지 판단합니다. |

**먼저 Request를 비우고, 그다음 버퍼를 다시 등록합니다.** 기존 요청은 기본 `reuse()`로 비우거나 새 요청을 만듭니다. `ReuseBuffers`는 Fence 검사를 거치지 않으므로 이 경로에서 쓰지 않습니다.

앞선 작업이 끝났다면 Fence 없이 버퍼를 등록합니다. 아직 진행 중이면 회수한 유효한 Fence를 버퍼와 함께 `addBuffer()`에 넘깁니다. 등록이 실패하면 이름 있는 변수로 전달한 Fence는 호출자에게 남으므로 다시 쓰거나 닫아야 합니다.

Fence를 회수하거나 닫는 동작은 앞선 작업을 끝내지 않습니다. 등록에 성공해도 앱이 메모리에 바로 써도 된다는 뜻은 아닙니다. 앱이 직접 쓰기 전에는 앞선 사용이 끝났고 버퍼가 앱에 돌아왔는지 확인하십시오. · [결과별 Fence 소유자](#d20-dev-ownership-results)

### -EEXIST로 거절되는 재등록 조건

버퍼를 다시 등록할 때 `-EEXIST` 오류가 나면 버퍼에 이전 Fence가 남아 있는지 확인합니다. 이전 Fence를 회수했더라도 요청에 같은 스트림의 버퍼가 이미 등록되어 있다면 같은 오류가 반환됩니다.

### Fence 사용 Request의 재사용 조건

`reuse()`는 Request를 새로 만들지 않고 다시 쓸 수 있게 초기화합니다. Fence를 쓰는 Request는 버퍼를 비우는 기본 `reuse()`를 사용하거나 Request를 새로 만듭니다.

`ReuseBuffers`는 앞서 넣은 버퍼를 유지한 채 Request를 다시 쓰는 선택값입니다. 이 방식은 Fence 검사를 거치지 않으므로 사용하지 않기로 약속합니다.

## <a id="d7-vendor-sample-retention"></a>GStreamer 샘플의 보관·복사 선택과 메모리 회수 시험

이 절의 메모리는 외부에서 가져온 버퍼가 아니라 libcamerasrc가 직접 할당한 버퍼입니다. 제품이 샘플을 잠깐 처리하는지, 뒤에 다시 읽으려고 보관하는지부터 정합니다. 원본을 오래 보관하면 재사용할 프레임이 줄어 새 Request를 제출하지 못할 수 있습니다.

오래 보관할 데이터는 앱이 소유하는 별도 메모리에 픽셀을 복사한 뒤 원본 샘플을 해제하는 방식을 검토합니다. GstBuffer 객체만 새로 만들고 메모리를 공유하면 독립 복사가 아닙니다. 사용하는 복사 API가 별도 메모리를 만드는지 확인해야 합니다.

보관 한도는 스트림에 실제 할당된 버퍼 수와 처리 지연을 기준으로 대상 장치에서 정합니다. 스트리밍 중에 마지막 플레인이 반환되는 것은 보통 재사용할 수 있게 되었다는 뜻일 뿐이며 메모리 회수를 뜻하지 않습니다. 회수를 측정할 때는 NULL 전환이 완료되었는지, 풀과 소스 요소가 할당자 참조를 해제했는지 확인합니다. 또한 샘플, 버퍼, 메모리를 비롯해 남아 있는 모든 보유자가 참조를 해제했는지 확인한 뒤 여러 차례 반복하며 기준 사용량과 비교합니다. 관찰 수단은 fd나 DMA-BUF 사용량처럼 대상 장치에서 유효성을 확인한 것을 고릅니다. 아래 항목은 장치에서 아직 검증하지 않았습니다.

| 선택·시험 | 관찰할 것 | 판정 기준 |
| --- | --- | --- |
| 보관 한도 | 보관 샘플 수를 늘리며 프레임 도착을 기록합니다. | 제품 한도에서 필요한 프레임 속도와 지연을 만족해야 합니다. |
| 독립 복사 | 원본 해제 뒤 복사본의 픽셀을 읽습니다. | 픽셀이 기준값과 같고 원본 프레임이 다시 사용되어야 합니다. |
| 마지막 참조 | NULL 전환 뒤 참조를 하나씩 해제합니다. | 남은 보유자를 설명할 수 있고 해제 중 오류가 없어야 합니다. |
| 회수 | NULL 전환 완료, 풀과 소스의 할당자 참조 해제, 샘플·버퍼·메모리 등 남은 모든 보유자의 참조 해제를 확인하고, 시작 전 기준, 보관 중, 해제 뒤의 사용량을 반복 비교합니다. | 위 해제 조건을 확인한 뒤의 사용량이 정한 기준 범위 안에 있고 반복할수록 늘지 않아야 합니다. |

[GStreamer 샘플 수명](#doc-32)

<a id="doc-8"></a>

For Vendors

# Request 처리와 중지·복구

검토용 문서

촬영 한 건의 설정과 버퍼를 묶은 Request가 재시작 직후 또 취소될 수 있습니다. 완료 통지는 요청 처리가 끝났다는 뜻입니다. 버퍼의 이전 사용이 끝났음을 알리는 Fence까지 회수됐다는 뜻은 아닙니다.

앱은 `Camera::queueRequest()`로 Request를 제출하고 `requestCompleted`로 결과를 받습니다. 완료 신호는 접수 순서로 발신되지만, 서로 다른 스레드에서 실행되는 콜백의 실행 순서까지 보장되지는 않습니다.

자체 작업 큐를 쓰는 제품에는 각 작업에 촬영 회차를 함께 보관해 이전 회차의 늦은 재제출을 막는 방식을 권장합니다.

`queueRequest()`의 0은 접수 성공입니다. 완료 통지에서 `RequestComplete`와 사용할 버퍼의 `FrameSuccess`를 모두 확인해야 정상 영상으로 셉니다. 취소된 요청의 `FrameCancelled` 버퍼에서는 상태 외의 메타데이터를 읽지 않습니다. 중지한 뒤에는 요청별 완료 통지와 버퍼별 Fence 회수를 각각 확인합니다.

설정 전환에 실패하면 촬영을 멈춘 채 복구할 설정을 정합니다. 연결된 카메라에서 `configure()`가 0을 반환하면 그 설정의 스트림으로 버퍼와 Request를 새로 준비합니다. `start()`도 0을 반환한 뒤에 제출합니다.

[UVC의 한 프레임 Request와 완료 · Request](#d1-fig-frame) · [다섯 번째 등록을 판단하는 조건](#d8-fig-vendors-capacity)

[Request 제출과 완료](#doc-21) · [Request 취소와 재사용](#doc-23) · [재설정 실패](#doc-24)

## 버퍼와 설정을 묶은 Request

Request는 프레임에 사용할 버퍼와 촬영 설정인 제어를 묶습니다. 결과 정보인 메타데이터도 Request에 연결되며 지원하지 않는 제어는 넣지 않아야 합니다.

## 접수 성공 뒤 확인할 촬영 결과

`Camera::queueRequest()`가 0을 반환하면 상위 검사를 통과하고 요청을 접수했다는 뜻입니다. 장치에 등록하고 촬영하는 데 성공했는지는 따로 확인해야 합니다. 상위 검사에서 거부된 Request는 큐에 들어가지 않습니다.

UVC에서 제어를 처리하거나 빈 버퍼 자리를 확보하거나 장치에 등록하는 데 실패하면 공통 파이프라인이 Request를 취소하고 완료를 처리합니다. 앞선 Request가 아직 대기 중이면 완료 신호를 보내는 시점도 늦어질 수 있습니다.

RequestComplete는 Request가 취소되지 않고 완료되었다는 상태이며 이미지가 유효하다는 보증은 아닙니다. `FrameMetadata`의 FrameSuccess는 유효한 프레임이고 FrameError는 데이터가 손상되었거나 유효하지 않은 상태입니다.

FrameStartup은 촬영에 성공했지만 화질 준비 단계여서 사용하지 않도록 권장되는 상태입니다. `FrameCancelled`에서는 상태를 제외한 `FrameMetadata` 필드가 유효하지 않고 Request는 `RequestCancelled`가 됩니다.

### 접수 이후 갈리는 두 결과

```mermaid
flowchart TB
  v1["접수 · Request 접수 · 상위 검사를 통과하면 Camera::queueRequest()가 0을 반환합니다."]
  v2["등록 · 장치 등록 성공 · 장치가 버퍼를 받아들이면 이후 버퍼 완료를 기다립니다."]
  v1 --> v2
  v3["등록 · 장치 등록 실패 · 등록 오류가 나면 공통 파이프라인이 Request를 취소합니다."]
  v1 --> v3
  v4["완료 · 결과 확인 · 완료 통지에서 Request 상태와 프레임 상태를 각각 확인합니다."]
  v2 --> v4
  v3 --> v4
```

## 접수 순서를 따르는 완료 신호

같은 카메라에서 Request 식별값별로 `queueRequest()`의 반환값과 버퍼 완료 시각, `requestCompleted` 발신 시각을 기록합니다. 반환값이 0인 건만 접수 순서에 넣고 발신 순서와 대조하십시오.

### B가 먼저 끝난 경우의 발신 기록

한 카메라가 Fence 없이 A와 B를 차례로 접수해 장치에 제출한 경우입니다. B의 버퍼와 Request 상태가 먼저 완료돼도 발신 기록은 A → B여야 합니다. 서로 다른 스레드의 콜백 시각만 있으면 판정을 보류합니다.

[B가 먼저 끝난 경우의 Request 완료 신호 발신 그림](#d21-fig-developers-order)

## 버퍼 수와 Request 한도의 차이

큐 깊이는 동시에 보관하거나 처리할 수 있는 Request 수이며 어느 큐를 말하는지 함께 정해야 합니다. 카메라별 큐에서는 준비되지 않은 선두 Request나 장치 제출 한도 때문에 뒤 Request도 기다릴 수 있습니다.

UVC 기본 구성의 버퍼 수 4와 공통 파이프라인의 장치 Request 한도 32는 서로 다른 자원입니다. 버퍼 수가 곧 Request 한도가 되지는 않으며 실제 장치와 드라이버가 32개 등록을 받아들인다는 뜻도 아닙니다.

예를 들어 버퍼를 하나씩 쓰는 요청 네 개가 등록되어 슬롯 네 개를 모두 사용 중이라면 다섯 번째 버퍼는 빈 슬롯이 없어 등록에 실패할 수 있습니다. 슬롯은 장치 버퍼를 추적하는 자리입니다. 실제 결과는 구성과 드라이버, 그때까지 어떤 버퍼가 완료됐는지에 따라 달라집니다.

### <a id="d8-fig-vendors-capacity"></a>다섯 번째 등록을 판단하는 조건

네 자리가 다섯 번째 등록 시도까지 모두 사용 중이면 빈 자리가 없어 등록이 실패할 수 있습니다. 공통 파이프라인의 장치 Request 한도 32는 실제 장치와 드라이버가 Request 32개를 등록받는다는 뜻이 아닙니다. 실제 결과는 구성과 드라이버, 그때까지의 완료 여부에 따라 달라집니다.

```mermaid
flowchart TB
  v1["시작 · 버퍼 자리 준비 · 구성된 버퍼 수만큼 장치에 사용할 자리를 준비합니다."]
  v2["등록 · 네 버퍼 등록 · 네 Request의 버퍼가 모두 등록되어 자리를 차지합니다."]
  v1 --> v2
  v3["시도 · 다섯 번째 등록 · 빈 자리가 없으면 다섯 번째 버퍼 등록이 실패합니다."]
  v2 --> v3
  v4["결과 · 실패 Request 완료 · 공통 파이프라인이 Request를 취소하고 완료 통지를 처리합니다."]
  v3 --> v4
```

## 용량과 통지 순서의 시험 판정

동시 Request 수는 필요한 조건에서 장치에 실제로 등록되어 처리되는 수로 정합니다. 완료 순서는 같은 카메라에서 `requestCompleted`를 보내는 순서로 따로 정하고 콜백이 실행된 시각과 혼동하지 않습니다.

`CameraManager` 스레드에서 완료 신호를 보냅니다. 기본 연결에서 객체에 연결한 슬롯은 같은 스레드에 있으면 즉시 실행되고, 다른 스레드에 있으면 수신 객체의 이벤트 루프에서 실행됩니다. 따라서 비동기 전달에 쓰는 포인터와 참조의 유효 기간을 확보해야 합니다.

`CameraManager` 스레드에서 실행되는 콜백은 오래 막지 않아야 합니다. 아래 시험은 제품에서 정한 수량과 순서를 입증한 경우에만 통과로 판정합니다. 조건을 만들거나 발신 기록을 확인할 수 없으면 판정을 보류합니다.

| 입력 | 관찰 | 판단 |
| --- | --- | --- |
| 요구된 수의 Request를 유효한 버퍼와 함께 접수합니다. | 각 Request가 장치에 등록된 시각과 버퍼가 반환된 시각, 프레임 상태를 기록하여 동시에 등록된 Request 수와 처리 결과를 확인합니다. | 요구 수만큼 동시에 장치에 등록된 Request가 처리되고 제품이 정한 유효 프레임 조건을 만족하면 통과합니다. |
| A와 B를 순서대로 제출하고 B를 먼저 완료하는 조건을 만듭니다. | 버퍼 완료, Request 상태 확정, 완료 신호 발신을 각각 기록합니다. | Request 완료 신호가 A 다음 B로 발신되면 순서 조건은 통과합니다. |
| 등록 실패를 일으키는 조건을 만듭니다. | 접수 반환값과 이후 Request 상태 및 완료 신호를 기록합니다. | 접수 성공 뒤 실패가 취소와 완료 통지로 드러나면 실패 처리 조건은 통과합니다. |
| 역순 완료나 필요한 부하 조건을 만들지 못합니다. | 해당 조건의 발신 기록이 없습니다. | 관찰하지 못한 요구는 보류합니다. |

## <a id="d8-restart-case"></a>즉시 재시작의 예상과 관찰 결과

한 카메라에서 Request A와 B는 장치에 들어가 있고, Request C는 버퍼를 써도 된다는 신호인 Fence를 기다린다고 가정해 보겠습니다. 사용자는 중지를 누른 직후 다시 시작을 누르고, 제품은 돌려받은 Request를 그대로 재사용합니다.

A와 B는 장치에서 돌아오지만 C는 장치에 도달하기 전에 취소될 수 있습니다. 세 건의 통지를 다 받아도 C의 버퍼가 재사용 가능한지는 따로 확인해야 합니다.

| 확인 대상 | 흔한 예상 | 실제 판단 기준 |
| --- | --- | --- |
| 중지 호출의 반환 | 장치 정지 성공 | 장치 오류 기록의 별도 확인 |
| 취소 통지 | 즉시 재사용 가능 | Request 초기화와 Fence 회수의 확인 |
| 다시 시작 | 이전 Request의 자동 복귀 | 제품의 명시적인 재제출 |

## <a id="d8-stop"></a>중지 직후의 회수 누락 판정

Request를 회수했는지 판단할 때는 제출에 성공한 Request마다 완료 통지인 `requestCompleted`가 한 번씩 왔는지 확인하는 것이 좋습니다. 누락과 중복을 구분하려면 접수 건수와 통지 건수뿐 아니라 제품이 붙인 Request 식별값도 하나씩 대조해야 합니다.

`queueRequest` 함수가 즉시 오류를 반환하면 해당 Request는 접수되지 않습니다. 따라서 이 Request는 완료 통지를 기다리는 목록에서 빼야 합니다. 반면 `queueRequest`가 0을 반환한 Request는 이후 장치 등록에 실패하더라도 취소 통지를 확인할 대상으로 남깁니다.

### 세 Request의 회수 결과 차이

C의 버퍼에 신호가 오지 않은 Fence가 남아 있으면 Request를 초기화해도 사라지지 않습니다. 버퍼 연결을 유지한 채 재제출하면 같은 신호를 기다리다 다시 시간 초과로 취소될 수 있습니다.

같은 설정으로 다시 촬영할 때는 `stop()` 반환값과 장치 오류 로그를 모두 확인하십시오. 접수한 요청별로 완료 통지와 남은 Fence를 확인해 회수하고 이전 회차의 재제출 작업을 버립니다. 중지나 회수가 불확실하면 재사용을 보류합니다. 요청을 다시 준비한 뒤 `start()`가 0을 반환해야 재제출할 수 있습니다.

시험 기록에는 Request별 통지 횟수와 버퍼별 Fence 회수 결과를 따로 남깁니다. C의 완료 통지를 받으면 각 버퍼에서 `releaseFence()`를 호출합니다. `null`이면 그 버퍼에 남은 Fence가 없고, Fence가 반환되면 앱이 관리할 책임을 넘겨받습니다. 회수만으로 앞선 사용이 끝나지는 않습니다. 이 시험에서는 사용 종료를 확인한 뒤 버퍼를 다시 제출합니다. · [버퍼 두 개 중 하나만 신호를 받은 시험](#d7-vendor-partial-signal)

```mermaid
flowchart TB
  v1["중지 전 · 서로 다른 대기 위치 · UVC에서 미완료인 A와 B는 장치에 있고 C는 신호 없는 Fence를 기다립니다."]
  v2["장치 정지 · A와 B의 취소 회수 · UVC 정지가 성공하면 장치의 A와 B 버퍼가 취소 처리되고 두 Request의 통지가 전달됩니다."]
  v1 --> v2
  v3["대기 정리 · C의 취소 회수 · 장치에 넣지 않은 C도 취소 통지를 받지만 버퍼의 Fence는 남습니다."]
  v2 --> v3
  v4["회수 판정 · 통지와 Fence의 분리 확인 · 세 통지와 C의 Fence 회수, 앞선 버퍼 사용 종료를 확인한 뒤 재사용합니다."]
  v3 --> v4
```

## <a id="d8-repeat-verdict"></a>늦은 후속 처리가 섞이는 반복 재시작

제품이 완료 통지의 후속 작업을 자체 작업 큐에 넘기는 구조라면, 이전 촬영의 작업이 다시 시작한 뒤에 실행될 수 있습니다. 이때 카메라는 실행 중이므로 올바르게 초기화된 이전 Request가 새 촬영에 접수될 수 있습니다.

중지 뒤 순번은 0으로 돌아가므로 순번만으로 촬영 회차를 구분하면 안 됩니다.

제품에서는 제출 시점의 촬영 회차를 작업에 저장하십시오. 재제출 직전에 현재 회차와 다르면 작업을 버립니다. 실행 시점에 회차를 붙이면 이전 작업을 구별할 수 없습니다.

### 이전 회차 작업의 두 가지 처리

```mermaid
flowchart TB
  v1["중지 중 · 후속 작업의 보관 · 완료 통지를 받은 제품이 Request의 재제출 작업을 자체 큐에 둡니다."]
  v2["재시작 · 새 촬영 회차의 시작 · 카메라가 다시 실행 중 상태가 됩니다."]
  v1 --> v2
  v3["회차 없음 · 이전 작업의 재제출 · 다른 접수 조건을 만족하면 이전 Request가 새 촬영에 섞일 수 있습니다."]
  v2 --> v3
  v4["회차 확인 · 이전 작업의 폐기 · 제품이 회차 불일치를 확인하고 재제출 없이 자원을 회수합니다."]
  v2 --> v4
```

## <a id="d8-preview-switch"></a>실패 화면 뒤에 남는 판단

사용자가 미리보기 A를 멈추고 설정 B를 선택했는데 전환이 실패했다고 가정합니다. 화면을 A로 되돌리면 된다고 생각하기 쉽지만, 실패 반환은 장치가 A 설정으로 돌아갔다는 뜻이 아닙니다.

공개 계약에서 스트림의 유효 기간은 다음 `configure()` 또는 `release()` 호출까지이며, 성공한 호출로 한정하지 않습니다. 따라서 실패한 뒤에도 A의 스트림과 Request를 계속 사용할 수 있다고 약속해서는 안 됩니다.

여기서 스트림은 영상 출력 흐름을, Request는 버퍼와 설정을 묶어 촬영을 요청하는 객체를 뜻합니다.

## <a id="d8-validity"></a>Request 재개를 허용하는 시점

전환 실패 뒤에는 기존 Request로 복구 여부를 시험하지 마십시오. 접수에 성공해도 크기와 포맷, 장치 상태가 일치한다는 보장은 없습니다. · [실패 단계별로 남는 상태](#d24-configure-failures)

### 전환 실패 뒤의 제품 복구 분기

제품은 먼저 A로 복귀할지 B를 재시도할지 복구할 설정을 정해야 합니다. Camera가 연결되어 있고 A의 중지가 끝났다면, 어느 쪽이든 새 `configure()`가 0을 반환하고 그 결과로 스트림, 버퍼, Request를 다시 준비한 뒤에 시작하기를 권합니다. `start()`도 0을 반환한 뒤에만 Request를 제출합니다.

결과 영상은 선택한 설정의 크기와 포맷에 대조합니다. 이는 라이브러리가 모두 강제하는 동작이 아니라 제품 정책 제안입니다.

```mermaid
flowchart TB
  v1["중지 · A 촬영 종료 · stop()의 반환값과 이전 Request의 회수 결과를 확인합니다."]
  v2["전환 · B 적용 실패 · configure()의 오류를 기록하고 촬영 재개를 보류합니다."]
  v1 --> v2
  v3["성공 · 새 객체 준비 · A 또는 B 가운데 선택한 설정의 configure()가 0이면 그 결과의 스트림으로 버퍼와 Request를 준비하고, start()가 0을 반환한 뒤 제출합니다."]
  v2 --> v3
  v4["실패 · 촬영 중단 유지 · 선택한 설정의 configure()나 그 뒤의 start()가 실패하면 제출하지 않고 장애 대응 절차로 넘깁니다."]
  v2 --> v4
```

## 실장치를 보호하는 시험 진행

설정 실패를 유도하는 시험과 이전 Request를 잘못 사용하는 시험을 분리하세요. 실장치에서는 이전 버퍼나 Request를 다시 제출하지 않습니다. 이 반례는 하드웨어에 도달하지 않는 시험 대역에서 확인합니다.

시험하기 전에 대상 제품의 실패 주입 방법과 장치 보호 조건을 승인받습니다. 재검증 거절과 장치 적용 실패는 아래 그림의 순서로 시험합니다.

상태 거절은 A를 중지하기 전에 `configure()`를 호출하는 별도 시험이며, `-EACCES`를 확인한 뒤 A를 중지하고 마칩니다. 장치 분리도 별도 시험으로 두고, `configure()`의 `-ENODEV`를 확인하면 같은 Camera로 재설정을 시도하지 않고 중단으로 판정합니다.

첫 설정에서 장치 적용이 실패하는 경우와 성공 이력이 있는 Camera의 재설정이 실패하는 경우도 각각 확인합니다.

### 보호 조건을 갖춘 시험의 진행

```mermaid
flowchart TB
  v1["준비 · 중단 조건 확정 · 장치 보호 조건과 기록 항목을 정한 뒤 시험을 시작합니다."]
  v2["기준 · A 정상 촬영 · A의 Request 완료와 영상 포맷을 기준값으로 남깁니다."]
  v1 --> v2
  v3["실패 · B 전환 실패 유도 · A를 중지하고 선택한 실패 지점 하나를 적용한 뒤 반환값을 확인합니다."]
  v2 --> v3
  v4["복구 · 새 설정 적용 · configure()가 0일 때만 새 객체를 준비하고, start()가 0을 반환한 뒤 새 Request를 제출합니다."]
  v3 --> v4
  v5["확인 · 새 촬영 판정 · configure()와 start()가 성공하면 새 Request의 완료 상태와 영상 크기 및 포맷을 대조합니다."]
  v4 --> v5
  v6["확인 · 실패 시 중단 · configure() 또는 start()가 실패하면 제출과 촬영을 중단합니다."]
  v4 --> v6
```

## <a id="d8-vendor-android-results"></a>Android 필수 출력과 JPEG 오류 결과의 인수 시험

공개 libcamera의 Android 어댑터는 스트림 구성, JPEG와 NV12 후처리, 결과와 오류 통지를 제공합니다. 고객사는 대상 제품에 필요한 출력 조합과 크기를 정하고 실제 데이터까지 확인해야 합니다. 여기의 합격 기준은 인수 시험을 위한 제안이며 실장치에서는 아직 검증하지 않았습니다.

출력 구성은 `CameraDevice::configureStreams`에서 확인합니다. JPEG 구현은 `PostProcessorJpeg::configure`의 인코더 선택에서 시작하며 ChromeOS 빌드는 EncoderJea, 그 밖의 빌드는 EncoderLibJpeg를 사용합니다. 최대 JPEG 크기는 `CameraDevice::maxJpegBufferSize`와 대상 버퍼 백엔드의 jpegBufferSize를 함께 확인합니다.

JPEG는 버퍼 상태가 OK여도 크기 정보와 실제 디코딩 결과를 확인해야 합니다. 특히 libjpeg의 공간 부족은 버퍼 오류로 통지된다고 가정하면 안 됩니다. flush 시험의 합격 기준은 이 어댑터가 선언한 장치 API 3.3의 camera3.h 계약을 따릅니다. 계약상 `flush()`는 남은 Request와 버퍼가 없을 때 반환해야 하며, 반환 시한은 1000 ms입니다. 이는 현재 구현이 보장하는 동작이 아니라 시험으로 확인할 요구 사항입니다.

| 시험 | 관찰할 결과 | 합격 기준 |
| --- | --- | --- |
| 제품의 필수 출력 조합 | 구성 반환값과 출력별 버퍼 상태 | 모든 조합이 구성되고 각 출력의 데이터가 정상입니다. |
| 최대 크기와 품질의 복잡한 장면, 썸네일 포함 | JPEG 크기, 버퍼 용량, 디코딩 결과 | 데이터와 끝부분의 크기 정보가 버퍼 안에 있고 디코딩됩니다. |
| JPEG 공간 부족 유도 | 버퍼 상태, 오류 통지, 실제 데이터 | 손상되거나 비어 있는 출력이 OK로 전달되지 않습니다. |
| 후처리 목적지 Fence의 300 ms 초과 | 버퍼 오류, release_fence, 결과 순서 | 해당 버퍼의 오류와 Fence가 전달되고 접수 순서가 유지됩니다. |
| libcamera 요청 실패 | 요청 오류, 셔터, 모든 버퍼 상태 | 요청 오류와 전체 버퍼 오류가 전달되고 셔터는 없습니다. |
| 후처리 중 flush와 동시 Request 접수 | `flush()` 반환 시점, Request별 오류, 버퍼 상태와 반환 횟수, release_fence | 1000 ms 안에 반환하고, 반환할 때 남은 Request와 버퍼가 없으며 모든 출력 버퍼가 누락이나 중복 없이 한 번씩 반환됩니다. 호출 당시 처리 중인 Request는 정상 완료하거나 실패 범위에 맞는 오류로 끝납니다. `flush()` 시작 뒤 반환 전에 새로 접수한 Request는 요청 오류가 되고 모든 출력 버퍼가 오류로 반환됩니다. 오류 버퍼의 release_fence는 대기하지 않았으면 전달받은 acquire Fence이고, 대기를 마쳤으면 -1입니다. |
| 후처리 중 close와 재구성 | 충돌, 메모리 접근 오류, 종료 시간 | 반복 시험에서 오류나 멈춤이 없습니다. |
| 요청 실패와 flush의 반복 | 내부 버퍼 수와 메모리 사용량 | 반복 횟수에 따라 계속 늘어나지 않습니다. |

[Android 요청과 결과](#doc-26)

<a id="doc-9"></a>

For Vendors

# Android 카메라 알림과 열기

검토용 문서

외장 카메라가 연결됐다는 `PRESENT` 알림을 받았는데 열기에 실패할 수 있습니다. 어댑터가 프레임워크에 등록된 알림 함수(콜백)를 호출한 뒤 카메라가 빠지거나 다른 프로세스가 사용권을 얻을 수 있기 때문입니다.

Android HAL의 어댑터는 카메라 등록에 성공하고 콜백이 있을 때 PRESENT를 알립니다. 콜백 등록 전에 연결되어 등록 시점에도 남아 있는 외장 카메라는 콜백을 등록할 때 알립니다. 어댑터는 열 때 콜백, 카메라 목록, 독점 사용권을 다시 확인하므로 알림 수신과 열기 성공을 각각 시험해 주십시오.

외장 카메라의 `PRESENT` 알림이 오지 않으면 먼저 HAL 초기화 로그를 확인하십시오. 설정 파일이 있지만 내용이 유효하지 않으면 `HAL configuration file is not valid`가 기록되고 HAL 카메라 관리자 초기화가 실패합니다.

HAL 카메라 관리자 초기화에 성공했다면, 현재 HAL 프로세스에서 같은 libcamera ID로 등록에 성공한 적이 있는지 확인하십시오. 같은 장치를 다시 연결해도 이전 등록의 성공 여부에 따라 분류 방법이 달라집니다.

등록에 성공한 적이 없으면 새 카메라입니다. 첫 등록에 실패한 뒤 다시 연결한 경우도 여기에 해당합니다. libcamera가 외장으로 보고하면 외장으로 분류하되, HAL 설정의 `location`이 `front`나 `back`이면 내장으로 분류합니다. libcamera가 위치를 보고하지 않거나 내장으로 보고한 경우도 내장으로 분류합니다. 내장 카메라를 등록하려면 유효한 설정 파일과 해당 카메라 항목이 필요합니다. Location 속성이 Front나 Back이면 해당 속성을 사용하고, Location 속성이 없으면 설정에 facing이 필요합니다. Rotation 속성이 없으면 카메라 항목에 rotation이 필요합니다.

**이미 등록에 성공했다면 이전 분류를 유지합니다.** 어댑터는 같은 libcamera ID에 저장해 둔 Android 카메라 번호를 다시 사용합니다. 예를 들어 외장으로 등록했던 카메라를 분리했다가 같은 ID로 다시 연결하면 `location`으로 재분류하지 않고 외장으로 다시 등록을 시도합니다.

등록이 실패했다면 로그에서 `HAL configuration file is mandatory for internal cameras`, `HAL configuration entry for internal camera`, `Failed to initialize camera`를 찾으십시오.

열기에 실패하면 오류 코드를 기록한 뒤 재시도와 사용자 안내를 제품에서 정해야 합니다.

[앱에서 카메라까지의 연결 경로 · Android HAL](#d1-fig-stack) · [등록 시점별 알림과 열기 결과](#d9-fig-vendor-present-not-open)

[연결 알림과 사용권](#doc-13)

## 외장 카메라의 알림·열기 구조

제품에서는 외장 카메라 제공 여부와 같은 카메라 또는 다른 카메라를 같은 프로세스 또는 별도 프로세스에서 동시에 사용하는 각 조합의 허용 조건을 미리 정해야 합니다. 열기 결과, 실제 프레임, 기존 촬영 유지 여부와 해제 후 재시도 결과로 판정합니다. 핫플러그는 제품이 동작하는 중에 장치를 연결하거나 분리하는 것입니다. 요구서에 핫플러그 지원만 명시되어 있다면 합격으로 볼 동작도 따로 정해야 합니다.

### 어댑터와 프레임워크의 콜백 관계

Android 프레임워크와 카메라 구현을 잇는 HAL에서 어댑터는 프레임워크와 libcamera를 연결합니다. 콜백이 등록된 상태에서 카메라가 추가되면 PRESENT를 알리고, 외장 카메라가 제거되면 NOT_PRESENT를 알립니다. 콜백 등록 전에 추가된 외장 카메라는 콜백 등록 시 PRESENT로 알립니다.

### 카메라 등록부터 독점 사용권 획득까지

카메라 식별자는 libcamera가 카메라를 구별하는 이름입니다. HAL ID는 어댑터가 카메라에 붙이는 번호입니다. 내장 카메라의 번호는 0부터, 외장 카메라의 번호는 1000부터 시작합니다.

연결된 카메라는 다음 순서로 사용하게 됩니다.

1. 어댑터가 카메라를 확인해 자신의 카메라 목록에 넣습니다. 이 일을 등록이라고 합니다.
2. 어댑터가 `PRESENT`를 알립니다.
3. 프레임워크가 카메라를 사용하겠다고 어댑터에 요청합니다. 이 요청이 열기입니다.
4. 어댑터가 그 시점의 조건을 다시 검사하고, 카메라를 혼자 사용할 수 있는 권한을 얻습니다. 이 권한이 독점 사용권이며, 이를 얻는 일을 획득이라고 합니다.

외장 카메라가 정상적으로 연결되면 `PRESENT` 알림을 받고 카메라 열기에도 성공합니다. 열기는 알림과 별개의 단계이므로 알림을 받았더라도 실패할 수 있습니다. 따라서 대상 제품에서 카메라를 연결하고 두 결과를 각각 확인해야 합니다.

콜백이 등록되기 전에 연결된 카메라는 외장과 내장의 처리가 다릅니다. 외장 카메라가 목록에 남아 있으면 어댑터는 콜백을 등록할 때 `PRESENT`를 알립니다. 내장 카메라에는 이때 알림을 보내지 않습니다. Android 프레임워크가 어댑터를 불러오는 시점에 내장 카메라는 이미 있다고 간주하기 때문입니다.

## 위치 보고와 설정에 따른 내장·외장 분류

카메라는 조건에 따라 외장이나 내장으로 처리되며 예외도 있습니다. USB는 컴퓨터와 주변 장치를 연결하는 표준 규격입니다. USB로 연결된 카메라가 항상 외장으로 처리되는 것은 아닙니다.

UVC는 웹캠 같은 영상 장치가 USB로 통신하는 방법을 정한 표준입니다. 노트북에 내장된 UVC 카메라처럼 장치에 고정되어 있는데도 외장으로 보고되는 경우가 있습니다. 코드 설명에는 이런 경우를 바로잡기 위해 설정 파일에 위치를 지정한다는 의도가 적혀 있습니다.

### 새 카메라의 위치·설정별 등록 결과

새 카메라는 현재 프로세스에서 아직 등록에 성공한 적이 없는 카메라입니다. 내장 후보는 내장 카메라로 등록할지를 검토하는 카메라로, 위치 정보가 아예 없는 새 카메라도 여기에 포함됩니다.

이미 등록에 성공한 적이 있는 카메라는 다시 분류하지 않고, 이전 ID와 분류로 다시 등록을 시도합니다.

아래 표의 '상황' 열은 장치가 보고한 값과 설정 상태를, '결과' 열은 어댑터의 처리를 보여 줍니다. 설정에 따른 분류는 새 카메라에 적용합니다. 표의 `init`은 HAL 모듈을 초기화할 때 호출하는 함수입니다.

| 상황 | 결과 |
| --- | --- |
| 외장으로 보고되고 설정 항목이 없습니다. | 외장으로 등록을 시도합니다. |
| 외장으로 보고되지만 설정에 앞면 또는 뒷면이 지정되어 있습니다. | 내장으로 분류해 등록을 시도합니다. |
| 내장 후보인데 설정 파일이나 해당 항목이 없습니다. | 등록하지 않으며 알림도 없습니다. |
| 설정 파일의 내용이 잘못되었습니다. | 내부 초기화가 중단되어 내장과 외장 카메라가 모두 등록되지 않습니다. |

설정 파일이 잘못된 경우에도 모듈 `init`은 성공(0)을 반환합니다. 오류 코드로는 드러나지 않으므로 `HAL configuration file is not valid` 로그를 확인해야 합니다.

### 식별자 이력과 위치 설정의 등록 분기

이미 본 카메라는 다시 분류하지 않으며, 등록을 시도해도 초기화에 실패하면 알림이 없습니다.

```mermaid
flowchart TB
  v1["어댑터 · 카메라 식별자 확인"]
  v2["어댑터 · 이전 ID·분류로 재등록 시도"]
  v3["어댑터 · 위치와 설정 확인"]
  v4["어댑터 · 외장 등록 시도"]
  v5["어댑터 · 내장 등록 시도"]
  v6["어댑터 · 등록 안 함"]
  v1 -->|"이미 본 식별자"| v2
  v1 -->|"새 식별자"| v3
  v3 -->|"외장 유지"| v4
  v3 -->|"내장 분류"| v5
  v3 -->|"항목 없음"| v6
```

### 내장 카메라의 위치 설정과 등록 점검

내장 카메라로 다룰 카메라가 있으면 설정 파일의 위치 항목을 개발팀과 확인합니다. 카메라가 표의 결과대로 등록되면 정상입니다. 다르게 등록되거나 알림이 없으면 설정 항목과 로그에서 원인을 찾습니다.

### 장치 보고 위치와 설정 위치의 우선순위

장치가 앞면이나 뒷면이라고 보고하는데 설정 값이 다르면, 어댑터는 장치가 보고한 값을 사용합니다. 이때 남는 경고 로그는 `Camera location does not match configuration file`입니다. 설정 값이 우선하는 것은 장치가 외장이라고 보고한 경우입니다.

### 재연결 카메라의 ID·분류와 알림

같은 프로세스 안에서 카메라가 같은 식별자로 다시 연결되면 이전 ID와 분류를 유지합니다. 콜백이 있고 재등록에 성공하면 어댑터는 내장 카메라에 대해서도 `PRESENT` 알림을 보냅니다.

내장으로 분류된 카메라는 다시 연결되어도 어댑터가 보고하는 카메라 개수를 다시 늘리지 않습니다. 내장 카메라는 제거해도 `NOT_PRESENT` 알림을 보내지 않으며, 보고하는 카메라 개수도 줄지 않습니다.

## PRESENT 알림과 열기 성공의 차이

`PRESENT`는 카메라가 등록됐다는 알림입니다. 실제로 열 수 있는지는 열기 요청을 보낸 시점에 결정됩니다.

### PRESENT 전달을 위한 등록 조건

알림을 보내려면 먼저 등록이 성공해야 합니다. 어댑터는 등록 중에 카메라를 잠시 획득해 기능 정보를 읽습니다. 이때 스트림과 메타데이터도 초기화합니다.

스트림은 카메라가 영상을 내보내는 출력 하나입니다. 메타데이터는 여기에서 카메라의 특성을 담는 정보입니다.

획득이나 초기화에 실패하면 카메라는 목록에 추가되지 않고 알림도 없습니다.

등록할 때 콜백이 이미 있으면 `PRESENT`를 바로 받습니다. 콜백보다 먼저 등록된 외장 카메라는 목록에 남아 있다면 콜백을 등록할 때 `PRESENT`를 받습니다. 따라서 먼저 연결했다는 이유만으로 알림을 놓치지는 않습니다.

### 열기 시점의 콜백·목록·사용권 재검사

어댑터는 열기 요청을 받을 때 다음 조건을 다시 검사합니다.

1. 알림 콜백이 등록되어 있어야 합니다.
2. 요청한 ID의 카메라가 목록에 남아 있어야 합니다.
3. 카메라의 독점 사용권을 그때 새로 얻어야 합니다.

알림을 받은 뒤에 이 조건 가운데 하나라도 충족되지 않으면 어댑터는 오류를 돌려줍니다.

### <a id="d9-fig-vendor-present-not-open"></a>등록 시점별 알림과 열기 결과

등록 중 획득이나 초기화에 실패하면 알림이 없으며, 알림을 받은 뒤에도 열기는 실패할 수 있습니다.

그림은 외장 카메라가 `setCallbacks`까지 등록 상태를 유지한 경우에 한정됩니다. 알림 뒤에도 카메라 ID가 목록에 없거나 사용권 획득에 실패하면 열기 오류가 반환됩니다. 등록 중 획득이나 초기화에 실패하면 알림 자체가 없습니다. 콜백 등록 전에 이미 등록된 1000 이상의 외장 카메라 ID가 제거되면 `cameraRemoved`가 null 검사 없이 콜백에 접근할 위험이 있습니다.

```mermaid
flowchart TB
  v1["어댑터 · 외장 카메라 등록"]
  v2["어댑터 · 바로 PRESENT 알림"]
  v3["어댑터 · setCallbacks에서 PRESENT 알림"]
  v4["프레임워크 · 열기 요청"]
  v5["어댑터 · 열기 성공"]
  v6["어댑터 · 오류 반환"]
  v1 -->|"콜백 있음"| v2
  v1 -->|"콜백 없음"| v3
  v2 -->|"알림 수신 후"| v4
  v3 -->|"알림 수신 후"| v4
  v4 -->|"검사 통과"| v5
  v4 -->|"검사 실패"| v6
```

### 알림 수신과 열기 성공의 개별 시험

대상 제품에서 카메라를 연결한 뒤 같은 ID로 열기를 시도합니다. `PRESENT` 수신과 열기 성공을 따로 기록하고, 둘 다 확인해야 정상으로 판정합니다.

알림이 없으면 등록 로그를 확인합니다. 알림이 왔는데 열리지 않으면 열기 오류 코드와 그때의 연결 상태와 다른 앱의 사용 여부를 대조합니다. · [등록과 열기에서 사용권이 바뀌는 시점](#d13-dev-temporary-acquire)

### 알림 후 열기 실패의 제품 동작

알림을 받은 뒤 열기에 실패하는 경우를 제품 동작에 포함해야 합니다. 다시 시도할지와 사용자에게 어떻게 안내할지는 제품에서 정해야 합니다.

## 알림·열기 실패의 진단과 출시 위험

알림이 없거나 열기에 실패했을 때 먼저 확보할 정보와 출시 전에 검토할 위험을 안내합니다.

### 알림 누락의 등록 단계 로그

다음 로그가 있는지 확인합니다. 각 로그는 등록이 어느 단계에서 멈췄는지를 알려 줍니다.

- `Failed to temporarily acquire the camera`: 등록 중에 카메라를 잠시 획득하지 못했습니다.
- `Failed to initialize camera`: 카메라 초기화에 실패해 목록 추가와 알림이 생략되었습니다.
- `HAL configuration file is not valid`: 설정 파일이 잘못되어 내부 초기화가 중단되었습니다. 이때도 모듈 `init`은 성공(0)을 반환합니다.

### 열기 오류 코드별 확인 대상

실패한 시점의 오류 코드와 직전 로그를 함께 확보합니다. 아래 표의 왼쪽 열은 어댑터가 열기 요청에 돌려준 값이고, 오른쪽 열은 먼저 확인할 내용입니다.

| 열기 요청의 결과 | 먼저 확인할 것 |
| --- | --- |
| `-EUSERS` | 이미 열린 카메라인지, 다른 프로세스가 사용 중인지, 장치 자원 획득이 실패했는지 확인합니다. |
| `-ENODEV` | 콜백 등록 여부, ID, 카메라 분리 여부를 확인합니다. |
| 그 밖의 값 | 값을 그대로 기록하고 개발팀에 전달합니다. |

`-EUSERS`라는 값만으로 다른 앱이 사용 중이라고 단정해서는 안 됩니다. 여러 원인이 같은 값으로 바뀌기 때문입니다.

### 연결부터 재연결까지의 시험 기록

개발팀에 대상 제품에서 연결, 알림, 열기, 분리, 재연결을 순서대로 한 번 실행하고 연결할 때마다 다음 항목을 기록해 달라고 요청합니다.

- 카메라 식별자
- HAL ID
- 받은 알림
- 오류 코드와 로그

HAL ID를 로그에 남기려면 HAL의 DEBUG 로그를 켜야 합니다.

### 콜백 등록 전 분리와 사용 중 분리의 위험

다음 두 위험은 출시 전에 반드시 검토해야 합니다.

- 알림 콜백을 등록하기 전에 외장 카메라가 분리되면, 코드상 잘못된 메모리 접근이 일어나는 경로가 있습니다.
- 열려 있는 카메라가 분리될 때의 안전한 종료는 구현이 남은 과제로 표시되어 있습니다.

<a id="doc-10"></a>

For Vendors

# 기존 V4L2 앱의 libcamera 연결

검토용 문서

잘 동작하던 V4L2 촬영 앱을 libcamera 카메라에 붙인다고 생각해 보겠습니다. libcamerify로 실행하면 앱 코드를 그대로 써 볼 수 있습니다. 다만 앱의 호출 방식이 호환 계층의 지원 범위 안에 있어야 합니다.

[앱에서 카메라까지의 연결 경로](#d1-fig-stack) · [원본 fd 하나의 캡처 흐름](#d10-fig-vendors-normal-capture-flow)

## 앱에서 먼저 확인할 호출 지점

`libcamerify`로 앱을 실행하면 호환 계층이 C 라이브러리의 open과 openat 계열 호출을 가로챕니다. 카메라에 연결된 시스템 장치 번호 목록이 `SystemDevices`입니다. 연 노드의 장치 번호가 이 목록에 있어야 해당 카메라에 연결됩니다.

일치하는 카메라가 없으면 실제 장치가 그대로 열리고, libcamerify -d 로그에 No camera found for 메시지와 경로가 남습니다. dup2나 fcntl로 fd를 복제하는 코드는 가로채기 대상이 아니므로 피해야 합니다.

먼저 앱이 장치를 여는 코드를 살펴보고, 연결되지 않았다면 libcamerify -d 로그의 메시지와 경로를 확인하십시오.

지원 대상은 단일 평면 VIDEO_CAPTURE, MMAP 메모리, 스트림 하나입니다. USERPTR, DMABUF 입력, 다중 평면 캡처, 여러 스트림이 필요한 앱은 그대로 연결할 수 없습니다.

QUERYCTRL, G_CTRL, S_CTRL 같은 제어 호출을 포함해 지원 목록에 없는 ioctl은 ENOTTY로 실패합니다. 이런 기능이 꼭 필요하면 libcamera API를 직접 사용하는 구현을 검토하십시오.

앱이 쓰는 ioctl 호출을 아래 지원 목록과 대조하십시오.

meson의 v4l2 옵션이 disabled가 아니면 호환 계층을 빌드합니다. 기본값은 auto이며, 활성화를 명시하려면 -Dv4l2=enabled를 지정합니다.

설치한 뒤에는 libcamerify -d 다음에 앱 실행 명령을 붙여 실행합니다. -d는 호환 계층 로그를 켭니다.

`QUERYCAP`의 driver가 libcamera이면 호환 계층에 연결된 것입니다. 이 결과와 `open` 성공만으로는 카메라 사용권을 얻었는지 판별할 수 없습니다.

촬영을 어디까지 진행했는지에 따라 정리 방법이 달라집니다. `QBUF` 뒤 `STREAMON` 전에 멈췄다면 `STREAMOFF`만으로는 대기 목록이 비지 않습니다. 매핑을 해제하고 count 0의 `REQBUFS`로 버퍼를 해제한 뒤 재구성하십시오.

다른 프로세스가 카메라를 쓰는 상황은 종료해도 되는 별도의 시험 프로세스에서만 확인해 주세요.

로그에 Failed to acquire camera가 있으면 이후 설정 호출을 하지 말고 프로세스를 종료한 뒤 다시 시작해야 합니다. 같은 프로세스에서 닫고 다시 여는 방식은 내부 참조 수가 어긋나 회복 수단이 되지 않습니다.

| 용도 | 지원하는 ioctl, VIDIOC\_ 접두어 생략 |
| --- | --- |
| 장치와 입력 확인 | QUERYCAP, ENUMINPUT, G_INPUT, S_INPUT |
| 우선순위 | G_PRIORITY, S_PRIORITY |
| 포맷 | ENUM_FMT, ENUM_FRAMESIZES, G_FMT, TRY_FMT, `S_FMT` |
| 버퍼 | `REQBUFS`, QUERYBUF, PREPARE_BUF, `QBUF`, `DQBUF`, EXPBUF |
| 스트림과 프레임 간격 | `STREAMON`, `STREAMOFF`, G_PARM, S_PARM |

## 정상 캡처의 호출 순서

앱이 영상 한 장을 받기까지의 순서를 따라가 보겠습니다. 버퍼 설정, 대기, 해제는 처음에 연 원본 fd 하나로 처리하는 것이 안전합니다.

`S_FMT` 뒤에는 돌려받은 포맷과 크기를 다시 읽어야 합니다. 요청한 값이 조정될 수 있기 때문입니다.

`QBUF`는 색인 0부터 차례로 넣습니다. `DQBUF`는 실제 완료된 버퍼를 골라내지 않고 색인을 순서대로 돌려줍니다. 따라서 받은 순서 그대로 같은 색인을 다시 `QBUF`해야 합니다. 영상 처리가 늦게 끝난다는 이유로 반납 순서를 바꾸면 반환 색인과 영상 내용이 어긋날 수 있으므로, 색인과 영상이 맞는지도 시험해 주세요.

### <a id="d10-fig-vendors-normal-capture-flow"></a>원본 fd 하나의 캡처 흐름

```mermaid
flowchart TB
  v1["준비 · 장치와 포맷 설정 · open, QUERYCAP, 포맷과 크기 열거, S_FMT 순으로 호출합니다."]
  v2["버퍼 · MMAP 버퍼 확보 · REQBUFS 뒤 버퍼마다 QUERYBUF와 MMAP을 호출하며 PROT_READ와 MAP_SHARED를 지정합니다."]
  v1 --> v2
  v3["시작 · 버퍼 접수와 시작 · 색인 0부터 QBUF한 뒤 STREAMON을 호출합니다."]
  v2 --> v3
  v4["반복 · 영상 수신과 반납 · poll, DQBUF, 영상 처리, 같은 색인의 QBUF를 반복합니다."]
  v3 --> v4
  v5["종료 · 정지와 자원 해제 · STREAMOFF, 모든 munmap, count 0의 REQBUFS, close 순으로 호출합니다."]
  v4 --> v5
```

## <a id="d10-release-and-errors"></a>반환 count와 해제 조건

`REQBUFS`에 네 개를 요청해도 앱의 배열 크기와 반복 횟수는 반환된 `count`로 정합니다. 영상을 다른 처리부에 넘겼다면 그쪽 사용이 끝난 뒤에만 `QBUF`로 다시 넣거나 해제하십시오.

오류가 나면 실패한 호출과 오류 코드를 호환 계층 로그에서 함께 확인합니다. · [파일별 버퍼 제어 권한](#d25-buffer-ownership)

정지 후 재시작과 해상도 변경은 앱의 실제 호출 순서로 각각 시험합니다. 재시작 중 `STREAMON`이 실패하면 반복하지 말고 `STREAMOFF`, 모든 매핑의 `munmap`, count 0의 `REQBUFS` 순으로 반환값을 확인하며 정리합니다. 성공했다면 첫 `DQBUF`의 완료 기록이 이번 회차이고 영상도 B인지 확인합니다. 이전 회차 기록이나 영상 A가 나오면 실패이며, 기록의 출처를 추적할 수 없으면 판정을 보류합니다. 아래 시험에서는 중지 전후를 A와 B로 표시합니다.

정지 전에 앱이 받아 가지 않은 완료 기록이 있으면 버퍼를 다시 할당해도 첫 `DQBUF`에 이전 회차의 결과가 섞일 수 있습니다. 새 `count`가 더 작으면 내부 배열의 범위를 벗어날 위험도 있습니다.

**재시작 시험**에서는 버퍼 수를 그대로 유지합니다. 정지 전에는 표식 A를 촬영합니다. 촬영을 멈춘 사이에 표식을 B로 바꾼 뒤 다시 시작합니다. 앱 로그에 회차와 버퍼 색인을 남기고 첫 영상의 표식을 확인합니다. B가 보이더라도 완료 기록까지 새것인지는 영상만으로 알 수 없습니다.

시험용 호환 계층에 로그를 추가합니다. Request를 제출할 때 회차를 저장합니다. `requestComplete()`에서는 콜백이 실행된 시점의 회차 대신 저장해 둔 회차를 완료 기록에 붙이고, `updateBuffers()`에서 그 기록이 어느 색인에 반영되는지 추적합니다. 첫 `DQBUF`가 돌려준 색인에 반영된 기록의 회차를 현재 회차와 대조합니다. 두 회차가 일치하고 영상에 B가 보이면 통과입니다. 이전 기록이나 A가 확인되면 실패로 기록합니다. 같은 색인이 다시 쓰일 수 있으므로 기록의 출처를 추적할 수 없다면 판정을 보류합니다.

| 상황 | 앱이 할 일 | 확인할 점 |
| --- | --- | --- |
| `REQBUFS` 성공 | 반환 count만큼 QUERYBUF와 MMAP 수행 | 요청한 개수를 그대로 쓰지 않기 |
| 버퍼를 할당하는 `REQBUFS`의 실패 | 같은 카메라를 연 모든 fd에서 버퍼 ioctl과 MMAP을 중단하고 프로세스 재시작 | 닫고 다시 열기로 회복됐다고 보지 않기 |
| `DQBUF`의 `EAGAIN` | 논블로킹 fd라면 poll로 다시 대기 | 블로킹 여부는 open 때의 설정 기준 |
| ERROR 플래그 | 해당 영상을 정상 결과로 쓰지 않기 | `DQBUF` 성공과 영상 정상 여부 구분 |
| EXPBUF fd 전달 | 받는 쪽 사용 종료 뒤 fd를 따로 닫기 | 반환값이 0이어도 fd 값 확인 |
| `STREAMON` 실패 | `STREAMON` 반복 대신 `STREAMOFF`, munmap, count 0의 `REQBUFS` 수행 | 해제 호출의 반환값도 확인 |
| `STREAMON` 전에 `QBUF`만 하고 정지 | 다시 `QBUF`하기 전에 count 0의 `REQBUFS`로 해제하고 다시 구성 | `STREAMOFF`만으로는 대기 목록이 비지 않음 |
| 캡처 중 정지한 뒤 재시작 | `STREAMOFF`, 모든 munmap, count 0의 `REQBUFS`, `S_FMT`, 새 `REQBUFS`, QUERYBUF와 MMAP, `QBUF`, `STREAMON` 순으로 다시 구성 | 정지 직후 바로 `QBUF`하면 취소된 버퍼에서 ENOMEM이 날 수 있으며, 다시 구성해도 이전 완료 기록이 남을 수 있으므로 재시작을 따로 시험 |
| 버퍼 해제, count 0 | `STREAMOFF`와 모든 munmap 뒤에 요청 | 매핑이나 실행 상태가 남으면 `EBUSY` |
| 해상도 변경과 재설정 | `STREAMOFF`, 모든 munmap, count 0의 `REQBUFS`, `S_FMT`, 새 `REQBUFS` 순으로 호출 | `S_FMT`과 count가 0보다 큰 `REQBUFS`는 매핑과 실행 상태를 대신 막아 주지 않음 |

[앱 지원 기능과 연결 경로](#d1-key-features) · [파일별 제어 권한과 공유 풀](#doc-25)

<a id="doc-11"></a>

For Developers

# 카메라 발견과 첫 프레임

검토용 문서

프로그램에서 `CameraManager`를 시작하는 데 성공해도 카메라 목록은 비어 있을 수 있습니다. 목록에 카메라가 있어도 앱이 사용권을 얻을 수 있는지는 별도로 확인해야 합니다.

`CameraManager::start()`는 전용 관리 스레드가 장치를 조사하고 초기화를 마쳤다고 알릴 때까지 기다립니다. 그사이 장치 종류별 처리를 맡는 파이프라인 핸들러가 `match()`에서 담당 장치를 찾아 Camera를 만들고 등록합니다.

`CameraManager`가 카메라 목록을 관리하고 핸들러가 장치별 구성을 맡으므로, 앱은 공통 창구에서 카메라를 찾아 사용할 수 있습니다. 이후 앱의 촬영 요청은 카메라와 핸들러를 거쳐 처리되고 완료 신호로 앱에 돌아옵니다. · [전체 구조와 한 프레임의 흐름](#d1-architecture)

앱은 `cameras()`로 현재 목록의 복사본을 받은 뒤 `acquire()`로 카메라 사용권을 획득합니다.

획득한 앱은 출력 설정 후보를 만들고 원하는 값을 반영한 뒤 `validate()`로 검증합니다. `Invalid`면 중단하고 `Adjusted`면 바뀐 출력이 요구에 맞는지 확인합니다. `cam`의 `--strict-formats`는 조정도 거절합니다. `configure()`가 성공해야 장치에 설정이 적용됩니다.

설정된 스트림에 맞춰 영상 메모리인 버퍼를 준비합니다. 촬영 한 건을 나타내는 `Request`를 `createRequest()`로 만들고 `addBuffer()`로 스트림과 버퍼를 연결합니다. 완료 신호 `requestCompleted`를 연결하고 카메라의 `start()`가 성공하면 `queueRequest()`로 제출합니다. 설정 적용이나 시작에 실패하면 제출하지 않습니다. 제출 자체가 거절되면 그 요청의 완료를 기다리지 않습니다.

첫 완료 통지가 오면 Request 상태를 봅니다. `RequestCancelled`이면 촬영 성공으로 세지 않습니다. `RequestComplete`이면 사용할 영상 버퍼의 `FrameMetadata::status`를 확인합니다. `FrameSuccess`일 때 그 영상을 정상 프레임으로 셉니다.

`FrameStartup`은 화질이 안정되기 전의 영상이고 `FrameError`는 데이터에 문제가 있는 영상입니다. 둘 다 정상 프레임에서 제외합니다. 계속 촬영하려면 접수된 다른 요청이 있는지 확인합니다. 없다면 카메라가 실행 중이고 버퍼를 다시 쓸 수 있는지 확인한 뒤 다음 요청을 준비해 제출합니다. 접수에 성공해야 다음 완료를 기다릴 수 있습니다. 중지로 취소된 요청은 재시작 전에 제출하지 않습니다.

촬영을 마치면 `stop()`이 0을 반환했는지 확인한 뒤 `release()`를 호출합니다. 중지에 실패하면 반환 단계로 넘어가지 않습니다. `release()`도 0을 반환해야 사용권을 돌려준 것입니다.

처음에는 `CameraManager::start()`부터 읽어 보십시오. 목록이 비어 있다면 조회 함수보다 앞선 매칭과 등록 단계를 살펴보면 됩니다.

[카메라 발견부터 촬영 시작까지 · 핸들러 매칭](#d1-fig-discovery) · [UVC 팩토리 발견에서 매칭 성공까지](#d11-view-registered-handler-paradox)

[스트림 후보와 경로](#doc-16) → [버퍼 할당과 등록](#doc-19) → [Request 제출과 완료](#doc-21)

[제품 구조와 첫 프레임](#doc-3)

## 카메라 발견·등록·사용의 객체 관계

`CameraManager`는 프로그램이 libcamera에 처음 요청을 보내는 창구 객체입니다. libcamera는 카메라를 다루기 위한 오픈 소스 라이브러리입니다. 이 객체는 장치를 찾고 카메라 목록을 관리합니다.

이 일은 관리 스레드라고 부르는 전용 스레드에서 합니다.

장치를 찾는 일은 탐색기가 맡습니다. 탐색기는 시스템에 있는 장치를 하나씩 확인해 모으는 객체입니다.

찾은 장치 가운데 미디어 장치는 `MediaDevice`라는 객체로 표현합니다. 미디어 장치는 커널이 영상 장치의 구성을 알려 주는 단위입니다. 커널은 운영체제의 중심 부분입니다.

파이프라인 핸들러는 장치 종류마다 다른 처리를 맡는 객체이며, 이하에서는 핸들러라고 부릅니다. 예를 들어 `uvcvideo` 핸들러는 USB 영상 장치 표준(UVC)을 따르는 카메라를 맡습니다.

팩토리는 핸들러 객체를 만드는 객체입니다. 팩토리가 등록되어 있어도 담당할 장치를 찾았다는 뜻은 아닙니다.

핸들러는 자신이 맡을 장치를 찾으면 `Camera` 객체를 만들어 카메라 관리자의 목록에 등록합니다. `Camera`는 프로그램이 카메라 한 대를 다룰 때 쓰는 객체입니다.

cam의 실행은 CamApp이 진행하고, 카메라 하나를 선택해 사용하는 일은 CameraSession이 맡습니다.

### 발견과 등록의 책임

```mermaid
flowchart TB
  v1["핸들러"]
  v2["Camera"]
  v3["CameraManager"]
  v4["탐색기"]
  v1 -->|"생성한다"| v2
  v1 -->|"카메라를 등록한다"| v3
  v3 -->|"장치 탐색을 맡긴다"| v4
```

## 카메라 관리자 시작부터 종료까지의 정상 흐름

카메라 관리자를 시작한 뒤 카메라 선택 옵션이 지정되어 있으면 프로그램은 카메라를 선택해 사용권을 획득하고 출력 조건을 준비합니다. 카메라가 목록에 보여도 사용권을 획득할 수 있는지는 별개입니다. 캡처 옵션이 있으면 캡처를 시작하고 작업을 마칠 때 중단합니다. 이후 사용권을 반환하고 카메라 관리자를 종료합니다.

```
manager 시작: 초기화가 끝날 때까지 기다림
목록 조회: 현재 카메라 목록을 복사
선택과 획득: 번호나 ID로 고른 뒤 사용권을 얻음
설정과 Capture: 출력 조건을 정하고 영상을 받음
정리: Capture 중단 후 사용권 반환
종료: manager를 마지막에 멈춤
```

여기에서 ID는 카메라 하나를 다른 카메라와 구별하는 이름입니다.

## 초기화 통지와 목록 조회 시점

`start()`는 카메라 관리자를 시작하는 함수입니다. 이 함수를 호출한 스레드와 장치를 초기화하는 관리 스레드는 서로 다릅니다.

그래서 `start()`는 초기화가 끝났다는 통지를 기다립니다. 호출 스레드가 너무 일찍 목록을 읽지 않게 하기 위해서입니다.

### 호출 스레드와 관리 스레드의 통지 관계

초기화가 끝났다는 통지는 언제 보내고, `CameraManager::start()`는 무엇을 기다린 뒤 결과를 반환할까요?

```mermaid
flowchart TB
  v1["호출 스레드 · 관리 스레드 시작"]
  v2["관리 스레드 · 초기화 완료 통지"]
  v1 -->|"초기화 종료와 결과 게시"| v2
```

통지가 대기보다 먼저 일어나도 문제가 되지 않습니다. 대기하는 쪽은 통지 자체가 아니라 `initialized_`라는 값을 조건으로 확인하기 때문입니다. 이 값은 `mutex_`라는 잠금 객체가 보호합니다.

초기화 결과가 음수가 아니면 0을 반환하고, 음수이면 관리 스레드에 종료를 요청하고 기다린 뒤 오류를 반환합니다.

핸들러는 `registerCamera()` 함수로 카메라를 등록합니다. 이 함수는 관리 스레드에서 목록에 카메라를 넣는 `addCamera()`를 바로 호출합니다.

따라서 최초 매칭 중에 등록에 성공한 카메라는 `start()`가 반환하기 전에 목록에 들어갑니다. 매칭은 핸들러가 자신이 맡을 장치를 찾아 카메라를 구성해 보는 단계입니다.

ID가 기존 카메라와 겹치면 오류를 남기고 카메라를 목록에 넣지 않습니다.

`start()`가 성공해도 모든 장치가 준비되었다는 뜻은 아닙니다. 늦게 준비된 장치는 이후에 관리 스레드에서 다시 매칭될 수 있습니다.

그러므로 장치 추가를 놓치지 않아야 하는 프로그램은 `cameraAdded` 통지도 고려해야 합니다. 카메라가 추가되면 이 통지에 미리 연결해 둔 함수가 호출됩니다. 그 함수에서는 오래 막히는 작업을 하지 않아야 합니다.

## <a id="d11-empty-snapshot-path"></a>빈 카메라 목록의 발생 조건

`cameras()`는 잠금을 잡고 관리자의 현재 목록을 복사합니다. 이 호출이 장치 검색을 다시 시작하지는 않습니다.

`cam -l`이 출력하는 목록은 이 복사본입니다.

### 시작 성공 후 빈 목록 출력

`CamApp`은 카메라 관리자가 성공적으로 시작되면 목록의 머리말을 출력한 뒤 복사한 목록의 항목을 하나씩 보여 줍니다.

```mermaid
flowchart TB
  v1["CamApp · 카메라 관리자 시작"]
  v2["CamApp · 목록 머리말 출력"]
  v3["CameraManager · 현재 카메라 목록 복사"]
  v4["CamApp · 빈 목록 순회 종료"]
  v1 -->|"시작 성공 및 목록 옵션 지정"| v2
  v2 -->|"머리말 출력 후 목록 조회"| v3
  v3 -->|"복사본에 항목 없음"| v4
```

항목이 없으면 반복문이 한 번도 돌지 않으므로 머리말만 남습니다. 반면 `start()`가 실패하면 목록을 출력하는 `run()` 함수까지 가지 않고 오류를 출력합니다.

`start()`가 성공해도 목록이 빌 수 있습니다. 초기화 함수 `init()`은 탐색기를 만들지 못하면 음수 오류 값 `-ENODEV`를 반환합니다. 장치를 확인하는 `enumerate()`가 실패해도 같은 값을 반환합니다. 그림에서는 이 확인 작업을 장치 열거라고 부릅니다.

반면 핸들러의 매칭을 진행하는 `createPipelineHandlers()`는 반환값이 없습니다. 그래서 카메라를 하나도 만들지 못해도 `init()`은 0을 반환합니다.

관리 스레드는 `init()`의 결과를 `status_`라는 값에 담고, 잠금을 푼 뒤에 통지합니다. 호출 스레드는 대기를 마치고 이 값을 읽습니다.

### 카메라 목록의 초기화·조회·종료 흐름

그림에서 시작에 실패한 경로와 시작 후 등록된 카메라가 없어 빈 목록을 돌려준 경로를 구분해 보십시오. · [팩토리별 매칭 종료 조건](#d12-match-loop)

```mermaid
flowchart TB
  v1["01 CamApp 호출 스레드 · start#40;#41; 호출"]
  v2["02 CamApp 호출 스레드 · 대기 시작"]
  v3["03 관리 스레드 · 탐색기 생성·장치 열거"]
  v4["07 CamApp 호출 스레드 · 대기 종료·status#95; 읽기"]
  v5["04 관리 스레드 · match#40;#41; 반복 시도"]
  v6["06 관리 스레드 · 결과 설정·잠금 해제 후 통지"]
  v1 -->|"호출 스레드의 대기"| v2
  v1 -->|"관리 스레드 시작"| v3
  v2 -->|"조건 확인"| v4
  v3 -->|"열거 성공, 팩토리 있음"| v5
  v3 -->|"열거 실패 또는 팩토리 없음"| v6
```

매칭을 시도하는 함수는 `match()`입니다. 카메라 관리자는 팩토리 하나에 대해 시도할 때마다 핸들러를 새로 만들어 이 함수를 호출합니다. `true`가 반환되면 또 다른 핸들러를 만들어 다시 시도하고, `false`가 반환되면 그 팩토리의 반복을 끝냅니다.

```mermaid
flowchart TB
  v1["04 관리 스레드 · match#40;#41; 반복 시도"]
  v2["05 파이프라인 핸들러 · 카메라 목록 등록"]
  v3["06 관리 스레드 · 결과 설정·잠금 해제 후 통지"]
  v1 -->|"카메라 등록#40;선택#41;"| v2
  v1 -->|"등록 없이 반환, 다음 시도 있음"| v1
  v1 -->|"false, 남은 팩토리 없음#40;등록 없음 가능#41;"| v3
  v2 -->|"추가 등록"| v2
  v2 -->|"match#40;#41; 반환, 다음 시도 있음"| v1
  v2 -->|"false, 남은 팩토리 없음"| v3
```

통지한 뒤 관리 스레드는 결과에 따라 다르게 움직입니다. 성공하면 `exec()`에 들어가 도착하는 메시지를 처리합니다. 실패하면 `cleanup()`으로 목록과 탐색기를 정리하고 끝납니다.

호출 스레드는 관리 스레드에 종료를 요청할 때 `exit()`를, 종료를 기다릴 때 `wait()`를 호출합니다. 초기화 실패 시에는 `start()` 안에서, 정상 종료 시에는 `CameraManager::stop()` 안에서 두 함수를 호출합니다.

```mermaid
flowchart TB
  v1["06 관리 스레드 · 결과 설정·잠금 해제 후 통지"]
  v2["07 CamApp 호출 스레드 · 대기 종료·status#95; 읽기"]
  v3["08 관리 스레드 · 통지·cleanup#40;#41; 후 종료"]
  v4["14 관리 스레드 · 통지 후 exec#40;#41; 처리"]
  v5["09 CamApp 호출 스레드 · exit#40;#41;·wait#40;#41; 호출"]
  v6["11 CamApp 호출 스레드 · 목록 머리말 출력"]
  v7["15 CamApp 호출 스레드 · stop#40;#41;에서 exit#40;#41;·wait#40;#41;"]
  v1 -->|"완료 조건 충족"| v2
  v1 -->|"초기화 실패"| v3
  v1 -->|"초기화 성공"| v4
  v2 -->|"status 음수"| v5
  v2 -->|"성공, -l 지정"| v6
  v2 -->|"성공, -l 미지정#40;run#40;#41;의 나머지 처리 후#41;"| v7
```

초기화가 실패한 경우에는 관리 스레드가 끝난 것을 확인한 뒤에 오류를 출력합니다.

```mermaid
flowchart TB
  v1["08 관리 스레드 · 통지·cleanup#40;#41; 후 종료"]
  v2["09 CamApp 호출 스레드 · exit#40;#41;·wait#40;#41; 호출"]
  v3["10 CamApp 호출 스레드 · 오류 출력·실패 종료"]
  v1 -->|"관리 스레드 종료"| v3
  v2 -->|"대기 완료 후 반환"| v3
```

성공하고 `-l`을 지정한 경우에는 복사본의 항목마다 번호와 이름을 출력합니다.

```mermaid
flowchart TB
  v1["11 CamApp 호출 스레드 · 목록 머리말 출력"]
  v2["12 CamApp 호출 스레드 · cameras#40;#41; 복사본 받기"]
  v3["13 CamApp 호출 스레드 · 항목별 번호·이름 출력"]
  v4["15 CamApp 호출 스레드 · stop#40;#41;에서 exit#40;#41;·wait#40;#41;"]
  v1 -->|"목록 요청"| v2
  v2 -->|"복사본 반복"| v3
  v3 -->|"run#40;#41;의 나머지 처리 후"| v4
```

종료 요청을 받으면 `exec()`가 끝납니다. 이어서 관리 스레드가 `cleanup()`을 실행하고 종료합니다.

```mermaid
flowchart TB
  v1["14 관리 스레드 · 통지 후 exec#40;#41; 처리"]
  v2["15 CamApp 호출 스레드 · stop#40;#41;에서 exit#40;#41;·wait#40;#41;"]
  v3["16 관리 스레드 · exec#40;#41;·cleanup#40;#41; 후 종료"]
  v1 -->|"exec#40;#41; 종료"| v3
  v2 -->|"종료 요청"| v3
```

목록이 비는 분기에는 다음과 같은 것들이 있습니다. udev는 Linux에서 장치의 연결과 분리를 감지하는 시스템 구성 요소이며, libcamera는 이를 이용해 장치를 찾습니다. 의존성 노드는 미디어 장치를 사용하기 전에 먼저 준비되어야 하는 장치 접근 지점입니다.

| 가능한 분기 | 목록에 나타나는 결과 |
| --- | --- |
| 맞는 장치가 없거나 읽지 못해 건너뜁니다. | 핸들러가 매칭할 대상이 없습니다. |
| udev 탐색에서 장치가 의존성 노드를 기다립니다. | 조회한 시점에는 아직 카메라가 목록에 없고, 나중에 추가될 수 있습니다. |
| 설정한 핸들러 목록에 필요한 이름이 없습니다. | 그 핸들러를 시도하지 않습니다. |
| `match()`가 `false`를 반환합니다. | 그 시도에서는 카메라가 만들어지지 않습니다. |
| 조회하기 전에 카메라가 제거됩니다. | 복사본에 포함되지 않습니다. |

이 표가 원인의 전부는 아닙니다. 빈 목록 하나로는 어느 분기였는지 알 수 없습니다.

UVC 핸들러에는 주의할 점이 하나 더 있습니다. 후보 장치의 초기화가 실패해 `match()`가 `false`를 반환하면 `uvcvideo` 팩토리의 반복이 끝납니다. 따라서 그 호출에서는 뒤에 있는 UVC 후보를 시도하지 않습니다.

## 핸들러 팩토리 발견 로그와 빈 목록

DEBUG는 프로그램의 내부 동작까지 자세히 기록하는 로그 수준입니다. 이 수준의 로그에는 핸들러 이름이 보이는데 카메라는 한 대도 없을 수 있습니다.

```
Found registered pipeline handler 'uvcvideo'
Found registered pipeline handler 'vimc'
Available cameras:
```

이 결과는 모순이 아닙니다. `Found registered`는 시도할 수 있는 팩토리를 찾았다는 기록이며, `match()`를 호출하기 전에 남습니다. 이 문구는 시도할 핸들러의 이름과 순서를 정하는 선호 목록이 설정되지 않은 경로에서 출력됩니다.

### <a id="d11-view-registered-handler-paradox"></a>UVC 팩토리 발견에서 매칭 성공까지

카메라가 생기려면 팩토리를 찾은 뒤에도 여러 단계가 성공해야 합니다. UVC 핸들러는 `match()` 안에서 장치를 맡고 데이터를 초기화한 다음 카메라 등록을 요청합니다.

팩토리를 발견하는 단계와 카메라를 등록하는 단계는 다릅니다. 장치 확보나 초기화에 실패하면 등록 전에 `false`를 반환합니다. ID가 중복된 카메라도 목록에 추가되지 않습니다.

```mermaid
flowchart TB
  v1["CameraManager · 등록된 UVC 팩토리 발견"]
  v2["UVC 핸들러 · 장치 확보와 데이터 초기화"]
  v3["UVC 핸들러 · 카메라 등록 요청"]
  v4["UVC 핸들러 · 매칭 성공 반환"]
  v1 -->|"핸들러 생성 후 match 호출"| v2
  v2 -->|"장치 확보와 초기화 성공"| v3
  v3 -->|"등록 요청 뒤 남은 설정 진행"| v4
```

매칭이 성공하면 `matched`가 들어간 줄이 남습니다. 카메라가 목록에 추가되면 `Adding camera`로 시작하는 줄이 남습니다. 따라서 빈 목록을 조사할 때에는 `Found registered` 줄과 이 두 줄을 구분해서 확인해야 합니다.

두 줄이 없다는 사실만으로는 `match()`가 성공하지 못한 이유까지 알 수 없습니다.

`vimc`는 실제 카메라 없이 시험하는 데 쓰는 가상 미디어 드라이버입니다. 이 이름의 팩토리를 찾았다는 기록이 `vimc` 장치가 있다는 뜻은 아닙니다.

## <a id="d11-selection-acquire-fork"></a>카메라 객체 선택과 사용권 획득 실패

`CameraSession`은 먼저 카메라 객체를 고르고, 고른 뒤에만 획득합니다. 두 단계의 실패 메시지는 서로 다릅니다.

선택은 다음 순서로 진행합니다.

1. 입력 전체가 0보다 큰 숫자이면 1부터 세는 번호로 해석하고, `cameras()` 복사본에서 찾습니다.
2. 찾지 못했으면 같은 문자열을 ID로 삼아 `get()` 함수로 찾습니다.
3. 그래도 없으면 `Camera … not found`를 출력하고 생성자를 끝냅니다.

객체를 찾으면 `acquire()`를 호출해 카메라 사용권을 얻습니다. 반환값이 0이 아니면 `Failed to acquire camera …`가 출력됩니다.

```
번호로 해석되면 목록 복사본에서 찾기
없으면 같은 문자열을 ID로 찾기
그래도 없으면 선택 실패로 끝내기
찾았으면 획득 시도
획득이 실패하면 실패 Message를 남기고 끝내기
```

`acquire()`는 먼저 카메라의 연결과 상태를 검사합니다. 검사를 통과하면 핸들러에 획득 작업을 맡깁니다.

핸들러는 첫 사용자일 때 미디어 장치를 잠근 뒤 핸들러 종류별 준비 작업을 진행합니다. 성공하면 사용 횟수(`useCount_`)를 늘리고 `true`를 반환합니다.

첫 획득이 중간에 실패하면 잠금을 되돌립니다. 핸들러가 `true`를 반환하면 카메라는 `Acquired` 상태가 됩니다. `CameraSession`은 설정 후보를 만들고 명령행 옵션을 반영한 뒤 검증합니다. 이 단계에서는 아직 장치를 설정하지 않습니다. 이후 세션을 시작할 때 `configure()`를 호출합니다.

세션 생성이 실패하면 `CamApp`은 `Failed to create camera session`을 출력하고 `-EINVAL`을 반환합니다. `-EINVAL`은 값이나 요청이 올바르지 않음을 알리는 오류 값입니다. 성공하면 첫 번째 카메라를 `cam0`이라는 이름으로 출력합니다.

`CameraSession`의 소멸자는 `camera_`에 카메라 객체가 있으면 사용권을 돌려주는 `release()`를 호출합니다.

### 선택·획득·설정의 실패 분기

아래 그림은 카메라를 획득하는 코드의 분기를 보여 줍니다.

```mermaid
flowchart TB
  v1["01 CameraSession · 번호·ID로 카메라 탐색"]
  v2["02 CameraSession · not found 출력·반환"]
  v3["03 CameraSession · acquire#40;#41; 호출"]
  v4["04 Camera · 연결·상태 검사"]
  v5["13 CamApp · 오류 출력·-EINVAL 반환"]
  v1 -->|"객체 없음"| v2
  v1 -->|"객체 있음"| v3
  v2 -->|"세션 생성 실패#40;해제할 객체 없음#41;"| v5
  v3 -->|"검사 시작"| v4
```

```mermaid
flowchart TB
  v1["04 Camera · 연결·상태 검사"]
  v2["05 PipelineHandler · 미디어 장치 잠금"]
  v3["06 PipelineHandler · acquireDevice#40;#41; 호출"]
  v4["09 CameraSession · 획득 실패 출력·반환"]
  v5["07 PipelineHandler · 장치 잠금 되돌리기"]
  v6["08 PipelineHandler · ++useCount#95;·true 반환"]
  v1 -->|"검사에서 거절"| v4
  v1 -->|"검사 통과"| v2
  v2 -->|"잠금 실패"| v5
  v2 -->|"잠금 성공 또는 기존 사용자 있음"| v3
  v3 -->|"실패, useCount#95;#61;#61;0"| v5
  v3 -->|"실패, useCount#95;#62;0"| v4
  v3 -->|"성공"| v6
```

```mermaid
flowchart TB
  v1["07 PipelineHandler · 장치 잠금 되돌리기"]
  v2["08 PipelineHandler · ++useCount#95;·true 반환"]
  v3["09 CameraSession · 획득 실패 출력·반환"]
  v4["10 Camera · Acquired 전환·0 반환"]
  v5["11 CameraSession · 설정 생성·수정·검증"]
  v6["13 CamApp · 오류 출력·-EINVAL 반환"]
  v1 -->|"false 반환"| v3
  v2 -->|"true 반환"| v4
  v3 -->|"세션 생성 실패"| v6
  v4 -->|"획득 성공"| v5
```

```mermaid
flowchart TB
  v1["11 CameraSession · 설정 생성·수정·검증"]
  v2["12 CameraSession · 설정 실패 출력·반환"]
  v3["13 CamApp · 오류 출력·-EINVAL 반환"]
  v4["14 CamApp · cam0 출력·다음 처리"]
  v5["15 CameraSession 소멸자 · release#40;#41; 호출·상태별 처리"]
  v1 -->|"설정 실패"| v2
  v1 -->|"설정 성공"| v4
  v2 -->|"세션 생성 실패"| v3
  v3 -->|"camera#95;가 있으면 소멸"| v5
  v4 -->|"실행이 끝나고 세션 소멸"| v5
```

`Failed to create camera session`이라는 문구만으로는 선택, 획득, 설정 중 어느 단계에서 실패했는지 알 수 없습니다.

예를 들어 목록이 비어 있고 ID가 `1`인 카메라도 없을 때 `cam -c 1`을 실행하면, 선택 순서의 3번에서 끝납니다. `acquire()`는 호출되지 않으므로 함께 나오는 `Failed to create camera session`을 획득 실패의 증거로 쓰면 안 됩니다.

실행할 때는 원인 메시지가 먼저 나옵니다. 그러나 표준 오류 출력(`cerr`)과 표준 출력(`cout`)을 합쳐 수집하면 순서가 바뀌어 보일 수 있습니다.

`cam`은 획득 실패 메시지에 오류 번호를 싣지 않습니다. 그래서 전체 출력에서 앞뒤의 원인 메시지를 함께 확인해야 합니다.

획득이 거절되는 지점은 다음과 같습니다. `Available`은 카메라가 아직 획득되지 않은 상태를 나타냅니다. `-EBUSY`는 호출자가 카메라를 획득할 수 없음을 알리는 오류 값입니다.

| 거절된 지점 | 반환값 | 구분에 쓸 로그 |
| --- | --- | --- |
| 연결이 끊긴 카메라 | `-ENODEV` | 이 검사는 별도의 로그를 남기지 않습니다. |
| 상태가 `Available`이 아닌 카메라 | `-EBUSY` | `Camera in … state trying … requiring state Available` 형태 |
| 핸들러의 획득 실패 | `-EBUSY` | `Pipeline handler in use by another process` |

마지막 문구는 표현 그대로 믿으면 안 됩니다. 핸들러가 `false`를 반환하면 그 이유와 관계없이 이 문구가 출력됩니다.

UVC에서는 장치를 잠그지 못한 경우뿐 아니라 비디오 장치를 열지 못한 경우도 여기에 해당합니다. 장치를 여는 과정에서는 장치를 열고 기능을 조회하며, Linux 영상 장치 인터페이스인 V4L2의 버전과 스트리밍 지원 여부도 검사합니다.

따라서 `-EBUSY`만으로는 다른 프로세스가 카메라를 점유했다고 확정할 수 없습니다.

목록의 번호는 고정 식별자가 아닙니다. 장치가 추가되거나 제거되면 같은 번호가 다른 카메라를 가리킬 수 있습니다. 또한 목록에서 객체를 받아 두었더라도 이후의 획득 성공은 보장되지 않습니다.

## 카메라 사용권의 획득 단계와 반환 책임

'점유'라고 부를 수 있는 단계는 세 가지이므로 섞지 않아야 합니다.

| 단계 | 하는 일 |
| --- | --- |
| `MediaDevice::acquire()` | 매칭 중에 핸들러가 장치를 맡아, 다른 핸들러의 검색에서 제외되게 합니다. |
| `MediaDevice::lock()` | 카메라를 획득할 때 다른 libcamera 인스턴스와 겹치지 않도록 장치를 잠급니다. 기다리지 않고 바로 성공이나 실패를 반환합니다. |
| `Camera::acquire()` | 위의 잠금과 핸들러 작업이 성공하면 카메라 상태를 `Acquired`로 바꿉니다. |

`Camera::acquire()`는 핸들러의 스레드에 작업을 맡기고 결과가 나올 때까지 기다립니다. 이미 그 스레드에서 실행 중이라면 작업을 바로 실행합니다. 이 함수의 주석에 있는 '막히지 않는다'는 말은 점유가 풀리기를 기다리지 않는다는 뜻으로 해석합니다.

핸들러는 카메라 획득에 성공할 때마다 사용 횟수를 늘리고, 사용권을 반환할 때에는 마지막 사용자인 경우에만 잠금을 풉니다. 그래서 같은 프로세스에서는 한 핸들러에 속한 카메라들을 함께 획득할 수 있습니다.

반환과 종료를 다루는 함수 가운데 이름이 같은 것이 있습니다. `Camera::stop()`은 한 카메라의 캡처를 중단합니다. `CameraManager::stop()`은 카메라 관리자를 종료합니다.

사용권을 돌려주는 함수는 `release()`입니다. 정리 책임은 다음 순서로 확인합니다.

1. 카메라가 캡처 실행 중(`Running`)이면, 캡처를 제어하는 프로그램 코드가 먼저 `Camera::stop()`을 호출하고 반환값이 0인지 확인합니다.
2. 획득에 성공한 쪽이 `release()`를 호출하고 반환값을 확인합니다. `Running`인 카메라의 반환은 `-EBUSY`로 거절됩니다.
3. 프로그램이 보관한 카메라 참조를 내려놓습니다.
4. 모든 카메라를 카메라 관리자에 돌려준 뒤에 `CameraManager::stop()`을 호출합니다.

### 캡처 정지에서 사용권 반납까지

`Running`에서 호출한 `Camera::stop()`은 핸들러의 중단 작업이 끝날 때까지 기다립니다.

```mermaid
flowchart TB
  v1["Camera · 캡처 정지 시작"]
  v2["Camera · 캡처 정지 완료"]
  v3["Camera · 카메라 사용권 반납"]
  v1 -->|"핸들러의 정지 작업 반환"| v2
  v2 -->|"호출자의 release 요청"| v3
```

Request는 캡처에 쓸 메모리와 설정값을 담아 카메라에 넣는 작업 단위입니다. 캡처를 중단하면 대기 중인 Request는 취소되어 오류 상태로 완료됩니다. 그 뒤에 카메라는 출력 설정을 마친 상태인 `Configured`가 됩니다.

`cam`의 정상 흐름에서는 `CameraSession::stop()`이 `Camera::stop()`을 호출한 뒤 `CameraSession`의 소멸자가 `release()`를 호출합니다. 세션은 `run()`의 지역 객체이므로 `CameraManager::stop()`보다 먼저 정리됩니다.

`CameraManager::stop()`은 관리 스레드에 종료를 요청하고 기다립니다. 관리 스레드는 목록을 비우고 미뤄 둔 객체를 삭제한 뒤 탐색기를 제거합니다. 이 함수를 호출한 뒤에는 참조가 남아 있더라도 그 참조로 카메라를 사용하지 않아야 합니다.

예외와 주의점은 다음과 같습니다.

`Camera::stop()`과 `release()`는 카메라 상태에 영향을 주는 다른 함수와 겹치지 않도록 호출자가 동기화해야 합니다.

실행 중이 아닌 카메라에 `Camera::stop()`을 호출하면, 분리 여부를 검사하기 전에 0을 반환하고 아무 일도 하지 않습니다. 따라서 반환값 0만으로는 이번 호출이 캡처를 중단했다고 판단할 수 없습니다. 함수 주석에는 실행 중이 아닐 때의 `-EACCES` 오류도 적혀 있지만, 이 코드의 구현은 0을 반환합니다.

오류가 반환되면 성공으로 처리해서는 안 됩니다. `Camera::stop()`이 실패했다면 캡처 중단이 완료되었다고 보지 않습니다. `release()`가 실패했다면 카메라가 반환되었다고 보지 않습니다.

함수 주석은 분리된 카메라에 대한 `Camera::stop()`의 오류로 `-ENODEV`를 명시합니다. 다만 실행 중이 아닌 경우에는 0이 먼저 반환됩니다.

`release()`의 상태 검사에는 분리를 허용하는 인자가 전달됩니다. 그러나 이것이 `Running`에서의 반환까지 허용한다는 뜻은 아닙니다.

`cam`의 오류 처리를 일반 프로그램의 기준으로 삼으면 안 됩니다. `cam`은 `Camera::stop()`이 실패해도 메시지만 출력하고 자원 정리를 계속합니다. `release()`의 반환값은 확인하지 않습니다.

또한 어느 세션의 시작이 실패해 `run()`이 일찍 반환하면, 앞서 시작한 세션의 `CameraSession::stop()` 호출을 건너뜁니다. 일반 프로그램은 이런 실패 경로에서도 이미 시작한 카메라를 중단하고 각 반환값을 확인해야 합니다.

`CameraSession`의 소멸자는 획득 성공 여부가 아니라 카메라 객체가 있는지를 보고 `release()`를 호출합니다. 획득하지 않은 `Available` 상태라면 0을 반환하고 끝납니다.

그러나 여러 사용자가 같은 `Camera` 객체를 공유하는 프로그램에서는 획득에 실패한 쪽이 사용권 반환을 호출하지 않도록 설계하는 편이 안전합니다.

## 획득 오류 로그 변경의 확인 지점

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 책임을 나눈 효과 | 카메라 객체를 고르는 단계와 고른 객체를 획득하는 단계가 나뉘어 있어, 서로 다른 실패 메시지로 멈춘 구간을 좁힐 수 있습니다. |
| 처음 열 코드 | `CameraSession`에서 번호나 ID로 객체를 고른 뒤 `acquire()`를 호출하는 순서를 먼저 확인해 주십시오. |
| 변경 예시 | 획득 실패 메시지에 오류 번호를 추가해 달라는 요구라면, `Failed to acquire camera …`를 출력하는 곳에서 `acquire()`의 반환값을 함께 남기는지 점검해 주십시오. |
| 영향 범위 | 오류 번호를 출력해도 `-EBUSY`는 상태 거절과 핸들러의 획득 실패에 모두 쓰이므로, 앞뒤의 원인 로그를 계속 함께 확인해야 합니다. |
| 회귀 시험 | 시험할 때는 빈 목록에서 `cam -c 1`을 실행하면 `Camera 1 not found`가 나오는지 확인합니다. 획득이 거절되는 조건에서는 실패 메시지에 반환값이 함께 나오는지도 확인합니다. |

[카메라 객체 선택과 사용권 획득 실패](#d11-selection-acquire-fork)

[cam 호출과 파일 저장](#doc-22)

[설정과 지연 측정](#doc-14)

[빌드와 기여·코드 색인](#doc-15)

<a id="doc-12"></a>

For Developers

# 핸들러 선택과 장치 점유

검토용 문서

파이프라인 핸들러는 카메라에 필요한 장치를 찾아 하나의 촬영 경로로 연결합니다. 카메라 관리자는 핸들러의 `match()`를 호출해 이 핸들러가 맡을 수 있는 장치 조합을 찾습니다.

핸들러를 만드는 객체를 팩토리라고 합니다. 관리자는 `REGISTER_PIPELINE_HANDLER`로 등록된 팩토리의 `create()`로 핸들러를 하나 만든 뒤 `match()`를 호출합니다. 핸들러는 필요한 장치를 점유하고 카메라 등록을 시도합니다.

`match()`가 `true`를 반환하면 관리자는 같은 팩토리에서 핸들러를 하나 더 만듭니다. 아직 다른 핸들러가 맡지 않은 장치 조합이 더 있는지 찾기 위해서입니다. `false`를 반환하면 해당 팩토리의 반복을 마칩니다.

점유는 핸들러가 장치를 사용 중이라고 표시하는 일입니다. 다음 핸들러는 `busy()`가 참인 장치를 건너뜁니다. 앱이 `Camera::acquire()`로 얻는 카메라 사용권은 이 장치 점유와 별개입니다.

등록된 Camera는 핸들러를 계속 붙잡습니다. 다만 중복 ID로 등록이 모두 거절되고 다른 강한 참조가 없으면 장치가 다시 반환될 수 있으므로 같은 장치를 반복해서 시도하는지 확인해야 합니다.

[공개 API와 장치별 처리의 책임 · 파이프라인 핸들러](#d1-fig-architecture) · [match() 반환값에 따른 재시도와 종료](#d12-fig-match-loop)

[새 보드·핸들러·IPA](#doc-4)

## 핸들러 관련 객체와 처리 흐름

### 관리자·열거기·핸들러의 역할 관계

libcamera에서 장치를 찾고 카메라 목록을 관리하는 객체는 `CameraManager`이며, 아래에서는 관리자라고 부릅니다. 관리자는 전용 스레드에서 일합니다.

관리자는 열거기를 사용합니다. 열거기는 시스템의 장치를 조사하여 목록으로 가지고 있는 객체입니다.

목록에는 미디어 장치가 담깁니다. `MediaDevice`는 커널의 미디어 장치 하나를 libcamera 안에서 나타내는 객체입니다.

미디어 장치는 엔티티라고 부르는 구성 요소들로 이루어집니다. 엔티티 가운데에는 장치 노드가 있는 것이 있습니다. 장치 노드는 엔티티를 열어 사용할 수 있게 운영체제가 제공하는 접근 지점입니다.

장치 종류마다 다른 처리를 맡는 객체는 파이프라인 핸들러이며, 아래에서는 핸들러라고 부릅니다. 팩토리는 핸들러를 새로 만드는 객체입니다.

핸들러는 맡을 장치를 찾으면 `Camera` 객체를 만듭니다. 앱은 이 객체로 카메라를 사용합니다.

### 등록·사용·반환의 정상 흐름

1. 팩토리가 팩토리 목록에 등록됩니다.
2. 관리자가 장치를 열거합니다. 열거는 시스템의 장치를 조사하여 목록으로 만드는 일입니다.
3. 관리자가 팩토리를 골라 핸들러를 만듭니다.
4. 핸들러가 장치를 찾아 점유합니다. 점유는 그 장치를 쓰고 있다는 표시를 남기는 일입니다.
5. 핸들러가 카메라를 관리자에 등록합니다.
6. 앱이 카메라를 획득하여 사용하고 해제합니다. 획득은 사용권을 얻는 일입니다.
7. 카메라와 핸들러가 삭제되면서 장치의 점유가 풀립니다.

## 팩토리 등록

팩토리 등록은 핸들러를 만들 수 있는 객체를 명단에 올리는 일입니다. 명단에 있다고 해서 담당할 장치를 찾았다는 뜻은 아닙니다.

누가 핸들러를 만들 수 있는지가 먼저 정해지므로, 등록은 장치를 찾는 단계보다 앞에 있습니다.

1. Macro가 정적 팩토리 객체를 선언합니다. Macro는 컴파일하기 전에 정해진 코드로 바뀌는 C++의 이름이며, 여기에서 쓰는 것은 `REGISTER_PIPELINE_HANDLER`입니다.
2. 팩토리의 기반 클래스는 생성자에서 팩토리를 등록하는 함수를 호출합니다. 이 클래스의 이름은 `PipelineHandlerFactoryBase`입니다.
3. 등록 함수 `registerType()`은 팩토리를 목록 끝에 추가합니다.
4. 이 목록은 `factories()` 함수가 돌려줍니다.

선언되는 객체의 타입은 `PipelineHandlerFactory`입니다.

나중에 핸들러가 필요하면 팩토리의 `create()` 함수를 호출합니다. 팩토리는 내부의 `createInstance()`로 새 핸들러를 만들고 이름을 붙여 공유 포인터로 돌려줍니다.

장치를 찾는 `match()`는 `create()` 단계에서 호출되지 않습니다.

팩토리 목록은 함수 안의 정적 변수이므로 처음 사용할 때 초기화됩니다. 소스 주석에 따르면 미디어 링크 순서에 의존하지 않고 목록을 초기화하기 위한 방식입니다.

장치 전용 처리를 핸들러에 두는 구조는 공통 부분과 장치 전용 부분을 나누려는 설계 의도에 따른 것입니다.

다만 정적 변수를 쓴다고 해서 팩토리 **사이의** 등록 순서까지 보장되지는 않습니다. 팩토리 이름이 겹치는지도 검사하지 않습니다.

### 자기 등록과 이름 조회를 거친 핸들러 생성

관리자가 등록된 팩토리를 나중에 조회하는 방법은 설정에 따라 다릅니다. 아래에서는 시도할 핸들러의 이름과 순서를 적은 설정 값을 우선 목록이라고 부릅니다.

우선 목록이 있으면 목록의 이름으로 팩토리를 조회합니다. 목록이 없으면 등록 순서대로 모든 팩토리를 시도합니다. 아래 그림은 우선 목록이 있는 경로만 보여 줍니다.

```mermaid
flowchart TB
  v1["정적 팩토리 · 자기 등록 요청"]
  v2["등록 함수 · 팩토리 목록에 추가"]
  v3["관리자 · 이름으로 팩토리 조회"]
  v4["팩토리 · 새 핸들러 생성"]
  v1 -->|"기반 생성자 실행"| v2
  v2 -->|"이후 관리자 초기화, 우선 목록 있음"| v3
  v3 -->|"일치하는 이름 발견"| v4
```

## 팩토리 선택 순서

팩토리 선택은 관리자가 어느 팩토리를 어떤 순서로 시도할지 정하는 일입니다.

관리자의 초기화 함수 `CameraManager::Private::init()`은 먼저 `IPAManager` 객체를 만듭니다. IPA는 화질 설정값을 계산하는 영상 처리 알고리즘 모듈입니다.

이어서 열거기를 만들고 장치를 열거합니다. 열거기 생성이나 열거에 실패하면 오류 값 `-ENODEV`를 반환합니다.

성공하면 팩토리를 선택하는 `createPipelineHandlers()` 함수를 호출합니다. 그 뒤에 열거기의 신호를 같은 함수에 연결합니다. 신호는 연결해 둔 함수를 실행시키는 알림이며, 여기에서 연결하는 것은 `devicesAdded`입니다. 따라서 이 신호가 발생하면 팩토리 선택부터 다시 수행합니다.

선택 방법은 우선 목록이 있는지에 따라 나뉩니다. 우선 목록에 해당하는 설정 값은 `pipelines_match_list`입니다.

- **값이 있으면** 목록 순서대로 이름에 맞는 팩토리를 찾습니다. 찾는 함수는 `getFactoryByName()`입니다. 찾지 못한 이름은 건너뛰고, 목록을 마치면 반환합니다. 목록 밖의 팩토리는 시도하지 않습니다.
- **값이 없으면** 등록 목록의 순서대로 모든 팩토리를 시도합니다.

GlobalConfiguration은 사용자 설정 파일과 전역 후보를 순서대로 찾습니다. 비어 있지 않은 환경 변수가 있으면 그 값으로 목록을 덮어씁니다. 파일이 없으면 다음 후보를 찾지만 열기나 해석 오류 또는 버전 불일치가 나면 탐색을 끝냅니다.

팩토리를 하나 고르면 관리자는 매칭을 시도합니다. 매칭은 핸들러가 자신이 맡을 장치를 찾아 카메라를 구성해 보는 단계입니다.

반복 매칭에서는 같은 팩토리로 새 핸들러를 만들어 매칭하는 과정을 되풀이합니다. 매칭이 한 번 실패하면 반복을 끝내고 다음 이름이나 다음 팩토리로 넘어갑니다.

### 우선 목록 유무에 따른 시도 경로

반복 매칭이 끝나면 다음 이름이나 다음 팩토리를 시도합니다. 목록이 있는 경로에서는 전체 팩토리 경로로 돌아가지 않습니다.

```mermaid
flowchart TB
  v1["관리자 · 목록 값 확인"]
  v2["관리자 · 이름 검색"]
  v3["관리자 · 등록 순서 선택"]
  v4["관리자 · 반복 매칭"]
  v5["관리자 · 이름 건너뛰기"]
  v6["관리자 · 반환"]
  v1 -->|"있음"| v2
  v1 -->|"없음"| v3
  v2 -->|"찾음"| v4
  v2 -->|"못 찾음"| v5
  v3 -->|"순서대로"| v4
  v4 -->|"남은 이름 있음"| v2
  v4 -->|"남은 팩토리 있음"| v3
  v4 -->|"남은 것 없음"| v6
  v5 -->|"남은 이름 있음"| v2
  v5 -->|"남은 이름 없음"| v6
```

매칭이 하나도 성공하지 않아도 `init()`은 0을 반환합니다.

## <a id="d12-match-loop"></a>새 핸들러를 사용하는 반복 매칭

관리자의 `pipelineFactoryMatch()` 함수는 팩토리 하나를 받아 매칭을 반복합니다. 반복할 때마다 **새 핸들러를 만들고** 매칭을 시도합니다. `true`이면 한 번 더 시도하고, 첫 `false`에서 끝냅니다.

이 반복에서 **성공은 핸들러의 매칭 성공**을 뜻합니다. `matched`가 기록돼도 ID가 중복되면 관리자가 카메라 등록을 거절할 수 있습니다. 등록까지 확인하려면 대상 ID의 `cameraAdded` 신호와 관리자의 중복 ID 오류를 대조합니다.

```
반복:
    Factory로 새 Handler 생성
    Handler의 match() 호출
    false이면 반복 종료
    true이면 성공을 기록하고 다시 시도
```

대표적인 흐름은 다음과 같습니다.

1. 첫 핸들러가 장치를 점유하고 카메라를 등록한 뒤 `true`를 반환합니다.
2. 같은 팩토리가 두 번째 핸들러를 만듭니다.
3. 두 번째 핸들러의 검색은 이미 점유한 장치를 건너뜁니다.
4. 남은 장치가 없으면 `false`가 되어 반복이 끝납니다.

소스 주석에 따르면, 같은 파이프라인의 장치가 여러 개일 때 장치마다 핸들러를 하나씩 만들어 처리하려고 반복합니다.

### <a id="d12-fig-match-loop"></a>match() 반환값에 따른 재시도와 종료

그림의 되돌아가는 화살표는 같은 핸들러를 재사용하는 대신 새 객체로 다음 장치를 찾는 과정입니다.

```mermaid
flowchart TB
  v1["팩토리 · 새 핸들러 생성"]
  v2["핸들러 · match 판정"]
  v3["관리자 · 성공 로그"]
  v4["관리자 · 반복 종료"]
  v1 -->|"호출"| v2
  v2 -->|"true"| v3
  v2 -->|"false"| v4
  v3 -->|"다시 시도"| v1
```

반복 횟수에 상한이 없어 `match()`가 계속 `true`를 반환하면 탐색이 끝나지 않습니다.

또한 첫 후보의 초기화가 실패하여 `false`가 되면 반복이 끝납니다. 뒤에 같은 종류의 장치가 있어도 이번 반복에서는 시도하지 않습니다.

## 장치 검색 조건

핸들러의 `match()`가 사용하는 `acquireMediaDevice()`는 `DeviceEnumerator::search()`로 장치를 찾은 뒤 점유를 시도합니다. 검색은 `busy()`로 이미 점유된 장치를 건너뛰고 DeviceMatch에 처음 일치한 장치를 반환합니다.

드라이버 이름이 일치해야 하며 정확한 이름으로 지정한 각 엔티티는 이름이 일치하고 장치 노드도 있어야 합니다. 검색 후보가 없거나 검색 후 점유에 실패하면 `acquireMediaDevice()`는 `nullptr`을 반환합니다.

`DeviceMatch::match()`는 아래 순서로 판정합니다.

1. 드라이버 이름이 다르면 `false`입니다.
2. 지정한 정확한 이름마다 장치 노드가 있는 엔티티를 찾습니다. 이름은 같지만 노드가 없는 엔티티는 건너뛰고 계속 찾습니다.
3. 정규 표현식마다 엔티티를 차례로 검사합니다. 이름의 일부만 맞아도 일치로 봅니다.
4. 모두 통과하면 `true`입니다.

### 점유·드라이버·엔티티 검사 분기

후보가 더 없으면 검색 결과는 `nullptr`입니다.

```mermaid
flowchart TB
  v1["열거기 · 점유 확인"]
  v2["DeviceMatch · 드라이버 비교"]
  v3["DeviceMatch · 엔티티 검사"]
  v4["열거기 · 장치 반환"]
  v5["열거기 · 다음 후보"]
  v1 -->|"비점유"| v2
  v1 -->|"점유"| v5
  v2 -->|"일치"| v3
  v2 -->|"불일치"| v5
  v3 -->|"충족"| v4
  v3 -->|"미충족"| v5
```

엔티티 조건이 하나도 없으면 드라이버 이름만 같아도 통과합니다.

정규 표현식 검사는 이름이 정확히 일치하는지 확인하는 검사와 규칙이 다릅니다. 여기서는 이름이 정규 표현식에 맞고 장치 노드도 있는 엔터티를 찾은 경우를 유효한 일치라고 부릅니다. 각 정규 표현식에 다음 규칙을 적용합니다.

- 유효한 일치를 찾기 전에 나온 노드 없는 엔티티는 건너뜁니다.
- 끝까지 유효한 일치가 없으면 `false`입니다.
- 유효한 일치를 찾은 뒤에 이름이 맞는 엔티티가 또 나오면 중복 일치 오류가 되어 `false`입니다.

마지막 규칙은 두 번째 엔티티에 노드가 없어도 적용됩니다. 이미 유효한 일치를 찾았는지를 **노드 검사보다 먼저** 확인하기 때문입니다. 따라서 일치하는 엔티티의 구성이 같아도 순서에 따라 결과가 다를 수 있습니다.

| 정규 표현식에 일치하는 엔티티의 순서 | 이 정규 표현식 검사의 결과 |
| --- | --- |
| 노드 없음, 노드 있음 | 통과 |
| 노드 있음, 노드 없음 | 중복 일치 오류로 실패 |
| 노드 없음만 있음 | 유효한 일치가 없어 실패 |
| 노드 있음, 노드 있음 | 중복 일치 오류로 실패 |

## 장치 점유와 프로세스 잠금

점유와 잠금은 이름이 비슷하지만 서로 다른 단계입니다. 점유는 매칭 중에 장치를 쓰고 있다는 표시를 남기는 일입니다. 잠금은 카메라를 획득할 때 다른 프로세스의 사용을 막는 일입니다.

점유를 맡는 함수는 `MediaDevice::acquire()`입니다. 이 함수는 장치를 열고 객체에 점유 표시를 남깁니다.

잠금을 맡는 함수는 `MediaDevice::lock()`입니다. 이 함수는 프로세스 사이의 잠금을 겁니다. 이때 파일이나 장치에 잠금을 걸거나 푸는 `lockf` 함수를 사용합니다.

### 매칭 중의 장치 점유

`acquireMediaDevice()`는 검색으로 찾은 장치를 점유합니다. 점유에 성공한 장치만 핸들러의 장치 목록에 보관합니다. 핸들러가 소멸할 때에는 소멸자가 장치의 `release()`를 호출하여 점유를 풉니다.

### 카메라 획득 중의 잠금

잠금은 카메라를 사용하는 동안 다른 libcamera 프로세스의 사용을 막으려는 것입니다. 같은 방식을 따르는 참여자 사이에서 유효합니다.

앱이 `Camera::acquire()`를 호출하면 `PipelineHandler::acquire()`가 이어서 호출됩니다. 핸들러는 사용 횟수(`useCount_`)를 기록하고, 잠금 다음에 카메라별 준비를 하는 `acquireDevice()` 함수를 호출합니다.

```
useCount_가 0이면 Handler의 모든 장치 잠금
    하나라도 실패하면 잠금을 풀고 false 반환
acquireDevice()로 카메라별 준비
    성공하면 useCount_ 증가
```

`acquireDevice()`가 실패하면 `useCount_`는 늘어나지 않습니다.

### 사용 횟수에 따른 잠금과 카메라 준비

첫 사용에서 실패하면 잠금을 풀고, 이미 사용 중이면 기존 잠금을 유지합니다.

```mermaid
flowchart TB
  v1["핸들러 · 사용 수 확인"]
  v2["핸들러 · 장치 잠금"]
  v3["핸들러 · acquireDevice"]
  v4["핸들러 · 사용 수 증가"]
  v5["핸들러 · 실패 반환"]
  v1 -->|"첫 사용"| v2
  v1 -->|"사용 중"| v3
  v2 -->|"성공"| v3
  v2 -->|"실패"| v5
  v3 -->|"성공"| v4
  v3 -->|"실패"| v5
```

### 마지막 사용 해제에 따른 잠금 해제

앱이 `Camera::release()`를 호출하면, 획득한 카메라에 한해 `PipelineHandler::release()`가 실행됩니다. `useCount_`가 1이던 마지막 해제에서만 잠금을 풉니다. 이때에도 점유는 유지합니다.

### 잠금 확인과 실패 반환값의 한계

점유 표시를 읽는 `busy()`는 잠금을 확인하지 않습니다. 따라서 장치 검색은 다른 프로세스의 잠금을 검사하지 않습니다.

`acquireMediaDevice()`는 검색에 실패해도, 점유에 실패해도 `nullptr`을 반환합니다. 점유에 실패하면 다음 후보를 다시 찾지 않습니다.

실행 중인 카메라에서는 `Camera::release()`가 `-EBUSY`를 반환합니다.

`Camera::acquire()`가 반환하는 `-EBUSY`는 원인을 확정하지 않습니다. 카메라 상태 검사에 걸렸거나 `acquireDevice()`가 실패해도 같은 값이 나올 수 있습니다.

## RkISP1의 매칭 성공 조건

`PipelineHandlerRkISP1`은 RkISP1 장치를 맡는 핸들러입니다. 이 핸들러의 `match()`는 장치를 찾는 것만으로는 `true`를 반환하지 않으며, 카메라를 하나 이상 만들어야 합니다.

아래 내용에 필요한 용어는 다음과 같습니다.

- ISP는 이미지 센서의 원시 데이터를 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.
- stats는 ISP가 만든 영상 통계를 받는 장치 노드입니다.
- params는 ISP에 처리 설정값을 전달하는 장치 노드입니다.
- Main Path와 Self Path는 RkISP1 ISP의 두 출력 경로입니다.
- 센서는 빛을 받아 영상 데이터를 내보내는 부품입니다.

순서 2의 하드웨어 리비전은 하드웨어의 버전을 나타내는 값입니다.

| 순서 | 조건 | 결과 |
| --- | --- | --- |
| 1 | 필수 엔티티를 갖춘 RkISP1 장치를 점유하지 못합니다. | `false` |
| 2 | 하드웨어 리비전이 없습니다. | 오류 로그 후 `false` |
| 3 | ISP, stats, params 노드 열기 또는 Main Path 초기화에 실패합니다. | `false` |
| 4 | Self Path가 있는데 초기화에 실패합니다. | `false` |
| 5 | 센서 엔티티마다 `createCamera()`를 호출합니다. | 하나라도 0이면 `true` |

표의 마지막 함수 `createCamera()`는 센서 하나에 대한 카메라를 만듭니다. 끝까지 성공하면 센서의 ID를 가진 `Camera`를 만듭니다. ID는 대상을 구별하는 이름이나 번호입니다. 그다음에 카메라를 등록하는 `registerCamera()` 함수를 호출하고 0을 반환합니다.

### 공통 초기화와 센서별 생성 결과

공통 초기화에는 하드웨어 리비전 확인, 노드 열기, 경로 초기화가 포함됩니다.

```mermaid
flowchart TB
  v1["RkISP1 · 장치 점유"]
  v2["RkISP1 · 공통 초기화"]
  v3["RkISP1 · 센서별 생성"]
  v4["RkISP1 · true 반환"]
  v5["RkISP1 · false 반환"]
  v1 -->|"성공"| v2
  v1 -->|"실패"| v5
  v2 -->|"성공"| v3
  v2 -->|"실패"| v5
  v3 -->|"하나 이상"| v4
  v3 -->|"성공 없음"| v5
```

Self Path가 **없는 것**은 실패가 아닙니다. 영상의 휘어짐을 바로잡는 하드웨어인 DW100도 필수 조건이 아닙니다.

`createCamera()`는 다음 중 하나가 실패하면 0이 아닌 값을 반환합니다.

- 센서까지의 경로 초기화
- 센서 객체 생성
- IPA 로딩

반면 실패해도 카메라 생성을 계속하는 조회가 있습니다. `createCamera()`는 지원하는 매개변수 블록이 무엇인지 조회합니다. 매개변수 블록은 ISP에 전달하는 처리 설정값을 기능별로 나눈 묶음입니다. 이 조회에 실패하면 오류 로그를 남기고, 기본값을 사용하여 카메라 생성을 계속합니다.

센서 두 개 중 하나만 성공해도 `true`입니다. 센서 엔티티가 없거나 모두 실패하면 `false`입니다. 장치를 점유한 뒤에 `false`가 되면 핸들러가 소멸하면서 장치를 반환합니다.

`match()`의 주석은 실패할 때 직접 해제하는 방법을 허용하는 듯 적혀 있습니다. 반면 `acquireMediaDevice()`의 주석은 직접 해제하지 말라고 적혀 있습니다. RkISP1은 해제를 소멸자에 맡깁니다.

## <a id="d12-duplicate-camera-id"></a>카메라 등록과 중복 ID

카메라 등록은 핸들러가 만든 카메라를 핸들러와 관리자의 목록에 올리는 일입니다. 핸들러의 `registerCamera()` 함수는 다음 순서로 동작합니다.

1. 핸들러의 목록에 카메라의 약한 참조를 추가합니다. 약한 참조는 대상을 가리키지만 대상의 수명은 연장하지 않는 참조입니다.
2. 핸들러가 점유한 장치가 있으면 영상 노드의 장치 번호를 모읍니다. 영상 노드는 프로그램이 영상 데이터를 주고받을 때 여는 장치 노드입니다. 여기에서는 영상을 받아 내는 영상 노드의 장치 번호를 모읍니다. 모은 번호는 카메라의 `SystemDevices` 속성에 넣습니다.
3. 관리자에 카메라를 추가하는 `addCamera()` 함수를 호출합니다.

점유한 장치가 없는 가상 핸들러는 2번 단계를 건너뜁니다.

`addCamera()`는 관리자 스레드에서 목록을 보호하는 뮤텍스를 잡고 카메라 ID를 비교합니다. 새 ID면 카메라를 목록에 저장합니다. 그 뒤에 뮤텍스를 풀고 `cameraAdded` 신호를 냅니다.

### ID 판정과 결과 없는 반환

두 분기 모두 핸들러에 결과를 알리지 않습니다.

```mermaid
flowchart TB
  v1["관리자 · ID 비교"]
  v2["관리자 · 저장과 신호"]
  v3["관리자 · 오류 로그"]
  v4["핸들러 · 결과 모른 채 진행"]
  v1 -->|"새 ID"| v2
  v1 -->|"중복"| v3
  v2 -->|"반환"| v4
  v3 -->|"반환"| v4
```

### 중복 카메라의 저장 거절과 성공 오인

ID가 중복이면 `addCamera()`는 오류 로그만 남기고 반환합니다. 등록 거절 시점과 장치 반환 시점은 다릅니다. 장치가 언제 풀리는지 알려면 핸들러의 마지막 참조가 언제 사라지고 객체가 언제 파괴되는지 따라가야 합니다.

```mermaid
flowchart TB
  v1["핸들러 · 카메라 등록 호출"]
  v2["관리자 · 저장 없이 반환"]
  v1 -->|"목록에서 같은 ID 발견"| v2
```

이 함수의 반환형은 `void`이므로 핸들러는 거절 사실을 알 수 없습니다. 거절되어도 `createCamera()`는 0을 반환하고 `match()`는 `true`가 될 수 있습니다.

거절된 카메라는 관리자 스레드에서 만들었으므로 마지막 참조가 사라지면 지연 없이 삭제됩니다. 카메라가 가진 핸들러 참조도 함께 풀립니다.

한 핸들러의 카메라가 모두 거절되면 그 핸들러를 참조하는 카메라가 없어집니다. 그러면 반복 한 회가 끝날 때 장치를 반환하고, 다음 핸들러가 같은 장치를 다시 점유할 수 있습니다.

이 경우 같은 과정이 끝없이 반복될 수 있습니다. 다만 파생 핸들러가 다른 강한 참조를 보관하면 결과가 달라질 수 있습니다. 강한 참조는 대상을 살아 있게 유지합니다.

## <a id="d12-object-lifetime"></a>객체 수명과 지연 삭제

객체 수명은 핸들러를 누가 살려 두는지에 따라 정해집니다. 강한 참조는 대상이 살아 있게 유지하고, 약한 참조는 유지하지 않습니다.

| 소유자 | 대상 | 참조 종류 |
| --- | --- | --- |
| `pipelineFactoryMatch()`의 지역 변수 | 핸들러 | 강한 참조, 반복 한 회 동안 |
| `CameraManager::Private` | `Camera` | 강한 참조 |
| 앱 | `Camera` | 보관한 공유 포인터는 강한 참조 |
| `Camera::Private` | 핸들러 | 강한 참조 |
| 핸들러 | `Camera` | 약한 참조 |
| 핸들러 | 점유한 `MediaDevice` | 강한 참조 |
| 열거기 | `MediaDevice` | 강한 참조 |

핸들러가 카메라를 약한 참조로 기록하므로 둘 사이에 순환 소유가 생기지 않습니다. 마지막 카메라가 삭제되어 핸들러의 마지막 참조가 사라지면, 핸들러의 소멸자가 점유를 해제합니다.

`Camera`의 삭제자는 현재 스레드를 확인합니다. 카메라의 소속 스레드면 바로 삭제합니다. 아니면 `deleteLater()`를 사용하여, 소속 스레드가 나중에 삭제하도록 요청합니다. 이 방식이 지연 삭제입니다.

### 스레드에 따른 삭제와 핸들러 참조 해제

다른 카메라가 같은 핸들러를 붙잡고 있으면 장치는 반환되지 않습니다.

```mermaid
flowchart TB
  v1["삭제자 · 스레드 확인"]
  v2["삭제자 · 즉시 삭제"]
  v3["삭제자 · 삭제 예약"]
  v4["Camera · 핸들러 참조 해제"]
  v5["핸들러 · 장치 반환"]
  v1 -->|"같음"| v2
  v1 -->|"다름"| v3
  v2 -->|"삭제"| v4
  v3 -->|"예약 처리"| v4
  v4 -->|"마지막이면"| v5
```

### 관리자 정지에서 장치 반환까지의 참조 해제

관리자를 정리하는 `cleanup()` 함수는 다음 순서로 동작합니다.

1. `devicesAdded` 연결을 끊습니다.
2. 카메라 목록을 비웁니다.
3. 밀린 지연 삭제를 처리합니다.
4. 열거기를 해제합니다.

소스 주석에 따르면, 열거기가 미디어 장치를 삭제하기 전에 카메라가 모두 삭제되게 하려는 순서입니다. 이 시점에는 이벤트 루프가 돌지 않으므로 지연 삭제를 직접 처리해야 합니다. 이벤트 루프는 스레드가 도착한 이벤트와 메시지를 차례로 꺼내 처리하는 반복 작업입니다.

```mermaid
flowchart TB
  v1["핸들러 · 장치 점유"]
  v2["관리자 · 카메라 참조 해제"]
  v3["Camera 삭제자 · Camera 삭제"]
  v4["핸들러 · 핸들러 소멸"]
  v5["핸들러 · 점유한 장치 반환"]
  v1 -->|"카메라 등록 후 관리자 정지"| v2
  v2 -->|"강한 참조가 남지 않음"| v3
  v3 -->|"핸들러의 마지막 강한 참조 소멸"| v4
  v4 -->|"점유 장치 목록 정리"| v5
```

관리자와 앱은 Camera를, Camera는 핸들러를, 핸들러는 점유한 장치를 강하게 참조하며, 핸들러는 Camera를 약하게 참조합니다. 앱의 Camera 참조가 남으면 관리자를 정지해도 삭제와 장치 반환이 미뤄집니다.

외부 참조가 남은 카메라는 이 절차로도 삭제되지 않습니다.

장치가 분리되면 핸들러의 `disconnect()`가 등록된 카메라들에 장치 분리를 알립니다.

## 중복 ID·장치 초기화·핫플러그 시험 범위

테스트가 있다는 것과 위험을 검증했다는 것은 서로 다릅니다. 아래 표는 테스트마다 확인하는 범위를 구분합니다.

표에 나오는 vimc는 실제 카메라 없이 시험하는 데 쓰는 가상 미디어 드라이버입니다. 핫플러그는 시스템이 동작하는 중에 장치를 연결하거나 분리하는 것입니다.

| 테스트 | 확인하는 것 | 확인하지 않는 것 |
| --- | --- | --- |
| `CameraIdTest` | 같은 ID를 1회와 3회 등록해도 카메라가 한 대입니다. | 장치 점유, `SystemDevices`, 실제 장치의 재점유 |
| `MediaDeviceTest`의 초기화 | 열거와 vimc 검색 | 초기화 코드 범위의 점유, 잠금, 해제 |
| `HotplugTest` | 분리와 재연결 신호의 도착 | 핸들러 소멸, 장치 반환 |

추가할 테스트로는 다음 세 가지를 권합니다.

- 정규 표현식의 엔티티 순서
- 잠금 경합
- 장치를 가진 핸들러의 중복 ID

`CameraIdTest`의 가짜 핸들러는 미디어 장치를 쓰지 않고, 요청 횟수에 이르면 `false`를 반환합니다. 따라서 이 테스트의 결과는 무한 반복 가능성을 반증하지 않습니다.

`HotplugTest`로 검증하려면 uvcvideo 드라이버와 루트 권한이 필요합니다. 루트 권한은 Linux에서 시스템의 모든 설정과 장치를 바꿀 수 있는 최고 관리자 권한입니다.

## 중복 ID 처리 변경의 영향과 회귀 시험

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 책임을 나눈 효과 | 핸들러는 카메라를 약하게 참조하므로 순환 소유가 생기지 않고, 핸들러의 마지막 참조가 사라지면 소멸자가 장치 점유를 해제합니다. |
| 처음 열 코드 | `pipelineFactoryMatch()`에서 `match()`의 반복 조건을 확인한 뒤, `registerCamera()`와 `addCamera()`의 중복 ID 처리를 이어서 열어 주십시오. |
| 변경 예시 | 등록이 모두 거절되면 `match()`가 `false`를 반환해야 한다는 요구라면, `void`인 등록 결과를 `addCamera()`에서 `createCamera()`까지 전달할 방법을 점검해 주십시오. |
| 영향 범위 | 등록 함수의 반환형을 바꾸면 다른 핸들러의 호출부도 점검해야 하며, `false`로 반복이 끝나면 같은 종류의 뒤쪽 장치는 그 반복에서 시도되지 않습니다. |
| 회귀 시험 | 시험 제안으로, 미디어 장치를 점유하는 가짜 핸들러에 중복 ID를 주고 `match()` 호출이 유한하게 끝나며 장치 점유가 해제되는지 확인합니다. |

[카메라 등록과 중복 ID](#d12-duplicate-camera-id)

[IPA 선택과 격리](#doc-27)

<a id="doc-13"></a>

For Developers

# 연결 알림과 카메라 사용권

검토용 문서

Android 기기에 외장 카메라를 꽂아 연결을 알리는 `PRESENT`를 받아도 열기는 실패할 수 있습니다. 등록할 정보를 준비하려고 잠시 얻는 사용권은 정보를 준비한 뒤 반환합니다. 실제로 촬영하려면 열 때 다시 사용권을 얻어 닫을 때까지 유지해야 합니다. 분리할 때도 목록에서 빠지는 시점과 객체가 사라지는 시점은 다를 수 있습니다.

Android 어댑터의 `CameraHalManager::cameraAdded()`는 카메라를 분류해 `CameraDevice`를 만들고 `initialize()`에 성공하면 목록에 넣습니다. 등록된 콜백이 있으면 카메라가 존재한다는 뜻의 PRESENT를 알립니다.

실제 열기는 `CameraHalManager::open()`을 거쳐 `CameraDevice::open()`이 처리합니다. 정보를 준비할 때의 임시 획득과 열기를 위한 획득은 구분해야 합니다. 열기에 실패하면 `*device`에 결과를 쓰지 않습니다. 앞선 알림을 철회하거나 자동으로 다시 시도하지도 않습니다.

`cameraRemoved()`는 현재 카메라가 열려 있거나 촬영 중인지 확인하지 않고 `CameraDevice`를 목록에서 삭제합니다. 앱이 Camera 참조를 가지고 있으면 Camera 객체는 남을 수 있지만 `CameraDevice`의 수명은 별개입니다. 따라서 사용 중에 카메라를 분리해도 안전하다고 보장할 수 없습니다.

PRESENT와 NOT_PRESENT 알림은 Android에 한정된 동작입니다.

처음에는 `CameraHalManager::cameraAdded()`부터 읽고, 열기와 제거를 맡는 `CameraDevice::open()`과 `cameraRemoved()`를 확인해 보십시오.

[앱에서 카메라까지의 연결 경로 · Android HAL](#d1-fig-stack) · [등록 여부·분류·콜백에 따른 제거 결과](#d13-fig-dev-removal-branches)

[Android 알림과 열기](#doc-9)

## libcamera와 Android 사이의 객체별 책임

Android 프레임워크와 libcamera 사이의 어댑터에서 어떤 객체가 목록과 알림을 맡는지부터 살펴봅니다.

libcamera에서 카메라 목록을 관리하는 `CameraManager`는 전용 스레드에서 일합니다.

카메라 한 대는 `Camera` 객체 하나로 나타냅니다. 장치 종류마다 다른 처리는 파이프라인 핸들러라는 담당 객체가 맡습니다.

어댑터 전체의 카메라 목록은 `CameraHalManager`가 관리합니다. 어댑터는 `Camera` 하나를 `CameraDevice` 객체로 감싸서 보관합니다.

`CameraManager`는 카메라가 추가되거나 제거되면 신호를 보냅니다. 신호는 미리 연결해 둔 함수를 호출하는 알림 수단입니다. `CameraHalManager`는 시작할 때 자기 함수를 이 신호에 연결합니다.

Android 프레임워크는 어댑터에 콜백을 등록합니다. 콜백은 상태 변화가 생겼을 때 호출해 달라고 미리 등록해 두는 함수입니다.

어댑터는 이 콜백으로 `PRESENT` 또는 `NOT_PRESENT`를 알립니다. `PRESENT`는 카메라가 존재한다는 상태 값이고, `NOT_PRESENT`는 카메라가 없어졌다는 상태 값입니다. 알릴 때는 카메라를 구별하는 번호인 정수 ID로 카메라를 가리킵니다.

추가와 제거의 신호는 libcamera의 공통 API에 속합니다. API는 다른 코드가 기능을 사용하는 접점입니다. 반면 `PRESENT`, `NOT_PRESENT`, 정수 ID는 libcamera의 Android 어댑터에 속합니다.

다음은 대표 흐름입니다. 외장 카메라는 기기 바깥에 연결하는 카메라입니다.

1. 프레임워크가 콜백을 등록합니다.
2. 외장 카메라가 연결됩니다.
3. 어댑터가 카메라를 알립니다.
4. 프레임워크가 카메라를 엽니다.
5. 카메라가 제거됩니다.

코드를 읽을 때는 아래 표의 함수부터 보면 됩니다. `CameraManager::Private`는 `CameraManager`의 내부 동작을 구현한 클래스이고, `PipelineHandler`는 파이프라인 핸들러의 클래스입니다.

| 클래스 | 먼저 읽을 함수 | 역할 |
| --- | --- | --- |
| `CameraManager::Private` | `addCamera`, `removeCamera` | 목록을 바꾼 뒤 `cameraAdded`, `cameraRemoved` 신호를 보냅니다. |
| `CameraHalManager` | `cameraAdded`, `cameraRemoved`, `setCallbacks`, `open` | ID를 정하고 Android에 상태를 알립니다. |
| `CameraDevice` | `initialize`, `open`, `close` | 열기 전에 조회하는 정보를 준비하고 실제 열기를 처리합니다. |
| `Camera` | `acquire`, `release`, `disconnect` | 사용권과 분리 상태를 관리합니다. |
| `PipelineHandler` | `acquire`, `release`, `disconnect` | 장치 잠금과 분리 통지를 담당합니다. |

## 카메라 추가와 PRESENT 알림의 성립 조건

카메라가 추가되면 어댑터는 카메라를 준비해 목록에 넣고 `PRESENT`를 보냅니다. 알림을 보내려면 초기화와 목록 등록에 성공해야 하고, 저장해 둔 콜백 `callbacks_`가 있어야 합니다.

1. 먼저 `CameraManager` 쪽의 `addCamera` 함수가 카메라의 ID 문자열이 중복인지 검사하고 목록에 넣습니다. ID 문자열은 libcamera가 카메라를 구별하는 이름입니다.
2. 이 함수는 목록의 잠금을 푼 뒤 `cameraAdded` 신호를 보냅니다.
3. `CameraHalManager`가 카메라를 내장인지 외장인지 분류하고 `CameraDevice`를 만듭니다.
4. 이어서 이 객체의 `initialize` 함수를 호출해 카메라 정보를 준비합니다.
5. 초기화에 성공하면 어댑터의 목록 `cameras_`에 카메라를 넣고, 콜백이 있으면 `PRESENT`를 보냅니다.

```
목록에 추가: ID 문자열의 중복 검사
잠금을 푼 뒤 추가 신호 전송
Adapter: 분류 결정과 CameraDevice 생성
초기화 성공 시 Adapter 목록에 등록
Callback이 있으면 PRESENT 알림
```

### 초기화 결과와 콜백 유무에 따른 추가 처리

추가 시점의 알림에는 ID 1000 이상이라는 조건이 없습니다.

```mermaid
flowchart TB
  v1["CameraManager · 목록 추가 후 신호"]
  v2["CameraHalManager · 분류와 초기화"]
  v3["CameraHalManager · cameras#95; 등록"]
  v4["CameraHalManager · 알림 없이 반환"]
  v5["CameraHalManager · PRESENT 호출"]
  v6["CameraHalManager · 등록만 유지"]
  v1 -->|"cameraAdded"| v2
  v2 -->|"성공"| v3
  v2 -->|"실패"| v4
  v3 -->|"콜백 있음"| v5
  v3 -->|"콜백 없음"| v6
```

예외와 주의점은 다음과 같습니다.

- 이 시점의 알림에는 ID 번호에 대한 조건이 없습니다. 따라서 콜백을 등록한 뒤 내장 카메라가 추가되어도 `PRESENT` 알림이 전달됩니다.
- 콜백이 없으면 카메라는 목록에 남고 알림만 나가지 않습니다.
- 초기화에 실패하면 목록 등록과 알림이 모두 없습니다.

## 정수 ID와 Facing의 결정 규칙

어댑터는 추가된 카메라의 정수 ID와 Facing을 정합니다. Facing은 카메라가 앞면, 뒷면, 외장 중 어느 방향으로 보고되는지를 나타내는 값입니다. ID 분류와 Facing 결정은 서로 다른 단계입니다.

판단에는 두 가지 자료를 씁니다. 하나는 카메라가 가진 속성이며, 위치는 `Location`, 회전 각도는 `Rotation`입니다. 다른 하나는 HAL 설정 파일에 카메라별로 적는 항목입니다.

ID 분류는 다음 순서로 합니다.

1. 같은 ID 문자열을 본 적이 있으면 이전 정수 ID와 분류를 그대로 씁니다.
2. 새 카메라의 `Location`이 External이면 외장 후보입니다. 그 밖의 경우는 속성이 없는 경우를 포함해 내장 후보입니다.
3. 새 외장 후보에 Facing이 지정된 설정 항목이 있으면 내장으로 바꿉니다.
4. 내장 카메라는 설정 파일과 항목이 반드시 있어야 합니다. 외장 카메라는 없어도 됩니다.
5. 내장 카메라는 0부터, 외장 카메라는 1000부터 번호를 받습니다.

3번처럼 분류를 바꾸는 이유는 libcamera가 외장으로 보고한 카메라가 실제로는 기기에 내장되어 있을 수 있기 때문입니다. 노트북에 들어 있는 UVC 카메라에서 이런 경우가 흔합니다. UVC는 USB 영상 장치 표준입니다.

### ID 재사용과 외장·내장 번호 후보의 분기

번호 후보는 초기화에 성공해야 새 대응 관계로 저장됩니다.

```mermaid
flowchart TB
  v1["CameraHalManager · ID 문자열 검색"]
  v2["CameraHalManager · 이전 ID 재사용"]
  v3["CameraHalManager · 위치와 설정 확인"]
  v4["CameraHalManager · 외장 번호 후보"]
  v5["CameraHalManager · 내장 번호 후보"]
  v1 -->|"본 적 있음"| v2
  v1 -->|"처음 봄"| v3
  v3 -->|"1000부터"| v4
  v3 -->|"0부터"| v5
```

Facing과 방향은 다음 조건으로 정합니다. 여기에서 방향은 화면의 회전을 보정하는 각도입니다. 표의 Front는 앞면, Back은 뒷면이며, `EXTERNAL`은 카메라를 기기 바깥에 연결된 것으로 분류한 값입니다.

| 조건 | 결과 |
| --- | --- |
| `Location`이 Front 또는 Back | 속성을 우선합니다. 설정과 다르면 경고만 남깁니다. |
| `Location`이 External | 설정의 Facing을 쓰고, 없으면 `EXTERNAL`입니다. |
| `Location` 없음 | 설정 항목이 있으면 facing이 필수이며 누락 시 -EINVAL을 반환합니다. 항목 자체가 없으면 initialize 내부에서 외장 기본값을 사용하지만, 내장 카메라 등록에는 항목이 필수입니다. |
| `Rotation` 있음 | `(360 - 값) % 360`을 씁니다. |
| `Rotation` 없음 | 설정 항목이 있으면 rotation이 필수이며 미지정 시 -EINVAL을 반환합니다. 항목 자체가 없을 때만 0을 사용합니다. |

`Rotation` 값을 360에서 빼는 이유는 회전 방향의 기준이 다르기 때문입니다. libcamera의 속성은 반시계 방향이고, Android가 요구하는 값은 시계 방향입니다.

예외와 주의점은 다음과 같습니다.

- 설정의 위치 값은 front와 back만 받고, rotation은 0 이상 360 미만이어야 합니다. 하나라도 어긋나면 파일 전체가 무효입니다.
- 설정 파일이 있어도 열 수 없으면 없는 파일처럼 처리합니다.
- 설정 항목이 없는 외장 카메라에도 "설정에 기술되지 않았다"는 오류 로그가 남습니다. 이 로그만으로는 등록 실패라고 판단할 수 없습니다.
- ID 문자열과 정수 ID의 대응은 프로세스 메모리에만 있고, 카메라를 제거해도 남습니다. 포트를 바꾸거나 재시작한 뒤에도 번호가 같다고 보장할 수 없습니다.
- 새 카메라의 초기화가 실패하면 대응 관계와 카메라 개수를 갱신하지 않습니다.

## 콜백 등록 시 외장 카메라 재알림

프레임워크가 어댑터에 콜백을 등록할 때 `setCallbacks`를 호출합니다. 이 함수는 콜백을 저장한 뒤 이미 목록에 있는 카메라 중 ID가 1000 이상인 카메라에만 `PRESENT`를 다시 보냅니다.

목록을 확인할 때는 `mutex_`를 잡습니다. `mutex_`는 어댑터의 목록에 접근하는 함수들이 함께 쓰는 잠금입니다.

```
전달받은 Callback 저장
Adapter 잠금 획득
목록의 카메라를 하나씩 확인
ID가 1000 이상이면 PRESENT 재전송
```

외장 카메라에만 다시 알리는 이유는 코드의 설명에 적혀 있습니다. Android 프레임워크는 Module(Adapter)을 불러올 때 내장 카메라가 이미 존재한다고 가정합니다. 반면 외장 카메라는 콜백 등록보다 먼저 발견될 수 있으므로 명시적으로 알립니다.

예를 들어 외장 카메라를 먼저 꽂고 콜백을 나중에 등록하면, 등록하는 호출 안에서 알림을 받습니다.

### 콜백 저장 후 목록 순회와 재전송 대상

콜백 저장은 잠금보다 먼저 일어납니다.

```mermaid
flowchart TB
  v1["프레임워크 · setCallbacks 호출"]
  v2["CameraHalManager · callbacks#95; 저장"]
  v3["CameraHalManager · 목록 순회"]
  v4["CameraHalManager · PRESENT 재전송"]
  v5["CameraHalManager · 재전송 생략"]
  v1 -->|"진입"| v2
  v2 -->|"잠금 획득"| v3
  v3 -->|"외장"| v4
  v3 -->|"내장"| v5
```

예외와 주의점은 다음과 같습니다.

- `callbacks_` 대입은 `mutex_`를 잡기 **전에** 일어납니다. 다른 스레드의 추가, 제거, 열기와 겹치면 동기화되지 않은 접근이 됩니다.
- 추가 처리와 겹치면 같은 카메라의 `PRESENT`가 두 번 갈 가능성이 있습니다. 따라서 알림이 정확히 한 번 온다고 가정할 수 없습니다.
- 콜백을 다시 등록하면 외장 카메라의 알림이 반복될 수 있습니다.

## <a id="d13-dev-temporary-acquire"></a>등록용 임시 획득과 열기용 사용권

`acquire()`로 얻은 사용권은 `release()`로 돌려줍니다. 등록할 때와 열 때 사용권을 유지하는 기간이 다릅니다.

`initialize()`에서는 열기 전에 조회할 정적 메타데이터와 스트림 구성을 만들기 위해 장치에 잠시 접근합니다. 정보를 준비하면 사용권을 반환합니다.

실제 열기는 `CameraDevice::open`에서 합니다. 이 함수는 사용권을 얻은 뒤 장치 구조체를 채우고, `close`할 때까지 사용권을 유지합니다. 장치 구조체는 프레임워크에 넘기는 객체이며, 그 안의 `priv` 포인터는 해당 `CameraDevice`를 가리킵니다.

```
등록: 임시 획득, 정보 생성, 사용권 반환
열기: 사용권 다시 획득
성공하면 장치 Struct를 채우고 사용권 유지
닫기: 영상 처리를 멈춘 뒤 사용권 반환
```

### 등록과 열기의 acquire 결과별 경로

등록과 열기 사이에 다른 프로세스가 사용권을 얻으면 `PRESENT` 알림 뒤에도 열기가 실패할 수 있습니다.

```mermaid
flowchart TB
  v1["CameraDevice · 임시 acquire"]
  v2["기능 정보 초기화 · 정보 생성 후 release"]
  v3["CameraHalManager · 등록 중단"]
  v4["CameraDevice · open의 acquire"]
  v5["CameraDevice · 사용권 유지"]
  v6["CameraDevice · 오류 반환"]
  v1 -->|"성공"| v2
  v1 -->|"실패"| v3
  v2 -->|"이후 열기"| v4
  v4 -->|"성공"| v5
  v4 -->|"실패"| v6
```

예외와 주의점은 다음과 같습니다.

- 등록 시점에 다른 프로세스가 장치를 잠그고 있으면 임시 획득이 실패합니다. 이 경우 카메라는 등록되지 않고 `PRESENT`도 없습니다.
- 임시 획득에 성공했어도 나중에 열 때는 사용권을 얻지 못할 수 있습니다.
- `close`는 `stop`을 호출한 뒤 `release`를 호출합니다. 객체가 먼저 삭제되는 경우는 [카메라 제거](#d13-dev-removal-branches)에서 설명하는 위험에 해당합니다.

## 열기 실패의 계층별 오류 변환

장치를 열지 못하면 오류 값이 아래 계층에서 위 계층으로 전달됩니다. 이 과정에서 원래의 오류 원인이 합쳐지거나 버려집니다.

Android의 열기 요청은 어댑터의 `CameraHalManager::open`을 거쳐 `CameraDevice::open`과 `Camera::acquire`로 전달됩니다. `Camera::acquire`는 파이프라인 핸들러에 획득을 맡깁니다.

`-ENODEV`는 사용할 카메라가 없거나 분리되었을 때 쓰는 오류 값입니다. `-EBUSY`는 이 경로에서 카메라를 획득할 수 있는 상태가 아니거나 핸들러의 획득이 실패했음을 나타냅니다. 표의 Available은 카메라를 획득할 수 있는 상태입니다.

| 계층 | 조건 | 반환 |
| --- | --- | --- |
| `CameraHalManager::open` | 콜백 없음 또는 ID 없음 | `-ENODEV` |
| `Camera::acquire` | 분리됨 | `-ENODEV` |
| `Camera::acquire` | Available 상태가 아님 | `-EBUSY` |
| `PipelineHandler::acquire` | 장치 잠금 실패 또는 `acquireDevice` 실패 | `false`, 상위에서 `-EBUSY` |
| Android 열기 진입점 | `-EBUSY` | `-EUSERS` |
| Android 열기 진입점 | 그 밖의 오류 | 그대로 전달 |

이 경로에서 `-EBUSY`가 처음 만들어지는 곳은 `Camera::acquire`입니다. 어댑터의 두 `open` 함수는 이 값을 바꾸지 않고 위로 전달합니다. 열기 진입점이 반환하는 `-EUSERS`만으로는 다른 프로세스가 사용 중이라고 확정할 수 없습니다.

아래 그림은 `-EBUSY`가 열기 진입점에 도착하는 마지막 단계만 보여 줍니다. 그림의 `HAL`은 이 열기 진입점을 가리킵니다. 그림의 `Manager`는 어댑터의 `CameraHalManager`이며, libcamera의 `CameraManager`가 아닙니다.

### 열기 진입점에 전달되는 -EBUSY

Manager가 HAL에 `-EBUSY`를 반환하는 사례입니다. HAL은 이를 `-EUSERS`로 바꿔 호출자에게 전달하며, 다른 오류는 그대로 전달합니다.

```mermaid
flowchart TB
  v1["HAL · 카메라 열기 요청"]
  v2["Manager · -EBUSY 반환"]
  v1 -->|"장치 열기 결과가 -EBUSY"| v2
```

같은 잠금 방식을 따르는 다른 libcamera 프로세스는 공유 장치를 획득하지 못할 수 있습니다. 같은 프로세스에서는 획득 횟수(`useCount_`)를 공유하고 마지막 release에서 잠금을 풉니다.

예외와 주의점은 다음과 같습니다.

- 로그에 "다른 프로세스가 사용 중"이라고 남아도 실제 원인은 `acquireDevice` 실패일 수 있습니다. 핸들러는 이 함수에서 획득에 필요한 자원을 준비합니다.
- 열기에 실패하면 결과를 돌려줄 `*device`에 값을 쓰지 않으며, 알림 철회나 재시도는 없습니다.
- 초기화 함수 `hal_init`은 초기화 반환값을 버리고 항상 0을 반환합니다. 설정 오류와 시작 실패는 로그로 확인해야 합니다.
- 열기 진입점은 문자열을 숫자로 바꾸는 `atoi`의 결과를 검사하지 않습니다. 따라서 숫자가 아닌 이름이 0으로 해석될 수 있습니다.

## <a id="d13-dev-removal-branches"></a>카메라 제거의 알림 조건과 객체 삭제 위험

카메라가 분리되면 libcamera와 어댑터가 각자의 목록에서 카메라를 지웁니다. 그런데 콜백이 없는 상태에서 어댑터 목록의 외장 카메라를 제거하면 null 포인터를 역참조합니다. 알림이 단순히 누락되는 데 그치지 않고 잘못된 메모리 접근이 됩니다.

1. `Camera::disconnect`가 실행 중 상태를 `Configured`(설정된 상태)로 바꾸고 분리 표시를 한 뒤 `disconnected` 신호를 보냅니다.
2. `removeCamera` 함수가 `CameraManager`의 목록에서 카메라를 지우고 `cameraRemoved` 신호를 보냅니다.
3. 어댑터가 자기 목록에서 카메라를 찾고, 없으면 바로 반환합니다.
4. ID가 1000 이상이면 콜백이 null인지 검사하지 않고 `NOT_PRESENT`를 알립니다.
5. 어댑터가 `CameraDevice`를 삭제합니다.

```
카메라에 분리 표시
관리자 목록에서 지우고 제거 신호 전송
Adapter 목록에 없으면 종료
외장이면 Callback 검사 없이 NOT_PRESENT 알림
CameraDevice 삭제
```

### <a id="d13-fig-dev-removal-branches"></a>등록 여부·분류·콜백에 따른 제거 결과

삭제하기 전에 열려 있는지 또는 실행 중인지 검사하지 않습니다.

CameraHalManager 목록에 등록된 외장 카메라라면 콜백이 없을 때 null 포인터를 역참조합니다. 목록에 없으면 바로 반환합니다.

```mermaid
flowchart TB
  v1["CameraHalManager · 목록에서 검색"]
  v2["CameraHalManager · 바로 반환"]
  v3["CameraHalManager · 알림 없이 삭제"]
  v4["CameraHalManager · 외장 NOT#95;PRESENT 후 삭제"]
  v5["CameraHalManager · 외장 null 역참조"]
  v1 -->|"미등록"| v2
  v1 -->|"내장"| v3
  v1 -->|"콜백 있음"| v4
  v1 -->|"콜백 없음"| v5
```

예외와 주의점은 다음과 같습니다.

- ID가 1000 미만이면 콜백을 호출하지 않고 삭제합니다.
- 콜백을 등록하기 전에 외장 카메라를 제거하는 순서는 안전하다고 볼 수 없습니다.
- 카메라가 열려 있거나 실행 중인지 검사하지 않고 삭제합니다. 프레임워크에 넘긴 장치 구조체와 그 `priv` 포인터가 삭제된 객체를 가리킬 위험이 있습니다.
- 어댑터의 `open`이 잠금을 푼 뒤, 진입점이 반환받은 객체를 사용하기 전에도 제거가 끼어들 수 있습니다.
- 분리된 `Camera`에 새로 `acquire`를 호출하면 `-ENODEV`입니다. 반면 `release`는 분리 상태에서도 허용합니다. 따라서 분리 후에는 모든 호출이 실패한다고 일반화할 수 없습니다.
- 대기 중인 Request(영상 촬영 작업)를 처리하는 일은 남은 과제로 표시되어 있습니다.

## 어댑터 잠금의 교착 상태와 콜백 재진입 위험

어댑터는 `mutex_`를 잡은 채 다른 스레드의 작업을 기다리거나 프레임워크의 콜백을 호출합니다. 이 때문에 교착 상태와 재진입의 위험이 있습니다.

첫째 위험은 교착 상태입니다. 다음 순서에서 교착 상태가 생길 수 있습니다.

1. 어댑터의 `open`이 `mutex_`를 잡습니다.
2. `Camera::acquire`가 `CameraManager` 스레드에 blocking 호출(끝날 때까지 기다리는 호출)을 보냅니다.
3. 그 스레드가 `cameraAdded`나 `cameraRemoved`에서 같은 `mutex_`를 기다리고 있으면, 두 스레드가 서로를 기다리게 됩니다.

```
호출 Thread: Adapter 잠금 획득
관리자 Thread: 추가나 제거를 처리하며 같은 잠금 대기
호출 Thread: 관리자 Thread의 획득 작업 완료 대기
결과: 서로 대기
```

### mutex\_ 대기와 blocking acquire의 상호 대기

```mermaid
flowchart TB
  v1["호출 스레드 · 뮤텍스#95; 획득"]
  v2["CameraManager 스레드 · 뮤텍스#95; 대기"]
  v3["호출 스레드 · blocking acquire 대기"]
  v4["두 스레드 · 서로 대기"]
  v1 -->|"이벤트 겹침"| v2
  v1 -->|"열기 계속"| v3
  v2 -->|"잠금 미해제"| v4
  v3 -->|"응답 없음"| v4
```

둘째 위험은 재진입입니다. 재진입은 함수가 끝나기 전에 같은 객체의 함수가 다시 호출되는 것입니다. 추가, 제거, 재알림의 콜백은 잠금 안에서 호출됩니다. `mutex_`는 같은 스레드가 거듭 잡을 수 있는 재귀 잠금이 아닙니다. 따라서 콜백이 같은 스레드에서 `open`이나 카메라 정보를 조회하는 함수 `getCameraInfo`를 동기 호출하면 안전하지 않습니다.

교착 상태 순서에는 예외가 있습니다. 등록 중의 임시 획득은 이미 `CameraManager` 스레드에서 실행되므로 blocking 호출이 직접 호출로 바뀝니다. 다른 스레드의 완료를 기다리는 단계가 없으므로, 임시 획득은 위의 교착 상태 순서에 해당하지 않습니다. 이 예외는 교착 상태에 관한 것이며, 재진입 위험에 대한 예외가 아닙니다.

## 기존 시험의 검증 범위와 어댑터 통합 시험

libcamera의 `hotplug-cameras` 시험은 UVC 장치를 unbind한 뒤 다시 bind하고, `CameraManager`의 제거 신호와 추가 신호를 각각 1000ms 안에 받는지 확인합니다. unbind는 커널 드라이버와 장치의 연결을 끊는 일이고, bind는 장치를 드라이버에 연결하는 일입니다.

`statemachine` 시험은 카메라 상태 전이와 잘못된 상태에서의 호출을 확인합니다.

`hotplug-cameras` 시험을 하려면 `uvcvideo` 드라이버가 적재되어 있어야 합니다. 이 드라이버는 UVC 장치를 맡는 커널 드라이버입니다. `statemachine` 시험에는 시험할 장치가 있어야 합니다.

두 시험 모두 어댑터의 `PRESENT` 알림, ID 분류, 콜백이 없는 경우, 동시성, 열린 장치의 제거는 검증하지 않습니다. 따라서 다음 통합 시험을 우선 추가해야 합니다.

1. 콜백 등록 전의 외장 카메라 추가와 제거
2. 설정에 따른 분류와 재연결 ID
3. 열기 실패의 반환값
4. 열기와 제거의 경합(여러 실행 흐름이 겹치는 상황)
5. 열린 장치의 제거

사내 코드에서는 `cameraRemoved`가 `NOT_PRESENT`를 호출하기 전에 `callbacks_`가 null인지 검사하는지부터 확인해야 합니다.

## 콜백 없는 제거의 수정 범위와 회귀 시험

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 책임을 나눈 효과 | `CameraHalManager`는 ID와 알림을, `Camera`는 사용권과 분리 상태를, `CameraDevice`는 실제 열기를 맡으므로 실패가 발생한 계층을 나누어 추적할 수 있습니다. |
| 처음 열 코드 | `CameraHalManager`의 `cameraRemoved`를 먼저 열고, 이어서 `setCallbacks`와 `open`을 확인해 주십시오. |
| 변경 예시 | 콜백이 없을 때도 안전하게 제거해야 한다면 `NOT_PRESENT` 호출 전의 `callbacks_` null 검사와, `mutex_`를 잡기 전에 일어나는 `callbacks_` 대입을 함께 점검해 주십시오. |
| 영향 범위 | null 검사를 추가해도 열림 여부를 확인하지 않고 `CameraDevice`를 삭제하는 위험은 남으므로 객체 수명은 따로 검토해야 합니다. |
| 회귀 시험 | 콜백 등록 전에 외장 카메라를 연결했다가 제거한 뒤 콜백을 등록하는 시험을 추가하고, 잘못된 메모리 접근과 해당 카메라의 `PRESENT`가 없기를 기대 결과로 삼으십시오. |

[카메라 제거의 알림 조건과 객체 삭제 위험](#d13-dev-removal-branches)

[Android 요청과 결과](#doc-26)

<a id="doc-14"></a>

For Developers

# 설정 우선순위와 재현 가능한 지연 측정

검토용 문서

설정을 바꿨는데 지연 값이 그대로라면 먼저 실행 중인 libcamera가 어느 설정을 선택했고 실제로 어떤 처리 경로를 사용했는지 확인합니다. 설정 파일의 존재와 측정값의 변화만으로는 적용 여부나 비교 구간의 일치를 증명할 수 없습니다.

추적 도구 LTTng는 특정 지점의 시각을 기록합니다. 영상 알고리즘 모듈 IPA의 호출 구간은 앱 전체 지연과 다릅니다. Debayer는 Bayer 원본에서 색 영상을 만듭니다. CPU로 처리하는 경로와 EGL을 통해 GPU로 처리하는 경로가 있습니다. 실제 경로와 측정 시작·종료 지점을 확인해 비교합니다.

[설정과 Request 객체의 참조와 수명](#d1-fig-objects) · [설정 파일 선택 경로](#d14-fig-developers-configuration-lookup)

## 설정 파일 탐색과 적용 값

GlobalConfiguration은 `CameraManager`에 묶인 전역 설정을 읽습니다. 사용자 파일을 먼저 찾고, 없을 때 시스템 설정과 데이터 디렉터리를 차례로 확인합니다. 파일은 병합하지 않고 처음 발견한 파일 하나만 사용합니다.

`XDG_CONFIG_HOME`이 정의되지 않았을 때만 HOME/.config를 사용합니다. `XDG_CONFIG_HOME`이 빈 문자열이면 사용자 경로를 건너뜁니다. ENOENT가 아닌 열기 오류, 파싱 오류 또는 version이 1이 아닌 경우에는 탐색을 멈추고 파일 설정을 적용하지 않습니다. 이후 환경 변수 처리는 계속합니다.

데이터 경로 상수에는 이미 libcamera 디렉터리가 포함됩니다. 안내 문서의 추가 libcamera 경로와 다르므로 빌드에 지정된 경로를 확인하십시오.

각 후보의 결과에 따라 세 가지 중 하나를 선택합니다.

| 순서 | 설정 파일 후보 |
| --- | --- |
| 사용자 | XDG_CONFIG_HOME/libcamera/configuration.yaml |
| 시스템 | LIBCAMERA_SYSCONF_DIR/configuration.yaml |
| 데이터 | LIBCAMERA_DATA_DIR/configuration.yaml |

### <a id="d14-fig-developers-configuration-lookup"></a>설정 파일 선택 경로

```mermaid
flowchart TB
  v1["후보 · 순서대로 선택 · 사용자, 시스템, 데이터 순서로 확인합니다."]
  v2["없음 · ENOENT · 다음 후보를 확인하고 후보가 없으면 파일 없이 종료합니다."]
  v1 --> v2
  v3["유효 · 파일 사용 · 선택한 파일을 사용하고 탐색을 종료합니다."]
  v1 --> v3
  v4["오류 · 탐색 중단 · 다른 열기 오류나 파싱 또는 버전 오류면 파일 없이 종료합니다."]
  v1 --> v4
```

## 환경 변수의 덮어쓰기 범위

GlobalConfiguration은 아래 여섯 환경 변수가 비어 있지 않으면 해당 설정을 교체합니다. 목록도 기존 목록에 추가하지 않습니다. LIBCAMERA_IPA_FORCE_ISOLATION은 0을 포함해 비어 있지 않은 모든 값에서 `true`가 됩니다.

환경 변수는 `utils::secure_getenv`로 읽습니다. 보안 실행에서 차단되는지는 빌드의 secure_getenv 또는 issetugid 지원에 달려 있으며 둘 다 없으면 getenv를 사용합니다. 설정 노드의 값이 실제 사용으로 이어지는지도 해당 사용처에서 확인해야 합니다.

IPAManager의 force_isolation 읽기는 HAVE_IPA_PUBKEY 조건 안에 있습니다. `IPAProxy::resolvePath`는 proxy_paths의 각 항목을 디렉터리로 보고 워커 파일 이름을 붙입니다. 설정 경로 다음에는 설치 전이면 빌드 경로만, 설치본이면 IPA_PROXY_DIR을 확인합니다. 함수 주석과 안내 문서의 표현보다 구현이 우선입니다.

예를 들어 LIBCAMERA_RPI_TUNING_FILE은 IPA별 예외입니다. 값이 비어 있지 않으면 `IPAProxy::configurationFile`이 호출하는 ipaConfigurationFile이 파일 존재를 검사하지 않고 config_paths보다 먼저 반환합니다. 반환된 경로가 실제로 열렸는지는 별도로 확인하십시오.

| 환경 변수 | 대상과 사용처 |
| --- | --- |
| LIBCAMERA_IPA_CONFIG_PATH | ipa.config_paths, IPAProxy 설정 파일 탐색 |
| LIBCAMERA_IPA_FORCE_ISOLATION | ipa.force_isolation, IPAManager |
| LIBCAMERA_IPA_MODULE_PATH | ipa.module_paths, IPAManager |
| LIBCAMERA_IPA_PROXY_PATH | ipa.proxy_paths, `IPAProxy::resolvePath` |
| `LIBCAMERA_PIPELINES_MATCH_LIST` | `pipelines_match_list`, 파이프라인 선호 목록 |
| LIBCAMERA_SOFTISP_MODE | software_isp.mode, SoftwareIsp 처리 경로 선택 |

## 로그와 LTTng 추적 지점

기본 로그는 표준 오류로 출력됩니다. LIBCAMERA_LOG_FILE은 출력 대상을 지정하고 syslog도 선택할 수 있습니다. `LIBCAMERA_LOG_LEVELS`에 Configuration:DEBUG,Benchmark:INFO처럼 범주와 수준을 지정하고, LIBCAMERA_LOG_COLOR로 색상을 조정합니다. 기본 로그 확인 절차와 IPA 조회 및 격리는 관련 기존 문서를 참조하십시오.

LTTng는 특정 지점의 시각을 기록합니다. Meson의 tracing 설정과 lttng-ust 의존성이 설치본에 반영되었는지 확인하고, 사용자 공간의 libcamera 이벤트를 활성화한 세션에서 앱을 실행하십시오. 추적 지원이 없으면 일반 Macro는 인자를 빈 함수에 전달하고 IPA 시작과 종료 Macro는 코드를 만들지 않습니다.

실제 IPA 이벤트 이름은 ipa_call_begin과 ipa_call_end입니다. 안내 문서의 start와 finish 표기와 다르며 IPA 추적 분석기도 begin과 end를 짝짓습니다. 실제 호출 위치와 짝이 맞는 수집 결과를 대상 파이프라인에서 확인하십시오. 이 스크립트는 IPA 호출 구간을 분석하며 앱 전체 지연을 뜻하지 않습니다.

추적 지원이 포함된 빌드와 LTTng 사용자 공간 추적 환경이 필요합니다.

### 추적 수집 절차

```mermaid
flowchart TB
  v1["준비 · 지원 확인 · 실행할 libcamera의 추적 지원을 확인합니다."]
  v2["설정 · 세션과 이벤트 활성화 · libcamera 사용자 공간 이벤트를 선택합니다."]
  v1 --> v2
  v3["실행 · 세션 시작과 앱 실행 · 정해진 입력으로 이벤트를 수집합니다."]
  v2 --> v3
  v4["분석 · 세션 중지와 확인 · 실제 이벤트 이름과 짝을 확인합니다."]
  v3 --> v4
```

## 지연 구간과 벤치마크 경계

`PipelineHandler::queueRequest`의 request_queue와 `PipelineHandler::doQueueRequest`의 request_device_queue 사이에는 Fence 준비와 장치 큐 한도 대기가 포함될 수 있습니다. 두 이벤트의 차이를 순수 장치 처리 시간으로 부르지 마십시오.

`Request::Private::completeBuffer`의 추적은 대기 버퍼 집합에서 해당 버퍼를 제거하기 전입니다. `PipelineHandler::completeBuffer`는 그 전에 `bufferCompleted`를 발신합니다. `Request::Private::complete`는 상태를 바꾼 뒤 request_complete를 기록하며, `PipelineHandler::completeRequest`는 제출 순서에 따라 `Camera::requestComplete`를 호출합니다. 따라서 request_complete와 앱의 `requestCompleted` 관찰 시각은 다를 수 있습니다.

`Request::reuse`는 재사용 추적을 기록한 뒤 상태와 제어 값을 초기화합니다. `ReuseBuffers`는 기존 버퍼를 다시 연결하지만 Fence는 재사용하지 않습니다. Fence를 사용하는 경우 `ReuseBuffers` 플래그를 사용하지 마십시오. 호출 시 request_queue와 request_device_queue는 Request 포인터를, request_complete와 request_complete_buffer는 `Request::Private` 포인터를 받으므로 주소가 같다고 가정하지 마십시오. 동시 Request마다 서로 다른 앱 cookie를 할당하고, 앱 로그의 제출 번호와 재사용 경계를 함께 기록하십시오. 주소나 cookie는 반복될 수 있으며 빌드마다 디코딩된 필드도 다를 수 있습니다. 확인 가능한 정보를 대조해 유일하게 연결되는 이벤트만 매칭하고, 모호한 구간은 제외하십시오. 자세한 완료 절차는 Request 완료와 재사용 문서를 참조하십시오.

Benchmark는 기본적으로 30 프레임을 건너뛰고 다음 30 프레임을 측정합니다. software_isp.measure.skip과 software_isp.measure.number로 바꾸며 number가 0이면 측정하지 않습니다. 설정한 프레임 수에 도달한 finishFrame에서 개별 프레임 값이 아닌 총 시간과 프레임당 평균 집계값을 기록합니다.

`DebayerCpu::process`는 DMA 동기화 전 startFrame부터 동기화 해제 뒤 finishFrame까지 측정합니다. 조회표 갱신, 매핑과 처리 스레드 대기는 포함하고 캡처, 처리 전 대기와 출력 신호는 제외합니다. 매핑 실패 시 finishFrame 없이 반환하지만 해당 프레임은 측정 프레임 수에 포함됩니다. 따라서 실패 시간은 합계에서 빠지고 평균의 분모에는 포함되어 평균이 왜곡될 수 있습니다. 마지막 측정 프레임에서 매핑에 실패하면 결과가 출력되지 않습니다.

`DebayerEGL::process`는 startFrame부터 GPU 처리, 필요할 때의 CPU 통계와 출력 동기화를 거친 finishFrame까지 측정합니다. 처리 실패 경로에서도 finishFrame을 호출하므로 실패 시간도 집계에 포함됩니다. 실패가 발생한 실행의 내장 집계값은 성공 결과로 사용하지 말고 버린 뒤 실패 없이 다시 측정하거나 별도 계측으로 프레임별 결과를 수집하십시오. `SwStatsCpu::processFrame`의 별도 측정은 통계를 계산하는 프레임만 다루며 Debayer 결과와 합산하거나 같은 구간으로 비교하지 않습니다.

완료 이벤트와 앱의 관찰 시각은 서로 다른 지점입니다.

### Request 완료와 앱 관찰

```mermaid
flowchart TB
  v1["제출 · request_queue · 준비 대기가 시작될 수 있습니다."]
  v2["장치 · request_device_queue · 취소 확인 전 지점입니다. 이미 취소된 Request는 장치 큐 호출 없이 완료됩니다."]
  v1 --> v2
  v3["완료 · request_complete · Request 상태를 변경한 뒤 기록합니다."]
  v2 --> v3
  v4["통지 · requestCompleted 발신 · 제출 순서를 기다린 뒤 앱에 알릴 수 있습니다."]
  v3 --> v4
  v5["재사용 · request_reuse · Request를 초기화하고 다시 제출할 수 있습니다."]
  v4 --> v5
```

## 같은 입력의 변경 전후 비교

예를 들어 두 실행 모두 DebayerCpu를 사용하도록 YAML 최상위에 version: 1을 두고, 그 형제인 configuration 아래 software_isp에 mode: cpu와 threads: 2 또는 threads: 4를 중첩합니다. LIBCAMERA_SOFTISP_MODE 환경 변수의 간섭을 제거하고, 같은 카메라와 해상도, 픽셀 포맷, 프레임 속도, 노출 조건, 버퍼 수와 앱을 고정한 채 threads만 바꾸어 비교하십시오. 각 실행에서 선택된 파일과 환경 변수, 빌드, 측정 시작과 끝, skip과 number, CPU 부하 및 전원과 주파수 조건을 기록합니다. 값은 예시이며 성능 향상을 보장하지 않습니다.

먼저 GlobalConfiguration의 선택 결과와 Benchmark가 읽을 값을 확인하고, 실제 SoftwareIsp 처리 경로를 확인한 다음 동일한 구간에서 실패 없이 수집한 집계값을 반복 비교하십시오. 프레임별 비교가 필요하면 별도로 계측하십시오. gpu 설정은 실제 GPU 사용의 증거가 아닙니다. SoftwareIsp 구현은 EGL 지원 빌드에서 디스플레이를 찾지 못하면 CPU를 선택하며, EGL 지원이 없는 빌드도 CPU 경로를 사용합니다. 로그만으로 경로가 확정되지 않으면 해당 객체 생성 지점을 관찰하십시오.

설정 오류, 취소, 버퍼 오류와 CPU 매핑 실패 또는 EGL 처리 실패를 기록합니다. 실패가 발생한 실행의 내장 집계값은 버리고 실패 없이 다시 측정하거나 별도 계측으로 프레임별 결과를 수집하십시오. 수집되지 않은 이벤트나 로그는 적용 성공의 증거가 아닙니다. 제품 수용 시험은 첫 프레임 문서의 설정 고정과 지연 수용 시험으로 이어집니다.

변경 대상 하나를 제외한 시험 조건을 고정합니다.

### 동일 입력 비교 절차

```mermaid
flowchart TB
  v1["기준 · 기준 조건 기록 · 설정 후보와 입력 및 측정 구간을 기록합니다."]
  v2["확인 · 실제 경로 확인 · 선택된 설정과 CPU 또는 EGL 사용을 확인합니다."]
  v1 --> v2
  v3["변경 · 단일 값 변경 · 동일한 입력과 측정 조건으로 다시 실행합니다."]
  v2 --> v3
  v4["판독 · 성공 표본 비교 · 실패와 취소를 분리해 반복 결과를 비교합니다."]
  v3 --> v4
```

[설정 고정과 지연 수용 시험](#d3-vendor-latency-test) · [카메라 발견](#doc-11) · [Request 제출과 완료](#doc-21) · [Request 취소와 재사용](#doc-23) · [IPA 선택과 격리](#doc-27) · [새 보드·핸들러·IPA](#doc-4)

[빌드와 기여·코드 색인](#doc-15)

<a id="doc-15"></a>

For Developers

# 빌드 선택과 변경 책임의 코드 색인

검토용 문서

설정 처리 코드를 새로 빌드했는데 시험 목록에 configuration_set이 보이지 않습니다. 공개 API 색인에는 현재 코드와 다른 함수 설명도 나옵니다. 먼저 대상 커밋과 Meson 설정을 고정하고, 시험 등록 여부와 색인의 판을 각각 확인해 주세요.

[설정과 Request 객체의 참조와 수명](#d1-fig-objects) · [설정 변경의 책임 전달](#d15-fig-developers-responsibility-and-code-index)

## 대상 버전과 빌드 선택

여기서는 공개 libcamera의 프로젝트 버전 0.8.0을 선언한 소스 트리를 기준으로 설명합니다. 제품에 채택된 커밋과 옵션은 별도로 확인해야 합니다. 같은 0.8.0이라도 커밋이 다르면 구현과 문서가 다를 수 있으므로 전체 커밋 식별자와 작업 트리의 변경 여부를 기록해 주세요.

예제로 `Camera::configure()`의 설정 처리 변경을 따라갑니다. Meson에서 test를 `true`로 설정한 뒤 빌드하고 설정 요약의 Sources, Enabled pipelines, Enabled IPA modules, Unit tests를 확인해 주세요. test의 기본값은 `false`이며 활성화하면 시험용 vimc 핸들러와 IPA가 선택에 추가됩니다.

pipelines의 auto는 대상 아키텍처에 맞는 핸들러를 고르고 all은 모두 선택합니다. ipas에 이름이 있어도 대응하는 핸들러가 선택되어야 해당 IPA가 포함됩니다. android, gstreamer, tracing 같은 feature 옵션의 auto는 환경의 의존성에 따라 결과가 달라지므로 요청값과 실제 요약을 함께 보세요.

| 확인 항목 | 판단 |
| --- | --- |
| test | `false`이면 시험을 등록하지 않습니다. `true`로 설정한 뒤 다시 구성하세요. |
| pipelines와 ipas | 요청한 이름과 실제 Enabled 항목을 대조하세요. |
| feature 옵션 | auto는 포함 보장이 아닙니다. 의존성과 실제 요약을 확인하세요. |

## API·ABI 영향과 색인의 판

API는 프로그램이 소스 코드에서 호출하는 함수와 자료형의 약속입니다. ABI는 컴파일된 프로그램과 라이브러리가 함수 호출과 자료 배치를 맞추는 이진 약속입니다. 소스가 다시 컴파일되는지와 기존 실행 파일이 새 라이브러리에서 동작하는지는 따로 확인해야 합니다.

0.y.z에서는 API 또는 ABI가 깨질 때 y를 올리고, 계속되는 개발에는 z를 올리는 규칙입니다. 릴리스 사이의 API·ABI 호환성은 보장되지 않습니다. 현재 공유 라이브러리의 soname은 주 버전과 y를 사용합니다.

공개 색인은 앱이 사용하는 API를, 내부 색인은 구현까지 살피는 개발자를 위한 것입니다. 두 색인의 버전 표시를 Meson의 Sources와 대조하고 전체 커밋도 빌드 기록으로 확인하세요. 표시가 같아도 커밋 일치가 입증되지 않으면 대상 커밋에서 문서를 다시 생성합니다. Git 정보가 없으면 버전 표시가 프로젝트 버전으로 대체될 수 있습니다.

documentation은 기본적으로 auto입니다. Doxygen과 dot이 있으면 공개 및 내부 API 생성 대상이 준비됩니다. 문서 전체 생성에는 Sphinx와 필요한 모듈도 필요하며 doxylink는 1.6.1 이상이어야 합니다. 도구와 의존성을 갖춘 뒤 문서를 빌드하고 생성된 색인을 확인하세요.

## 수정 책임과 관련 장의 코드 색인

설정 변경에서는 앱이 `Camera::generateConfiguration()`으로 설정을 얻어 수정하고 `CameraConfiguration::validate()`의 결과를 살핍니다. 조정된 값은 앱이 수용 여부를 결정합니다. `Camera::configure()`는 획득 상태와 설정의 유효성을 확인한 뒤 `PipelineHandler::configure()`에 처리를 넘깁니다.

핸들러 구현은 검증된 설정을 장치에 적용하고 각 설정에 스트림을 연결합니다. 따라서 앱의 수용 판단을 바꿀지, 공통 검사를 바꿀지, 특정 핸들러의 적용 동작을 바꿀지 먼저 구분하세요. 단일 소유 객체를 오래 빌리는 API를 추가한다면 소유자가 유효성을 보장하는 기간과 빌리는 쪽의 사용 범위를 API에 상세히 문서화해야 합니다.

발견·등록·사용권과 첫 확인, 팩토리·핸들러 선택과 수명, 영상 경로, 프레임 수명, 복구, 호환 계층, 알고리즘, GStreamer, 설정 우선순위·추적·지연 비교에서 각 동작을 이어서 살펴보세요. 호환 앱의 장치 열기 문제는 V4L2CompatManager::openat, 프레임 처리 문제는 CameraStream::process에서 확인합니다. RkISP1 요청 완료 지연은 PipelineHandlerRkISP1::tryCompleteRequest, GStreamer 형식 협상 실패는 gst_libcamera_src_negotiate에서 살펴봅니다.

앱이 카메라를 획득하고 설정을 준비하는 사례입니다.

| 클래스와 함수 | 찾아갈 동작 | 시험과 한계 |
| --- | --- | --- |
| `CameraManager::start()` | [카메라 발견](#doc-11) | configuration_set은 지정된 가상 카메라가 없으면 건너뜁니다. |
| `Camera::configure()`와 `PipelineHandler::configure()` | [스트림 후보와 경로](#doc-16) | configuration_set은 기본·변경·무효 설정을 다루며 제품별 처리를 보장하지 않습니다. |
| `Camera::queueRequest()`와 `PipelineHandler::queueRequest()` | [Request 제출과 완료](#doc-21) | 캡처는 완료 수를 대조하지만 완료 콜백의 재큐 반환값을 검사하지 않습니다. |
| `Request::addBuffer()` | [버퍼 할당과 등록](#doc-19) | buffer_import는 외부 버퍼 경로를 다루지만 완료 콜백의 재큐 반환값을 검사하지 않습니다. |

### <a id="d15-fig-developers-responsibility-and-code-index"></a>설정 변경의 책임 전달

```mermaid
flowchart TB
  v1["생성 · 기본 설정 생성 · 앱이 Camera::generateConfiguration()으로 설정을 받습니다."]
  v2["판단 · 설정 검증과 수용 · 앱이 검증 결과와 조정된 값을 확인합니다."]
  v1 --> v2
  v3["호출 · 공개 함수 검사 · Camera::configure()가 상태와 설정을 검사합니다."]
  v2 --> v3
  v4["적용 · 핸들러 설정 · PipelineHandler::configure() 구현이 설정을 적용하고 스트림을 연결합니다."]
  v3 --> v4
```

## 기존 시험 범위와 회귀 시험

설정 변경 후 Meson 시험 목록에서 camera 묶음의 configuration_set이 등록됐는지 확인하고 실행하세요. 목록에 없다면 빌드 성공과 별개로 test 설정과 다시 구성한 빌드 디렉터리를 확인합니다.

시험이 등록돼도 지정된 vimc 카메라가 없으면 CameraTest는 skip을 반환합니다. `CameraManager` 시작 실패나 스트림이 없는 카메라는 실패입니다. skip은 통과가 아니므로 가상 장치 환경을 갖춘 뒤 다시 실행하세요.

configuration_set은 기본 설정과 크기를 바꾼 설정, 미획득 상태와 무효 설정을 검사합니다. 변경한 조건을 직접 확인하는 회귀 사례를 추가하고 기대 결과와 반환값을 검사하세요. 실제 제품의 센서와 옵션에서도 별도로 실행해야 합니다.

camera_reconfigure는 격리된 vimc IPA의 반복 전후 파일 디스크립터 수를 비교하지만 `startAndStop()`의 반환값을 검사하지 않습니다. 따라서 이 시험의 통과만으로 반복 촬영의 성공을 판단할 수 없습니다.

| 결과 | 다음 행동 |
| --- | --- |
| 미등록 | test 설정과 빌드 구성을 확인합니다. |
| skip | 지정된 가상 카메라를 준비하고 다시 실행합니다. |
| 실패 | 출력과 환경을 살펴 원인을 고친 뒤 해당 시험을 다시 실행합니다. |
| 통과 | 시험의 범위와 한계를 확인하고 변경에 필요한 사례를 추가합니다. |

## 기여 조건과 사람 검토

변경 이유와 동작, 시험 결과를 사람이 이해할 수 있게 정리하고 관련 커밋에 checkstyle.py를 실행하세요. 이 도구는 잠재적 문제와 수정 제안을 보여 줍니다. 오탐이 가능하므로 코드와 스타일 규칙을 사람이 대조해 판단하고 제안된 변경을 무조건 적용하지 않습니다.

libcamera 패치는 공개 libcamera-devel 메일링 리스트에서 검토합니다. 기여자는 변경 이유를 설명하는 커밋 메시지와 각 패치의 Signed-off-by를 준비하고 개발자 원산지 증명에 따른 제출 권한을 확인해야 합니다. 자동 검사 통과는 사람의 검토나 채택을 뜻하지 않습니다.

프로젝트는 사람에게 전달할 코드, 문서, 커밋 메시지, 버그 보고서 등을 생성형 AI로 일부라도 작성한 기여물을 받지 않습니다. AI 에이전트가 메일링 리스트, 채팅, Git 저장소 등 프로젝트 인프라와 상호작용하는 것도 허용하지 않습니다. 사람이 작성한 원문에 사용하는 언어 번역 도구는 이 정책의 적용 범위 밖입니다. 이 원고는 AI가 작성했으므로 기여물로 사용할 수 없습니다.

설정 변경 사례는 대상 커밋의 시험 결과와 제품 실행 결과를 기록한 뒤 설정 우선순위·추적·지연 비교로 이어서 살펴보세요.

[제품 버전·빌드 선택과 변경 영향](#d3-vendor-build-impact) · [핸들러 선택](#doc-12) · [재설정 실패](#doc-24) · [설정과 지연 측정](#doc-14)

<a id="doc-16"></a>

For Developers

# 스트림 후보와 경로 배정

검토용 문서

미리보기용 설정 후보를 받아 크기 하나를 바꾼 뒤 적용했더니 거절될 수 있습니다. 후보는 확정된 구성이 아니라 검증을 시작하기 위한 출발점입니다.

`Camera::generateConfiguration()`은 원하는 용도를 뜻하는 StreamRole 목록을 받아 핸들러가 만든 `CameraConfiguration` 후보를 돌려줍니다. 스트림은 카메라의 영상 출력 하나입니다. 앱은 후보를 고친 뒤 `validate()`로 상태를 확인합니다.

후보를 만드는 동안에도 핸들러가 값을 바꿀 수 있으므로 앱은 원래 요청을 따로 보관합니다. `validate()`가 `Invalid`면 중단합니다. `Adjusted`면 바뀐 값을, `Valid`여도 이미 조정됐을 수 있는 후보를 원래 요청과 대조합니다.

`Camera::configure()`는 기존 스트림 연결을 지우고 다시 검증합니다. 여기서 `Adjusted`나 `Invalid`가 나오면 `-EINVAL`로 거절합니다. 설정 객체가 바뀌었어도 아직 장치에 적용된 것은 아닙니다. `Valid`일 때만 핸들러가 적용을 시도합니다.

상태 검사는 Camera가, 출력 조합과 경로 배정은 장치별 핸들러가 맡습니다. 거절 원인은 이 두 단계를 나누어 찾으면 됩니다.

[카메라 발견부터 촬영 시작까지 · 설정 적용](#d1-fig-discovery) · [configure의 거절 분기와 활성 스트림 갱신](#d16-fig-dev-configure-revalidation)

[출력 조합과 스트림](#doc-6)

## 스트림 설정의 객체 관계와 적용 순서

### RAW와 처리 영상의 데이터 구분

센서는 빛을 영상 데이터로 바꾸며 RAW는 처리 전의 센서 베이어 데이터입니다. 베이어는 빨강과 초록과 파랑 픽셀의 배열 방식이며 ISP는 원시 데이터에 색 보정과 잡음 제거 등을 적용해 처리 영상을 만듭니다.

### Camera, 스트림 설정, 핸들러의 연결

libcamera는 이 장에 나오는 객체들을 제공하는 카메라 소프트웨어입니다. 앱이 카메라 하나를 다룰 때 호출하는 객체는 `Camera`입니다.

카메라의 영상 출력 하나는 `Stream`이라는 객체로 나타냅니다.

원하는 용도는 `StreamRole`이라는 값으로 알립니다. 이 값을 아래에서는 역할이라고 부릅니다. 미리보기 역할은 `Viewfinder`입니다. 녹화 역할은 `VideoRecording`입니다. 정지 영상 역할은 `StillCapture`입니다. 원시 데이터 역할은 `Raw`입니다.

스트림 설정을 순서대로 담고 함께 검증하는 객체는 `CameraConfiguration`입니다. 객체 안의 설정 하나를 항목이라고 부릅니다. 항목에는 포맷, 크기, 버퍼 수가 들어갑니다. 버퍼는 촬영한 영상 한 장을 담는 메모리입니다.

파이프라인 핸들러는 장치 종류에 따라 다른 처리를 맡는 객체이며, 줄여서 핸들러라고 부릅니다. `Camera`는 앱의 요청을 받아 핸들러를 호출합니다.

이 장에 나오는 `rkisp1` 핸들러는 Main Path와 Self Path라는 출력 경로를 가진 ISP를 맡습니다.

ISI는 i.MX8 계열에서 영상 입력을 받아 크기와 포맷을 처리하는 장치입니다. 이 장치는 `imx8-isi` 핸들러가 맡습니다.

### 사용권 획득부터 Request 큐 등록까지의 단계

```
카메라의 사용권을 얻습니다
generateConfiguration(): 역할에 맞는 설정 후보를 만듭니다
Application이 필요하면 후보의 값을 고칩니다
validate(): 설정을 검사하고 필요하면 조정합니다
configure(): 검증된 설정을 장치에 적용합니다
Capture를 시작하고 Request를 Queue에 넣습니다
```

Request는 영상을 캡처해 달라고 카메라에 맡기는 작업 단위입니다. 큐는 작업이 들어온 순서대로 처리를 기다리는 목록입니다.

`acquire()`로 카메라 사용권을 획득합니다. 카메라가 목록에 보인다고 해서 획득까지 된 것은 아닙니다.

`validate()`의 결과는 세 가지입니다.

1. `Valid`는 설정을 그대로 쓸 수 있다는 뜻입니다.
2. `Adjusted`는 값을 바꾸었다는 뜻입니다.
3. `Invalid`는 설정을 받아들일 수 없다는 뜻입니다.

## 역할별 설정 후보의 생성과 선택

`generateConfiguration()`은 역할 목록을 받아 설정 후보를 만듭니다. 돌려받는 객체는 확정된 구성이 아니라 출발점이 되는 후보입니다. 후보를 만드는 일, 설정을 직접 고치는 일, 검증하고 적용하는 일은 서로 다른 단계입니다.

### Camera의 선행 검사와 핸들러의 후보 생성

Camera의 `generateConfiguration()`은 카메라 상태를 확인한 뒤 역할 수가 `streams()`의 크기를 넘으면 `nullptr`을 반환합니다. 이 선행 검사를 통과해야 핸들러의 후보 생성과 그 안의 상한 검사에 도달합니다.

`rkisp1`과 `imx8-isi`는 후보를 만든 뒤 내부에서 `validate()`를 호출하고, 반환 상태는 버립니다. 그래서 돌려받은 객체에는 조정이 이미 반영되어 있을 수 있습니다. `Invalid`인 객체가 반환될 수도 있습니다.

### cam의 역할 재시도와 후보 수락 조건

`cam`은 명령행 옵션을 받아 카메라를 설정하고 영상을 캡처하는 프로그램입니다. 그중 스트림 옵션은 원하는 스트림의 역할과 설정을 적는 옵션입니다.

1. 스트림 옵션이 하나라도 있으면 그 옵션으로 만든 역할 목록 하나만 시험합니다. 코드 주석은 역할을 명시한 경우에는 다른 역할을 시험할 필요가 없다고 설명합니다. 역할을 적지 않았거나 잘못 적은 항목의 역할은 `Viewfinder`가 됩니다.
2. 스트림 옵션이 전혀 없으면 `Viewfinder` 하나를 먼저 시험합니다. 실패하면 `Raw` 하나를 시험합니다. 두 역할을 함께 요청하는 것은 아닙니다.
3. 후보가 있고 항목 수가 역할 수와 같으면 수락합니다. 이 단계에서는 포맷과 크기를 비교하지 않습니다.
4. 영상의 방향 옵션과 스트림 옵션을 후보에 반영한 뒤 `validate()`를 호출합니다.
5. 결과가 `Invalid`이면 중단합니다. `Adjusted`이면 `--strict-formats` 옵션이 있을 때만 중단합니다.

### 역할 목록 시험에서 설정 보관까지의 분기

스트림 옵션이 있으면 역할 목록은 하나이며 RAW를 다시 시도하지 않습니다.

```mermaid
flowchart TB
  v1["cam · 역할 목록 결정"]
  v2["핸들러 · 후보 생성"]
  v3["cam · 항목 수 비교"]
  v4["cam · 옵션 반영·validate"]
  v5["cam · 설정 보관"]
  v6["cam · 중단"]
  v1 -->|"목록 하나 시험"| v2
  v2 -->|"결과 반환"| v3
  v3 -->|"실패하고 다음 목록 있음"| v2
  v3 -->|"개수 일치"| v4
  v3 -->|"남은 목록 없음"| v6
  v4 -->|"Valid 또는 Adjusted 허용"| v5
  v4 -->|"반영 실패, Invalid, strict의 Adjusted"| v6
```

### 빈 역할 목록과 숨은 포맷 조정

빈 역할 목록을 주면 `rkisp1`과 `imx8-isi`는 빈 설정을 반환하며, 이것은 실패가 아닙니다.

크기만 지정해도 스트림 옵션이 있는 것으로 칩니다. 이때는 `Raw`를 다시 시도하지 않습니다. RAW가 필요하면 역할에 `raw`를 직접 지정해야 합니다.

핸들러의 내부 검증에서 이미 반영한 조정은 cam이 검증할 때 `Adjusted`로 다시 나타나지 않을 수 있습니다. 따라서 `--strict-formats`를 통과해도 항목마다 픽셀 포맷(`pixelFormat`)과 크기(`size`)를 원래 요청과 비교해야 합니다.

예를 들어 `imx8-isi`에서는 RAW 요청이 `YUYV`라는 처리 포맷의 후보로 바뀔 수 있습니다. 이 포맷은 색을 밝기 성분과 색 차이 성분으로 나누어 나타내는 YUV 방식입니다. 이렇게 바뀐 후보도 항목 수가 같으면 수락될 수 있습니다. 처리 영상 역할에 RAW가 들어간 후보도 마찬가지입니다.

`cam`은 화면 출력 옵션 `--display`를 지원하도록 빌드되기도 합니다. 이 옵션을 사용하면 `Viewfinder` 스트림 하나만 허용합니다.

## <a id="d16-dev-configure-revalidation"></a>직접 추가한 설정의 검증과 configure 재검증

`addConfiguration()`은 설정 객체에 항목을 직접 추가합니다. 아무 검사 없이 목록 뒤에 붙입니다. 따라서 역할 요청으로는 후보를 받지 못하는 조합도 직접 만들 수는 있습니다. 그 조합의 판정은 `validate()`에서 이루어집니다.

### 원래 요청 보존과 조정 결과의 수락

직접 구성할 때는 다음 순서를 권합니다.

1. 원래 요청의 항목 수, 포맷, 크기, 버퍼 수를 따로 저장합니다. `validate()`가 객체의 값을 그 자리에서 고치기 때문입니다.
2. `validate()`를 호출하고 결과가 `Invalid`이면 중단합니다.
3. 결과를 저장해 둔 요청과 비교해 수락할지 정합니다.
4. 수락한 객체를 다시 검증해 `Valid`인지 확인합니다.
5. 획득한 카메라에 `configure()`를 호출하고 반환값을 검사합니다.

### 상태 검사와 Valid 전용 재검증

`configure()`는 검증된 설정을 장치에 적용합니다. 먼저 카메라 상태를 확인합니다. 카메라 연결이 해제되었으면 `-ENODEV` 오류를 돌려줍니다. 획득 전처럼 구성할 수 없는 상태이면 오류는 `-EACCES`입니다.

그다음 모든 항목에서 `Stream` 연결을 지우고 `validate()`를 다시 호출합니다.

여기서는 `Valid`만 통과합니다. `Adjusted`도 `-EINVAL` 오류가 됩니다. 이 오류는 전달한 값이나 요청이 올바르지 않다는 뜻입니다.

libcamera의 핸들러 작성 안내는 `validate()`가 입력을 신뢰하지 않아야 한다고 설명합니다. `configure()`의 재검증도 같은 취지로 해석할 수 있습니다. 다만 이것은 해석이며, 안내가 재검증의 이유를 직접 밝힌 것은 아닙니다.

재검증을 통과하면 핸들러가 하드웨어를 구성합니다. 핸들러가 성공한 뒤에 `Camera`는 활성 스트림 목록을 갱신합니다. 활성 스트림은 이번 구성에 참여하는 스트림입니다. 카메라 상태도 이때 설정 완료를 뜻하는 `Configured`가 됩니다. 핸들러가 실패하면 그 오류가 반환됩니다. 이때는 재검증에서 거절된 경우와 달리 장치 상태가 일부 바뀌었을 수 있습니다.

### <a id="d16-fig-dev-configure-revalidation"></a>configure의 거절 분기와 활성 스트림 갱신

앱은 `validate()`의 `Adjusted` 결과를 검토해 변경을 받아들일 수 있습니다. `configure()`는 다시 검증해 `Valid`만 통과시키며 `Adjusted`와 `Invalid`는 거절합니다.

```mermaid
flowchart TB
  v1["앱 · configure 호출"]
  v2["Camera · 상태 확인"]
  v3["Camera · 재검증"]
  v4["핸들러 · 하드웨어 구성"]
  v5["Camera · 활성 스트림 갱신"]
  v6["Camera · 오류 반환"]
  v1 -->|"상태 검사"| v2
  v2 -->|"허용 상태"| v3
  v2 -->|"EACCES 또는 ENODEV"| v6
  v3 -->|"Valid"| v4
  v3 -->|"Adjusted 또는 Invalid"| v6
  v4 -->|"성공"| v5
  v4 -->|"실패"| v6
```

### 하드웨어와 첫 항목에 따른 RAW 추가 결과

미리보기 후보에 RAW 항목을 직접 추가하면 결과가 다음과 같이 갈립니다.

| 조건 | 추가한 RAW 항목 |
| --- | --- |
| `rkisp1`, 첫 항목이 처리 영상 | 제거합니다 |
| `imx8-isi`, 카메라의 스트림이 1개 | 상한을 넘으므로 잘라 냅니다 |
| `imx8-isi`, 스트림이 2개 이상이고 첫 항목이 처리 영상 | `YUYV`로 바꿉니다 |
| `imx8-isi`, 스트림이 2개 이상이고 첫 항목이 RAW | 첫 항목의 RAW 포맷과 크기로 맞춥니다 |

`imx8-isi`에서는 베이어 데이터만 내는 센서의 미리보기 후보가 RAW일 수 있습니다. 따라서 항목을 추가하기 전에 첫 항목의 포맷을 확인해야 합니다.

항목이 둘이 되면 폭 상한이 2048로 줄어듭니다. 이때 알맞은 센서 크기가 없으면 `Invalid`입니다.

### configure 실패별 오류와 점검 대상

| 실패 지점 | 결과 | 확인할 것 |
| --- | --- | --- |
| 카메라 연결 해제 | `-ENODEV` | 장치 상태입니다 |
| 획득 전이거나 허용되지 않는 상태 | `-EACCES` | `acquire()` 여부입니다 |
| 재검증 결과가 `Valid`가 아님 | `-EINVAL` | 객체가 바뀌었는지 비교합니다 |
| 핸들러의 `configure` 실패 | 핸들러의 오류 값 | 핸들러 로그와 장치 상태입니다 |
| 핸들러가 `Stream`을 연결하지 않음 | `Fatal` 로그를 남깁니다 | 핸들러 구현 오류입니다 |

빈 설정은 `rkisp1`과 `imx8-isi` 모두 `Invalid`로 판정합니다.

## <a id="d16-dev-rkisp1-paths"></a>RkISP1의 Main Path와 Self Path 배정

`rkisp1`의 `validate()`는 각 항목을 Main Path나 Self Path에 배정합니다. 두 경로는 받을 수 있는 포맷과 크기가 다를 수 있습니다.

항목의 순서가 곧 경로가 되는 것은 아닙니다. 역할로 후보를 만들 때는 첫 항목을 Main Path, 둘째 항목을 Self Path 기준으로 만듭니다. 최종 배정은 `validate()`가 다시 정합니다.

### Self Path 유무와 동시 출력 상한

운영체제는 카메라를 이루는 장치들의 연결을 미디어 장치라는 그래프로 나타냅니다. 이 그래프의 구성 요소 하나를 엔티티라고 합니다.

`rkisp1_selfpath`라는 엔티티가 있으면 사용할 수 있는 경로는 2개입니다. 없으면 Main Path 1개입니다.

카메라를 만드는 `createCamera()`은 Self Path가 없어도 두 경로의 스트림을 모두 카메라에 등록합니다. 따라서 `streams()`의 크기가 2라고 해서 두 스트림을 함께 받을 수 있는 것은 아닙니다.

### 상한 절단과 RAW 혼합 제거

`validate()`는 먼저 목록을 정리합니다. 여기에 나오는 센서 설정은 앱이 센서의 비트 깊이나 출력 크기 등을 지정하는 설정 묶음입니다. 비트 깊이는 픽셀 값 하나를 나타내는 비트 수입니다.

1. 빈 설정이나 잘못된 센서 설정은 `Invalid`입니다. 센서 설정의 비트 깊이는 8, 10, 12만 받습니다.
2. 경로 수를 넘는 항목을 뒤에서부터 잘라 내고 `Adjusted`로 표시합니다. 경로가 하나이면 첫 항목만 남습니다.
3. 남은 첫 항목이 RAW면 그 하나만 남깁니다. 아니면 RAW 항목을 모두 지웁니다.

3번의 이유는 RAW와 처리 영상을 동시에 캡처할 수 없기 때문입니다. 코드 주석은 첫 스트림이 종류를 정하게 한다고 설명합니다.

상한에 따른 절단은 RAW 정리보다 먼저입니다. 그래서 경로가 둘일 때 `[YUV, Raw, YUV]`를 넣으면 셋째가 먼저 잘립니다. 이어서 RAW가 지워져 `YUV` 하나만 남습니다. 처리 영상 두 개와 RAW 하나를 넣어도 처리 영상 하나만 남을 수 있는 것입니다. `[Raw, YUV]`를 넣으면 RAW만 남습니다.

### 항목 평가 순서와 경로별 조정 시도

항목이 두 개이고 첫 항목이 두 경로에 모두 맞으면 둘째 항목부터 평가합니다. 첫 항목은 둘째 항목이 쓰지 않는 경로에서도 처리할 수 있기 때문입니다. 두 항목이 모두 어느 경로에나 맞으면 둘째가 Main Path를, 첫째가 Self Path를 받습니다.

Self Path가 없으면 Main Path만, 그 외에는 각 항목을 다음 순서로 시험합니다.

1. 값을 조정하지 않고 Main Path를 시험합니다.
2. 조정 없이 Self Path에서 시험합니다.
3. 조정을 허용하고 Main Path에서 시험합니다.
4. Self Path에 조정을 허용해 시험합니다.

남은 경로가 모두 거절하면 `Invalid`입니다. 앞에서 정한 배정을 되돌려 다시 찾는 코드는 없습니다. 따라서 첫 후보를 Main Path 기준으로 만들었다고 해서 최종 경로가 그때 정해진 것은 아닙니다. 이 배정 순서는 RkISP1에 해당합니다.

버퍼 수가 4보다 작은 항목은 조정 없이 시험하면 통과하지 못합니다. 조정을 허용한 시도에서는 버퍼 수를 4로 올리고 `Adjusted`가 됩니다.

### 경로 수용, 조정, 거절의 분기

항목이 둘이고 첫 항목이 두 경로에 모두 맞으면 둘째 항목을 먼저 평가합니다.

```mermaid
flowchart TB
  v1["validate · 개수·RAW 정리"]
  v2["validate · 평가 순서 결정"]
  v3["validate · 무조정 시도"]
  v4["validate · 조정 시도"]
  v5["validate · 경로 확정"]
  v6["validate · Invalid 반환"]
  v1 -->|"남은 항목"| v2
  v2 -->|"항목별 평가"| v3
  v3 -->|"그대로 수용"| v5
  v3 -->|"두 경로 불가"| v4
  v4 -->|"조정해 수용"| v5
  v4 -->|"모두 거절"| v6
  v5 -->|"다음 항목 있음"| v3
```

### Dewarper 사용 시 조정 판정 기준

Dewarper는 렌즈 왜곡 보정 등을 위해 ISP 출력 뒤에서 영상을 다시 처리하는 장치입니다. 처리 영상에 Dewarper를 쓰면 위의 1번과 2번 시도에서 판정 기준이 다릅니다. 이 두 시도를 이 장에서는 조정 없는 시도라고 부릅니다.

먼저 Main Path나 Self Path가 ISP 출력의 값을 검사합니다. 그다음 Dewarper가 자신이 내보낼 영상의 값을 검사합니다. Dewarper 출력은 ISP 경로와 별개이므로 크기를 원래 요청한 값으로 되돌린 뒤 검사합니다.

조정 없는 시도의 판정은 Dewarper를 쓰는지에 따라 다릅니다. Dewarper를 쓰지 않을 때는 경로의 검사에서 값이 바뀌면 그 시도가 실패하며, Dewarper 출력은 검사하지 않습니다.

Dewarper를 쓸 때는 경로의 검사에서 값이 바뀌었다는 이유로는 실패하지 않습니다. 그 대신 Dewarper 출력의 검사에서 값이 바뀌면 그 시도가 실패합니다.

경로가 항목을 `Invalid`로 판정한 시도는 Dewarper를 써도 실패합니다.

시도 하나가 실패해도 설정이 곧바로 `Invalid`가 되는 것은 아닙니다. 위의 순서에 따라 다음 시도로 넘어갑니다. 조정을 허용하는 3번과 4번 시도에서는 Dewarper 출력이 조정되었다는 이유로 실패하지 않습니다.

### 역할 수와 RAW 혼합에 따른 후보 거절

거절하는 위치와 로그는 역할 수와 경로 수에 따라 다릅니다. 아래 표는 카메라 상태 검사를 통과한 요청을 기준으로 합니다.

| 요청 | 먼저 거절하는 곳 | `rkisp1` 로그 |
| --- | --- | --- |
| 경로가 하나이고 역할이 두 개 | `rkisp1`의 `generateConfiguration()`에 있는 경로 수 검사 | `Too many stream roles requested` |
| 경로가 둘이고 RAW와 다른 역할이 하나씩 | 같은 함수의 RAW 역할 검사 | `Can't capture both raw and processed streams` |
| 역할이 세 개 이상 | `Camera`의 스트림 수 검사 | 핸들러를 호출하지 않으므로 남지 않음 |

세 경우 모두 `nullptr`을 반환합니다. 예를 들어 `[Viewfinder, Raw]` 요청은 경로가 둘인 장치에서는 RAW 혼합 로그를 남깁니다. 경로가 하나인 장치에서는 경로 수 검사에 먼저 걸립니다.

어느 쪽도 조정된 후보를 돌려주지 않습니다. 따라서 위의 RAW 정리 규칙은 직접 만들거나 수정한 설정에 적용됩니다.

`configure()`의 코드 주석은 i.MX8 계열의 하나인 i.MX8MP에 경로가 하나만 있다고 설명합니다. 다만 상한을 계산하는 코드는 칩의 리비전, 즉 하드웨어 버전이 아니라 `rkisp1_selfpath`의 유무를 확인합니다.

## imx8-isi의 파이프 분배와 지원 불가 조합

`imx8-isi`는 설정 조합을 검사하기 전에 매칭 단계에서 카메라별 스트림 수의 상한을 고정합니다.

### 카메라별 파이프 몫과 스트림 상한

파이프는 ISI에서 스트림의 버퍼를 받아 처리하는 단위입니다. 파이프 수를 카메라 수로 정수 나눗셈한 값이 카메라별 몫입니다.

카메라 하나의 데이터를 담는 객체는 `ISICameraData`입니다. 이 객체는 카메라별 몫과 상수 `kNumStreams`의 값 3 가운데 작은 값만큼 스트림을 만듭니다.

크로스바는 여러 센서 입력을 ISI 파이프에 연결하는 전환 장치입니다. 핸들러는 카메라마다 크로스바 출력의 시작 위치를 겹치지 않게 잡고 연결 경로를 등록합니다. 카메라 수가 파이프 수보다 많으면 매칭이 실패합니다.

### 첫 항목 포맷에 따른 RAW·YUV 검증

`imx8-isi`의 `validate()`는 상한을 넘는 항목을 잘라 내고 `Adjusted`로 표시합니다. 그다음 남은 첫 항목의 포맷으로 검증 방법을 고릅니다. 그래서 항목의 순서를 바꾸면 결과가 달라집니다.

첫 항목이 RAW면 `validateRaw` 함수가 검증합니다. 첫 항목이 처리 영상이면 `validateYuv` 함수가 맡습니다.

미디어 버스 코드는 센서와 하드웨어 블록 사이에서 주고받는 데이터 포맷을 나타내는 값으로, 아래에서는 code라고 부릅니다. RGB는 빨강, 초록, 파랑 성분으로 색을 나타내는 방식입니다.

| 구분 | 첫 항목이 RAW (`validateRaw`) | 첫 항목이 처리 영상 (`validateYuv`) |
| --- | --- | --- |
| 첫 항목 확인 | 지원하는 RAW 포맷으로 조정하고, 대응할 code가 없으면 `Invalid`입니다 | 센서에 알맞은 YUV 또는 RGB code가 없으면 `Invalid`입니다 |
| 다른 항목의 포맷 | 모두 첫 항목의 RAW 포맷이 됩니다 | RAW와 미지원 포맷은 `YUYV`가 되고, 지원하는 처리 포맷은 유지합니다 |
| 크기 | 첫 항목의 크기를 상한에 맞춘 뒤 모두 같은 크기로 바꿉니다 | 항목마다 따로 상한에 맞춥니다 |

값이 하나라도 바뀌면 `Adjusted`입니다. 스트림은 항목 순서대로 연결합니다.

### 다중 스트림 폭 제한과 센서 크기 선택

항목이 두 개 이상이면 입력 폭의 상한이 2048이 됩니다. 크기 제한은 폭과 높이에 각각 적용됩니다. 그래서 큰 크기를 요청하면 폭만 줄고 높이는 그대로일 수 있으므로, 화면 비율까지 확인해야 합니다.

imx8-isi는 검증 후 항목의 Size를 비교해 `maxSize` 하나를 선택합니다. 폭과 높이의 각 최댓값을 합치지 않으며, 종횡비가 엇갈리면 면적을 비교하고 면적이 같으면 폭을 비교합니다. 센서 크기는 첫 항목의 포맷에 맞는 code에서 고릅니다. 선택한 크기의 폭과 높이 이상이면서 폭 상한 이내인 크기를 목록에서 처음 만나는 대로 선택합니다.

### 첫 항목별 포맷 조정과 센서 크기 판정

항목 순서에 따라 RAW 경로와 처리 영상 경로가 갈립니다.

```mermaid
flowchart TB
  v1["validate · 개수·폭 제한"]
  v2["validateRaw · 모두 첫 RAW에 맞춤"]
  v3["validateYuv · 항목별 처리 포맷 조정"]
  v4["validate · 센서 크기 탐색"]
  v5["validate · Valid 또는 Adjusted"]
  v6["validate · Invalid 반환"]
  v1 -->|"첫 항목 RAW"| v2
  v1 -->|"첫 항목 처리 영상"| v3
  v2 -->|"RAW code 있음"| v4
  v2 -->|"RAW code 없음"| v6
  v3 -->|"YUV·RGB code 있음"| v4
  v3 -->|"YUV·RGB code 없음"| v6
  v4 -->|"크기 있음"| v5
  v4 -->|"크기 없음"| v6
```

### 2048 폭 제한과 RAW 후보 대체

두 스트림을 요청했는데 센서의 출력 폭이 모두 2048보다 크면 알맞은 크기가 없어 `Invalid`입니다.

역할로 후보를 만들 때 처리 영상 설정을 만들지 못하는 경우가 있습니다. 예를 들어 센서가 YUV 계열 code를 제공하지 않는 경우입니다. 이때는 `StillCapture`, `Viewfinder`, `VideoRecording` 역할에도 RAW 설정이 들어갑니다. 따라서 받은 후보의 포맷을 확인해야 합니다.

항목이 둘 이상일 때 2048 제한을 적용하는 기준은 채널이 2개인 i.MX8MP입니다. 채널은 ISI 안에서 영상 입력을 처리하는 하드웨어 단위입니다. 이 점은 코드에 할 일 주석으로 남아 있습니다. 따라서 채널이 더 많은 칩에도 같은 결론을 적용하면 안 됩니다.

## Raspberry Pi의 RAW·처리 영상 혼합 판정

Raspberry Pi의 카메라 플랫폼은 이 장에서 VC4와 PiSP로 구분합니다. VC4는 일부 모델의 영상 처리 하드웨어 계열이고, PiSP는 Raspberry Pi 5의 영상 처리 하드웨어입니다.

직접 넣은 RAW 1개와 처리 영상 1개는 두 플랫폼의 개수 검사를 모두 통과합니다. 이 검사는 항목을 지우지 않으므로, RAW를 지우는 `rkisp1`과 다릅니다.

### 센서 포맷 선택과 플랫폼 검사 순서

판정에는 두 플랫폼에 공통인 `validate()`를 사용합니다. 이 함수 안에서 플랫폼별 검사를 하는 `platformValidate()`를 호출합니다.

1. 설정이 비었거나 센서 설정이 잘못되었으면 `Invalid`입니다.
2. 항목을 RAW 목록과 출력 목록으로 나누고, 각 목록을 큰 크기부터 정렬합니다.
3. 센서 포맷을 고릅니다. 센서 설정을 명시하지 않았고 RAW가 있으면 RAW의 비트 깊이와 크기가 기준이 됩니다. 명시한 센서 설정의 비트 깊이나 크기가 선택 결과와 다르면 `Invalid`입니다.
4. 플랫폼에 맞는 개수 검사와 RAW 조정을 수행합니다.
5. RAW와 처리 영상의 포맷을 장치에 시험하고, 바뀐 값을 설정에 반영합니다.

3번 때문에 RAW 항목을 추가하면 센서 포맷의 선택 기준이 바뀔 수 있습니다.

### 혼합 설정의 검사별 수용과 거절

RAW와 처리 영상의 혼합은 개수 검사를 통과해도 뒤 검사에서 거절될 수 있습니다.

```mermaid
flowchart TB
  v1["validate · 기본 검사"]
  v2["validate · 항목 분류·센서 포맷 선택"]
  v3["platformValidate · 개수 검사·RAW 조정"]
  v4["validate · 장치 포맷 시험"]
  v5["validate · Valid 또는 Adjusted"]
  v6["validate · Invalid"]
  v1 -->|"통과"| v2
  v1 -->|"빈 설정 또는 잘못된 설정"| v6
  v2 -->|"센서 설정 일치"| v3
  v2 -->|"센서 설정 불일치"| v6
  v3 -->|"RAW 1개, 출력 2개 이하"| v4
  v3 -->|"개수 초과"| v6
  v4 -->|"성공"| v5
  v4 -->|"포맷 시험 실패"| v6
```

### 후보 미검증과 역할별 버퍼 초기값

RAW의 크기와 포맷은 센서 포맷과 플랫폼 제약에 맞추어 바뀔 수 있으며, 그러면 `Adjusted`입니다. 이후 장치의 포맷 시험이 실패하면 `Invalid`입니다.

후보를 만드는 과정도 `rkisp1`, `imx8-isi`와 다릅니다. Raspberry Pi의 `generateConfiguration()`은 후보를 반환하기 전에 `validate()`를 호출하지 않습니다. 따라서 `[Viewfinder, Raw]` 후보 두 개가 돌아와도 플랫폼 검사를 통과한 것은 아닙니다. 앱이 검증 함수를 호출해야 합니다.

역할별 버퍼 수의 초기값도 다릅니다. `Raw`는 2, `StillCapture`는 1, `VideoRecording`과 `Viewfinder`는 4입니다.

VC4의 코드 주석은 RAW 하나 "또는" 처리 영상 두 개라고 적고 있습니다. 그러나 개수 검사 조건 자체는 RAW 1개와 처리 영상의 혼합을 거절하지 않습니다.

## Request 큐의 전달 한도와 스트림 버퍼 수

`Request`는 캡처에 사용할 버퍼와 제어 값을 담아 카메라 큐에 넣는 작업 단위입니다. 구성이 끝난 뒤에 다루는 Request 수는 스트림 수와 별개의 값입니다.

### 준비 상태와 큐 순서에 따른 장치 전달

앱은 원하는 만큼 Request를 큐에 넣을 수 있습니다. 핸들러는 Request를 대기 큐에 두고, 준비가 끝난 것부터 넣은 순서대로 장치에 보냅니다. 맨 앞의 Request가 준비되지 않았으면 뒤의 Request도 앞지르지 않습니다.

핸들러는 장치에 동시에 보내는 Request의 한도를 `maxQueuedRequestsDevice_`에 가지고 있습니다. 장치에 들어간 Request의 수가 이 값에 이르면 나머지는 기다립니다.

```
Request를 대기 Queue 뒤에 넣습니다
장치의 Request 수가 한도이면 기다립니다
맨 앞 Request의 준비가 끝나지 않았으면 기다립니다
맨 앞 Request를 꺼내 장치에 보냅니다
전달에 실패하면 그 Request를 취소합니다
```

### 대기 큐와 장치 처리 사이의 전달 조건

큐에 넣은 Request 수와 장치에서 처리 중인 Request 수는 다를 수 있습니다.

```mermaid
flowchart TB
  v1["앱 · Request 큐 등록"]
  v2["핸들러 · 대기 큐 보관"]
  v3["핸들러 · 전달 조건 확인"]
  v4["장치 · Request 처리"]
  v1 -->|"접수"| v2
  v2 -->|"맨 앞 Request"| v3
  v3 -->|"미준비 또는 한도 도달"| v2
  v3 -->|"준비됨, 여유 있음"| v4
```

### 핸들러별 Request 한도와 bufferCount

스트림 하나에 사용할 버퍼의 수는 `bufferCount`라는 설정 값으로 나타냅니다.

`rkisp1`은 장치에 보내는 Request 한도를 4로 지정합니다. 이 핸들러의 최소 버퍼 수도 4이지만 두 상수는 역할이 다릅니다. `rkisp1`은 후보의 `bufferCount`를 4로 만들고, 이보다 작은 값은 검증할 때 4로 올립니다.

`imx8-isi`는 생성자에서 Request 한도를 따로 지정하지 않습니다. 후보의 `bufferCount`는 4로 만들지만, 처리 영상 검증에는 최소값 검사가 없습니다. 버퍼를 내보내고 가져올 때는 각 스트림의 `bufferCount`를 그대로 사용합니다.

### Request 취소와 스트림 시작의 부분 실패

준비나 장치 전달에 실패한 Request는 취소됩니다.

`imx8-isi`의 `start()`는 활성 스트림을 차례로 시작합니다. 중간에 실패하면 이 함수 안에서는 앞서 시작한 스트림을 되돌리지 않고 오류를 반환합니다. 따라서 오류를 일부러 일으키는 오류 주입 시험으로 실패 뒤의 상태를 확인해야 합니다.

## cam의 Request 생성과 재사용

`cam`은 정해진 수의 Request를 만들고, 완료된 Request를 다시 사용합니다. Request 수는 `nbuffers`이며, 스트림별로 할당된 버퍼 수 가운데 최솟값입니다.

Request 하나에는 각 스트림에서 같은 순번의 버퍼를 담습니다. 버퍼가 더 많은 스트림의 남는 버퍼는 이 Request들에 담기지 않습니다.

### 버퍼 할당부터 최초 큐 등록까지의 준비

싱크는 `cam`에서 완료된 Request를 넘겨받아 처리하는 객체입니다. 예를 들어 화면 출력이나 파일 옵션을 사용할 때 만들어집니다.

1. 스트림마다 버퍼를 할당하고 Request 수를 정합니다.
2. Request를 만들어 버퍼를 담습니다. 싱크가 있으면 버퍼를 싱크에 매핑합니다. 매핑은 버퍼를 프로그램이나 출력 장치가 사용할 수 있게 연결하는 일입니다.
3. 싱크를 시작한 뒤 카메라를 시작합니다.
4. Request를 큐에 넣습니다. 여기서 실패하면 카메라와 싱크를 중지합니다.

### 취소, 캡처 한도, 싱크 보유의 판정

`cam`에서는 캡처할 횟수의 한도를 정할 수 있습니다. 이 한도에 도달했을 때 보내는 신호가 `captureDone`입니다.

싱크는 넘겨받은 Request를 한동안 보유할 수 있습니다. Request를 놓아줄 때는 `cam`의 `sinkRelease()` 함수로 이어집니다.

완료된 Request는 표에 나온 순서대로 판정합니다.

| 순서 | 판정 | 동작 |
| --- | --- | --- |
| 1 | Request가 취소됨 | 처리하지 않고 다시 넣지도 않습니다 |
| 2 | 캡처 한도에 이미 도달함 | 바로 반환합니다 |
| 3 | 싱크가 있음 | Request를 넘기고, 싱크가 보유하는지 기록합니다 |
| 4 | 완료 횟수를 늘려 한도에 도달함 | `captureDone`을 보내고 반환합니다 |
| 5 | 싱크가 Request를 보유함 | 반환하고, `sinkRelease()`에서 다시 넣기를 시도합니다 |
| 6 | 그 밖의 경우 | `reuse(Request::ReuseBuffers)`를 호출한 뒤 다시 넣어 봅니다. |

표의 마지막 줄에 있는 호출은 버퍼를 유지한 채 Request를 다시 쓰도록 합니다.

싱크가 보유한 Request도 완료 횟수에 포함됩니다. 따라서 싱크가 마지막 Request를 보유해도 종료 신호는 전송됩니다.

### 완료 Request의 종료 신호와 Requeueing 분기

한도 판정이 보유 여부 판정보다 먼저이며, 다시 넣을 때도 큐 등록 한도를 확인합니다.

```mermaid
flowchart TB
  v1["cam · Request 큐 등록"]
  v2["cam · 싱크 전달·완료 횟수 증가"]
  v3["cam · captureDone 전송"]
  v4["싱크 · Request 보유"]
  v5["cam · 재사용·큐 등록 시도"]
  v1 -->|"완료 알림"| v2
  v2 -->|"한도 도달"| v3
  v2 -->|"미도달, 보유"| v4
  v2 -->|"미도달, 미보유"| v5
  v4 -->|"sinkRelease"| v5
  v5 -->|"큐 등록 횟수가 한도 미만"| v1
```

### 큐 등록 횟수 한도와 미확인 반환값

`cam`이 Request를 큐에 넣은 횟수는 `queueCount_`입니다. 완료 횟수를 세는 `captureCount_`와는 서로 다른 값입니다.

큐에 넣은 횟수가 한도에 이르면 `cam`의 `queueRequest()`는 아무것도 넣지 않고 0을 반환합니다. `sinkRelease()`에서 호출해도 같습니다. 그래서 한도가 Request 수보다 작으면 일부 Request는 큐에 들어가지 않지만 오류가 되지 않습니다. 한도가 0이면 사용자가 중단할 때까지 캡처합니다.

큐에 다시 넣을 때 반환값을 검사하지 않습니다. 큐에 넣은 횟수도 장치에 성공적으로 전달했는지 확인하기 전에 늘립니다. Request 수가 줄어드는 현상을 조사할 때는 이 두 지점을 확인해야 합니다.

## imx8-isi의 버퍼 전달 부분 실패

`imx8-isi`는 Request 하나에 담긴 버퍼를 스트림별 파이프에 차례로 넣습니다. 첫 실패에서 바로 반환합니다.

### 버퍼별 완료와 Request 완료 조건

정상 완료는 버퍼 단위로 도착합니다. `bufferReady()` 함수는 완료된 버퍼를 받아 그 버퍼가 속한 Request를 찾습니다. 마지막 버퍼까지 완료되었을 때 Request 완료를 알립니다. 따라서 한 스트림의 버퍼가 도착한 것만으로는 Request가 끝나지 않습니다.

### 크로스바 시작 위치와 파이프 번호

카메라마다 크로스바에서 쓰는 시작 위치는 `xbarSourceOffset_`에 담깁니다. 이 값은 먼저 등록한 카메라 수에 카메라당 스트림 수를 곱한 것입니다.

imx8-isi의 `pipeIndex()`는 카메라별 시작 위치 `xbarSourceOffset_`에 스트림 순번을 더합니다. 예를 들어 시작 위치가 2라면 순번 0과 1의 스트림은 각각 파이프 2와 3을 씁니다.

크로스바의 연결 경로는 사용 횟수가 0일 때 장치를 획득하면서 모든 카메라의 경로를 함께 적용합니다. 이 적용이 실패하면 획득이 실패합니다. 따라서 카메라 두 대를 쓰는 제품은 한 대씩 시험한 결과에 더해 동시 캡처도 확인해야 합니다.

### 이미 전달된 버퍼의 반환 시점 검증

이 경우에는 설정을 마친 뒤 버퍼를 전달하다 실패했습니다. 둘째 파이프가 거절해도 버퍼를 전달하는 함수는 첫째 파이프에 넣은 버퍼를 회수하지 않습니다. · [설정 중단 시 남는 링크와 포맷](#d18-dev-state-after-configure-failure)

공통 핸들러의 설명에 따르면 장치 전달에 실패한 Request는 취소됩니다. 이때 이미 장치에 들어간 버퍼의 반환 시점을 알아보려면, 두 스트림 가운데 둘째의 전달을 실패시키는 오류 주입 시험이 필요합니다.

### 버퍼의 순차 전달과 첫 실패의 반환

오류를 반환하는 시점에도 앞서 수락된 버퍼는 장치에 남아 있을 수 있습니다.

```mermaid
flowchart TB
  v1["핸들러 · 다음 버퍼 전달"]
  v2["파이프 · 버퍼 수락"]
  v3["핸들러 · 오류 반환"]
  v4["핸들러 · Request 완료 대기"]
  v1 -->|"성공"| v2
  v1 -->|"실패"| v3
  v2 -->|"남은 버퍼 있음"| v1
  v2 -->|"남은 버퍼 없음"| v4
```

## 기존 시험의 검증 범위와 보드 추가 시험

libcamera에 작성된 시험은 시험마다 확인하는 범위가 다릅니다. 시험 결과를 판단할 때는 그 범위를 함께 확인해야 합니다.

### vimc 대상 설정 시험의 한계

| 시험 | 작성된 검사 내용 | 다루지 않는 것 |
| --- | --- | --- |
| `configuration_default` | `VideoRecording` 하나와 빈 역할 목록입니다 | 여러 스트림과 RAW 혼합입니다 |
| `configuration_set` | 획득 전 거부, 크기 2배 설정, `0x0` 거부입니다 | 플랫폼별 상한입니다 |
| `camera_reconfigure` | 단일 스트림 재구성 10회와 파일 디스크립터 수입니다 | 경로 배정과 파이프 분배입니다 |

파일 디스크립터는 프로그램이 연 파일이나 장치를 가리키는 번호입니다.

이 세 시험의 대상은 `vimc`입니다. 이것은 실제 카메라 없이 시험하는 데 쓰는 가상 미디어 드라이버입니다. 드라이버는 운영체제 안에서 장치를 움직이는 프로그램입니다. 따라서 세 시험이 통과하더라도 `rkisp1`이나 `imx8-isi`의 동작을 보증하지 않습니다.

`camera_reconfigure`는 호출한 `startAndStop()`의 반환값을 확인하지 않습니다. 따라서 이 함수가 실패를 반환해도 시험은 그 반환값만으로 실패를 알아내지 못합니다.

`camera-sensor` 시험도 `vimc` 센서를 확인합니다. 확인하는 것은 code, 크기, 해상도, `getFormat()`의 선택이며, 파이프라인의 스트림 판정은 다루지 않습니다.

### lc-compliance의 역할 조합과 캡처 범위

`lc-compliance`는 카메라가 libcamera에서 기대하는 대로 동작하는지 시험하는 명령행 프로그램입니다. 캡처 시험의 내용은 다음과 같습니다.

1. 단일 역할 네 가지와 두 역할 조합 네 가지를 시험합니다.
2. Request 수 1, 2, 3, 5, 8, 89로 캡처, 반복 시작과 중지, Request가 남은 상태의 중지를 시험합니다.
3. 후보의 항목 수가 역할 수와 같아야 합니다.
4. 버퍼 수는 스트림 가운데 가장 큰 값으로 맞춥니다. 따라서 버퍼 정책이 `cam`과 다릅니다.

`[Viewfinder, Raw]`와 세 역할 조합은 시험 목록에 없습니다.

후보를 받지 못한 역할 조합은 캡처 동작이 검증되지 않습니다. 따라서 그러한 결과를 해당 조합의 지원을 확인한 것으로 보면 안 됩니다.

### Viewfinder·RAW 조합과 동시 카메라 검증

대상 보드 한 대에서 다음 순서로 시험합니다. 카메라가 두 대라면 앱에서 두 카메라로 동시에 촬영하는 시험도 권장합니다. 앱이 각 카메라에서 `requestCompleted` 통지를 받으면 해당 Request의 상태가 `Request::RequestComplete`인지 살펴봅니다. 각 카메라의 버퍼마다 프레임 상태가 `FrameMetadata::FrameSuccess`인지도 확인합니다.

1. `[Viewfinder, Raw]`를 요청하고 후보 유무, 항목 수, 포맷, 크기를 기록합니다.
2. 같은 조합을 직접 구성해 `validate()`와 `configure()`의 결과를 비교합니다.

### 후보 요청에서 직접 구성 비교로 이어지는 절차

앱이 Viewfinder와 RAW를 직접 요청해 후보를 받는 성공 시나리오에서 요청한 값과 실제 결과를 비교합니다. 후보가 없으면 설정을 직접 구성하는 별도의 시험을 진행합니다.

```mermaid
flowchart TB
  v1["시험 앱 · 두 역할의 후보 요청"]
  v2["시험 앱 · 후보 결과 기록"]
  v3["시험 앱 · 같은 조합 직접 구성"]
  v4["시험 앱 · validate 결과 비교"]
  v5["시험 앱 · configure 결과 비교"]
  v1 -->|"후보 유무 무관"| v2
  v2 -->|"후보 기록을 마친 뒤"| v3
  v3 -->|"직접 구성을 마친 뒤"| v4
  v4 -->|"결과가 Valid인 경우"| v5
```

## RkISP1 정리 규칙 변경의 영향과 회귀 시험

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 책임을 나눈 효과 | 후보 생성, `validate()`의 조정, `configure()`의 재검증을 나누어 보면 요청이 어느 단계에서 바뀌거나 거절되었는지 좁힐 수 있습니다. |
| 처음 열 코드 | `rkisp1`의 `validate()`를 먼저 열고, 경로 수를 넘는 항목의 절단, RAW 정리, 경로 배정의 순서를 따라가 주십시오. |
| 변경 예시 | 남길 항목의 우선순위를 바꾸어야 한다면 절단과 RAW 정리의 순서를 점검하고, `rkisp1_selfpath` 유무에 따른 경로 수도 함께 확인해 주십시오. |
| 영향 범위 | 정리 순서를 바꾸면 직접 만들거나 수정한 설정에서 남는 항목과 Main Path·Self Path 배정이 달라질 수 있습니다. 경로 수를 넘는 역할 요청과 RAW 혼합 역할 요청은 `nullptr`로 거절되므로, `cam`의 후보 수락 결과를 이 변경의 확인 수단으로 삼지 마십시오. |
| 회귀 시험 | 현재 동작을 유지한다면 경로가 둘인 장치에서 `[YUV, Raw, YUV]`는 `YUV` 하나, `[Raw, YUV]`는 RAW 하나가 남는지 시험해 주십시오. |

[RkISP1의 Main Path와 Self Path 배정](#d16-dev-rkisp1-paths)

[cam 호출과 파일 저장](#doc-22)

[GStreamer 재협상](#doc-31)

[Android 요청과 결과](#doc-26)

<a id="doc-17"></a>

For Developers

# 센서 모드의 선택과 적용

검토용 문서

앱이 1920×1080 영상을 요청해도 센서는 더 큰 크기로 영상을 내보낼 수 있으므로, 센서가 내보낼 크기와 포맷을 정하는 센서 모드 선택이 필요합니다. RkISP1에서 앱이 요청한 출력 포맷을 `tryFormat()`으로 시험하는 곳은 앱에 전달할 영상을 받는 장치의 접근 지점인 영상 노드입니다. 이 시험이 성공해도 센서가 내보낼 포맷까지 적용된 것은 아닙니다.

시험은 현재 설정을 바꾸지 않습니다. 실제 설정을 적용할 때는 영상 노드와 센서를 구분하고, 각 장치의 `setFormat()`이 돌려준 크기와 포맷을 그 장치에 요청한 값과 대조합니다. 실패하면 먼저 실패한 호출을 확인합니다. 센서 포맷을 설정하기 전에 바꾼 반전 상태나 RkISP1의 링크가 남을 수 있습니다. Raspberry Pi에서는 센서 설정 전에 버퍼를 해제하므로 재할당 경로도 확인합니다. 앱이 먼저 `validate()`의 조정 결과를 확인하십시오. `configure()` 안에서 다시 검사할 때는 `Valid`만 통과하며 `Adjusted`도 `-EINVAL`로 거절됩니다.

센서 모드는 센서가 내보내는 영상의 크기와 포맷 같은 조건입니다. 앱이 받을 스트림 크기와 다를 수 있습니다. 앱은 `SensorConfiguration`으로 센서 조건을 요청할 수 있고, 장치별 처리를 맡은 핸들러가 적용 경로를 정합니다. RkISP1과 Raspberry Pi는 지정된 설정을 `applyConfiguration()`으로 적용하지만 imx8-isi는 검증 중 계산한 센서 포맷을 `setFormat()`에 넘깁니다.

앱이 센서 조건을 지정하지 않으면 핸들러가 센서 포맷을 선택합니다. 따라서 앱에 보이는 출력 크기만으로 센서 모드를 단정할 수 없습니다.

핸들러는 선택을, `CameraSensor`는 센서 제어를 맡으므로 차이가 생긴 지점을 선택과 적용으로 나누어 추적할 수 있습니다.

지정한 값이 반영되는지는 대상 핸들러의 `configure()`에서 확인하십시오. 실제 포맷은 마지막에 커널의 장치 드라이버가 정하므로 반환값과 돌려받은 포맷도 함께 확인해야 합니다.

[공개 API와 장치별 처리의 책임 · 파이프라인 핸들러](#d1-fig-architecture) · [포맷 후보 유무에 따른 설정과 오류 분기](#d17-fig-developer-sensor-apply-configuration)

[센서 연결과 튜닝](#doc-5)

## 스트림 요청에서 센서 설정까지의 담당 흐름

앱은 카메라 출력 하나를 뜻하는 스트림의 설정을 `CameraConfiguration`에 담습니다. 장치별 처리는 파이프라인 핸들러가 맡으며, 여기서는 RkISP1과 Raspberry Pi를 살펴봅니다. 센서 뒤의 ISP는 센서의 원시 데이터를 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.

정상 동작은 다음 순서로 진행합니다.

1. 앱이 `validate`를 호출해 설정을 검증합니다. 결과는 그대로 유효한 `Valid`, 값을 조정한 `Adjusted`, 구성할 수 없는 `Invalid`로 나뉩니다.
2. 앱이 조정된 값을 확인합니다.
3. 앱이 `Camera::configure`를 호출해 설정을 적용합니다.
4. 파이프라인 핸들러가 센서와 나머지 장치를 설정합니다.

앱은 센서의 비트 깊이와 출력 크기를 직접 지정할 수도 있습니다. 비트 깊이는 픽셀 값 하나를 나타내는 비트 수입니다. 이렇게 지정하는 값 묶음의 이름은 `SensorConfiguration`입니다.

libcamera에서 센서를 다루는 객체는 `CameraSensor`입니다. RkISP1과 Raspberry Pi는 `SensorConfiguration`이 있으면 `applyConfiguration()`으로 적용합니다. 없으면 핸들러가 고른 포맷을 `setFormat()`에 넘깁니다. 앞에서 본 imx8-isi는 이 분기를 따르지 않습니다.

```
validate: Application의 요청을 검증하고 필요하면 조정
Camera::configure: 다시 검증하고 Valid일 때만 진행
SensorConfiguration이 있으면: Sensor Object의 applyConfiguration 호출
없으면: 고른 Format으로 Sensor Object의 setFormat 호출
나머지 장치 설정: 순서는 Platform마다 다름
```

## 센서 모드의 결정 주체

센서 모드는 센서가 내보내는 프레임의 조건입니다. 프레임은 영상 한 장입니다.

스트림 크기는 앱이 받으려는 최종 영상의 크기입니다. 센서 모드의 크기와 스트림 크기는 서로 다른 것이므로, 1920×1080 영상을 요청해도 센서는 더 큰 모드로 동작할 수 있습니다.

센서 모드를 정하는 주체는 상황에 따라 다릅니다.

- 앱이 `SensorConfiguration`을 채우면 비트 깊이와 출력 크기를 직접 지정합니다. 앱이 SensorConfiguration을 채운 경우, 이를 처리하는 핸들러는 일치하는 모드가 있는지 확인합니다. imx8-isi는 이 필드를 읽지 않고 스트림을 기준으로 결정합니다.
- 이 묶음을 채우지 않으면 파이프라인 핸들러가 요청한 스트림을 보고 센서 포맷을 고릅니다.
- 어느 경우든 실제 포맷은 마지막에 커널 드라이버가 받아서 정합니다. 커널 드라이버는 운영체제의 중심 부분에서 하드웨어를 움직이는 프로그램입니다.

### 픽셀 영역 선택과 축소의 참조 모델

공식 문서는 앱이 센서를 정밀하게 제어할 수 있도록 공통 참조 모델을 제공한다고 설명합니다. 이 모델은 다음 순서로 화면을 만듭니다.

1. 픽셀 배열은 센서에 놓인 전체 픽셀의 격자입니다.
2. 아날로그 크롭은 그 활성 영역에서 읽어 낼 부분을 고릅니다.
3. 비닝은 같은 색의 인접 픽셀을 합치거나 평균해 크기를 줄입니다. 스키핑은 일부 픽셀을 건너뛰어 크기를 줄입니다.
4. 디지털 크롭은 축소한 데이터의 일부를 다시 잘라 냅니다.
5. 센서가 결과를 출력합니다.

### 픽셀 배열부터 프레임 출력까지의 영역 변화

공식 문서의 개념 모델입니다. 현재 applyConfiguration이 각 단계를 모두 설정한다는 뜻은 아닙니다.

```mermaid
flowchart TB
  v1["센서 · 픽셀 배열 준비"]
  v2["센서 · 아날로그 크롭"]
  v3["센서 · 비닝·스키핑"]
  v4["센서 · 디지털 크롭"]
  v5["센서 · 프레임 출력"]
  v1 -->|"픽셀 영역"| v2
  v2 -->|"잘라낸 영역"| v3
  v3 -->|"축소 결과"| v4
  v4 -->|"최종 영역"| v5
```

설명을 위해 숫자를 가정하겠습니다. 4000×3000 픽셀 배열에서 아날로그 크롭으로 3840×2160을 고릅니다. 여기에 2×2 비닝을 적용하면 1920×1080이 됩니다. 디지털 크롭이 없으면 이 크기로 출력합니다.

### 여백과 픽셀 전송률에 따른 프레임 시간

프레임 시간은 출력 너비에 수평 여백 HBLANK를 더한 줄 길이와 출력 높이에 수직 여백 VBLANK를 더한 프레임 길이를 곱한 뒤, 그 결과를 초당 픽셀 수인 픽셀 전송률로 나누어 구합니다.

예를 들어 HBLANK가 280, VBLANK가 45이고 픽셀 전송률이 초당 148,500,000 픽셀이라면 2200에 1125를 곱해 나눈 결과는 약 16.67ms입니다.

### 개념 모델과 현재 구현의 적용 범위 차이

위 숫자는 특정 센서를 측정한 값이 아닙니다. 공식 문서의 픽셀 전송률 공식은 D-PHY에만 적용됩니다. D-PHY는 카메라와 칩 사이에서 영상 신호를 주고받는 물리 계층의 표준입니다.

개념 모델과 현재 구현은 같지 않습니다. `SensorConfiguration`에는 `analogCrop`, `binning`, `skipping` 필드가 있습니다. 그러나 센서에 설정을 적용하는 `applyConfiguration`은 이 값들을 센서에 설정하지 않습니다.

다음에는 원하는 모드의 비트 깊이와 출력 크기를 적어 두세요. 그 조합이 센서가 알려 주는 포맷 목록에 있는지 확인하세요.

## <a id="d17-developer-sensor-apply-configuration"></a>SensorConfiguration의 센서 적용 동작

`applyConfiguration`은 센서 객체가 `SensorConfiguration`을 장치에 적용하는 함수입니다. 구조체에 값을 담는 것과 센서에 적용하는 것은 다른 일입니다.

### isValid의 필드 검사 범위

설정이 채워졌는지는 `SensorConfiguration::isValid` 함수가 확인합니다. 검사하는 것은 다음뿐입니다.

- `bitDepth`, `binX`, `binY`, 네 개의 odd·even increment가 0이 아닌지 검사합니다.
- `outputSize`가 비어 있지 않은지 검사합니다.

`analogCrop`, 센서의 지원 여부, 값들 사이의 계산이 맞는지는 검사하지 않습니다. 클래스 주석은 모든 필드를 채워야 한다는 방향을 할 일(todo)로 적고 있습니다. 이 내용은 현재 함수의 동작과 구분해야 합니다.

### 비트 깊이와 출력 크기 기반의 포맷 설정

센서를 구현한 클래스는 `CameraSensorRaw`와 `CameraSensorLegacy` 두 가지입니다. 두 클래스의 적용 함수는 같은 순서로 동작합니다.

1. `isValid`를 확인합니다.
2. `bitDepth`가 같은 베이어 미디어 버스 코드만 남깁니다. 미디어 버스 코드는 하드웨어 블록 사이의 데이터 포맷을 나타내는 값이고, 베이어는 센서의 빨강, 초록, 파랑 픽셀 배열을 뜻합니다.
3. 남은 code에서 너비와 높이가 `outputSize`와 정확히 같은 크기를 찾습니다.
4. `setFormat`으로 반전과 subdev 포맷을 설정합니다. 반전은 영상을 좌우나 상하로 뒤집는 동작이고, subdev는 센서 같은 부품을 따로 제어하는 장치입니다.

앞의 세 단계에서 유효한 설정이나 후보를 얻지 못하면 `-EINVAL`을 돌려줍니다. `EINVAL`은 값이나 요청이 올바르지 않다는 오류 이름입니다.

### <a id="d17-fig-developer-sensor-apply-configuration"></a>포맷 후보 유무에 따른 설정과 오류 분기

반전을 지원하지 않으면 반전 설정 없이 포맷을 설정합니다. isValid 실패도 `-EINVAL`입니다.

유효한 설정에서 요청한 비트 깊이에 맞는 code와 정확한 출력 크기의 후보가 없으면 `-EINVAL`을 반환합니다. 반전을 지원하지 않으면 반전 설정 없이 포맷을 설정합니다.

`setFormat`이 성공해도 이 함수는 드라이버가 돌려준 code와 크기를 선택한 값과 비교하지 않으므로 호출자가 확인해야 합니다. `sensorFormat`을 제공했다면 성공 시 실제 적용 포맷이 그곳에 반환됩니다. 반전으로 베이어 순서와 code가 바뀔 수도 있습니다.

```mermaid
flowchart TB
  v1["CameraSensor · 설정값 확인"]
  v2["CameraSensor · code와 크기 선택"]
  v3["CameraSensor · 반전 설정"]
  v4["subdev · 포맷 설정"]
  v5["CameraSensor · -EINVAL 반환"]
  v1 -->|"유효"| v2
  v2 -->|"후보 있음"| v3
  v3 -->|"이어서 설정"| v4
  v2 -->|"후보 없음"| v5
```

적용 함수가 설정에서 사용하는 값은 `bitDepth`와 `outputSize`입니다. 뒤집기 방향은 별도의 `transform` 인자로 받습니다. Transform은 회전이나 뒤집기처럼 영상의 방향에 적용할 변환입니다.

### 검증 단계와 적용 단계의 포맷 선택 차이

센서 설정이 있으면 RkISP1과 Raspberry Pi의 `configure`는 포맷을 담는 변수의 포인터를 `applyConfiguration`에 넘깁니다. 적용에 성공하면 적용 함수가 비트 깊이와 정확한 크기를 기준으로 다시 고른 결과로 그 변수를 덮어씁니다.

검증에서는 `getFormat`이나 `findBestFormat`이라는 선택 함수를 씁니다. 선택 규칙이 다르므로, 검증에서 고른 code와 적용한 code가 같다고 가정하지 않습니다.

### 성공 반환값과 실제 적용 포맷의 불일치

- 크기 탐색의 `break`는 안쪽 반복만 끝냅니다. 같은 크기를 지원하는 code가 여럿이면 목록에서 마지막 code가 남습니다.
- 드라이버가 크기나 code를 바꾸어 돌려주어도 `V4L2Subdevice::setFormat`은 0을 반환할 수 있습니다. 적용 함수는 돌려받은 값을 요청과 다시 비교하지 않습니다.
- 출력 인자 `sensorFormat`은 성공한 경우에만 기록됩니다.

따라서 반환값 0만으로 요청한 모드가 그대로 적용되었다고 판단하면 안 됩니다. 다음에는 적용 뒤의 `sensorFormat`에서 code와 크기를 읽어 요청과 비교하세요.

code를 비교할 때에는 반전의 영향을 고려해야 합니다. 센서에 따라 반전을 적용하면 베이어 순서가 바뀌고, code도 달라질 수 있습니다. `CameraSensorRaw`의 소스 주석은 방향 변환으로 베이어 순서가 바뀐 경우에 실제 적용 포맷을 돌려주는 것이 의미가 있다고 적고 있습니다. 그러므로 code가 다르다는 사실만으로는 오류인지 판단할 수 없습니다.

## RkISP1의 출력 경로 포맷과 센서 포맷 결정

RkISP1의 Main Path와 Self Path는 지원하는 출력 포맷과 크기가 다를 수 있습니다. 각 경로의 출력 조건과 두 경로에 영상을 공급할 센서의 포맷을 나누어 살펴봅니다. · [두 출력 경로의 배정 순서](#d16-dev-rkisp1-paths)

### 스트림 조합 검증과 경로 배정

RkISP1의 스트림 설정 전체는 `RkISP1CameraConfiguration::validate` 함수가 검증합니다. 다음 순서로 동작합니다.

1. 센서 설정이 있으면 `isValid` 검사와 비트 깊이 검사를 합니다. `isValid`를 통과하지 못하거나 비트 깊이가 8, 10, 12가 아니면 `Invalid`입니다.
2. 스트림 수를 경로 수에 맞춥니다.
3. RAW와 처리 영상이 섞여 있으면 첫 스트림의 종류에 맞춰 정리합니다. RAW는 ISP가 처리 영상 포맷으로 바꾸기 전의 센서 베이어 데이터입니다. 두 종류는 동시에 촬영할 수 없습니다.
4. 스트림마다 경로를 배정합니다.

### RkISP1Path의 RAW 후보 선택과 크기 검사

출력 경로 하나를 다루는 객체는 `RkISP1Path`입니다. 이 객체의 `validate` 함수는 경로가 지원하는 포맷 목록을 앞에서부터 하나씩 확인합니다. 그러면서 요청 포맷을 찾는 일과 RAW 후보를 모으는 일을 함께 합니다. RAW 후보는 요청한 RAW 포맷을 쓸 수 없을 때 대신 고를 수 있는 포맷입니다.

센서가 지원하는 RAW 포맷만 후보로 삼습니다. 센서 설정이 있으면 그중에서 비트 수가 설정의 비트 깊이와 같은 포맷만 남깁니다. 센서 설정이 없으면 비트 수로 후보를 거르지 않습니다.

요청 포맷이 위 조건을 통과하고 목록의 항목과 일치하면 확인을 멈춥니다. 따라서 목록에서 그 뒤에 있는 RAW 포맷은 후보에 들어가지 않습니다.

요청한 RAW 포맷이 위 조건에 맞지 않으면 탐색은 그 포맷에서 멈추지 않고 뒤의 포맷을 계속 확인합니다. 이렇게 제외된 요청 포맷은 지원하지 않는 포맷으로 처리합니다.

아래 표의 `NV12`는 처리 영상 포맷의 하나입니다. 영상 노드는 운영체제가 제공하는 영상 장치 접근 지점이고, `tryFormat`은 이 장치에 포맷을 시험하는 호출입니다.

| 상황 | 처리 결과 |
| --- | --- |
| 센서 설정이 있고, 비트 수가 맞는 RAW 후보가 없습니다 | `Invalid`입니다 |
| 요청 포맷을 지원하지 않고, RAW 요청이며 RAW 후보가 있습니다 | 후보 중 비트 수가 가장 큰 RAW로 바꿉니다 |
| 요청 포맷을 지원하지 않고, 그 밖의 경우입니다 | `NV12`로 바꿉니다 |
| 센서 설정이 있는 RAW 경로에서 센서 조회 크기가 `outputSize`와 다릅니다 | `Invalid`입니다 |
| 센서 설정이 있는 처리 영상 경로에서 크기가 경로 해상도를 넘거나 조회 결과와 다릅니다 | `Invalid`입니다 |
| 센서 설정이 없고 크기가 맞지 않습니다 | 크기를 조정합니다 |

`NV12`를 대신 쓰는 이유는 모든 버전의 ISP가 두 경로에서 이 포맷을 지원하기 때문입니다.

지원하지 않는 RAW 요청을 대신할 포맷은 RAW 후보에서 고릅니다. 센서 설정이 있으면 이 후보는 설정의 비트 깊이에 맞는 포맷뿐입니다. 그래서 10-bit 센서 설정을 주고 12-bit RAW 스트림을 요청하면 바로 실패하지 않을 수 있습니다. 경로가 10-bit RAW 포맷으로 바꾸고 `Adjusted`를 돌려줄 수 있습니다.

### RAW 후보와 크기 검사에서 포맷 시험까지의 분기

센서 설정이 있는 경우만 나타냈습니다. tryFormat 호출이 실패해도 `Invalid`입니다.

```mermaid
flowchart TB
  v1["RkISP1Path · RAW 후보 선택"]
  v2["RkISP1Path · RAW 후보가 없어 Invalid 반환"]
  v3["RkISP1Path · 센서 크기 대조"]
  v4["RkISP1Path · 크기 조건 불일치로 Invalid 반환"]
  v5["영상 노드 · tryFormat"]
  v1 -->|"없음"| v2
  v1 -->|"있음"| v3
  v3 -->|"불일치"| v4
  v3 -->|"통과"| v5
```

센서 조회에는 센서 객체의 `getFormat`을 씁니다. 센서 구현이 `CameraSensorRaw`이면 정확히 같은 크기만 찾지 않습니다. 요청 이상의 크기 중 가로세로 비율이 가깝고 면적 차이가 작은 것을 고릅니다. 센서 설정이 있으면 경로가 조회 결과와 `outputSize`를 다시 비교합니다.

### 경로 크기를 반영한 구성 공통의 센서 포맷

경로 배정이 끝나면 구성 전체에서 센서 포맷을 한 번 고릅니다. 첫 스트림이 RAW면 그 포맷의 code를 쓰고, 아니면 RAW code 전체를 후보로 삼습니다.

크기 인자는 `accumulatedSensorSize`라는 변수입니다. 스트림 검증에 성공할 때마다 기존 값과 해당 경로의 크기를 `std::max`로 비교해 갱신합니다.

Dewarper는 ISP가 출력한 영상을 대상으로 렌즈 왜곡 보정 등을 수행하는 장치입니다. Dewarper를 쓰는 경우에도 이 변수에는 최종 출력 크기로 되돌리기 전의 경로 크기를 사용합니다.

크기 상한은 Main Path의 최대 해상도입니다. 조회한 크기가 비어 있으면 크기만 센서 해상도로 채우며, code까지 채우지는 않습니다.

센서 설정이 있으면 `configure`는 여기서 고른 포맷을 적용 code로 쓰지 않습니다. `applyConfiguration`이 다시 고른 값으로 덮어쓰므로 두 code가 같다고 가정하지 않습니다.

### 크기·포맷 목록과 RAW 후보의 경계 조건

`RkISP1Path::filterSensorResolution`은 경로의 ISP 한도를 넘는 센서 크기를 걸러 내고 남은 목록의 마지막 항목을 돌려주는 함수입니다.

모든 센서 크기가 한도를 넘는 경우를 막는 코드는 보이지 않습니다. 이때는 빈 목록에 `back()`을 호출하게 될 수 있습니다.

드라이버가 열거한 포맷 목록이 비어 있으면 이 경로에서는 기본 포맷 목록을 대신 사용합니다. 해상도 한도는 경로에 미리 지정한 값을 유지합니다.

센서 설정이 있는 상태에서 처리 영상 포맷을 요청할 때도 포맷 목록 확인은 요청 포맷에서 끝납니다. 요청한 처리 영상 포맷이 비트 수가 맞는 RAW보다 목록에서 먼저 나오면, 그 RAW는 확인되지 않아 RAW 후보가 빈 채로 남습니다. 이때는 처리 영상을 요청했더라도 위 표의 첫 번째 상황에 해당하여 `Invalid`가 될 수 있습니다.

다음에는 `accumulatedSensorSize`가 갱신되는 위치에서 어떤 스트림의 크기가 반영되는지 확인하세요.

## Raspberry Pi의 점수 기반 센서 포맷 검증

Raspberry Pi의 스트림 설정은 `RPiCameraConfiguration::validate` 함수가 검증합니다. 먼저 기준이 되는 비트 깊이와 크기를 다음 우선순위로 정합니다.

1. 센서 설정이 있으면 그 값을 씁니다.
2. 없으면 가장 큰 RAW 스트림의 비트 깊이와 크기를 씁니다.
3. RAW 스트림도 없으면 기본 비트 깊이와 가장 큰 출력 스트림의 크기를 씁니다.

다음으로 `findBestFormat` 함수가 센서 포맷 후보마다 점수를 매깁니다. 이 함수는 `CameraData` 객체에 속합니다. 점수가 낮을수록 좋습니다.

점수에는 너비, 높이, 가로세로 비율의 차이를 반영합니다. 비트 수 차이에도 벌점을 더합니다. 요청보다 작은 후보는 큰 후보보다 불리합니다.

예를 들어 너비 1920을 요청했다고 가정합니다. 후보 너비 2028의 너비 점수는 27이고, 1640의 너비 점수는 560입니다.

그다음 RAW 스트림의 베이어 순서를 방향 변환에 맞게 고칩니다. 이어서 플랫폼별 검증 함수인 `platformValidate`를 실행합니다.

마지막으로 영상 노드에서 `tryFormat`을 호출합니다. 돌려받은 결과는 스트림 설정에 반영합니다.

### 기준 결정부터 영상 노드 시험까지의 흐름

성공 경로의 주요 순서입니다. RAW 베이어 순서 조정은 platformValidate 앞에서 이루어집니다.

```mermaid
flowchart TB
  v1["설정 검증 · 기준 결정: 센서 설정, 가장 큰 RAW, 가장 큰 출력 순"]
  v2["CameraData · findBestFormat"]
  v3["설정 검증 · 설정 일치 확인"]
  v4["플랫폼 · platformValidate"]
  v5["video device · tryFormat과 반영"]
  v1 -->|"요청 조건"| v2
  v2 -->|"선택 포맷"| v3
  v3 -->|"검증 계속"| v4
  v4 -->|"스트림 시험"| v5
```

### SensorConfiguration 유무별 일치 조건과 적용 포맷

센서 설정이 있으면 고른 포맷의 비트 깊이와 크기가 설정과 정확히 같아야 합니다. 다르면 `Invalid`입니다. 설정이 없으면 이 비교를 하지 않습니다. 그래서 정확히 같은 크기가 센서에 없어도 검증이 통과할 수 있습니다.

설정이 없으면 `configure`가 점수로 고른 포맷을 센서의 `setFormat`에 넘깁니다.

설정이 있으면 점수로 고른 code는 적용 code를 정하지 않습니다. `configure`에서 `applyConfiguration`이 다시 고른 값으로 덮어쓰기 때문입니다. 두 선택 규칙이 다르므로 code가 같다고 가정하지 않습니다.

### 동점 후보 선택과 프레임 속도 미반영

점수가 같으면 나중에 평가한 후보가 남습니다. 이 함수의 점수에는 프레임 속도 항목이 없습니다. 프레임 속도는 1초에 만드는 프레임의 수입니다.

RAW 스트림과 출력 스트림은 별도 목록에 담습니다. 두 종류를 섞는 동작을 바꿀 때에는 `platformValidate`까지 읽으시기 바랍니다.

다음으로 검증 로그의 `Format`과 `Score`를 보고 어떤 후보가 왜 선택되었는지 확인하세요.

## tryFormat 시험과 setFormat 적용의 차이

`tryFormat()`은 포맷을 시험하고 `setFormat()`은 장치에 적용합니다. 검증 결과가 `Valid`여도 `configure()`가 실패할 수 있으므로 적용 후 반환된 포맷을 확인합니다.

| 대상 | 시험 | 적용 |
| --- | --- | --- |
| 센서 subdev | `TryFormat`으로 포맷만 시험합니다 | 반전 설정 항목을 먼저 바꾼 뒤 포맷을 설정합니다 |
| RkISP1 영상 노드 | 호출이 실패하면 `Invalid`이고, 성공하면 `stride`와 `frameSize`를 옮깁니다 | 결과의 크기나 FourCC가 다르면 `-EINVAL`입니다 |
| Raspberry Pi 영상 노드 | 돌려받은 포맷을 스트림 설정에 반영합니다 | 플랫폼별 설정 단계에서 진행합니다 |

`stride`는 영상 한 줄의 시작부터 다음 줄의 시작까지의 바이트 수입니다. FourCC는 픽셀 포맷을 식별하는 네 문자 코드입니다.

### Camera::configure의 Valid 진행 조건

`Camera::configure`는 각 스트림 연결을 지운 뒤 `validate`를 호출합니다. 결과가 `Valid`가 아니면 `Adjusted`도 `-EINVAL`로 거절합니다. 그러므로 앱은 먼저 `validate`를 직접 호출해 조정된 값을 확인해야 합니다.

### 검증에서 드러나지 않는 적용 오류

RkISP1 검증은 `tryFormat`이 제안한 크기와 FourCC를 비교하지 않습니다. `Adjusted` 여부도 시험 전에 정한 설정과 원래 요청을 비교해 판단합니다.

따라서 드라이버가 다른 값을 제안해도 검증에서는 드러나지 않을 수 있습니다. 다만 시험에서 값이 달랐다고 해서 적용이 반드시 실패한다고 단정할 수는 없습니다.

RkISP1과 Raspberry Pi의 검증 코드에는 센서의 `tryFormat`이나 `applyConfiguration` 호출이 보이지 않습니다. 반전 설정이나 subdev 포맷 설정의 오류는 적용 단계에서 처음 나타날 수 있습니다.

반전을 먼저 설정하므로, 뒤의 포맷 설정이 실패하면 반전 값만 바뀐 채 남을 수 있습니다.

다음에는 로그를 먼저 보고, `validate` 결과에서 난 오류와 `configure` 안의 장치 설정에서 난 오류를 구분하세요.

## RkISP1의 미디어 링크·센서·경로 설정과 실패 상태

검증한 구성을 RkISP1 장치에 적용하는 함수는 `PipelineHandlerRkISP1::configure`입니다. 센서보다 미디어 링크를 먼저 설정합니다. 미디어 링크는 장치의 데이터 연결 지점을 서로 잇는 연결입니다.

적용 순서는 다음과 같습니다.

1. `initLinks`로 미디어 링크를 설정합니다.
2. 센서 설정이 있으면 `applyConfiguration`, 없으면 `setFormat`을 호출합니다.
3. Internal 파이프와 ISP를 설정합니다. Internal 파이프는 센서부터 ISP까지 영상 데이터가 지나가는 장치와 미디어 링크의 묶음입니다.
4. 스트림마다 경로를 설정합니다. Dewarper를 쓰는 Main Path는 Dewarper를 먼저 설정합니다.

### 미디어 링크 설정 이후의 센서 성패별 흐름

센서 실패 시점에는 미디어 링크 설정 단계를 이미 지난 상태입니다.

```mermaid
flowchart TB
  v1["파이프라인 · initLinks"]
  v2["CameraSensor · 센서 적용"]
  v3["파이프라인 · 중단, 미디어 링크 복원 안 보임"]
  v4["파이프라인 · 파이프·ISP 설정"]
  v5["RkISP1Path · 경로 설정"]
  v1 -->|"미디어 링크 뒤 센서"| v2
  v2 -->|"실패"| v3
  v2 -->|"통과"| v4
  v4 -->|"포맷 전달"| v5
```

### 실패 단계별 미디어 링크·크기 조절기 잔여 설정

센서 단계가 실패해도 앞서 변경한 미디어 링크를 되돌리는 코드는 해당 함수에서 보이지 않습니다. 따라서 장치가 호출 전 그대로라고 가정할 수 없습니다.

경로 단계에서 실패하면 센서와 ISP 설정은 이미 끝난 상태입니다.

한 경로 안에서는 크기 조절기를 설정한 뒤 영상 노드를 설정합니다. 크기 조절기는 ISP가 보낸 영상을 자르거나 크기를 바꾸는 장치입니다. 이 순서 때문에 마지막 포맷 비교에서 실패하면 크기 조절기 설정이 남을 수 있습니다.

다음에는 마지막 성공 로그를 찾아 센서, ISP, 경로 중 어느 단계에서 멈추었는지 확인하세요. 장치와 미디어 링크의 연결 관계를 나타내는 미디어 그래프에서 미디어 링크 상태도 함께 확인하세요.

## Raspberry Pi의 버퍼·센서·브리지 설정과 실패 상태

Raspberry Pi의 구성을 장치에 적용하는 함수는 `PipelineHandlerBase::configure`입니다. 이 함수는 센서를 설정하기 전에 버퍼를 해제합니다. 버퍼는 영상 한 장의 데이터를 담는 메모리입니다.

같은 시점에 `External` 스트림 플래그도 지웁니다. 이후 순서는 다음과 같습니다.

1. 센서 설정이 있으면 `applyConfiguration`을 호출합니다. 없으면 검증에서 `findBestFormat`으로 고른 포맷을 `setFormat`에 넘깁니다. 어느 쪽이든 반환값이 0이 아니면 바로 반환합니다.
2. 플랫폼별 설정 함수인 `platformConfigure`를 실행합니다.
3. `configureIPA`를 실행합니다. IPA는 카메라 통계로 노출이나 색 같은 화질 설정값을 계산하는 모듈입니다.
4. 속성과 제어 정보를 갱신합니다. 제어는 드라이버의 설정값을 읽거나 바꾸는 항목입니다.
5. 브리지 장치의 미디어 링크와 패드 포맷을 설정합니다. 브리지는 센서와 영상 수신부 사이에서 영상 데이터를 이어 주는 중간 장치입니다. 패드는 장치에서 데이터가 들어오거나 나가는 연결 지점입니다.

### 버퍼 정리부터 브리지 설정까지의 흐름

버퍼 정리가 센서 적용보다 먼저이고 브리지 설정이 마지막입니다. 센서 설정이 있으면 applyConfiguration을, 없으면 `setFormat`을 호출합니다.

```mermaid
flowchart TB
  v1["파이프라인 · 버퍼·플래그 정리"]
  v2["CameraSensor · 설정 적용 또는 setFormat"]
  v3["파이프라인 · 중단, 버퍼 복원 안 보임"]
  v4["플랫폼 · platformConfigure"]
  v5["IPA · configureIPA"]
  v6["브리지 · 미디어 링크·패드 설정"]
  v1 -->|"정리 뒤 적용"| v2
  v2 -->|"실패"| v3
  v2 -->|"성공"| v4
  v4 -->|"IPA 설정"| v5
  v5 -->|"마지막 설정"| v6
```

### 실패 단계에 따른 버퍼와 브리지 상태

어느 단계에서 실패해도 해제한 버퍼와 지운 플래그를 복원하는 코드는 보이지 않습니다. 그러므로 실패한 뒤에 이전 버퍼를 계속 쓸 수 있다고 가정하면 안 됩니다.

브리지 설정은 마지막 단계입니다. 센서나 IPA 단계에서 실패하면 브리지 설정은 아직 실행되지 않은 상태입니다.

반대로 브리지의 패드 포맷 설정에서 실패하면 센서, 플랫폼, IPA 설정과 일부 미디어 링크 변경이 남을 수 있습니다. 미디어 링크를 켜고 끄는 `setEnabled`의 반환값은 이 부분에서 검사하지 않습니다.

RkISP1은 센서 반환값이 음수일 때 중단하고, Raspberry Pi는 0이 아니면 중단합니다. 이 조건을 바꿀 때에는 하위 함수의 반환 규칙을 확인하세요.

다음에는 실패 뒤의 코드가 이전 버퍼를 다시 사용하지 않는지 확인하세요. 구성과 버퍼 할당을 다시 수행하는 흐름도 점검하세요.

## 새 센서의 통합 요구사항과 시험 범위

새 센서를 통합할 때는 드라이버 요구사항과 시험이 확인하는 범위를 따로 봐야 합니다. 센서가 지원 목록에 있어도 플랫폼별 검증 상태까지 알 수 있는 것은 아닙니다.

### Selection API 지원과 필수 제어 조건

공식 문서는 일관된 센서 인터페이스를 제공하려는 목적으로 드라이버 요구사항을 설명합니다. 사각형 범위를 조회하거나 지정하는 Selection API는 선택 사항이며, 앞으로 필수가 될 예정이라고 밝힙니다.

구현의 조건은 더 엄격할 수 있습니다.

- `CameraSensorRaw`는 `ANALOGUE_GAIN`, `CAMERA_ORIENTATION`, `EXPOSURE`, `HBLANK`, `PIXEL_RATE`, `VBLANK` 제어 중 하나라도 없으면 `-EINVAL`로 실패합니다. 픽셀 배열의 크롭 정보를 읽지 못해도 실패합니다.
- `CameraSensorLegacy`는 rotation 제어가 없으면 DEBUG 로그를 남깁니다. Bayer 센서에서 ANALOGUE_GAIN, EXPOSURE, HBLANK, PIXEL_RATE, VBLANK 중 하나라도 없으면 -EINVAL로 실패하지만, orientation 누락만으로 실패한다고 단정할 수는 없습니다. orientation 제어가 없으면 경고를 남기고 오류 값을 `-EINVAL`로 둡니다.

### 드라이버·속성·튜닝 파일·영상 조건 점검

새 센서는 다음 항목을 각각 **확인함**, **미확인**, **해당 없음**으로 기록하시기 바랍니다.

| 점검 항목 | 확인할 내용 |
| --- | --- |
| 커널 드라이버 | 필수 제어와 selection을 제공하는지 확인합니다 |
| `CameraSensorHelper`와 센서 속성 | 게인 변환과 속성이 등록되었는지 확인합니다 |
| 튜닝 파일 | 사용할 플랫폼의 파일이 있는지 확인합니다 |
| 영상 조건 | 필요한 해상도와 프레임 속도가 가능한지 확인합니다 |

`CameraSensorHelper`는 센서의 게인 설정 코드와 실제 배율을 변환하며, 튜닝 파일은 영상 처리를 조정하는 값을 담습니다.

### camera-sensor와 bayer-format의 확인 범위

- `camera-sensor` 시험은 가상 미디어 드라이버인 `vimc`의 센서를 사용합니다. 모델명, code, 크기, 해상도, `getFormat`의 선택을 비교하고, 렌즈 장치가 있으면 초점 설정도 확인합니다.
- `bayer-format` 시험은 베이어 포맷의 처리를 확인하며 센서 적용을 확인하지는 않습니다.

### 크기·제어·적용 실패의 추가 시험 사례

다음에는 아래 상황을 각각 별도 시험 사례로 만들고 반환값과 남은 상태를 확인하세요.

- 지원하지 않는 출력 크기를 요청합니다.
- 필수 제어가 없습니다.
- 시험에 성공한 뒤 적용에 실패합니다.
- RkISP1에서 모든 센서 크기가 경로 한도를 넘어 크기 목록이 빕니다.

## 적용 결과 비교 추가의 영향과 회귀 시험

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 책임을 나눈 효과 | 파이프라인 핸들러의 포맷 선택과 센서 구현의 포맷 적용을 나누어 살피면, 선택 규칙의 문제와 장치에 설정할 때의 문제를 따로 좁힐 수 있습니다. |
| 처음 열 코드 | `CameraSensorRaw::applyConfiguration`을 먼저 열고, 같은 순서로 동작하는 `CameraSensorLegacy::applyConfiguration`을 이어서 확인하세요. |
| 변경 예시 | 돌려받은 code나 크기가 요청과 다를 때 실패로 처리해야 한다면, 두 적용 함수에서 `setFormat` 뒤의 결과를 비교하세요. 반전에 따른 베이어 순서 변화를 허용할지도 함께 정하세요. |
| 영향 범위 | 새 오류를 반환하는 시점에는 반전과 센서 포맷이 이미 바뀌었을 수 있고, RkISP1의 미디어 링크 변경이나 Raspberry Pi의 버퍼 해제도 앞서 실행된 상태입니다. |
| 회귀 시험 | 드라이버가 다른 크기를 돌려주는 시험 사례를 만들어 새 오류가 반환되는지와 남은 장치 상태를 확인하세요. 요청과 같은 크기를 돌려주는 사례는 계속 성공하는지도 시험하세요. |

[SensorConfiguration의 센서 적용 동작](#d17-developer-sensor-apply-configuration)

[제어 적용 지연](#doc-28)

[자동 노출 값 결정](#doc-30)

<a id="doc-18"></a>

For Developers

# 미디어 링크와 포맷 전파

검토용 문서

카메라 구성에 실패한 뒤 다시 시도할 때는 장치 연결 중 일부가 이미 켜져 있을 수 있습니다. 함수가 오류를 반환했더라도 그 전에 적용한 미디어 링크와 포맷이 자동으로 되돌아갔다고 가정하면 안 됩니다.

미디어 링크는 한 장치의 출력과 다음 장치의 입력을 잇습니다. imx8-isi에서 `MediaPipeline::init()`이 찾아 기록하는 구간은 센서부터 신호 경로를 나누는 크로스바까지입니다. 이때는 링크를 켜지 않습니다.

카메라를 획득할 때는 이 핸들러의 사용 수(`useCount()`)가 0일 때만 크로스바 라우팅을 적용합니다. 다른 카메라가 이미 사용 중이면 건너뜁니다. 구성 단계에서 `initLinks()`가 링크를 활성화합니다. 이어서 `CameraSensor`가 센서 포맷을 설정하고 `MediaPipeline::configure()`가 이를 뒤쪽 장치로 전달합니다.

두 번째 미디어 링크를 활성화하지 못하면 첫 번째 미디어 링크는 켜진 채 남을 수 있습니다. 포맷을 전파하는 중에 크기가 조정된 것을 발견하면 이미 적용한 포맷이 남을 수 있습니다. 경로를 기록하는 단계와 장치에 적용하는 단계가 분리되어 있으므로 어느 호출에서 실패했는지에 따라 다시 조회할 상태를 정하면 됩니다.

[공개 API와 장치별 처리의 책임 · 파이프라인 핸들러](#d1-fig-architecture) · [포맷 비교에 따른 계속 진행과 -EINVAL 반환](#d18-fig-dev-format-propagation-and-color-space)

[새 보드·핸들러·IPA](#doc-4)

## <a id="d18-parts-and-connections"></a>센서에서 ISI까지의 연결 요소와 처리 순서

센서는 빛을 받아 영상 데이터를 내보내는 부품입니다. 이 장의 구성 예시에서는 센서, 포매터, `crossbar`가 차례로 이어집니다.

포매터는 경로 중간에서 픽셀 데이터의 포맷을 맞추는 장치이며, 제품 구성에 따라 없을 수도 있습니다. `crossbar`는 여러 센서 입력을 ISI의 처리 경로에 연결하는 전환 장치입니다. ISI는 i.MX8 계열에서 영상 입력을 받아 크기와 포맷을 처리하는 부분입니다.

패드는 장치에서 데이터가 드나드는 연결 지점으로, 데이터가 들어오는 쪽을 싱크 패드, 나가는 쪽을 소스 패드라고 부릅니다. 미디어 링크는 한 장치의 소스 패드와 다음 장치의 싱크 패드를 잇는 연결이며, 켜짐과 꺼짐 상태가 있습니다.

예시의 포매터에는 소스 패드가 두 개 있습니다. 장치 안에서 싱크 패드와 소스 패드를 잇는 설정은 라우트라고 합니다. 지금 사용하도록 설정된 라우트가 활성 라우트입니다.

포맷은 장치끼리 주고받는 영상의 크기와 데이터 표현 방식입니다. 이어진 두 패드의 포맷이 맞아야 영상을 흘려보낼 수 있습니다. 카메라가 영상을 내보내는 출력 하나는 스트림이라고 합니다.

이 과정은 파이프라인 핸들러(이하 핸들러)가 실행합니다. 핸들러는 장치 종류마다 다른 처리를 맡는 담당자이며, 이 장에는 `imx8-isi`, `rkisp1`, `simple`이 나옵니다.

`imx8-isi`에서는 다음 순서로 동작합니다.

1. 자신이 맡을 장치를 찾는 단계에서 센서마다 경로를 찾아 기록합니다.
2. 카메라의 사용권을 얻는 획득 단계에서 `crossbar`의 라우트를 적용합니다.
3. 카메라를 설정하는 구성 단계에서 미디어 링크를 켭니다.
4. 이어서 센서부터 포맷을 설정하여 뒤쪽 장치로 전달합니다. 이를 포맷 전파라고 합니다.

### 영상이 지나는 장치

```mermaid
flowchart TB
  v1["센서 · 영상 데이터 출력 · 센서가 빛을 받아 영상 데이터를 내보냅니다."]
  v2["중간 · 포매터의 포맷 조정 · 포매터가 있는 구성에서는 중간에서 픽셀 데이터의 포맷을 맞춥니다."]
  v1 --> v2
  v3["전환 · 크로스바의 경로 연결 · 크로스바가 센서 입력을 ISI의 처리 경로에 연결합니다."]
  v2 --> v3
  v4["처리 · ISI의 크기와 포맷 처리 · ISI가 영상 입력을 받아 크기와 포맷을 처리합니다."]
  v3 --> v4
```

## <a id="d18-dev-route-candidates-and-call-order"></a>센서 경로 탐색과 활성 라우트

경로 탐색은 센서에서 목표 장치까지 이어지는 연결을 찾는 일입니다. 이렇게 찾은 데이터 경로는 `MediaPipeline` 객체에 저장됩니다.

### 경로 기록부터 포맷 전파까지의 호출

imx8-isi의 match는 센서마다 `MediaPipeline::init`을 호출해 크로스바까지의 경로를 기록합니다. 획득 단계의 acquireDevice는 사용 횟수가 0일 때 라우트를 적용하며, 이미 사용 중이면 다시 적용하지 않습니다.

이후 `PipelineHandlerISI::configure`는 initLinks로 미디어 링크를 켜고 `CameraSensor`를 통해 센서 포맷을 설정한 다음 뒤쪽 장치로 전파합니다.

```
match: Sensor마다 경로를 찾아 기록
acquireDevice: Crossbar Route 적용
configure: Media Link 켜기
configure: Sensor Format 설정
configure: Format 전파
```

### imx8-isi의 탐색, 획득, 구성 순서

구성 예시에서 첫 획득을 거치는 호출 순서입니다.

```mermaid
flowchart TB
  v1["PipelineHandlerISI · match에서 경로 탐색과 기록"]
  v2["PipelineHandlerISI · acquireDevice에서 크로스바 라우트 적용"]
  v3["MediaPipeline · initLinks로 미디어 링크 활성화"]
  v4["CameraSensor · 센서 포맷 설정"]
  v5["MediaPipeline · 첫 미디어 링크부터 포맷 전파"]
  v1 -->|"카메라 획득 요청"| v2
  v2 -->|"획득 성공"| v3
  v3 -->|"성공"| v4
  v4 -->|"성공"| v5
```

### 활성 라우트를 반영한 너비 우선 탐색

탐색은 가까운 장치부터 차례로 살피는 너비 우선 방식입니다. 따라서 장치 수가 가장 적은 경로를 찾습니다.

시작점인 센서에는 탐색이 들어온 싱크 패드가 없으므로 모든 소스 패드를 살핍니다. 그다음 장치부터는 `routedSourcePads` 함수가 탐색이 들어온 싱크 패드의 활성 라우트를 확인합니다.

탐색은 미디어 링크의 켜짐을 나타내는 표시인 `ENABLED` 플래그를 보지 않으며 미디어 링크 상태를 바꾸지도 않습니다. 그러므로 꺼진 미디어 링크도 후보에 남습니다. 후보에 들었다는 것이 켜진 미디어 링크라는 뜻은 아닙니다. 이 설명은 `imx8-isi`가 쓰는 `MediaPipeline::init`에 해당합니다.

라우트의 양 끝은 패드 번호와 스트림 번호를 함께 써서 지정합니다. 이 스트림 번호는 장치 내부의 라우트에 붙는 번호로, 카메라의 영상 출력을 뜻하는 스트림과 구분해야 합니다.

포매터의 두 소스 패드에 연결된 미디어 링크를 A와 B라고 하겠습니다. A 쪽 경로만 활성화되어 있으면 A 미디어 링크만 후보가 됩니다. 다음 경우에는 A와 B가 모두 후보가 됩니다.

- 두 쪽 라우트가 모두 비활성인 경우입니다.
- 장치 열기나 라우트 조회에 실패한 경우입니다.
- 장치가 라우트의 스트림 기능을 지원하지 않는 경우입니다.
- 라우트의 소스 패드 번호가 잘못된 경우입니다. 이때는 그때까지 모은 결과를 버립니다.

라우트를 비교할 때는 싱크 패드 번호와 활성 표시인 `ACTIVE` 플래그만 봅니다. 라우트에 붙는 스트림 번호는 보지 않습니다.

라우트를 기준으로 좁힌 후보의 순서는 라우팅 표의 순서를 따릅니다. 장치 수가 같은 경로가 둘이면, 각 장치 앞에 어떤 장치가 있었는지를 먼저 기록한 쪽이 남습니다.

### 포매터 미디어 링크의 후보 판정

```mermaid
flowchart TB
  v1["탐색 · 센서부터 가까운 장치 확인 · 센서는 모든 소스 패드를 살피고 다음 장치부터 들어온 싱크 패드의 라우트를 확인합니다."]
  v2["A만 · A 미디어 링크만 후보 · 포매터의 A 쪽 라우트만 활성이면 A 미디어 링크만 후보가 됩니다."]
  v1 --> v2
  v3["둘 다 · A와 B 모두 후보 · 양쪽이 비활성이거나 장치 열기 또는 라우트 조회에 실패해도 두 미디어 링크가 후보가 됩니다."]
  v1 --> v3
  v4["둘 다 · 지원과 번호 예외 · 스트림 기능을 지원하지 않거나 소스 패드 번호가 잘못된 경우에도 두 미디어 링크가 후보가 됩니다."]
  v1 --> v4
  v5["선택 · 가장 짧은 경로 · 미디어 링크의 켜짐은 확인하지 않으며 장치 수가 같으면 앞 장치를 먼저 기록한 경로가 남습니다."]
  v2 --> v5
  v3 --> v5
  v4 --> v5
```

### 크로스바 라우트의 수집과 적용 시점

탐색은 `crossbar`에 도달하면 끝납니다. 따라서 `crossbar` 자체의 라우트는 후보 선택에 쓰이지 않습니다.

`match`는 탐색에 성공한 뒤에 `crossbar`용 활성 라우트 항목을 핸들러의 `routing_` 목록에 추가합니다. 이 단계에서는 모으기만 합니다.

장치에 적용하는 호출은 `crossbar_->setRouting`입니다. `acquireDevice`는 이 핸들러에서 획득 중인 카메라가 없을 때 이 호출을 실행합니다. 즉, 사용 중인 수를 알려 주는 `useCount()`가 0일 때입니다. 코드의 주석은 사용 가능한 모든 센서의 라우팅을 한 번에 켠다고 적고 있습니다.

### 라우트 오류 처리와 구현상 한계

- 라우트가 있지만 잘못된 쪽을 가리키면 그쪽만 탐색합니다. 목표에 닿지 못해도 버린 후보를 다시 살피지 않습니다.
- 경로를 찾지 못하면 `MediaPipeline::init`은 `-ENOLINK` 오류를 반환합니다. `match`는 그 센서를 건너뜁니다. 그 카메라는 등록되지 않으므로 획득과 구성도 이어지지 않습니다.
- 라우트 적용에 실패하면 `acquireDevice`가 `false`를 반환합니다. 획득이 실패하므로 `configure`로 진행하지 못합니다.
- 이미 획득 중인 카메라가 있으면 라우트를 다시 적용하지 않고 `true`를 반환합니다.
- 같은 장치가 서로 다른 싱크 패드를 통해 탐색 큐에 두 번 들어가면, 실제 라우트로 이어지지 않는 조합이 기록될 가능성이 있습니다.
- `simple`의 `routedSourcePads`는 공통 구현과 다르게 동작합니다. 잘못된 소스 패드를 만나면 경고만 남기고 빈 포인터를 목록에 추가합니다.

## 미디어 링크 활성화와 부분 실패 상태

미디어 링크 활성화는 기록한 경로의 미디어 링크를 켜는 일입니다. 구성 예시에는 센서에서 포매터로 가는 첫 미디어 링크와, 포매터에서 `crossbar`로 가는 둘째 미디어 링크가 있습니다.

### 꺼진 미디어 링크의 순차 활성화

`imx8-isi`의 구성 함수 `PipelineHandlerISI::configure`는 `initLinks`를 호출해 센서 쪽 미디어 링크부터 차례로 처리합니다.

라이브러리는 미디어 링크가 켜져 있는지 플래그로 저장해 둡니다. 저장된 플래그가 켜짐을 나타내면 그 미디어 링크는 건너뜁니다. 꺼진 미디어 링크에는 `setEnabled`를 호출합니다.

실제 변경은 `MediaDevice::setupLink`가 커널에 요청합니다. 커널은 운영체제의 중심 부분입니다. 이 요청이 성공해야 저장해 둔 플래그가 갱신됩니다.

### 커널 요청 실패 후의 미디어 링크 상태

커널 요청이 실패하면 오류 번호에 음수 부호를 붙인 `-errno` 형태의 값이 반환됩니다. 그 미디어 링크의 플래그는 그대로입니다. 둘째 미디어 링크에서 실패하면 다음과 같은 상태가 됩니다.

- 첫 미디어 링크는 켜진 채로 남습니다.
- 뒤의 미디어 링크는 시도하지 않습니다.
- 센서 포맷 설정에 들어가지 않습니다.

이 함수는 같은 장치를 두고 경쟁하는 다른 미디어 링크를 끄지 않습니다. 재시도 전에는 선택한 경로에서 켜진 링크와 경쟁 경로에서 꺼져 있어야 할 링크를 모두 조회합니다.

### 둘째 미디어 링크 실패 후에도 켜진 첫 미디어 링크

구성 예시의 실패 상황입니다. 자동 복구 단계는 보이지 않습니다.

```mermaid
flowchart TB
  v1["MediaPipeline · 첫 미디어 링크 활성화 성공"]
  v2["MediaPipeline · 둘째 미디어 링크 활성화 실패"]
  v3["PipelineHandlerISI · 첫 미디어 링크를 켠 채 오류 반환"]
  v1 -->|"다음 미디어 링크"| v2
  v2 -->|"즉시 중단"| v3
```

### 커널에서 다시 읽는 실제 미디어 링크 상태

실패하면 저장한 플래그와 커널에서 다시 읽은 상태를 대조합니다. 예를 들어 저장한 값만 켜짐이면 `initLinks()`는 실제로 꺼진 링크를 건너뛸 수 있습니다. 이때는 같은 구성을 반복하지 마십시오. 다른 사용자가 경로를 바꾸는지 확인하고, 장치를 안전하게 다시 열거해 현재 상태로 경로를 구성한 뒤 링크를 다시 확인합니다. 상태 차이가 남으면 촬영을 재개하지 않습니다. 다음 순서로 확인하십시오.

1. 오류 로그에서 실패한 미디어 링크를 확인합니다.
2. `media-ctl -p`처럼 장치들의 연결 관계를 커널에서 새로 읽는 도구로 현재 상태를 조회합니다.
3. 센서 쪽 미디어 링크부터 경로 순서대로 `ENABLED` 여부를 확인합니다. 꺼졌어야 할 다른 미디어 링크도 함께 확인합니다.

### RkISP1과 simple의 미디어 링크 전환 순서

**`rkisp1`**의 `configure`는 이 핸들러가 따로 가진 `initLinks`를 호출합니다. 처리 순서는 다음과 같습니다.

1. `disableLinks`로 변경할 수 있는 미디어 링크를 모두 끕니다.
2. 센서 경로를 켭니다.
3. 설정에 포함된 출력에 해당하는 path만 활성화합니다.

path는 ISP의 출력 경로를 뜻합니다. Main Path와 Self Path가 있으며, Self Path는 장치에 있을 때만 대상이 됩니다.

뒤에서 실패해도 이전 미디어 링크 구성은 복원되지 않습니다. 끄는 도중에 실패하면 일부만 꺼진 상태가 남습니다. 알 수 없는 스트림이 있으면 미디어 링크를 바꾼 뒤에 `-EINVAL` 오류를 반환합니다. 이 오류는 전달한 값이나 요청이 올바르지 않음을 알립니다.

**`simple`**은 초기화 과정과 `configure`에서 `setupLinks`를 호출합니다. 이 함수는 장치마다 경로상 들어오는 미디어 링크가 아닌 켜진 미디어 링크를 먼저 끄고, 그다음에 들어오는 미디어 링크를 켭니다.

`IMMUTABLE` 미디어 링크는 켜짐 상태를 바꿀 수 없는 미디어 링크이므로 끄지 않습니다. 라우팅을 지원하는 장치에서는 경로의 싱크 패드와 소스 패드만 정리합니다. 다음 구간의 미디어 링크가 잠시 꺼질 수 있으므로, 그 사이에 실패하면 경로가 끊긴 채 남을 가능성이 있습니다.

`simple`은 초기화 중에도 미디어 링크를 바꿉니다. 따라서 '탐색은 미디어 링크 상태를 바꾸지 않는다'는 설명을 `simple`의 초기화 전체에 적용해서는 안 됩니다.

## <a id="d18-dev-format-propagation-and-color-space"></a>포맷 전파의 코드·크기·색 공간 처리

포맷 전파는 센서가 내보내는 포맷을 첫 미디어 링크부터 뒤쪽 장치에 차례로 설정하는 일입니다. 포맷 설정 함수가 성공해도 요청한 값이 그대로 적용되었다는 뜻은 아닙니다. 예를 들어 센서가 요청한 크기를 낼 수 있어도 포매터가 다른 크기로 조정할 수 있습니다.

### 센서 포맷의 미디어 링크별 전달과 즉시 비교

`imx8-isi`는 먼저 `sensor->setFormat`으로 센서의 포맷을 설정합니다. 그다음에 `MediaPipeline::configure`를 실행합니다.

이 함수는 포맷을 전파하면서 드라이버가 원하는 포맷을 조정하지 않았는지 확인합니다. 드라이버는 커널에서 하드웨어를 움직이는 소프트웨어입니다.

확인할 때 비교하는 값은 미디어 버스 코드와 크기입니다. 미디어 버스 코드는 장치 사이에서 주고받는 데이터 포맷을 나타내는 값이며, 소스 코드를 뜻하지 않습니다. 아래에서 포맷의 '코드'라고 쓴 것은 이 값입니다.

```
Sensor Format 설정
Media Link마다 차례로 반복:
  첫 Media Link가 아니면 Source Pad의 Format 읽기
  그 Format을 반대편 Sink Pad에 요청
  돌려받은 Media Bus Code와 크기를 바로 비교
  다르면 -EINVAL 반환 (다음 Media Link는 설정하지 않음)
```

첫 미디어 링크에서는 센서 설정 결과를 싱크 패드에 요청하고, 그 뒤의 미디어 링크에서는 `getFormat`으로 소스 패드의 포맷을 읽어 반대편 싱크 패드에 `setFormat`으로 요청합니다.

패드 번호만 넘기면 스트림 0을 대상으로 호출합니다. 이 0은 장치 내부의 스트림 번호이며, 카메라의 영상 출력을 가리키지 않습니다. 이때 설정 대상의 기본값은 `ActiveFormat`이며, 시험만 하지 않고 실제 상태에 적용하는 방식입니다.

### 코드·크기 불일치와 색 공간 차이

색 공간은 색을 해석하는 방법과 값의 범위를 정하는 정보입니다. 코드와 크기의 차이, 색 공간의 차이는 다음과 같이 다르게 처리됩니다.

- 코드나 크기가 다르면 `-EINVAL`을 반환합니다. 이때 해당 싱크 패드에는 조정된 포맷이 이미 적용되어 있고, 앞 구간의 설정도 남습니다.
- 색 공간만 다르면 오류 없이 진행합니다. 다음 미디어 링크가 있으면 다음 소스 패드를 읽을 때 색 공간 값이 새로 덮어써집니다.
- 마지막 미디어 링크에서 돌려받은 색 공간은 덮어쓰지 않고 `format` 변수에 남습니다. `imx8-isi`는 이 값을 첫 ISI 싱크 패드 설정의 요청값으로 다시 사용합니다.

### <a id="d18-fig-dev-format-propagation-and-color-space"></a>포맷 비교에 따른 계속 진행과 -EINVAL 반환

첫 미디어 링크는 센서 설정 결과를 요청값으로 사용합니다. 다음 미디어 링크가 없으면 돌려받은 색 공간이 포맷에 남아 imx8-isi의 ISI 싱크 패드 설정 요청에 쓰입니다.

`setFormat`이 성공한 뒤 code나 크기가 다르면 조정된 포맷을 남기고 `-EINVAL`을 반환합니다. code와 크기가 같으면 색 공간이 달라도 계속 진행합니다.

```mermaid
flowchart TB
  v1["MediaPipeline · 싱크 패드에 포맷 설정"]
  v2["MediaPipeline · 색 공간 차이를 허용하고 계속 진행"]
  v3["MediaPipeline · 조정 포맷을 남기고 -EINVAL 반환"]
  v1 -->|"일치"| v2
  v1 -->|"불일치"| v3
```

### 색 공간의 커널 요청과 CSC 플래그

`setFormat`은 `colorSpace` 값이 있을 때만 그 값을 커널 요청에 반영합니다. 색 공간 변환(CSC)을 위한 플래그는 소스 패드에 한하여 설정합니다. 따라서 싱크 패드 요청에는 이 플래그가 붙지 않습니다.

읽은 결과가 `V4L2_COLORSPACE_DEFAULT`면 `colorSpace`는 비게 됩니다.

RGB는 빨강, 초록, 파랑으로 색을 나타내는 방식입니다. libcamera가 알 수 없는 코드에 기본값이 아닌 색 공간이 붙어 있으면, libcamera는 경고를 남기고 RGB 인코딩으로 가정하여 변환합니다.

### 전체 ISI 싱크 패드의 후속 설정

`imx8-isi`는 공통 전파가 끝나면 카메라에 속한 모든 ISI 싱크 패드에 포맷을 설정합니다. 코드의 주석에 따르면 `crossbar` 출력 미디어 링크는 바꿀 수 없습니다. 그래서 사용하지 않는 출력의 ISI 처리 경로(파이프)까지 연결에 포함됩니다. 모두 설정하는 이유는 영상 전송을 시작할 때 미디어 링크 검증이 실패하는 것을 피하기 위해서입니다.

이때 모든 파이프에 같은 `format` 변수를 차례로 사용합니다. 조정 결과를 비교하지 않으므로, 앞 파이프에서 바뀐 값이 다음 파이프의 요청값이 됩니다. 이어지는 ISI 소스 패드 설정과 영상을 캡처하는 쪽의 설정에서도 값을 비교하지 않습니다.

### simple의 포맷 비교와 영상 노드 예외

`simple`은 `setupFormats`라는 자체 함수로 전파하며, 코드와 크기만 비교합니다. 설정 대상은 인자로 받은 `whence` 값을 따릅니다. `configure`는 `setupLinks` 다음에 `ActiveFormat`으로 이 함수를 호출합니다.

경로 끝에서 영상을 받는 장치를 영상 노드라고 합니다. 싱크 쪽이 `MEDIA_ENT_F_IO_V4L`로 분류된 영상 노드면 장치 내부 부품용 포맷 설정과 비교를 생략합니다.

## <a id="d18-dev-state-after-configure-failure"></a>구성 실패 후의 잔존 설정

포맷 단계에서 실패하면 오류가 난 구간뿐 아니라 그 앞에서 이미 바뀐 설정까지 확인해야 합니다. 예시의 둘째 미디어 링크에서 크기가 조정되어 실패했다면 다음 상태가 남을 수 있습니다.

- 켠 미디어 링크
- 센서 설정
- 앞 구간의 포맷
- 조정된 싱크 포맷

이 경로에는 앞서 적용한 값을 되돌리는 처리가 없습니다. 장치에서 읽은 값과 각 호출자가 보관한 값을 나누어 기록합니다.

### Camera::configure 실패 후의 객체 상태와 전달 설정

`Camera::configure`에서 핸들러가 실패하면 활성 스트림 목록(`activeStreams_`), 각 스트림의 설정(`configuration_`), 카메라 상태는 갱신되지 않습니다. 다만 전달받은 설정의 스트림 포인터는 호출 초기에 비워진 뒤 검증을 거치므로 실패 후에도 처음 값이라고 가정할 수 없습니다.

### 포맷 불일치 오류의 Camera 전달 경로

이전 목록이 남아 있어도 이미 켠 링크는 그대로일 수 있습니다. · [활성 스트림과 이전 Request 검사](#d24-configure-failures)

```mermaid
flowchart TB
  v1["MediaPipeline · 포맷 불일치 오류 반환"]
  v2["PipelineHandlerISI · 기존 스트림 목록을 둔 채 반환"]
  v3["Camera · 카메라 상태 갱신 없이 반환"]
  v1 -->|"오류 전달"| v2
  v2 -->|"오류 전달"| v3
```

### imx8-isi의 enabledStreams\_ 갱신 시점

`enabledStreams_`는 `imx8-isi` 쪽에서 관리하는 영상 출력 목록입니다. 이 목록은 ISI 싱크 설정이 모두 끝난 뒤에 비웁니다. 그 뒤에 스트림별 설정을 반복합니다.

따라서 미디어 링크 활성화부터 ISI 싱크 설정까지의 단계에서 실패하면 이전 목록이 그대로 남습니다. 스트림별 설정 반복 중에 실패하면 목록은 비어 있거나 성공한 스트림만 담고 있습니다.

### simple의 잔존 포맷과 자르기 상태

`simple`은 미디어 링크 설정과 포맷 설정을 차례로 호출하고 음수 결과를 받으면 바로 그 결과를 반환합니다. `setupFormats`가 실패한 시점에는 미디어 링크가 이미 설정되어 있습니다.

이 경우 영상을 잘라 낼 수 있는 최대 사각형 영역을 알려 주는 카메라 속성(`ScalerCropMaximum`)은 갱신되지 않습니다. 내부 값(`scalerCrop_`)도 갱신되지 않습니다.

`setupFormats`는 센서를 먼저 설정합니다. 따라서 `ActiveFormat` 전파 중에 실패하면 센서 설정과 앞 구간의 포맷이 남을 수 있습니다. 코드와 크기 비교에서 실패했다면 조정된 싱크 포맷도 남습니다. 이 코드에는 복구 처리가 보이지 않습니다.

### RkISP1에 남는 RAW·Dewarper 선택값

`rkisp1`도 같은 공통 전파를 사용합니다. 이 핸들러는 미디어 링크를 설정한 뒤에 `isRaw_` 값을 갱신합니다. 이 값은 요청한 출력이 가공 전 센서 데이터인 RAW인지를 나타냅니다.

함께 갱신하는 `usesDewarper_`는 영상의 왜곡을 보정하는 장치를 사용할지를 나타냅니다. 그다음에 센서를 설정합니다. 따라서 공통 전파인 `pipe_.configure`가 실패해도 두 값은 되돌리지 않습니다.

### 실패 후 캡처 시작과 커널 포맷의 검증

실패 뒤의 상태에 의존하는 코드를 바꾼다면 다음 두 가지를 직접 시험해야 합니다.

- 구성에 실패한 뒤 캡처를 시작하는 `start`를 호출하면 어떻게 동작하는지 시험합니다.
- 실패 뒤에 커널이 포맷을 유지하는지 시험합니다.

## 기존 시험 범위와 경로 처리의 검증 공백

아래 표는 관련 시험 코드가 무엇을 확인하는지 보여 줍니다. 표의 vimc는 실제 카메라 없이 시험하는 데 쓰는 가상 드라이버입니다.

| 시험 | 코드가 확인하려는 내용 |
| --- | --- |
| `color-space` | `ColorSpace`와 문자열 사이의 변환 |
| `media_device_link_test` | vimc의 미디어 링크 켜기와 끄기, 전체 비활성화, `IMMUTABLE` 미디어 링크 끄기 거부 |
| `test_formats` | vimc Scaler의 패드 오류와 비현실적인 크기의 보정 |

비활성 라우트나 색 공간 차이는 이 시험들의 대상이 아닙니다. 이 시험들은 `MediaPipeline`의 `init`, `initLinks`, `configure`도 호출하지 않습니다.

그러므로 다음 동작을 바꿀 때는 이 시험들의 결과만으로 판단하지 말고 따로 시험해야 합니다.

- 라우트에 따른 후보 변화
- 미디어 링크 활성화 실패 뒤의 상태
- 색 공간만 다른 포맷의 처리 결과

색 공간만 다른 포맷을 시험할 때는 기대하는 결과를 구분해야 합니다. 현재 코드는 오류 없이 진행하므로 `-EINVAL`을 기대해서는 안 됩니다. `-EINVAL`을 기대하는 시험은 색 공간 차이도 실패로 처리하도록 코드를 변경한 뒤에만 적용합니다.

## 색 공간 검사 변경의 영향과 회귀 시험

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 책임을 나눈 효과 | `imx8-isi`는 미디어 링크를 켜는 `initLinks`와 포맷을 전파하는 `MediaPipeline::configure`를 나누어 사용하므로 실패한 단계를 따로 추적할 수 있습니다. |
| 처음 열 코드 | `PipelineHandlerISI::configure`를 먼저 열고 `initLinks`, `sensor->setFormat`, `MediaPipeline::configure`의 호출 순서를 따라가십시오. |
| 변경 예시 | 색 공간 차이도 실패로 처리해 달라는 요구를 받으면, 코드와 크기만 비교하는 `MediaPipeline::configure`의 조건과 마지막 미디어 링크의 색 공간이 ISI 싱크 패드 요청에 다시 쓰이는 흐름을 함께 점검하십시오. |
| 영향 범위 | 공통 전파의 비교 조건을 바꾸면 `rkisp1`에도 영향이 미칠 수 있고, `simple`은 `setupFormats`에서 따로 비교하므로 같은 정책이 필요한지 별도로 확인해야 합니다. |
| 회귀 시험 | 마지막인 둘째 미디어 링크에서 코드와 크기는 같고 색 공간만 다른 입력으로 `-EINVAL`이 반환되고, 켠 미디어 링크와 조정된 포맷에 복구 처리가 없으며, `enabledStreams_`의 이전 목록이 유지되는지 확인하는 방안을 제안합니다. 색 공간이 일치할 때 계속 성공하는지도 함께 확인하십시오. |

[포맷 전파의 코드·크기·색 공간 처리](#d18-dev-format-propagation-and-color-space)

<a id="doc-19"></a>

For Developers

# 버퍼 할당과 등록

검토용 문서

UVC 카메라에서 영상 한 장을 받는 동안 같은 메모리를 여러 단계에서 씁니다. 먼저 다른 장치와 공유할 수 있는 메모리(DMA-BUF)를 내보내 앱에 전달합니다. 할당에 쓴 장치 슬롯은 비웁니다. 촬영할 때는 외부 메모리를 받을 슬롯을 다시 준비하고(가져오기), 실제 버퍼를 장치 큐에 넣습니다.

카메라 설정을 마치고 촬영이 멈춘 상태에서 할당합니다. `allocate()`가 이 상태를 직접 검사하지 않으므로 호출자가 순서를 지켜야 합니다. `FrameBufferAllocator::allocate()`는 영상 한 장을 담을 `FrameBuffer`를 준비합니다. UVC에서는 장치가 만든 메모리를 함께 쓸 수 있도록 DMA-BUF로 내보냅니다.

촬영을 시작하면 PipelineHandlerUVC가 `importBuffers()`로 가져오기를 준비합니다. 이어서 `queueRequestDevice()`가 `queueBuffer()`를 호출해 버퍼를 장치 큐에 등록합니다.

영상 장치 객체의 캐시는 장치의 버퍼 번호인 인덱스별로 연결되어 사용 중인 DMA-BUF를 기록합니다. 플레인 배치가 맞지 않아 나중에 `queueBuffer()`가 실패해도 이미 0을 반환한 `Camera::queueRequest()`에는 그 오류가 나타나지 않습니다. 버퍼의 취소 상태와 `requestCompleted`에서 `RequestCancelled`를 확인합니다. 앞선 요청 때문에 통지가 늦어질 수 있습니다.

완료된 버퍼를 `dequeueBuffer()`로 꺼내고 `imageBufferReady()`를 거쳐 Request를 완료합니다. 정지할 때는 `streamOff()` 다음에 `releaseBuffers()`를 호출합니다.

[UVC의 한 프레임 Request와 완료 · 파이프라인 핸들러](#d1-fig-frame) · [정지 결과와 UVC 해제에 따른 상태 전이](#d19-fig-dev-streamoff-state)

[외부 버퍼와 Fence](#doc-7)

## UVC 한 프레임의 버퍼 이동

UVC는 웹캠 같은 영상 장치가 USB로 컴퓨터와 통신하는 방법을 정한 표준입니다. libcamera는 Linux 등에서 카메라를 다루는 오픈 소스 라이브러리입니다. 프로그램은 libcamera를 통해 영상 한 장, 곧 한 프레임을 받습니다.

`FrameBuffer`는 영상 한 장의 메모리 배치와 촬영 결과를 담으며 `FrameBufferAllocator`는 선택적으로 버퍼를 만듭니다. 스트림은 영상 출력 하나이고 Request는 그 출력에 쓸 버퍼와 제어 값을 담는 작업 단위입니다.

파이프라인 핸들러는 장치 종류마다 다른 처리를 맡는 객체이며, UVC 카메라는 `PipelineHandlerUVC`가 맡습니다. 이 객체는 영상 장치 객체를 통해 버퍼를 주고받습니다. 영상 장치 객체는 V4L2 영상 장치 하나를 다룹니다. V4L2는 Linux에서 프로그램이 영상 장치를 제어하는 커널 인터페이스입니다.

버퍼 처리에는 두 가지 준비 작업이 있습니다. 내보내기는 장치가 만든 버퍼를 다른 곳에서도 쓸 수 있는 DMA-BUF로 꺼내는 일입니다. DMA-BUF는 장치와 프로세스가 같은 메모리를 함께 쓰게 해 주는 Linux의 버퍼 객체입니다. 가져오기는 이미 있는 DMA-BUF를 장치가 받아 쓰도록 준비하는 일입니다.

영상 장치 객체는 두 값을 기억합니다. `memoryType_`은 버퍼의 메모리 방식입니다. `MMAP`은 드라이버가 할당한 버퍼를 쓰고, `DMABUF`는 DMA-BUF를 받아 씁니다. 버퍼 캐시 `cache_`는 장치의 버퍼 인덱스마다 연결된 DMA-BUF와 사용 여부를 기록합니다.

### 버퍼 내보내기부터 정지 후 해제까지

할당기를 쓰는 UVC 예시에서 한 프레임은 다음 순서로 처리됩니다.

1. 할당기의 `allocate` 함수가 버퍼를 내보냅니다. 호출은 `exportFrameBuffers`를 거쳐 `exportBuffers`에 이릅니다. 내보낸 뒤에는 장치의 버퍼 관리를 비웁니다.
2. UVC 핸들러의 `start` 함수가 `importBuffers`로 버퍼를 가져옵니다. 성공하면 메모리 방식은 `DMABUF`가 되고 빈 캐시가 만들어집니다.
3. 시작 제어 값이 있으면 적용합니다. 그다음 `streamOn`으로 영상 전송(스트리밍)을 켭니다.
4. 핸들러의 `queueRequestDevice` 함수가 Request에서 버퍼를 찾고 제어 값을 적용합니다. 이어서 `queueBuffer`로 버퍼를 장치의 Queue(Queue)에 등록합니다.
5. 장치가 처리를 마치면 `dequeueBuffer`가 완료 버퍼를 꺼냅니다. 버퍼가 준비되었다는 알림인 `bufferReady`가 발생합니다. 이 알림을 받은 `imageBufferReady`가 Request를 완료합니다.
6. 정지할 때는 `stopDevice`가 `streamOff`로 스트리밍을 끕니다. 이어서 `releaseBuffers`로 장치의 버퍼 관리를 해제합니다.

### 할당기, 핸들러, 영상 장치의 직렬 호출

한 프레임의 정상 경로만 직렬로 나타낸 것입니다.

```mermaid
flowchart TB
  v1["할당기 · 버퍼 내보내기"]
  v2["UVC 핸들러 · 버퍼 가져오기"]
  v3["영상 장치 · 스트림 켜기"]
  v4["영상 장치 · 버퍼 큐 등록"]
  v5["UVC 핸들러 · 버퍼와 Request 완료"]
  v6["UVC 핸들러 · 정지와 해제"]
  v1 -->|"버퍼 확보"| v2
  v2 -->|"성공"| v3
  v3 -->|"성공"| v4
  v4 -->|"장치 완료"| v5
  v5 -->|"이후 정지"| v6
```

### 큐 등록 실패에 따른 Request 취소

`Camera::queueRequest()`가 음수를 반환하면 제출 자체가 거절된 것입니다. 이 요청의 완료 통지는 기다리지 않습니다. 0을 반환하면 요청을 접수한 것이고, 프로그램은 장치 처리가 끝나기 전에 호출에서 돌아올 수 있습니다. 이때 4단계의 실패는 앞서 받은 0이 아니라 이후의 취소 상태와 완료 통지로 확인합니다.

4단계에서 Request에 맞는 버퍼가 없으면 `-ENOENT`가 반환됩니다. `ENOENT`는 필요한 항목이 없다는 오류 코드입니다.

`queueRequestDevice`가 오류를 반환하면 공통 처리 함수인 `PipelineHandler::doQueueRequest`가 `cancelRequest`를 호출합니다. 그 결과는 다음과 같습니다.

- 아직 끝나지 않은 버퍼는 취소 상태가 되고, 버퍼마다 완료 알림 `bufferCompleted`가 발생합니다.
- Request 상태는 대기 중인 `RequestPending`에서 취소된 `RequestCancelled`로 바뀝니다.
- Request 완료 알림 `requestCompleted`는 Request를 넣은 순서대로 전달됩니다. 앞 Request가 아직 대기 중이면 `completeRequest`가 전달을 미룹니다.

이 취소 경로는 6단계의 `streamOff`가 장치 큐의 버퍼를 직접 취소하는 경로와 별개입니다.

## 스트림 설정과 버퍼 할당의 분리

스트림 설정 구조체는 포맷, 크기, 버퍼 수처럼 원하는 값을 담습니다. 버퍼는 별도로 자신이 사용하는 메모리의 범위를 가집니다. 할당기는 스트림마다 버퍼 목록을 보관합니다.

`allocate`는 새 목록을 만들고 `free`는 목록을 지웁니다. 같은 스트림의 목록이 이미 있으면 `allocate`는 `-EBUSY`를 반환하고 기존 목록을 유지합니다. 따라서 포맷이나 크기를 바꾸어 다시 설정한 뒤 같은 할당기를 쓰려면 이전 목록을 먼저 `free`해야 합니다.

내보내기 함수 `exportBuffers`는 드라이버에 `MMAP` 방식의 버퍼를 요청해 `FrameBuffer`를 만듭니다. 그 뒤 버퍼를 0개로 다시 요청해 장치의 버퍼 관리를 비우지만 내보낸 버퍼는 남습니다. 성공 여부와 관계없이 캐시를 만들지 않으며 `memoryType_`도 바꾸지 않습니다.

### 버퍼 내보내기 후 장치 버퍼 관리 해제

내보낸 버퍼는 남지만 장치의 큐 사용 준비는 남지 않습니다.

```mermaid
flowchart TB
  v1["영상 장치 · MMAP 버퍼 요청"]
  v2["영상 장치 · FrameBuffer 생성"]
  v3["영상 장치 · 장치 버퍼 관리 비우기"]
  v1 -->|"확보 성공"| v2
  v2 -->|"생성 성공"| v3
```

### 할당과 해제의 검사 범위 및 생성 실패

- 내보내기가 음수를 반환하면 할당기는 새로 만든 목록 항목을 지웁니다.
- `free`는 할당기가 모르는 스트림이면 잘못된 요청을 뜻하는 `-EINVAL`을 반환합니다.
- `free`는 버퍼가 사용 중인지 검사하지 않습니다.

문서는 카메라를 설정한 뒤 정지한 상태에서 할당하도록 요구합니다. 그러나 `allocate`의 본문에는 상태를 직접 검사하는 코드가 없습니다. `free`의 주석에는 허용되지 않는 상태를 뜻하는 `-EACCES`가 적혀 있지만 해당 검사가 없습니다.

장치 객체 안에서 버퍼를 만드는 `createBuffers`는 캐시가 이미 있으면 `-EINVAL`을 반환합니다. 주석에 적힌 `-EBUSY`와 다르므로 구현을 기준으로 처리해야 합니다. 그 뒤의 실패는 시점에 따라 반환값이 다릅니다.

- 드라이버에 버퍼 개수를 요청하는 `REQBUFS` 호출이 실패하면 그 오류를 반환합니다.
- 확보한 수가 부족하면 `-ENOMEM`을 반환합니다. `ENOMEM`은 메모리나 버퍼를 확보하지 못했다는 오류 코드입니다.
- 확보에 성공한 뒤 버퍼를 만들다가 실패하면 0개를 요청하고 출력 목록 전체를 비운 뒤 `-EINVAL`을 반환합니다.

내보내기에 성공한 뒤에 보내는 0개 요청의 반환값은 확인하지 않습니다.

## <a id="d19-dev-offset-contiguity"></a>플레인의 오프셋과 연속성 판정

플레인은 영상 한 장의 데이터를 나누어 담는 메모리 영역 하나입니다. 각 플레인은 세 값으로 표현됩니다.

- `fd`는 DMA-BUF를 가리키는 번호인 파일 디스크립터입니다.
- `offset`은 그 메모리의 시작에서 플레인까지의 바이트 위치입니다.
- `length`는 플레인의 바이트 길이입니다.

`FrameBuffer` 생성자는 플레인을 차례로 검사합니다. 다음 두 조건이 모두 맞아야 연속 배치로 판정합니다.

1. 각 `offset`이 0부터 시작하여 앞선 `length`의 누적합과 같아야 합니다.
2. 모든 `fd`가 첫 플레인의 `fd`와 같거나, 같은 inode를 가리켜야 합니다.

inode는 파일 객체를 식별하는 번호입니다. 번호가 다른 `fd`도 같은 DMA-BUF를 가리킬 수 있으므로 inode로 비교합니다.

판정 결과는 `isContiguous_`에 저장합니다. 플레인이 하나여도 첫 offset이 0이 아니면 비연속입니다. 이 값은 메모리 배치를 나타내며 장치 큐 등록의 성공 여부는 따로 확인해야 합니다.

`offset`의 기본값은 초기화되지 않았음을 뜻하는 `kInvalidOffset`입니다. 생성자는 살펴보는 플레인마다 `ASSERT`로 이 값이 아닌지 검사합니다. `ASSERT`는 조건이 참인지 확인하는 단언입니다. `length`에는 기본 초기값이 없으므로 반드시 채워야 합니다.

### 오프셋과 메모리 동일성에 따른 연속성 판정

첫 불일치 이후의 플레인은 이 순회에서 검사하지 않습니다.

```mermaid
flowchart TB
  v1["FrameBuffer · 무효 오프셋 여부 단언"]
  v2["FrameBuffer · 오프셋과 누적 위치 비교 #40;시작값 0#41;"]
  v3["FrameBuffer · 첫 플레인의 fd와 비교"]
  v4["FrameBuffer · 첫 fd와 inode 대조"]
  v5["FrameBuffer · 비연속 판정과 순회 중단"]
  v6["FrameBuffer · 길이 누적 후 다음 플레인"]
  v1 -->|"유효한 오프셋"| v2
  v2 -->|"누적 위치와 일치"| v3
  v2 -->|"누적 위치와 불일치"| v5
  v3 -->|"fd가 다름"| v4
  v3 -->|"fd가 같음"| v6
  v4 -->|"inode가 다름"| v5
  v4 -->|"inode가 같음"| v6
```

### 플레인 검사의 중단 지점과 검증 공백

- 검사는 첫 비연속 플레인에서 멈춥니다. 그 뒤 플레인의 무효 `offset`은 여기에서 검사하지 않습니다.
- 문서는 플레인이 겹치지 않아야 한다고 규정하지만, 생성자에는 겹침이나 범위 초과를 검사하는 코드가 없습니다.
- inode를 읽는 함수는 `fd`가 무효이면 0을 반환합니다.
- inode를 읽는 `fstat` 호출이 실패하면 가장 심각한 수준인 Fatal 로그를 남깁니다.

## 장치를 여는 두 방식과 초기 상태

영상 장치 객체는 버퍼를 다루기 전에 장치를 열어야 합니다. 객체를 만든 직후의 버퍼 유형 `bufferType_`은 `CAPTURE_MPLANE` 계열, 곧 여러 플레인을 쓰는 영상 입력입니다. 이때 `memoryType_`은 `MMAP`이고, 동작 상태 `state_`는 정지를 뜻하는 `Stopped`입니다.

장치를 열면 장치 기능이나 호출할 때 넘긴 인자에 맞춰 `bufferType_`을 다시 정합니다. 장치를 여는 함수 `open`은 두 가지 방식으로 호출할 수 있습니다. 하나는 인자 없이 장치를 열고, 다른 하나는 이미 열린 파일 디스크립터를 받습니다.

| 구분 | 인자 없는 `open` | Descriptor를 받는 `open` |
| --- | --- | --- |
| 파일 디스크립터 | 장치 노드를 비차단으로 엽니다. | 받은 것을 복제합니다. |
| 커널 API 버전 | 5.0.0 미만이면 거절합니다. | 이 검사가 없습니다. |
| 스트리밍 지원 | 없으면 거절합니다. | 없으면 거절합니다. |
| 버퍼 유형 | 기능에 따라 영상이나 메타데이터의 입력 또는 출력을 정합니다. | 지정한 영상 캡처나 영상 출력만 받습니다. |

장치 노드는 장치를 열 수 있게 운영체제가 제공하는 접근 지점입니다. 비차단은 바로 처리할 것이 없을 때 기다리지 않는 방식입니다. 메타데이터는 영상에 딸린 정보입니다.

두 방식 모두 버퍼 완료를 알려 주는 알림 객체를 만들어 비활성 상태로 둡니다. 그다음 `initFormats`로 장치의 포맷 목록을 초기화합니다. 알림은 큐에 첫 버퍼를 등록할 때 켭니다.

### 파일 디스크립터 준비부터 포맷 초기화까지

두 열기 방식의 차이는 본문의 표에 정리했습니다.

```mermaid
flowchart TB
  v1["영상 장치 · 파일 디스크립터 준비"]
  v2["영상 장치 · 장치 기능 확인"]
  v3["영상 장치 · 비활성 알림 생성"]
  v4["영상 장치 · 포맷 목록 초기화"]
  v1 -->|"성공"| v2
  v2 -->|"통과"| v3
  v3 -->|"이어서"| v4
```

### 열기 실패 후 파일 디스크립터 정리

여는 도중에 실패하면 오류를 반환합니다. 두 `open` 함수 안에는 열린 파일 디스크립터를 닫는 코드가 없습니다. 객체를 없앨 때 실행되는 소멸자는 `close`를 호출합니다. 실패 직후에 남는 자원을 점검하려면 `close`의 구현까지 보아야 합니다.

## RkISP1의 버퍼 수와 경로 시작

RkISP1은 Rockchip의 일부 칩에 들어 있는 ISP와 그 드라이버의 이름입니다. ISP는 센서의 원시 데이터를 사용할 수 있는 영상으로 바꾸는 처리 장치입니다. RkISP1의 파이프라인 핸들러는 UVC와 다른 방식으로 여러 구성 요소를 시작합니다.

RkISP1의 출력 경로 후보는 Main Path와 Self Path입니다. Main Path는 `isEnabled`이 참일 때, Self Path는 `hasSelfPath_`와 `isEnabled`가 모두 참일 때 시작합니다.

### 최소 버퍼 수와 ISP 내부 버퍼

`bufferCount`는 스트림 하나에 쓸 버퍼 수이며 설정 검증의 kRkISP1MinBufferCount는 4입니다. 4보다 작은 설정은 유효하다고 인정하지 않고 조정할 때 4로 올립니다. RAW가 아닌 영상에는 설정값을 전달하는 매개변수 버퍼와 통계를 받는 버퍼를 각각 4개 할당합니다.

Dewarper는 ISP가 출력한 영상을 대상으로 렌즈 왜곡 보정 등을 수행하는 장치입니다. 이 장치를 쓰면 ISP의 내부 버퍼 4개를 Main Path에서 내보냅니다. 그러나 Main Path를 시작할 때 넘기는 개수는 main 스트림의 `bufferCount`입니다.

### RkISP1Path::start의 버퍼 가져오기와 스트리밍

각 경로는 `RkISP1Path::start`로 시작합니다. 이 함수는 버퍼를 가져오고 스트리밍을 켭니다. 둘 다 성공하면 시작 여부를 기록하는 `running_`을 참으로 둡니다.

```
running_이 참이면 거절
importBuffers로 Buffer 가져오기
streamOn으로 Streaming 켜기
켜기에 실패하면 releaseBuffers 호출
성공하면 running_을 참으로 설정
```

### 중복 시작 거절과 시작 실패 정리

- 이미 `running_`이 참이면 `-EBUSY`를 반환하여 중복 시작을 막습니다.
- `importBuffers`가 실패하면 별도의 해제 없이 반환합니다.
- `streamOn`이 실패하면 `releaseBuffers`를 호출합니다.

Self Path의 시작이 실패하면, 앞서 등록해 둔 되돌리기 동작이 Main Path를 정지합니다.

### Self Path 시작 실패 후 Main Path 정지

두 경로가 모두 활성인 상태에서 두 번째 시작이 실패한 경우입니다.

```mermaid
flowchart TB
  v1["RkISP1 핸들러 · Main Path 시작"]
  v2["RkISP1 핸들러 · Self Path 시작 시도"]
  v3["RkISP1 핸들러 · Main Path 되돌리기"]
  v1 -->|"성공"| v2
  v2 -->|"실패"| v3
```

가져오기와 시작이 실패했을 때의 처리 방식은 UVC와 비슷합니다. 다만 RkISP1에는 `running_` 검사와 여러 구성 요소를 역순으로 정리하는 동작이 더 있습니다.

## <a id="d19-dev-import-failure"></a>가져오기 실패와 memoryType\_

`importBuffers`는 장치가 DMA-BUF를 받을 수 있도록 드라이버에 버퍼 개수를 요청하고 빈 캐시를 만듭니다. 메모리는 할당하지 않습니다.

```
Cache가 있으면 오류 반환
memoryType_을 DMABUF로 변경
Driver에 Buffer 개수 요청
실패하거나 부족하면 오류 반환
요청한 개수 크기의 빈 Cache 생성
```

캐시가 있는지 먼저 확인한 뒤에 `memoryType_`을 바꿉니다. 이 순서 때문에 실패한 뒤의 상태가 갈립니다.

| 조건 | 반환값 | `memoryType_` | `cache_` |
| --- | --- | --- | --- |
| 캐시가 이미 있음 | `-EINVAL` | 변화 없음 | 기존 캐시 |
| `REQBUFS` 호출 실패 | 해당 오류 | `DMABUF` | 없음 |
| 확보 수 부족 | `-ENOMEM` | `DMABUF` | 없음 |

### 실패 원인별 메모리 방식과 캐시 상태

가져오기에 실패해도 실패 원인에 따라 남는 `memoryType_`과 캐시 상태가 다릅니다.

```mermaid
flowchart TB
  v1["영상 장치 · 캐시 존재 확인"]
  v2["영상 장치 · 기존 방식과 캐시 유지"]
  v3["영상 장치 · DMABUF 방식만 잔존"]
  v1 -->|"충돌"| v2
  v1 -->|"요청 실패"| v3
```

UVC의 `start`는 가져오기에 실패하면 `releaseBuffers` 없이 바로 반환합니다. 가져오기에 성공한 뒤 제어 값 적용이나 `streamOn`이 실패하면 `releaseBuffers`를 호출한 뒤 원래 오류를 반환합니다.

`releaseBuffers`는 캐시를 지우고 드라이버에 버퍼 0개를 요청합니다. `memoryType_`은 `MMAP`으로 되돌리지 않습니다. UVC는 이 해제 요청의 오류를 버립니다.

### 확보 개수와 기존 캐시의 경계 조건

- 확보 수가 요청보다 적으면 0개를 다시 요청한 뒤 `-ENOMEM`을 반환합니다.
- 요청보다 많이 확보되면 성공합니다. 이때 캐시의 크기는 확보 수가 아니라 호출자가 요청한 개수입니다.
- 캐시가 이미 있는 경우에 남아 있는 방식은 `MMAP`일 수도 있고 `DMABUF`일 수도 있습니다.
- 문서 주석에는 `-EBUSY`라고 적혀 있지만 구현은 `-EINVAL`을 반환합니다.

## <a id="d19-dev-queue-index"></a>큐 검사 순서와 인덱스 반환

`queueBuffer`는 버퍼 하나를 장치 큐에 등록하는 함수입니다. 등록하려면 캐시에서 빈 인덱스를 하나 얻어야 합니다. 함수는 다음 순서로 검사합니다.

1. 장치가 정지 중이면 `-ESHUTDOWN`을 반환합니다. 정지 중인 대상에 작업을 요청했다는 오류입니다.
2. 캐시가 없으면 Fatal 로그를 남기며, 코드상 반환값은 `-ENOENT`입니다.
3. 빈 인덱스가 없으면 `-ENOENT`를 반환합니다.
4. 버퍼의 플레인이 장치 포맷이 요구하는 수보다 적으면 `-EINVAL`을 반환합니다.
5. 플레인 수가 장치 포맷과 다른데 비연속이면 `-EINVAL`을 반환합니다.

검사를 통과하면 커널에 버퍼를 맡기는 `QBUF`를 호출합니다. 성공하면 큐 기록 `queuedBuffers_`에 버퍼를 적습니다. 큐가 비어 있었다면 완료 알림도 켭니다.

### 범위 종료 가드의 실패 시 인덱스 반환

범위 종료 가드는 함수를 벗어날 때 정해 둔 동작을 자동으로 실행하는 객체입니다. 인덱스를 얻은 뒤에 실패하면 이 가드가 `put`을 호출하여 인덱스를 돌려줍니다. 그래서 호출자는 인덱스를 직접 반환하지 않습니다. 성공하면 가드를 해제합니다.

가드가 처리하는 실패는 다음과 같습니다.

- 플레인 검사 실패
- 출력 장치에 보낼 플레인들을 하나로 합칠 때 데이터 사이에 빈틈이 있는 경우
- `QBUF` 실패

### 캐시 인덱스의 반환과 장치 큐 등록

인덱스를 얻은 뒤에 실패하면 가드가 사용 중 표시를 해제합니다. 이미 바뀐 플레인 연결과 사용 순서는 이전 상태로 돌아가지 않습니다.

```mermaid
flowchart TB
  v1["캐시 인덱스 · 점유"]
  v2["캐시 인덱스 · 빈 상태로 복귀"]
  v3["캐시 인덱스 · 장치 큐에 등록됨"]
  v1 -->|"실패"| v2
  v1 -->|"성공"| v3
```

### 캐시 복구와 플레인 검사의 한계

- 인덱스를 얻는 일 자체가 실패하면 가드가 생기기 전이므로 반환할 인덱스도 없습니다.
- `put`은 사용 중 표시만 되돌립니다. 갱신된 플레인 연결과 사용 순서는 복구하지 않습니다.
- 캐시는 버퍼를 비교할 때 `fd`와 `length`만 확인하고 `offset`은 확인하지 않습니다.
- 플레인 수가 장치 포맷과 같으면 연속성을 검사하지 않습니다. 비연속이거나 `offset`이 0이 아니어도 위 검사를 통과합니다.

`DMABUF` 방식의 등록은 `fd`만 넘기고 `offset`은 넘기지 않습니다. 따라서 **검사를 통과해도 `offset` 배치가 장치에 반영된다고 볼 수 없습니다.**

## 완료 처리와 메타데이터의 유효 범위

`dequeueBuffer`는 `DQBUF`라는 커널 호출로 처리가 끝난 버퍼를 꺼냅니다. 꺼낸 인덱스가 큐 기록에 있으면 캐시에 돌려주고 큐 기록을 지웁니다.

그다음 버퍼 메타데이터에 완료 상태 `status`, 순번 `sequence`, 시각 `timestamp`, 플레인별 사용 바이트 `bytesused`를 기록합니다. V4L2의 오류 표시가 있으면 상태는 `FrameError`, 없으면 `FrameSuccess`입니다.

상태에 따라 읽을 수 있는 값이 다릅니다.

| `status` | 읽을 수 있는 범위 |
| --- | --- |
| `FrameSuccess` | 모든 필드 |
| `FrameError` | `status`, `sequence`, `timestamp` |
| `FrameCancelled` | `status` |
| `FrameStartup` | 모든 필드이며, 영상 사용은 권장하지 않음 |

### 완료 버퍼 정리부터 Request 완료까지

UVC에서 영상을 쓸 수 있는지는 해당 버퍼의 `status`로 판단합니다. Request가 완료돼도 버퍼에 오류가 있을 수 있습니다. · [버퍼 완료와 Request 발신 순서](#d21-order)

```mermaid
flowchart TB
  v1["영상 장치 · 완료 버퍼 꺼내기"]
  v2["영상 장치 · 인덱스와 큐 기록 정리"]
  v3["영상 장치 · 상태와 시각 기록"]
  v4["UVC 핸들러 · Request 완료"]
  v1 -->|"정상"| v2
  v2 -->|"이어서"| v3
  v3 -->|"완료 신호"| v4
```

### 버퍼 꺼내기 실패와 UVC의 상태 미확인

`DQBUF`가 실패하거나 큐 기록에 없는 인덱스를 반환하면 `dequeueBuffer`는 `nullptr`을 반환하며 `bufferReady`는 발생하지 않습니다. 두 경우 모두 `put`과 큐 기록 삭제 전에 반환하므로 `dequeueBuffer`는 캐시 점유, `queuedBuffers_`, `memoryType_`을 바꾸지 않습니다.

UVC의 `imageBufferReady`는 status를 확인하지 않고 timestamp를 Request의 `SensorTimestamp`에 넣은 뒤 Request를 완료합니다.

`V4L2VideoDevice::streamOff`가 성공하면 큐에 남은 버퍼를 각각 취소하고 `bufferReady` 신호를 보냅니다. UVC의 `imageBufferReady`가 이 신호를 받으면 유효하지 않은 타임스탬프(`timestamp`)를 읽습니다. 따라서 앱은 Request 완료와 별도로 버퍼의 상태(`status`)를 확인해야 합니다.

## streamOff 결과에 따른 버퍼와 큐 상태

`streamOff`는 스트리밍을 끄고 장치 큐에 남은 버퍼를 정리하는 함수입니다. 스트리밍 상태가 아니고 큐도 비어 있으면 바로 0을 반환합니다. 그 밖의 경우에는 감시 타이머를 멈춘 뒤 커널에 정지를 요청합니다. 감시 타이머는 버퍼 완료가 정해진 시간 안에 오는지 확인하는 타이머입니다.

정지에 성공하면 다음 순서로 처리합니다.

1. 상태를 `Stopping`으로 바꿉니다.
2. 남은 버퍼의 캐시 점유를 반환하고, 버퍼를 취소하여 `bufferReady`를 발생시킵니다.
3. 큐 기록을 비우고 완료 알림을 끕니다.
4. 상태를 `Stopped`로 바꿉니다.

취소 버퍼를 처리하는 순서는 정해져 있지 않습니다.

정지에 실패하면 오류를 반환합니다. 상태, 큐 기록, 캐시 점유, 완료 알림은 호출 전 그대로 남습니다. 취소 신호도 발생하지 않습니다.

### <a id="d19-fig-dev-streamoff-state"></a>정지 결과와 UVC 해제에 따른 상태 전이

실패 갈래에서는 정상 정지 상태에 도달했다고 볼 수 없습니다.

`STREAMOFF` 실패 당시 큐에 기록된 버퍼가 남아 있고 캐시가 있는 경우, 정지 실패 상태에서 releaseBuffers가 호출되면 캐시는 없어지지만 해당 큐 기록은 정리되지 않습니다. 이 경우 정상 정지 상태에 도달했다고 볼 수 없습니다. 아래 그림의 큐 기록 잔존은 이 조건에 해당합니다.

```mermaid
flowchart TB
  v1["영상 장치 · 버퍼가 등록된 스트리밍"]
  v2["영상 장치 · 정상 정지"]
  v3["영상 장치 · 정지 실패 상태 유지"]
  v4["영상 장치 · 캐시 없는 큐 기록 잔존"]
  v1 -->|"성공"| v2
  v1 -->|"실패"| v3
  v3 -->|"UVC의 해제"| v4
```

### UVC와 RkISP1의 정지 후속 처리

UVC의 `stopDevice`는 `streamOff`의 결과를 확인하지 않고 `releaseBuffers`를 호출합니다. 정지에 실패했고 큐에 버퍼가 남아 있었다면, 캐시는 없어지고 큐 기록과 이전 상태만 남을 수 있습니다.

`RkISP1Path::stop`은 실패 경고를 남긴 뒤에도 버퍼를 해제하고 `running_`을 거짓으로 둡니다. `running_`이 이미 거짓이면 아무것도 하지 않습니다.

### 캐시 해제 후 남은 인덱스의 접근 위험

캐시가 없는 상태에서 남은 인덱스가 완료되면, `dequeueBuffer`는 캐시가 있는지 검사하지 않고 `cache_->put`을 호출하게 됩니다. 이후의 `streamOff`가 성공하여 남은 큐를 정리할 때에도 같은 위험이 있습니다.

## cam의 처리 순서와 시험 범위

`cam`은 libcamera로 영상을 촬영하는 프로그램입니다. 출력 처리기는 `cam`에서 완료된 Request를 받아 처리하는 객체입니다.

`cam`은 다음 순서로 촬영을 시작합니다.

1. 스트림마다 `allocate`를 호출합니다.
2. 스트림별 할당 수 가운데 최솟값만큼 Request를 만듭니다.
3. 출력 처리기가 있으면 시작합니다.
4. 카메라를 시작합니다.
5. Request를 큐에 넣습니다.

### 버퍼 할당부터 Request 큐 전달까지

출력 처리기가 있는 정상 경로를 나타냅니다.

```mermaid
flowchart TB
  v1["cam · 버퍼 할당"]
  v2["cam · Request 구성"]
  v3["cam · 출력 처리기 시작"]
  v4["cam · 카메라 시작"]
  v5["cam · Request 큐 전달"]
  v1 -->|"성공"| v2
  v2 -->|"이어서"| v3
  v3 -->|"성공"| v4
  v4 -->|"성공"| v5
```

정상 정지에서는 카메라를 정지하고, 출력 처리기를 해제한 뒤, Request와 할당기를 차례로 삭제합니다.

### cam의 오류 변환과 버퍼 상태 검사 누락

- `allocate`가 어떤 오류를 내든 `cam`은 `-ENOMEM`으로 바꾸어 반환합니다. 따라서 이 값만으로는 원래 원인을 알 수 없습니다.
- Request를 큐에 등록하는 호출이 실패하면 카메라와 출력 처리기를 정지합니다.
- 완료 처리에서 `timestamp`와 `bytesused`를 읽어 출력하는 부분은 버퍼의 `status`를 검사하지 않습니다.

### 버퍼 관련 시험의 확인 대상과 제외 범위

| 시험 | 확인하려는 범위 |
| --- | --- |
| `request_buffers` | 버퍼 8개를 할당할 때의 반환 개수 |
| `buffer_sharing` | 4개 내보내기와 가져오기, 30 프레임 순환, 정지 |
| `capture`, `buffer_import` | 기본 설정에서 성공한 버퍼 수와 완료된 Request 수 |
| `buffer_cache` | 캐시 선택과 반환 |
| `mapped-buffer` | 버퍼를 프로그램의 메모리 주소에 연결하는 방식과 그 객체의 이동 |

가져오기 실패, `QBUF` 실패 뒤의 재등록, 정지 실패, 0이 아닌 `offset`의 처리, 상태별 메타데이터 처리는 이 시험들의 확인 대상이 아닙니다.

## 대상 장치의 버퍼 실패 경계 시험

실패 처리를 바꿀 때에는 아래 시험으로 주요 분기를 확인합니다. 특히 정지 실패 뒤의 커널 상태, 드라이버의 버퍼 개수 한계와 `offset` 해석, 장치를 여는 도중에 실패한 뒤의 자원 정리는 대상 장치에서 따로 점검해야 합니다.

1. 기존 캐시 충돌, 개수 요청 실패, 확보 수 부족을 각각 만들고 반환값과 `memoryType_`을 기록합니다.
2. 앞 Request가 남아 있는 상태에서 인덱스를 얻은 뒤 큐 등록이 실패하도록 합니다. `bufferCompleted`, Request 상태, `requestCompleted`의 순서를 확인합니다. Request 완료 알림을 받은 뒤에 같은 버퍼를 다시 등록합니다.
3. `offset`이 0이 아닌 버퍼를 대상 장치에 등록하고 영상의 내용을 확인합니다.
4. 정지 요청을 실패시키고 캐시, 큐 기록, 늦게 도착하는 완료를 추적합니다.

## 버퍼 실패 처리 변경의 점검 범위

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 책임을 나눈 효과 | 가져오기, 시작, 큐 등록, 정지의 처리가 나뉘어 있어, 실패한 단계에 따라 점검할 캐시와 큐 기록을 좁힐 수 있습니다. |
| 처음 열 코드 | 먼저 `PipelineHandlerUVC::start`가 호출하는 `importBuffers`를 열어 보세요. 캐시를 확인하고 `memoryType_`을 바꾸고 확보한 수를 검사하는 순서를 확인할 수 있습니다. |
| 변경 예시 | 정지 실패 처리를 고친다면 `stopDevice`가 `streamOff` 결과를 확인한 뒤 `releaseBuffers`를 호출할 조건을 정하세요. 남아 있는 `queuedBuffers_`와 없어진 `cache_`에 접근하는 부분도 점검하세요. |
| 영향 범위 | 정지 실패 뒤에 캐시를 남기도록 바꾸면 다음 `importBuffers`가 기존 캐시 때문에 `-EINVAL`을 반환하므로 재시작 절차도 함께 정해야 합니다. |
| 회귀 시험 | 확보 수가 요청보다 적으면 `-ENOMEM`과 캐시 없음이 나오는지, 인덱스를 얻은 뒤 `QBUF`를 실패시키면 `requestCompleted` 이후 같은 버퍼를 다시 등록할 수 있는지 시험해 보시기 바랍니다. |

[가져오기 실패와 memoryType\_](#d19-dev-import-failure)

[IPA 선택과 격리](#doc-27)

[cam 호출과 파일 저장](#doc-22)

[GStreamer 샘플 수명](#doc-32)

[Android 요청과 결과](#doc-26)

<a id="doc-20"></a>

For Developers

# Fence 대기와 회수

검토용 문서

완료된 버퍼를 다시 등록할 때 이전 Fence가 남아 있으면 `addBuffer()`가 버퍼를 거절할 수 있습니다. Fence는 앞선 작업이 끝났음을 알리는 신호이므로, 안전하게 정리하려면 현재 누가 Fence를 소유하는지 알아야 합니다.

버퍼 등록에 성공해도 Fence가 없거나 파일 디스크립터가 유효하지 않으면 소유권은 이동하지 않습니다. `Request::addBuffer()`는 검사를 통과하고 Fence가 유효하면 Fence의 소유권을 `FrameBuffer`로 옮깁니다. `PipelineHandler::queueRequest()`는 Request를 큐에 넣고 `prepare()`를 호출해 Fence를 감시합니다. 신호가 오면 라이브러리가 Fence를 닫고 준비된 Request를 순서대로 장치에 제출합니다. 시간 초과로 버퍼를 취소한 시점과 Request의 최종 상태를 확정하는 시점도 구분해야 합니다.

`Request::addBuffer()`가 `-EEXIST`를 반환하면 호출자가 넘긴 포인터의 상태는 바뀌지 않습니다. Fence 대기가 만료된 Request는 장치에 보내지 않고 취소합니다.

만료나 취소 뒤 버퍼에 남은 Fence는 `releaseFence()`로 회수하고, 앞선 버퍼 사용이 끝났는지 확인해야 합니다.

[설정과 Request 객체의 참조와 수명 · Request](#d1-fig-objects) · [신호와 만료의 완료 경로](#d20-fig-dev-signal-cancel)

[외부 버퍼와 Fence](#doc-7)

## Fence를 둘러싼 객체와 정상 흐름

libcamera에서 `FrameBuffer`는 영상 버퍼를 나타내고, Request는 스트림별 버퍼와 제어 값을 담습니다. 스트림은 영상 출력 하나이며, 앱은 버퍼에 선택적으로 Fence를 붙여 등록합니다.

장치별 처리를 맡는 파이프라인 핸들러는 Fence 준비가 성공한 Request를 장치에 제출하고, 대기 시간이 만료되어 취소된 Request는 장치에 제출하지 않고 완료합니다.

정상 동작의 순서는 다음과 같습니다.

1. 앱이 fd로 Fence를 만듭니다.
2. 버퍼를 Request에 등록하면 Fence가 버퍼로 옮겨집니다.
3. 앱이 Request를 카메라의 큐에 넣습니다.
4. Fence에 신호가 오면 라이브러리가 Fence를 닫습니다.
5. 모든 Fence에 신호가 오면 Request를 큐 순서에 따라 장치에 제출합니다.
6. 처리가 끝나면 앱은 Request 완료 콜백(미리 등록해 두면 상태가 바뀔 때 호출되는 함수)을 받습니다.

## 버퍼 등록 검사와 조건부 이동

`Request::addBuffer()`는 스트림에 버퍼를 연결할 때 Fence도 함께 받을 수 있습니다. 반환값 0은 등록 성공을, 음수는 거절을 뜻합니다. Fence가 실제로 이동했는지는 유효성까지 확인해야 합니다.

### 검사와 등록의 순서

1. 스트림 포인터 `stream`이 null(아무 객체도 가리키지 않는 값)이면, 값이 올바르지 않다는 뜻의 오류 `-EINVAL`을 반환합니다.
2. 버퍼에 Fence가 남아 있으면, 이미 있는 항목 때문에 거절한다는 뜻의 오류 `-EEXIST`를 반환합니다.
3. Request가 스트림별 버퍼를 담는 `bufferMap_`에 같은 스트림이 이미 있으면 `-EEXIST`를 반환합니다.
4. 버퍼에 Request를 설정하고, 완료되지 않은 버퍼의 모음인 `pending_`에 넣습니다.
5. Fence가 null이 아니고 유효한 fd를 가지면 버퍼의 `setFence()` 함수로 Fence를 옮깁니다. 그 뒤 `0`을 반환합니다.

이전 작업의 Fence를 다시 기다리지 않도록 남은 Fence를 검사합니다. 등록을 거절하면 `bufferMap_`과 `pending_`, Fence는 그대로입니다. · [장치 큐의 별도 검사](#d19-dev-queue-index)

```
Stream이 null이면 EINVAL로 거절
Buffer에 Fence가 남았으면 EEXIST로 거절
같은 Stream이 등록돼 있으면 EEXIST로 거절
Buffer를 Request에 등록
Fence가 유효하면 Buffer로 이동
0 반환
```

### 소유권이 옮겨지는 조건

`std::unique_ptr`는 객체 하나를 단독으로 소유하는 C++ 스마트 포인터입니다. `addBuffer()`의 Fence 인자 타입은 `std::unique_ptr<Fence> &&`입니다. 여기에 넘길 때 쓰는 `std::move()`는 이동을 허용하는 형변환일 뿐이며, 그 자체로는 이동하지 않습니다.

실제 이동은 `setFence(std::move(fence))`를 호출할 때 일어납니다. `-EEXIST`를 반환하면 호출자의 `fence`는 호출 전 상태 그대로입니다. Fence를 갖고 있었다면 계속 소유하고, 비어 있었다면 그대로 비어 있습니다.

### addBuffer의 거절과 수락 경로

버퍼 등록 성공과 Fence 이동은 별도 조건입니다.

```mermaid
flowchart TB
  v1["Request · 입력 검사"]
  v2["Request · EINVAL 반환"]
  v3["Request · EEXIST 반환"]
  v4["Request · 버퍼 등록"]
  v5["FrameBuffer · Fence 소유와 0 반환"]
  v6["Request · 이동 없이 0 반환"]
  v1 -->|"스트림 없음"| v2
  v1 -->|"기존 항목 있음"| v3
  v1 -->|"검사 통과"| v4
  v4 -->|"isValid 참"| v5
  v4 -->|"Fence 없음 또는 무효"| v6
```

### 이동하지 않는 경우와 입력의 한계

호출 인자 자리에서 `std::make_unique<Fence>()`로 만든 임시 객체가 이동되지 않으면, 전체 식이 끝날 때 파괴되고 유효한 fd는 닫힙니다.

null이거나 무효인 Fence를 넘겨도 `0`을 받을 수 있습니다. 이때 버퍼는 Fence 감시 없이 처리됩니다.

주석은 `-EINVAL`을 버퍼가 유효한 스트림을 참조하지 않는 경우라고 적었지만, 구현은 `stream`이 null인 경우만 거릅니다. 버퍼 포인터 `buffer`의 null 검사는 없습니다.

Request는 버퍼의 포인터만 저장합니다. 따라서 호출자는 Request 완료 콜백까지 버퍼를 유지해야 합니다.

`setFence()`를 검사보다 앞으로 옮기면 실패한 호출에서도 호출자가 소유권을 잃습니다. Fence의 유효성을 확인하는 `isValid()` 조건을 바꾸면 `0`을 반환한 뒤의 소유자가 달라집니다.

## Fence 감시와 Request 타이머

`PipelineHandler`는 파이프라인 핸들러의 기반 클래스입니다. 이 클래스의 `queueRequest()`는 Request를 큐 `waitingRequests_`에 넣고 `prepare(300ms)`를 호출합니다. `prepare()`는 Request를 장치에 넘길 준비를 위해 Fence 대기를 설정합니다.

### 감시자와 타이머의 생성

1. `pending_`에서 Fence가 있는 버퍼마다 `EventNotifier`를 만듭니다. 이 객체는 fd에 읽기 이벤트가 생기면 알려 주는 감시자입니다.
2. 감시자가 없으면 준비 상태 `prepared_`를 켜고, 준비가 끝났음을 알리는 `prepared` 신호를 바로 내보냅니다. 이때 시간 값은 쓰이지 않습니다.
3. 감시자가 있고 시간 값이 `0ms`가 아니면, 정해 둔 시간이 지났을 때 알려 주는 `Timer`를 시작합니다.

`prepare()`는 신호를 기다리며 호출 스레드(작업을 순서대로 실행하는 흐름)를 막지 않고 반환합니다. 타이머를 생성자가 아닌 `prepare()`에서 만드는 이유는 파이프라인 핸들러 스레드에 묶기 위해서입니다.

```
Request를 Queue에 추가
Fence가 있는 Buffer마다 감시자 생성
감시자가 없으면 바로 준비 완료 알림
감시자가 있으면 300ms 타이머 시작
신호를 기다리지 않고 반환
```

### prepare의 감시 분기

타이머는 감시자가 있을 때에만 시작됩니다.

```mermaid
flowchart TB
  v1["PipelineHandler · prepare 호출"]
  v2["Request · prepared 즉시 발생"]
  v3["Request · 신호와 Timer 대기"]
  v1 -->|"Fence 없음"| v2
  v1 -->|"Fence 있음"| v3
```

`prepared` 신호는 `doQueueRequests()` 함수에 연결됩니다. 이 함수는 Request를 큐 순서대로 처리하며, 맨 앞 Request가 준비되지 않았으면 처리를 멈춥니다.

### 시간 제한의 범위

타이머는 Request 하나에 한 개이며, 일부 Fence에만 신호가 와도 다시 시작하지 않습니다. `300ms`는 Fence 대기에만 적용되고 장치 처리 시간에는 적용되지 않습니다.

`prepare()`에 `0ms`를 넘기면 타이머가 없습니다. 이 경우에는 Fence에 신호가 오거나 Request가 취소되기 전까지 대기합니다.

타이머를 만드는 위치를 옮길 때에는 실행 스레드를 함께 검토해야 합니다. 시간 값을 바꾸면 Fence 신호를 만드는 쪽과의 계약도 바뀝니다.

## 신호, 만료, 취소의 상태 변화

감시 중인 Request는 마지막 Fence에 신호가 오거나 타이머가 만료되면 `prepared` 신호를 내보냅니다.

### Fence에 신호가 도착한 경우

`notifierActivated()`는 감시자가 신호를 알렸을 때 해당 버퍼 하나를 처리합니다.

1. 버퍼의 `releaseFence()` 함수로 Fence를 꺼냅니다. 반환값을 버리므로 Fence가 파괴되고 fd가 닫힙니다.
2. 해당 감시자를 지웁니다.
3. 감시자가 남았으면 타이머를 유지한 채 반환합니다.
4. 마지막 신호이면 타이머를 지우고 `prepared`를 내보냅니다.

Fence 신호는 `pending_`의 버퍼 수를 줄이지 않습니다. 버퍼 완료는 `completeBuffer()` 함수가 따로 처리합니다.

### 시간이 만료된 경우

`timeout()`은 타이머가 만료되면 실행되는 함수입니다. 감시자를 지우고, Request를 취소하는 `cancel()`을 거쳐 `prepared`를 내보냅니다.

`cancel()`이 호출하는 `doCancelRequest()`는 `pending_`의 모든 버퍼를 취소하고, 버퍼마다 `bufferCompleted` 신호를 발생시킵니다. Fence 신호를 이미 받은 버퍼와 Fence가 없는 버퍼도 포함됩니다.

### Request 상태가 확정되는 시점

`cancel()`은 앞에서 설명한 버퍼 취소와 `bufferCompleted` 신호 발생을 바로 수행합니다. 그리고 Request에 취소 표시 `cancelled_`를 남긴 뒤 `pending_`, 감시자, 타이머를 비웁니다. 다만 Request의 완료 상태는 이 함수에서 확정하지 않습니다. 완료 상태는 다음 순서로 확정됩니다.

1. `doQueueRequests()`가 큐 순서에 따라 Request를 꺼냅니다.
2. Request 하나를 넘겨받는 `doQueueRequest()`는 취소 표시가 있으면 장치 제출 없이 `completeRequest()`를 호출합니다.
3. 이 과정에서 `Private::complete()` 함수가 Request 상태를 취소됨을 뜻하는 `RequestCancelled`로 설정합니다.

### <a id="d20-fig-dev-signal-cancel"></a>신호와 만료의 완료 경로

만료 처리와 Request 상태 확정은 서로 다른 시점일 수 있습니다.

만료 시 버퍼를 취소하고 prepared를 내보냅니다. 이후 취소된 Request의 큐 차례가 오면 장치 제출을 생략하고 `RequestCancelled`를 확정하므로 두 시점은 다를 수 있습니다.

```mermaid
flowchart TB
  v1["Request · Fence 감시"]
  v2["Request · Fence 닫기와 prepared"]
  v3["Request · 버퍼 취소와 prepared"]
  v4["PipelineHandler · RequestCancelled 확정"]
  v1 -->|"마지막 신호"| v2
  v1 -->|"만료"| v3
  v3 -->|"장치 제출 생략"| v4
```

### 취소 원인에 따른 Fence 잔존

캡처를 멈추는 `stop()` 함수도 대기 Request를 취소할 때 `releaseFence()`를 호출하지 않습니다. 그래서 신호가 없던 Fence는 버퍼에 남습니다.

반면 장치 제출에 실패해 취소된 Request는 Fence 대기를 이미 마친 상태입니다. 취소 상태만으로 Fence가 남았는지 판단하지 말고 `releaseFence()`의 반환값을 확인해야 합니다.

## <a id="d20-dev-release-reuse"></a>Fence 회수와 Request 재사용

회수는 버퍼에 남은 Fence를 앱이 꺼내 가져오는 일입니다. `FrameBuffer`의 `releaseFence()`는 Fence의 `std::unique_ptr`를 호출자에게 옮깁니다. 다시 호출하면 null을 반환합니다.

### 반환값과 fd의 소유

`UniqueFD`는 fd 하나를 단독으로 소유하고, 소멸할 때 닫는 객체입니다. Fence는 fd를 이 객체에 담아 보관합니다. 어떤 함수를 쓰는지에 따라 fd를 닫는 책임이 다음과 같이 달라집니다.

| 코드 | 결과 |
| --- | --- |
| `releaseFence()`의 반환값 보관 | 호출자가 Fence를 소유합니다. |
| `releaseFence()`의 반환값 버림 | Fence가 파괴되고 fd가 닫힙니다. |
| `Fence::release()` | `UniqueFD`를 반환하며, 그 객체가 사라질 때 fd가 닫힙니다. |
| `UniqueFD::release()` | 닫지 않고 정수 fd를 넘기므로 호출자가 닫아야 합니다. |
| `fd().get()` | 빌린 번호이므로 따로 닫으면 안 됩니다. |

회수는 Fence를 신호하는 일이 아닙니다. 앞선 작업이 버퍼 사용을 끝냈다는 보장도 없습니다. 다시 기다리려면 회수한 Fence를 새 등록에 넘길 수 있습니다.

`releaseFence()`에는 대기 중인 버퍼의 회수를 막는 검사가 없습니다. 감시 중인 fd가 닫히지 않도록 Request가 완료된 뒤에 호출해야 합니다.

### 재사용 방식

기본 `reuse()`는 완료된 Request의 버퍼 목록을 비웁니다. 보관해 둔 버퍼에 Fence가 남아 있으면 회수한 뒤 `addBuffer()`로 다시 등록합니다.

`ReuseBuffers`는 기존 버퍼를 다시 연결하고 남은 Fence를 다음 `prepare()`에서 감시합니다.

### 재사용 방식별 Fence 검사

`ReuseBuffers`는 `addBuffer()` 검사를 건너뜁니다. Fence를 사용할 때는 기본 `reuse()`를 선택하십시오.

```mermaid
flowchart TB
  v1["앱 · reuse 선택"]
  v2["앱 · 회수 뒤 addBuffer"]
  v3["Request · 검사 없이 버퍼 재투입"]
  v4["Request · 남은 Fence 재감시"]
  v1 -->|"버퍼 목록 비움"| v2
  v1 -->|"버퍼 목록 유지"| v3
  v3 -->|"Fence 잔존"| v4
```

### ReuseBuffers 사용의 제한

`ReuseBuffers` 뒤에는 같은 스트림의 버퍼가 이미 있습니다. 그래서 Fence를 회수한 뒤 `addBuffer()`를 호출해도 `-EEXIST`를 받습니다. 코드 주석도 Fence를 쓸 때에는 이 값을 쓰지 말라고 안내합니다.

`reuse()`에 Fence 해제를 추가하면 fd를 닫는 시점과 책임자가 바뀝니다.

## <a id="d20-dev-ownership-results"></a>결과별 Fence 소유자

Request가 취소되면 버퍼마다 마지막으로 끝난 단계를 확인합니다. 신호가 온 버퍼에서는 라이브러리가 Fence를 닫지만, 신호를 기다리다 만료된 버퍼에서는 앱이 회수해야 합니다. · [재제출 전 버퍼 연결 방식 선택](#d23-reuse-fence)

| 결과 | 코드 지점 | 소유자 | 닫기·회수 책임 |
| --- | --- | --- | --- |
| 유효한 Fence와 함께 등록 성공 | `addBuffer()`의 `setFence()` | 버퍼 | 라이브러리의 대기 처리로 넘어갑니다. |
| 등록 실패 | `addBuffer()`의 조기 반환 | 인자로 넘긴 객체 | 호출자가 정리합니다. 임시 객체는 자동으로 파괴됩니다. |
| 신호 | `notifierActivated()` | 없음 | 라이브러리가 `releaseFence()`로 꺼내 닫습니다. |
| 만료 | `timeout()` | 버퍼 | 앱이 회수합니다. |

Fence를 만들 때 파일 디스크립터의 소유권은 UniqueFD에서 Fence로 이동하고, 등록이 실패해도 원래 UniqueFD로 돌아가지 않습니다. 등록이 성공하고 Fence가 유효하면 Fence를 소유한 `std::unique_ptr`가 버퍼로 이동하며 Fence 객체 자체는 복사하거나 이동하지 않습니다.

## <a id="d20-dev-fence-test"></a>Fence 시험 코드의 검사 범위

`FenceTest`는 Fence 처리를 검사하는 시험 클래스입니다. Fence 대용으로 `eventfd` 두 개를 만듭니다. `eventfd`는 값을 쓰면 읽기 이벤트가 생기는 Linux의 fd입니다.

만료 시나리오는 다음 항목을 검사하도록 작성되어 있습니다.

- `addBuffer()`가 `0`을 반환합니다.
- 만료된 Request의 상태가 `RequestCancelled`입니다.
- `releaseFence()`가 유효한 Fence를 반환합니다.
- 회수한 fd 번호가 처음과 같습니다.

### 신호 시나리오가 도달하지 않는 분기

신호 시나리오는 의도한 경로를 지나지 않습니다. 원인은 두 시나리오에 쓰는 완료 번호에 있습니다. 완료 번호는 Request가 몇 번째로 완료되었는지를 1부터 센 값입니다.

시험은 버퍼 수를 `nbuffers_`에 담습니다. 만료를 검사할 완료 번호(`expiredRequestId_`)는 `nbuffers_`와 같고, 신호를 검사할 완료 번호(`signalledRequestId_`)는 그 두 배입니다.

Fence를 붙이는 코드는 Request를 다시 큐에 넣는 `requestRequeue()` 함수 안에 있습니다. 이 코드는 완료 번호가 `signalledRequestId_ - nbuffers_`일 때 Fence를 붙입니다. 이 값을 계산하면 `nbuffers_`이므로 `expiredRequestId_`와 같습니다.

그런데 시험의 Request 완료 콜백은 완료 번호가 `expiredRequestId_`이면 만료 검사를 하고 바로 함수를 끝냅니다. 이 번호에서는 `requestRequeue()`가 호출되지 않습니다. 따라서 Fence를 붙이는 조건이 맞는 순간에 그 조건을 확인하는 코드가 실행되지 않습니다.

결과적으로 두 번째 fd인 `eventFd2_`는 Fence로 옮겨지지 않고, 시험의 타이머는 그 fd에 값을 쓰기만 합니다. 그래서 신호 처리를 고친 뒤 이 시험이 통과해도 수정한 경로가 검증되었다고 보기는 어렵습니다.

신호 처리를 수정할 때에는 Fence를 붙이는 분기에 도달하는 시험과 완료 횟수를 확인하는 단언(기대한 조건이 맞는지 검사하는 코드)을 먼저 보강해야 합니다.

### 그 밖의 검사 한계

`requestRequeue()`는 `addBuffer()`와 `queueRequest()`의 반환값을 확인하지 않습니다.

시험의 반복문은 시간 제한으로 끝나도 완료 횟수를 확인하지 않습니다. 그러므로 통과 결과만으로 만료 검사가 수행되었다고 볼 수 없습니다.

등록 실패, 임시 객체, 일부 Fence에만 신호가 온 경우, 정지에 따른 취소, 재등록, `ReuseBuffers`는 검사하지 않습니다.

## Fence 처리 변경의 영향과 회귀 시험

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 책임을 나눈 효과 | 신호가 도착한 Fence는 라이브러리가 닫고 만료까지 신호가 없는 Fence는 버퍼에 남으므로, 닫기 오류와 회수 누락을 경로별로 나누어 점검할 수 있습니다. |
| 처음 열 코드 | `notifierActivated()`에서 Fence를 닫고 감시자를 지우는 순서를 먼저 확인한 다음, `FenceTest`의 Fence 부착 조건을 살펴봅니다. |
| 변경 예시 | 신호 처리를 바꾸기 전에 시험이 Fence 부착 분기에 도달하도록 조건을 고치고, `addBuffer()`와 `queueRequest()`의 반환값 및 완료 횟수를 확인하는 단언을 추가합니다. |
| 영향 범위 | 마지막 신호를 판단하는 방식을 바꾸면 타이머 해제와 `prepared` 신호의 시점이 달라져, 큐에서 뒤에 있는 Request의 처리에도 영향을 줄 수 있습니다. |
| 회귀 시험 | 두 버퍼 중 하나의 Fence만 신호하는 시험을 추가해, 요청이 `RequestCancelled`가 되고 완료 뒤 `releaseFence()`가 신호된 버퍼에서는 null, 다른 버퍼에서는 남은 Fence를 반환하는지 확인하기를 제안합니다. |

[Fence 시험 코드의 검사 범위](#d20-dev-fence-test)

[Android 요청과 결과](#doc-26)

<a id="doc-21"></a>

For Developers

# Request 제출과 완료

검토용 문서

앱이 A와 B를 차례로 제출했는데 B의 영상이 먼저 준비될 수 있습니다. 그래도 Request 완료 신호는 A를 건너뛰어 B부터 발신되지 않습니다.

Request는 스트림별 버퍼와 촬영 설정을 묶은 작업 단위입니다. `PipelineHandler::queueRequest()`가 접수한 요청을 대기열에 넣습니다. 앞선 요청이 아직 준비되지 않았거나 장치에 넘긴 요청 수가 한도에 이르면 다음 요청이 준비돼도 기다립니다.

`Camera::queueRequest()`가 0을 반환하면 접수된 것입니다. Fence는 버퍼의 이전 사용이 끝났음을 알리는 신호입니다. `doQueueRequests()`는 이 신호 등 준비 조건을 만족한 선두 요청부터 `queueRequestDevice()`로 전달합니다.

`completeBuffer()`는 버퍼가 끝날 때마다 알립니다. 마지막 버퍼가 끝나도 요청이 자동으로 완료되지는 않습니다. 핸들러가 `completeRequest()`를 호출하면 큐 앞에서부터 상태가 확정된 요청을 순서대로 알립니다. 따라서 B의 버퍼 완료를 먼저 알려도 요청 완료는 A 다음에 알립니다.

장치 처리와 순서 관리를 나누었으므로 핸들러마다 완료 시점이 달라도 앱은 일정한 신호 발신 순서를 따를 수 있습니다. 다만 서로 다른 스레드의 콜백 실행 순서까지 보장되지는 않습니다.

[UVC의 한 프레임 Request와 완료 · Request](#d1-fig-frame) · [B가 먼저 끝난 경우의 신호 발신](#d21-fig-developers-order)

[Request 처리와 복구](#doc-8)

## Request에 담긴 버퍼와 접수 조건

같은 카메라에서 버퍼 하나씩을 담은 A와 B를 순서대로 접수한 경우를 따라가겠습니다.

Request는 스트림별 버퍼와 촬영 설정인 제어를 묶고 결과 정보인 메타데이터를 보유합니다. 설정 목록인 ControlList에는 카메라가 지원하는 제어만 넣어야 하며 지원하지 않는 항목을 추가하면 동작이 정의되지 않습니다.

- `Camera::queueRequest`는 아래 순서로 검사하며, 하나라도 실패하면 즉시 오류를 반환합니다. 카메라 연결이 끊겼으면 `-ENODEV`를, 연결되어 있지만 `Running` 상태가 아니면 `-EACCES`를 반환합니다.
- 요청을 다른 카메라가 만들었다면 `-EXDEV`를, `Pending` 상태가 아니라면 `-EINVAL`을 반환합니다.
- 제어 목록의 `infoMap()`을 확인합니다. 이 카메라의 `controls()` 주소와 다르면 `-EINVAL`을 반환합니다.
- 버퍼가 없거나 비활성 스트림에 연결된 버퍼가 있으면 `-EINVAL`을 반환합니다.

## <a id="d21-order"></a>버퍼 완료와 순서대로 발신되는 Request 완료

접수 성공은 `Camera::queueRequest`가 0을 반환했다는 뜻이며 장치 등록이나 촬영 성공을 보장하지 않습니다. 아래 그림의 submit은 이 접수가 아니라 장치 제출을 뜻합니다.

일반적인 완료 경로에서 `PipelineHandler::completeBuffer`는 `bufferCompleted`를 보낸 뒤 버퍼를 미완료 집합에서 제거합니다. 같은 스레드에서 즉시 실행되는 콜백은 이때 버퍼가 아직 집합에 있고 Request도 `Pending`인 상태를 볼 수 있습니다. 반면 `PipelineHandler::cancelRequest`는 completeBuffer를 거치지 않습니다. 남은 버퍼를 하나씩 취소하면서 `bufferCompleted`를 보내고, 미완료 집합을 비운 뒤 `completeRequest`를 호출합니다.

마지막 버퍼가 끝나도 Request는 자동으로 완료되지 않습니다. `PipelineHandler::completeRequest`가 B의 상태를 먼저 확정해도 앞의 A가 `Pending`이면 B의 `requestCompleted`를 보내지 않고 기다립니다.

A의 상태도 확정되면 `completeRequest`는 큐 선두부터 A와 B의 신호를 보내고 기다리는 Request의 제출을 다시 시도합니다. 이는 신호를 보내는 순서이며, 서로 다른 스레드에서 실행되는 콜백의 순서나 화면 로그의 표시 순서를 보장하지 않습니다.

### <a id="d21-fig-developers-order"></a>B가 먼저 끝난 경우의 신호 발신

두 Request 모두 Fence 없이 장치에 제출된 경우입니다. B가 먼저 끝나 `completeRequest`가 B부터 호출돼도 큐 선두의 A가 끝나야 A와 B의 신호를 차례로 보냅니다. · [RkISP1에서 한 건이 완료되는 조건](#d29-why-request-remains)

```mermaid
flowchart TB
  v1["A · 장치 제출 (submit) · A를 먼저 장치에 전달합니다."]
  v2["B · 장치 제출 (submit) · B를 다음으로 장치에 전달합니다."]
  v1 --> v2
  v3["B · 처리 완료 · 버퍼를 알리고 상태를 확정하나 통지는 보류합니다."]
  v2 --> v3
  v4["A · 처리 완료 · 버퍼를 알리고 Request 상태를 확정합니다."]
  v3 --> v4
  v5["A · 완료 신호 발신 · A의 Request 완료 신호를 발신합니다."]
  v4 --> v5
  v6["B · 완료 신호 발신 · B의 Request 완료 신호를 발신합니다."]
  v5 --> v6
```

## <a id="d21-queue"></a>선두 Request의 준비와 제출 큐

접수된 Request 포인터는 `CameraManager` 스레드의 `PipelineHandler::queueRequest`로 전달됩니다. 앱은 완료 통지를 처리할 때까지 Request와 관련 버퍼가 유효하도록 수명을 관리해야 합니다.

`waitingRequests_`는 준비가 덜 되었거나 장치 Request 한도 때문에 기다리는 Request를 추적합니다. prepared 신호는 `PipelineHandler::doQueueRequests`에 연결되며 Fence가 없는 A와 B는 준비가 즉시 끝납니다.

앞 Request의 준비가 끝나지 않았거나 장치 Request 한도에 도달하면 제출이 멈춥니다. 뒤 Request가 준비되어도 같은 카메라의 큐 선두를 추월하지 못합니다.

장치에 Request를 제출하려고 시도하기 직전에 `Camera::Private`의 `queuedRequests_`에 Request가 추가됩니다. Request 상태가 확정되어도 앞선 Request가 `Pending`이면 완료 신호를 보낼 때까지 목록에 남아 장치 Request 한도에도 포함됩니다. 준비나 등록에 실패한 Request도 완료 처리를 위해 이 목록에 들어갈 수 있습니다.

### 접수된 Request가 제출에 이르는 길

```mermaid
flowchart TB
  v1["접수 · 접수 예약 · Camera::queueRequest가 검사 후 처리 호출을 예약합니다."]
  v2["준비 · 큐 진입 · PipelineHandler::queueRequest가 A를 큐에 넣고 준비합니다."]
  v1 --> v2
  v3["신호 · 준비 완료 · prepared 신호가 제출 처리를 깨웁니다."]
  v2 --> v3
  v4["제출 · 장치 전달 · doQueueRequests가 선두 A를 꺼내 장치 등록을 시도합니다."]
  v3 --> v4
```

## <a id="d21-uvc"></a>UVC 버퍼 등록과 오류 전파

공통 파이프라인의 기본 장치 Request 한도는 32이고 UVC도 이 값을 사용합니다. UVC의 기본 버퍼 수 4는 별도 자원입니다. 시작할 때 설정된 버퍼 수를 기준으로 V4L2 버퍼를 가져올 준비를 하므로, 이 한도가 실제 장치에 Request 32개를 등록할 수 있다는 뜻은 아닙니다.

`PipelineHandlerUVC::queueRequestDevice`는 스트림 버퍼를 찾고 제어를 처리한 뒤 `V4L2VideoDevice::queueBuffer`를 호출합니다.

빈 V4L2 캐시 슬롯이 없거나 제어 처리 또는 VIDIOC_QBUF가 실패하면 오류가 UVC를 거쳐 공통 파이프라인으로 반환됩니다.

이미 상위 접수가 성공한 뒤 등록에 실패하면 공통 코드가 cancelRequest를 호출해 남은 버퍼를 취소하고 완료를 처리합니다. 처음부터 `Camera::queueRequest`가 거절한 Request와 다르며 앞 Request가 `Pending`이면 Request 완료 신호 발신은 기다립니다.

UVC는 `video_`의 `bufferReady` 신호를 `UVCCameraData::imageBufferReady`에 연결합니다. 정상 버퍼 준비 경로에서는 `V4L2VideoDevice::bufferAvailable`이 버퍼를 꺼내 이 신호를 발신합니다.

`imageBufferReady`는 버퍼의 timestamp를 `SensorTimestamp`에 기록하고 completeBuffer와 `completeRequest`를 순서대로 호출합니다.

### UVC 장치 등록의 두 결과

```mermaid
flowchart TB
  v1["시도 · 버퍼 등록 시도 · UVC가 버퍼와 제어를 확인하고 queueBuffer로 등록을 시도합니다."]
  v2["성공 · 장치 등록 성공 · VIDIOC_QBUF가 성공하면 장치가 버퍼를 보유하고 완료를 기다립니다."]
  v1 --> v2
  v3["실패 · 오류 전파와 취소 · 슬롯 확보나 VIDIOC_QBUF가 실패하면 오류가 공통 파이프라인에 반환됩니다. 남은 버퍼를 취소하고 Request를 완료 처리합니다. 앞선 Request가 Pending이면 완료 신호 발신은 기다립니다."]
  v1 --> v3
```

## Request 상태와 프레임 유효성의 구분

RequestComplete는 Request 처리가 끝났다는 상태이며 이미지 데이터가 유효하다는 보장은 아닙니다. 취소된 버퍼가 있으면 Request는 `RequestCancelled`가 되므로 Request 상태와 `FrameMetadata`의 상태를 각각 확인해야 합니다.

`FrameMetadata::FrameSuccess`는 유효한 프레임을 뜻합니다. FrameError에서는 데이터가 손상되거나 유효하지 않을 수 있고 sequence와 timestamp만 유효하며, `FrameCancelled`에서는 status를 제외한 필드가 유효하지 않습니다.

FrameStartup은 캡처에 성공했지만 영상 품질이 사용에 적합하지 않은 상태입니다. UVC의 `imageBufferReady`는 상태를 분기하지 않고 timestamp를 복사하므로 `FrameCancelled`의 timestamp를 유효한 `SensorTimestamp`로 취급하면 안 됩니다.

등록 실패 시 공통 취소 경로는 남은 버퍼를 취소하고 `bufferCompleted`를 직접 발신한 뒤 Request를 완료합니다.

이와 달리 UVC의 `stopDevice`가 호출한 `streamOff`에서 VIDIOC_STREAMOFF가 성공하면, `streamOff`는 아직 장치에 등록된 버퍼를 취소합니다. 그리고 `bufferReady`를 발신해 버퍼를 `imageBufferReady`로 전달합니다. 이때 completeBuffer는 취소된 버퍼를 Request에 반영합니다.

## 발신 지점 로그와 회귀 시험 기준

`Request::sequence`는 공통 코드가 장치 제출을 시도하기 직전에 부여하는 Request 추적 번호입니다. cookie는 앱이 정하는 식별 값이고 `FrameMetadata::sequence`는 스트림의 프레임 번호이므로 서로 같은 번호로 가정하지 마세요.

완료 신호는 `CameraManager` 스레드에서 보냅니다. 객체 슬롯의 기본 연결은 같은 스레드에서는 동기식이고 다른 스레드에서는 수신 객체의 이벤트 루프에서 비동기식입니다. 직접 연결이나 일반 함수 연결도 실제 연결 방식을 확인해야 합니다.

진단을 추가한다면 발신 지점과 콜백 지점에서 각각 사건 종류, cookie, Request 순번, 스레드와 관찰 시각을 기록하세요.

비동기 전달에 쓰이는 포인터는 수신할 때까지 유효해야 합니다. `CameraManager` 스레드의 콜백은 오래 막지 않아야 합니다. `completeRequest`가 반환된 뒤에는 파이프라인이 해당 Request에 접근하면 안 됩니다.

회귀 시험에서 A와 B를 그림의 가정대로 제어해 B의 버퍼와 상태가 먼저 끝나고 `requestCompleted`가 A 다음 B로 발신되면 통과입니다.

발신 지점을 관찰하지 않고 화면 로그만 비교했거나 UVC에서 역순 완료를 재현하지 못했다면 해당 실장치 확인은 보류합니다. 버퍼와 Fence의 앞선 맥락은 7장과 8장을 확인하세요.

[버퍼 처리](#doc-19) · [Fence 소유권과 회수](#doc-20)

[제어 적용 지연](#doc-28)

[ISP 완료 조건](#doc-29)

[cam 호출과 파일 저장](#doc-22)

[GStreamer 재협상](#doc-31)

[Android 요청과 결과](#doc-26)

[설정과 지연 측정](#doc-14)

<a id="doc-22"></a>

For Developers

# cam의 촬영 완료와 파일 저장

검토용 문서

cam으로 한 장을 찍고 완료 줄까지 봤는데 저장하려던 폴더가 비어 있을 수 있습니다. 완료 줄은 Request 처리를 알릴 뿐이며 파일 저장의 성공까지 알려 주지는 않으므로, 오류 출력과 실제 파일을 따로 확인해야 합니다.

[설정과 Request 객체의 참조와 수명](#d1-fig-objects) · [cam 세션의 준비와 정상 종료 순서](#d22-fig-developers-app-call-order)

## 앱의 호출 순서

처음 열 코드는 CameraSession입니다. 생성자가 카메라를 고른 뒤 acquire, generateConfiguration, validate를 수행하고, `CameraSession::start`가 설정 적용부터 Request 등록까지 이어 갑니다. `Camera::start`가 실패하면 싱크를 멈추고, 최초 `queueRequest`가 실패하면 카메라와 싱크를 모두 멈춥니다.

정상 촬영에서는 완료된 Request를 이벤트 루프의 processRequest가 처리합니다. 취소된 Request는 requestComplete가 무시합니다. 촬영 한도에 도달하면 다시 등록하지 않고 captureDone을 보냅니다. 정상 종료에서는 `Camera::stop`과 자원 정리를 마친 뒤 run이 반환하면서 세션 소멸자가 `Camera::release`를 호출해 카메라를 해제하고, 그다음에 `CameraManager::stop`을 호출합니다. 다만 여러 카메라 중 뒤의 세션이 시작에 실패하면 바로 반환하므로, 아래 종료 순서가 모든 실패 경로에 적용되지는 않습니다.

카메라 하나가 정상적으로 시작하고 종료하는 경우입니다.

### <a id="d22-fig-developers-app-call-order"></a>cam 세션의 준비와 정상 종료 순서

```mermaid
flowchart TB
  v1["구성 · 카메라 선택과 설정 검증 · CameraManager::start 뒤에 세션을 만들고 카메라를 점유합니다."]
  v2["준비 · 설정 적용과 자원 생성 · configure 뒤에 싱크를 설정하고 버퍼를 할당해 Request에 연결합니다."]
  v1 --> v2
  v3["시작 · 싱크와 카메라의 시작 · 싱크 start, Camera::start, queueRequest 순으로 호출합니다."]
  v2 --> v3
  v4["종료 · 촬영 정지와 자원 정리 · Camera::stop 뒤에 싱크, Request, 할당기를 차례로 정리합니다."]
  v3 --> v4
  v5["마감 · 카메라 관리자의 정지 · 세션 소멸자가 Camera::release를 호출한 뒤 마지막으로 CameraManager::stop을 호출합니다."]
  v4 --> v5
```

## 싱크의 버퍼 보유와 반환

싱크는 완료된 프레임을 화면이나 파일로 소비하는 객체입니다. processRequest가 `true`를 반환하면 cam은 한도가 남은 경우 곧바로 reuse의 `ReuseBuffers` 옵션으로 Request를 되살려 다시 등록합니다. `false`를 반환하면 싱크가 requestProcessed를 보낼 때까지 Request와 그 버퍼를 보유하며, 신호를 받은 sinkRelease가 다시 등록합니다.

FileSink는 쓰기를 마친 뒤 항상 `true`를 반환합니다. KMSSink는 다음 화면 완료 때 이전에 표시하던 Request를 돌려주며, 이미 대기 중인 화면이 있으면 새 Request를 보유하지 않고 `true`를 반환합니다. `KMSSink::stop`은 보유 객체를 정리하지만 requestProcessed를 보내지는 않습니다.

KMSSink가 화면 표시를 위해 Request를 받아들인 경우입니다.

### 화면 싱크의 Request 보유와 반환

```mermaid
flowchart TB
  v1["접수 · 화면 표시 요청 · processRequest가 false를 반환해 싱크가 Request를 보유합니다."]
  v2["표시 · 화면 적용 완료 · 해당 Request는 현재 화면의 버퍼로 남습니다."]
  v1 --> v2
  v3["교체 · 다음 화면의 완료 · 싱크가 이전 Request에 대해 requestProcessed를 보냅니다."]
  v2 --> v3
  v4["반환 · Request의 재등록 · 한도가 남아 있으면 sinkRelease를 거쳐 카메라에 다시 등록됩니다."]
  v3 --> v4
```

## 파일 출력의 준비 실패

setFilePattern이 오류를 반환하는 경우는 TIFF 지원 없이 빌드한 cam에 DNG 출력을 지정한 때입니다. 이때는 `CameraSession::start`가 중단되고 cam이 실패로 종료합니다.

이 단계는 폴더의 존재와 쓰기 권한을 검사하지 않습니다. 따라서 없는 폴더를 지정해도 촬영은 시작되고, 파일을 열 때 비로소 실패합니다. 버퍼를 읽기 위한 mapBuffer에는 반환값이 없으며 매핑 결과는 assert로 확인합니다.

## Request 완료 뒤의 쓰기 실패

FileSink의 writeBuffer는 반환값이 없는 함수입니다. 열기나 쓰기가 실패하면 표준 오류에 메시지를 남기지만, processRequest는 여전히 `true`를 반환합니다. 완료 줄, 촬영 횟수, 재등록, 종료 코드에는 이 실패가 반영되지 않으므로 종료 코드가 0이어도 파일이 없을 수 있습니다.

바이너리 출력에서 쓰기 오류나 부분 쓰기가 생기면 남은 플레인을 쓰지 않으며, 이미 만든 부분 파일도 지우지 않습니다. close의 결과는 확인하지 않습니다. bytesused가 매핑 크기보다 크면 경고를 내고 매핑 크기까지만 씁니다.

| 확인한 현상 | 먼저 볼 지점 |
| --- | --- |
| 파일이 없음 | `--file` 지정 여부, 실행 위치, failed to open file 메시지 |
| 파일이 작음 | write error 또는 payload size 메시지 |
| DNG나 PPM이 없음 | failed to write로 시작하는 메시지 |

## # 이름 규칙과 파일 열기

`--file`에 이름을 주지 않으면 frame-#.bin을 쓰고, 이름이 /로 끝나면 이 기본 이름을 덧붙입니다. 첫 번째 # 하나는 카메라와 스트림 이름, 6자리 이상의 순번으로 바뀝니다. 예를 들어 첫 카메라의 첫 스트림에서 순번이 0이면 frame-cam0-stream0-000000.bin이 됩니다.

도움말은 파일 이름의 #를 설명하지만 코드는 경로 전체에서 첫 #를 찾습니다. 폴더 이름에 #가 있으면 그곳이 바뀌어 의도한 폴더를 열지 못할 수 있습니다.

| 바이너리 출력 이름 | 파일을 여는 방식 |
| --- | --- |
| # 있음 | 같은 이름의 기존 내용을 비우고 다시 씀 |
| # 없음 | 기존 파일 뒤에 이어 씀 |

[통합 언어·버전과 저장 시험](#d3-vendor-save-test) · [카메라 발견](#doc-11) · [스트림 후보와 경로](#doc-16) · [버퍼 할당과 등록](#doc-19) · [Request 제출과 완료](#doc-21) · [Request 취소와 재사용](#doc-23)

<a id="doc-23"></a>

For Developers

# Request 취소와 재사용

검토용 문서

Request 하나는 촬영 한 건을 나타냅니다. 중지할 때 일부 Request는 이미 장치로 넘어가고 다른 Request는 차례를 기다릴 수 있습니다. 장치별 처리를 맡는 파이프라인 핸들러에서는 장치별 코드가 장치에 넘긴 Request를 완료해야 합니다. 그다음 공통 코드가 대기 중인 Request를 취소합니다.

Fence는 버퍼의 이전 사용이 끝났는지 알려 주는 신호입니다. 요청이 취소돼도 신호가 오지 않은 Fence는 버퍼에 남을 수 있습니다. 따라서 완료 통지만 보고 다시 제출하면 실패할 수 있습니다.

`PipelineHandler::stop()`은 아직 제출하지 않은 Request를 별도 큐로 옮긴 뒤 `stopDevice()`를 호출합니다. 장치에 넘긴 Request는 장치별 코드가 완료해야 합니다. 그다음 공통 코드가 대기 중인 Request를 순서대로 취소하므로 앞선 장치 Request부터 정리할 수 있습니다. 이는 중지 코드가 지켜야 할 순서입니다. UVC에서 `streamOff`가 실패하면 장치의 취소 통지가 오지 않을 수 있습니다. 그때는 장치가 멈추고 버퍼 사용이 끝났는지 확인할 때까지 해당 요청과 버퍼를 재사용하지 않습니다.

Request를 다시 사용할 때는 `Request::reuse()`로 상태를 초기화합니다. 이때 설정과 결과는 비워집니다.

`ReuseBuffers`로 버퍼를 유지해도 Fence는 남을 수 있습니다. Request 완료 뒤 버퍼별로 회수와 사용 종료를 확인하고 카메라가 다시 실행 중일 때 제출하십시오.

[UVC의 한 프레임 Request와 완료 · Request](#d1-fig-frame) · [공통 중지 함수의 정리 순서](#d23-fig-developers-stop)

[Request 처리와 복구](#doc-8)

## 중지와 재시작의 카메라 상태 전이

`Camera::stop()`은 카메라가 실행 중이 아니면 바로 0을 반환합니다. 실행 중이라도 접근 검사에 실패하면 상태를 바꾸지 않고 오류 코드를 반환합니다. 검사를 통과하면 상태를 CameraStopping으로 바꾸고 `PipelineHandler::stop()`이 끝날 때까지 기다립니다. 그 뒤 상태를 CameraConfigured로 바꾸고 0을 반환합니다.

start 함수는 설정을 완료한 상태에서만 진행합니다. 파이프라인 시작에 성공해야 상태를 CameraRunning으로 바꿉니다. 호출자는 start와 stop처럼 상태에 영향을 주는 함수가 서로 겹치지 않게 동기화해야 합니다.

| 단계 | 카메라 상태 | 새 Request 접수 |
| --- | --- | --- |
| 중지 전 | CameraRunning | 접수 검사 진행 |
| 중지 처리 | CameraStopping | 접근 오류 |
| 실행 중인 카메라의 중지 성공 | CameraConfigured | 접근 오류 |
| 시작 성공 | CameraRunning | 접수 검사 재개 |

## <a id="d23-stop"></a>장치 Request와 대기 Request의 취소 책임

`PipelineHandler` 클래스의 stop 함수는 `waitingRequests_`를 지역 큐와 맞바꾼 뒤 `stopDevice`를 호출합니다. 장치에 넘긴 Request는 `stopDevice`가 완료해야 하고, 지역 큐의 Request는 공통 코드가 cancel과 doQueueRequest를 차례로 호출해 정리합니다.

대기 중인 Request도 doQueueRequest에서 순번을 받아 `queuedRequests_`에 잠시 들어갑니다. 취소 표시가 있으므로 queueRequestDevice를 호출하지 않고 `completeRequest`에서 완료 처리합니다.

### <a id="d23-fig-developers-stop"></a>공통 중지 함수의 정리 순서

완료 처리 중에 대기 Request를 장치에 다시 넣지 않도록 막고, 앞서 장치에 넣은 Request부터 끝내기 위해서입니다. 이 순서는 `stopDevice` 함수가 장치 쪽 Request를 모두 완료한다는 조건에서 유지됩니다.

```mermaid
flowchart TB
  v1["진입 · 큐 분리 · 완료 처리가 다시 제출하지 못하도록 대기 Request를 지역 큐로 옮깁니다."]
  v2["장치 · stopDevice 호출 · 장치에 넘긴 Request를 장치별 구현이 먼저 완료합니다."]
  v1 --> v2
  v3["대기 · 남은 Request의 순차 취소 · 지역 큐의 순서대로 cancel과 doQueueRequest를 호출합니다."]
  v2 --> v3
  v4["종료 · 빈 큐 검사 · 두 Request 큐가 비었는지 검사하고 Request 순번을 0으로 돌립니다."]
  v3 --> v4
```

## 완료 통지와 지연 콜백의 처리 시점

`completeRequest` 함수는 선두 Request가 끝났을 때만 `queuedRequests_`에서 꺼내 통지합니다. 중지 중 같은 실행 흐름에서 직접 호출된 콜백이 Request를 초기화해 `queueRequest`를 부르면, 카메라 상태가 실행 중이 아니어서 `-EACCES`를 받습니다.

다른 스레드의 슬롯이나 앱 작업 큐는 `stop()`이 반환한 뒤에도 실행될 수 있습니다. 재시작 직후의 재제출을 조사할 때는 작업을 예약한 촬영 회차와 실행한 회차를 대조하십시오. 두 회차가 다르면 이전 작업을 버리고 그 Request를 재제출하지 않습니다. · [촬영 회차를 대조하는 시험](#d8-repeat-verdict)

UVC에서는 `stopDevice`가 호출한 `streamOff`가 성공하면 취소된 버퍼가 `imageBufferReady`를 거쳐 처리되고 Request가 완료됩니다.

`streamOff`가 실패하면 이 취소 통지가 발생하지 않는데도 반환값을 확인하지 않고 releaseBuffers를 호출하며, 남은 Request는 빈 큐 검사에 걸릴 수 있습니다. 완료가 확인되지 않은 요청과 버퍼는 재사용하지 않습니다. 장치가 멈췄고 해당 버퍼를 더 이상 사용하지 않는지 확인한 뒤에만 복구를 진행합니다.

## <a id="d23-reuse-fence"></a>두 재사용 방식과 남은 Fence

Request가 완료된 뒤 reuse 함수를 호출하면 Request 상태가 `Pending`으로 돌아가고 controls와 메타데이터가 비워집니다. 결과 값을 먼저 옮기고 필요한 설정은 다시 넣어야 합니다. 처리 중인 Request를 reuse 함수가 거절해 줄 것이라고 기대하면 안 됩니다.

`ReuseBuffers`를 지정하면 기존 버퍼를 다시 연결하고, 기본 방식에서는 연결을 비우므로 `addBuffer`로 버퍼를 다시 연결해야 합니다. 두 방식 모두 버퍼의 Fence를 회수하지 않지만, 남은 Fence를 즉시 거절하는 검사는 `addBuffer`에만 있습니다.

중지로 감시자와 타이머가 사라져도 버퍼에는 Fence가 남을 수 있습니다. Request 완료 뒤 각 버퍼에서 `releaseFence()`로 남은 Fence를 넘겨받아 관리합니다. 회수는 소유권만 옮기므로 신호 등으로 앞선 작업이 끝났는지 확인한 뒤 재제출하십시오. · [등록·신호·만료별 회수 책임](#d20-dev-ownership-results)

다음 촬영에도 새 Fence가 필요하면 `ReuseBuffers` 대신 기본 방식을 쓰고 `addBuffer`로 버퍼와 Fence를 함께 등록합니다.

### ReuseBuffers 경로의 Fence 분기

```mermaid
flowchart TB
  v1["통지 후 · Request 상태 초기화 · reuse 함수가 같은 버퍼를 Request에 다시 연결합니다."]
  v2["미회수 · 이전 Fence의 재대기 · 재제출하면 prepare가 남은 Fence를 기다리며 신호가 없으면 시간 초과가 납니다."]
  v1 --> v2
  v3["회수 · 이전 Fence의 분리 · releaseFence로 분리하고 버퍼 사용 가능 조건을 확인한 뒤 제출합니다."]
  v1 --> v3
```

## <a id="d23-resubmit-failure"></a>즉시 거절과 접수 후 취소의 재제출 실패

Camera 클래스의 `queueRequest`는 상태, Request의 카메라, `Pending` 여부, controls, 버퍼와 스트림을 검사합니다. 이 검사에서 거절되면 해당 호출에 대한 완료 통지를 기다리지 말고 반환값을 처리해야 합니다.

0을 반환했다는 것은 파이프라인 호출을 비동기로 넘겼다는 뜻입니다. 이후 queueRequestDevice가 실패하면 cancelRequest가 취소와 `completeRequest`를 진행하며, 앞 Request가 끝나지 않았다면 통지는 뒤로 밀립니다.

다른 스레드에서 `queueRequest`와 stop을 겹쳐 부를 때의 메시지 도착 순서는 여기서 확인한 코드만으로 확정하지 않습니다. 앱은 재제출과 중지를 조정하고, 라이브러리의 내부 전달 순서를 추측해 회수 책임을 생략하지 않아야 합니다.

### 재제출 실패의 두 관측 경로

```mermaid
flowchart TB
  v1["호출 · 접수 검사 · queueRequest가 상태와 Request 내용을 검사합니다."]
  v2["즉시 · 호출 오류 반환 · 검사에 실패하면 음수 값을 반환하며 완료 통지 경로에 들어가지 않습니다."]
  v1 --> v2
  v3["접수 후 · 장치 등록 취소 · 0 반환 뒤 장치 등록에 실패하면 취소 상태의 Request 완료로 이어집니다."]
  v1 --> v3
```

## 중지 경로 변경의 회귀 점검

stop 함수를 바꿀 때는 장치 Request와 대기 Request를 함께 남긴 상태에서 통지 순서와 두 큐의 비움을 확인해 보세요. 완료 콜백의 즉시 재제출, 늦은 재제출, Fence가 남은 두 재사용 방식도 별도 사례로 시험해야 합니다.

UVC 정지 실패는 성공 경로 시험에 포함되지 않으므로 오류 주입 사례로 남겨 두세요. 시작에 실패한 뒤 상태와 버퍼 해제도 확인하세요. 다만 재시작에 성공했다고 해서 이전 Request가 자동으로 초기화되거나 다시 제출된다고 가정하지 마세요.

[큐 검사 순서와 인덱스 반환](#d19-dev-queue-index) · [Fence 회수와 Request 재사용](#d20-dev-release-reuse) · [UVC 버퍼 등록과 오류 전파](#d21-uvc) · [중지 직후의 회수 누락 판정](#d8-stop)

[파일별 제어 권한과 공유 풀](#doc-25)

[ISP 완료 조건](#doc-29)

[cam 호출과 파일 저장](#doc-22)

[GStreamer 재협상](#doc-31)

[GStreamer 샘플 수명](#doc-32)

[Android 요청과 결과](#doc-26)

[설정과 지연 측정](#doc-14)

<a id="doc-24"></a>

For Developers

# 재설정 실패 후의 Request 유효성

검토용 문서

Request는 각 출력 경로(Stream)에 촬영용 버퍼를 연결합니다. 직전 설정을 A, 새로 시도할 설정을 B라고 하겠습니다. A 설정으로 촬영한 뒤 B 설정을 적용하다 실패해도 A의 Request가 검사를 통과할 수 있습니다. Request가 접수됐다는 결과만으로 A 설정과 객체를 계속 안전하게 사용할 수 있다고 판단하면 안 됩니다.

`Camera::configure()`는 핸들러의 적용이 성공한 뒤 활성 스트림 목록을 교체합니다. `queueRequest()`는 카메라 상태, 소속, Request 상태와 설정 목록, 버퍼를 확인한 뒤 각 버퍼의 스트림 포인터가 활성 목록에 있는지 검사합니다.

다음은 장치가 어떻게 응답할지 가정하고 Camera의 검사만 따라가는 예입니다. 실제 장치와 통신하는 핸들러 대신 시험용 핸들러가 B 설정에는 오류를, 그 뒤의 시작 요청에는 성공을 반환한다고 가정합니다. 이 예로 확인할 수 있는 것은 A의 Request가 검사에 통과할 수 있다는 점까지입니다. **실제 장치에 이전 Request를 다시 제출해 시험하지 마십시오.**

핸들러 단계에서 설정이 실패하면 A의 스트림이 목록에 남을 수 있습니다. 따라서 `stop()` 뒤 B의 `configure()`가 실패했더라도 `start()`에 다시 성공하고 A의 Request를 다시 준비해 제출하면 검사를 통과할 수 있습니다.

이 검사가 비교하는 것은 스트림 포인터입니다. 포인터가 같아도 크기와 포맷은 달라질 수 있고, 장치에는 이미 B의 일부가 적용됐을 수 있습니다. 이전 객체를 실장치에 다시 제출하지 마십시오.

안전하게 재개하려면 사용할 설정의 `configure()`가 0을 반환한 뒤 그 설정의 스트림으로 버퍼와 Request를 새로 준비하십시오. `start()`까지 성공한 다음에 제출하십시오.

[설정과 Request 객체의 참조와 수명 · Camera](#d1-fig-objects) · [A의 Request가 만나는 검사 지점](#d24-fig-developers-validity)

[Request 처리와 복구](#doc-8)

## 그대로 제출한다는 말의 조건

Camera의 `stop()`이 끝난 뒤 B의 `configure()`가 파이프라인 핸들러에서 실패했다고 가정합니다. 파이프라인 핸들러는 장치 종류별 설정과 촬영을 담당하며, A에서 성공했던 Camera는 이 실패 뒤에도 `Configured` 상태로 남습니다.

`Configured` 상태는 `start()`를 호출할 때 상태 검사를 통과할 수 있다는 뜻일 뿐, 시작에 성공하거나 A의 장치 설정이 보존된다는 뜻은 아닙니다. 아래의 제출 분석은 코드가 어떻게 판단하는지 읽기 위한 가정이며, 실장치에서 이전 객체를 재사용하라는 절차가 아닙니다.

## queueRequest의 선행 검사 순서

`queueRequest()`는 `activeStreams_`를 가장 먼저 확인하지 않습니다. 그러므로 앞선 검사에서 반환한 오류만으로 A의 스트림이 남았는지 판단할 수 없습니다.

모든 선행 검사를 통과해 0을 반환하더라도 핸들러 스레드에 Request를 전달했다는 뜻입니다. 이후 장치 제출에 실패하면 Request는 취소될 수 있습니다.

### <a id="d24-fig-developers-validity"></a>A의 Request가 만나는 검사 지점

A를 중지한 뒤 `start()` 없이 Request를 제출하면 연결된 Camera는 상태 검사에서 `-EACCES`를 반환합니다. `start()`가 성공했더라도 완료되거나 취소된 Request를 `reuse()` 없이 제출하면 `Pending` 검사에서 `-EINVAL`을 반환합니다.

`reuse()`와 버퍼 구성까지 마쳐 나머지 조건을 모두 갖추면, 핸들러 실패 뒤 `activeStreams_`에 남은 A의 스트림 때문에 0을 반환하며 접수될 수 있습니다. 이 접수는 A의 객체가 유효하거나 안전하다는 보장이 아닙니다.

```mermaid
flowchart TB
  v1["상태 · 연결과 실행 확인 · 분리된 Camera는 -ENODEV, 실행 중이 아닌 Camera는 -EACCES를 반환합니다."]
  v2["소속 · 생성 Camera 확인 · 다른 Camera에서 만든 Request는 -EXDEV를 반환합니다."]
  v1 --> v2
  v3["Request · Pending과 controls 확인 · Pending이 아니거나 controls의 기준 맵이 다르면 -EINVAL을 반환합니다."]
  v2 --> v3
  v4["버퍼 · 버퍼 존재 확인 · 버퍼가 하나도 없으면 -EINVAL을 반환합니다."]
  v3 --> v4
  v5["흐름 · 스트림 주소 조회 · 스트림 포인터가 activeStreams_에 없으면 -EINVAL을 반환합니다."]
  v4 --> v5
```

## <a id="d24-configure-failures"></a>실패 지점에 따른 상태 변화

`configure()`는 상태 검사를 통과한 뒤 입력 설정의 스트림 포인터를 비우고 설정을 다시 검증합니다. 재검증 결과가 `Adjusted`여도 설정은 거절됩니다. 입력값이 조정되었을 수 있으므로 실패한 객체를 A의 정상 설정으로 간주하지 않습니다.

UVC는 `setFormat()`이 성공한 뒤에도 반환 포맷이 요청과 다르면 `-EINVAL`을 반환합니다. 이 함수에는 이전 포맷으로 되돌리는 처리가 없어 Camera가 보관한 A의 설정과 장치의 실제 포맷이 다를 수 있습니다. UVC는 USB 영상 장치 규격입니다.

핸들러가 성공했는데 스트림을 연결하지 않으면 LOG(Camera, Fatal)이 `std::abort()`까지 이어집니다. 코드 뒤에 적힌 목록 정리와 `-EINVAL` 반환은 이 실행에서 도달하지 않으며, ASSERT를 끄는 NDEBUG와 LOG(Fatal)은 같은 장치가 아닙니다.

| 실패 지점 | Camera 상태 | `activeStreams_` | 입력 설정과 결과 |
| --- | --- | --- | --- |
| 연결 또는 상태 검사 | 기존 상태 | 갱신 없음 | 포인터 초기화 전의 반환 |
| 재검증 | Acquired 또는 `Configured` | 갱신 없음 | 포인터 초기화와 값 조정 가능성 |
| 핸들러의 오류 | Acquired 또는 `Configured` | 갱신 없음 | 일부 값이나 포인터 변경 가능성 |
| 성공 뒤 스트림 누락 | 프로세스 종료 | 사후 관측 불가 | Fatal 로그 |

### configure 내부의 갱신 경계

```mermaid
flowchart TB
  v1["진입 · 상태 조건 확인 · Acquired 또는 Configured 상태의 연결된 Camera만 다음으로 진행합니다."]
  v2["초기화 · 스트림 포인터 제거 · 입력 설정의 스트림 연결을 nullptr로 바꿉니다."]
  v1 --> v2
  v3["검증 · 입력 설정 재검증 · Valid인 결과만 핸들러에 전달합니다."]
  v2 --> v3
  v4["적용 · 핸들러 설정 수행 · 0이 아닌 값은 그대로 호출자에게 반환합니다."]
  v3 --> v4
  v5["갱신 · 활성 목록 교체 · 성공한 핸들러의 스트림으로 목록과 설정을 채운 뒤 Configured로 바꿉니다."]
  v4 --> v5
```

## 객체 차이와 설정 차이의 비교

A와 B가 다른 스트림 객체라고 가정해도 B의 핸들러가 실패하면 B 객체가 `activeStreams_`에 새로 등록되지는 않습니다. B가 성공한 경우와 실패한 경우를 나누어야 A의 Request가 거절되는 이유를 바르게 읽을 수 있습니다.

같은 스트림 포인터가 B에서 다시 연결되면 소속 검사는 설정 변경을 구별하지 못합니다. 예를 들어 UVC 성공 경로는 같은 `stream_` 객체를 연결하지만, 이 사실은 A의 버퍼가 B의 크기와 포맷에 맞는다는 증거가 아닙니다.

| 가정 | A의 스트림 조회 | 해석 한계 |
| --- | --- | --- |
| 다른 객체의 B 설정 성공 | `-EINVAL` | 앞선 검사를 통과해야 함 |
| 다른 객체의 B 핸들러 실패 | 통과 가능 | 이전 목록의 잔존 |
| 같은 객체의 B 설정 성공 | 통과 가능 | 크기와 포맷 비교 없음 |
| 같은 객체의 B 핸들러 실패 | 통과 가능 | 실제 장치 설정의 불확실성 |

## <a id="d24-error-conversion"></a>호환 계층의 상태와 오류 변환

`S_FMT` 호출에 실패하면 새 설정이 성공하고 버퍼를 다시 할당하기 전까지 `QBUF`를 호출하지 마세요. 이 반례는 시험 대역에서만 확인합니다.

`V4L2Camera`의 `configure()`는 Camera를 호출하기 전에 내부 `config_`를 새 값으로 바꾸며, 호출이 실패해도 `config_`를 이전 값으로 복원하지 않습니다. UVC 핸들러가 실패하면 내부 설정의 스트림이 `nullptr`일 수 있습니다.

이전 버퍼가 할당된 상태에서 `QBUF`를 호출하면 `qbuf()`가 `addBuffer()`로 검사하기 전에 빈 버퍼 목록의 범위 밖을 읽어 프로세스가 비정상 종료할 수 있습니다.

V4L2CameraProxy는 `S_FMT`에서 `vcam_`의 `configure()` 오류를 모두 `-EINVAL`로 바꾸고 최종적으로 errno를 `EINVAL`로 설정합니다. 앞선 획득이나 포맷 확인의 오류는 다른 경로이므로 모든 `S_FMT`의 `EINVAL`을 같은 원인으로 분류하지 않습니다.

`streamOn()`에서는 `start()` 성공 뒤 대기 Request 제출이 중간에 실패해도 실행 표시가 남습니다. 다음 `STREAMON`이 0을 반환할 수 있으므로, 이 반환값을 모든 대기 Request가 접수되었다는 뜻으로 해석하지 않습니다.

| 호출 경계 | 변환 전 결과 | 앱에 전달되는 분류 |
| --- | --- | --- |
| `S_FMT`의 `configure()` | 음수 오류 | `EINVAL` |
| `STREAMON`의 `start()` 또는 제출 | `-EACCES` | `EBUSY` |
| `QBUF`의 제출 | `-EACCES` | `EBUSY` |
| `STREAMON` 또는 `QBUF`의 제출 | `-EXDEV` 또는 `-EINVAL` | 각각 EXDEV와 `EINVAL`로 유지 |
| `QBUF`의 `addBuffer()` | `-EEXIST` 등 `addBuffer()`가 반환한 음수 오류 | ENOMEM |

## 원인을 좁히는 코드 읽기

먼저 Camera의 `configure()` 반환값과 실패 지점을 확인하고, 다음으로 `queueRequest()`에서 처음 걸린 검사를 확인하시기 바랍니다.

libcamera API를 직접 호출할 때 `addBuffer()`가 `nullptr` 스트림을 거절한 `-EINVAL`은 `queueRequest()`의 스트림 조회에 도달한 결과가 아닙니다. V4L2 호환 경로의 `QBUF`는 이 거절에 도달하기 전에 빈 버퍼 목록에 접근할 수 있으므로 같은 방식으로 해석하지 않습니다.

수정한 코드는 새 `configure()`가 성공한 뒤 그 설정의 `stream()`으로 버퍼와 Request를 구성하는지 확인합니다.

[직접 추가한 설정의 검증과 configure 재검증](#d16-dev-configure-revalidation) · [구성 실패 후의 잔존 설정](#d18-dev-state-after-configure-failure) · [선두 Request의 준비와 제출 큐](#d21-queue) · [즉시 거절과 접수 후 취소의 재제출 실패](#d23-resubmit-failure) · [Request 재개를 허용하는 시점](#d8-validity)

[파일별 제어 권한과 공유 풀](#doc-25)

[GStreamer 재협상](#doc-31)

<a id="doc-25"></a>

For Developers

# 호환 계층의 파일별 버퍼 제어 권한과 공유 Request 풀

검토용 문서

호환 계층을 이용하면 기존 V4L2 앱이 libcamera로 촬영할 수 있습니다. Request 하나는 촬영 한 건을 나타냅니다. 같은 프로세스에서 같은 카메라를 열면 버퍼와 Request 풀을 공유합니다. 풀을 다룰 권한은 파일 객체별로 다릅니다.

파일 디스크립터(fd)는 열린 파일 객체를 가리키는 번호입니다. `dup`은 같은 객체를 가리키는 번호를 하나 더 만듭니다. 별도로 열면 새 객체가 생깁니다. 한 프로세스에서 카메라를 열어 A를 얻고 A를 `dup`한 뒤 같은 장치를 다시 열어 B를 얻는다고 가정합니다. 이때 fd는 셋이지만 파일 객체는 둘이고 버퍼와 Request 풀은 하나입니다.

[설정과 Request 객체의 참조와 수명](#d1-fig-objects) · [파일 객체와 참조 수의 변화](#d25-fig-developers-files-and-proxy)

## 세 fd와 공유 프록시

처음 열 함수는 `V4L2CompatManager::openat`입니다. 이 함수는 실제 장치를 열어 카메라 노드인지 확인합니다. 일치하면 실제 fd를 닫고 eventfd의 번호를 V4L2CameraFile에 연결한 뒤 eventfd를 반환합니다.

`V4L2CompatManager::dup`은 새 번호를 기존 파일 객체에 연결합니다. 같은 장치를 다시 `open`하면 별도 파일 객체가 생깁니다. 이 차이가 풀을 제어할 권한을 결정합니다.

책임은 네 클래스에 나뉩니다.

V4L2CompatManager는 fd를 파일 객체에 대응시키고, V4L2CameraFile은 우선순위와 `nonBlocking`처럼 열기마다 다른 값을 가집니다. V4L2CameraProxy, 줄여서 프록시는 V4L2 상태와 버퍼를 다룰 권한인 `owner_`를 관리합니다. `V4L2Camera`는 Camera와 Request 풀을 다룹니다.

`V4L2Camera`의 `requestPool_`은 Request 객체를 소유합니다. 같은 클래스의 `pendingRequests_`는 그중 제출을 기다리는 객체를 가리키는 포인터 목록이며 객체를 소유하지 않습니다. 파일마다 `owner_` 여부는 달라도 이 풀은 함께 씁니다.

완료를 통지할 때는 파일 객체에 저장한 처음의 eventfd 번호를 씁니다. 원본 파일 디스크립터를 닫고 복제본만 남기면 닫힌 번호로 읽고 쓰게 됩니다. 번호가 재사용되면 다른 파일에 접근할 위험도 있습니다. 이는 코드를 읽고 내린 판단이며 실행으로 재현하지는 않았습니다.

### <a id="d25-fig-developers-files-and-proxy"></a>파일 객체와 참조 수의 변화

```mermaid
flowchart TB
  v1["A 열기 · 첫 파일 객체 생성 · 프록시의 refcount_가 1이 되고 이때 V4L2Camera의 open이 카메라를 획득합니다."]
  v2["A 복제 · 같은 객체 공유 · 복제 fd는 A의 파일 객체를 가리키며 refcount_는 1 그대로입니다."]
  v1 --> v2
  v3["B 열기 · 별도 객체 생성 · B는 새 파일 객체와 eventfd를 가지며 같은 프록시의 refcount_가 2가 됩니다."]
  v2 --> v3
```

## <a id="d25-buffer-ownership"></a>파일 소유권의 획득과 해제

프록시가 `owner_`와 비교하는 값은 파일 객체의 주소입니다. A가 소유자라면 A를 복제한 fd도 통과합니다. 별도로 연 B에서 `QBUF`를 호출하면 색인 검사를 통과한 뒤 `EBUSY`가 반환됩니다. · [앱의 해제 순서와 오류 대응](#d10-release-and-errors)

acquire를 부르는 곳은 두 곳입니다. `V4L2CameraProxy::vidioc_s_fmt`은 우선순위를 확인한 뒤 포맷을 검사하기 전에 부릅니다. 그래서 포맷 설정이 실패해도 소유권이 남을 수 있습니다. `V4L2CameraProxy::vidioc_reqbufs`는 count가 0보다 클 때 할당과 배열 작성을 마친 뒤 부릅니다.

release는 count 0의 `REQBUFS`와 파일 객체가 소멸할 때의 `V4L2CameraProxy::close`에서 호출됩니다.

주석과 코드도 구분해서 읽어야 합니다. 헤더 주석은 소유자가 없으면 누구나 ioctl을 부를 수 있다고 설명합니다. 하지만 `QBUF`, `DQBUF`, `STREAMON`은 호출 파일이 소유자여야 합니다. 반면 `STREAMOFF`는 소유자가 없으면 통과할 수 있고, QUERYBUF와 MMAP은 소유권을 검사하지 않습니다.

우선순위 검사는 `S_FMT`, `REQBUFS`, `STREAMON`, `STREAMOFF`에 있습니다. 높은 우선순위의 다른 파일이 있으면 소유자도 이 호출에서 `EBUSY`를 받을 수 있습니다.

| 값 | 관리하는 것 | 바뀌거나 끝나는 시점 |
| --- | --- | --- |
| shared_ptr | 파일 객체의 수명 | fd 항목과 매핑 항목의 참조가 모두 사라질 때 소멸 |
| `refcount_` | 카메라를 연 파일 객체 수 | 파일 객체의 열기와 소멸 |
| `owner_` | 버퍼를 다룰 파일 객체 | acquire와 release |

## 색인으로 연결한 풀의 생성

`V4L2CameraProxy::vidioc_reqbufs`는 count가 0보다 큰 요청에서 기존 풀이 있으면 먼저 해제합니다. 이 경로는 실행 상태나 남은 매핑을 검사하지 않습니다. 이어서 `V4L2Camera::configure`를 호출하고, 조정된 count를 `bufferCount_`에 저장한 뒤 `V4L2Camera::allocBuffers`를 부릅니다.

`V4L2Camera::allocBuffers`는 버퍼를 할당하고 Camera의 createRequest에 0부터 색인을 cookie로 넘깁니다. 만든 Request는 `requestPool_`이 소유합니다. 이후 프록시가 같은 개수의 v4l2_buffer 항목을 만듭니다.

색인 2라면 Request 풀의 세 번째 항목, 할당기의 세 번째 버퍼, V4L2 상태 배열의 세 번째 항목이 서로 대응합니다.

이 설계는 할당된 버퍼 수가 count와 같다고 가정하지만, 실제로 일치하는지는 여기서 확인되지 않았습니다.

Request 생성이 중간에 실패하면 요청 풀만 비우고 ENOMEM을 냅니다. 이미 할당한 버퍼는 해제하지 않습니다. 응답 count는 0이지만 `bufferCount_`에는 이전에 저장한 개수가 남습니다. 뒤이은 QUERYBUF나 `QBUF`는 색인 검사를 통과해 빈 상태 배열의 범위 밖을 읽을 수 있습니다.

| 실패 지점 | 남는 상태 | 주의할 다음 호출 |
| --- | --- | --- |
| configure | 기존 풀은 해제되고 기존 소유권은 유지 | 새 설정과 할당이 성공했다고 가정하지 않기 |
| 버퍼 할당 | `bufferCount_`는 남고 상태 배열은 비어 있음 | QUERYBUF와 `QBUF`의 범위 밖 접근 위험 |
| Request 생성 | 위 상태에 더해 할당한 버퍼도 남음 | 실패 응답의 count 0만 보고 내부 초기화로 판단하지 않기 |

## 접수와 완료의 연결

`STREAMON` 전의 `QBUF`는 `V4L2Camera::qbuf`에서 Request에 버퍼를 붙여 `pendingRequests_`에 보관합니다. 실행 중의 `QBUF`는 바로 제출합니다.

완료 콜백인 `V4L2Camera::requestComplete`는 cookie의 색인과 결과를 저장한 뒤 대기 중인 앱에 알립니다.

블로킹 `DQBUF`는 기다리기 전에 `proxyMutex_`의 잠금을 풉니다. 잠금을 쥔 채 기다리면 같은 프록시에 대한 `STREAMOFF` 같은 호출이 들어올 수 없기 때문입니다. `DQBUF`는 깨어난 뒤 실행 상태를 다시 확인합니다. 논블로킹 파일에서는 완료된 작업이 없으면 `EAGAIN`을 받습니다.

`DQBUF`는 완료된 색인을 직접 고르지 않고 `currentBuf_`를 순서대로 돌립니다. 색인 0부터 접수하고 같은 순서로 완료한다는 가정에 기대는 구조입니다. 순서가 어긋나면 반환 색인과 실제 완료가 다를 수 있습니다.

### Request 결과가 앱에 닿는 경로

```mermaid
flowchart TB
  v1["접수 · 대기 목록 보관 · QBUF가 색인에 해당하는 Request에 버퍼를 붙여 pendingRequests_에 넣습니다."]
  v2["시작 · Camera에 제출 · streamOn이 Camera를 시작한 뒤 queueRequest를 호출합니다."]
  v1 --> v2
  v3["완료 · 결과 저장과 통지 · requestComplete가 결과 저장, eventfd 쓰기, reuse, 대기자 깨우기를 차례로 수행합니다."]
  v2 --> v3
  v4["회수 · 순환 색인 반환 · DQBUF가 결과를 상태 배열에 반영하고 currentBuf_의 항목을 돌려줍니다."]
  v3 --> v4
```

## 부분 제출 실패와 정지

**두 번째 제출만 실패한 경우**를 살펴봅니다. `pendingRequests_`는 제출을 기다리는 Request의 포인터 목록입니다. `V4L2Camera::streamOn`은 모든 제출이 성공한 뒤에야 이 목록을 비웁니다. 두 번째 제출에서 오류로 반환하면 이미 제출한 첫 Request의 포인터도 목록에 남습니다. Camera는 시작됐고 `isRunning_`은 참입니다.

그래서 `STREAMON`을 다시 불러 0을 받아도 남은 Request가 제출되거나 복구된 것은 아닙니다.

**실행 중 정지**

Request의 reuse는 Request를 다시 제출 대기 상태로 돌리며, 기본 설정에서는 붙은 버퍼도 떼어 냅니다. 실행 중 `STREAMOFF`는 대기 목록을 비우고 stop을 호출하지만, 취소 콜백은 통지와 reuse 없이 끝납니다. 따라서 취소된 Request에는 버퍼가 남아 같은 색인의 다음 `QBUF`가 ENOMEM으로 실패할 수 있습니다.

**시작 전 정지**

실행 중이 아닐 때 `STREAMOFF`를 호출하면 풀 전체에 reuse를 호출하지만 `pendingRequests_`는 비우지 않습니다. `STREAMON` 전에 `QBUF`, `STREAMOFF`, `QBUF`를 차례로 호출하거나 시작에 실패한 뒤 정지하고 다시 접수하면 같은 Request가 목록에 중복됩니다. count가 0인 `REQBUFS`는 `pendingRequests_` 목록을 비웁니다.

**정지 실패**

stop이 실패하면 `isRunning_`은 참으로 남고 대기자를 깨우는 단계에 가지 못합니다. 그래도 대기 목록과 프록시의 버퍼 플래그는 이미 지워집니다.

**정지 성공 후 재할당**

`STREAMOFF`가 성공해도 완료 목록 `completedBuffers_`, 대기 여부를 정하는 `bufferAvailableCount_`, eventfd 값은 비우지 않습니다. 완료 목록과 `bufferAvailableCount_`는 count 0의 `REQBUFS` 뒤에도 남습니다. 재시작이나 재할당 뒤 이전 완료가 새 상태 배열에 반영될 수 있고, 새 count가 더 작으면 범위 밖 접근이 생길 수 있습니다.

### 두 번째 접수 실패의 잔존 상태

```mermaid
flowchart TB
  v1["시작 · Camera 시작 성공 · isRunning_이 참이 됩니다."]
  v2["1번째 · 첫 제출 성공 · 첫 Request는 Camera에 전달됩니다."]
  v1 --> v2
  v3["2번째 · 제출 오류 반환 · 실행 상태와 대기 목록의 두 항목이 그대로 남습니다."]
  v2 --> v3
  v4["재호출 · 성공처럼 보이는 응답 · STREAMON은 0을 반환하지만 남은 Request를 제출하지 않습니다."]
  v3 --> v4
  v5["정지 · 실행 상태 정리 · STREAMOFF가 대기 목록을 비우고 stop을 호출하며 결과 확인이 필요합니다."]
  v4 --> v5
```

## 두 해제 경로와 변경 점검

count 0의 `REQBUFS`는 매핑이 남았거나 실행 중이면 `EBUSY`입니다. 통과하면 대기 목록, 요청 풀, 버퍼를 정리하고 프록시의 개수와 배열을 비운 뒤 소유권을 놓습니다.

close는 다릅니다. dup이나 매핑의 참조가 남으면 파일 객체가 아직 소멸하지 않습니다. 소유 파일이 소멸해도 다른 파일이 있으면 풀과 스트림은 유지됩니다.

마지막 파일 정리에서는 stop을 부르지 않고 요청 풀과 할당기를 지운 뒤 Camera를 release합니다. 대기 목록, `isRunning_`, 완료 기록, 프록시의 개수와 배열은 남습니다.

실행 중에 닫았다가 다시 열면 `STREAMON`이 시작 없이 0을 반환하고 count 0의 `REQBUFS`가 `EBUSY`가 될 수 있습니다. 실행 중의 release가 성공한다고 가정할 수도 없습니다. 대기 항목이 해제된 Request를 가리킬 수 있으므로 정상 종료를 close에만 맡기면 안 됩니다.

처음 열기의 획득 실패도 살펴야 합니다. 파일 생성자가 프록시 open의 반환값을 버려 앱의 open은 성공할 수 있습니다. 이 파일을 닫으면 부호 없는 정수인 `refcount_`가 0에서 줄어 최댓값이 되고, 바로 다음 open은 카메라 획득을 건너뜁니다.

이 닫기와 다시 열기의 오류 경로는 실기기 대신 시험 대역에 실패를 주입해 확인해 주세요.

관리자 map의 동시 접근과 `isRunning_`의 잠금 없는 읽기에 대한 안전성도 보장된 것으로 보지 않습니다.

| 변경 지점 | 함께 추적할 부분 | 회귀 시험 |
| --- | --- | --- |
| 파일 열기 | 프록시 open의 반환값, fd 항목, `refcount_` | 시험 대역에서 획득 실패 뒤 닫기와 다시 열기 |
| 풀 생성 | 할당기, 요청 풀, `bufferCount_`, 상태 배열 | createRequest 중간 실패 |
| 제출 시작 | `isRunning_`, 대기 목록, 붙은 버퍼 | 두 번째 `queueRequest` 실패 뒤 재시작 |
| 정지 | 두 `STREAMOFF` 분기, 대기 목록, 완료 목록, `bufferAvailableCount_`, eventfd | stop 실패, `STREAMON` 전 정지 뒤 재접수, 회수하지 않은 완료가 있는 정지와 재할당 뒤 시작 |
| 해제 | 매핑 참조, 대기 목록, `isRunning_`, 프록시 상태 | dup과 매핑이 남은 close, 실행 중 마지막 close 뒤 다시 열기 |

[가져오기 실패와 memoryType\_](#d19-dev-import-failure) · [버퍼 완료와 순서대로 발신되는 Request 완료](#d21-order) · [장치 Request와 대기 Request의 취소 책임](#d23-stop) · [호환 계층의 상태와 오류 변환](#d24-error-conversion) · [V4L2 앱 연결](#doc-10)

<a id="doc-26"></a>

For Developers

# Android 요청 기술자와 스트림별 결과 수명

검토용 문서

사진을 찍자 셔터 알림이 왔고 촬영 한 건을 나타내는 libcamera Request도 완료되었는데, JPEG 결과는 아직 기다리는 중일 수 있습니다. 공개 libcamera의 Android 어댑터는 필요한 후처리가 끝나고 앞서 접수한 Request의 결과를 보낼 수 있어야 이 결과를 전달합니다.

요청 기술자 `Camera3RequestDescriptor`는 Request 하나의 출력별 버퍼 정보와 상태를 기록해 아직 끝나지 않은 출력을 확인합니다. 출력 스트림에 딸린 작업 스레드 `PostProcessorWorker`는 JPEG 변환 같은 후처리를 맡으며, 대기 중인 출력이 모두 끝나야 기술자가 결과를 보낼 수 있는 상태가 됩니다.

[설정과 Request 객체의 참조와 수명](#d1-fig-objects) · [요청 기술자의 생성과 해제 과정](#d26-fig-developers-descriptor-ownership)

## 요청 기술자의 소유 관계와 해제 시점

processCaptureRequest는 Android 요청을 받으면 기술자를 만듭니다. 기술자는 출력별 버퍼 정보와 설정, libcamera Request, 결과 메타데이터를 보관합니다. Request의 cookie에는 기술자 주소가 담겨 있어서 완료 콜백이 같은 기술자를 다시 찾습니다.

기술자가 가리키는 모든 메모리를 소유하는 것은 아닙니다. Android 버퍼 핸들은 전달받은 것을 가리키고, 내부 버퍼는 CameraStream의 풀에서 빌립니다.

정상 흐름에서는 processCaptureRequest가 기술자를 `descriptors_` 큐에 넣고 `Camera::queueRequest`의 반환값을 확인하지 않은 채 0을 반환합니다. 요청이 즉시 거부되면 완료를 기다리는 해당 기술자와 순서대로 보내야 할 후속 결과가 대기할 수 있습니다. 완료된 기술자는 sendCaptureResults가 큐에서 꺼내 `process_capture_result`를 호출한 뒤 해제합니다. 뒤에서 설명할 stop은 결과 콜백 없이 큐를 비우는 별도 경로입니다.

요청이 정상으로 접수되고 후처리가 필요한 경우입니다.

### <a id="d26-fig-developers-descriptor-ownership"></a>요청 기술자의 생성과 해제 과정

```mermaid
flowchart TB
  v1["접수 · 기술자 생성 · 출력 정보와 Request를 담아 큐에 보관합니다."]
  v2["캡처 완료 · 기술자 재확인 · cookie로 찾은 기술자는 후처리가 남아 있으면 대기합니다."]
  v1 --> v2
  v3["후처리 끝 · 완료 표시 · 대기 중인 출력이 모두 끝나면 전달할 수 있는 상태가 됩니다."]
  v2 --> v3
  v4["전달 · 콜백 후 해제 · 큐 맨 앞에서 결과를 보낸 뒤 기술자를 해제합니다."]
  v3 --> v4
```

## 스트림 종류별 버퍼 공급과 Fence 책임

Android 출력이 모두 libcamera 스트림과 일대일로 대응하지는 않습니다. Direct는 Android 버퍼를 캡처에 바로 쓰고, Internal과 Mapped는 캡처한 원본을 읽어 Android 목적지 버퍼에 결과를 씁니다. JPEG는 같은 크기의 비JPEG 구성이 있으면 Mapped가 되고, 없으면 NV12 구성을 추가한 Internal이 됩니다.

Mapped의 원본인 Direct 출력이 이번 요청에 없으면 내부 버퍼를 빌려 원본 libcamera 스트림에 넣습니다. Fence는 버퍼를 사용해도 되는 시점을 알리는 신호입니다. Direct의 acquire Fence는 Request에 넘기고, 완료 뒤 `FrameBuffer`에 남아 있으면 회수해 release_fence로 돌려줍니다.

Internal과 Mapped의 목적지 Fence는 `CameraStream::process`가 worker에 작업을 넣기 전에 최대 300 ms를 기준으로 poll하여 기다립니다. 성공하면 닫고, 실패하면 남은 Fence를 release_fence로 반환합니다.

| 종류 | 캡처 원본과 목적지 | 목적지 Fence 처리 |
| --- | --- | --- |
| Direct | Android 버퍼에 바로 캡처합니다. | Request에 넘기고 남은 Fence를 회수합니다. |
| Internal | 내부 버퍼를 읽어 Android 버퍼에 씁니다. | 후처리 전에 어댑터가 기다립니다. |
| Mapped | Direct 원본이나 대신 넣은 내부 버퍼를 읽어 Android 버퍼에 씁니다. | 후처리 전에 어댑터가 기다립니다. |

## JPEG 후처리의 성공과 실패 경로

Request가 정상 완료되면 어댑터는 셔터를 알리고 결과 메타데이터를 만든 뒤 후처리를 시작합니다. PostProcessorJpeg는 인코딩에 성공하면 목적지 버퍼에 JPEG 크기 정보를 기록하고 ANDROID_JPEG_SIZE를 추가합니다.

원본을 찾지 못하거나 Fence 대기, 목적지 준비, 인코딩에서 실패가 확인되면 해당 버퍼를 오류로 표시하고 CAMERA3_MSG_ERROR_BUFFER를 알립니다. 빌린 내부 버퍼는 Fence 대기나 목적지 준비가 실패한 때와 후처리 완료 통지를 받은 때에 성공과 실패를 가리지 않고 풀에 반환합니다. 반면 원본을 찾지 못한 분기에는 내부 버퍼를 풀에 반환하는 호출이 없습니다.

성공 상태가 JPEG 데이터의 온전함까지 보장하지는 않습니다. libjpeg 경로의 jpeg_mem_dest는 공간이 부족하면 다른 메모리를 다시 할당할 수 있어 출력이 원래 버퍼에 쓰이지 않습니다. 현재 코드에서는 이 상황을 실패로 바꾸는 검사가 보이지 않습니다. ChromeOS 빌드의 JEA 인코더는 경로가 다르므로 따로 확인해야 합니다.

libcamera Request가 정상 완료된 Request를 전제로 합니다.

### JPEG 출력의 후처리 흐름

```mermaid
flowchart TB
  v1["완료 · 셔터 알림 · 후처리 결과보다 먼저 촬영 시점을 알립니다."]
  v2["준비 · 원본과 목적지 확인 · 목적지 Fence를 기다리고 버퍼를 준비합니다."]
  v1 --> v2
  v3["인코딩 · worker의 JPEG 변환 · 작업 스레드가 원본을 읽어 JPEG를 만듭니다."]
  v2 --> v3
  v4["통지 · 버퍼 상태 반영 · 확인된 실패는 버퍼 오류가 되고 남은 작업이 없으면 기술자가 완료됩니다."]
  v3 --> v4
```

## 접수 순서를 따르는 Android 결과 전달

JPEG가 필요한 Request A를 접수한 뒤 미리보기만 필요한 Request B를 접수했다고 가정하겠습니다. B가 먼저 완료되어도 A의 후처리가 남아 있으면 B의 결과는 큐에서 기다립니다. 반면 B의 셔터는 B의 캡처 완료를 처리할 때 알리므로 A의 결과보다 먼저 도착할 수 있습니다.

오류의 범위에 따라서도 결과가 달라집니다. Request가 정상 완료되지 않으면 CAMERA3_MSG_ERROR_REQUEST를 알리고 모든 출력 버퍼를 오류로 반환하며, 이 경로에서는 셔터와 후처리를 실행하지 않습니다.

후처리 버퍼 하나가 실패하면 그 버퍼만 오류로 바꾸고 다른 버퍼는 각자의 상태를 유지합니다. 기술자 전체에도 오류가 표시되어 partial_result는 1로 설정되지 않습니다. 두 오류 결과 모두 큐의 순서에 따라 전달됩니다.

A와 B 순서로 접수했고 두 캡처가 모두 성공한 경우입니다.

### 먼저 끝난 요청이 기다리는 순서

```mermaid
flowchart TB
  v1["접수 · A 다음 B · 두 기술자가 접수 순서대로 큐에 놓입니다."]
  v2["A 완료 · A 셔터와 후처리 · A는 JPEG 변환이 끝나기를 기다립니다."]
  v1 --> v2
  v3["B 완료 · B 셔터 · B는 완료되었지만 결과는 A 뒤에 머뭅니다."]
  v2 --> v3
  v4["A 종료 · A와 B 전달 · A의 결과를 보낸 다음 B의 결과를 보냅니다."]
  v3 --> v4
```

## 정지 중 후처리의 수명 위험

flush는 실행 중인 카메라의 상태를 Flushing으로 바꾸고 camera\_의 stop을 호출합니다. `CameraStream::flush`는 호출하지 않으므로, flush가 반환했다는 사실만으로 모든 후처리 결과가 전달되었다고 판단할 수 없습니다.

`CameraDevice::stop`은 close와 새 스트림 구성에서 호출됩니다. 카메라를 멈춘 뒤 descriptors\_를 비우고 streams\_를 해제합니다. worker의 종료 대기는 스트림을 해제하는 과정에 있고, 내부 버퍼 해제도 그 대기보다 앞섭니다.

따라서 후처리가 실행 중이면 이미 해제된 기술자 정보나 내부 버퍼에 접근할 가능성이 있습니다. 코드 읽기에 따른 판단이며 실행으로 재현한 결함은 아닙니다. 종료 경로를 바꿀 때는 작업 접수 차단, 실행 중인 작업의 종료, 결과 처리, 기술자와 버퍼 해제의 순서를 확인해야 합니다.

Flushing 중 새로 접수한 Request는 요청 오류로 완료합니다. 이때 Direct 버퍼의 Fence를 Request에서 회수하거나 빌린 내부 버퍼를 풀에 반환하는 호출은 보이지 않으므로 함께 시험해야 합니다. 일반 Request 실패 경로도 내부 버퍼 반환을 확인할 대상입니다.

후처리 작업이 남은 상태에서 stop을 호출한 경우를 코드 순서로 나타냅니다.

### stop의 자원 해제 순서

```mermaid
flowchart TB
  v1["1 · 카메라 정지 · camera_의 stop을 호출합니다."]
  v2["2 · 기술자 큐 비우기 · 큐의 기술자는 결과 콜백 없이 해제됩니다."]
  v1 --> v2
  v3["3 · 내부 버퍼 해제 · 스트림 소멸자가 내부 버퍼와 할당기를 먼저 정리합니다."]
  v2 --> v3
  v4["4 · worker 종료 대기 · 그 뒤 멤버를 해제하면서 작업 스레드가 끝나기를 기다립니다."]
  v3 --> v4
```

[Android 필수 출력과 JPEG 오류 결과의 인수 시험](#d8-vendor-android-results) · [연결 알림과 사용권](#doc-13) · [스트림 후보와 경로](#doc-16) · [버퍼 할당과 등록](#doc-19) · [Fence 대기와 회수](#doc-20) · [Request 제출과 완료](#doc-21) · [Request 취소와 재사용](#doc-23)

<a id="doc-27"></a>

For Developers

# IPA 로드와 격리 경계

검토용 문서

장치 제어와 영상 통계를 바탕으로 한 화질 계산은 별도 모듈이 맡습니다. IPA는 `Image Processing Algorithm`의 줄임말로, 영상 통계에서 화질 설정값을 계산하는 모듈입니다. 프록시는 핸들러와 IPA 사이에서 호출을 연결하는 객체입니다. 프록시가 실행 방식의 차이를 맡으므로 핸들러가 방식마다 호출을 따로 구현하지 않아도 됩니다.

RkISP1 로그에서 격리 프록시가 만들어진 것처럼 보여도 IPA 초기화는 실패할 수 있습니다. 따라서 모듈 선택, 프록시 생성, 초기화 성공을 각각 확인해야 합니다.

[설정과 Request 객체의 참조와 수명](#d1-fig-objects) · [RkISP1 프록시의 선택 분기](#d27-fig-developers-proxy-decision)

## 핸들러에서 IPA까지의 객체 관계와 호출 경계

`RkISP1CameraData::loadIPA`는 IPA를 요청하고 프록시를 받습니다. 핸들러가 프록시를 통해 호출하므로 같은 프로세스 실행과 격리 실행의 차이를 프록시가 맡습니다. 같은 프로세스에서 실행하는 Threaded는 모듈 로드와 인터페이스 생성이 모두 성공해야 유효합니다. 별도 프로세스를 쓰는 Isolated는 프록시가 유효해도 워커의 로드까지 보장하지 않습니다. 두 경로 모두 초기화 결과를 따로 봅니다.

코드는 `IPAManager::createIPA`부터 여십시오. 이어서 `IPAManager::module`과 `IPAModule::match`, `IPAManager::isSignatureValid`, 프록시의 isValid 판정을 확인합니다. 이 목록은 읽는 순서이며 확장 지점 안내가 아닙니다.

| 구성 요소 | 맡는 일 |
| --- | --- |
| RkISP1 핸들러 | IPA 요청과 초기화 결과 처리 |
| IPAManager | 모듈 선택과 프록시 방식 결정 |
| 프록시 | 스레드 호출 또는 프로세스 간 호출 연결 |
| IPARkISP1 | 하드웨어와 센서에 맞는 초기화 및 알고리즘 처리 |

## 모듈 탐색 순서와 이름·버전 대조

모듈 탐색은 ELF 포맷과 비트 폭, 바이트 순서, `ipaModuleInfo`와 그 크기, API 버전, 이름 문자를 검사합니다. 이 단계에서는 `ipaCreate`를 확인하지 않으므로, 목록에 올랐더라도 진입점은 따로 확인하십시오.

모듈 탐색은 IPAManager를 생성할 때 수행합니다. `ipa.module_paths`에 적힌 순서, 미설치 실행의 빌드 경로, IPA_MODULE_DIR 순으로 목록을 만들며 각 탐색 호출에서 찾은 경로는 정렬합니다.

RkISP1은 프록시의 `T::name()`과 버전 범위 1~1로 조회합니다. 관리자는 조건에 맞는 첫 모듈을 고릅니다. 뒤의 후보와 버전을 비교하지 않고, 고른 모듈의 프록시가 실패해도 다음 후보를 시도하지 않습니다. RkISP1CameraData는 프록시를 unique_ptr로 소유합니다. 격리된 프록시가 파괴될 때 IPC가 있으면 Exit를 비동기로 요청합니다. 프록시가 IPC 파이프를, 파이프가 Process를 소유하며, Exit 요청은 프로세스 종료 확인을 뜻하지 않습니다.

## <a id="d27-proxy-decision"></a>서명 확인 결과에 따른 스레드·격리 프록시 결정

격리 여부를 한곳에서 정하므로 핸들러가 서명 조건별 호출 방식을 따로 구현하지 않아도 됩니다. 검증 지원이 없는 빌드, 강제 격리, 파일 읽기 실패, 검증 실패는 모두 Isolated 경로입니다.

Threaded 생성자는 load와 createInterface가 모두 성공해야 유효 상태가 됩니다. init은 호출 스레드에서 실행한 뒤 객체를 IPA 스레드로 옮기며, 스레드는 start에서 시작합니다.

이름과 버전이 맞는 모듈을 찾은 경우입니다.

### <a id="d27-fig-developers-proxy-decision"></a>RkISP1 프록시의 선택 분기

```mermaid
flowchart TB
  v1["판정 · 실행 조건 확인 · 강제 격리와 검증 지원 여부에 따라 서명을 확인합니다."]
  v2["성공 · Threaded 생성 · 서명이 유효하면 같은 프로세스에서 모듈을 로드합니다."]
  v1 --> v2
  v3["그 외 · Isolated 생성 · 격리 조건이면 별도 워커를 사용합니다."]
  v1 --> v3
```

## 모듈 부재와 프록시 생성 실패의 반환 흐름

RkISP1에서 실패 지점을 구분하려면 프록시를 받았는지부터 확인합니다. 일치하는 모듈이 없으면 `createIPA`가 별도 로그 없이 `nullptr`를 반환합니다. 모듈을 골랐어도 프록시를 만들지 못하면 결과는 같습니다. 두 경우 모두 `loadIPA()`가 `-ENOENT`를 반환해 해당 센서의 카메라가 등록되지 않습니다. RkISP1은 createCamera()가 0을 반환한 경우가 하나도 없으면 `match`가 `false`입니다. 0은 registerCamera 호출 뒤 중복 ID로 등록이 거부된 경우에도 반환될 수 있으므로 이 결과는 실제 카메라 목록과 다를 수 있습니다.

프록시를 얻은 뒤 `ipa_->init()`이 음수를 반환하면 `IPA initialization failure`를 기록하고 `loadIPA()`가 그 오류를 그대로 반환합니다. 이 경우도 해당 센서의 등록 전에 멈춥니다. 초기화 검사를 통과해도 튜닝 파일을 읽다 실패할 수 있습니다. `loadIPA()`의 0 반환을 확인한 뒤 실제 카메라 등록 결과를 확인하십시오.

Isolated의 isValid는 워커의 모듈 로드 성공까지 보장하지 않습니다. 부모는 clone3 성공까지만 확인합니다. 워커의 초기화 실패 값은 양수인데 main은 음수만 검사하므로, successfully initialized 로그도 성공 근거로 충분하지 않습니다. 이는 템플릿을 정적으로 확인한 결과입니다.

IPA 생성 단계에는 아직 공유 버퍼가 없으므로 여기서 실패하면 버퍼를 해제하는 절차로 이어지지 않습니다.

워커 생성은 성공했지만 이후 응답을 받지 못하는 경우입니다.

### 격리 생성 뒤에 드러나는 실패

```mermaid
flowchart TB
  v1["생성 · 워커 프로세스 분기 · 부모는 자식의 실행과 모듈 로드 결과를 아직 받지 않습니다."]
  v2["호출 · init 요청 · 메시지를 보낸 뒤 동기 응답을 기다립니다."]
  v1 --> v2
  v3["2초 · 응답 시간 초과 · 응답 대기 시간이 지나면 오류를 반환합니다."]
  v2 --> v3
  v4["반환 · 초기화 실패 처리 · RkISP1은 IPA initialization failure를 기록합니다."]
  v3 --> v4
```

### <a id="d27-ipa-diagnostics"></a>로드와 격리 로그의 해석

Debug 로그에서 실제로 선택된 파일과 실행 방식을 확인합니다. `is signed`는 서명 파일을 열었다는 기록입니다. 검증 결과, IPA 초기화 결과, 카메라 등록 여부를 따로 확인하십시오. · [공급사 IPA 탑재 조건](#d4-vendor-ipa)

격리 워커는 새 사용자 및 네트워크 네임스페이스에서 시작하므로 대상 환경이 이를 허용하는지도 확인해야 합니다. 이것만으로 전체 샌드박스가 보장되지는 않습니다. LIBCAMERA_LOG_FILE이 syslog가 아니면 워커에서는 해제되므로 부모의 로그 파일 외에 표준 오류도 수집하십시오.

| 확인할 징후 | 의미 | 다음 확인 |
| --- | --- | --- |
| loading IPA from | 선택한 파일과 실행 방식이 기록됩니다. | 예상한 설치본인지 대조합니다. |
| signature is not valid | 서명 검증에 실패해 격리 대상입니다. | 설치본 서명과 워커를 확인합니다. |
| `Failed to get proxy worker path` | 실행할 워커를 찾지 못했습니다. | 설치 위치와 실행 권한을 확인합니다. |
| IPA initialization failure | IPA 초기화에 실패했습니다. | 격리 실행이라면 `Call timeout!`과 `Failed to call init` 로그, 워커의 표준 오류를 먼저 보고 워커 실행과 `ipaCreate` 로드를 점검합니다. 이어서 하드웨어 리비전, 센서 지원, 튜닝 파일을 확인합니다. |

[객체 수명과 지연 삭제](#d12-object-lifetime) · [가져오기 실패와 memoryType\_](#d19-dev-import-failure) · [공급사 IPA의 구현과 탑재](#d4-vendor-ipa)

[제어 적용 지연](#doc-28)

[ISP 완료 조건](#doc-29)

[자동 노출 값 결정](#doc-30)

[설정과 지연 측정](#doc-14)

<a id="doc-28"></a>

For Developers

# 센서 제어의 적용 지연과 프레임 이력

검토용 문서

밝기를 높이려고 노출을 바꿨는데, 값을 보낸 무렵의 영상은 그대로일 수 있습니다. 센서가 새 값을 반영하기까지 걸리는 프레임 수는 제어값과 센서에 따라 다를 수 있습니다. RkISP1은 영상 알고리즘 모듈 IPA가 보낸 노출과 세로 공백 줄 수 VBLANK 같은 제어값을 `DelayedControls`에 쌓습니다. 프레임이 시작될 때 각 제어값의 지연에 맞춰 그때 쓸 값을 선택해 센서에 씁니다.

RAW(센서 원본 영상) 경로에서는 원본 영상 버퍼가 취소되지 않았을 때 장치 순번으로 해당 프레임의 이력을 조회합니다. RAW가 아닌 경로에서는 통계 버퍼가 취소되지 않았을 때 그 장치 순번으로 이력을 조회합니다. 조회한 값은 IPA의 `processStats`에 전달하며, 해당 버퍼가 취소되면 조회와 전달을 건너뜁니다. 여기서는 노출값 2000 하나를 따라가겠습니다.

[설정과 Request 객체의 참조와 수명](#d1-fig-objects) · [노출 2000과 게인 200의 쓰기 및 반영 순서](#d28-fig-developers-frame-start-write)

## 파이프라인 제어 번호, 장치 순번, 이력 색인의 구분

세 번호는 모두 0 근처에서 시작해 비슷해 보이지만 세는 대상이 다릅니다. 제어 번호 frame_은 RkISP1 파이프라인이 요청을 접수할 때 늘리며, IPA 호출과 프레임 처리 정보를 연결합니다. 카메라에 Request가 큐에 들어간 순서를 나타내는 `Request::sequence`와는 별도의 값입니다. 장치 순번 sequence는 프레임 시작 이벤트와 버퍼에 붙어 옵니다. 이력 색인은 DelayedControls 안에서 값이 놓인 자리입니다. 예를 들어 제어 번호가 5인 요청의 영상에 장치 순번 8이 붙었다면, 적용 이력을 조회할 때 사용할 번호는 8입니다. 5에 지연을 더해 이력 색인을 만들지 않습니다.

frame\_은 순수한 요청 누계가 아닙니다. RAW가 아닌 경로에서는 통계의 sequence가 frame\_ 이상이면 frame\_을 sequence보다 1 큰 값으로 건너뛰며, RAW 경로에는 이 보정이 없습니다. 이력 색인에도 초기값 자리와 빈 항목이 포함되므로 제어 번호나 장치 순번으로 읽으면 안 됩니다.

처음 열 코드는 `PipelineHandlerRkISP1::createCamera`입니다. 센서 모델의 지연값으로 게인, 노출, VBLANK를 등록하고 isp\_의 frameStart를 `DelayedControls::applyControls`에 연결합니다. HBLANK는 등록하지 않으며, 장치가 노출하지 않는 제어는 Error 로그를 남기고 제외합니다.

| 번호 | 답하는 질문 |
| --- | --- |
| frame\_ | 어느 Request의 처리인가 |
| sequence | 장치의 몇 번째 프레임인가 |
| 이력 색인 | 값이 이력의 어느 자리에 있는가 |

## IPA가 보낸 값이 이력에 쌓이는 순서

IPA는 통계를 처리하는 `IPARkISP1::processStats` 안에서 setSensorControls 신호를 냅니다. 이를 받은 `RkISP1CameraData::setSensorControls`는 프레임 인자를 쓰지 않고 목록만 `DelayedControls::push`에 넘깁니다. 따라서 값에는 어느 요청의 것인지 표시가 남지 않습니다.

push는 직전 항목을 복사하고, 새로 받은 값에 아직 써야 한다는 updated 표시를 한 뒤 queueCount\_를 늘립니다. 알 수 없거나 등록하지 않은 제어가 있으면 `false`를 반환하고 queueCount\_를 늘리지 않는데, 호출한 쪽은 이 결과를 확인하지 않습니다.

시작 상태는 reset이 만듭니다. 장치에서 읽은 값을 색인 0에 두고 queueCount\_를 1, writeCount\_를 0으로 맞춥니다. 이 초기값은 센서에 다시 쓰지 않습니다.

## 프레임 시작 이벤트와 센서 쓰기 시점

applyControls는 지연이 긴 제어를 먼저, 짧은 제어를 나중에 씁니다. 제어마다 writeCount\_에서 maxDelay\_와 자기 지연의 차이를 뺀 색인을 고르며, 음수면 0을 씁니다. 그 항목이 updated일 때만 씁니다.

imx219의 노출 지연 2, 게인 지연 1을 예로 들겠습니다. 값은 가정한 V4L2 코드이고 VBLANK는 바꾸지 않습니다. 초기 노출과 게인은 1000과 100입니다. 순번 0 시작 뒤 A(2000, 200)를, 순번 1 시작 뒤 B(3000, 300)를 push합니다.

노출 2000은 순번 1에 쓰고 게인 200은 순번 2에 씁니다. 위에서 가정한 노출 지연 2프레임과 게인 지연 1프레임을 각각 더하면 노출은 `1 + 2 = 3`, 게인은 `2 + 1 = 3`입니다. 두 값 모두 순번 3에 반영된다는 계산은 이 지연값이 실제 센서와 맞을 때만 성립합니다.

쓰기 뒤에는 writeCount\_를 sequence보다 1 큰 값으로 바꾸고, queueCount\_가 모자라면 빈 push로 채웁니다. VBLANK는 노출 범위에 영향을 줄 수 있어 다른 값보다 먼저 따로 씁니다. 반대로 push가 프레임보다 많이 쌓이면 반영은 더 늦어집니다.

imx219 지연값과 연속된 순번을 가정한 코드 계산이며 장치 관찰 결과가 아닙니다.

### <a id="d28-fig-developers-frame-start-write"></a>노출 2000과 게인 200의 쓰기 및 반영 순서

```mermaid
flowchart TB
  v1["순번 0 · A 적재 · 시작 처리 뒤 색인 1에 2000과 200이 대기합니다."]
  v2["순번 1 · 노출 쓰기 · 2000을 쓰고 게인 200은 아직 기다립니다."]
  v1 --> v2
  v3["순번 2 · 게인 쓰기 · 200을 쓰며 B의 노출 3000도 함께 씁니다."]
  v2 --> v3
  v4["순번 3 · A 반영 예정 · 노출 2000과 게인 200이 같은 프레임에 맞춰집니다."]
  v3 --> v4
```

## <a id="d28-history-read"></a>장치 순번으로 지난 값을 읽는 방법

`get()`은 센서를 다시 읽지 않고 이력에서 값을 찾습니다. 장치 순번 `sequence`에서 `maxDelay_`를 뺀 값을 색인으로 쓰되 음수이면 0을 씁니다. 이 예에서 `get(2)`는 초기값 1000과 100, `get(3)`은 A의 2000과 200, `get(4)`는 B의 3000과 300을 반환합니다.

RAW가 아닌 경로의 statBufferReady는 통계 버퍼의 sequence로 get한 값을, info의 프레임 필드에 담긴 제어 번호와 함께 processStats에 넘깁니다. RAW 경로의 `imageBufferReady`는 영상 버퍼의 sequence를 쓰고 bufferId에 0을 넣습니다. 해당 버퍼가 취소되면 get과 processStats를 건너뛰고 metadataProcessed만 설정합니다.

다음 확인 지점은 processStats입니다. get이 돌려준 값은 V4L2 단위이므로 노출은 라인 수이고 게인은 센서 게인 코드입니다. libipa의 `agc::extractControls`는 노출 라인 수를 그대로 두고, 게인 코드는 `CameraSensorHelper`를 통해 배율로 바꿔 frameContext.sensor에 담습니다. 이 값은 AGC 계산의 입력이며, frameContext의 compress가 켜져 있으면 게인에 quantizationGain을 곱해 넘깁니다. 하지만 Request의 메타데이터에 실리는 노출과 게인은 frameContext.sensor가 아니라 frameContext.agc에서 옵니다. `AgcAlgorithm::fillMetadata`는 ExposureTime에 frameContext.agc의 노출 라인 수와 라인 시간을 곱한 마이크로초 값을 기록하고, AnalogueGain에는 frameContext.agc의 게인 배율을 quantizationGain을 곱하지 않은 채 기록합니다. 이 메타데이터는 metadataReady를 거쳐 Request에 병합됩니다. 이 값은 그 영상에서 측정한 값이 아닙니다. 제어가 안정되면 실제 적용값과 같을 수도 있지만, RkISP1의 노출·게인 메타데이터로는 반영 프레임을 판정할 수 없습니다. 요청 N의 값은 N의 processStats가 setSensorControls로 보낸 뒤에야 이력에 쌓여 센서 쓰기 대상이 됩니다. 그러므로 값이 바뀌는 구간에서 영상의 밝기와 메타데이터가 어긋나도 정상 동작일 수 있습니다.

## 순번 건너뜀과 이력의 보장 한계

get이 돌려주는 값은 센서를 다시 읽은 결과가 아닙니다. 순번 0 뒤에 A와 B를 연달아 push하고 다음 이벤트가 순번 3이라고 해 보겠습니다. 이때는 노출 2000만 쓰고, 이어지는 순번 4에는 새로 쓸 값이 없습니다. 그런데 get(5)는 B의 3000과 300을 돌려줍니다. 센서에 마지막으로 요청한 값은 노출 2000과 초기 게인 100이므로 이력과 어긋납니다.

이는 코드를 추적한 결과이며 장치에서 재현하지 않았습니다. 건너뛴다고 모든 값이 빠지는 것은 아니고, 대기 중인 updated 항목을 지나칠 때 문제가 됩니다. 같은 제어를 다시 push하면 다시 쓰기 대상이 됩니다.

재시작에도 주의해야 합니다. 현재 RkISP1에서는 객체를 만들 때만 reset하며 start와 configure는 다시 부르지 않습니다. 장치 순번이 새로 시작한다면 남은 색인과 어긋날 수 있다는 것이 소스에서 추론한 위험입니다.

순번 0 다음 이벤트가 3인 경우를 코드로 추적했습니다.

| 조건 | 보장하지 않는 것 |
| --- | --- |
| 너무 오래되었거나 아직 채우지 않은 순번 | 16칸 순환 이력의 유효한 값 |
| setControls 실패 | 이력과 센서 값의 일치 |
| 순번 건너뜀 | 대기하던 값의 센서 쓰기 |
| 정지 후 재시작 | 새 순번과 이력 색인의 대응 |

### 순번 건너뜀에 따른 이력과 센서 Request의 분리

```mermaid
flowchart TB
  v1["순번 0 · A와 B 적재 · 시작 처리 뒤 두 값이 연달아 대기합니다."]
  v2["순번 3 · A 노출 쓰기 · 노출 2000만 쓰고 빈 항목에 B를 복사합니다."]
  v1 --> v2
  v3["순번 4 · 쓰기 대상 없음 · B의 값과 A의 게인은 센서에 요청되지 않습니다."]
  v2 --> v3
  v4["순번 5 · 이력 읽기 · get은 B의 3000과 300을 돌려줍니다."]
  v3 --> v4
```

## RPi 파이프라인과의 차이

RPi는 ExposureTime, AnalogueGain, FrameDurationLimits, AeEnable, ExposureTimeMode, AnalogueGainMode를 바로 IPA 인자에 넣고, 나머지는 요청 sequence와 함께 보류합니다. 여기서 바로 넣는다는 말은 센서에 즉시 반영된다는 뜻이 아닙니다. 보류 항목은 번호가 delayContext 이하가 되면 순서대로 병합하고, 같은 제어는 뒤의 값이 덮어씁니다.

RPi의 DelayedControls는 RkISP1이 쓰는 것과 별도 구현입니다. push는 현재 항목을 갱신하고 start에서 reset을 호출하므로, 앞에서 설명한 누적과 재시작 동작을 RPi에 그대로 적용하면 안 됩니다. RPi에 한해서는 Request 메타데이터의 `rpi::ControlListSequence`로 방금 적용된 것으로 처리한 제어 목록의 Request 번호를 확인할 수 있습니다. 이 번호는 `Request::sequence` 기준이며, 파이프라인이 지연 이력을 바탕으로 기록한 값이지 센서를 다시 읽은 결과가 아닙니다.

[센서 제어의 반영 지연 확인과 제품 시험](#d5-vendor-control-delay) · [센서 모드](#doc-17) · [Request 제출과 완료](#doc-21) · [IPA 선택과 격리](#doc-27)

[ISP 완료 조건](#doc-29)

[자동 노출 값 결정](#doc-30)

<a id="doc-29"></a>

For Developers

# ISP 통계·매개변수와 Request 완료의 합류

검토용 문서

화면에 쓸 영상은 이미 도착했는데, 앱은 촬영 한 건을 나타내는 Request의 완료를 아직 기다립니다. RkISP1의 정상 비RAW 경로에서는 영상 버퍼가 끝나는 것만으로 Request가 완료되지 않습니다.

영상 처리 장치 ISP의 매개변수 버퍼도 돌아와야 합니다. 통계에 이어 영상 알고리즘 모듈 IPA의 메타데이터 처리도 끝나야 합니다. 이 세 조건을 한 Request에서 확인하면 앱은 영상 버퍼의 완료와 촬영 전체의 완료를 구분할 수 있습니다. 어느 조건이 마지막에 채워지는지는 콜백의 도착 순서에 따라 달라집니다.

[설정과 Request 객체의 참조와 수명](#d1-fig-objects) · [비RAW Request 한 건의 처리 경로](#d29-fig-developers-parameter-to-metadata)

## <a id="d29-why-request-remains"></a>영상 버퍼가 끝나도 Request가 남는 이유

처음 열 코드는 `PipelineHandlerRkISP1::tryCompleteRequest`입니다. 비RAW에서는 아래 세 조건을 모두 채워야 하며, 하나라도 남으면 그대로 반환하고 다음 콜백 때 다시 검사합니다.

통계 버퍼의 도착 자체는 완료 조건이 아닙니다. 매개변수 버퍼와 통계 버퍼는 Request에 담긴 버퍼가 아니라 핸들러의 내부 버퍼이므로, 남은 버퍼 목록만 보아서는 상태를 알 수 없습니다. `paramDequeued`는 매개변수 버퍼가 돌아왔는지, `metadataProcessed`는 메타데이터 처리가 끝났는지를 나타냅니다. RAW에서는 매개변수 버퍼를 기다리지 않습니다. 영상이 정상 완료되면 `metadataReady`가 필요하지만 취소되면 `metadataProcessed`가 바로 참이 됩니다.

| 완료 조건 | 조건을 채우는 곳 | 비고 |
| --- | --- | --- |
| Request에 남은 버퍼 없음 | completeBuffer를 부르는 영상 처리 | Dewarper를 쓰면 dewarpBufferReady 또는 취소 처리 |
| paramDequeued가 참 | paramBufferReady | RAW에서는 검사하지 않음 |
| metadataProcessed가 참 | metadataReady | 통계 취소와 RAW 영상 취소는 바로 참 |

## 매개변수 계산에서 통계 메타데이터까지의 경로

Dewarper를 쓰지 않는 비RAW Request 한 건을 따라갑니다. queueRequestDevice는 RkISP1FrameInfo를 만들고 computeParams를 요청할 뿐이며, 영상 버퍼는 아직 장치에 등록하지 않습니다.

paramsComputed가 돌아오면 매개변수 버퍼, 통계 버퍼, 영상 버퍼를 차례로 등록합니다. 매개변수 버퍼 등록이 실패하면 오류를 기록하고 반환하므로 뒤의 버퍼도 등록하지 않으며, 이 함수에는 Request를 취소하는 호출이 없습니다. 통계 버퍼와 영상 버퍼 등록의 반환값은 검사하지 않습니다.

정상 반환을 가정하며 장치 콜백 사이의 도착 순서는 고정되어 있지 않습니다.

### <a id="d29-fig-developers-parameter-to-metadata"></a>비RAW Request 한 건의 처리 경로

```mermaid
flowchart TB
  v1["제출 · 매개변수 계산 요청 · 세 완료 조건은 모두 채워지지 않은 상태입니다."]
  v2["계산 뒤 · 버퍼의 장치 등록 · paramsComputed를 받아도 완료 조건은 바뀌지 않습니다."]
  v1 --> v2
  v3["통계 뒤 · 통계 처리 요청 · statBufferReady는 processStats를 요청하고 metadataReady를 기다립니다."]
  v2 --> v3
  v4["결과 뒤 · IPA 메타데이터 병합 · metadataReady가 metadataProcessed를 참으로 바꿉니다."]
  v3 --> v4
```

## 완료 조건과 RAW·Dewarper 분기

RAW는 매개변수 버퍼와 통계 버퍼를 쓰지 않습니다. 정상 영상이면 `imageBufferReady`가 bufferId 0으로 processStats를 요청하므로, 영상 버퍼를 완료한 뒤에도 metadataReady는 필요합니다. 영상이 취소되면 metadataProcessed를 바로 참으로 바꿉니다.

Dewarper를 쓰면 ISP 출력은 내부 버퍼이고, 앱의 버퍼는 dewarpBufferReady에서 완료됩니다. 입력 영상이 취소되었거나 Dewarper 등록이 실패하면 cancelDewarpRequest가 main 스트림 버퍼를 취소 완료하지만, 나머지 조건은 그대로 필요합니다.

| 경로 | 앱 버퍼가 끝나는 곳 | 함께 기다리는 결과 |
| --- | --- | --- |
| 비RAW | `imageBufferReady` | 매개변수 반환과 메타데이터 처리 |
| RAW | `imageBufferReady` | 메타데이터 처리 |
| 비RAW와 Dewarper | dewarpBufferReady 또는 cancelDewarpRequest | 매개변수 반환과 메타데이터 처리 |

## 도착 순서가 달라도 합류하는 방식

영상이 먼저 끝나면 남은 버퍼 목록에서 빠지고, 매개변수 반환이나 메타데이터가 먼저 오면 RkISP1FrameInfo의 상태에 남습니다. 따라서 메타데이터가 마지막일 수도 있고, 메타데이터가 먼저 온 뒤 영상 버퍼나 매개변수 반환이 마지막일 수도 있습니다.

세 조건이 모이면 frameInfo\_ 항목을 지워 내부 버퍼를 회수한 다음 `completeRequest`를 호출합니다. 다음 Request가 내부 버퍼를 다시 쓸 수 있게 하려는 순서로 보이지만, 이는 코드에서 추론한 설명입니다.

해제 뒤 항목을 찾지 못하는 늦은 콜백은 Fatal 로그 경로로 들어갑니다. 다만 내부 버퍼는 재사용되므로 모든 늦은 콜백이나 중복 콜백이 검출된다고 볼 수 없습니다. 합류할 때 영상과 통계의 장치 sequence가 같은지도 검사하지 않습니다.

Dewarper를 쓰지 않는 비RAW의 가능한 순서 한 가지를 가정합니다.

### 매개변수 반환이 마지막인 합류 사례

```mermaid
flowchart TB
  v1["첫째 · 영상 버퍼 완료 · 남은 버퍼는 없지만 두 상태는 거짓입니다."]
  v2["둘째 · 통계 버퍼 도착 · processStats를 요청할 뿐 상태는 그대로입니다."]
  v1 --> v2
  v3["셋째 · IPA 메타데이터 도착 · metadataProcessed만 참이 되어 Request는 계속 남습니다."]
  v2 --> v3
  v4["넷째 · 매개변수 버퍼 반환 · paramDequeued가 참이 되어 모든 조건이 채워집니다."]
  v3 --> v4
```

## 취소된 결과와 오지 않는 결과

취소 상태로 돌아온 결과는 조건을 채울 수 있지만, 아예 오지 않은 결과는 조건을 채우지 못합니다. paramBufferReady는 상태를 검사하지 않으므로 취소 반환에도 paramDequeued를 참으로 바꿉니다.

통계 버퍼가 `FrameCancelled`면 IPA를 거치지 않고 metadataProcessed를 참으로 바꿉니다. 앱의 영상 버퍼가 모두 정상이라면 IPA 메타데이터 없이도 RequestComplete가 될 수 있으므로, 완료 상태를 메타데이터의 유효성 보장으로 읽으면 안 됩니다.

`stopDevice`에는 남은 Request를 직접 취소하는 코드가 없고, `queuedRequests_`가 비었는지를 ASSERT로 확인합니다. 매개변수 버퍼 등록 실패, paramsComputed 누락, metadataReady 누락처럼 완료 조건을 채울 결과가 끝내 오지 않으면 Request가 남을 수 있습니다. 이 상태에서는 `stop()`이 복구 수단이 되지 않고, assertion이 활성화된 빌드에서는 assertion 실패에 이를 수 있습니다. 이는 코드에서 추론한 내용이며 실장치에서 관찰한 결과가 아닙니다. 중지할 때 처리 중인 IPA 결과가 전달되는지 폐기되는지와 스트림 종료가 버퍼를 어떻게 반환하는지는 이 장에서 확인하지 않았습니다. 따라서 어느 시점의 중지든 안전하다고 보장하지 않습니다.

| 받은 결과 | 조건에 주는 영향 | 주의점 |
| --- | --- | --- |
| 취소된 영상 버퍼 | 버퍼를 완료하고 Request를 취소 상태로 표시 | 비RAW의 다른 조건은 남음 |
| 취소된 매개변수 버퍼 | paramDequeued를 참으로 변경 | 상태 검사 없음 |
| 취소된 통계 버퍼 | metadataProcessed를 참으로 변경 | IPA 호출 없음 |
| 도착하지 않은 결과 | 해당 조건이 그대로 남음 | 자동 취소를 가정하지 않음 |

## 시간 제한의 범위와 보장하지 않는 점

`PipelineHandler::queueRequest`의 300ms는 장치 제출 전 준비 단계에 적용되며, Fence를 기다리는 경우에만 타이머를 만듭니다. 제출 뒤의 영상 버퍼, 매개변수 버퍼, 통계 버퍼, IPA 결과를 감시하는 타이머는 확인한 코드에 없습니다.

세 조건이 모두 모였는데도 앱에 통지가 없다면 같은 카메라의 선두 Request를 확인합니다. 완료 신호는 순서대로 나가므로 앞선 한 건이 뒤의 통지를 막을 수 있습니다. RkISP1의 장치 제출 한도 4개가 차면 추가 제출도 멈춥니다. IPA 무응답에 따른 지연은 코드에서 추론한 가능성이며 실장치 재현 결과는 아닙니다. · [선두 Request가 통지를 막는 이유](#d21-order)

선두 Request의 IPA 메타데이터가 오지 않는 상황을 가정합니다.

### 선두 Request의 지연 파급

```mermaid
flowchart TB
  v1["처음 · 선두 결과 누락 · 선두 Request는 Pending 상태로 남습니다."]
  v2["이후 · 후속 조건 충족 · 후속 Request는 완료 처리되어도 앱 통지를 기다립니다."]
  v1 --> v2
  v3["한도 · 장치 제출 정체 · 남은 항목이 4개가 되면 대기 Request를 더 제출하지 않습니다."]
  v2 --> v3
```

## 멈춘 Request를 좁히는 코드 읽기

먼저 대상이 선두 Request인지 확인합니다. 그다음 tryCompleteRequest의 조건 중 남은 것을 찾고, 그 조건을 채우는 콜백으로 거슬러 올라갑니다.

영상조차 오지 않았다면 paramsComputed의 등록 실패 로그도 확인합니다. 통계 누락이나 IPA 무응답에 대한 회귀 시험이 있는지는 확인하지 못했습니다.

| 남은 조건 | 다음 확인 지점 | 가를 내용 |
| --- | --- | --- |
| 앱 버퍼 | `imageBufferReady`, dewarpBufferReady | 장치 반환과 Dewarper 반환 |
| paramDequeued | paramBufferReady | 매개변수 버퍼의 반환 여부 |
| metadataProcessed | statBufferReady, processStats, metadataReady | 통계 도착, IPA 요청, 결과 반환 중 끊긴 곳 |

[공급사 IPA의 결과 반환 의무와 완료 확인](#d4-vendor-ipa-results) · [Request 제출과 완료](#doc-21) · [Request 취소와 재사용](#doc-23) · [IPA 선택과 격리](#doc-27) · [제어 적용 지연](#doc-28)

[자동 노출 값 결정](#doc-30)

<a id="doc-30"></a>

For Developers

# 자동 노출 값의 결정과 전환

검토용 문서

자동 촬영 중에 노출 시간만 고정했는데도 화면 밝기가 달라질 수 있습니다. RkISP1에서 AGC는 영상 통계를 바탕으로 노출 시간과 아날로그 게인 중 자동으로 설정된 항목을 계산합니다. 노출 시간은 센서가 빛을 모으는 시간이고, 아날로그 게인은 센서 신호를 증폭하는 배율입니다.

RkISP1의 자동 노출 제어 알고리즘인 AGC는 여러 요청에 걸친 자동 계산값을 `activeState`에 보관하고, `prepare`는 이번 촬영에 쓸 값을 요청별 기록인 `frameContext`에 정합니다. 이후 `processStats`가 영상 통계로 다음 자동 값을 계산해도 이미 준비된 요청의 값은 바뀌지 않으며, 새 값은 이후에 실행되는 `prepare`에서 사용할 수 있습니다. 다만 요청별 기록에 값이 정해졌다는 사실만으로 그 값이 센서에 적용된 프레임까지 확인할 수는 없습니다.

`ExposureTimeMode`만 `Manual`로 바꾸고 `AnalogueGainMode`를 `Auto`로 두면 AGC가 계속 게인을 조절합니다. 한 Request를 따라가며 앱이 지정한 값과 AGC가 계산한 값이 각각 언제 쓰이는지 살펴보겠습니다. 수동 노출 시간은 라인 수로 바꾼 뒤 프레임 시간 범위로 제한됩니다. 자동 계산은 AGC가 켜진 비RAW 촬영에서 유효한 통계가 들어왔을 때의 동작입니다. AE나 히스토그램 통계가 빠지면 이전 값을 유지하고, 통계 버퍼가 취소되면 `processStats` 호출 자체가 없습니다.

[설정과 Request 객체의 참조와 수명](#d1-fig-objects) · [노출값의 생성과 사용 시점](#d30-fig-developers-request-value-path)

## 한 Request의 값 경로

AGC는 AE 평균과 히스토그램, DelayedControls에서 얻은 센서 노출·게인, Request의 제어를 입력으로 받습니다. 비RAW 처리에서 queueRequestDevice는 한 Request에 대해 `queueRequest`와 computeParams를 차례로 호출합니다. 따라서 이번 프레임의 노출·게인은 통계가 도착하기 전에 prepare에서 정해집니다.

processStats가 새로 계산한 자동 값은 activeState에 저장됩니다. 같은 호출의 setControls는 새 값이 아니라 해당 frameContext에 이미 정해 둔 값을 보냅니다. Request를 여러 개 미리 넣었다면 먼저 준비된 Request에는 새 계산이 반영되지 않습니다.

AGC가 활성인 비RAW 구성에서 유효한 통계가 도착한 경우입니다.

### <a id="d30-fig-developers-request-value-path"></a>노출값의 생성과 사용 시점

```mermaid
flowchart TB
  v1["접수 · 제어 상태 기록 · queueRequest가 모드와 수동 값을 반영합니다."]
  v2["준비 · 이번 값 확정 · prepare가 자동 항목을 activeState의 자동 값으로 채웁니다."]
  v1 --> v2
  v3["통계 · 자동 상태 갱신 · processStats가 다음 값을 계산하고 이번 값을 메타데이터와 센서 제어로 보냅니다."]
  v2 --> v3
  v4["이후 · 갱신 값 사용 · 뒤에 실행되는 prepare가 새 자동 값을 읽습니다."]
  v3 --> v4
```

## helper와 tuning의 전제

`CameraSensorHelper`는 센서의 게인 코드를 실제 배율로 바꾸고, 출력할 때 배율을 다시 코드로 바꿉니다. RkISP1 IPA는 helper를 만들지 못하면 초기화에서 `-ENODEV`를 반환합니다. libipa에 helper가 없을 때의 AgcMSV 분기가 있어도 이 초기화에서는 도달하지 않습니다. helper는 있고 노출 여유 값만 없으면 경고를 남기고 4라인을 사용합니다.

튜닝 파일을 열거나 해석하지 못하거나, version이 1이 아니거나, algorithms 항목이 없으면 초기화에 실패합니다. 측광 모드를 하나도 읽지 못하면 matrix 가중치를 기본으로 씁니다. 이 장의 설명은 tuning에서 AGC가 활성인 구성을 전제하며, AGC가 빠지거나 꺼진 구성의 동작은 다루지 않습니다.

## 모드 지정과 수동 값 수용

AgcAlgorithm의 `queueRequest`는 AeEnable을 직접 읽지 않습니다. 그 전에 `Camera::patchControlList`가 AeEnable을 ExposureTimeMode와 AnalogueGainMode로 바꿉니다. 카메라가 광고하는 모드에만 채우며, 같은 Request에 직접 지정한 모드가 있으면 그 모드를 유지합니다.

ExposureTime과 AnalogueGain은 해당 항목이 Manual일 때만 저장됩니다. 모드 전환과 값을 같은 Request에 넣으면 그 값을 바로 씁니다. Auto 상태에서 보낸 값은 무시되고 나중을 위해 보관되지도 않습니다. 수동 노출 시간은 라인 수로 바뀐 뒤 프레임 시간 범위에 맞게 제한됩니다.

## 한쪽 수동의 결정 주체

노출과 게인의 모드는 서로 독립입니다. 통계를 처리할 때 AGC는 수동인 항목의 상한과 하한을 같은 값으로 두고, 자동인 항목만 센서나 프레임 시간의 범위에서 정합니다.

그래서 노출 시간을 고정해도 장면이 변하면 게인이 따라 움직일 수 있습니다. 밝기를 정하는 두 값을 모두 앱이 정해야 한다면 두 모드를 함께 Manual로 지정합니다.

| 모드 조합 | 노출 시간 | 아날로그 게인 |
| --- | --- | --- |
| 둘 다 Auto | AGC | AGC |
| 노출만 Manual | 앱의 수동 상태 | AGC |
| 게인만 Manual | AGC | 앱의 수동 상태 |
| 둘 다 Manual | 앱의 수동 상태 | 앱의 수동 상태 |

## 초기값과 값 없는 전환

수동 상태의 초기값은 노출이 센서 기본값이고 게인이 센서 최소 배율입니다. 광고되는 AnalogueGain 기본값과 같다고 가정하면 안 됩니다. 자동을 허용하지 않는 구성은 이 초기값에서 수동으로 시작합니다.

Auto에서 Manual로 바꾸면서 값을 주지 않으면 전환 플래그가 기록되고, prepare가 그 시점의 자동 값을 수동 값으로 복사합니다. 첫 Request에서 전환했고 아직 통계를 처리하지 않았다면 복사되는 값도 초기값입니다. 앱이 마지막으로 받은 메타데이터와 같다는 보장은 없습니다.

자동 상태에서 수동 값을 넣지 않고 모드만 바꾸는 비RAW Request입니다.

### 값 없는 수동 전환의 값 복사

```mermaid
flowchart TB
  v1["접수 · 전환 플래그 기록 · queueRequest가 값이 없는 전환임을 frameContext에 남깁니다."]
  v2["준비 · 자동 값 복사 · prepare가 현재 자동 값을 수동 상태와 이번 프레임에 씁니다."]
  v1 --> v2
  v3["후속 · 수동 값 유지 · 다음 Request는 새 값을 주기 전까지 복사된 값을 씁니다."]
  v2 --> v3
```

## 자동 복귀의 시작값

Manual에서 Auto로 돌아갈 때 수동 값을 자동 상태로 복사하는 코드는 없습니다. prepare는 activeState에 있는 자동 값을 읽습니다. 이 값은 수동 제한 아래에서 통계를 처리하며 갱신됩니다.

수동 구간의 통계가 아직 처리되지 않았다면 마지막 수동 값에서 시작한다는 제어 계약이 성립하지 않을 수 있습니다. IPA의 stop은 frameContext만 지우므로, 다시 configure하지 않고 재시작하면 activeState의 모드와 값이 남습니다. 첫 Request라고 해서 항상 초기값인 것은 아닙니다.

수동으로 촬영하던 비RAW 세션이 Auto를 지정하는 경우입니다.

### 자동 복귀 때의 상태 의존

```mermaid
flowchart TB
  v1["수동 · 통계 처리 확인 · 수동 제한 아래 유효 통계를 처리하면 자동 값이 갱신되고, 처리하지 않으면 이전 값이 유지됩니다."]
  v2["접수 · 자동 모드 기록 · queueRequest는 수동 값을 자동 상태로 옮기지 않습니다."]
  v1 --> v2
  v3["준비 · 저장된 값 사용 · prepare가 그때까지 갱신된 자동 값을 씁니다."]
  v2 --> v3
```

## 제어 계약과 구현의 차이

제어 정의는 앱이 기대할 의미를 설명하고, RkISP1의 실제 동작은 AGC 코드가 정합니다. 두 설명이 갈리는 지점은 제품 시험에서 따로 확인해야 합니다.

AgcAlgorithm은 수동 게인을 범위 제한하거나 센서 코드 단위로 맞추지 않은 채 frameContext에 둡니다. 센서에는 helper가 변환한 코드가 전달되므로 요청한 배율과 센서 배율이 다를 수 있습니다.

| 항목 | 제어 계약 | 현재 구현 |
| --- | --- | --- |
| 메타데이터 노출값 | 센서에 적용한 값 | frameContext에 정한 값 |
| 자동 복귀 | 마지막 수동 값에서 시작 | 저장된 자동 상태 사용 |
| AeState | AGC 상태 보고 | libipa 메타데이터에서 설정하지 않음 |

## 통계 공백과 호출 누락

processStats가 호출됐지만 AE나 히스토그램 통계가 빠졌다면 새 자동 값을 계산하지 않고 이전 자동 상태를 유지합니다. 프레임 시간 처리와 메타데이터 작성, 센서 제어 전달은 계속합니다.

통계 버퍼가 취소된 경우는 다릅니다. statBufferReady가 metadataProcessed만 표시하고 processStats를 호출하지 않습니다. Request는 완료 조건을 채울 수 있지만 AGC 메타데이터가 있다고 가정하면 안 됩니다.

| 상황 | 자동 상태 | AGC 메타데이터와 센서 전달 |
| --- | --- | --- |
| 유효 통계 | 새로 계산 | 수행 |
| 통계 항목 누락 | 이전 값 유지 | 수행 |
| 통계 버퍼 취소 | 갱신 없음 | 호출 누락 |

## 노출 메타데이터의 해석 한계

메타데이터의 ExposureTime과 AnalogueGain은 frameContext의 AGC 값으로 작성합니다. DelayedControls에서 읽어 frameContext의 센서에 둔 값은 AGC 계산의 입력이며 이 두 메타데이터의 출처가 아닙니다. 따라서 메타데이터만으로 센서 적용을 확인할 수 없습니다.

압축을 지원하는 구성에서는 quantizationGain이 ISP에도 반영되므로 AnalogueGain을 영상 전체의 게인으로 읽으면 안 됩니다. 또한 setControls에 넘기는 프레임 번호는 아직 센서 지연을 충분히 반영한다고 볼 수 없으므로, 이 번호만으로 값이 적용되는 프레임을 단정하면 안 됩니다.

## RAW 세션의 수동 제한

RAW 세션은 자동 제어를 허용하지 않고 두 모드에 Manual만 광고합니다. `queueRequest`가 수동 상태를 frameContext에 넣으며, queueRequestDevice는 computeParams를 호출하지 않습니다.

취소되지 않은 영상 버퍼가 도착하면 통계 없이 processStats를 호출해 프레임 시간, 메타데이터, 센서 제어를 처리합니다. 영상 버퍼가 취소되면 이 호출도 없습니다. 비RAW 세션의 자동 동작 시험 결과를 RAW 세션에 옮기지 않습니다.

[ISP 지원 범위와 노출·게인 전환 시험](#d5-vendor-exposure-tests) · [센서 모드](#doc-17) · [IPA 선택과 격리](#doc-27) · [제어 적용 지연](#doc-28) · [ISP 완료 조건](#doc-29)

<a id="doc-31"></a>

For Developers

# GStreamer caps와 스트림 재협상

검토용 문서

하류는 파이프라인에서 영상을 이어받는 뒤쪽 요소입니다. caps는 영상 포맷과 크기 같은 조건을 적은 설명입니다. 하류가 caps를 받을 수 있다고 답해도 화면에 영상이 나오지 않을 수 있습니다. 수락 조회는 한 단계일 뿐입니다. 이후에도 caps 전달, 버퍼 준비, 카메라 시작, 촬영 한 건을 나타내는 Request 제출과 프레임 전달이 남아 있습니다.

패드는 GStreamer 요소의 연결 지점입니다. 상대 패드는 거기에 연결된 반대편 패드입니다. 풀은 버퍼를 미리 마련해 빌려 주고 돌려받는 곳입니다. `libcamerasrc`는 소스 패드마다 스트림 하나를 맡겨 상대의 caps를 조회합니다. 카메라를 설정한 뒤에는 풀의 버퍼를 Request에 담아 제출합니다. 영상 한 줄의 시작점에서 다음 줄의 시작점까지의 바이트 간격인 stride도 살펴볼 값입니다. 실행 중 재협상도 같은 협상 함수를 쓰지만 실패한 뒤의 진행은 최초 협상과 다릅니다.

[설정과 Request 객체의 참조와 수명](#d1-fig-objects) · [조정된 설정의 협상 순서](#d31-fig-developers-adjusted-result-acceptance)

## caps와 스트림 설정의 변환

협상의 중심은 gst_libcamera_src_negotiate입니다. 패드마다 gst_libcamera_stream_formats_to_caps로 지원 후보를 만들고, 이를 필터로 gst_pad_peer_query_caps를 호출합니다. 결과가 비어 있으면 협상은 실패합니다. 후보가 있으면 gst_libcamera_configure_stream_from_caps가 하나를 골라 `StreamConfiguration`에 옮깁니다.

크기는 기본 설정과 가까운 값을 고르지만, 너비와 높이가 고정된 후보가 있으면 범위 후보보다 먼저 씁니다. 가까운 정도는 너비 차이와 높이 차이의 곱으로 계산하므로 한 변만 같아도 차이가 0이 됩니다. 원하는 크기가 분명하면 하류 caps에 너비와 높이를 함께 지정하는 편이 좋습니다.

포맷 이름도 그대로 옮기면 안 됩니다. 예를 들어 GStreamer의 RGB는 libcamera의 BGR888에 대응합니다. 각 패드 caps의 첫 구조에서 framerate를 읽으며, 분수 필드가 없으면 30fps를 사용합니다. 패드가 여럿이면 마지막으로 처리한 패드의 값이 남습니다. FrameDurationLimits를 지원하지 않으면 경고 후 해당 제어 설정을 건너뛰고, 지원하면 시간 범위로 제한합니다.

| caps 항목 | 옮겨지는 설정 |
| --- | --- |
| 포맷 | `pixelFormat` |
| width와 height | size |
| colorimetry | colorSpace |
| framerate | FrameDurationLimits 제어 |

## 조정 결과의 적용과 caps 수락

하류가 1280x720을 요청해도 validate가 다른 크기로 조정할 수 있습니다. 가령 크기만 1280x960으로 바뀌고 스트림 설정 수는 그대로라면 상태는 `Adjusted`이고, 요소는 정보 메시지를 남긴 뒤 조정된 설정으로 `Camera::configure`를 호출합니다. `Invalid`이거나 설정 호출이 실패하면 협상은 거기서 끝납니다. 다만 `Adjusted`에서는 validate가 스트림 설정을 제거해 수가 줄어들 수도 있으며, 이 경우는 예외입니다. 요소가 설정 수와 패드 수를 assert로 비교하는 시점은 최초 generateConfiguration 직후이고, configure가 성공한 뒤에는 개수를 다시 검사하지 않고 패드 수만큼 설정에 접근합니다. 설정 수가 패드 수보다 적으면 범위를 벗어난 접근이 되어 동작이 정의되지 않으므로, 협상 실패 반환이나 버스 오류 같은 정상적인 오류 통지를 보장할 수 없습니다. 따라서 제품에 필요한 출력 수가 validate 뒤에도 보존되는 조합만 지원하고, 모든 패드에 허용한 caps의 영상이 계속 도착하는지를 제품에서 확인해야 합니다.

gst_pad_peer_query_accept_caps는 상태가 `Adjusted`일 때만 호출합니다. 이때는 카메라 설정이 이미 적용된 뒤이므로, 하류가 거절해도 카메라가 이전 설정으로 돌아간다고 볼 수 없습니다. 패드가 여럿이면 앞 패드에는 새 caps가 전달된 뒤 뒤 패드에서 실패할 수도 있습니다.

조회를 통과해도 gst_pad_push_event, 할당자 생성, 필요한 복사용 풀의 준비가 남습니다. 어느 하나가 실패하면 협상 함수는 `false`를 반환합니다.

validate 결과가 `Adjusted`인 경우입니다.

### <a id="d31-fig-developers-adjusted-result-acceptance"></a>조정된 설정의 협상 순서

```mermaid
flowchart TB
  v1["검증 · 설정 후보 조정 · validate가 요청한 값의 일부를 바꿉니다."]
  v2["설정 · 카메라 설정 적용 · Camera::configure가 조정된 설정을 적용합니다."]
  v1 --> v2
  v3["조회 · 패드 수락 확인 · 각 패드의 수락 여부를 조회합니다. 앞 패드에 전달한 뒤 뒤 패드가 거절할 수 있습니다."]
  v2 --> v3
  v4["전달 · caps 이벤트 전송 · 수락 조회 직후 해당 패드에 새 caps를 보내고 다음 패드에서 조회와 전달을 반복합니다."]
  v3 --> v4
  v5["할당 · 버퍼와 풀 준비 · 할당에 성공해야 협상이 끝납니다."]
  v4 --> v5
```

## 실행 중 재협상과 실패 통지

스트리밍 작업은 gst_pad_check_reconfigure로 패드의 재협상 요청을 확인합니다. 요청이 있어도 곧바로 카메라를 멈추지는 않습니다. 현재 caps를 필터로 상대를 조회해 결과가 비었거나 첫 번째 구조가 현재와 다를 때만 `Camera::stop`, clearRequests, 재협상을 차례로 수행합니다.

최초 협상이 실패하면 initControls\_를 비우고 오류를 알린 뒤 작업을 멈추고 반환합니다. 실행 중 실패에도 GST_ELEMENT_FLOW_ERROR와 gst_task_stop이 호출되지만 return이 없습니다. gst_task_stop은 지금 실행 중인 함수를 끝내지 않으므로, 같은 반복에서 `Camera::start`와 Request 제출, 완료 Request 처리로 계속 진행합니다.

이때 `Camera::start`의 반환값은 확인하지 않습니다. 따라서 호출했다는 사실로 카메라가 다시 시작됐다고 판단하면 안 됩니다. 오류를 받은 앱은 파이프라인을 내릴지, 조건을 바꿔 다시 구성할지 정해야 합니다.

하류로 버퍼를 보낸 결과가 NOT_NEGOTIATED인 경로는 따로 있습니다. 재협상 표시가 있는 패드가 하나라도 있으면 이후 반복에서 위 조건을 다시 검사합니다. 표시가 없으면 작업을 멈추며, 이 분기 자체는 요소 오류 메시지를 게시하지 않습니다.

실행 중 협상 함수가 `false`를 반환한 경우입니다.

| 실패 후 동작 | 최초 협상 | 실행 중 재협상 |
| --- | --- | --- |
| 오류 통지와 작업 중지 호출 | 수행 | 수행 |
| 함수의 즉시 반환 | 반환 | 반환하지 않음 |
| 같은 흐름의 카메라 시작 | 호출하지 않음 | 호출함 |

### 재협상 실패 뒤의 같은 반복

```mermaid
flowchart TB
  v1["중지 · 캡처 중지 · 카메라를 멈추고 완료 큐를 비웁니다."]
  v2["실패 · 오류와 중지 요청 · 오류를 알리고 작업 중지를 요청합니다."]
  v1 --> v2
  v3["시작 · 카메라 시작 호출 · 반환값을 확인하지 않습니다."]
  v2 --> v3
  v4["제출 · Request 생성과 제출 · 작업 함수가 계속 실행됩니다."]
  v3 --> v4
```

## 버퍼 풀과 Request 제출

`GstLibcameraSrcState::queueRequest`는 createRequest로 Request를 만들고 RequestWrap에 맡깁니다. 이어서 모든 패드의 풀에서 버퍼를 얻어 담습니다. 하나라도 얻지 못하면 `-ENOBUFS`를 반환하며, RequestWrap이 소멸하면서 이미 담은 버퍼의 참조를 풀고 Request도 정리합니다. 작업은 버퍼 반환 신호나 다른 Request의 완료가 다시 깨울 때까지 기다릴 수 있습니다.

Request 생성에 실패하면 `-ENOMEM` 분기에서 자원 오류를 알리고 작업을 멈춘 뒤 바로 반환합니다. createRequest는 `Configured` 상태에서도 허용되지만 `Camera::queueRequest`는 `Running` 상태를 요구합니다. 그러므로 생성 성공은 제출 성공을 뜻하지 않습니다.

요소는 `Camera::queueRequest`의 반환값도 확인하지 않고 RequestWrap을 큐에 넣은 뒤 0을 반환합니다. 제출이 거부되면 그 Request의 완료 신호를 기대할 근거가 없으며, 담긴 버퍼가 큐에 묶일 수 있습니다. 영상이 없을 때는 libcamera 로그의 제출 거부와 완료 신호를 함께 확인하세요.

정상 제출된 Request가 완료되면 processRequest가 버퍼를 하류로 보냅니다. 하류가 비디오 메타를 지원하지 않고 Stride가 다르면 그 전에 별도 풀의 버퍼로 복사합니다.

일부 패드의 버퍼를 얻은 뒤 다음 패드에서 실패한 경우입니다.

### 버퍼 부족 시의 요청 정리

```mermaid
flowchart TB
  v1["생성 · Request 생성 · RequestWrap이 Request를 소유합니다."]
  v2["획득 · 패드별 버퍼 확보 · 얻은 버퍼를 차례로 Request에 담습니다."]
  v1 --> v2
  v3["실패 · 풀 획득 중단 · -ENOBUFS를 반환하고 제출하지 않습니다."]
  v2 --> v3
  v4["정리 · 보유 자원 해제 · 담았던 버퍼의 참조와 Request를 정리합니다."]
  v3 --> v4
  v5["대기 · 다음 신호 대기 · 반환이나 완료 신호가 작업을 다시 깨웁니다."]
  v4 --> v5
```

[GStreamer 출력 조합과 재협상 시험](#d6-vendor-gst-test) · [스트림 후보와 경로](#doc-16) · [Request 제출과 완료](#doc-21) · [Request 취소와 재사용](#doc-23) · [재설정 실패](#doc-24)

[GStreamer 샘플 수명](#doc-32)

<a id="doc-32"></a>

For Developers

# GStreamer 샘플이 유지하는 메모리의 수명

검토용 문서

앱이 샘플 하나를 보관한 채 libcamerasrc를 NULL 상태로 내렸는데 프레임 메모리가 남아 있을 수 있습니다. 샘플에 연결된 GstMemory가 할당자를 참조하는 동안에는 그 아래의 버퍼 할당 객체도 유지되기 때문입니다. 따라서 NULL 전환을 메모리 회수 시점으로 볼 수 없으며, 전환 뒤에도 픽셀을 계속 읽을 수 있는지는 따로 확인해야 합니다.

[설정과 Request 객체의 참조와 수명](#d1-fig-objects) · [Request 사이의 GstBuffer 포인터 인계](#d32-fig-developers-cookie-buffer-handoff)

## 샘플 보유와 복사에 따른 원본 메모리 수명

먼저 보관한 샘플이 어느 메모리를 가리키는지 구분해야 합니다. 샘플은 영상 데이터를 담은 GstBuffer를 가리키고, 버퍼는 하나 이상의 GstMemory를 연결합니다. 원본 경로에서는 이 메모리가 libcamerasrc가 할당한 카메라 프레임의 플레인입니다.

별도 복사 경로에서는 `processRequest()`가 video pool의 버퍼에 프레임을 복사합니다. 그다음 원본 GstBuffer의 참조를 바로 해제하고 복사본을 downstream으로 보냅니다. 이때 앱이 복사본을 보관해도 그 복사본이 원본 프레임을 붙잡지는 않습니다.

video pool은 카메라와 GstVideoInfo의 Stride가 다르고, 포맷이 ENCODED가 아니며, downstream의 video meta 지원이 확인되지 않을 때 만듭니다. 앱이 복사 여부를 직접 고르는 속성은 확인되지 않습니다. 샘플이 버퍼를 참조하는 규칙은 GStreamer의 동작이므로 사용하는 버전에서 확인해야 합니다.

| 전달 경로 | downstream이 받는 메모리 | 원본 프레임의 참조 |
| --- | --- | --- |
| 원본 | 카메라 플레인을 감싼 GstMemory | 받은 쪽이 보유하는 동안 남습니다. |
| 별도 복사 | video pool 버퍼의 메모리 | 복사 뒤 소스가 원본 버퍼를 해제합니다. |

## cookie를 통한 GstBuffer 인계

Request가 완료되었을 때 어느 GstBuffer를 내보낼지는 cookie로 찾습니다. `queueRequest()`에서 호출한 RequestWrap의 `attachBuffer()`는 `FrameBuffer`를 Request에 추가하고, cookie에 GstBuffer 포인터를 저장합니다. 완료 뒤에는 `processRequest()`가 `detachBuffer()`로 포인터를 꺼내고 cookie를 0으로 바꿉니다.

qdata는 방향과 역할이 다릅니다. cookie는 `FrameBuffer`에서 GstBuffer를 찾고, qdata는 GstMemory에서 그 플레인을 관리하는 FrameWrap을 찾습니다. `attachBuffer()`는 첫 GstMemory의 qdata를 거쳐 `FrameBuffer`를 얻습니다.

취소된 Request나 버퍼 부족으로 제출하지 못한 요청은 `detachBuffer()`까지 가지 않습니다. 이때는 RequestWrap 소멸자가 cookie에 남은 GstBuffer의 참조를 해제합니다.

요청이 제출되고 정상 완료되는 경우입니다.

### <a id="d32-fig-developers-cookie-buffer-handoff"></a>Request 사이의 GstBuffer 포인터 인계

```mermaid
flowchart TB
  v1["획득 · 풀에서 버퍼 확보 · GstBuffer에 프레임의 모든 플레인 메모리가 붙습니다."]
  v2["제출 전 · attachBuffer 호출 · cookie가 GstBuffer 포인터를 보관합니다."]
  v1 --> v2
  v3["완료 · requestCompleted 처리 · RequestWrap이 완료 큐로 이동합니다."]
  v2 --> v3
  v4["처리 · detachBuffer 호출 · 포인터를 넘겨받고 cookie를 0으로 바꿉니다."]
  v3 --> v4
```

## 풀·할당자의 참조와 플레인 회수

`gst_libcamera_allocator_new()`는 스트림의 `FrameBuffer`마다 FrameWrap을 만듭니다. FrameWrap은 플레인별 GstMemory를 만들며, DONT_CLOSE 지정 때문에 이 메모리 객체는 fd를 닫지 않습니다. `gst_libcamera_allocator_prepare_buffer()`는 메모리를 GstBuffer에 붙일 때마다 미반환 수와 할당자 참조를 하나씩 늘립니다.

GstMemory의 마지막 참조가 해제되면 `gst_libcamera_allocator_release()`가 객체를 다시 살리고 할당자 참조를 내립니다. 두 플레인 프레임에서 하나만 반환되면 FrameWrap은 아직 사용 중입니다. 둘 다 반환되어야 할당자의 FrameWrap 큐로 돌아갑니다.

GstLibcameraPool의 큐에는 GstBuffer라는 껍데기 객체가 따로 있습니다. 버퍼가 풀에 반환될 때 reset_buffer는 메모리를 모두 떼어 냅니다. 껍데기가 돌아와도 다른 참조가 GstMemory를 붙잡고 있으면 프레임은 다시 쓸 수 없습니다. FrameWrap의 큐 복귀도 재사용 준비일 뿐 실제 메모리 해제는 아닙니다.

원본 프레임의 플레인이 두 개이고 마지막 참조가 차례로 해제되는 경우입니다.

### 두 플레인 프레임의 반환

```mermaid
flowchart TB
  v1["부착 · 두 메모리 연결 · 미반환 플레인은 두 개입니다."]
  v2["첫 반환 · 한 메모리의 참조 종료 · 하나가 남아 FrameWrap은 큐로 가지 않습니다."]
  v1 --> v2
  v3["끝 반환 · 나머지 참조 종료 · FrameWrap이 큐로 돌아가 다시 사용할 수 있습니다."]
  v2 --> v3
```

## NULL 전환 뒤의 메모리 유지와 시험 한계

스트리밍 task를 떠나는 `gst_libcamera_src_task_leave()`는 카메라를 중지하고 완료 큐를 비운 뒤, 패드의 풀과 소스 요소의 할당자 참조를 해제합니다. 샘플의 메모리가 남긴 할당자 참조는 이 정리와 별개입니다. 할당자는 `FrameBufferAllocator`와 `CameraManager` 참조를 유지하고, `FrameBufferAllocator`는 Camera 참조를 유지합니다.

할당자의 마지막 참조가 끝나면 dispose에서 큐의 FrameWrap을 삭제합니다. 이어지는 finalize에서 `FrameBufferAllocator`를 삭제하고 마지막으로 `CameraManager` 참조를 삭제합니다.

gstreamer_memory_lifetime_test는 샘플을 보유한 채 NULL로 전환한 뒤 `cleanup()`에서 해제할 때 충돌이 없는지 봅니다. 전환 뒤 map이나 픽셀 읽기를 하지 않고 회수량도 재지 않습니다. 시험 도우미의 ASan 기본 옵션은 누수 검출도 끕니다. 읽기 안전성, 픽셀 보존, 메모리 회수는 이 시험만으로 확인되지 않습니다.

원본 메모리를 가진 샘플이 마지막 할당자 사용자가 되는 경우입니다.

### 보관 샘플이 남은 종료 순서

```mermaid
flowchart TB
  v1["NULL · 소스 요소 정리 · 샘플의 메모리가 할당자를 계속 참조합니다."]
  v2["해제 · 마지막 샘플 참조 종료 · 다른 보유자가 없으면 메모리가 반환됩니다."]
  v1 --> v2
  v3["정리 · 할당자 dispose · 큐의 FrameWrap을 삭제합니다."]
  v2 --> v3
  v4["최종 · 할당자 finalize · 버퍼 할당자 다음에 관리자 참조를 삭제합니다."]
  v3 --> v4
```

[GStreamer 샘플의 보관·복사 선택과 메모리 회수 시험](#d7-vendor-sample-retention) · [버퍼 할당과 등록](#doc-19) · [Request 취소와 재사용](#doc-23) · [GStreamer 재협상](#doc-31)
