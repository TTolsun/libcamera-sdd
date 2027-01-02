# 문서 안내

검토용 문서

사진 한 장을 요청하면 앱은 바로 영상을 받을 것 같지만, 실제로는 카메라를 찾아 사용권을 얻고 영상이 돌아올 자리까지 준비해야 합니다. libcamera는 장치마다 다른 처리를 맡아 앱이 일관된 방법으로 카메라를 사용할 수 있게 합니다.

## 장치 차이를 덜어 주는 촬영 인터페이스

앱은 카메라를 고르고 받을 영상의 설정을 정한 뒤 촬영을 요청합니다. 카메라의 센서는 빛을 영상 데이터로 바꾸고, 영상 처리 장치인 ISP는 센서의 원본 데이터를 사용할 수 있는 영상으로 바꿉니다.

USB 웹캠으로 미리보기를 할 때 앱은 카메라를 고르고 영상 설정과 촬영을 요청합니다. libcamera가 장치별 처리를 나누어 맡으므로 앱이 웹캠마다 다른 설정 방법을 직접 구현하지 않아도 같은 공개 인터페이스를 사용할 수 있습니다.

앱은 C++ 공개 인터페이스를 직접 쓰거나 선택적인 Python 바인딩을 사용할 수 있습니다. 기존 V4L2 앱은 호환 공유 라이브러리를 `LD_PRELOAD`로 불러올 수 있지만, 호환층이 모든 V4L2 기능과 앱의 동작을 보장하지는 않습니다.

### 앱에서 카메라까지의 연결 경로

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

## 일관된 API를 위한 장치별 처리 분리

카메라 목록을 관리하는 `CameraManager`에서 시작해 `CameraManager::start`와 `CameraManager::cameras`를 확인합니다. 목록에서 고른 장치를 나타내는 Camera는 앱이 설정과 촬영을 요청하는 창구입니다. 공통 코어는 장치 종류별 처리를 맡는 `PipelineHandler`에 작업을 넘기고, 지원 클래스는 커널과의 통신과 버퍼 관리를 돕습니다.

USB 영상 장치 규격인 UVC를 따르는 웹캠에서 영상 한 장을 받는다고 생각해 보겠습니다. 앱은 촬영 작업과 영상이 담길 메모리인 버퍼를 준비해 Camera에 맡깁니다. 공통 코어를 거쳐 UVC 핸들러가 버퍼와 촬영 설정을 받아 처리하고, 영상 장치를 다루는 `V4L2VideoDevice`에 버퍼를 넘깁니다.

`V4L2VideoDevice`는 준비된 영상 메모리를 커널 드라이버가 사용할 수 있도록 등록합니다. 드라이버는 웹캠과 함께 촬영을 처리하고, 처리가 끝난 버퍼와 결과 정보를 돌려줍니다. `V4L2VideoDevice`가 이를 받아 핸들러에 알리면 libcamera가 완료를 앱에 통지합니다. 앱은 돌아온 영상의 상태를 확인한 뒤 사용할 수 있습니다.

libcamera가 모든 카메라를 지원하는 것은 아닙니다. 새 보드에는 장치를 움직이는 커널 드라이버가 있어야 하고, 해당 장치를 맡을 핸들러가 빌드에 포함되어야 합니다. 기존 핸들러와 센서 지원으로 처리할 수 있는지 먼저 확인하고 부족한 부분을 확장합니다. 센서별 게인 변환은 `CameraSensorHelper`를, 화질 조정은 튜닝 파일을 확인합니다.

다른 플랫폼에는 센서의 원본 데이터를 처리하는 영상 처리 장치 ISP와 화질 설정값을 계산하는 영상 처리 알고리즘 모듈 IPA가 필요할 수 있습니다. IPA는 필요한 플랫폼에서 ISP 제어에 참여하지만 모든 촬영에 필요한 것은 아닙니다. ISP가 내장된 센서는 IPA로 제어하지 않습니다.

### 공개 API와 장치별 처리의 책임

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

[기존 지원과 첫 프레임 확인](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-vendors.html#support-scope-classification)

## 설정 유지 기간과 Request 처리 기간

`Camera::generateConfiguration`은 영상 출력 방식의 후보를 만듭니다. `CameraConfiguration`에 담긴 `StreamConfiguration`을 검증하고 적용한 뒤 실제로 연결된 출력인 스트림을 확인합니다.

촬영 한 건을 나타내는 요청을 Request라고 합니다. 영상이 담길 메모리인 버퍼는 Request와 별개입니다. `Camera::createRequest`가 만든 Request는 호출자가 소유합니다. `Request::addBuffer`는 스트림마다 `FrameBuffer`를 최대 하나 참조하므로 Request가 완료될 때까지 버퍼를 유지해야 합니다.

선택적으로 쓰는 `FrameBufferAllocator`가 만든 버퍼는 해당 스트림을 해제하거나 할당자를 파괴하면 무효가 됩니다. 버퍼의 완료 정보인 `FrameMetadata`도 버퍼를 재사용하거나 삭제하기 전까지만 유효합니다.

### 설정과 Request 객체의 참조와 수명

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

### 카메라 발견부터 촬영 시작까지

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

[시작 성공과 빈 목록](https://ttolsun.github.io/libcamera-sdd/first-camera-check-developers.html#normal-flow)

## UVC 요청의 접수와 완료

UVC 카메라가 실행 중이고 영상 출력 하나에 동기화 신호가 없는 버퍼 하나를 보낸다고 가정합니다. `Camera::queueRequest`가 0을 반환하면 촬영 작업을 비동기 처리에 넘긴 것입니다. 아직 장치 등록이나 촬영이 성공했다는 뜻은 아닙니다. 이후 장치 등록이 실패하면 끝나지 않은 버퍼와 Request는 취소되어 완료 처리됩니다.

처리된 버퍼는 `V4L2VideoDevice`가 되돌려 받아 `bufferReady`로 핸들러에 알립니다. 핸들러는 `PipelineHandler::completeBuffer`로 버퍼 완료를 알리고 `PipelineHandler::completeRequest`로 요청을 별도로 완료합니다. 마지막 버퍼가 완료되어도 요청이 자동으로 완료되지는 않습니다. 앱은 `bufferCompleted`와 `requestCompleted` 통지를 받은 뒤에도 Request 상태와 `FrameBuffer` 메타데이터에서 취소나 오류를 확인해야 합니다.

버퍼를 써도 되는 시점을 알리는 동기화 신호인 Fence가 있는 경우 앞 Request의 준비가 끝나지 않으면 뒤 Request도 기다립니다. 준비 실패나 시간 초과로 취소된 Request가 완료된 뒤 버퍼에 Fence가 남아 있다면 `FrameBuffer::releaseFence`로 회수해 처리합니다. 회수만으로 이전 버퍼 사용이 끝나는 것은 아니므로 안전하게 사용할 수 있는지 확인한 뒤 재사용합니다.

### UVC의 한 프레임 Request와 완료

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

[UVC 요청의 접수와 제출](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html#request)

## RkISP1 통계와 센서 제어

이번에는 센서 신호가 CSI 수신부를 거치고 별도 왜곡 보정 장치 없이 처리 영상을 받는 RkISP1 비RAW 경로를 봅니다. 영상의 밝기와 색이 기대와 다를 때는 영상에서 모은 통계가 이후 센서 제어로 어떻게 이어지는지 확인할 수 있습니다.

`PipelineHandlerRkISP1::statBufferReady`는 통계 버퍼와 센서 제어 이력을 `IPARkISP1::processStats`에 전달합니다. 이 함수가 활성 알고리즘을 실행하면 센서 제어와 Request 결과 정보인 메타데이터가 전달됩니다.

DelayedControls는 센서별 지연과 프레임 시작을 고려해 제어를 적용하지만 정확한 적용 프레임은 단정할 수 없습니다. Request 완료에는 모든 Request 버퍼와 메타데이터 처리, 비RAW 매개변수 회수가 필요하므로 지연을 살필 때 `PipelineHandlerRkISP1::tryCompleteRequest`도 확인합니다.

### RkISP1 비RAW 영상의 제어 되먹임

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

[이번 요청과 다음 자동 계산값](https://ttolsun.github.io/libcamera-sdd/frame-control-history-developers.html#request-value-path)

## 첫 실행과 문서 기준

시험 프로그램 cam에서 먼저 cam -l로 번호가 붙은 카메라를 찾습니다. 목록이 비어 있어도 미지원으로 단정하지 말고 연결과 드라이버, 핸들러의 빌드 포함 여부와 시도 여부, 접근 권한을 확인합니다.

1번 카메라라면 cam -c 1의 Using camera 출력으로 획득과 세션 구성을 확인합니다. 이어서 cam -c 1 `--capture=1`을 실행하고 seq와 bytesused가 담긴 완료 줄을 찾습니다. 시작 안내만으로 완료를 판정할 수 없고 완료 줄만으로 영상 내용이나 표시 성공도 알 수 없습니다.

이 설명은 공개 libcamera v0.8.0의 커밋 9b18b442를 기준으로 한 AI 생성 비공식 설계 문서입니다. 릴리스 사이의 API와 ABI 호환은 보장되지 않으므로 실제 제품의 버전과 장치에서 지원과 동작을 다시 확인합니다.

## 고객사 구현 경로

제품이 기본으로 처리하는 동작과 고객사가 장치에 맞게 구현할 지점을 구분합니다.

[보드 지원 범위와 구현 지점](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-vendors.html) · [설정·외부 버퍼 회수·재시작](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-vendors.html) · [Android 카메라 연동](https://ttolsun.github.io/libcamera-sdd/hotplug-exclusive-access-vendors.html) · [V4L2 앱 연결](https://ttolsun.github.io/libcamera-sdd/v4l2-buffer-request-pool-vendors.html) · [GStreamer 출력](https://ttolsun.github.io/libcamera-sdd/gstreamer-negotiation-developers.html)

## 신입 개발자의 한 프레임 경로

한 프레임의 Request와 버퍼를 따라가며 각 구성 요소의 책임과 결과가 돌아오는 과정을 이해할 수 있습니다.

[카메라 발견과 핸들러](https://ttolsun.github.io/libcamera-sdd/first-camera-check-developers.html) · [스트림과 경로 배정](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-developers.html) · [버퍼 할당과 등록](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html) · [Request 제출과 완료](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html) · [중지와 Request 재사용](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html) · [센서 모드](https://ttolsun.github.io/libcamera-sdd/sensor-configuration-validation-developers.html) · [미디어 링크와 포맷](https://ttolsun.github.io/libcamera-sdd/media-links-format-negotiation-developers.html) · [Fence와 소유권](https://ttolsun.github.io/libcamera-sdd/fence-ownership-developers.html) · [IPA 분리와 실행 경계](https://ttolsun.github.io/libcamera-sdd/ipa-loading-isolation-developers.html) · [노출 계산과 반영](https://ttolsun.github.io/libcamera-sdd/frame-control-history-developers.html)
