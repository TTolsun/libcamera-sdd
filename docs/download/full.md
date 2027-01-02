# Camera HAL SDD · 전체 문서

17편

- **분석 기준 커밋**: `9b18b4427c28a51ceb895f92847adc5f60cfbdfd`
- **원본 사이트**: [https://ttolsun.github.io/libcamera-sdd/](https://ttolsun.github.io/libcamera-sdd/)

이 파일은 사이트의 모든 문서를 하나로 묶은 사본입니다. 만든 뒤에 바뀐 코드와 문서는 반영되지 않으므로 분석 기준 커밋을 함께 확인하세요. 인용 검사 같은 자동 검사 결과는 사람 검토 승인이 아닙니다. 문서별 검토 상태는 각 문서 끝의 문서 생성·검토 정보에 있습니다.

## 목차

1. 시작하기

   1. [문서 안내](#doc-1)
   2. [용어집](#doc-2)
2. For Vendors

   1. [새 보드의 기본 지원과 추가 구현](#doc-3)
   2. [출력 설정과 외부 버퍼 회수 및 촬영 재시작](#doc-4)
   3. [Android 카메라 열기와 결과 전달](#doc-5)
   4. [기존 V4L2 앱 연결](#doc-6)
   5. [GStreamer 출력과 샘플 수명](#doc-7)
3. For Developers

   1. [카메라 발견과 핸들러 선택](#doc-8)
   2. [스트림 후보와 경로 배정](#doc-9)
   3. [버퍼 할당과 장치 등록](#doc-10)
   4. [Request 제출과 완료](#doc-11)
   5. [중지·재설정과 Request 재사용](#doc-12)
   6. [센서 모드의 선택과 적용](#doc-13)
   7. [미디어 링크와 포맷 전파](#doc-14)
   8. [Fence 대기와 소유권 이전](#doc-15)
   9. [IPA 선택과 분리 실행 경계](#doc-16)
   10. [노출 계산과 센서 반영 시점](#doc-17)

<a id="doc-1"></a>

시작하기

# 문서 안내

검토용 문서

사진 한 장을 요청하면 앱은 바로 영상을 받을 것 같지만, 실제로는 카메라를 찾아 사용권을 얻고 영상이 돌아올 자리까지 준비해야 합니다. libcamera는 장치마다 다른 처리를 맡아 앱이 일관된 방법으로 카메라를 사용할 수 있게 합니다.

## <a id="d1-product-overview"></a>장치 차이를 덜어 주는 촬영 인터페이스

앱은 카메라를 고르고 받을 영상의 설정을 정한 뒤 촬영을 요청합니다. 카메라의 센서는 빛을 영상 데이터로 바꾸고, 영상 처리 장치인 ISP는 센서의 원본 데이터를 사용할 수 있는 영상으로 바꿉니다.

USB 웹캠으로 미리보기를 할 때 앱은 카메라를 고르고 영상 설정과 촬영을 요청합니다. libcamera가 장치별 처리를 나누어 맡으므로 앱이 웹캠마다 다른 설정 방법을 직접 구현하지 않아도 같은 공개 인터페이스를 사용할 수 있습니다.

앱은 C++ 공개 인터페이스를 직접 쓰거나 선택적인 Python 바인딩을 사용할 수 있습니다. 기존 V4L2 앱은 호환 공유 라이브러리를 `LD_PRELOAD`로 불러올 수 있지만, 호환층이 모든 V4L2 기능과 앱의 동작을 보장하지는 않습니다.

### <a id="d1-fig-stack"></a>앱에서 카메라까지의 연결 경로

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

## <a id="d1-architecture"></a>일관된 API를 위한 장치별 처리 분리

카메라 목록을 관리하는 `CameraManager`에서 시작해 `CameraManager::start`와 `CameraManager::cameras`를 확인합니다. 목록에서 고른 장치를 나타내는 Camera는 앱이 설정과 촬영을 요청하는 창구입니다. 공통 코어는 장치 종류별 처리를 맡는 `PipelineHandler`에 작업을 넘기고, 지원 클래스는 커널과의 통신과 버퍼 관리를 돕습니다.

USB 영상 장치 규격인 UVC를 따르는 웹캠에서 영상 한 장을 받는다고 생각해 보겠습니다. 앱은 촬영 작업과 영상이 담길 메모리인 버퍼를 준비해 Camera에 맡깁니다. 공통 코어를 거쳐 UVC 핸들러가 버퍼와 촬영 설정을 받아 처리하고, 영상 장치를 다루는 `V4L2VideoDevice`에 버퍼를 넘깁니다.

`V4L2VideoDevice`는 준비된 영상 메모리를 커널 드라이버가 사용할 수 있도록 등록합니다. 드라이버는 웹캠과 함께 촬영을 처리하고, 처리가 끝난 버퍼와 결과 정보를 돌려줍니다. `V4L2VideoDevice`가 이를 받아 핸들러에 알리면 libcamera가 완료를 앱에 통지합니다. 앱은 돌아온 영상의 상태를 확인한 뒤 사용할 수 있습니다.

libcamera가 모든 카메라를 지원하는 것은 아닙니다. 새 보드에는 장치를 움직이는 커널 드라이버가 있어야 하고, 해당 장치를 맡을 핸들러가 빌드에 포함되어야 합니다. 기존 핸들러와 센서 지원으로 처리할 수 있는지 먼저 확인하고 부족한 부분을 확장합니다. 센서별 게인 변환은 `CameraSensorHelper`를, 화질 조정은 튜닝 파일을 확인합니다.

다른 플랫폼에는 센서의 원본 데이터를 처리하는 영상 처리 장치 ISP와 화질 설정값을 계산하는 영상 처리 알고리즘 모듈 IPA가 필요할 수 있습니다. IPA는 필요한 플랫폼에서 ISP 제어에 참여하지만 모든 촬영에 필요한 것은 아닙니다. ISP가 내장된 센서는 IPA로 제어하지 않습니다.

### <a id="d1-fig-architecture"></a>공개 API와 장치별 처리의 책임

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

[기존 지원과 첫 프레임 확인](#d3-support-scope-classification)

## 설정 유지 기간과 Request 처리 기간

`Camera::generateConfiguration`은 영상 출력 방식의 후보를 만듭니다. `CameraConfiguration`에 담긴 `StreamConfiguration`을 검증하고 적용한 뒤 실제로 연결된 출력인 스트림을 확인합니다.

촬영 한 건을 나타내는 요청을 Request라고 합니다. 영상이 담길 메모리인 버퍼는 Request와 별개입니다. `Camera::createRequest`가 만든 Request는 호출자가 소유합니다. `Request::addBuffer`는 스트림마다 `FrameBuffer`를 최대 하나 참조하므로 Request가 완료될 때까지 버퍼를 유지해야 합니다.

선택적으로 쓰는 `FrameBufferAllocator`가 만든 버퍼는 해당 스트림을 해제하거나 할당자를 파괴하면 무효가 됩니다. 버퍼의 완료 정보인 `FrameMetadata`도 버퍼를 재사용하거나 삭제하기 전까지만 유효합니다.

### <a id="d1-fig-objects"></a>설정과 Request 객체의 참조와 수명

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

## 발견과 촬영 시작

`CameraManager::start`가 장치를 열거하면 핸들러가 자신이 맡을 장치를 찾아 카메라를 등록합니다. 목록에 보여도 `Camera::acquire`에서 독점 사용권을 얻지 못할 수 있으므로 발견과 획득을 따로 확인합니다.

`CameraConfiguration::validate`의 `Valid`는 후보가 그대로 유효하다는 뜻이고 `Adjusted`는 조정된 뒤 유효하다는 뜻입니다. `Adjusted`에서는 값이 바뀌거나 스트림이 제거될 수 있으니 앱이 결과를 받아들일 수 있는지 확인합니다. `Camera::configure`는 다시 검증했을 때 `Valid`인 설정만 받으며, `Invalid`이면 다른 후보가 필요합니다.

이어서 `Camera::configure`와 버퍼 준비, `Camera::start`의 결과를 확인합니다. 검증을 통과해도 적용은 실패할 수 있으며, UVC 장치의 검증은 스트림을 하나로 제한합니다.

### <a id="d1-fig-discovery"></a>카메라 발견부터 촬영 시작까지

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

[시작 성공과 빈 목록](#d8-normal-flow)

## UVC 요청의 접수와 완료

UVC 카메라가 실행 중이고 영상 출력 하나에 동기화 신호가 없는 버퍼 하나를 보낸다고 가정합니다. `Camera::queueRequest`가 0을 반환하면 촬영 작업을 비동기 처리에 넘긴 것입니다. 아직 장치 등록이나 촬영이 성공했다는 뜻은 아닙니다. 이후 장치 등록이 실패하면 끝나지 않은 버퍼와 Request는 취소되어 완료 처리됩니다.

처리된 버퍼는 `V4L2VideoDevice`가 되돌려 받아 `bufferReady`로 핸들러에 알립니다. 핸들러는 `PipelineHandler::completeBuffer`로 버퍼 완료를 알리고 `PipelineHandler::completeRequest`로 요청을 별도로 완료합니다. 마지막 버퍼가 완료되어도 요청이 자동으로 완료되지는 않습니다. 앱은 `bufferCompleted`와 `requestCompleted` 통지를 받은 뒤에도 Request 상태와 `FrameBuffer` 메타데이터에서 취소나 오류를 확인해야 합니다.

버퍼를 써도 되는 시점을 알리는 동기화 신호인 Fence가 있는 경우 앞 Request의 준비가 끝나지 않으면 뒤 Request도 기다립니다. 준비 실패나 시간 초과로 취소된 Request가 완료된 뒤 버퍼에 Fence가 남아 있다면 `FrameBuffer::releaseFence`로 회수해 처리합니다. 회수만으로 이전 버퍼 사용이 끝나는 것은 아니므로 안전하게 사용할 수 있는지 확인한 뒤 재사용합니다.

### <a id="d1-fig-frame"></a>UVC의 한 프레임 Request와 완료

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

[UVC 요청의 접수와 제출](#d11-request)

## RkISP1 통계와 센서 제어

이번에는 센서 신호가 CSI 수신부를 거치고 별도 왜곡 보정 장치 없이 처리 영상을 받는 RkISP1 비RAW 경로를 봅니다. 영상의 밝기와 색이 기대와 다를 때는 영상에서 모은 통계가 이후 센서 제어로 어떻게 이어지는지 확인할 수 있습니다.

`PipelineHandlerRkISP1::statBufferReady`는 통계 버퍼와 센서 제어 이력을 `IPARkISP1::processStats`에 전달합니다. 이 함수가 활성 알고리즘을 실행하면 센서 제어와 Request 결과 정보인 메타데이터가 전달됩니다.

DelayedControls는 센서별 지연과 프레임 시작을 고려해 제어를 적용하지만 정확한 적용 프레임은 단정할 수 없습니다. Request 완료에는 모든 Request 버퍼와 메타데이터 처리, 비RAW 매개변수 회수가 필요하므로 지연을 살필 때 `PipelineHandlerRkISP1::tryCompleteRequest`도 확인합니다.

### <a id="d1-fig-feedback"></a>RkISP1 비RAW 영상의 제어 되먹임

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

[이번 요청과 다음 자동 계산값](#d17-request-value-path)

## 첫 실행과 문서 기준

시험 프로그램 cam에서 먼저 cam -l로 번호가 붙은 카메라를 찾습니다. 목록이 비어 있어도 미지원으로 단정하지 말고 연결과 드라이버, 핸들러의 빌드 포함 여부와 시도 여부, 접근 권한을 확인합니다.

1번 카메라라면 cam -c 1의 Using camera 출력으로 획득과 세션 구성을 확인합니다. 이어서 cam -c 1 `--capture=1`을 실행하고 seq와 bytesused가 담긴 완료 줄을 찾습니다. 시작 안내만으로 완료를 판정할 수 없고 완료 줄만으로 영상 내용이나 표시 성공도 알 수 없습니다.

이 설명은 공개 libcamera v0.8.0의 커밋 9b18b442를 기준으로 한 AI 생성 비공식 설계 문서입니다. 릴리스 사이의 API와 ABI 호환은 보장되지 않으므로 실제 제품의 버전과 장치에서 지원과 동작을 다시 확인합니다.

## 고객사 구현 경로

제품이 기본으로 처리하는 동작과 고객사가 장치에 맞게 구현할 지점을 구분합니다.

[보드 지원 범위와 구현 지점](#doc-3) · [설정·외부 버퍼 회수·재시작](#doc-4) · [Android 카메라 연동](#doc-5) · [V4L2 앱 연결](#doc-6) · [GStreamer 출력](#doc-7)

## 신입 개발자의 한 프레임 경로

한 프레임의 Request와 버퍼를 따라가며 각 구성 요소의 책임과 결과가 돌아오는 과정을 이해할 수 있습니다.

[카메라 발견과 핸들러](#doc-8) · [스트림과 경로 배정](#doc-9) · [버퍼 할당과 등록](#doc-10) · [Request 제출과 완료](#doc-11) · [중지와 Request 재사용](#doc-12) · [센서 모드](#doc-13) · [미디어 링크와 포맷](#doc-14) · [Fence와 소유권](#doc-15) · [IPA 분리와 실행 경계](#doc-16) · [노출 계산과 반영](#doc-17)

<a id="doc-2"></a>

시작하기

# 용어집

검토용 문서

**문서에 나오는 약어와 분야 용어의 뜻을 모았습니다.**

본문에서 밑줄이 그어진 용어를 누르면 그 자리에서 뜻을 볼 수 있습니다. 문서 찾기에서 용어 이름으로 검색할 수도 있습니다.

<details open>
<summary>분야별로 찾기</summary>

<details open>
<summary>카메라 구조 · 81</summary>

[Active Route](#d2-term-active-route)[AF](#d2-term-af)[AGC](#d2-term-agc)[Android Framework](#d2-term-android-프레임워크)[AWB](#d2-term-awb)[Bridge](#d2-term-bridge)[bufferCount](#d2-term-buffercount)[Camera List (Snapshot)](#d2-term-camera-list-snapshot)[CameraConfiguration](#d2-term-cameraconfiguration)[CameraManager](#d2-term-cameramanager)[Candidate Path](#d2-term-candidate-path)[Channel](#d2-term-channel)[Competing Link](#d2-term-경쟁-링크)[Control](#d2-term-control)[ControlList](#d2-term-controllist)[Crossbar](#d2-term-crossbar)[CSI](#d2-term-csi)[D-PHY](#d2-term-d-phy)[Dedicated Handler](#d2-term-전용-handler)[DeviceMatch](#d2-term-devicematch)[DQBUF](#d2-term-dqbuf)[EXTERNAL](#d2-term-external)[Facing](#d2-term-facing)[Frame](#d2-term-frame)[Frame Rate](#d2-term-frame-rate)[Generic Handler](#d2-term-범용-handler)[GlobalConfiguration](#d2-term-globalconfiguration)[Graph](#d2-term-graph)[HAL](#d2-term-hal)[Immutable Link](#d2-term-immutable-link)[Internal Pipe](#d2-term-내부-pipe)[IPA](#d2-term-ipa)[IPU3](#d2-term-ipu3)[IPU6](#d2-term-ipu6)[ISI](#d2-term-isi)[ISI Channel](#d2-term-isi-채널)[ISP](#d2-term-isp)[lc-compliance](#d2-term-lc-compliance)[libcamera](#d2-term-libcamera)[Main Path / Self Path](#d2-term-main-path-self-path)[Media Bus Code](#d2-term-media-bus-code)[Media Device](#d2-term-media-device)[Media Entity](#d2-term-media-entity)[Media Graph](#d2-term-media-graph)[Media Link](#d2-term-media-link)[MediaDevice](#d2-term-mediadevice)[Metadata](#d2-term-metadata)[MIPI](#d2-term-mipi)[Mode](#d2-term-mode)[NOT_PRESENT](#d2-term-not_present)[NXP](#d2-term-nxp)[Pad](#d2-term-pad)[params](#d2-term-params)[Params Block](#d2-term-params-block)[Pipe](#d2-term-pipe)[Pipeline](#d2-term-pipeline)[Pipeline Handler](#d2-term-pipeline-handler)[PiSP](#d2-term-pisp)[Preferred Pipeline List](#d2-term-preferred-pipeline-list)[PRESENT](#d2-term-present)[REGISTER_PIPELINE_HANDLER](#d2-term-register_pipeline_handler)[Resource Cost](#d2-term-자원-비용)[RK3399](#d2-term-rk3399)[RkISP1](#d2-term-rkisp1)[Route](#d2-term-route)[Selection API](#d2-term-selection-api)[Sink](#d2-term-sink)[Sink Pad](#d2-term-sink-pad)[SoC](#d2-term-soc)[Source Pad](#d2-term-source-pad)[stats](#d2-term-stats)[StreamConfiguration](#d2-term-streamconfiguration)[Streaming](#d2-term-streaming)[STREAMOFF](#d2-term-streamoff)[Subdev Stream](#d2-term-subdev-stream)[TryFormat](#d2-term-tryformat)[Tuning File](#d2-term-tuning-file)[USB](#d2-term-usb)[UVC](#d2-term-uvc)[V4L2 Control](#d2-term-v4l2-control)[VC4](#d2-term-vc4)

</details>

<details open>
<summary>촬영과 Request 처리 · 52</summary>

[Acquisition (acquire)](#d2-term-acquisition-acquire)[Algorithm](#d2-term-algorithm)[API](#d2-term-api)[Application](#d2-term-application)[bind](#d2-term-bind)[Callback](#d2-term-callback)[CameraConfigured](#d2-term-cameraconfigured)[CameraRunning](#d2-term-camerarunning)[CameraSession](#d2-term-camerasession)[CameraStopping](#d2-term-camerastopping)[Capture](#d2-term-capture)[CPU](#d2-term-cpu)[DEBUG](#d2-term-debug)[Dependency Node](#d2-term-의존-노드)[Exit Code](#d2-term-종료-코드)[Export](#d2-term-export)[Flag](#d2-term-flag)[Formatter](#d2-term-포매터)[Frame Completion](#d2-term-frame-completion)[Framework](#d2-term-framework)[Handler](#d2-term-handler)[Hardware](#d2-term-hardware)[Hardware Revision](#d2-term-하드웨어-리비전)[ID](#d2-term-id)[Import](#d2-term-import)[Index](#d2-term-index)[Interface](#d2-term-interface)[LIBCAMERA_LOG_LEVELS](#d2-term-libcamera_log_levels)[Library](#d2-term-library)[LOG](#d2-term-log)[match](#d2-term-match)[Meson](#d2-term-meson)[Module](#d2-term-module)[Node](#d2-term-node)[Open Source](#d2-term-open-source)[Parameter](#d2-term-parameter)[Platform](#d2-term-플랫폼)[Queueing](#d2-term-queueing)[Register](#d2-term-register)[Regular Expression](#d2-term-정규식)[Release (release)](#d2-term-release-release)[Request](#d2-term-request)[RequestCancelled](#d2-term-requestcancelled)[RequestComplete](#d2-term-requestcomplete)[Requeueing](#d2-term-requeueing)[SDD](#d2-term-sdd)[Secure Execution Environment](#d2-term-보안-실행-환경)[SKIP](#d2-term-skip)[Software](#d2-term-software)[Stream](#d2-term-stream)[StreamRole](#d2-term-streamrole)[unbind](#d2-term-unbind)

</details>

<details open>
<summary>Memory와 Buffer · 22</summary>

[Buffer](#d2-term-버퍼)[Buffer Cache](#d2-term-buffer-cache)[Byte](#d2-term-byte)[Cache](#d2-term-cache)[Deferred Deletion](#d2-term-deferred-deletion)[DMA](#d2-term-dma)[DMA-BUF](#d2-term-dmabuf)[Fence](#d2-term-fence)[File Descriptor](#d2-term-파일-디스크립터)[FrameBuffer](#d2-term-framebuffer)[FrameBuffer::Plane](#d2-term-framebuffer-plane)[FrameBufferAllocator](#d2-term-framebufferallocator)[FrameMetadata](#d2-term-framemetadata)[FrameMetadata::Plane](#d2-term-framemetadata-plane)[Mapping](#d2-term-mapping)[Memory](#d2-term-memory)[MMAP](#d2-term-mmap)[Offset](#d2-term-offset)[Plane](#d2-term-plane)[ReuseBuffers](#d2-term-reusebuffers)[Shared Pointer](#d2-term-공유-포인터)[UniqueFD](#d2-term-uniquefd)

</details>

<details open>
<summary>영상 처리 · 29</summary>

[AI](#d2-term-ai)[Bayer Pattern](#d2-term-bayer-pattern)[Bit Depth](#d2-term-bit-depth)[Color Space](#d2-term-color-space)[CSC](#d2-term-csc)[Dewarper](#d2-term-dewarper)[Digital Crop](#d2-term-digital-crop)[DW100](#d2-term-dw100)[EGL](#d2-term-egl)[Field of View](#d2-term-화각)[Flip](#d2-term-flip)[Format](#d2-term-형식)[FourCC](#d2-term-fourcc)[FrameStartup](#d2-term-framestartup)[FrameSuccess](#d2-term-framesuccess)[NV12](#d2-term-nv12)[Packing](#d2-term-packing)[Pixel](#d2-term-pixel)[Pixel Format](#d2-term-pixel-format)[RAW](#d2-term-raw)[Resizer](#d2-term-resizer)[Resolution](#d2-term-resolution)[RGB](#d2-term-rgb)[ScalerCropMaximum](#d2-term-scalercropmaximum)[Stride](#d2-term-stride)[Transform](#d2-term-transform)[V4L2_COLORSPACE_DEFAULT](#d2-term-v4l2_colorspace_default)[YUV](#d2-term-yuv)[YUYV](#d2-term-yuyv)

</details>

<details open>
<summary>Sensor와 노출 · 14</summary>

[Analog Crop](#d2-term-analog-crop)[Binning](#d2-term-binning)[CameraSensorHelper](#d2-term-camerasensorhelper)[DelayedControls](#d2-term-delayedcontrols)[Frame Length](#d2-term-frame-length)[HBLANK](#d2-term-hblank)[Line Length](#d2-term-line-length)[Pixel Array](#d2-term-pixel-array)[Pixel Rate](#d2-term-pixel-rate)[Sensor](#d2-term-센서)[SensorConfiguration](#d2-term-sensorconfiguration)[SensorTimestamp](#d2-term-sensortimestamp)[Skipping](#d2-term-skipping)[VBLANK](#d2-term-vblank)

</details>

<details open>
<summary>Linux Media Device · 24</summary>

[ActiveFormat](#d2-term-activeformat)[Descriptor](#d2-term-descriptor)[Device Node](#d2-term-device-node)[Driver](#d2-term-driver)[Environment Variable](#d2-term-환경-변수)[eventfd](#d2-term-eventfd)[Hotplug](#d2-term-hotplug)[inode](#d2-term-inode)[Kernel](#d2-term-커널)[Linux](#d2-term-linux)[lockf](#d2-term-lockf)[MEDIA_LNK_FL_ENABLED](#d2-term-media_lnk_fl_enabled)[QBUF](#d2-term-qbuf)[Root Privileges](#d2-term-root-권한)[S_FMT](#d2-term-s_fmt)[STREAMON](#d2-term-streamon)[subdev](#d2-term-subdev)[sync_file](#d2-term-sync_file)[SystemDevices](#d2-term-systemdevices)[udev](#d2-term-udev)[V4L2](#d2-term-v4l2)[Video Node](#d2-term-video-node)[vimc](#d2-term-vimc)[XDG_CONFIG_HOME](#d2-term-xdg_config_home)

</details>

<details open>
<summary>C++과 프로그래밍 · 21</summary>

[Adapter](#d2-term-adapter)[Argument](#d2-term-argument)[Class](#d2-term-class)[Constant](#d2-term-constant)[Constructor](#d2-term-constructor)[Destructor](#d2-term-destructor)[Factory](#d2-term-factory)[Factory Registration](#d2-term-factory-registration)[Function](#d2-term-function)[Inheritance](#d2-term-상속)[Instance](#d2-term-instance)[Macro](#d2-term-매크로)[null](#d2-term-null)[Object](#d2-term-object)[Pointer](#d2-term-pointer)[std::move](#d2-term-std-move)[std::unique_ptr](#d2-term-std-unique_ptr)[Struct](#d2-term-struct)[Variable](#d2-term-variable)[Virtual Function](#d2-term-virtual-function)[Weak Reference](#d2-term-weak-reference)

</details>

<details open>
<summary>동시 실행과 동기화 · 11</summary>

[Deadlock](#d2-term-deadlock)[Device Lock](#d2-term-device-lock)[Event Loop](#d2-term-이벤트-루프)[Message](#d2-term-message)[Mutex](#d2-term-mutex)[Process](#d2-term-프로세스)[Queue](#d2-term-queue)[Reentrancy](#d2-term-reentrancy)[Signal](#d2-term-signal)[Slot](#d2-term-slot)[Thread](#d2-term-스레드)

</details>

<details open>
<summary>오류와 복구 · 16</summary>

[ASSERT](#d2-term-assert)[EACCES](#d2-term-eacces)[EBUSY](#d2-term-ebusy)[EEXIST](#d2-term-eexist)[EINVAL](#d2-term-einval)[ENODEV](#d2-term-enodev)[ENOENT](#d2-term-enoent)[ENOLINK](#d2-term-enolink)[ENOMEM](#d2-term-enomem)[ESHUTDOWN](#d2-term-eshutdown)[EUSERS](#d2-term-eusers)[EXDEV](#d2-term-exdev)[FrameCancelled](#d2-term-framecancelled)[FrameError](#d2-term-frameerror)[NDEBUG](#d2-term-ndebug)[Timeout](#d2-term-timeout)

</details>

</details>

바로가기: [A](#d2-term-abi) · [B](#d2-term-bayer-pattern) · [C](#d2-term-cache) · [D](#d2-term-d-phy) · [E](#d2-term-eacces) · [F](#d2-term-facing) · [G](#d2-term-범용-handler) · [H](#d2-term-hal) · [I](#d2-term-id) · [J](#d2-term-jea) · [K](#d2-term-커널) · [L](#d2-term-lc-compliance) · [M](#d2-term-매크로) · [N](#d2-term-ndebug) · [O](#d2-term-object) · [P](#d2-term-packing) · [Q](#d2-term-qbuf) · [R](#d2-term-raw) · [S](#d2-term-s_fmt) · [T](#d2-term-스레드) · [U](#d2-term-udev) · [V](#d2-term-v4l2) · [W](#d2-term-weak-reference) · [X](#d2-term-xdg_config_home) · [Y](#d2-term-yuv)

- <a id="d2-term-abi"></a>**ABI**: Application Binary Interface의 약자로, 컴파일된 프로그램과 Library가 Function 호출 방식, 데이터 배치, 심볼 이름을 맞추는 이진 수준의 Interface 규약입니다.
- <a id="d2-term-acquisition-acquire"></a>**Acquisition (acquire)**: 목록에서 고른 카메라를 사용할 수 있도록 사용권을 얻는 단계입니다. 목록에 카메라가 보여도 아직 사용권을 얻은 것은 아닙니다.
- <a id="d2-term-active-route"></a>**Active Route**: 한 subdev 내부에서 Sink 쪽 Stream과 Source 쪽 Stream이 현재 이어지도록 설정된 Route입니다.
- <a id="d2-term-activeformat"></a>**ActiveFormat**: V4L2 Subdevice에서 실제로 적용된 Format을 조회하거나 설정할 때 쓰는 선택값입니다. 이를 사용하면 시험용 상태인 TryFormat 대신 활성 Format을 확인하거나 변경합니다.<br>관련 용어 · [TryFormat](#d2-term-tryformat) · [Format](#d2-term-형식)<br>코드 · `V4L2Subdevice::setFormat`<br>[포맷 전파와 색 공간 검사 →](#d14-dev-format-propagation-and-color-space)
- <a id="d2-term-adapter"></a>**Adapter**: 서로 다른 Interface나 구성 요소가 함께 동작하도록 연결하는 구성 요소입니다.
- <a id="d2-term-af"></a>**AF**: AF는 Auto Focus의 약자로, 피사체가 선명하게 보이도록 초점을 자동으로 맞추는 기능입니다.
- <a id="d2-term-agc"></a>**AGC**: 장면 밝기에 맞춰 노출 시간과 Sensor 게인을 정하는 자동 노출 알고리즘입니다. 노출 시간은 빛을 받는 시간이며, 게인은 신호에 적용하는 배율입니다.
- <a id="d2-term-ai"></a>**AI**: 학습, 추론, 판단처럼 사람의 지능이 필요한 작업을 컴퓨터가 수행하도록 만드는 기술입니다.
- <a id="d2-term-algorithm"></a>**Algorithm**: 문제를 해결하거나 결과를 계산하는 절차입니다. libcamera의 영상 Algorithm은 예를 들어 촬영 상태에 맞는 화질 설정값을 계산합니다.
- <a id="d2-term-analog-crop"></a>**Analog Crop**: Pixel Array의 활성 영역 가운데 Sensor가 읽어 내는 부분을 고르는 것입니다.
- <a id="d2-term-android-프레임워크"></a>**Android Framework**: Android에서 Application과 HAL 사이에 있는 시스템 코드입니다. HAL에 카메라 목록 조회와 열기를 요청하고, Callback으로 상태 변화를 전달받습니다.
- <a id="d2-term-api"></a>**API**: 프로그램이 다른 Software의 기능을 정해진 방식으로 요청하고 사용할 수 있게 하는 접점입니다.
- <a id="d2-term-application"></a>**Application**: 사용자의 작업을 수행하는 프로그램입니다. 카메라 Application은 영상을 촬영하거나 처리할 수 있습니다.
- <a id="d2-term-argument"></a>**Argument**: Function을 호출할 때 전달하는 값입니다.
- <a id="d2-term-assert"></a>**ASSERT**: 조건이 거짓이면 Fatal 로그를 남기고 Process를 중단하는 디버그 검사 Macro이며, NDEBUG를 정의한 빌드에서는 조건을 평가하지 않습니다.<br>관련 용어 · [NDEBUG](#d2-term-ndebug) · [LOG](#d2-term-log)<br>[플레인 위치와 메모리 연속성 →](#d10-dev-offset-contiguity)
- <a id="d2-term-awb"></a>**AWB**: Auto White Balance의 약자로, 조명의 색에 맞춰 영상의 색 균형을 자동으로 조정하는 기능입니다.
- <a id="d2-term-bayer-pattern"></a>**Bayer Pattern**: RAW Sensor에서 빨강, 초록, 파랑 Pixel이 배열되는 순서입니다.
- **BGR888**: libcamera의 Pixel Format 이름으로, Pixel 하나를 파랑·초록·빨강 각 8비트로 나타냅니다. 이름의 순서는 Memory의 Byte 순서와 반대이므로 GStreamer의 RGB Format에 대응합니다.
- <a id="d2-term-bind"></a>**bind**: 장치를 Kernel Driver에 연결하는 일입니다. Hotplug 시험은 카메라를 실제로 다시 꽂는 대신 이 동작을 사용합니다.
- <a id="d2-term-binning"></a>**Binning**: 같은 색의 인접 Pixel 값을 평균하거나 합해 영상 크기를 줄이는 방식입니다.
- <a id="d2-term-bit-depth"></a>**Bit Depth**: Pixel 값 하나를 나타내는 데 쓰는 비트 수입니다.
- <a id="d2-term-bridge"></a>**Bridge**: Sensor와 영상 수신부 사이에 놓여 영상 데이터를 이어 주는 중간 장치입니다. Raspberry Pi의 구성에서는 여러 개가 이어져 있을 수 있습니다.
- <a id="d2-term-버퍼"></a>**Buffer**: 데이터를 담아 두는 메모리 영역입니다. 촬영에서는 영상 데이터를 담을 공간으로 사용합니다. 영상 전체가 항상 Buffer 하나에 담긴다고 가정하지 않고, 용도와 영상 형식에 따라 어떤 부분을 저장하고 전달하는지 확인합니다.<br>관련 용어 · [FrameBuffer](#d2-term-framebuffer) · [Fence](#d2-term-fence)<br>코드 · `FrameBufferAllocator::allocate`<br>[UVC 프레임의 메모리와 슬롯 →](#d10-dev-allocation)
- <a id="d2-term-buffer-cache"></a>**Buffer Cache**: V4L2 Buffer Index와 DMA-BUF의 연결 및 사용 여부를 기록하는 자료 구조입니다.
- <a id="d2-term-buffercount"></a>**bufferCount**: Stream 하나에 사용할 Buffer의 수를 나타내는 설정 값입니다.
- <a id="d2-term-byte"></a>**Byte**: 데이터의 크기나 위치를 나타내는 단위입니다. Buffer에서는 Plane의 시작 위치나 길이를 Byte 단위로 표현합니다.
- <a id="d2-term-cache"></a>**Cache**: 다시 확인하거나 사용하기 쉽도록 정보를 보관하는 곳입니다. Buffer Cache에는 장치의 Buffer 번호에 연결된 DMA-BUF와 사용 여부가 기록됩니다.
- <a id="d2-term-callback"></a>**Callback**: 상태가 바뀌었을 때 호출하도록 미리 등록하는 Function입니다.
- <a id="d2-term-camera-list-snapshot"></a>**Camera List (Snapshot)**: \`cameras()\`를 호출한 그 순간의 목록을 복사한 것입니다. 사진을 한 장 찍어 둔 것과 같아서, 이후에 장치가 늘거나 줄어도 이미 받은 복사본은 바뀌지 않습니다.
- <a id="d2-term-cameraconfiguration"></a>**CameraConfiguration**: CameraConfiguration은 여러 StreamConfiguration을 순서대로 담아 함께 검증하는 Object입니다. CameraConfiguration::validate가 Adjusted를 반환하면 설정이 조정된 것입니다. 적용하기 전에 바뀐 내용을 확인하세요.<br>관련 용어 · [StreamConfiguration](#d2-term-streamconfiguration) · [CameraConfigured](#d2-term-cameraconfigured)<br>코드 · `CameraConfiguration::validate`<br>[촬영 용도에서 설정 후보까지 →](#d9-dev-basic-parts)
- <a id="d2-term-cameraconfigured"></a>**CameraConfigured**: Camera 설정이 완료되어 시작할 수 있음을 나타내는 내부 상태입니다. start는 이 상태에서 진행하며 실행 중인 Camera의 stop이 완료되면 다시 이 상태가 됩니다.<br>관련 용어 · [CameraRunning](#d2-term-camerarunning) · [CameraConfiguration](#d2-term-cameraconfiguration)<br>코드 · `Camera::start`<br>[장치 Request와 대기 Request의 취소 →](#d12-stop)
- <a id="d2-term-cameramanager"></a>**CameraManager**: 프로그램이 libcamera에서 카메라를 찾고 목록을 관리할 때 사용하는 창구이며, 전용 Thread에서 동작합니다. 초기화가 성공해도 카메라 목록은 비어 있을 수 있으므로, 빈 목록이 나왔다면 장치 매칭과 카메라 등록 과정을 확인하세요.<br>관련 용어 · [CameraSession](#d2-term-camerasession) · [Pipeline Handler](#d2-term-pipeline-handler)<br>코드 · `CameraManager::start`<br>[시작 성공과 빈 목록 →](#d8-normal-flow)
- <a id="d2-term-camerarunning"></a>**CameraRunning**: Camera의 Pipeline이 시작된 내부 상태입니다. start에서 Pipeline 시작이 성공하면 이 상태가 되며 stop을 호출하면 중지 절차가 시작됩니다.<br>관련 용어 · [Capture](#d2-term-capture) · [Request](#d2-term-request)<br>코드 · `Camera::start`<br>[장치 Request와 대기 Request의 취소 →](#d12-stop)
- <a id="d2-term-camerasensorhelper"></a>**CameraSensorHelper**: Sensor별 gain code와 실제 게인 배율을 서로 변환하는 구성 요소입니다.
- <a id="d2-term-camerasession"></a>**CameraSession**: cam 프로그램에서 카메라 하나를 선택하고 사용권을 얻어 설정하는 객체입니다. 목록에서 카메라를 고르는 것과 실제로 사용할 권한을 얻는 것은 별도 단계입니다. 실패하면 오류 메시지로 어느 단계에서 문제가 났는지 확인합니다.<br>관련 용어 · [CameraManager](#d2-term-cameramanager) · [Request](#d2-term-request)<br>코드 · `CameraSession::start`<br>[cam의 완료 수신과 재제출 →](#d11-app-handoff)
- <a id="d2-term-camerastopping"></a>**CameraStopping**: 실행 중이던 Camera가 중지 절차를 진행하는 내부 상태입니다. Pipeline의 stop이 끝나면 CameraConfigured로 바뀝니다.<br>관련 용어 · [CameraRunning](#d2-term-camerarunning) · [CameraConfigured](#d2-term-cameraconfigured)<br>코드 · `Camera::stop`<br>[장치 Request와 대기 Request의 취소 →](#d12-stop)
- <a id="d2-term-candidate-path"></a>**Candidate Path**: 경로 탐색에서 살펴보는 연결입니다. Media Link가 켜졌거나 데이터가 흐른다는 뜻은 아닙니다.
- <a id="d2-term-capture"></a>**Capture**: Camera 등에서 영상 데이터를 받아 오는 동작입니다.
- <a id="d2-term-channel"></a>**Channel**: 데이터를 구분해 전달하거나 처리하는 경로 또는 단위입니다.
- <a id="d2-term-class"></a>**Class**: Object가 가질 데이터와 동작을 정의하는 프로그램 구성 요소입니다.
- <a id="d2-term-color-space"></a>**Color Space**: 색의 원색, 전달 Function, YCbCr 인코딩, 값의 범위를 정하는 정보입니다.
- <a id="d2-term-경쟁-링크"></a>**Competing Link**: 사용할 경로의 장치에 이어져 있지만 그 경로에는 쓰지 않는 다른 Media Link입니다. 어떤 장치는 여러 Media Link를 함께 켤 수 없어서 이런 Media Link를 먼저 꺼야 합니다.
- <a id="d2-term-constant"></a>**Constant**: 프로그램에서 바뀌지 않는 정해진 값입니다.
- <a id="d2-term-constructor"></a>**Constructor**: Object가 만들어질 때 초기화에 사용되는 특별한 Function입니다.
- <a id="d2-term-control"></a>**Control**: 카메라의 동작이나 촬영 설정을 나타내고 조정하는 데 쓰는 값입니다.
- <a id="d2-term-controllist"></a>**ControlList**: Object가 제공하는 Control과 각 Control의 값을 함께 담는 목록입니다. Request에 사용할 때는 해당 Camera가 지원하는 Control을 넣어야 합니다. 지원하지 않는 항목을 추가하면 동작이 정의되지 않습니다.<br>관련 용어 · [Control](#d2-term-control) · [Request](#d2-term-request)<br>코드 · `Request::controls`<br>[UVC 요청의 접수와 제출 →](#d11-request)
- <a id="d2-term-cpu"></a>**CPU**: 컴퓨터에서 프로그램의 명령을 실행하는 중앙 처리 장치입니다.
- **CROP**: CROP은 Sensor의 전체 Pixel 배열에서 잘라 사용하는 현재 사각형 영역으로, RAW Sensor 초기화 때 Driver에서 조회합니다.
- <a id="d2-term-crossbar"></a>**Crossbar**: 여러 Sensor 입력을 ISI Pipe에 연결하는 전환 장치입니다.
- <a id="d2-term-csc"></a>**CSC**: Color Space 변환을 뜻합니다. 여기에서는 Source Pad에 Color Space 지정을 요청하는 Flag와 관련됩니다.
- <a id="d2-term-csi"></a>**CSI**: CSI는 카메라 Sensor의 영상 신호를 수신 장치로 전달하는 카메라 직렬 Interface입니다.
- <a id="d2-term-d-phy"></a>**D-PHY**: 카메라와 칩 사이에서 영상 신호를 주고받는 물리 계층의 표준입니다. MIPI가 정한 여러 물리 계층 가운데 하나입니다.
- <a id="d2-term-deadlock"></a>**Deadlock**: 둘 이상의 실행 흐름이 서로 상대의 작업이 끝나기를 기다려 진행하지 못하는 상태입니다.
- <a id="d2-term-debug"></a>**DEBUG**: 문제의 원인을 찾을 수 있도록 프로그램의 내부 동작까지 자세히 기록하게 하는 로그 수준입니다.
- <a id="d2-term-전용-handler"></a>**Dedicated Handler**: 특정 Hardware Platform을 위해 따로 만든 Pipeline Handler입니다. 공식 문서의 지원 목록에 대상 Platform과 함께 적혀 있습니다.
- <a id="d2-term-deferred-deletion"></a>**Deferred Deletion**: Object를 바로 삭제하지 않고 소속 Thread가 나중에 삭제하도록 요청하는 방식입니다.
- <a id="d2-term-delayedcontrols"></a>**DelayedControls**: 설정 효과가 즉시 나타나지 않는 Sensor Control의 처리를 돕는 Class입니다. Control이 적용되기까지 걸리는 시간과 Frame의 시작 시점을 고려해 설정과 Frame의 관계를 관리합니다.<br>관련 용어 · [Control](#d2-term-control) · [Frame](#d2-term-frame)<br>코드 · `DelayedControls`<br>[일관된 API를 위한 장치별 처리 분리 →](#d1-architecture)
- <a id="d2-term-의존-노드"></a>**Dependency Node**: Media Device를 사용하기 전에 먼저 준비되어야 하는 Device Node입니다. Media Device의 구성 요소마다 대응하는 Node가 있을 수 있으며, 아직 없는 Node가 있으면 libcamera는 그 Media Device의 추가를 미룹니다.
- <a id="d2-term-descriptor"></a>**Descriptor**: 대상이나 자원의 속성을 설명하거나 프로그램이 자원을 참조하는 데 쓰는 값입니다.
- <a id="d2-term-destructor"></a>**Destructor**: Object의 수명이 끝날 때 정리에 사용되는 특별한 Function입니다.
- <a id="d2-term-device-lock"></a>**Device Lock**: 카메라를 사용하는 동안 다른 libcamera Process의 사용을 막으려고 거는 잠금입니다. 같은 방식을 따르는 참여자 사이에서 유효합니다.
- <a id="d2-term-device-node"></a>**Device Node**: entity를 열어 사용할 수 있게 운영체제가 제공하는 장치 접근 지점입니다.
- <a id="d2-term-devicematch"></a>**DeviceMatch**: Driver 이름과 entity 조건으로 원하는 Media Device를 설명하는 검색 조건입니다.
- <a id="d2-term-dewarper"></a>**Dewarper**: 렌즈 Distortion Correction 등을 위해 ISP 출력 뒤에서 영상을 다시 처리하는 장치입니다.
- <a id="d2-term-digital-crop"></a>**Digital Crop**: 영상 데이터에서 필요한 일부 영역을 잘라 내는 것입니다.
- <a id="d2-term-dma"></a>**DMA**: 직접 Memory 접근(Direct Memory Access). 장치가 CPU의 개입을 최소화하며 Memory의 데이터를 주고받는 방식입니다. 이 문서의 CPU Debayer 측정에는 DMA 동기화 구간이 포함됩니다.
- <a id="d2-term-dmabuf"></a>**DMA-BUF**: 장치와 Process가 File Descriptor를 통해 같은 Memory를 공유할 수 있게 하는 Linux Buffer Object입니다. 장치가 만든 Buffer를 내보내는 경우와 이미 있는 DMA-BUF를 가져오는 경우를 구분해 확인하세요.<br>관련 용어 · [FrameBuffer::Plane](#d2-term-framebuffer-plane) · [File Descriptor](#d2-term-파일-디스크립터)<br>코드 · `FrameBuffer::Plane`<br>[플레인 위치와 메모리 연속성 →](#d10-dev-offset-contiguity)
- **DNG**: Digital Negative의 약자로, Adobe가 공개한 TIFF 기반의 원시 영상 파일 형식이며 Sensor의 원시 데이터와 해석에 필요한 Metadata를 담습니다.
- <a id="d2-term-dqbuf"></a>**DQBUF**: DQBUF는 처리가 끝난 영상 Buffer의 정보를 Application이 돌려받는 호출입니다.
- <a id="d2-term-driver"></a>**Driver**: 운영체제에서 Hardware 장치를 제어하는 Software입니다. libcamera는 Driver에 Buffer를 요청하거나 등록해 영상 장치와 데이터를 주고받습니다.
- **dup**: dup은 이미 열린 대상을 함께 가리키는 새 fd를 만드는 호출입니다.
- <a id="d2-term-dw100"></a>**DW100**: 렌즈 때문에 휘거나 비틀린 영상의 형태를 바로잡는 데 쓰는 Hardware 장치의 모델 이름입니다.
- <a id="d2-term-eacces"></a>**EACCES**: Camera::queueRequest는 카메라가 Running 상태가 아니면 Request를 Queue에 넣지 않고 -EACCES를 반환합니다. 다만 연결이 끊겼는지를 상태보다 먼저 확인하므로, 연결이 끊긴 카메라에는 -ENODEV를 반환합니다.<br>관련 용어 · [ENODEV](#d2-term-enodev) · [CameraRunning](#d2-term-camerarunning)<br>코드 · `Camera::queueRequest`<br>[즉시 거절과 접수 후 취소 →](#d12-resubmit-failure)
- **EAGAIN**: EAGAIN은 논블로킹으로 연 장치에서 DQBUF로 가져올 영상이 아직 없을 때 받을 수 있는 오류입니다.
- <a id="d2-term-ebusy"></a>**EBUSY**: EBUSY는 현재 상태에서 Request를 처리할 수 없을 때 전달되는 오류입니다. Android 카메라 열기 경로에서는 카메라가 Available 상태가 아니거나 PipelineHandler가 카메라 획득에 실패했을 때 아래 계층에서 전달됩니다. V4L2 호환 계층에서는 예를 들어 Buffer 제어 권한이 없는 파일이 QBUF를 호출하거나, 더 높은 우선순위의 파일이 있는 상태에서 S_FMT을 호출하거나, Mapping이나 실행 상태가 남은 채 count 0의 REQBUFS를 호출할 때 받을 수 있습니다.
- <a id="d2-term-eexist"></a>**EEXIST**: 이미 존재하는 항목 때문에 작업을 거절할 때 쓰는 오류 코드입니다.
- <a id="d2-term-egl"></a>**EGL**: 그래픽 처리와 디스플레이 환경을 연결하는 Interface입니다. 이 문서에서는 GPU를 이용하는 Debayer 처리 경로와 관련되며, EGL 지원이 있어도 실제 경로를 확인해야 합니다.
- <a id="d2-term-einval"></a>**EINVAL**: Function에 전달한 값이나 요청 내용이 올바르지 않을 때 이를 알리는 오류 이름이며, 반환값에는 음수 부호를 붙여 나타내기도 합니다.
- **ELF**: Executable and Linkable Format의 줄임말로, Linux에서 실행 파일과 공유 Object에 쓰는 파일 형식입니다. libcamera는 IPA를 실행하기 전에 이 Format에서 ipaModuleInfo 심벌을 읽어 식별 정보를 확인합니다.
- **ENCODED**: GstVideoFormat 값의 하나로, Pixel 배치를 직접 기술하지 않는 압축 영상 Format을 나타냅니다. 이 장에서는 Format이 ENCODED이면 Stride가 달라도 복사용 video pool을 만들지 않습니다.
- **ENOBUFS**: Buffer 공간이 부족함을 뜻하는 오류 코드입니다. 이 장의 Request 제출 과정에서는 풀에서 Buffer를 얻지 못해 Request를 제출하지 않을 때 음수 값으로 반환합니다. 완료 Request 처리에서는 바로 처리할 다음 완료 Request가 없다는 뜻으로도 씁니다.
- <a id="d2-term-enodev"></a>**ENODEV**: Camera::queueRequest에서 -ENODEV는 카메라 연결이 끊어졌을 때 반환되는 오류입니다. 연결 상태를 Running 상태보다 먼저 확인하므로, 이 오류를 받았다면 먼저 카메라 연결을 살펴보세요.<br>관련 용어 · [EACCES](#d2-term-eacces) · [Hotplug](#d2-term-hotplug)<br>코드 · `Camera::queueRequest`<br>[즉시 거절과 접수 후 취소 →](#d12-resubmit-failure)
- <a id="d2-term-enoent"></a>**ENOENT**: ENOENT는 필요한 대상을 찾거나 얻지 못했음을 나타내는 오류 코드입니다. Request에 맞는 Buffer나 Cache, 빈 Buffer Index가 없을 때와 RkISP1CameraData::loadIPA가 IPA Proxy를 받지 못했을 때에도 반환됩니다.
- <a id="d2-term-enolink"></a>**ENOLINK**: \`MediaPipeline::init\`이 목표 장치까지의 경로를 찾지 못했을 때 음수로 반환하는 오류 값입니다.
- <a id="d2-term-enomem"></a>**ENOMEM**: 필요한 Memory나 Buffer를 확보하지 못했음을 나타내는 오류 코드입니다.
- **ENOTTY**: ENOTTY는 호환 계층이 지원하지 않는 ioctl 요청을 받았을 때 반환하는 오류입니다.
- **ENUMINPUT**: 이 호환 계층에서 ENUMINPUT(VIDIOC_ENUMINPUT)은 Index 0인 입력 하나만 카메라 유형(V4L2_INPUT_TYPE_CAMERA)으로, QUERYCAP의 card 값을 이름으로 하여 알려 주며, 그 밖의 Index에는 EINVAL로 실패합니다.
- <a id="d2-term-환경-변수"></a>**Environment Variable**: 프로그램을 실행할 때 이름과 값으로 전달하는 설정입니다.
- **ERROR**: ERROR Flag는 돌려받은 Buffer의 영상에 오류가 있어 정상 결과로 쓰면 안 된다는 표시입니다.
- <a id="d2-term-eshutdown"></a>**ESHUTDOWN**: 정지 중인 대상에 작업을 요청했음을 나타내는 오류 코드입니다.
- <a id="d2-term-eusers"></a>**EUSERS**: EUSERS는 Android 열기 진입점이 EBUSY를 받았을 때 바꾸어 반환하는 오류이며, 다른 Process가 카메라를 사용 중이라는 원인을 확정하지는 않습니다.
- <a id="d2-term-이벤트-루프"></a>**Event Loop**: Event Loop는 Thread에 도착한 Event와 Message를 반복해서 꺼내 처리합니다. Event Loop가 실행되지 않으면 그 Thread에 맡긴 지연 삭제도 자동으로 처리되지 않습니다. 따라서 종료 순서를 확인하세요.<br>관련 용어 · [Thread](#d2-term-스레드) · [Deferred Deletion](#d2-term-deferred-deletion)<br>코드 · `Thread::exec`<br>[등록 시점과 중복 ID →](#d8-startup-notification-order)
- <a id="d2-term-eventfd"></a>**eventfd**: 값을 쓰면 읽기 이벤트가 생기는 Linux의 fd이며, 시험에서 Fence 대용으로 씁니다.
- <a id="d2-term-exdev"></a>**EXDEV**: 여기서는 Request를 만든 Camera와 Request를 제출받은 Camera가 다름을 나타내는 오류 코드입니다.<br>관련 용어 · [Request](#d2-term-request) · [EACCES](#d2-term-eacces)<br>코드 · `Camera::queueRequest`
- <a id="d2-term-종료-코드"></a>**Exit Code**: 프로그램이 끝나면서 돌려주는 숫자입니다. 보통 0은 오류 없이 끝났다는 뜻입니다.
- **EXPBUF**: EXPBUF는 영상 Buffer를 다른 처리부에 넘길 수 있도록 별도의 fd를 요청하는 호출입니다.
- <a id="d2-term-export"></a>**Export**: 장치가 만든 Buffer를 다른 곳에서 쓸 수 있도록 DMA-BUF로 내보내는 작업입니다.
- <a id="d2-term-external"></a>**EXTERNAL**: 카메라가 기기의 앞면이나 뒷면이 아니라 기기 바깥에 연결된 것으로 분류됨을 나타내는 방향 값입니다.
- <a id="d2-term-facing"></a>**Facing**: 카메라가 기기의 앞면, 뒷면, 외장 중 어디에 있는 것으로 보고되는지 나타내는 값입니다.
- <a id="d2-term-factory"></a>**Factory**: 필요한 Object를 만드는 역할을 맡은 Object입니다. libcamera에서는 등록된 Factory가 장치에 맞는 Pipeline Handler를 만드는 데 쓰입니다.
- <a id="d2-term-factory-registration"></a>**Factory Registration**: 담당자를 만들 수 있도록 명단에 이름을 올리는 일입니다. 이름이 올라 있어도 담당할 장치를 찾았다는 뜻은 아닙니다.
- **fd**: fd는 프로그램이 열어 둔 파일이나 장치를 가리키는 번호입니다.
- <a id="d2-term-fence"></a>**Fence**: Fence는 앞선 작업이 끝났는지 알 수 있도록 준비 신호를 File Descriptor로 감싼 Object입니다. Buffer에 기존 Fence가 남아 있으면 Request::addBuffer()가 -EEXIST를 반환할 수 있습니다. Buffer를 다시 등록할 때 남아 있는 Fence를 확인하세요.<br>관련 용어 · [ReuseBuffers](#d2-term-reusebuffers) · [FrameBuffer](#d2-term-framebuffer)<br>코드 · `Request::addBuffer`<br>[버퍼 등록과 조건부 소유권 이동 →](#d15-dev-add-buffer)
- <a id="d2-term-화각"></a>**Field of View**: 카메라가 한 번에 담는 장면의 범위입니다. 같은 출력 크기라도 Sensor에서 읽는 영역이 다르면 이 범위가 달라질 수 있으므로, Resolution만 보고 원하는 장면이 담긴다고 판단하지 마세요.<br>관련 용어 · [Digital Crop](#d2-term-digital-crop) · [Sensor](#d2-term-센서)<br>코드 · `SensorConfiguration`<br>[센서 설정의 결정과 적용 →](#d13-developer-sensor-mode-model)
- <a id="d2-term-파일-디스크립터"></a>**File Descriptor**: File Descriptor는 프로그램이 연 파일이나 장치를 가리키는 번호입니다. 예를 들어 DMA-BUF를 공유하거나 이미 열린 장치를 전달할 때 이 번호가 무엇을 가리키는지 확인하세요.<br>관련 용어 · [DMA-BUF](#d2-term-dmabuf) · [Fence](#d2-term-fence)<br>코드 · `UniqueFD`<br>[UVC 프레임의 메모리와 슬롯 →](#d10-dev-allocation)
- <a id="d2-term-flag"></a>**Flag**: 상태나 선택 여부를 나타내는 값 또는 표시입니다.
- <a id="d2-term-flip"></a>**Flip**: 영상을 좌우 또는 상하로 뒤집는 동작입니다. Sensor에 따라 Bayer 순서가 바뀔 수 있습니다.
- <a id="d2-term-형식"></a>**Format**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 흘려보낼 수 있습니다.
- <a id="d2-term-포매터"></a>**Formatter**: Sensor에서 영상 입력 장치로 가는 경로 중간에서 Pixel 데이터의 Format을 맞추는 장치입니다. 제품 구성에 따라 없을 수 있습니다.
- <a id="d2-term-fourcc"></a>**FourCC**: Pixel Format을 네 문자로 식별하는 코드입니다.
- <a id="d2-term-frame"></a>**Frame**: 카메라가 촬영한 영상 한 장입니다. 연속해서 전달되는 Frame들이 영상이 됩니다.
- <a id="d2-term-frame-completion"></a>**Frame Completion**: Capture를 요청한 Frame 한 장의 처리가 끝나 프로그램에 결과가 돌아온 상태입니다.
- <a id="d2-term-frame-length"></a>**Frame Length**: 한 Frame의 전체 길이를 line 단위로 나타낸 값이며, 출력 높이와 VBLANK의 합입니다.
- <a id="d2-term-frame-rate"></a>**Frame Rate**: 초당 촬영하거나 전달하는 Frame의 수입니다.
- <a id="d2-term-framebuffer"></a>**FrameBuffer**: 영상 한 장을 위한 저장 영역의 배치와 촬영이 끝난 뒤의 결과 정보인 Metadata를 보관하는 객체입니다. 저장 영역은 FrameBuffer::Plane으로 나타냅니다. 영역의 배치와 촬영 결과는 서로 다른 정보이므로 각각 확인합니다.<br>관련 용어 · [FrameBuffer::Plane](#d2-term-framebuffer-plane) · [FrameMetadata](#d2-term-framemetadata) · [Fence](#d2-term-fence)<br>코드 · `FrameBuffer::planes`<br>[플레인 위치와 메모리 연속성 →](#d10-dev-offset-contiguity)
- <a id="d2-term-framebuffer-plane"></a>**FrameBuffer::Plane**: FrameBuffer::Plane은 Frame의 한 Plane을 저장할 영역을 DMA-BUF File Descriptor, 시작 Offset, Length로 나타냅니다. 여러 Plane이 같은 DMA-BUF를 쓴다면 Offset이 서로 달라야 하고, Offset과 Length로 정한 영역도 겹치지 않아야 합니다.<br>관련 용어 · [FrameMetadata::Plane](#d2-term-framemetadata-plane) · [DMA-BUF](#d2-term-dmabuf)<br>코드 · `FrameBuffer::planes`<br>[플레인 위치와 메모리 연속성 →](#d10-dev-offset-contiguity)
- <a id="d2-term-framebufferallocator"></a>**FrameBufferAllocator**: Application이 다른 곳에서 Buffer를 구하기 어려울 때 카메라를 통해 Buffer를 만들 수 있는 선택적 할당기입니다.
- <a id="d2-term-framecancelled"></a>**FrameCancelled**: Frame이 완성되기 전에 촬영이 중단되었음을 나타내는 FrameMetadata 상태입니다. 이때 영상 데이터와 status를 제외한 모든 Metadata 필드는 유효하지 않습니다.<br>관련 용어 · [FrameMetadata](#d2-term-framemetadata) · [Frame](#d2-term-frame)<br>코드 · `FrameMetadata`<br>[버퍼 완료와 요청 알림 순서 →](#d11-order)
- <a id="d2-term-frameerror"></a>**FrameError**: Frame 데이터가 일부 또는 전부 손상되거나 누락되는 등 유효하지 않음을 나타내는 FrameMetadata 상태입니다. 이때 status, sequence, timestamp는 유효하지만 다른 Metadata 필드는 유효하지 않을 수 있습니다.<br>관련 용어 · [FrameMetadata](#d2-term-framemetadata) · [Frame](#d2-term-frame)<br>코드 · `FrameMetadata`<br>[버퍼 완료와 요청 알림 순서 →](#d11-order)
- <a id="d2-term-framemetadata"></a>**FrameMetadata**: FrameMetadata에는 Buffer의 완료 상태와 순번, 시각, Plane별 사용 Byte가 담깁니다. Request의 상태만 보고 Frame이 유효하다고 판단하지 말고 FrameMetadata의 상태도 확인하세요.<br>관련 용어 · [FrameSuccess](#d2-term-framesuccess) · [FrameError](#d2-term-frameerror) · [FrameCancelled](#d2-term-framecancelled) · [FrameStartup](#d2-term-framestartup)<br>코드 · `FrameBuffer::metadata`<br>[버퍼 완료와 요청 알림 순서 →](#d11-order)
- <a id="d2-term-framemetadata-plane"></a>**FrameMetadata::Plane**: FrameMetadata::Plane의 bytesused는 Line Padding을 포함해 해당 Plane의 데이터가 차지하는 Byte 수입니다. 압축 Format에서는 Frame마다 달라질 수 있습니다. 저장 영역을 나타내는 FrameBuffer::Plane과 구분하세요. 또한 FrameMetadata의 status에서 해당 Metadata 필드가 유효한지, FrameBuffer가 아직 재사용되거나 삭제되지 않았는지 확인하세요.<br>관련 용어 · [FrameBuffer::Plane](#d2-term-framebuffer-plane) · [FrameMetadata](#d2-term-framemetadata)<br>코드 · `FrameMetadata::planes`<br>[완료와 메타데이터의 유효 범위 →](#d10-dev-completion)
- <a id="d2-term-framestartup"></a>**FrameStartup**: Frame은 촬영되었지만 IPA가 초기 시작 또는 재설정 단계에 있음을 나타내는 FrameMetadata 상태입니다. Metadata 필드는 모두 유효하지만 영상 품질 때문에 해당 Frame을 사용하지 않도록 권장합니다.<br>관련 용어 · [FrameMetadata](#d2-term-framemetadata) · [IPA](#d2-term-ipa)<br>코드 · `FrameMetadata`<br>[버퍼 완료와 요청 알림 순서 →](#d11-order)
- <a id="d2-term-framesuccess"></a>**FrameSuccess**: Frame이 성공적으로 촬영되어 유효한 데이터를 담고 있음을 나타내는 FrameMetadata 상태입니다. 이 상태에서는 FrameMetadata의 모든 필드가 유효합니다.<br>관련 용어 · [FrameMetadata](#d2-term-framemetadata) · [Frame](#d2-term-frame)<br>코드 · `FrameMetadata`<br>[버퍼 완료와 요청 알림 순서 →](#d11-order)
- <a id="d2-term-framework"></a>**Framework**: Software를 만들거나 실행할 때 공통 기능과 구조를 제공하는 기반입니다.
- <a id="d2-term-function"></a>**Function**: 특정 작업을 수행하도록 묶어 이름을 붙인 코드입니다.
- <a id="d2-term-범용-handler"></a>**Generic Handler**: 특정 Platform 하나가 아니라 USB 카메라처럼 같은 방식으로 다룰 수 있는 여러 장치를 맡는 Pipeline Handler입니다.
- <a id="d2-term-globalconfiguration"></a>**GlobalConfiguration**: libcamera의 전역 설정을 읽고 관리하는 구성 요소입니다. 사용자 위치부터 설정 파일을 찾으며, 처음 찾은 파일만 사용하고 다른 파일과 병합하지 않습니다. 해당 설정에 비어 있지 않은 Environment Variable이 지정되어 있으면 파일의 값을 덮어쓸 수 있습니다.<br>관련 용어 · [Environment Variable](#d2-term-환경-변수) · [Preferred Pipeline List](#d2-term-preferred-pipeline-list)<br>코드 · `GlobalConfiguration`
- **GPU**: 그래픽 처리 장치(Graphics Processing Unit). 이미지처럼 많은 데이터를 병렬로 처리하는 장치입니다. 이 문서에서는 Debayer 처리에 사용될 수 있지만, gpu 설정만으로 실제 사용을 증명할 수는 없습니다.
- <a id="d2-term-graph"></a>**Graph**: 요소와 그 사이의 연결 관계를 나타낸 구조입니다.
- <a id="d2-term-hal"></a>**HAL**: Android Framework와 카메라 구현 사이를 잇는 Hardware 추상화 계층입니다.
- <a id="d2-term-handler"></a>**Handler**: 특정 장치나 작업의 처리를 맡는 Object입니다. 예를 들어 Pipeline Handler는 카메라 장치별 동작을 처리합니다.
- <a id="d2-term-hardware"></a>**Hardware**: 컴퓨터나 카메라를 이루는 물리적인 장치입니다.
- <a id="d2-term-하드웨어-리비전"></a>**Hardware Revision**: Hardware의 버전을 나타내는 값입니다. Media Device에서 읽으며, 값의 형식은 Driver마다 다릅니다.
- <a id="d2-term-hblank"></a>**HBLANK**: 한 줄에서 보이는 Pixel 뒤에 더해지는 수평 여백입니다.
- **HOME**: 사용자의 홈 디렉터리 경로를 나타내는 Environment Variable입니다. 이 문서에서는 XDG_CONFIG_HOME이 정의되지 않았을 때 HOME/.config가 사용자 설정 탐색에 사용됩니다.
- <a id="d2-term-hotplug"></a>**Hotplug**: 시스템이 동작하는 중에 장치를 연결하거나 분리하는 것입니다.
- <a id="d2-term-id"></a>**ID**: 여러 대상 가운데 특정한 하나를 구별하기 위해 붙이는 이름이나 번호입니다.
- <a id="d2-term-immutable-link"></a>**Immutable Link**: 사용자 공간에서 활성화 상태를 바꿀 수 없는 Media Link입니다.<br>관련 용어 · [MEDIA_LNK_FL_ENABLED](#d2-term-media_lnk_fl_enabled)<br>[둘째 미디어 링크 실패 뒤의 상태 →](#d14-dev-link-activation-callers)
- <a id="d2-term-import"></a>**Import**: 이미 있는 DMA-BUF를 장치가 받아 쓸 수 있도록 Buffer 관리를 준비하는 작업입니다.
- <a id="d2-term-index"></a>**Index**: 여러 항목 가운데 특정 항목을 구별하기 위해 붙이는 번호입니다. Buffer Cache에서는 장치의 Buffer 번호를 Index로 사용해 연결된 DMA-BUF와 사용 여부를 관리합니다.
- **INFO**: 일반적인 실행 정보를 나타내는 로그 수준입니다. 이 문서의 Benchmark:INFO는 Benchmark 범주에 INFO 수준을 지정하는 예이며, 디렉터리 경로를 나타내는 Environment Variable인 HOME과 다릅니다.
- <a id="d2-term-상속"></a>**Inheritance**: 이미 있는 Class의 기능을 물려받아 새 Class를 만드는 C++의 방법입니다.
- <a id="d2-term-inode"></a>**inode**: 파일 Object를 식별하는 번호이며, 서로 다른 fd가 같은 Object를 가리키는지 비교할 때 사용합니다.
- <a id="d2-term-instance"></a>**Instance**: 어떤 프로그램이나 Object가 실제로 만들어져 동작하는 개별 단위입니다. 여러 libcamera Instance가 같은 장치에 접근하려 할 수 있어 장치 사용권을 확인합니다.
- <a id="d2-term-interface"></a>**Interface**: 구성 요소들이 기능을 사용하거나 정보를 주고받는 방법을 정의한 경계입니다.
- <a id="d2-term-내부-pipe"></a>**Internal Pipe**: RkISP1에서 영상 데이터가 Sensor부터 ISP까지 지나가는 장치와 Media Link의 묶음입니다. Pipeline Handler는 Sensor에 설정한 Format을 이 경로를 따라 ISP까지 전달합니다.
- **ioctl**: ioctl은 프로그램이 장치에 설정이나 제어 요청을 보낼 때 쓰는 호출입니다.
- <a id="d2-term-ipa"></a>**IPA**: 카메라에서 얻은 영상 통계를 바탕으로 노출이나 색 같은 화질 설정값을 계산하는 소프트웨어 구성 요소입니다. 이 계산은 영상 처리 Algorithm이 수행합니다. 원시 영상 데이터를 색 보정과 잡음 제거 등을 거쳐 영상으로 바꾸는 ISP와 역할을 구분합니다.
- <a id="d2-term-ipu3"></a>**IPU3**: Intel의 일부 프로세서 Platform에서 카메라 영상 신호를 처리하는 Hardware의 3세대 제품입니다.
- <a id="d2-term-ipu6"></a>**IPU6**: Intel의 일부 프로세서 Platform에서 카메라 영상 신호를 처리하는 Hardware의 6세대 제품입니다.
- <a id="d2-term-isi"></a>**ISI**: i.MX8 계열에서 영상 입력을 받아 크기와 Format을 처리하는 Image Sensing Interface입니다.
- <a id="d2-term-isi-채널"></a>**ISI Channel**: ISI 안에서 영상 입력을 처리하는 Hardware 단위입니다. i.MX8MP의 ISI에는 2개가 있습니다.
- <a id="d2-term-isp"></a>**ISP**: 이미지 Sensor가 내보낸 원시 데이터를 색 보정과 잡음 제거 등을 거쳐 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.
- <a id="d2-term-jea"></a>**JEA**: ChromeOS 빌드에서 EncoderJea가 JPEG 인코딩에 사용하는 CrOS 경로입니다. EncoderJea는 cros::JpegCompressor를 호출합니다.
- **JPEG**: 이미지를 압축해 저장하는 Format입니다. 이 장에서는 Capture한 원본을 후처리로 인코딩해 Android 목적지 Buffer에 쓰는 사진 출력을 가리킵니다.
- <a id="d2-term-커널"></a>**Kernel**: 운영체제의 중심 부분입니다. 프로그램의 요청을 받아 Driver를 통해 Hardware를 움직입니다.
- <a id="d2-term-lc-compliance"></a>**lc-compliance**: 카메라가 libcamera에서 기대하는 대로 동작하는지 시험하는 libcamera의 명령행 프로그램입니다.
- <a id="d2-term-libcamera"></a>**libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 공개 소프트웨어 라이브러리입니다. 프로그램이 카메라를 찾고 촬영을 요청할 수 있게 하며, 장치에 따라 다른 영상 처리 경로는 해당 Pipeline Handler가 관리합니다.
- <a id="d2-term-libcamera_log_levels"></a>**LIBCAMERA_LOG_LEVELS**: libcamera의 로그 수준을 범주별로 지정하는 Environment Variable입니다. 범주와 수준을 지정하면 문제 조사에 필요한 상세 로그를 선택해 볼 수 있습니다.<br>관련 용어 · [Environment Variable](#d2-term-환경-변수) · [DEBUG](#d2-term-debug)
- **libcamerify**: libcamerify는 V4L2 호환 계층을 미리 불러온 상태로 Application을 실행하는 스크립트입니다.
- <a id="d2-term-library"></a>**Library**: 다른 프로그램이 사용할 수 있도록 기능을 모아 둔 Software입니다.
- <a id="d2-term-line-length"></a>**Line Length**: Sensor가 한 줄을 처리하는 길이를 Pixel 단위로 나타낸 값이며, 출력 너비와 HBLANK의 합입니다.
- <a id="d2-term-linux"></a>**Linux**: 컴퓨터의 장치와 자원을 관리하는 운영체제 Kernel입니다.
- <a id="d2-term-lockf"></a>**lockf**: 파일이나 장치에 잠금을 걸거나 푸는 Function입니다. libcamera는 여러 libcamera Instance가 같은 Media Device를 함께 사용하지 못하게 하려고 씁니다.
- <a id="d2-term-log"></a>**LOG**: 심각도에 따라 Message를 기록하는 Macro이며, Fatal 심각도는 디버그 검사와 달리 NDEBUG 정의 여부와 관계없이 Process를 중단합니다.<br>관련 용어 · [ASSERT](#d2-term-assert) · [NDEBUG](#d2-term-ndebug)<br>[재설정 실패 뒤 남은 스트림 →](#d12-configure-failures)
- <a id="d2-term-매크로"></a>**Macro**: 전처리 단계에서 정의에 따라 토큰으로 확장되는 이름입니다. C와 C++에서 사용하며, 값이나 코드 조각을 나타내거나 Argument를 받을 수 있습니다.
- <a id="d2-term-main-path-self-path"></a>**Main Path / Self Path**: RkISP1 ISP의 두 출력 경로이며, 받을 수 있는 Format과 크기가 다를 수 있습니다.
- <a id="d2-term-mapping"></a>**Mapping**: Buffer를 프로그램이나 출력 장치가 사용할 수 있도록 연결하는 일입니다. 예를 들어 cam이 Buffer의 내용을 파일로 저장할 때는 내용을 읽을 수 있도록 Buffer를 프로그램의 Memory 주소에 연결합니다.
- <a id="d2-term-match"></a>**match**: Handler가 자신이 맡을 장치를 찾아 카메라를 구성해 보는 단계입니다.
- <a id="d2-term-media-bus-code"></a>**Media Bus Code**: Sensor와 Hardware 블록 사이에서 주고받는 데이터 Format을 나타내는 값입니다.
- <a id="d2-term-media-device"></a>**Media Device**: 영상 장치와 그 연결 구성을 관리하는 Linux의 장치입니다.
- <a id="d2-term-media-entity"></a>**Media Entity**: Media Device의 Graph를 이루는 구성 요소입니다.
- <a id="d2-term-media-graph"></a>**Media Graph**: 카메라를 이루는 장치와 Pad, Media Link의 연결 관계를 나타낸 Graph입니다.
- <a id="d2-term-media-link"></a>**Media Link**: 한 장치의 Source Pad와 다른 장치의 Sink Pad를 잇는 연결이며, 활성화 상태를 Flag로 나타냅니다.
- <a id="d2-term-media_lnk_fl_enabled"></a>**MEDIA_LNK_FL_ENABLED**: Media Link가 활성화되어 있음을 나타내는 Flag입니다. 영상 경로를 구성할 때 이 Flag로 해당 Link가 켜져 있는지 확인할 수 있습니다.<br>관련 용어 · [Media Link](#d2-term-media-link) · [Flag](#d2-term-flag)<br>코드 · `MediaLink::setEnabled`<br>[둘째 미디어 링크 실패 뒤의 상태 →](#d14-dev-link-activation-callers)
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
- <a id="d2-term-ndebug"></a>**NDEBUG**: 정의하면 ASSERT의 디버그 검사를 비활성화하지만 LOG의 Fatal 중단 동작은 끄지 않는 빌드 Macro입니다.<br>관련 용어 · [ASSERT](#d2-term-assert) · [LOG](#d2-term-log)
- <a id="d2-term-node"></a>**Node**: 연결 관계를 나타내는 Graph의 구성 요소입니다. Device Node는 운영체제에서 장치에 접근하는 지점을 뜻하기도 합니다.
- <a id="d2-term-not_present"></a>**NOT_PRESENT**: 카메라가 없어졌다고 Framework에 알리는 상태 값입니다.
- <a id="d2-term-null"></a>**null**: 값이나 참조 대상이 없음을 나타내는 표현입니다.
- <a id="d2-term-nv12"></a>**NV12**: 밝기와 색차를 두 논리 Plane에 나누어 담는 YUV 4:2:0 Pixel Format입니다. 색차 Plane에는 Cb와 Cr이 교대로 배열되며, 색차는 가로와 세로 방향으로 표본을 줄입니다. 실제 Buffer에서 Plane이 어떻게 저장되는지는 별도로 확인해야 합니다.<br>관련 용어 · [Pixel Format](#d2-term-pixel-format) · [YUV](#d2-term-yuv)<br>코드 · `StreamConfiguration`
- <a id="d2-term-nxp"></a>**NXP**: 자동차와 산업 기기 등에 쓰이는 프로세서와 반도체를 만드는 회사의 이름입니다.
- <a id="d2-term-object"></a>**Object**: 데이터와 그 데이터를 다루는 동작을 함께 가진 프로그램의 구성 요소입니다. 예를 들어 video 장치 Object는 V4L2 영상 장치 하나를 다룹니다.
- <a id="d2-term-offset"></a>**Offset**: 기준 위치에서 특정 위치까지의 거리입니다. Buffer에서는 보통 Byte 단위로 나타냅니다.
- **OK**: Android 결과의 Buffer 상태 CAMERA3_BUFFER_STATUS_OK입니다. Adapter가 해당 Buffer를 성공으로 기록했다는 뜻이며, 데이터가 온전하다는 보장은 아닙니다.
- <a id="d2-term-open-source"></a>**Open Source**: 소스 코드를 공개하고 정해진 license에 따라 사용과 수정을 허용하는 방식입니다.
- <a id="d2-term-packing"></a>**Packing**: Pixel 값을 Memory에 담는 방식입니다. 비트를 빈틈없이 이어 담는 방식, 압축해 담는 방식, 따로 묶지 않는 방식이 있습니다. Bit Depth가 같아도 이 방식이 다르면 데이터의 배치가 다릅니다.
- <a id="d2-term-pad"></a>**Pad**: 장치에서 데이터가 들어오거나 나가는 연결 지점입니다. 들어오는 쪽이 Sink Pad이고 나가는 쪽이 Source Pad입니다.
- <a id="d2-term-parameter"></a>**Parameter**: 동작 조건이나 설정을 나타내는 값입니다.
- <a id="d2-term-params"></a>**params**: RkISP1의 ISP에 처리 설정값을 전달하는 Device Node입니다.
- <a id="d2-term-params-block"></a>**Params Block**: RkISP1의 ISP에 전달하는 처리 설정값을 기능별로 나눈 묶음입니다. Driver가 지원하는 묶음의 종류는 다를 수 있습니다.
- <a id="d2-term-pipe"></a>**Pipe**: 데이터를 한 곳에서 다른 곳으로 전달하는 통로입니다.
- <a id="d2-term-pipeline"></a>**Pipeline**: Sensor에서 나온 영상 데이터가 여러 장치를 거쳐 처리되고 전달되는 흐름입니다. libcamera에서는 장치별로 다른 이 흐름을 Pipeline Handler가 관리합니다.
- <a id="d2-term-pipeline-handler"></a>**Pipeline Handler**: 장치 종류에 맞게 영상 처리 경로인 Pipeline을 관리하는 객체입니다. 장치를 찾아 카메라를 구성하고 해당 장치의 동작을 처리합니다. 장치별 차이를 담당하므로 동작을 살펴볼 때는 해당 장치를 맡는 Handler부터 확인합니다. 예를 들어 UVC 카메라는 PipelineHandlerUVC가 처리합니다.<br>관련 용어 · [Factory Registration](#d2-term-factory-registration) · [REGISTER_PIPELINE_HANDLER](#d2-term-register_pipeline_handler)<br>코드 · `PipelineHandler::match`<br>[시작 성공과 빈 목록 →](#d8-normal-flow)
- <a id="d2-term-pisp"></a>**PiSP**: Raspberry Pi 5에 쓰이는 영상 처리 Hardware의 이름입니다. libcamera는 VC4 계열과 별도의 Pipeline Handler로 다룹니다.
- <a id="d2-term-pixel"></a>**Pixel**: 영상을 구성하는 작은 단위로, 위치에 따른 색이나 밝기 정보를 나타냅니다.
- <a id="d2-term-pixel-array"></a>**Pixel Array**: Sensor에 놓인 전체 Pixel의 격자입니다. 영상에 쓰지 않는 Pixel도 포함합니다.
- <a id="d2-term-pixel-format"></a>**Pixel Format**: Pixel Format은 영상의 Pixel 값을 데이터로 표현하는 방식입니다. Format에 따라 색 성분이 Buffer의 Plane에 배치되는 방식이 달라지므로, 영상 크기만 보고 Memory 배치를 가정하지 마세요.<br>관련 용어 · [YUYV](#d2-term-yuyv) · [NV12](#d2-term-nv12)<br>코드 · `StreamConfiguration`<br>[영상 노드 시험과 센서 적용 →](#d13-developer-try-versus-set-format)
- <a id="d2-term-pixel-rate"></a>**Pixel Rate**: Sensor 출력의 타이밍 계산에 쓰는 초당 Pixel 수입니다.
- <a id="d2-term-plane"></a>**Plane**: 영상 데이터를 나누어 표현하거나 저장할 때 구분하는 부분입니다. 예를 들어 영상 형식에 따라 밝기와 색 성분을 서로 다른 논리 Plane으로 나눌 수 있습니다. 실제 Buffer의 저장 영역이 어떻게 배치되는지는 별도로 확인합니다.
- <a id="d2-term-플랫폼"></a>**Platform**: 카메라를 사용할 칩과 보드, 그 위에서 동작하는 Driver를 묶어 가리키는 말입니다.
- <a id="d2-term-pointer"></a>**Pointer**: Memory에 있는 Object를 가리키는 값입니다. 예를 들어 Stream Pointer가 null이면 아무 Object도 가리키지 않습니다.
- **PPM**: Portable Pixmap의 약자로, 짧은 텍스트 헤더 뒤에 RGB Pixel 값을 저장하는 단순한 컬러 영상 파일 형식입니다.
- <a id="d2-term-preferred-pipeline-list"></a>**Preferred Pipeline List**: 시도할 Handler의 이름과 순서를 정하는 설정입니다. 값이 있으면 목록 밖의 Handler는 시도하지 않습니다.
- <a id="d2-term-present"></a>**PRESENT**: Android Adapter가 카메라가 존재한다고 Framework에 알리는 상태 값입니다. 열기 성공을 보장하지는 않습니다.
- <a id="d2-term-프로세스"></a>**Process**: 실행 중인 프로그램 하나입니다. 같은 프로그램을 두 번 실행하면 Process도 두 개가 됩니다.
- <a id="d2-term-qbuf"></a>**QBUF**: V4L2에서 Buffer를 Queue에 넣도록 요청하는 동작입니다. 호환 계층은 Buffer를 Request에 담아 바로 제출하거나 시작 전까지 보관합니다.<br>관련 용어 · [V4L2](#d2-term-v4l2) · [STREAMON](#d2-term-streamon)<br>[기존 앱의 지원 범위와 촬영 순서 →](#d6-normal-capture-flow)
- **QUERYBUF**: QUERYBUF는 Buffer의 길이, 위치 값, 상태를 확인하는 호출입니다.
- **QUERYCAP**: QUERYCAP은 장치의 Driver 이름과 지원 기능을 확인하는 호출입니다.
- **QUERYCTRL**: QUERYCTRL(VIDIOC_QUERYCTRL)은 V4L2에서 Control 정보를 조회하는 ioctl이지만, 이 호환 계층의 지원 목록에는 없어 호환 계층이 연 카메라 fd에 호출하면 ENOTTY로 실패합니다.
- <a id="d2-term-queue"></a>**Queue**: 나중에 처리할 항목을 모아 두는 대기열입니다. 예를 들어 Buffer를 장치의 Queue에 등록하면 장치가 이를 사용해 영상 데이터를 처리합니다.
- <a id="d2-term-queueing"></a>**Queueing**: 항목을 나중에 처리할 수 있도록 Queue에 넣는 동작입니다.
- <a id="d2-term-raw"></a>**RAW**: Sensor가 내보낸 데이터를 완성된 영상 Format으로 처리하기 전의 영상 데이터입니다. Sensor에 따라 Bayer 데이터나 단색 데이터 등이 될 수 있습니다.
- <a id="d2-term-reentrancy"></a>**Reentrancy**: Reentrancy는 한 동작이 끝나기 전에 같은 Function이나 같은 Object의 다른 Function을 다시 호출해 진입하는 일입니다. 예를 들어 CameraHalManager가 Mutex를 잡은 채 Callback을 호출했다고 가정해 보세요. 그 Callback이 같은 Manager의 open이나 getCameraInfo를 호출하면 같은 Mutex를 기다리다가 Deadlock이 생길 수 있습니다.<br>관련 용어 · [Mutex](#d2-term-mutex) · [Deadlock](#d2-term-deadlock) · [Callback](#d2-term-callback)<br>코드 · `CameraHalManager::open`<br>[제거와 잠금 위험 →](#d5-dev-removal-branches)
- <a id="d2-term-register"></a>**Register**: 장치의 설정이나 상태 값을 저장하는 Hardware의 작은 저장 공간입니다.
- <a id="d2-term-register_pipeline_handler"></a>**REGISTER_PIPELINE_HANDLER**: Pipeline Handler 구현을 libcamera에 등록하는 Macro입니다. 새 구현을 등록하면 해당 Handler를 생성하는 Factory가 목록에 포함됩니다.<br>관련 용어 · [Pipeline Handler](#d2-term-pipeline-handler) · [Factory Registration](#d2-term-factory-registration)<br>코드 · `PipelineHandler`<br>[팩토리 선택과 장치 점유 →](#d8-match-loop)
- <a id="d2-term-정규식"></a>**Regular Expression**: 찾으려는 문자열의 모양을 기호로 나타내는 표기입니다.
- <a id="d2-term-release-release"></a>**Release (release)**: 획득한 사용권을 돌려주는 단계입니다.
- **REQBUFS**: REQBUFS는 영상 Buffer를 요청하는 호출이며, 개수를 0으로 지정하면 해제를 요청합니다.
- <a id="d2-term-request"></a>**Request**: 촬영에 사용할 Buffer와 촬영 설정인 Control 값을 담아 카메라에 제출하는 작업 단위입니다. Buffer는 결과 영상 데이터를 담을 공간입니다. Camera::queueRequest가 0을 반환하면 제출이 성공한 것이며 촬영이 끝났다는 뜻은 아닙니다. 완료된 Request와 각 Frame의 상태를 따로 확인합니다.<br>관련 용어 · [Stream](#d2-term-stream) · [FrameBuffer](#d2-term-framebuffer) · [RequestComplete](#d2-term-requestcomplete) · [RequestCancelled](#d2-term-requestcancelled)<br>코드 · `Camera::queueRequest`<br>[UVC 요청의 접수와 제출 →](#d11-request)
- <a id="d2-term-requestcancelled"></a>**RequestCancelled**: 촬영 중단으로 Request가 취소되어 완료되었음을 나타내는 상태입니다. 연결된 Buffer 중 취소된 것이 있으면 완료 상태가 RequestComplete 대신 이 값으로 설정됩니다.<br>관련 용어 · [RequestComplete](#d2-term-requestcomplete) · [FrameCancelled](#d2-term-framecancelled)<br>코드 · `Request::status`<br>[버퍼 완료와 요청 알림 순서 →](#d11-order)
- <a id="d2-term-requestcomplete"></a>**RequestComplete**: 취소된 Buffer 없이 Request 처리가 완료되었음을 나타내는 상태입니다. 이 상태만으로 영상의 유효성이 보장되지는 않으므로 각 Frame의 상태를 확인해야 합니다.<br>관련 용어 · [FrameMetadata](#d2-term-framemetadata) · [FrameError](#d2-term-frameerror)<br>코드 · `Request::status`<br>[버퍼 완료와 요청 알림 순서 →](#d11-order)
- <a id="d2-term-requeueing"></a>**Requeueing**: 처리가 끝난 항목을 다시 사용하도록 Queue에 넣는 동작입니다.
- <a id="d2-term-resizer"></a>**Resizer**: RkISP1의 출력 경로에서 ISP가 보낸 영상을 자르거나 크기를 바꾸는 장치입니다. 영상을 받는 Video Node 앞에 있습니다. i.MX8MP처럼 여기에서 자르기를 지원하지 않는 칩도 있습니다.
- <a id="d2-term-resolution"></a>**Resolution**: 영상의 가로와 세로 크기를 Pixel 수로 나타낸 값입니다.
- <a id="d2-term-자원-비용"></a>**Resource Cost**: 카메라를 사용할 때 드는 공유 Hardware의 사용량을 0부터 100까지로 추정한 값이며, 클수록 많이 씁니다. HAL이 카메라마다 보고합니다. 함께 쓸 수 없는 장치로 보고되지 않은 카메라들의 합이 100 이하이면 Android는 동시에 열 수 있다고 봅니다.
- <a id="d2-term-reusebuffers"></a>**ReuseBuffers**: Request를 재사용할 때 addBuffer()로 이전에 등록한 Buffer를 그대로 유지하는 선택값입니다. Fence는 재사용되지 않지만 취소 후에도 Buffer에 남아 있을 수 있습니다. 따라서 Fence를 사용할 때는 이 선택값을 쓰지 않아야 합니다.<br>관련 용어 · [Request](#d2-term-request) · [Fence](#d2-term-fence)<br>코드 · `Request::reuse`<br>[늦은 완료 통지와 버퍼 재사용 →](#d12-reuse-fence)
- <a id="d2-term-rgb"></a>**RGB**: 빨강, 초록, 파랑의 세 가지 색 성분을 조합하여 Pixel의 색을 나타내는 방식입니다.
- <a id="d2-term-rk3399"></a>**RK3399**: Rockchip이 만든 프로세서 칩의 모델명으로, 연산 장치와 영상 관련 기능을 하나의 칩에 담고 있습니다.
- <a id="d2-term-rkisp1"></a>**RkISP1**: Rockchip의 일부 칩 등에 들어가는 ISP와 이를 움직이는 Kernel Driver의 이름입니다. libcamera에는 이 ISP를 맡는 같은 이름의 Pipeline Handler가 있습니다.
- <a id="d2-term-root-권한"></a>**Root Privileges**: Linux에서 시스템의 모든 설정과 장치를 바꿀 수 있는 최고 관리자 권한입니다.
- <a id="d2-term-route"></a>**Route**: Subdevice 내부에서 Sink Pad의 Stream과 Source Pad의 Stream을 연결하는 설정입니다. 현재 사용하도록 설정된 Route를 Active Route라고 합니다.
- <a id="d2-term-s_fmt"></a>**S_FMT**: V4L2에서 영상 Format의 설정을 요청하는 동작이며, 호환 계층은 Format을 확인한 뒤 Camera의 configure()로 적용합니다.<br>관련 용어 · [V4L2](#d2-term-v4l2) · [Format](#d2-term-형식)<br>[기존 앱의 지원 범위와 촬영 순서 →](#d6-normal-capture-flow)
- <a id="d2-term-scalercropmaximum"></a>**ScalerCropMaximum**: Sensor의 유효 Pixel 배열에서 controls::ScalerCrop에 사용할 수 있는 최대 사각형을 나타내는 Camera 속성입니다. Camera 설정이 성공한 뒤에만 유효하며 새 설정을 적용하면 값이 바뀔 수 있습니다.<br>관련 용어 · [Digital Crop](#d2-term-digital-crop) · [Sensor](#d2-term-센서)<br>코드 · `properties::ScalerCropMaximum`
- <a id="d2-term-sdd"></a>**SDD**: Software의 구조, 구성 요소 사이의 관계, 동작 방식과 설계 이유를 정리한 설계 문서입니다.
- <a id="d2-term-보안-실행-환경"></a>**Secure Execution Environment**: 실행 파일을 실행한 사용자보다 높은 권한으로 동작할 때처럼 Linux가 보안을 위해 일부 기능을 제한하는 상태입니다. 이때 libcamera는 일부 Environment Variable을 읽지 않을 수 있습니다. Android처럼 이 상태를 검사하지 않는 환경에서는 평소처럼 읽습니다.
- <a id="d2-term-selection-api"></a>**Selection API**: Sensor의 읽기 가능 영역, 활성 영역, crop 영역 같은 사각형 범위를 조회하거나 지정하는 V4L2 Interface입니다.
- <a id="d2-term-센서"></a>**Sensor**: 빛을 받아 Pixel 값으로 바꾸어 영상 데이터를 내보내는 부품입니다.<br>관련 용어 · [SensorTimestamp](#d2-term-sensortimestamp) · [SensorConfiguration](#d2-term-sensorconfiguration)<br>[출력 크기와 센서 모드의 차이 →](#d13-developer-sensor-format-overview)
- <a id="d2-term-sensorconfiguration"></a>**SensorConfiguration**: Application이 Sensor의 Bit Depth, crop, 축소 방식, 출력 크기를 지정하는 설정 묶음입니다.<br>관련 용어 · [Sensor](#d2-term-센서) · [ScalerCropMaximum](#d2-term-scalercropmaximum)<br>[센서 설정의 결정과 적용 →](#d13-developer-sensor-mode-model)
- <a id="d2-term-sensortimestamp"></a>**SensorTimestamp**: Sensor의 유효 Pixel 배열에서 첫 번째 행이 노출되는 시각을 나타내며 Metadata로 반환되는 값입니다. 시스템 부팅 이후의 시간을 Nanosecond로 표현하며, 취소된 Buffer의 timestamp를 복사한 경우 그 값은 유효하지 않을 수 있습니다.<br>관련 용어 · [Metadata](#d2-term-metadata) · [Sensor](#d2-term-센서)<br>코드 · `Request::metadata`<br>[완료와 메타데이터의 유효 범위 →](#d10-dev-completion)
- <a id="d2-term-공유-포인터"></a>**Shared Pointer**: Shared Pointer는 여러 곳에서 Object의 소유권을 나누어 갖게 하는 C++ 도구입니다. 공유 소유자가 하나라도 남아 있으면 Object가 유지됩니다. 마지막 소유자가 사라지면 삭제 작업이 실행됩니다. Object가 예상보다 오래 유지되는 이유를 조사할 때는 보관된 Shared Pointer를 확인하세요.<br>관련 용어 · [Weak Reference](#d2-term-weak-reference) · [std::unique_ptr](#d2-term-std-unique_ptr)<br>코드 · `std::shared_ptr`<br>[등록 시점과 중복 ID →](#d8-startup-notification-order)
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
- <a id="d2-term-stream"></a>**Stream**: 카메라가 영상을 내보내는 출력 하나를 나타내는 객체입니다. 예를 들어 미리보기와 녹화는 서로 다른 출력 용도입니다. Request는 촬영 설정과 출력에 사용할 Buffer를 담아 제출하는 별도의 작업 단위입니다. subdev의 Pad를 지나는 흐름을 구별하는 Subdev Stream과도 구분합니다.<br>관련 용어 · [StreamConfiguration](#d2-term-streamconfiguration) · [Request](#d2-term-request)<br>코드 · `Camera::generateConfiguration`<br>[촬영 용도에서 설정 후보까지 →](#d9-dev-basic-parts)
- <a id="d2-term-streamconfiguration"></a>**StreamConfiguration**: 하나의 영상 Stream에 적용할 설정을 담는 구조입니다. Pixel Format과 크기, Stride, frameSize, bufferCount를 확인해 적용된 설정과 필요한 Buffer 구성을 파악할 수 있습니다.<br>관련 용어 · [Stream](#d2-term-stream) · [CameraConfiguration](#d2-term-cameraconfiguration)<br>코드 · `StreamConfiguration`<br>[촬영 용도에서 설정 후보까지 →](#d9-dev-basic-parts)
- <a id="d2-term-streaming"></a>**Streaming**: 영상 같은 데이터를 연속해서 주고받는 동작입니다.
- <a id="d2-term-streamoff"></a>**STREAMOFF**: STREAMOFF는 영상 Streaming을 멈춰 달라고 요청하는 호출입니다.
- <a id="d2-term-streamon"></a>**STREAMON**: V4L2에서 영상 Stream의 시작을 요청하는 동작이며, 호환 계층은 Camera를 시작한 뒤 대기 중인 Request를 제출합니다.<br>관련 용어 · [QBUF](#d2-term-qbuf) · [Request](#d2-term-request)<br>[부분 실패와 두 해제 경로 →](#d6-release-and-errors)
- <a id="d2-term-streamrole"></a>**StreamRole**: 미리보기, 녹화, 정지 영상, RAW처럼 원하는 용도를 알려 주는 값입니다.<br>관련 용어 · [StreamConfiguration](#d2-term-streamconfiguration)<br>[촬영 용도에서 설정 후보까지 →](#d9-dev-basic-parts)
- <a id="d2-term-stride"></a>**Stride**: Memory에서 영상 한 줄의 시작부터 다음 줄의 시작까지의 Byte 수입니다.
- <a id="d2-term-struct"></a>**Struct**: 관련된 여러 값을 하나로 묶어 표현하는 자료형입니다.
- <a id="d2-term-subdev"></a>**subdev**: Sensor처럼 영상 장치를 구성하는 부품을 사용자 공간에서 개별로 제어하도록 드러낸 V4L2 장치입니다.
- <a id="d2-term-subdev-stream"></a>**Subdev Stream**: subdev의 Pad 하나를 지나는 데이터 흐름을 구별하는 단위입니다. Pad 번호와 Stream 번호를 묶어 가리킵니다.
- <a id="d2-term-sync_file"></a>**sync_file**: Linux Kernel이 Fence를 fd로 전달하는 방식입니다.
- <a id="d2-term-systemdevices"></a>**SystemDevices**: Camera 동작에 사용되는 시스템 장치의 Major 및 Minor 번호 목록을 담는 속성입니다. V4L2 호환 계층은 이 번호로 Device Node를 Camera에 연결하며 여러 Camera가 같은 장치를 보고할 수 있습니다.<br>관련 용어 · [Device Node](#d2-term-device-node) · [V4L2](#d2-term-v4l2)<br>코드 · `CameraManager`<br>[기존 앱의 지원 범위와 촬영 순서 →](#d6-normal-capture-flow)
- <a id="d2-term-스레드"></a>**Thread**: Process 안에서 작업을 순서대로 실행하는 흐름입니다. 한 Process에 여러 개가 있을 수 있습니다.
- **TIFF**: Tag Image File Format의 약자로, 영상 데이터와 그 속성을 태그 구조로 저장하는 파일 형식이며 DNG의 바탕이 됩니다.
- <a id="d2-term-timeout"></a>**Timeout**: 정해 둔 대기 시간이 지나 만료되는 상황입니다.
- <a id="d2-term-transform"></a>**Transform**: 회전이나 뒤집기처럼 영상의 방향에 적용할 변환입니다.
- <a id="d2-term-tryformat"></a>**TryFormat**: 활성 상태를 바꾸지 않고 subdev가 어떤 Format을 받아들이는지 시험하는 설정 방식입니다.<br>관련 용어 · [ActiveFormat](#d2-term-activeformat)<br>[영상 노드 시험과 센서 적용 →](#d13-developer-try-versus-set-format)
- <a id="d2-term-tuning-file"></a>**Tuning File**: 특정 Sensor와 Platform의 영상 처리를 조정하는 값을 담은 파일입니다.
- <a id="d2-term-udev"></a>**udev**: Linux에서 장치가 연결되거나 분리되는 것을 감지하고, 장치에 접근할 Node를 관리하는 시스템 구성 요소입니다. libcamera는 이를 이용해 장치를 찾고 변화를 통지받습니다.
- <a id="d2-term-unbind"></a>**unbind**: Kernel Driver와 장치의 연결을 끊는 일입니다. Hotplug 시험은 카메라를 실제로 뽑는 대신 이 동작을 사용합니다.
- <a id="d2-term-uniquefd"></a>**UniqueFD**: fd 하나를 단독으로 소유하고 소멸할 때 닫는 Object입니다.
- <a id="d2-term-usb"></a>**USB**: 컴퓨터와 주변 장치를 연결하여 데이터를 주고받고 전원을 공급할 수 있게 하는 표준 규격입니다.
- **USERPTR**: USERPTR은 Application이 마련한 Memory를 영상 Buffer로 쓰는 방식이며, 이 호환 계층은 지원하지 않습니다.
- <a id="d2-term-uvc"></a>**UVC**: 웹캠 같은 영상 장치가 범용 직렬 버스 연결을 통해 컴퓨터와 통신하는 방법을 정한 표준입니다.
- <a id="d2-term-v4l2"></a>**V4L2**: Linux에서 프로그램이 카메라 같은 영상 장치를 제어하고 영상 데이터를 주고받을 때 사용하는 Kernel Interface입니다.<br>관련 용어 · [V4L2 Control](#d2-term-v4l2-control) · [Device Node](#d2-term-device-node)<br>[장치 차이를 덜어 주는 촬영 인터페이스 →](#d1-product-overview)
- <a id="d2-term-v4l2-control"></a>**V4L2 Control**: 노출이나 게인처럼 Driver의 설정값을 읽거나 바꾸는 V4L2의 항목입니다.
- <a id="d2-term-v4l2_colorspace_default"></a>**V4L2_COLORSPACE_DEFAULT**: V4L2에서 기본 Color Space를 나타내는 값입니다. Subdevice가 이 값을 반환하면 libcamera는 명시적인 Color Space가 없는 것으로 표현합니다.<br>관련 용어 · [V4L2](#d2-term-v4l2) · [Color Space](#d2-term-color-space)<br>코드 · `V4L2Subdevice::getFormat`<br>[포맷 전파와 색 공간 검사 →](#d14-dev-format-propagation-and-color-space)
- <a id="d2-term-variable"></a>**Variable**: 프로그램에서 값을 저장하고 이름으로 참조하는 공간입니다.
- <a id="d2-term-vblank"></a>**VBLANK**: 한 Frame에서 보이는 줄 뒤에 더해지는 수직 여백입니다.
- <a id="d2-term-vc4"></a>**VC4**: 라즈베리 파이의 일부 모델에 들어 있는 브로드컴 영상 처리 Hardware 계열을 가리키는 이름이며, 이 장에서는 해당 계열용 카메라 Platform을 구분할 때 씁니다.
- <a id="d2-term-video-node"></a>**Video Node**: 프로그램이 영상 데이터를 주고받을 때 여는 V4L2 Device Node입니다.
- <a id="d2-term-vimc"></a>**vimc**: 실제 카메라 없이 시험하는 데 쓰는 가상 미디어 Driver입니다.
- <a id="d2-term-virtual-function"></a>**Virtual Function**: 기반 Class에서 선언하고 파생 Class에서 동작을 재정의할 수 있는 Function입니다.
- <a id="d2-term-weak-reference"></a>**Weak Reference**: Weak Reference는 대상을 가리키지만 대상의 수명을 늘리지 않는 참조입니다. 다른 곳에 강한 참조가 남아 있지 않으면 대상이 사라질 수 있습니다. Weak Reference가 있다는 이유만으로 대상이 계속 살아 있다고 가정하지 마세요.<br>관련 용어 · [Shared Pointer](#d2-term-공유-포인터)<br>코드 · `std::weak_ptr`<br>[등록 시점과 중복 ID →](#d8-startup-notification-order)
- <a id="d2-term-xdg_config_home"></a>**XDG_CONFIG_HOME**: 사용자별 설정 디렉터리 위치를 지정하는 Environment Variable입니다. libcamera는 이 Variable이 존재하면 해당 값을 사용자 설정 위치로 사용하고, 없으면 HOME을 기준으로 위치를 정합니다.<br>관련 용어 · [Environment Variable](#d2-term-환경-변수) · [libcamera](#d2-term-libcamera)<br>코드 · `GlobalConfiguration::load`
- <a id="d2-term-yuv"></a>**YUV**: 영상의 색을 밝기 성분 하나와 색 차이 성분 두 개로 나누어 나타내는 방식입니다.
- <a id="d2-term-yuyv"></a>**YUYV**: 두 Pixel이 색차 한 쌍을 공유하며 밝기와 색차를 하나의 논리 Plane에 함께 담는 YUV 4:2:2 Pixel Format입니다. Pixel 두 개가 한 묶음이므로 홀수 폭의 마지막 묶음에는 추가 밝기 표본을 채워야 합니다.<br>관련 용어 · [Pixel Format](#d2-term-pixel-format) · [YUV](#d2-term-yuv)<br>[장치별 차이와 프레임 확인 →](#d9-limits)

<a id="doc-3"></a>

For Vendors

# 새 보드의 기본 지원과 추가 구현

검토용 문서

새 보드에서 첫 프레임을 얻으려면 기존 장치 처리와 센서 지원을 확인한 뒤 필요한 부분만 구현해야 합니다. 카메라가 목록에 나타나는지부터 시작해 센서 정보와 화질 계산을 준비하고, 실제 영상으로 모드와 제어 반영을 확인합니다.

[앱에서 카메라까지의 연결 경로](#d1-fig-stack) · [cam -l의 시작과 목록 결과](#d3-fig-empty-list-verdict)

## <a id="d3-support-scope-classification"></a>기존 지원과 첫 프레임 확인

장치별 카메라 처리를 맡는 파이프라인 핸들러가 이미 보드의 장치를 지원하는지 먼저 확인합니다. 공식 문서에는 전용 핸들러의 예로 Intel IPU3와 Raspberry Pi 3·4·Zero가 있고, 범용 핸들러에는 USB 비디오 클래스 카메라용 uvcvideo와 i.MX7 등을 위한 simple이 있습니다. 목록에 없으면 추가 조사가 필요하고, 목록에 있어도 대상 보드에서의 동작을 따로 확인해야 합니다.

cam -l에 번호가 붙은 카메라가 보이면 cam -c 1로 획득과 기본 설정 생성을 시도합니다. Using camera … as cam0는 두 단계의 성공을 뜻합니다. Failed to get default 스트림 configuration은 획득한 뒤 설정 생성에 실패했다는 뜻이므로 핸들러를 새로 만들기 전에 설정 실패를 조사합니다.

이어서 cam -c 1 `--capture=1`에서 완료 줄을 확인합니다. 시작 안내나 취소된 Request는 완료로 세지 않습니다. 완료 줄 하나는 취소되지 않은 Request 하나의 완료만 보여 주므로 영상 내용과 화면 표시, 연속 촬영을 따로 확인합니다.

빈 목록이나 종료 코드 0만으로 미지원이라 판단하지 않습니다. 장치와 커널 드라이버, 핸들러의 빌드 포함 여부와 시도 설정, 접근 권한을 확인하고 다시 시험합니다.

### <a id="d3-fig-empty-list-verdict"></a>cam -l의 시작과 목록 결과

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

[시작 성공과 빈 목록](#d8-normal-flow)

## <a id="d3-vendor-registration"></a>PipelineHandler 등록과 구현

기존 핸들러가 장치를 맡지 못한다고 확인되면 `PipelineHandler`를 상속하고 `match()`를 구현한 뒤 `REGISTER_PIPELINE_HANDLER`로 이름을 등록합니다.

UVC는 PipelineHandlerUVC를 uvcvideo라는 이름으로 등록합니다. 새 이름이 기존 등록 이름과 중복되지 않는지 확인합니다.

같은 장치를 반복해서 시도한다면 장치 점유와 카메라 등록을 확인하고 중복 카메라 ID로 등록이 거절됐는지 로그를 조사합니다.

### 목록 유무와 반환값에 따른 팩토리 반복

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

[팩토리 선택과 장치 점유](#d8-match-loop)

## <a id="d3-vendor-driver-requirements"></a>RAW 센서 드라이버 요구사항

영상 처리 전 센서 데이터인 RAW를 사용하는 경우 센서 로그의 matched by 뒤가 `CameraSensorRaw`인지 확인합니다. 초기화 실패로 이 로그가 없다면 Failed to create 센서보다 앞선 같은 센서의 오류부터 살펴봅니다.

`CameraSensorRaw`는 픽셀 배열의 크롭 경계인 CROP_BOUNDS, 기본 영역인 CROP_DEFAULT, 현재 영역인 CROP을 조회합니다. 하나라도 실패하면 초기화가 중단되므로 드라이버 공급자에게 세 영역의 지원을 요청합니다.

빛을 받는 시간인 노출과 신호를 키우는 아날로그 게인, 수평·수직 여백, 픽셀 속도, 카메라 배치 정보가 필요합니다. 각각 V4L2_CID_EXPOSURE, V4L2_CID_ANALOGUE_GAIN, V4L2_CID_HBLANK, V4L2_CID_VBLANK, V4L2_CID_PIXEL_RATE, V4L2_CID_CAMERA_ORIENTATION 중 하나라도 없으면 오류가 나므로 커널 드라이버를 수정해야 합니다.

검사는 노출 제어의 존재만 확인하므로 단위가 영상의 줄 수인지도 공급자에게 확인합니다. 반전을 쓴다면 반전 제어가 쓰기 가능하고 변경된 색 픽셀 배열을 드라이버가 올바르게 알리는지도 확인합니다. CameraSensorLegacy는 배치 제어가 없어도 그 자체로 실패하지 않고 영역 조회 실패에는 기본값을 사용하므로 같은 실패 기준을 적용하지 않습니다.

### RAW 센서의 영역 조회와 필수 제어 검사

```mermaid
flowchart TB
  v1["CameraSensorRaw · 크롭 영역 조회"]
  v2["CameraSensorRaw · 필수 제어 확인"]
  v3["CameraSensorRaw · 초기화 실패"]
  v4["CameraSensorRaw · 다음 초기화 진행"]
  v5["CameraSensorRaw · 오류 반환"]
  v1 -->|"조회 성공"| v2
  v1 -->|"조회 실패"| v3
  v2 -->|"모두 있음"| v4
  v2 -->|"하나라도 없음"| v5
```

## CameraSensorHelper와 튜닝

센서에 쓰는 게인 코드는 실제 신호 증폭 배율과 같지 않으며 변환 규칙도 센서마다 다릅니다. `CameraSensorHelper`가 코드와 배율을 양방향으로 변환하므로 사용할 libcamera 버전에 해당 모델이 등록되어 있는지 확인하고 없으면 변환을 구현합니다.

화질을 조정하는 튜닝은 게인 변환과 별개입니다. 대상 플랫폼과 센서에 맞는 튜닝 파일을 준비하고 제품에서 사용할 조명과 모드로 화질을 평가합니다. 같은 센서를 다른 플랫폼에서 지원한다는 사실만으로 파일을 재사용하지 않습니다.

지원 센서 목록에 모델이 있어도 원하는 모드와 튜닝 상태, 대상 보드의 검증 여부는 알 수 없습니다. 목록에 없는 센서도 Linux 커널이 지원하면 확장할 수 있지만 필요한 통합 작업량은 따로 확인합니다.

## <a id="d3-vendor-ipa"></a>IPA 구현과 설치

영상 통계로 노출과 색 등을 계산하는 별도 모듈을 IPA라고 합니다. 대상 핸들러와 이름 및 버전이 맞고 제품 요구를 충족하면 기존 모듈을 사용합니다. 센서만 바뀌었다면 먼저 `CameraSensorHelper`의 게인 변환과 튜닝 파일을 확인하고, 필요한 계산이 없을 때 핸들러의 인터페이스에 맞춰 IPA를 구현하거나 수정합니다.

공유 객체는 ipaModuleInfo와 ipaCreate를 C 연결 규약으로 내보내야 합니다. 새 핸들러에는 pipeline_ipa_mojom_mapping을 등록하고, 새 IPA는 supported_ipas와 ipas 선택지에 연결해 빌드에서 선택되게 합니다. shared_module의 설치와 ipa_names도 설정하고 핸들러에서 프록시 클래스와 최소·최대 버전을 지정해 `IPAManager::createIPA`를 호출합니다.

설치본이 선택됐는지 ipa.module_paths와 모듈의 이름 및 버전을 확인합니다. 서명 검증이 가능하고 검증에 성공하면 IPA는 같은 프로세스의 별도 스레드에서 실행됩니다. 다만 ipa.force_isolation이 참이면 격리되며, 서명 검증을 지원하지 않는 빌드나 서명이 없거나 검증에 실패한 경우에도 별도 프로세스로 격리됩니다. 아래 그림의 설치 후 재서명은 서명 대상에 포함해 libcamera와 함께 빌드한 모듈의 사례입니다. 설치 후 바이너리가 바뀌면 서명을 다시 확인합니다. 따로 빌드한 모듈은 자동 서명되지 않으므로 격리에 필요한 실행 가능 워커와 사용자·네트워크 네임스페이스 환경도 준비합니다.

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

[서명 검증과 실행 방식](#d16-proxy-decision)

## 센서 모드 확인과 실패 후 조치

제품에 필요한 화각과 센서 모드는 설정 성공만으로 판정하지 않습니다. 성공 후 드라이버가 돌려준 크기와 포맷 코드, 센서에서 읽을 영역인 크롭을 요청과 대조합니다. 이웃 픽셀을 합치는 비닝과 일부 픽셀을 건너뛰는 스키핑은 드라이버 자료로 확인합니다.

설정에 실패하면 검증, 반전, 포맷 설정 중 실패 지점과 실제 장치 상태를 확인한 뒤 다시 설정합니다.

### 비트 깊이·출력 크기 대조와 포맷 적용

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

[센서 설정의 결정과 적용](#d13-developer-sensor-mode-model)

## 결과 반환과 실제 장치 상태

RkISP1 IPA의 정상 경로에서는 요청받은 프레임 번호로 결과를 돌려줘야 합니다. 처리된 영상을 만드는 비RAW의 computeParams는 paramsComputed와 bytesused를, processStats는 metadataReady와 메타데이터를 반환합니다. RAW의 processStats도 통계 버퍼 없이 bufferId 0을 처리하고 metadataReady를 반환하는지 확인합니다.

결과 신호가 빠지면 Request가 완료되지 않을 수 있으므로 반복 촬영에서 프레임별 반환과 완료를 대조합니다. 통계 버퍼가 취소되면 IPA 호출과 metadataReady가 없으므로 Request 완료만으로 IPA 처리 성공을 판정하지 않습니다. 신호와 완료를 확인해도 영상과 통계의 프레임 일치, 메타데이터 정확성은 별도 시험이 필요합니다.

ISI 경로는 별도로 확인합니다. 획득에 성공한 뒤 크로스바 라우트를, configure에 성공한 뒤 장치 사이의 연결인 미디어 링크와 각 패드의 포맷을 장치에서 다시 읽습니다. 공통 포맷 전달은 코드와 크기만 비교하므로 요구하는 색 공간도 따로 대조합니다. 설정 전에 미디어 링크가 꺼져 있다는 사실만으로는 결함이라 판단하지 않습니다.

ISI 설정이 중간에 실패하면 앞서 적용된 미디어 링크와 포맷이 남을 수 있습니다. media-ctl -p로 실제 미디어 링크를 확인하고 저장된 상태를 반환하는 `flags()`와 비교한 뒤 재시도 방식을 정합니다. 별개의 RkISP1 경로에서 쓰는 disableLinks 방식은 변경 가능한 미디어 링크를 끄고 다시 맞추지만 미디어 장치 전체에 적용되므로 그 방식을 고려한다면 다른 카메라의 사용 여부를 먼저 확인합니다.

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

[포맷 전파와 색 공간 검사](#d14-dev-format-propagation-and-color-space)

## <a id="d3-vendor-control-delay"></a>프레임 시간과 제어 반영 확인

프레임은 영상 한 장입니다. 별도의 디지털 크롭이 없는 예에서는 출력 폭에 수평 여백을 더한 값과 출력 높이에 수직 여백을 더한 값을 곱한 뒤 픽셀 속도로 나누어 프레임 시간을 계산합니다. 현재 V4L2_CID_HBLANK, V4L2_CID_VBLANK, V4L2_CID_PIXEL_RATE를 읽어 계산하고 연속 영상의 간격과 비교합니다. 다른 모드에서는 계산에 사용할 크기와 조건을 드라이버 자료로 확인합니다. `CameraSensorRaw`의 타이밍 범위는 현재 여백이 아니라 여백의 최솟값과 최댓값으로 만든 범위입니다.

조명과 다른 자동 제어를 고정하고 노출과 게인을 각각 바꿔 영상 버퍼의 sequence에서 밝기가 달라진 프레임을 찾습니다. 요청부터 변화까지의 전체 지연과 센서 쓰기 시도부터 변화까지의 프레임 수를 따로 측정하고 전체 지연을 제품 허용치와 비교합니다.

DelayedControls의 DEBUG 로그에서 Setting 직전의 프레임 시작 순번으로 쓰기 시점을 살피되 Setting 자체를 쓰기 성공으로 판단하지 않습니다. 쓰기 뒤 지연이 반복해서 다르면 성공 여부를 먼저 확인하고, 센서 사양과 실측이 맞을 때 CameraSensorProperties의 해당 모델 exposureDelay 또는 gainDelay를 조정해 다시 시험합니다.

센서별 지연 정보가 없거나 네 값이 모두 0이면 노출 2, 게인 1, VBLANK 2, HBLANK 2가 기본값으로 쓰이지만 검증된 값은 아닙니다. RkISP1은 HBLANK를 지연 제어에 등록하지 않으며 노출·게인 메타데이터만으로 실제 반영 프레임을 판정할 수 없습니다. 프레임 누락, 정지 후 재시작, 모드 재설정 뒤에도 영상의 밝기 변화를 다시 확인합니다.

### 요청 기록부터 프레임 간격 실측까지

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

[번호와 이력의 한계](#d17-history-read)

<a id="doc-4"></a>

For Vendors

# 출력 설정과 외부 버퍼 회수 및 촬영 재시작

검토용 문서

미리보기에서 화면이 보유하던 버퍼를 다음 촬영에 다시 쓰려면 화면의 사용이 끝났는지부터 확인해야 합니다. 제품은 필요한 출력과 외부 메모리의 사용 조건을 정하고, 촬영 결과와 버퍼 회수를 확인한 뒤 재사용하거나 다시 시작합니다.

[설정과 Request 객체의 참조와 수명](#d1-fig-objects) · [후보 유무와 검사 결과에 따른 시험 분기](#d4-fig-vendor-raw-and-preview)

[재설정 실패 뒤 남은 스트림](#d12-configure-failures)

## <a id="d4-vendor-basics"></a>미리보기와 RAW의 허용 조건

제품이 미리보기와 함께 센서의 가공 전 데이터인 RAW도 요구한다면 영상 출력 두 개가 모두 필요합니다. `Camera::generateConfiguration()`이 해당 조합에 대해 `nullptr`을 반환하면 조합 사용을 중단합니다. 그림의 직접 추가 시험은 필요한 각 단일 역할의 후보를 모두 확보했을 때만 진행하고 하나라도 없으면 건너뜁니다.

원래 요청을 보관하고 `CameraConfiguration`의 `validate()` 전후에 출력 수와 포맷, 크기를 비교합니다. `Invalid`이거나 필수 출력이 빠지면 중단하고 `Adjusted`이면 변경된 값이 제품 요구를 충족하는지 판단합니다. 후보 생성 중에도 값이 바뀔 수 있으므로 `Valid`인 경우에도 원래 요청과 비교합니다. `acquire()`로 카메라 사용권을 얻고 받아들인 설정을 다시 검증해 `Valid`인지 확인한 뒤 `Camera::configure()`가 0을 반환하는지 확인합니다.

현재 RkISP1과 imx8-isi 구성은 처리 영상과 RAW를 동시에 제공하지 않습니다. 제품에 이 조합이 필수라면 장치의 경로 지원과 `PipelineHandlerRkISP1::configure()` 또는 `PipelineHandlerISI::configure()`를 확인합니다. 대상 보드에서 요청과 최종 출력 수, 포맷과 크기, `configure()` 반환값 및 각 버퍼의 프레임 상태를 시험합니다.

### <a id="d4-fig-vendor-raw-and-preview"></a>후보 유무와 검사 결과에 따른 시험 분기

```mermaid
flowchart TB
  v1["시험 담당자 · 두 순서의 역할 조합을 요청합니다"]
  v2["시험 담당자 · 후보를 원래 요청과 항목별로 비교합니다"]
  v3["시험 담당자 · 한 역할 후보에 다른 항목을 직접 추가합니다"]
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

[RkISP1의 출력 경로 배정](#d9-dev-rkisp1-paths)

## <a id="d4-vendor-plane-layout"></a>외부 버퍼의 플레인 배치

화면 장치가 쓰던 버퍼를 카메라에 맡기려면 앞선 사용이 끝났거나 그 종료를 알리는 신호를 함께 전달해야 합니다. 공급사와 누가 버퍼를 제공하고 삭제할지 합의합니다. 외부 버퍼를 누가 언제 회수할지는 공급 계약에 명시합니다. Fence를 회수하는 것과 메모리를 반환하는 것은 별개입니다. 공급사에 메모리를 반환하기 전에 카메라와 다른 모든 사용자의 버퍼 사용이 끝났고 계약상 반환 조건이 충족됐는지 확인합니다. 불확실하면 반환을 미룹니다.

영상 메모리를 나누어 담는 각 영역인 플레인의 fd와 시작 위치 오프셋, 길이 length를 장치 포맷과 대조합니다. 버퍼는 두 플레인이고 장치는 하나를 요구한다면 첫 오프셋은 0, 둘째 오프셋은 첫 length와 같아야 하며 두 fd는 같은 메모리를 가리켜야 합니다.

장치도 두 플레인을 요구하면 연속성 검사를 거치지 않지만 장치 큐에 등록할 때 오프셋은 전달되지 않습니다. 공급사에 실제 플레인 값과 장치의 플레인 수, 0이 아닌 오프셋 지원 여부를 확인합니다.

### 같은 fd 안의 플레인과 틈의 메모리 위치

```mermaid
flowchart TB
  v1["플레인 0 · 오프셋 0"]
  v2["틈 · 오프셋 307200"]
  v3["플레인 1 · 오프셋 311296"]
  v1 -->|"메모리에서 인접"| v2
  v2 -->|"메모리에서 인접"| v3
```

[플레인 위치와 메모리 연속성](#d10-dev-offset-contiguity)

## <a id="d4-vendor-partial-signal"></a>부분 신호 뒤 Fence 회수

화면의 사용 종료를 알리는 신호인 Fence를 이름 있는 변수에 담아 `Request::addBuffer()`에 전달합니다. 반환값이 0이고 Fence가 유효할 때만 버퍼가 Fence를 맡습니다. 거절되면 호출자가 남은 Fence를 다시 쓰거나 닫습니다. 성공하더라도 유효하지 않은 Fence는 버퍼에 넘어가지 않습니다.

다음 시험은 두 출력에 각각 버퍼를 등록할 수 있는 설정에서 진행합니다. 앞의 미리보기와 RAW 조합이 그 조건을 충족한다고 가정하지 않습니다. Request가 Fence 대기를 시작한 뒤 300ms 안에 두 버퍼 중 하나의 신호만 오면 Request 전체가 취소됩니다. 300ms는 Fence 대기 상한이며 완료 통지까지의 기한은 아닙니다.

신호가 온 Fence는 라이브러리가 닫습니다. 앱은 Request 완료 뒤 각 버퍼에서 `FrameBuffer::releaseFence()`를 호출해 신호가 오지 않은 Fence를 회수합니다. 감시 중에는 회수하지 않으며 회수만으로 화면의 사용이 끝났다고 판단하지 않습니다. 기본 `Request::reuse()`로 버퍼 목록을 비우거나 새 Request를 만든 뒤 버퍼를 다시 등록합니다. 앞선 사용이 계속 중이면 회수한 유효한 Fence도 함께 넘깁니다.

제품 시험에서는 한 Fence만 신호를 보내고 다른 Fence가 300ms 안에 신호를 보내지 않게 한 뒤 Request 취소와 완료, 남은 Fence의 회수와 재등록을 확인합니다. 앱이 메모리에 직접 쓰기 전에는 버퍼가 돌아왔고 앞선 사용이 끝났는지도 확인합니다.

### 두 버퍼의 서로 다른 Fence 상태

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

[외부 버퍼는 누가 회수하나요?](#d4-vendor-plane-layout)

[신호 도착과 만료 및 취소](#d15-dev-signal-cancel)

## <a id="d4-outcome"></a>촬영 성공과 동시 처리량

`Camera::queueRequest()`의 반환값 0은 버퍼와 촬영 설정을 담은 작업인 Request를 접수했다는 뜻입니다. 음수로 즉시 거절되면 반환값을 처리하고 그 호출의 완료 통지를 기다리지 않습니다. 접수했다면 앱은 Request와 등록한 버퍼를 완료 콜백까지 유효하게 유지합니다.

앱은 `requestCompleted` 통지에서 RequestComplete와 사용할 버퍼의 FrameSuccess를 모두 확인한 뒤 정상 영상으로 셉니다. 접수 뒤 장치 등록이 실패하면 Request가 취소될 수 있습니다. `FrameCancelled` 버퍼는 상태 외의 메타데이터를 사용하지 않고 FrameError 영상도 정상 영상으로 취급하지 않습니다.

제품 시험에서는 접수 건수뿐 아니라 동시에 장치에 등록된 Request 수와 유효 프레임 결과를 확인합니다. UVC의 기본 버퍼 4개와 공통 파이프라인의 Request 한도 32는 다른 자원이며 실제 장치가 32개를 받아들인다는 뜻은 아닙니다.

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

[버퍼 완료와 요청 알림 순서](#d11-order)

## <a id="d4-stop"></a>중지와 설정 전환 뒤 재시작

미리보기를 다시 시작하기 전에는 `stop()` 반환값과 장치 오류 로그를 확인하고 접수한 Request마다 완료 통지와 버퍼별로 남은 Fence를 회수합니다. 중지나 회수가 불확실하면 Request와 버퍼의 재사용을 보류합니다. 앞선 화면 사용이 끝났는지도 확인하고 Request를 다시 준비한 뒤 `start()`가 0을 반환할 때 제출합니다. 시작과 중지는 호출자가 겹치지 않게 조정합니다.

제품의 작업 큐에는 제출 시점의 촬영 회차를 함께 저장합니다. 재제출 직전에 현재 회차와 다르면 그 작업을 버려 이전 촬영의 늦은 작업이 새 미리보기에 섞이지 않게 합니다. 제품 시험에서는 이전 회차의 작업을 늦게 실행해 재제출되지 않는지 확인합니다.

설정 전환이 실패해도 장치가 이전 설정으로 돌아간 것은 아닙니다. 촬영을 멈춘 채 로그를 확인하고 장치 적용 중 실패했다면 바뀐 미디어 링크와 포맷을 다시 읽어 의도한 경로와 다를 때 원인을 바로잡습니다. 연결이 끊겼다면 이전 Camera로 재시도하지 않고 다시 연결된 카메라를 찾아 `acquire()`로 사용권을 얻습니다.

복구할 설정을 정해 다시 검증하고 필요한 출력을 확인합니다. `configure()`가 0을 반환하면 새 스트림과 버퍼, Request를 준비하고 `start()` 성공을 확인한 뒤 제출합니다. 제품 시험에서는 설정 적용 실패와 연결 끊김 뒤 이 순서를 확인합니다.

전환 실패 후 제품 복구 시험에서 `configure()` 또는 `start()` 중 하나라도 실패하면 Request 제출을 보류합니다. 필요한 각 출력이 실제로 생성되는지 확인하고, 각 출력의 실제 크기와 픽셀 포맷을 해당 출력에 적용된 설정과 비교합니다. Request가 완료되더라도 필요한 출력이 없거나 크기 또는 픽셀 포맷이 일치하지 않으면 복구되지 않은 것으로 판정합니다.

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

[재설정 실패 뒤 남은 스트림](#d12-configure-failures)

<a id="doc-5"></a>

For Vendors

# Android 카메라 열기와 결과 전달

검토용 문서

외장 카메라를 연결해 사진을 찍으려는데 연결 알림을 받았어도 카메라가 열리지 않을 수 있습니다. Android와 libcamera를 잇는 어댑터가 등록할 때 잠시 얻은 사용권을 돌려주고, 실제로 열 때 다시 얻기 때문입니다. 촬영이 끝난 뒤에도 사진 변환과 앞선 Request의 결과 전달을 기다려야 할 수 있습니다.

[앱에서 카메라까지의 연결 경로](#d1-fig-stack) · [등록 시점별 알림과 열기 결과](#d5-fig-vendor-present-not-open)

## 외장 분류와 연결 알림

어댑터는 현재 프로세스에서 등록에 성공한 적이 없는 카메라를 새 카메라로 분류합니다. 외장으로 보고된 카메라도 HAL 설정의 location이 front나 back이면 내장으로 분류하며, 위치 보고가 없거나 내장으로 보고되면 내장 후보로 봅니다. 내장 등록에는 유효한 설정 파일과 해당 카메라 항목이 필요합니다.

등록에 성공한 같은 libcamera ID가 다시 연결되면 이전 분류와 Android 번호를 재사용합니다. 프레임워크가 상태 변화를 받으려고 미리 등록한 함수인 콜백이 있으면 등록 성공 직후 PRESENT를 보냅니다. 콜백보다 먼저 등록된 외장 카메라는 목록에 남아 있을 때 setCallbacks에서 알리지만, 추가 처리와 겹치거나 콜백을 다시 등록하면 알림이 중복될 수 있습니다.

알림이 없으면 등록과 설정 로그를 확인합니다. 설정 파일 내용이 잘못되면 HAL configuration file is not valid가 기록되고 카메라 관리자 초기화가 실패하지만, 모듈 init은 0을 반환합니다.

### <a id="d5-fig-vendor-present-not-open"></a>등록 시점별 알림과 열기 결과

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

## 등록과 열기의 사용권

`CameraDevice::initialize()`는 카메라의 특성을 담은 정보와 영상 출력 구성을 준비하려고 사용권을 잠시 얻은 뒤 돌려줍니다. 획득이나 초기화가 실패하면 목록에 등록하지 않으므로 PRESENT도 없습니다. 내장 카메라에서 위치 속성이 없으면 설정에 Facing이, 회전 속성이 없으면 rotation이 필요합니다.

열기에서는 `CameraHalManager::open()`이 콜백과 카메라 목록을 확인하고 `CameraDevice::open()`이 사용권을 다시 얻어 close까지 유지합니다. 알림 뒤 장치가 빠지거나 사용권을 얻지 못하면 열기는 실패하며 자동 재시도나 알림 철회는 없습니다.

열기 결과가 `-ENODEV`면 콜백 등록과 ID, 분리 여부를 확인합니다. `-EUSERS`는 이미 열린 카메라나 다른 프로세스의 사용뿐 아니라 장치 자원 획득 실패도 포함하므로 원인을 단정하지 마십시오. 고객사는 오류와 로그를 기록하고 재시도 및 사용자 안내를 제품 정책으로 정해야 합니다.

### 등록과 열기의 acquire 결과별 경로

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

[앱의 획득과 반환](#d8-ownership-release-duty)

## <a id="d5-dev-removal-branches"></a>제거와 잠금 위험

`CameraHalManager::cameraRemoved()`는 목록에 없는 카메라면 반환하고, 내장 카메라는 콜백 유무와 관계없이 알림 없이 삭제합니다. 그림에서 콜백 있음과 콜백 없음으로 갈라지는 두 경로는 외장 카메라에만 해당합니다. 외장 카메라는 NOT_PRESENT를 알린 뒤 삭제하지만 콜백이 없는지 검사하지 않으므로 콜백 등록 전 제거에서 잘못된 메모리 접근이 발생할 수 있습니다. 열린 상태나 촬영 중인지도 확인하지 않아 프레임워크가 삭제된 `CameraDevice`를 가리킬 위험이 있습니다.

어댑터는 목록을 보호하는 mutex\_를 잡은 채 콜백을 호출합니다. 콜백이 끝나기 전에 같은 객체로 다시 들어가는 재진입이 일어나 그 자리에서 open이나 getCameraInfo를 동기 호출하면 안전하지 않습니다. 열기가 잠금을 잡고 관리자 스레드의 획득 작업을 기다리는 동안 그 스레드도 같은 잠금을 기다리면 서로 멈출 수 있습니다.

등록 중 임시 획득은 관리자 스레드에서 직접 실행되므로 이 상호 대기 순서에는 해당하지 않지만 재진입 위험은 남습니다. 고객사는 콜백 없는 제거와 열린 장치의 제거, 열기와 제거가 겹치는 경우를 시험하고 콜백 검사와 객체 수명을 함께 점검해야 합니다.

### 등록 여부·분류·콜백에 따른 제거 결과

```mermaid
flowchart TB
  v1["CameraHalManager · 목록에서 검색"]
  v2["CameraHalManager · 바로 반환"]
  v3["CameraHalManager · 알림 없이 삭제"]
  v4["CameraHalManager · NOT#95;PRESENT 후 삭제"]
  v5["CameraHalManager · null 역참조"]
  v1 -->|"미등록"| v2
  v1 -->|"내장"| v3
  v1 -->|"콜백 있음"| v4
  v1 -->|"콜백 없음"| v5
```

## <a id="d5-jpeg-post-processing"></a>촬영 완료와 JPEG 출력

촬영 한 건을 묶은 Request가 정상 완료되면 어댑터는 셔터를 알리고 결과 정보를 만든 뒤 필요한 후처리를 시작합니다. 출력별 버퍼와 상태를 기록하는 Camera3RequestDescriptor는 모든 출력 작업이 끝날 때까지 결과를 기다립니다. PostProcessorWorker가 JPEG 변환을 맡으므로 셔터를 받았어도 사진 데이터는 아직 준비되지 않았을 수 있습니다.

Direct 출력은 Android 버퍼에 바로 촬영하지만 Internal과 Mapped 출력은 원본을 읽어 목적지 버퍼에 씁니다. 후자의 목적지 버퍼를 써도 되는지 알려 주는 Fence는 작업 전에 최대 300 ms를 기준으로 기다리며 실패하면 남은 Fence를 release_fence로 돌려줍니다.

원본을 찾지 못하거나 Fence 대기, 목적지 준비, 인코딩에 실패하면 해당 버퍼를 오류로 표시하고 CAMERA3_MSG_ERROR_BUFFER를 알립니다. 다른 출력 버퍼는 각자의 상태를 유지하지만 요청 기술자 전체에도 오류가 표시되어 partial_result는 1로 설정되지 않습니다. libjpeg 경로에서는 공간 부족이 오류로 바뀌지 않을 수 있으므로 고객사는 버퍼 상태뿐 아니라 JPEG 크기와 실제 디코딩도 확인해야 합니다. ChromeOS의 JEA 인코더는 별도로 확인합니다.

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

[버퍼 완료와 요청 알림 순서](#d11-order)

## 결과 순서와 정지 중 수명

JPEG가 필요한 A 다음에 미리보기만 필요한 B를 접수하면 B가 먼저 끝나도 결과는 A의 후처리가 끝날 때까지 기다립니다. `CameraDevice::sendCaptureResults()`는 준비된 결과 정보와 출력 버퍼를 접수 순서대로 process_capture_result 콜백을 통해 Android 카메라 프레임워크에 돌려줍니다. B의 셔터는 B의 촬영 완료 때 알리므로 A의 결과보다 먼저 도착할 수 있습니다. Request 전체가 실패하면 셔터와 후처리 없이 요청 오류를 알리고 모든 출력 버퍼를 오류로 반환합니다. 다만 어댑터는 기술자를 큐에 넣은 뒤 `Camera::queueRequest`의 반환값을 확인하지 않습니다. 요청이 즉시 거부되면 해당 기술자와 그 뒤의 결과가 대기할 수 있습니다.

`flush()`는 카메라를 정지하지만 `CameraStream::flush`는 호출하지 않으므로 반환만으로 후처리 결과가 모두 전달됐다고 볼 수 없습니다. `CameraDevice::stop`은 기술자를 비운 뒤 스트림을 해제하며, 내부 버퍼 해제도 작업 스레드 종료 대기보다 앞섭니다. 실행 중인 후처리가 해제된 기술자나 버퍼에 접근할 가능성은 코드 검토에서 확인된 위험이며 실행으로 재현된 결함은 아닙니다.

고객사는 후처리 중 flush와 close, 재구성을 반복해 Request별 결과와 버퍼 반환, 남은 Fence를 확인해야 합니다. 종료 경로를 바꿀 때는 새 작업 접수를 막고 실행 중 작업과 결과 처리를 마친 뒤 기술자와 버퍼를 해제하는 순서를 점검합니다.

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

[중지와 설정 전환 뒤 재시작](#d4-stop)

<a id="doc-6"></a>

For Vendors

# 기존 V4L2 앱 연결

검토용 문서

미리보기가 잘 나오던 앱을 다른 카메라에 연결해도 같은 화면이 바로 나타나는 것은 아닙니다. 기존 앱의 장치 호출을 libcamera에 이어 주는 호환 계층이 있지만, 앱이 사용하는 촬영 방식과 호출 순서가 지원 범위에 들어야 합니다.

[앱에서 카메라까지의 연결 경로](#d1-fig-stack) · [원본 fd 하나의 캡처 흐름](#d6-fig-vendors-normal-capture-flow)

## <a id="d6-normal-capture-flow"></a>기존 앱의 지원 범위와 촬영 순서

호환 계층은 단일 평면 VIDEO_CAPTURE, MMAP 메모리와 스트림 하나를 지원합니다. USERPTR, DMABUF 입력, 다중 평면 캡처나 여러 스트림이 필요하면 그대로 연결할 수 없습니다. VIDIOC\_ 접두어를 뺀 지원 ioctl은 QUERYCAP, ENUMINPUT, G_INPUT, S_INPUT, G_PRIORITY, S_PRIORITY, ENUM_FMT, ENUM_FRAMESIZES, G_FMT, TRY_FMT, `S_FMT`, `REQBUFS`, QUERYBUF, PREPARE_BUF, `QBUF`, `DQBUF`, EXPBUF, `STREAMON`, `STREAMOFF`, G_PARM, S_PARM입니다. QUERYCTRL, G_CTRL, S_CTRL을 포함한 목록 밖의 ioctl은 ENOTTY로 실패합니다.

빌드에서 meson의 v4l2 옵션은 기본값 auto이며 명시적으로 켜려면 -Dv4l2=enabled를 지정합니다. 설치 후 libcamerify -d 뒤에 앱 실행 명령을 붙이면 로그가 켜집니다. 호환 계층의 장치 연결은 `V4L2CompatManager::openat`에서 확인합니다. 연 노드의 장치 번호가 카메라에 연결된 SystemDevices 목록과 일치하지 않으면 실제 장치가 그대로 열리고 로그에 No camera found for와 경로가 남습니다.

QUERYCAP의 드라이버가 libcamera인지 확인한 뒤 원본 파일 디스크립터 하나로 포맷 설정과 버퍼 준비를 진행합니다. `S_FMT`은 요청한 포맷과 크기를 조정할 수 있으므로 반환값을 확인하고, QUERYBUF와 MMAP 뒤 색인 0부터 `QBUF`한 다음 `STREAMON`을 호출합니다.

open 성공과 QUERYCAP 결과만으로 카메라 사용권까지 얻었다고 볼 수는 없습니다. 로그에 Failed to acquire camera가 나오면 설정을 이어가지 말고 프로세스를 종료한 뒤 다시 시작합니다.

### <a id="d6-fig-vendors-normal-capture-flow"></a>원본 fd 하나의 캡처 흐름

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

## 파일별 제어권과 공유 풀

파일 디스크립터는 열린 파일 객체를 가리키는 번호입니다. 같은 프로세스에서 A를 열고 dup으로 복제한 뒤 같은 카메라를 B로 따로 열면 번호는 셋이지만 파일 객체는 둘이며, 버퍼와 촬영 한 건을 나타내는 Request의 풀은 하나를 공유합니다.

V4L2CameraProxy는 파일 객체를 기준으로 버퍼 제어권을 관리하므로 A가 소유자이면 A의 복제본도 그 권한을 씁니다. B에서 `QBUF`하면 색인 검사를 통과한 뒤에도 `EBUSY`를 받을 수 있고, 더 높은 우선순위의 다른 파일이 있으면 소유자도 `S_FMT`이나 `STREAMON`에서 `EBUSY`를 받을 수 있습니다.

`S_FMT`은 포맷 검사 전에 제어권을 얻으므로 설정이 실패해도 권한이 남을 수 있습니다. 완료 통지에는 파일 객체에 저장된 원본 번호를 쓰므로 원본을 닫고 복제본만 남기는 사용은 피하고, dup2와 fcntl을 통한 복제도 가로채지 않으므로 사용하지 않습니다.

### 파일 객체와 참조 수의 변화

```mermaid
flowchart TB
  v1["A 열기 · 첫 파일 객체 생성 · 프록시의 refcount_가 1이 되고 이때 V4L2Camera의 open이 카메라를 획득합니다."]
  v2["A 복제 · 같은 객체 공유 · 복제 fd는 A의 파일 객체를 가리키며 refcount_는 1 그대로입니다."]
  v1 --> v2
  v3["B 열기 · 별도 객체 생성 · B는 새 파일 객체와 eventfd를 가지며 같은 프록시의 refcount_가 2가 됩니다."]
  v2 --> v3
```

[UVC 프레임의 메모리와 슬롯](#d10-dev-allocation)

## 반환된 버퍼 개수와 결과 인계

`REQBUFS`에 네 개를 요청했더라도 앱의 배열과 반복 횟수는 실제 반환된 count에 맞춥니다. 반환된 개수만큼 QUERYBUF와 MMAP을 수행하고, 영상 버퍼를 다른 처리부에 넘겼다면 그쪽 사용이 끝난 뒤에만 다시 `QBUF`하거나 해제합니다. 버퍼 설정의 진입점은 `V4L2CameraProxy::vidioc_reqbufs`입니다.

`V4L2Camera::qbuf`는 시작 전 `QBUF`에서 해당 색인의 Request에 버퍼를 붙여 제출 대기 목록에 두고, 시작 후에는 바로 제출합니다. 완료되면 `V4L2Camera::requestComplete`가 결과를 저장하고 앱에 알리지만, `DQBUF`는 실제 완료 색인을 고르는 대신 색인을 순서대로 반환합니다.

받은 순서대로 같은 색인을 다시 `QBUF`하고 반환 색인과 영상 내용이 맞는지 시험합니다. 논블로킹 파일에서 `DQBUF`가 `EAGAIN`을 반환하면 poll로 다시 기다리며, ERROR 플래그가 있는 영상은 정상 결과로 사용하지 않습니다.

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

## <a id="d6-release-and-errors"></a>부분 실패와 두 해제 경로

`STREAMON`에서 두 번째 Request 제출만 실패하면 카메라는 실행 중이고 첫 Request도 대기 목록에 남을 수 있습니다. `STREAMON`을 다시 호출해 0을 받아도 남은 Request가 복구된 것은 아니므로 `STREAMOFF`와 해제 호출의 반환값을 확인합니다.

정상적인 재구성은 `STREAMOFF`, 모든 munmap, count 0의 `REQBUFS` 순으로 정리한 뒤 `S_FMT`과 새 버퍼 준비를 진행합니다. 매핑이나 실행 상태가 남으면 count 0의 `REQBUFS`는 `EBUSY`를 반환하며, `STREAMON` 전에 `QBUF`만 한 경우에도 `STREAMOFF`만으로 대기 목록이 비지 않습니다.

close는 이 해제를 대신하지 않습니다. 복제본이나 매핑이 남으면 파일 객체가 유지되고, 마지막 파일을 실행 중에 닫아도 정지가 보장되지 않으므로 먼저 명시적으로 정리합니다.

버퍼 할당 `REQBUFS`가 실패하면 같은 카메라의 모든 파일 디스크립터에서 버퍼 ioctl과 MMAP을 중단하고 프로세스를 다시 시작합니다. 정지와 재할당 뒤에도 이전 완료 기록이 남을 수 있으며 새 count가 더 작으면 내부 배열의 범위를 벗어날 위험이 있습니다. 재시작 시험에서는 버퍼 수를 유지하고 정지 전후 영상에 서로 다른 표식을 둡니다. 시험용 호환 계층에서 Request 제출 때 회차를 저장하고 requestComplete의 완료 기록과 updateBuffers에서 반영되는 색인을 추적합니다. 첫 `DQBUF`가 반환한 색인의 기록이 현재 회차이고 영상에도 새 표식이 보여야 통과입니다. 이전 기록이나 이전 표식이 나오면 실패이며 기록의 출처를 확인할 수 없으면 판정을 보류합니다.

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

[장치 Request와 대기 Request의 취소](#d12-stop)

<a id="doc-7"></a>

For Vendors

# GStreamer 출력과 샘플 수명

검토용 문서

미리보기를 켰는데 상대쪽에서 영상 조건을 받아들였다는 응답만 오고 화면은 비어 있을 수 있습니다. 조건을 맞춘 뒤에도 카메라 시작과 Request 제출, 영상 전달이 이어져야 하기 때문입니다. 전달된 영상을 앱이 보관하면 화면을 끈 뒤에도 원본 메모리가 남을 수 있습니다.

[앱에서 카메라까지의 연결 경로](#d1-fig-stack) · [조정된 설정의 협상 순서](#d7-fig-developers-adjusted-result-acceptance)

## 출력 조건의 조정과 수락

영상 포맷과 크기 같은 조건을 담은 caps를 각 연결 지점인 패드 뒤에 지정합니다. 카메라는 camera-name으로, 용도는 각 패드의 stream-role로 고르고 추가 출력에는 src\_%u 요청 패드를 씁니다. 여러 패드의 framerate는 같은 값으로 지정합니다.

협상의 중심인 gst_libcamera_src_negotiate는 패드마다 상대가 지원하는 조건을 조회하고 후보를 스트림 설정으로 옮깁니다. 너비와 높이가 모두 고정된 후보를 범위 후보보다 우선하므로 원하는 크기가 분명하면 둘 다 지정합니다. 포맷 이름은 그대로 같지 않을 수 있으며 GStreamer의 RGB는 libcamera의 BGR888에 대응합니다.

검증 결과가 `Adjusted`이면 카메라에 조정된 설정을 적용한 뒤 상대의 수락을 확인합니다. 앞 패드에 새 조건을 전달한 뒤 다른 패드에서 거절될 수 있고, 거절해도 카메라가 이전 설정으로 돌아간다고 보장되지 않습니다. 수락 뒤에도 버퍼 준비와 촬영이 남으므로 모든 패드에 허용된 조건의 영상이 계속 도착하는지 확인합니다.

검증이 출력 설정을 삭제해 패드보다 적게 남기면 이후 접근의 동작이 정의되지 않아 정상적인 오류 통지도 보장되지 않습니다. 필요한 출력 수가 검증 뒤에도 유지되는 조합만 지원하고 실제 장치에서 확인합니다.

### <a id="d7-fig-developers-adjusted-result-acceptance"></a>조정된 설정의 협상 순서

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

[미리보기와 RAW의 허용 조건](#d4-vendor-basics)

## 재협상 실패와 Request

영상이 흐르는 중 조건 변경이 요청돼도 곧바로 카메라를 멈추지는 않습니다. 현재 조건으로 상대를 조회한 결과가 비었거나 첫 구조가 현재와 다를 때 카메라를 멈추고 대기 중인 Request를 정리한 뒤 다시 협상합니다.

최초 협상에 실패하면 오류를 알리고 작업을 멈춘 뒤 반환합니다. 실행 중 재협상에 실패하면 오류와 작업 중지를 요청해도 같은 반복에서 `Camera::start`와 촬영 한 건을 묶은 Request의 제출까지 진행합니다. 시작 반환값을 확인하지 않으므로 호출만 보고 재시작 성공으로 판단하면 안 됩니다.

`GstLibcameraSrcState::queueRequest`는 패드마다 버퍼를 미리 마련하는 풀에서 버퍼를 얻습니다. 하나라도 부족하면 이미 얻은 버퍼를 놓고 기다릴 수 있으며, 노출 시간 같은 대기 중인 촬영 제어 값은 남아 재시도에 쓰입니다. 모든 버퍼를 확보한 뒤에야 제어 값을 Request에 옮기고 대기 목록에서 소비합니다. Request 생성에 실패하면 자원 오류를 알리고 멈춥니다. `Camera::queueRequest`가 제출을 거절해도 반환값을 확인하지 않으므로 제어 값이 자동으로 재시도된다고 기대하면 안 됩니다. 영상이 없으면 제출 거부 로그와 완료 신호를 함께 살펴보고, 오류가 나면 검증된 조건으로 파이프라인을 다시 구성하며 필요한 제어 값을 다시 설정합니다.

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

[설정 조정과 적용 전 재검증](#d9-dev-configure-revalidation)

## 샘플 보관과 원본 버퍼 인계

앱이 받은 샘플은 영상 버퍼인 GstBuffer를 가리키고, 버퍼에는 영상 메모리인 GstMemory가 연결됩니다. 원본 경로에서는 이 메모리가 카메라 프레임의 각 구획을 감싸므로 샘플을 오래 보관하면 재사용할 프레임이 줄어 새 Request가 기다릴 수 있습니다.

Request를 만들 때 RequestWrap의 `attachBuffer()`는 프레임 버퍼를 Request에 넣고 나중에 찾을 GstBuffer 포인터를 cookie에 보관합니다. 완료 후 `processRequest()`는 `detachBuffer()`로 포인터를 꺼내고 cookie를 비웁니다. 취소되거나 버퍼 부족으로 제출되지 않은 Request는 RequestWrap이 남은 버퍼 참조를 해제합니다.

영상의 줄 간 바이트 간격이 맞지 않고 받는 쪽의 영상 메타 지원이 확인되지 않으며 포맷이 ENCODED가 아니면 별도 풀에 복사합니다. 복사 뒤에는 원본 버퍼의 참조를 놓으므로 복사본 보관이 원본을 붙잡지 않습니다. 오래 보관할 영상은 앱 소유의 별도 메모리에 복사한 뒤 원본 샘플을 해제하고, 사용하는 복사 API가 메모리까지 복제하는지 확인합니다.

### Request 사이의 GstBuffer 포인터 인계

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

## 종료 뒤 참조 반환과 읽기 한계

소스 요소를 NULL 상태로 내리면 카메라를 멈추고 풀과 소스가 가진 할당자 참조를 해제합니다. 보관 중인 샘플의 메모리가 할당자를 계속 참조할 수 있으므로 NULL 전환만으로 원본 메모리가 회수됐다고 판단하지 않습니다.

프레임의 메모리 구획이 모두 반환되어야 해당 프레임을 다시 쓸 수 있습니다. 버퍼 껍데기가 풀에 돌아오거나 마지막 구획이 반환되는 일은 재사용 준비를 뜻할 수 있지만 실제 메모리 해제와는 다릅니다. 다른 샘플이나 버퍼가 같은 메모리를 보관하는지도 확인합니다.

기존 시험은 샘플을 보관한 채 NULL로 전환한 뒤 해제할 때 충돌이 없는지만 확인하며 전환 뒤 픽셀을 읽거나 회수량을 측정하지 않습니다. 제품에서는 필요한 종료 후 읽기와 픽셀 보존을 별도로 시험합니다. 회수는 모든 보유자의 참조 해제를 확인한 뒤 장치에서 유효성을 확인한 사용량 지표로 여러 차례 비교합니다.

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

[부분 신호 뒤 Fence 회수](#d4-vendor-partial-signal)

<a id="doc-8"></a>

For Developers

# 카메라 발견과 핸들러 선택

검토용 문서

미리보기를 시작하려는데 프로그램은 정상적으로 시작됐어도 고를 카메라가 없을 수 있습니다. 시작 성공은 최초 장치 조사와 초기화가 끝났다는 뜻이지, 촬영할 카메라를 반드시 찾았거나 모든 장치가 준비됐다는 뜻은 아닙니다. 카메라 관리자는 장치를 찾아 목록을 마련하고, 장치별 처리를 맡은 객체와 함께 앱이 촬영할 대상을 준비합니다.

[카메라 발견부터 촬영 시작까지](#d1-fig-discovery) · [발견과 등록의 책임](#d8-map-participants)

## <a id="d8-normal-flow"></a>시작 성공과 빈 목록

`CameraManager::start()`는 카메라를 찾고 목록을 준비하는 관리자를 시작합니다. `Camera::start()`는 앱이 고르고 획득한 개별 카메라에서 촬영을 시작합니다. 두 단계가 나뉘어 있으므로 관리자가 시작되어도 카메라를 찾거나 획득하고 촬영을 시작했는지는 각각 확인해야 합니다.

첫 프레임을 받으려면 앱은 카메라를 획득한 뒤 출력 설정을 검증하고 적용합니다. 이어서 영상이 담길 버퍼를 준비하고 촬영 한 건을 나타내는 Request를 만들어 버퍼를 연결합니다. `Camera::start()`가 성공하면 Request를 제출하고 완료 신호로 결과를 받습니다. 준비 순서는 `CameraSession::start()`와 `CameraSession::startCapture()`에서 확인합니다.

`CameraManager::start()`는 장치 조사와 초기화를 맡은 전용 관리 스레드의 결과를 기다립니다. 장치를 조사해 모으는 탐색기를 만들지 못하거나 장치 조사에 실패하면 오류를 반환하지만, 카메라를 하나도 만들지 못한 매칭 자체는 시작 실패가 아닙니다.

장치 종류별 처리를 맡는 파이프라인 핸들러는 담당 장치를 찾으면 앱이 사용할 Camera를 만들어 관리자에 등록합니다. 목록이 비었다면 `CameraManager::start()`에서 시작해 핸들러의 `match()`와 등록을 살펴보십시오. 빈 목록만으로는 장치가 없었는지, 아직 준비 중인지, 매칭이 실패했는지 구분할 수 없습니다.

### <a id="d8-map-participants"></a>발견과 등록의 책임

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

## <a id="d8-match-loop"></a>팩토리 선택과 장치 점유

핸들러를 만드는 팩토리는 등록돼 있어도 실제 장치를 찾았다는 뜻은 아닙니다. 관리자는 `pipelines_match_list`가 있으면 그 이름과 순서로 팩토리를 고르고, 없으면 등록된 팩토리를 차례로 시도합니다. 지정한 이름을 찾지 못하면 건너뛰며 목록 밖의 팩토리는 시도하지 않습니다.

`pipelineFactoryMatch()`는 시도할 때마다 새 핸들러를 만들어 `match()`를 호출합니다. `true`면 다시 시도하고 `false`면 그 팩토리의 반복을 끝냅니다. 장치를 맡았다는 표시인 점유가 있으면 다음 검색은 그 장치를 건너뛰지만, UVC 후보의 초기화 실패로 `false`가 나오면 뒤의 후보도 이번 반복에서는 시도하지 않습니다.

`match()`에서 필요한 장치를 점유하고 카메라를 만들어 등록한 경우에만 `true`를 반환합니다. 더 맡을 장치가 없거나 카메라를 구성하지 못하면 `false`를 반환합니다.

### match() 반환값에 따른 재시도와 종료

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

[PipelineHandler 등록과 구현](#d3-vendor-registration)

## <a id="d8-startup-notification-order"></a>등록 시점과 중복 ID

핸들러의 `registerCamera()`는 관리 스레드에서 `addCamera()`를 호출합니다. 처음 매칭에서 등록된 카메라는 `start()`가 반환되기 전에 목록에 들어가고, `cameras()`는 잠금으로 보호된 현재 목록의 복사본을 돌려줍니다. 이 조회가 장치 검색을 다시 시작하지는 않습니다.

카메라를 구별하는 ID가 이미 있으면 `addCamera()`는 오류를 남기고 새 카메라를 넣지 않지만, 등록 거절을 핸들러에 반환하지 않습니다. 따라서 `match()`가 `true`여도 등록 성공을 뜻하지 않으며, 모든 등록이 거절되고 다른 강한 참조도 없다면 장치가 반환되어 같은 장치를 반복 시도할 수 있습니다.

늦게 준비된 장치는 나중에 다시 매칭될 수 있으므로 추가를 놓치지 않아야 하는 앱은 cameraAdded에도 연결해야 합니다. 이 알림에서 호출되는 함수는 오래 막히는 작업을 피해야 합니다.

### 호출 스레드와 관리 스레드의 통지 관계

```mermaid
flowchart TB
  v1["호출 스레드 · 관리 스레드 시작"]
  v2["관리 스레드 · 초기화 완료 통지"]
  v1 -->|"초기화 종료와 결과 게시"| v2
```

## <a id="d8-ownership-release-duty"></a>앱의 획득과 반환

목록에서 카메라를 찾은 뒤에도 앱은 `acquire()`로 사용권을 얻어야 합니다. CameraSession은 먼저 번호나 ID로 객체를 찾고, 찾은 경우에만 획득합니다. 따라서 선택 실패와 획득 실패는 서로 다르며 목록의 번호도 장치 추가나 제거 뒤에는 다른 카메라를 가리킬 수 있습니다.

매칭 중 `MediaDevice::acquire()`가 남기는 점유는 다른 핸들러의 검색에서 장치를 제외합니다. 반면 카메라 획득 때 핸들러는 첫 사용자에 대해 `MediaDevice::lock()`으로 장치를 잠그고, 준비가 실패하면 잠금을 되돌립니다. 한 카메라를 획득하면 같은 핸들러에 속한 다른 카메라도 다른 libcamera 인스턴스에서 획득하지 못할 수 있으며, 이 제한은 그 핸들러의 모든 카메라를 반환할 때까지 유지됩니다. 획득의 `-EBUSY`는 상태 거절이나 핸들러 준비 실패에도 쓰이므로 원인을 하나로 확정하지 못합니다.

획득한 카메라로 제출한 Request는 완료 신호로 앱에 돌아옵니다. 촬영을 마치고 카메라가 실행 중이면 `Camera::stop()`을 호출해 0이 반환됐는지 확인합니다. 중지에 실패하면 반환 단계로 넘어가지 않습니다. 중지에 성공하면 `release()`를 호출하고 그 반환값도 확인합니다. 모든 카메라를 반환한 다음 `CameraManager::stop()`을 호출합니다. 흐름을 더 살펴보려면 CameraSession의 선택과 `acquire()` 다음으로 Request 제출과 완료 처리를 확인하십시오.

### 상태 검사와 핸들러의 장치 획득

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

[촬영 용도에서 설정 후보까지](#d9-dev-basic-parts)

<a id="doc-9"></a>

For Developers

# 스트림 후보와 경로 배정

검토용 문서

미리보기와 사진의 원시 데이터를 함께 요청하면 장치에 따라 설정 후보를 받지 못할 수 있습니다. 후보를 받거나 항목을 직접 추가한 뒤에도 검증 과정에서 출력이 사라지거나 포맷이 바뀔 수 있습니다. 카메라는 촬영 전에 장치가 감당할 수 있는 조합을 검사하고 출력 경로를 배정합니다.

[설정과 Request 객체의 참조와 수명](#d1-fig-objects) · [역할 목록 시험에서 설정 보관까지의 분기](#d9-fig-dev-candidate-flow)

## <a id="d9-dev-basic-parts"></a>촬영 용도에서 설정 후보까지

카메라의 영상 출력 하나를 스트림이라고 합니다. 앱은 미리보기인 Viewfinder와 원시 데이터인 RAW처럼 원하는 용도를 StreamRole로 정해 `Camera::generateConfiguration()`에 넘깁니다. Camera는 상태와 스트림 수를 확인한 뒤 장치별 처리를 맡는 핸들러에 후보 생성을 맡깁니다.

후보는 포맷과 크기 등을 담은 `CameraConfiguration`이며 확정된 설정이 아닙니다. RkISP1과 imx8-isi는 후보를 만들면서 이미 검증하고 조정할 수 있으므로 원래 요청을 따로 보관해야 합니다. 후보가 없으면 `nullptr`을 반환합니다.

예제 프로그램 cam은 스트림 옵션이 없을 때 Viewfinder를 먼저 시험하고 실패하면 RAW를 따로 시험합니다. 옵션이 있으면 그 역할 목록만 시험하며, 후보의 항목 수가 역할 수와 같아도 포맷과 크기까지 같다는 뜻은 아닙니다.

### <a id="d9-fig-dev-candidate-flow"></a>역할 목록 시험에서 설정 보관까지의 분기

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

## <a id="d9-dev-configure-revalidation"></a>설정 조정과 적용 전 재검증

앱은 후보를 고치거나 `addConfiguration()`으로 항목을 추가한 뒤 `validate()`를 호출합니다. 추가 자체는 검사하지 않으며 검증 결과가 `Invalid`면 중단합니다. `Adjusted`면 바뀐 항목을 원래 요청과 비교하고, `Valid`여도 후보 생성 중 이미 조정됐을 수 있으니 같은 비교가 필요합니다.

받아들인 설정은 다시 검증해 `Valid`인지 확인한 뒤 사용권을 얻은 카메라에 `Camera::configure()`를 호출합니다. Camera는 상태를 확인하고 기존 스트림 연결을 지운 다음 다시 검증합니다. 이때 `Adjusted`나 `Invalid`면 `-EINVAL`을 반환하고 장치 설정을 시작하지 않습니다.

연결이 끊겼다면 `-ENODEV`가, 설정할 수 없는 상태라면 `-EACCES`가 반환됩니다. 재검증을 통과한 뒤에는 핸들러가 장치에 적용하며, 실패했다면 장치 상태가 일부 바뀌었을 수 있으므로 로그와 상태를 확인합니다. 성공해야 Camera가 활성 스트림을 갱신합니다.

### configure의 거절 분기와 활성 스트림 갱신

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

[재설정 실패 뒤 남은 스트림](#d12-configure-failures)

[미리보기와 RAW의 허용 조건](#d4-vendor-basics)

## <a id="d9-dev-rkisp1-paths"></a>RkISP1의 출력 경로 배정

RkISP1은 영상을 처리하는 장치의 Main Path와 Self Path에 설정을 배정합니다. 장치 연결 정보에 rkisp1_selfpath가 있으면 경로가 둘이고 없으면 하나입니다. Camera에 등록된 스트림이 둘이어도 두 출력을 동시에 받을 수 있다는 뜻은 아닙니다.

RkISP1은 미리보기와 RAW를 함께 역할로 요청하면 후보를 반환하지 않습니다. 직접 만들거나 수정한 설정에서는 `RkISP1CameraConfiguration::validate()`가 먼저 경로 수를 넘는 뒤쪽 항목을 자른 다음 원시 데이터와 처리 영상을 정리합니다. 경로가 둘일 때 처리 영상, RAW, 처리 영상 순서라면 마지막 항목을 먼저 자르고 RAW도 지워 처리 영상 하나만 남깁니다. 첫 항목이 RAW라면 그 하나만 남습니다.

남은 항목은 Main Path와 Self Path를 차례로 시험합니다. 먼저 조정 없는 시도를 하고, 안 되면 같은 순서로 조정을 허용합니다. Dewarper를 쓰지 않을 때 조정 없는 시도는 경로 검사에서 값이 바뀌면 실패합니다. Dewarper를 쓰면 경로 값의 변경만으로는 실패하지 않고 Dewarper 출력의 검사에서 값이 바뀌면 실패합니다. 두 항목 중 첫째가 양쪽에 맞으면 둘째부터 평가하며, 남은 경로가 모두 거절하면 `Invalid`입니다. 앞서 정한 배정을 되돌려 다른 조합을 찾지는 않으므로 평가 순서가 결과에 영향을 줍니다.

### 경로 수용, 조정, 거절의 분기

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

[영상 노드 시험과 센서 적용](#d13-developer-try-versus-set-format)

## <a id="d9-limits"></a>장치별 차이와 프레임 확인

imx8-isi는 첫 항목이 원시 데이터면 다른 항목도 같은 원시 포맷과 크기로 맞추고, 처리 영상이면 원시 항목을 YUYV로 바꿉니다. 항목이 둘 이상이면 입력 폭 상한은 2048이며 알맞은 센서 크기가 없으면 `Invalid`입니다. Raspberry Pi의 VC4와 PiSP는 원시 항목 하나와 처리 영상 하나를 개수 검사에서 함께 허용하지만 이후 포맷 검사까지 통과해야 합니다.

설정에 성공한 뒤 앱은 촬영할 버퍼와 제어 값을 담은 Request를 큐에 넣습니다. imx8-isi의 `bufferReady()`는 각 버퍼의 완료를 받아 마지막 버퍼까지 끝나면 Request 완료를 알립니다. 두 출력의 프레임을 확인할 때 한 버퍼의 도착만으로 촬영 전체가 끝났다고 판단하지 마십시오.

`RkISP1CameraConfiguration::validate()`에서 절단과 경로 배정 순서를 먼저 읽고, 실제 적용은 `PipelineHandlerRkISP1::configure()`에서 확인하십시오. imx8-isi의 조합을 변경한다면 `ISICameraConfiguration::validate()`와 `PipelineHandlerISI::configure()`를 함께 살펴보고 장치의 경로 지원도 확인합니다. 대상 보드에서는 요청과 최종 항목 수, 포맷 및 크기를 비교하고 `configure()` 반환값과 각 버퍼의 프레임 상태를 확인합니다.

[둘째 미디어 링크 실패 뒤의 상태](#d14-dev-link-activation-callers)

<a id="doc-10"></a>

For Developers

# 버퍼 할당과 장치 등록

검토용 문서

웹캠의 미리보기에서 한 장면이 곧바로 화면에 나타날 것 같지만, 장치가 만든 메모리를 받았다고 해서 곧 촬영할 준비가 끝난 것은 아닙니다. 같은 메모리를 장치에 다시 맡기고 결과를 돌려받는 과정에서 각 담당자가 다른 일을 합니다.

[UVC의 한 프레임 Request와 완료](#d1-fig-frame) · [버퍼 내보내기 후 장치 버퍼 관리 해제](#d10-fig-dev-allocation)

## <a id="d10-dev-allocation"></a>UVC 프레임의 메모리와 슬롯

웹캠에서 쓰는 USB 영상 장치 표준인 UVC에서는 `FrameBuffer`가 영상 한 장의 메모리 배치와 결과를 담습니다. 스트림은 영상 출력 하나이고 Request는 그 출력에 쓸 버퍼와 제어 값을 담는 작업 단위입니다. `FrameBufferAllocator::allocate()`는 선택적으로 버퍼를 준비하며, 설정을 마친 카메라가 정지한 상태에서 호출해야 하지만 이 상태를 직접 검사하지는 않습니다.

영상 장치는 자신이 할당한 메모리를 다른 장치와 공유할 수 있는 Linux 버퍼인 DMA-BUF로 내보냅니다. `exportBuffers()`는 장치 버퍼 슬롯을 비운 뒤에도 내보낸 `FrameBuffer`를 남기므로, 촬영에 쓸 슬롯은 다시 준비해야 합니다.

같은 스트림에 할당기 목록이 이미 있으면 `allocate()`는 `-EBUSY`를 반환하고 목록을 유지합니다. 설정을 바꾸고 같은 할당기를 다시 쓰려면 이전 목록을 `free()`로 지워야 하며, `free()`는 버퍼가 사용 중인지 검사하지 않습니다.

### <a id="d10-fig-dev-allocation"></a>버퍼 내보내기 후 장치 버퍼 관리 해제

```mermaid
flowchart TB
  v1["영상 장치 · MMAP 버퍼 요청"]
  v2["영상 장치 · FrameBuffer 생성"]
  v3["영상 장치 · 장치 버퍼 관리 비우기"]
  v1 -->|"확보 성공"| v2
  v2 -->|"생성 성공"| v3
```

## <a id="d10-dev-offset-contiguity"></a>플레인 위치와 메모리 연속성

영상 데이터를 나누어 담는 각 영역을 플레인이라고 합니다. 각 플레인의 fd는 DMA-BUF를 가리키는 번호이고 오프셋과 length는 그 메모리 안에서 시작 위치와 길이를 바이트로 나타냅니다.

`FrameBuffer` 생성자는 첫 플레인의 오프셋이 0이고 이후 위치가 앞선 길이의 합과 같은지 살핍니다. 모든 fd가 같거나 같은 파일 객체를 식별하는 inode를 가리켜야 연속으로 판정하므로, 플레인이 하나여도 첫 오프셋이 0이 아니면 비연속입니다.

생성자는 확인하는 오프셋이 초기화되지 않은 값인지 단언하지만 첫 불일치에서 순회를 멈추며, 겹침이나 범위 초과는 검사하지 않습니다. 연속이라는 판정만으로 장치 큐 등록의 성공을 보장하지도 않습니다.

### 오프셋과 메모리 동일성에 따른 연속성 판정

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

[외부 버퍼의 플레인 배치](#d4-vendor-plane-layout)

## 가져오기와 큐 등록

촬영을 시작할 때 `PipelineHandlerUVC::start`는 `importBuffers()`로 기존 DMA-BUF를 받을 장치 슬롯을 준비합니다. 이 함수는 메모리를 새로 할당하지 않으며, 성공하면 메모리 방식이 DMABUF가 되고 슬롯별 연결을 기록할 빈 캐시가 생깁니다. 이어 시작 제어 값이 있으면 적용하고 `streamOn()`으로 스트리밍을 켭니다. 가져오기 성공 뒤 제어 값 적용이나 스트리밍 시작이 실패하면 버퍼 관리를 해제합니다.

기존 캐시가 있으면 `-EINVAL`을 반환하고, 확보한 슬롯이 부족하면 0개를 다시 요청한 뒤 `-ENOMEM`을 반환합니다. 개수 요청이 실패하거나 부족한 경우에는 캐시가 없어도 `memoryType_`은 DMABUF로 남으며, UVC의 start는 가져오기 실패 뒤 바로 반환합니다.

이어 `queueRequestDevice()`가 Request의 버퍼를 찾아 `queueBuffer()`로 장치에 등록합니다. 가져오기와 등록이 나뉘어 있어 실패한 단계에 따라 점검할 캐시와 큐 기록을 좁힐 수 있습니다. 인덱스를 얻은 뒤 플레인 검사나 `QBUF`가 실패하면 사용 표시를 돌려주지만 연결과 사용 순서는 복구하지 않으며, DMABUF 등록은 오프셋을 전달하지 않습니다.

`Camera::queueRequest()`가 0을 반환해도 이후 장치 등록은 실패할 수 있습니다. 이때 끝나지 않은 버퍼와 Request가 취소되므로 `RequestCancelled`와 `requestCompleted`를 확인해야 하며, 앞선 Request가 대기 중이면 완료 알림은 늦어질 수 있습니다.

### 캐시 인덱스의 반환과 장치 큐 등록

```mermaid
flowchart TB
  v1["캐시 인덱스 · 점유"]
  v2["캐시 인덱스 · 빈 상태로 복귀"]
  v3["캐시 인덱스 · 장치 큐에 등록됨"]
  v1 -->|"실패"| v2
  v1 -->|"성공"| v3
```

[버퍼 등록과 조건부 소유권 이동](#d15-dev-add-buffer)

## <a id="d10-dev-completion"></a>완료와 메타데이터의 유효 범위

장치 처리가 끝나면 `dequeueBuffer()`가 버퍼를 꺼내 캐시 인덱스와 큐 기록을 정리하고, 결과 상태와 촬영 순번, 시각, 플레인별 사용 바이트를 기록합니다. UVC의 `imageBufferReady()`는 완료 신호를 받아 Request를 완료합니다. 앱은 `requestCompleted` 알림으로 Request의 완료를 확인합니다. `Camera::createRequest()`가 만든 Request의 소유권은 호출자에게 있으므로, 앱은 완료 처리에서 이를 삭제하거나 `Request::reuse()`로 상태를 초기화해 다시 사용할 수 있습니다.

Request가 완료됐더라도 버퍼 status를 따로 확인해야 합니다. FrameSuccess에서는 모든 필드가 유효하지만 FrameError에서는 status와 sequence, timestamp만, `FrameCancelled`에서는 status만 유효하며 FrameStartup은 모든 필드가 유효해도 영상 사용을 권장하지 않습니다.

`imageBufferReady()`는 상태를 확인하지 않고 timestamp를 `SensorTimestamp`에 넣기 때문에 정지로 취소된 버퍼에서는 유효하지 않은 값을 읽습니다. `DQBUF`가 실패하거나 기록에 없는 인덱스가 돌아오면 `dequeueBuffer()`는 `nullptr`을 반환하고 완료 신호를 보내지 않습니다.

### 완료 버퍼 정리부터 Request 완료까지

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

[UVC 요청의 접수와 제출](#d11-request)

## 정지 실패와 남은 큐

정지가 성공하면 `streamOff()`는 남은 버퍼를 취소하고 캐시 점유와 큐 기록을 정리합니다. 반대로 정지 요청이 실패하면 오류를 반환하고 기존 상태와 큐 기록, 캐시 점유와 완료 알림을 그대로 두며 취소 신호도 보내지 않습니다.

UVC의 `stopDevice()`는 이 결과를 확인하지 않고 `releaseBuffers()`를 호출합니다. 정지 실패 때 큐에 버퍼가 남아 있었다면 캐시는 사라져도 큐 기록과 이전 상태는 남을 수 있어 정상 정지로 판단할 수 없습니다.

그 상태에서 늦은 완료를 꺼내거나 다음 `streamOff()`가 남은 큐를 정리하면, 캐시 존재를 확인하지 않은 cache\_-\>put 호출에 이를 위험이 있습니다. 처음에는 `PipelineHandlerUVC::start`의 `importBuffers()` 호출을 열고, 다음으로 `stopDevice()`와 `dequeueBuffer()`에서 캐시와 큐 기록이 갈리는 지점을 확인합니다.

### 정지 결과와 UVC 해제에 따른 상태 전이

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

<a id="doc-11"></a>

For Developers

# Request 제출과 완료

검토용 문서

미리보기에서 다음 영상이 먼저 준비되어도 앱이 보낸 촬영 작업의 완료 알림은 앞선 작업을 기다릴 수 있습니다. 카메라 파이프라인은 장치에 영상을 맡기는 일과 촬영 작업의 완료 순서를 관리하는 일을 나눕니다.

[UVC의 한 프레임 Request와 완료](#d1-fig-frame) · [접수된 Request가 제출에 이르는 길](#d11-fig-developers-queue)

## <a id="d11-request"></a>UVC 요청의 접수와 제출

사진 한 장을 위한 Request는 스트림별 버퍼와 촬영 설정을 묶고 결과 정보를 담는 작업 단위입니다. Camera의 `queueRequest`가 0을 반환하면 접수된 것이지만 아직 장치 등록이나 촬영 성공을 뜻하지는 않습니다. 앱은 완료 통지를 처리할 때까지 Request와 관련 버퍼가 유효하도록 수명을 관리해야 합니다.

다음으로 `PipelineHandler`의 `queueRequest`가 Request를 큐에 넣습니다. 버퍼의 이전 사용이 끝났음을 알리는 Fence가 아직 신호를 보내지 않았거나 장치 Request 한도에 이르면, 준비된 뒤 Request도 선두 Request를 기다립니다.

doQueueRequests는 준비된 선두 Request부터 queueRequestDevice로 넘깁니다. UVC에서는 스트림 버퍼와 제어를 처리한 뒤 `V4L2VideoDevice`의 queueBuffer로 등록하며, 등록이 실패하면 공통 코드가 Request를 취소해 완료 처리합니다.

### <a id="d11-fig-developers-queue"></a>접수된 Request가 제출에 이르는 길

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

[Fence 감시와 Request 타이머](#d15-dev-prepare-timeout)

## <a id="d11-order"></a>버퍼 완료와 요청 알림 순서

UVC에서 정상적으로 버퍼가 돌아오면 `UVCCameraData::imageBufferReady`가 시각을 기록하고 completeBuffer와 `completeRequest`를 차례로 호출합니다. completeBuffer는 버퍼 완료를 알리지만 마지막 버퍼가 끝나더라도 요청을 자동으로 완료하지는 않습니다. RequestComplete는 처리가 끝났다는 뜻이지 영상이 유효하다는 보장은 아니므로 Request 상태와 각 버퍼의 `FrameMetadata` 상태를 따로 확인해야 합니다.

취소 경로의 cancelRequest는 남은 버퍼를 각각 취소하고 완료를 알린 뒤 Request를 완료 처리합니다. 접수 후 장치 등록이 실패한 경우에도 이 경로를 타지만, 처음 접수에서 거절된 요청은 다릅니다.

Fence 없이 A와 B를 차례로 제출했을 때 B가 먼저 끝나도 Request 완료 신호는 A 다음에 B로 발신됩니다. 이 보장은 발신 순서에 관한 것이므로 서로 다른 스레드에서 실행되는 콜백이나 화면 로그의 순서까지 뜻하지는 않습니다.

### B가 먼저 끝난 경우의 신호 발신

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

[촬영 성공과 동시 처리량](#d4-outcome)

## <a id="d11-app-handoff"></a>cam의 완료 수신과 재제출

cam에서 완료 수신 지점을 찾으려면 `CameraSession::start`를 엽니다. 이 함수는 `Camera::requestCompleted` 신호를 `CameraSession::requestComplete`에 연결합니다. 공통 파이프라인이 제출 순서에 맞춰 `Camera::requestComplete`를 호출하면 이 함수가 신호를 발신하고, cam의 `CameraSession::requestComplete`가 완료된 Request를 받습니다.

`CameraSession::requestComplete`는 취소된 요청이면 바로 반환합니다. 그 외에는 `CameraManager` 스레드가 후속 처리에 막히지 않도록 `EventLoop::callLater`로 `CameraSession::processRequest`를 이벤트 루프에 맡겨 나중에 실행합니다. 이벤트 루프는 전달받은 작업을 실행하는 곳입니다.

`CameraSession::processRequest`는 버퍼 정보를 살피고 싱크가 있으면 요청을 넘깁니다. 싱크는 프레임을 파일이나 화면 같은 목적지에 전달하는 구성 요소입니다. 싱크가 `true`를 반환하거나 싱크가 없으면 요청을 즉시 재사용할 수 있습니다. `false`를 반환하면 싱크가 요청을 돌려줄 때까지 기다립니다.

정상 미리보기에서 화면 장치가 이전 버퍼를 아직 표시하는 동안 카메라에 그 버퍼를 다시 제출하면 표시 중인 영상이 덮어써질 수 있습니다. 화면 싱크는 사용 중인 Request를 보유했다가 버퍼를 놓으면 requestProcessed 신호로 돌려줍니다. `CameraSession::start`는 이 신호를 `CameraSession::sinkRelease`에 연결하며, 세션은 반환된 Request와 버퍼를 다시 사용할 수 있습니다.

처리한 프레임이 촬영 한도에 도달하면 processRequest는 captureDone을 발신하고 재제출하지 않습니다. 한도가 남았고 싱크가 즉시 재사용을 허용하면 `Request::ReuseBuffers`로 버퍼를 유지한 채 Request를 초기화하고 `CameraSession::queueRequest`로 보냅니다. 싱크가 나중에 돌려준 요청은 sinkRelease가 같은 방식으로 재사용합니다. `queueRequest`는 제출 횟수가 설정된 한도에 도달했으면 카메라에 다시 보내지 않습니다. 한도가 0이면 이 횟수 제한을 적용하지 않습니다.

### cam Request 완료 흐름

```mermaid
flowchart TB
  v1["완료신호 · requestCompleted · Camera가 완료된 Request를 세션에 알린다"]
  v2["완료접수 · requestComplete · CameraSession이 완료된 Request를 받는다"]
  v1 --> v2
  v3["처리위임 · callLater · 관리 스레드를 막지 않도록 이벤트 루프에 처리를 맡긴다"]
  v2 --> v3
  v4["요청처리 · processRequest · CameraSession이 요청 정보를 처리하고 싱크에 넘긴다"]
  v3 --> v4
  v5["즉시반환 · processRequest · 싱크가 요청을 즉시 돌려주면 세션이 재사용을 이어간다"]
  v4 --> v5
  v6["재등록 · queueRequest · 세션은 버퍼를 재사용하고 촬영 한도가 남으면 요청을 등록한다"]
  v5 --> v6
```

[늦은 완료 통지와 버퍼 재사용](#d12-reuse-fence)

## <a id="d11-why-request-remains"></a>RkISP1 영상 뒤의 완료 조건

RkISP1의 일반 비RAW 경로에서는 영상 버퍼가 돌아와도 촬영 작업이 남을 수 있습니다. 처음 열 함수인 tryCompleteRequest는 요청에 남은 버퍼가 없는지와 영상 처리용 매개변수 버퍼의 반환 및 결과 정보 처리가 끝났는지를 함께 확인합니다.

예를 들어 통계 버퍼가 도착해 영상 알고리즘 모듈 IPA에 처리를 요청하고 메타데이터가 먼저 돌아와도 매개변수 버퍼가 남으면 기다립니다. 조건이 모두 채워지면 내부 프레임 정보를 지우고 `completeRequest`를 호출합니다.

RAW는 매개변수 버퍼를 기다리지 않고 정상 영상에서는 metadataReady를 기다립니다. 비RAW에서 통계 버퍼가 취소되면 IPA를 거치지 않고 메타데이터 처리 조건이 채워질 수 있으므로, RequestComplete만으로 메타데이터의 유효성을 판단하면 안 됩니다.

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

[장치 제어와 화질 계산의 경계](#d16-call-boundary)

## 파일 저장과 버퍼 반환

cam에서 촬영 완료를 봤는데 파일이 없다면 완료 알림과 저장 결과를 따로 살펴봐야 합니다. 파일 싱크인 FileSink는 열기나 쓰기에 실패하면 표준 오류에 메시지를 남기지만 처리 결과로는 여전히 `true`를 반환하므로 종료 코드가 0이어도 파일이 없을 수 있습니다.

먼저 `--file` 지정과 실행 위치, 파일 열기나 쓰기 오류를 확인합니다. 부분 쓰기 뒤에는 불완전한 파일이 남을 수 있습니다. 화면에 프레임을 표시하는 KMSSink는 파일 저장과 다른 출력 경로이며, 화면 장치가 버퍼를 사용하는 동안 Request를 보유했다가 나중에 반환합니다.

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

[촬영 완료와 JPEG 출력](#d5-jpeg-post-processing)

<a id="doc-12"></a>

For Developers

# 중지·재설정과 Request 재사용

검토용 문서

미리보기를 멈췄는데도 마지막 화면에 쓰인 버퍼가 곧바로 다시 사용 가능한 것은 아닙니다. 촬영 한 건을 나타내는 Request가 끝나더라도 장치의 사용이나 버퍼의 이전 작업이 끝났는지 따로 확인해야 합니다.

[UVC의 한 프레임 Request와 완료](#d1-fig-frame) · [공통 중지 함수의 정리 순서](#d12-fig-developers-stop)

## <a id="d12-stop"></a>장치 Request와 대기 Request의 취소

한 프레임의 Request는 이미 장치에 넘어갔을 수도 있고 차례를 기다릴 수도 있습니다. 장치별 설정과 촬영을 맡는 파이프라인 핸들러의 `PipelineHandler::stop()`부터 열어 두 경우의 책임이 갈리는 지점을 살펴봅니다.

공통 코드는 `waitingRequests_`를 지역 큐로 옮긴 뒤 `stopDevice()`를 호출합니다. 큐를 먼저 분리하면 `stopDevice()`에서 완료를 처리하는 동안 대기 Request가 다시 장치에 제출되는 일을 막을 수 있습니다. 장치별 구현이 이미 넘긴 Request를 완료하면 공통 코드가 대기 Request에 cancel과 doQueueRequest를 순서대로 호출합니다.

취소된 대기 Request는 순번을 받아 `queuedRequests_`에 들어가지만 장치에 다시 제출되지 않고 `completeRequest`에서 완료됩니다. 앞선 장치 Request부터 정리되는 순서는 `stopDevice`가 장치 쪽 Request를 모두 완료해야 유지됩니다.

### <a id="d12-fig-developers-stop"></a>공통 중지 함수의 정리 순서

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

[중지와 설정 전환 뒤 재시작](#d4-stop)

## <a id="d12-reuse-fence"></a>늦은 완료 통지와 버퍼 재사용

`completeRequest`는 `queuedRequests_`의 맨 앞 Request가 끝나야 이를 꺼내 완료를 알립니다. 중지 중 같은 실행 흐름의 콜백에서 바로 `queueRequest`를 호출하면 카메라가 실행 중이 아니므로 `-EACCES`를 받습니다.

다른 스레드나 앱 작업 큐의 콜백은 `stop()`이 돌아온 뒤 실행될 수 있습니다. 재시작 뒤에는 작업을 예약한 촬영 회차와 실행한 회차를 비교하고 다르면 이전 작업과 재제출을 버립니다. 시작에 성공해야 카메라는 다시 실행 상태가 되며 시작과 중지는 호출자가 겹치지 않게 조정합니다.

완료 뒤 `Request::reuse()`는 상태를 `Pending`으로 돌리고 설정과 결과를 비우므로 결과를 먼저 옮기고 설정을 다시 넣습니다. `ReuseBuffers`는 버퍼 연결을 유지하지만 기본 방식은 `addBuffer`로 다시 연결해야 하며 처리 중인 Request를 reuse가 거절한다고 기대하면 안 됩니다.

버퍼의 이전 사용이 끝났는지 알려 주는 신호인 Fence는 어느 방식에서도 남을 수 있습니다. 각 버퍼에서 `releaseFence()`로 남은 Fence를 넘겨받고 이전 사용이 끝났는지 확인합니다. 새 Fence가 필요하면 기본 방식으로 `addBuffer`에 버퍼와 Fence를 함께 등록합니다.

### ReuseBuffers 경로의 Fence 분기

```mermaid
flowchart TB
  v1["통지 후 · Request 상태 초기화 · reuse 함수가 같은 버퍼를 Request에 다시 연결합니다."]
  v2["미회수 · 이전 Fence의 재대기 · 재제출하면 prepare가 남은 Fence를 기다리며 신호가 없으면 시간 초과가 납니다."]
  v1 --> v2
  v3["회수 · 이전 Fence의 분리 · releaseFence로 분리하고 버퍼 사용 가능 조건을 확인한 뒤 제출합니다."]
  v1 --> v3
```

[남은 Fence 회수와 버퍼 재사용](#d15-dev-release-reuse)

## <a id="d12-configure-failures"></a>재설정 실패 뒤 남은 스트림

촬영을 멈춘 뒤 새 설정 B의 적용이 핸들러에서 실패해도 이전 설정 A의 출력 경로인 스트림이 활성 목록에 남을 수 있습니다. `Camera::configure()`는 핸들러가 성공한 뒤에야 목록을 교체하므로 실패한 입력 설정을 A의 정상 설정으로 취급하지 않습니다.

시험용 핸들러에서 이후 `start()`가 성공하고 이전 Request가 나머지 검사도 통과하면 `queueRequest()`가 0을 반환할 수 있습니다. 스트림 포인터가 같다는 검사만으로 크기와 포맷이 맞거나 장치에 A의 설정이 남았다는 사실을 보장할 수는 없습니다.

USB 영상 장치 규격인 UVC에서는 `setFormat()`이 성공해도 반환 포맷이 요청과 다르면 오류를 내며 이전 포맷으로 되돌리는 처리가 없습니다. 이전 객체를 실제 장치에 다시 제출하지 말고 사용할 설정의 `configure()`가 성공한 뒤 그 스트림으로 버퍼와 Request를 새로 준비합니다. `start()`까지 성공하면 제출할 수 있습니다.

[재시작 후 실제 출력 확인하기](#d4-stop)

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

[설정 조정과 적용 전 재검증](#d9-dev-configure-revalidation)

## <a id="d12-resubmit-failure"></a>즉시 거절과 접수 후 취소

`Camera::queueRequest`는 카메라 상태와 Request의 소속 및 `Pending` 상태, 제어 목록, 버퍼와 스트림을 검사합니다. 제어 목록에는 노출 시간처럼 촬영에 적용할 제어 값을 담습니다. 목록의 infoMap이 이 카메라의 제어 정보 맵을 가리키지 않으면 `-EINVAL`로 거절하므로 Request의 제어 목록을 통째로 교체하지 말고 기존 목록에 필요한 값을 설정합니다. 여기서 음수로 거절되면 그 호출의 완료 통지를 기다리지 말고 반환값을 처리합니다.

[Request 재개를 허용하는 시점](#d4-stop)

0은 파이프라인으로 비동기 전달했다는 뜻입니다. 이후 queueRequestDevice가 실패하면 cancelRequest가 취소와 `completeRequest`를 진행하며 앞선 Request가 끝나지 않았다면 완료 통지도 기다립니다.

UVC에서는 `streamOff`가 실패해 취소 통지가 오지 않을 수 있는데도 releaseBuffers가 호출됩니다. 완료되지 않은 Request와 버퍼는 장치가 멈추고 버퍼 사용이 끝났는지 확인할 때까지 재사용하지 않습니다. 다음으로 `stopDevice`와 `imageBufferReady`를 살펴보고 앱에서는 중지와 재제출을 조정합니다.

### 재제출 실패의 두 관측 경로

```mermaid
flowchart TB
  v1["호출 · 접수 검사 · queueRequest가 상태와 Request 내용을 검사합니다."]
  v2["즉시 · 호출 오류 반환 · 검사에 실패하면 음수 값을 반환하며 완료 통지 경로에 들어가지 않습니다."]
  v1 --> v2
  v3["접수 후 · 장치 등록 취소 · 0 반환 뒤 장치 등록에 실패하면 취소 상태의 Request 완료로 이어집니다."]
  v1 --> v3
```

<a id="doc-13"></a>

For Developers

# 센서 모드의 선택과 적용

검토용 문서

미리보기에서 1920×1080 영상을 요청해도 센서가 내보내는 영상은 더 클 수 있습니다. 센서 모드 선택은 사진 한 장의 재료가 되는 영상의 크기와 포맷을 정하며, 앱이 받는 최종 크기와는 별도로 살펴봐야 합니다.

[설정과 Request 객체의 참조와 수명](#d1-fig-objects) · [픽셀 배열부터 프레임 출력까지의 영역 변화](#d13-fig-developer-sensor-mode-model)

## <a id="d13-developer-sensor-format-overview"></a>출력 크기와 센서 모드의 차이

앱이 받는 스트림은 카메라 출력 하나를 뜻하고, 센서 모드는 센서가 내보내는 프레임 곧 영상 한 장의 크기와 포맷 같은 조건입니다. 센서 뒤의 영상 처리 장치인 ISP가 원시 데이터를 사용할 수 있는 영상으로 바꾸므로, 스트림 크기만 보고 센서 모드를 단정할 수 없습니다.

센서 영역을 설명하는 공통 참조 모델에서는 전체 픽셀 격자에서 읽을 부분을 고르고, 이웃 픽셀을 합치거나 일부를 건너뛰어 줄인 뒤 다시 잘라낼 수 있습니다. 예를 들어 3840×2160 영역을 2×2로 합치면 1920×1080이 되지만, 이는 설명을 위한 가정이며 실제 센서의 측정값은 아닙니다.

이 모델의 모든 단계가 현재 적용 함수에서 설정되는 것은 아닙니다. SensorConfiguration에 아날로그 크롭과 비닝, 스키핑 필드가 있어도 `applyConfiguration()`은 이 값들을 센서에 설정하지 않습니다.

### <a id="d13-fig-developer-sensor-mode-model"></a>픽셀 배열부터 프레임 출력까지의 영역 변화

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

[RAW 센서 드라이버 요구사항](#d3-vendor-driver-requirements)

## <a id="d13-developer-sensor-mode-model"></a>센서 설정의 결정과 적용

앱은 픽셀 값의 비트 수인 비트 깊이와 출력 크기를 SensorConfiguration으로 지정할 수 있습니다. RkISP1과 Raspberry Pi는 이 설정이 있으면 `applyConfiguration()`으로 적용하고, 없으면 장치별 처리를 맡는 파이프라인 핸들러가 고른 포맷을 `setFormat()`에 넘깁니다. imx8-isi는 이 필드를 읽지 않고 스트림을 기준으로 계산한 센서 포맷을 `setFormat()`에 넘깁니다.

먼저 `CameraSensorRaw::applyConfiguration`을 열고 같은 순서로 동작하는 `CameraSensorLegacy::applyConfiguration`을 이어서 보세요. 두 함수는 `isValid()`로 일부 필드를 검사한 뒤 같은 비트 깊이의 베이어 포맷과 정확히 일치하는 출력 크기를 찾습니다. 베이어는 센서의 빨강, 초록, 파랑 픽셀 배열이며, 유효한 설정이나 후보가 없으면 `-EINVAL`을 반환합니다. 아래 그림의 반전 설정은 지원되는 경우에만 수행하며, 지원하지 않으면 반전 설정 없이 포맷을 설정합니다.

핸들러의 선택과 `CameraSensor`의 적용을 나누어 보면 후보를 고른 문제와 장치 설정 문제를 따로 좁힐 수 있습니다. 다만 적용 함수는 `setFormat()`이 돌려준 크기와 포맷을 선택한 값과 비교하지 않으므로, 성공 뒤 `sensorFormat`을 확인하고 영상 반전으로 베이어 순서가 달라질 가능성도 살펴야 합니다.

### 포맷 후보 유무에 따른 설정과 오류 분기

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

## <a id="d13-developer-try-versus-set-format"></a>영상 노드 시험과 센서 적용

앱은 먼저 `validate()`를 호출해 조정된 설정을 확인해야 합니다. `Camera::configure()`는 설정을 다시 검증하고 `Valid`만 통과시키므로, 값이 조정된 `Adjusted`도 `-EINVAL`로 거절합니다. 검증을 통과해도 실제 장치 설정까지 성공한 것은 아닙니다.

RkISP1에서 `tryFormat()`을 호출하는 영상 노드는 앱에 전달할 영상을 받는 장치의 접근 지점입니다. 이 시험은 현재 설정을 바꾸지 않으며, 검증 코드는 시험에서 돌려준 크기와 픽셀 포맷 식별자인 FourCC를 비교하지 않습니다. 나중에 영상 노드의 `setFormat()`이 돌려준 크기나 FourCC가 요청과 다르면 적용은 `-EINVAL`로 실패합니다.

Raspberry Pi는 센서 설정이 있으면 그 값을, 없으면 가장 큰 RAW 스트림을, RAW도 없으면 가장 큰 출력 스트림을 기준으로 `findBestFormat()`에서 센서 포맷을 고릅니다. RAW는 처리 영상으로 바꾸기 전의 센서 데이터입니다. 이어 플랫폼 검증과 영상 노드의 `tryFormat()`을 거치며, 센서 설정이 있으면 선택한 비트 깊이와 크기가 그 설정과 정확히 같아야 합니다.

### 기준 결정부터 영상 노드 시험까지의 흐름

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

[RkISP1의 출력 경로 배정](#d9-dev-rkisp1-paths)

## 적용 실패 뒤의 장치 상태

RkISP1의 `PipelineHandlerRkISP1::configure`는 장치 사이의 데이터 연결인 미디어 링크를 먼저 설정하고 센서를 적용합니다. 센서 단계에서 실패해도 이 함수에는 앞서 바꾼 미디어 링크를 되돌리는 코드가 보이지 않습니다. 마지막 성공 로그와 미디어 링크 상태를 함께 확인해 멈춘 지점을 찾으세요.

센서의 `setFormat()`은 지원되는 경우 영상 반전을 먼저 설정하므로, 뒤의 포맷 설정이 실패하면 반전만 바뀐 채 남을 수 있습니다. RkISP1에서 경로 설정까지 진행했다면 센서와 ISP는 이미 설정되었고, 영상 노드의 최종 비교에서 실패할 때는 앞서 설정한 크기 조절기도 남을 수 있습니다.

Raspberry Pi의 `PipelineHandlerBase::configure`는 센서 설정 전에 영상 데이터를 담는 버퍼를 해제하고 External 플래그를 지웁니다. 실패 시 이를 복원하는 코드가 보이지 않으므로 이전 버퍼를 계속 사용한다고 가정하지 말고, 구성과 버퍼 할당을 다시 수행하는 흐름을 확인하세요. 브리지 설정에서 늦게 실패하면 센서와 플랫폼 설정, 일부 미디어 링크 변경도 남을 수 있습니다.

### 미디어 링크 설정 이후의 센서 성패별 흐름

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

[포맷 전파와 색 공간 검사](#d14-dev-format-propagation-and-color-space)

<a id="doc-14"></a>

For Developers

# 미디어 링크와 포맷 전파

검토용 문서

미리보기 화면을 켜려는데 카메라 설정이 실패하면, 아무것도 바뀌지 않았으리라 생각하기 쉽습니다. 실제로는 영상이 지나갈 연결이나 영상 포맷이 일부 적용된 뒤 실패할 수 있어, 다시 시도하기 전에 남은 상태를 살펴야 합니다.

[공개 API와 장치별 처리의 책임](#d1-fig-architecture) · [영상이 지나는 장치](#d14-map-parts-and-connections)

## imx8-isi의 영상 연결 요소

미리보기의 한 프레임은 빛을 영상 데이터로 바꾸는 센서에서 출발합니다. 예시에서는 픽셀 포맷을 맞추는 포매터를 거쳐 여러 센서 입력을 처리 경로에 연결하는 크로스바로 갑니다. 포매터는 구성에 따라 없을 수도 있습니다.

크로스바 뒤의 ISI는 영상 입력의 크기와 포맷을 처리합니다. 장치에서 데이터가 드나드는 지점을 패드라고 하며, 미디어 링크는 앞 장치의 출력 패드와 다음 장치의 입력 패드를 잇습니다.

ISI는 센서의 빨강, 초록, 파랑 픽셀 배열을 담은 베이어 원시 데이터를 처리 영상으로 변환하지 못합니다. 따라서 처리 영상을 요청할 때 센서가 호환되는 YUV 또는 RGB 포맷을 내보내지 못하면 구성이 실패합니다. YUV와 RGB는 색을 나타내는 방식입니다. 이 조건은 `ISICameraData::getYuvMediaBusFormat`과 `ISICameraConfiguration::validateYuv`에서 확인할 수 있습니다.

### <a id="d14-map-parts-and-connections"></a>영상이 지나는 장치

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

[센서 설정의 결정과 적용](#d13-developer-sensor-mode-model)

## 탐색 후보와 라우트 적용

PipelineHandlerISI의 match부터 열면 `MediaPipeline::init()`이 센서마다 크로스바까지의 경로를 가까운 장치부터 찾아 기록합니다. 이 탐색은 미디어 링크를 켜거나 켜짐 상태를 확인하지 않으므로, 꺼진 미디어 링크도 후보가 됩니다.

장치 내부에서 입력 패드와 출력 패드를 잇는 설정을 라우트라고 합니다. 센서 다음 장치부터 routedSourcePads는 활성 라우트로 후보를 좁히지만, 활성 라우트가 없거나 조회에 실패하면 모든 출력 패드를 후보로 둡니다. 잘못된 활성 라우트로 목표에 닿지 못하면 버린 후보를 다시 살피지 않습니다.

경로가 없으면 `MediaPipeline::init()`은 `-ENOLINK`를 반환하고 match는 그 센서를 건너뜁니다. 경로를 찾으면 크로스바용 라우트를 모아 두었다가 acquireDevice에서 `useCount()`가 0일 때 적용합니다. 적용에 실패하면 획득이 실패하고 구성으로 넘어가지 않습니다.

### imx8-isi의 탐색, 획득, 구성 순서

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

## <a id="d14-dev-link-activation-callers"></a>둘째 미디어 링크 실패 뒤의 상태

획득에 성공하면 `PipelineHandlerISI::configure`가 `initLinks()`를 호출합니다. 센서 쪽부터 이미 켜진 미디어 링크는 건너뛰고 꺼진 미디어 링크는 setEnabled로 켜며, 커널 요청이 성공한 뒤에만 저장된 상태를 갱신합니다.

둘째 미디어 링크에서 실패하면 첫째 미디어 링크는 켜진 채 남고 센서 포맷 설정은 시작되지 않습니다. 재시도 전에 media-ctl -p로 커널의 연결 상태를 다시 읽어 선택한 경로와 경쟁 경로를 확인합니다. 저장된 상태와 실제 상태가 다르면 장치를 안전하게 다시 열거하고 차이가 남는 동안 촬영을 재개하지 않습니다.

### 둘째 미디어 링크 실패 후에도 켜진 첫 미디어 링크

```mermaid
flowchart TB
  v1["MediaPipeline · 첫 미디어 링크 활성화 성공"]
  v2["MediaPipeline · 둘째 미디어 링크 활성화 실패"]
  v3["PipelineHandlerISI · 첫 미디어 링크를 켠 채 오류 반환"]
  v1 -->|"다음 미디어 링크"| v2
  v2 -->|"즉시 중단"| v3
```

[재설정 실패 뒤 남은 스트림](#d12-configure-failures)

## <a id="d14-dev-format-propagation-and-color-space"></a>포맷 전파와 색 공간 검사

미디어 링크가 준비되면 sensor-\>`setFormat`이 센서의 영상 크기와 데이터 표현 방식을 설정하고 `MediaPipeline::configure()`가 그 결과를 뒤로 전달합니다. 각 입력 패드에 실제 포맷을 적용한 뒤 장치 간 데이터 표현을 나타내는 미디어 버스 코드와 크기를 비교합니다. 둘 중 하나가 달라지면 조정된 포맷을 남긴 채 `-EINVAL`을 반환합니다.

색을 해석하는 방법과 값의 범위를 나타내는 색 공간만 달라졌다면 이 비교는 오류를 내지 않습니다. 마지막 미디어 링크에서 돌려받은 색 공간은 남아서 첫 ISI 입력 패드의 요청에 쓰입니다. 이후 ISI 입력 패드들은 같은 포맷 변수를 차례로 사용하지만 조정 결과를 비교하지 않습니다.

실패 후에는 켜진 미디어 링크와 센서 및 앞 구간의 포맷을 장치에서 다시 확인하고, 호출자가 보관한 값과 구분합니다. 색 공간 검사 변경을 살핀다면 공통 `MediaPipeline::configure()`가 RkISP1에도 쓰인다는 점과 simple이 setupFormats에서 따로 비교한다는 점까지 확인합니다.

### 포맷 비교에 따른 계속 진행과 -EINVAL 반환

```mermaid
flowchart TB
  v1["MediaPipeline · 싱크 패드에 포맷 설정"]
  v2["MediaPipeline · 색 공간 차이를 허용하고 계속 진행"]
  v3["MediaPipeline · 조정 포맷을 남기고 -EINVAL 반환"]
  v1 -->|"일치"| v2
  v1 -->|"불일치"| v3
```

<a id="doc-15"></a>

For Developers

# Fence 대기와 소유권 이전

검토용 문서

미리보기 한 프레임을 담을 버퍼를 다시 넘겼는데도 카메라가 곧바로 처리하지 않을 수 있습니다. 앞선 작업이 아직 버퍼를 쓰고 있을 수 있어서, libcamera는 그 작업의 끝을 알리는 Fence를 기다린 뒤 Request를 장치에 넘깁니다.

[설정과 Request 객체의 참조와 수명](#d1-fig-objects) · [addBuffer의 거절과 수락 경로](#d15-fig-dev-add-buffer)

## <a id="d15-dev-add-buffer"></a>버퍼 등록과 조건부 소유권 이동

Request는 한 번의 촬영에 필요한 출력별 버퍼와 제어 값을 담습니다. `Request::addBuffer()`는 스트림, 곧 영상 출력에 버퍼를 연결하며 선택적으로 Fence도 받습니다. 스트림이 null이면 `-EINVAL`을, 버퍼에 Fence가 남았거나 같은 스트림이 이미 등록됐으면 `-EEXIST`를 반환합니다.

검사를 통과하면 버퍼가 등록되지만, Fence가 있고 파일 디스크립터가 유효할 때만 `setFence()`가 Fence의 소유권을 `FrameBuffer`로 옮깁니다. 따라서 0을 받았어도 Fence 없이 처리될 수 있습니다. 거절된 호출에서는 호출자가 넘긴 Fence의 소유권을 유지합니다.

`std::move()`는 이동을 허용할 뿐 자체로 소유권을 옮기지 않습니다. 호출 자리에서 만든 임시 Fence가 이동되지 않으면 식이 끝날 때 파괴됩니다. Request는 버퍼 포인터만 저장하므로 호출자는 완료 콜백까지 버퍼를 유지해야 합니다.

### <a id="d15-fig-dev-add-buffer"></a>addBuffer의 거절과 수락 경로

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

[부분 신호 뒤 Fence 회수](#d4-vendor-partial-signal)

## <a id="d15-dev-prepare-timeout"></a>Fence 감시와 Request 타이머

앱이 Request를 큐에 넣으면 장치별 처리를 맡는 `PipelineHandler::queueRequest()`가 `waitingRequests_`에 Request를 넣고 prepare(300ms)를 호출합니다. `prepare()`는 완료되지 않은 버퍼 중 Fence가 있는 것마다 파일 디스크립터의 읽기 이벤트를 알리는 EventNotifier를 만듭니다.

감시할 Fence가 없으면 준비 완료를 바로 알립니다. 감시자가 있으면 요청당 타이머 하나를 시작하고 기다리는 동안 호출 스레드를 막지 않고 반환합니다. 일부 Fence에 신호가 와도 타이머는 다시 시작하지 않으며 300ms는 장치 처리 시간이 아닌 Fence 대기에 적용됩니다.

`prepare()`에 0ms를 직접 넘기면 타이머 없이 신호나 취소를 기다립니다. 준비 완료 알림을 받은 `doQueueRequests()`는 큐 순서대로 진행하다가 맨 앞 Request가 준비되지 않았으면 멈춥니다. 앞선 Request의 대기는 뒤따르는 요청의 제출에도 영향을 줍니다.

### prepare의 감시 분기

```mermaid
flowchart TB
  v1["PipelineHandler · prepare 호출"]
  v2["Request · prepared 즉시 발생"]
  v3["Request · 신호와 Timer 대기"]
  v1 -->|"Fence 없음"| v2
  v1 -->|"Fence 있음"| v3
```

## <a id="d15-dev-signal-cancel"></a>신호 도착과 만료 및 취소

Fence에 신호가 오면 `notifierActivated()`가 해당 버퍼에서 `releaseFence()`로 Fence를 꺼내 닫고 감시자를 지웁니다. 마지막 감시자까지 없어지면 타이머를 지우고 준비 완료를 알립니다. Fence 신호만으로 버퍼가 완료되는 것은 아니며 `completeBuffer()`가 버퍼 완료를 따로 처리합니다. 준비된 Request가 장치에서 처리를 마치면 앱은 Request 완료 콜백으로 결과를 확인합니다.

시간이 만료되면 `timeout()`은 감시자를 지우고 `cancel()`을 거쳐 준비 완료를 알립니다. 이때 pending\_에 남은 모든 버퍼가 취소되고 각각 `bufferCompleted` 신호가 발생하며, 이미 Fence 신호를 받은 버퍼와 Fence가 없는 버퍼도 포함됩니다.

요청의 최종 상태는 그 자리에서 확정되지 않습니다. 큐에서 차례가 오면 `doQueueRequest()`가 장치 제출을 건너뛰고 `completeRequest()`를 호출하며 `Private::complete()`가 `RequestCancelled`로 설정합니다. `stop()`으로 대기 Request를 취소해도 신호가 오지 않은 Fence는 버퍼에 남을 수 있습니다.

### 신호와 만료의 완료 경로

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

## <a id="d15-dev-release-reuse"></a>남은 Fence 회수와 버퍼 재사용

Request가 완료된 뒤 `FrameBuffer::releaseFence()`를 호출하면 남은 Fence의 소유권을 가져오며 다시 호출하면 null을 받습니다. 회수 자체가 앞선 버퍼 사용의 종료를 보장하지는 않습니다. 감시 중인 파일 디스크립터가 닫히지 않도록 대기 중에는 회수하지 않습니다.

기본 `reuse()`는 버퍼 목록을 비우므로 남은 Fence를 회수하고 `addBuffer()`로 버퍼를 다시 등록할 수 있습니다. 다시 기다려야 한다면 회수한 Fence를 새 등록에 넘길 수 있습니다. `ReuseBuffers`는 버퍼를 그대로 연결하고 남은 Fence를 다음 `prepare()`에서 다시 감시하지만 `addBuffer()`의 검사를 건너뛰므로 Fence를 쓸 때는 기본 `reuse()`를 선택합니다.

코드를 처음 살펴볼 때는 `notifierActivated()`에서 Fence가 닫히는 순서부터 확인하고 FenceTest의 Fence 부착 조건으로 이어가면 됩니다. 제공된 시험은 신호 시나리오에서 Fence를 붙이는 분기에 도달하지 않으므로 통과만으로 신호 처리 경로를 검증했다고 판단할 수 없습니다.

### 재사용 방식별 Fence 검사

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

[늦은 완료 통지와 버퍼 재사용](#d12-reuse-fence)

<a id="doc-16"></a>

For Developers

# IPA 선택과 분리 실행 경계

검토용 문서

미리보기에서 밝기가 달라질 때 카메라를 맡은 코드가 화질까지 직접 계산한다고 생각하기 쉽습니다. 하지만 RkISP1에서는 장치를 제어하는 쪽과 영상 통계로 설정값을 계산하는 쪽이 나뉘어 있고, 계산 모듈이 준비되지 않으면 촬영 전에 해당 카메라의 등록이 멈출 수 있습니다.

[공개 API와 장치별 처리의 책임](#d1-fig-architecture) · [RkISP1 프록시의 선택 분기](#d16-fig-developers-proxy-decision)

## <a id="d16-call-boundary"></a>장치 제어와 화질 계산의 경계

한 프레임의 화질을 살펴볼 때 장치별 제어는 파이프라인 핸들러가 맡고, 영상 통계에서 노출 같은 설정값을 계산하는 일은 IPA가 맡습니다. IPA는 Image Processing 알고리즘의 약자로, 화질 계산을 담당하는 별도 모듈입니다.

핸들러와 IPA 사이에는 호출을 연결하는 프록시가 있습니다. 프록시가 같은 프로세스의 스레드 호출과 별도 프로세스 사이의 호출 차이를 맡으므로 핸들러는 실행 방식마다 호출을 따로 구현하지 않아도 됩니다.

먼저 `IPAManager::createIPA`와 `RkISP1CameraData::loadIPA`에서 프록시 요청과 초기화 결과 처리를 따라가십시오. 프레임 처리에서는 IPARkISP1의 `queueRequest`, computeParams, processStats와 결과를 핸들러에 돌려주는 paramsComputed, setSensorControls, metadataReady 신호를 확인하십시오. 공급사가 이 IPA를 구현할 때는 IPARkISP1Interface를 구현하고 ipaCreate에서 그 객체를 반환합니다.

[IPA 구현과 설치](#d3-vendor-ipa)

## 모듈 탐색 순서와 선택 조건

IPA를 요청하기 전에 관리자는 모듈 후보 목록을 만듭니다. ipa.module_paths에 적힌 경로를 순서대로 살피고, 미설치 실행의 빌드 경로와 IPA_MODULE_DIR을 이어서 찾으며 각 탐색 호출에서 찾은 경로는 정렬합니다.

탐색에서는 실행 파일 형식과 비트 폭, 바이트 순서, ipaModuleInfo와 크기, API 버전과 이름 문자를 검사합니다. 다만 객체를 만드는 진입점인 ipaCreate는 이때 확인하지 않으므로 목록에 올랐다는 사실만으로 로드 성공을 보장할 수 없습니다.

RkISP1은 프록시의 `T::name()`과 버전 범위 1부터 1까지를 사용하며 관리자는 처음 일치한 모듈을 고릅니다. 뒤 후보의 버전과 비교하거나 선택한 프록시가 실패했을 때 다음 후보를 시도하지 않으므로 `IPAManager::module`과 `IPAModule::match`에서 선택을 확인하십시오.

## <a id="d16-proxy-decision"></a>서명 검증과 실행 방식

일치하는 모듈을 찾으면 관리자는 서명 검증 결과와 실행 조건에 따라 프록시 방식을 정합니다. 서명이 유효하면 Threaded가 같은 프로세스에서 실행되고, 강제 격리나 검증 지원 부재, 파일 읽기 실패 또는 검증 실패는 별도 프로세스를 쓰는 Isolated로 이어집니다.

Threaded 프록시는 모듈 로드와 인터페이스 생성이 모두 성공해야 유효합니다. init은 호출한 스레드에서 실행한 뒤 객체를 IPA 스레드로 옮기며, 그 스레드는 start에서 시작합니다.

확인할 코드는 `IPAManager::isSignatureValid`와 프록시의 isValid 판정입니다. 로그의 is signed는 서명 파일을 열었다는 뜻이므로 검증 성공과 실행 방식을 별도로 확인해야 합니다.

### <a id="d16-fig-developers-proxy-decision"></a>RkISP1 프록시의 선택 분기

```mermaid
flowchart TB
  v1["판정 · 실행 조건 확인 · 강제 격리와 검증 지원 여부에 따라 서명을 확인합니다."]
  v2["성공 · Threaded 생성 · 서명이 유효하면 같은 프로세스에서 모듈을 로드합니다."]
  v1 --> v2
  v3["그 외 · Isolated 생성 · 격리 조건이면 별도 워커를 사용합니다."]
  v1 --> v3
```

## 격리 프록시 생성 뒤의 초기화 실패

격리 프록시가 유효해도 워커가 모듈을 로드했다는 보장은 없습니다. 부모는 워커 생성에서 clone3 성공까지만 확인하므로, 이후 init 요청의 응답을 기다리다 2초가 지나 오류를 받을 수 있습니다.

프록시가 없으면 `RkISP1CameraData::loadIPA`는 `-ENOENT`를 반환하고, ipa\_-\>`init()`이 음수를 반환하면 IPA initialization failure를 기록한 뒤 그 오류를 그대로 돌려줍니다. 두 경우 모두 해당 센서의 카메라 등록 전에 멈추므로 프록시 생성과 초기화, 카메라 ID 등록을 따로 확인하십시오.

격리 실행의 실패라면 Call 시간 초과!과 Failed to call init 로그와 함께 워커의 표준 오류를 보고 워커 실행과 ipaCreate 로드를 점검합니다. 이어서 하드웨어 리비전, 센서 지원과 튜닝 파일을 확인하며, successfully initialized 로그만으로 성공을 판정하지 않습니다.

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

[이번 요청과 다음 자동 계산값](#d17-request-value-path)

<a id="doc-17"></a>

For Developers

# 노출 계산과 센서 반영 시점

검토용 문서

미리보기를 보며 사진을 밝게 하려고 노출을 바꿔도 바로 다음 화면은 그대로일 수 있습니다. 밝기를 계산하는 일과 센서에 값을 쓰는 일이 서로 다른 시점에 일어나고, 센서도 새 값을 반영하기까지 시간이 필요하기 때문입니다.

[RkISP1 비RAW 영상의 제어 되먹임](#d1-fig-feedback) · [노출값의 생성과 사용 시점](#d17-fig-developers-request-value-path)

## <a id="d17-request-value-path"></a>이번 요청과 다음 자동 계산값

RkISP1의 자동 노출 제어인 AGC는 영상의 밝기 통계를 이용해 노출 시간과 아날로그 게인을 계산합니다. 노출 시간은 센서가 빛을 모으는 시간이고, 아날로그 게인은 센서 신호를 증폭하는 배율입니다.

RAW는 센서 원본 영상입니다. AGC가 활성인 비RAW 촬영에서 queueRequestDevice는 요청을 접수한 뒤 prepare를 실행합니다. prepare는 여러 요청에 걸친 자동 상태인 activeState를 읽어 이번 요청의 기록인 frameContext에 값을 정합니다.

이후 processStats가 유효한 통계로 다음 자동값을 계산해도 이미 준비된 Request는 바뀌지 않습니다. 같은 호출에서 센서 제어로 보내는 값도 새 계산값이 아니라 이번 frameContext에 이미 정한 값입니다. 통계 항목이 빠지면 이전 자동값을 유지하고, 통계 버퍼가 취소되면 processStats 자체를 호출하지 않습니다.

### <a id="d17-fig-developers-request-value-path"></a>노출값의 생성과 사용 시점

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

[장치 제어와 화질 계산의 경계](#d16-call-boundary)

## 자동과 수동의 선택

노출 시간과 게인의 모드는 따로 정합니다. ExposureTimeMode만 Manual로 바꾸면 노출은 고정되지만 AnalogueGainMode가 Auto인 동안 AGC는 게인을 계속 조절하므로 화면 밝기는 달라질 수 있습니다.

`Camera::patchControlList`는 AeEnable을 광고된 모드로 바꾸되 같은 요청에 직접 지정한 모드는 유지합니다. 수동 값은 해당 모드가 Manual일 때만 받아들이며, 자동 상태에서 보낸 값은 나중을 위해 보관하지 않습니다.

값 없이 Auto에서 Manual로 전환하면 prepare가 그때의 자동값을 복사합니다. 새로 구성한 뒤 첫 요청에서 전환하고 아직 통계를 처리하지 않았다면 초기값이 복사됩니다. 반대로 Manual에서 Auto로 돌아갈 때는 마지막 수동값을 복사하지 않고 저장된 자동 상태를 사용하므로, 마지막 수동값에서 시작한다는 제어 계약이 성립하지 않을 수 있습니다. RAW 세션은 두 모드에 Manual만 광고하고 자동 계산을 하지 않습니다.

### 값 없는 수동 전환의 값 복사

```mermaid
flowchart TB
  v1["접수 · 전환 플래그 기록 · queueRequest가 값이 없는 전환임을 frameContext에 남깁니다."]
  v2["준비 · 자동 값 복사 · prepare가 현재 자동 값을 수동 상태와 이번 프레임에 씁니다."]
  v1 --> v2
  v3["후속 · 수동 값 유지 · 다음 Request는 새 값을 주기 전까지 복사된 값을 씁니다."]
  v2 --> v3
```

## 프레임 시작과 센서 쓰기

RkISP1에서는 영상 알고리즘 모듈인 IPA가 보낸 센서 제어를 DelayedControls에 쌓습니다. `PipelineHandlerRkISP1::createCamera`에서 센서별 지연을 등록하고 프레임 시작 신호를 `DelayedControls::applyControls`에 연결하는 코드를 먼저 볼 수 있습니다.

예를 들어 imx219의 노출 지연을 2 프레임, 게인 지연을 1 프레임으로 두고 순번 0 시작 뒤 노출 2000과 게인 200을 넣습니다. applyControls는 노출을 순번 1에, 게인을 순번 2에 쓰므로 두 값은 순번 3에 반영되는 것으로 계산됩니다.

이 계산은 연속된 순번과 실제 센서에 맞는 지연값을 전제로 하며 장치 관찰 결과는 아닙니다. 제어가 프레임보다 많이 쌓이면 반영이 더 늦어질 수 있고, VBLANK는 노출 범위에 영향을 줄 수 있어 다른 값보다 먼저 따로 씁니다.

### 노출 2000과 게인 200의 쓰기 및 반영 순서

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

[프레임 시간과 제어 반영 확인](#d3-vendor-control-delay)

## <a id="d17-history-read"></a>번호와 이력의 한계

frame\_은 Request 처리와 IPA 호출을 연결하는 제어 번호이고 `Request::sequence`는 요청이 카메라에 들어간 순서입니다. 장치 순번은 프레임 이벤트와 버퍼에 붙으며, DelayedControls의 이력 색인은 값이 저장된 자리이므로 세 번호를 서로 바꿔 쓸 수 없습니다.

다음으로 statBufferReady와 `imageBufferReady`를 보면 비RAW에서는 취소되지 않은 통계 버퍼의 장치 순번으로, RAW에서는 취소되지 않은 영상 버퍼의 장치 순번으로 이력을 조회합니다. 해당 버퍼가 취소되면 조회와 processStats 호출을 건너뜁니다. get은 센서를 다시 읽지 않으며, 얻은 값은 processStats의 계산 입력이지 노출과 게인 메타데이터의 출처가 아닙니다.

순번을 건너뛰면 대기 중인 쓰기를 놓쳐 이력과 센서에 마지막으로 요청한 값이 달라질 수 있습니다. 같은 제어를 다시 push하면 쓰기 대상이 되지만, setControls가 실패해도 이력과 센서 값은 일치하지 않을 수 있습니다. 이력은 16칸 순환 버퍼이므로 너무 오래되었거나 아직 채우지 않은 순번의 값도 보장하지 않습니다. 이력 조회나 메타데이터만으로 실제 반영 프레임을 확정할 수는 없습니다.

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

[RkISP1 영상 뒤의 완료 조건](#d11-why-request-remains)
