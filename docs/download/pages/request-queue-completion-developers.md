# Request 제출과 완료

검토용 문서

미리보기에서 다음 영상이 먼저 준비되어도 앱이 보낸 촬영 작업의 완료 알림은 앞선 작업을 기다릴 수 있습니다. 카메라 파이프라인은 장치에 영상을 맡기는 일과 촬영 작업의 완료 순서를 관리하는 일을 나눕니다.

[UVC의 한 프레임 Request와 완료](https://ttolsun.github.io/libcamera-sdd/index.html#fig-frame) · [접수된 Request가 제출에 이르는 길](#d1-fig-developers-queue)

## UVC 요청의 접수와 제출

사진 한 장을 위한 Request는 스트림별 버퍼와 촬영 설정을 묶고 결과 정보를 담는 작업 단위입니다. Camera의 `queueRequest`가 0을 반환하면 접수된 것이지만 아직 장치 등록이나 촬영 성공을 뜻하지는 않습니다. 앱은 완료 통지를 처리할 때까지 Request와 관련 버퍼가 유효하도록 수명을 관리해야 합니다.

다음으로 `PipelineHandler`의 `queueRequest`가 Request를 큐에 넣습니다. 버퍼의 이전 사용이 끝났음을 알리는 Fence가 아직 신호를 보내지 않았거나 장치 Request 한도에 이르면, 준비된 뒤 Request도 선두 Request를 기다립니다.

doQueueRequests는 준비된 선두 Request부터 queueRequestDevice로 넘깁니다. UVC에서는 스트림 버퍼와 제어를 처리한 뒤 `V4L2VideoDevice`의 queueBuffer로 등록하며, 등록이 실패하면 공통 코드가 Request를 취소해 완료 처리합니다.

### <a id="d1-fig-developers-queue"></a>접수된 Request가 제출에 이르는 길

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

[Fence 감시와 Request 타이머](https://ttolsun.github.io/libcamera-sdd/fence-ownership-developers.html#dev-prepare-timeout)

## 버퍼 완료와 요청 알림 순서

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

[촬영 성공과 동시 처리량](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-vendors.html#outcome)

## cam의 완료 수신과 재제출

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

[늦은 완료 통지와 버퍼 재사용](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html#reuse-fence)

## RkISP1 영상 뒤의 완료 조건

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

[장치 제어와 화질 계산의 경계](https://ttolsun.github.io/libcamera-sdd/ipa-loading-isolation-developers.html#call-boundary)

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

[촬영 완료와 JPEG 출력](https://ttolsun.github.io/libcamera-sdd/hotplug-exclusive-access-vendors.html#jpeg-post-processing)
