# GStreamer caps와 스트림 재협상

검토용 문서

하류는 파이프라인에서 영상을 이어받는 뒤쪽 요소입니다. caps는 영상 포맷과 크기 같은 조건을 적은 설명입니다. 하류가 caps를 받을 수 있다고 답해도 화면에 영상이 나오지 않을 수 있습니다. 수락 조회는 한 단계일 뿐입니다. 이후에도 caps 전달, 버퍼 준비, 카메라 시작, 촬영 한 건을 나타내는 Request 제출과 프레임 전달이 남아 있습니다.

패드는 GStreamer 요소의 연결 지점입니다. 상대 패드는 거기에 연결된 반대편 패드입니다. 풀은 버퍼를 미리 마련해 빌려 주고 돌려받는 곳입니다. `libcamerasrc`는 소스 패드마다 스트림 하나를 맡겨 상대의 caps를 조회합니다. 카메라를 설정한 뒤에는 풀의 버퍼를 Request에 담아 제출합니다. 영상 한 줄의 시작점에서 다음 줄의 시작점까지의 바이트 간격인 stride도 살펴볼 값입니다. 실행 중 재협상도 같은 협상 함수를 쓰지만 실패한 뒤의 진행은 최초 협상과 다릅니다.

[설정과 Request 객체의 참조와 수명](https://ttolsun.github.io/libcamera-sdd/index.html#fig-objects) · [조정된 설정의 협상 순서](#d1-fig-developers-adjusted-result-acceptance)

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

### <a id="d1-fig-developers-adjusted-result-acceptance"></a>조정된 설정의 협상 순서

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

[GStreamer 출력 조합과 재협상 시험](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-vendors.html#vendor-gst-test) · [스트림 후보와 경로](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-developers.html) · [Request 제출과 완료](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html) · [Request 취소와 재사용](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html) · [재설정 실패](https://ttolsun.github.io/libcamera-sdd/reconfigure-request-validation-developers.html)

[GStreamer 샘플 수명](https://ttolsun.github.io/libcamera-sdd/gstreamer-memory-lifetime-developers.html)
