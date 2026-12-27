# 재설정 실패 후의 Request 유효성

A 설정으로 촬영한 뒤 B 설정을 적용하다 실패했는데, A의 Request가 검사를 통과할 수 있습니다. 접수됐다는 결과만으로 A의 설정과 Object를 계속 안전하게 사용할 수 있다고 판단하면 안 됩니다.

Camera::configure()는 Handler의 적용이 성공한 뒤에 활성 Stream 목록을 교체하므로, Handler 단계에서 실패하면 A의 Stream이 목록에 남을 수 있습니다. queueRequest()는 카메라 상태, 소속, Request 상태와 설정 목록, Buffer를 확인한 뒤 Buffer의 Stream Pointer가 활성 목록에 있는지 검사합니다. 따라서 stop() 뒤 B의 configure()가 실패했더라도, start()에 다시 성공하고 A의 Request를 재준비해 제출하면 검사를 통과할 수 있습니다. 이는 내부 검사의 한계를 보여 주는 대역 사례이므로 실제 장치에서 시도하지 마십시오. 같은 Stream Pointer는 크기나 Format이 바뀌었는지 알려 주지 않고 장치에는 B의 설정 일부가 이미 적용됐을 수 있으므로, 검사 통과를 안전한 사용으로 보면 안 됩니다. 안전하게 재개하려면 사용할 설정의 configure()가 0을 반환한 뒤 그 설정의 Stream으로 Buffer와 Request를 새로 준비하고, start()까지 성공한 다음에 제출해 주십시오.

[설정과 Request Object의 참조와 수명 · Camera](index.md#fig-objects) · [A의 Request가 만나는 검사 지점](#fig-developers-validity)
{: .chapter-route}

[Request 처리와 복구](request-queue-completion-vendors.md)

## 그대로 제출한다는 말의 조건 {#dev-scene}

Camera의 stop()이 끝난 뒤 B의 configure()가 Pipeline Handler에서 실패했다고 가정합니다. Pipeline Handler는 장치 종류별 설정과 촬영을 담당하며, A에서 성공했던 Camera는 이 실패 뒤에도 Configured 상태로 남습니다.

Configured 상태는 start() 호출의 상태 검사를 통과할 수 있다는 뜻일 뿐 시작 성공이나 A의 장치 설정 보존을 뜻하지 않습니다. 아래의 제출 분석은 코드의 판단을 읽기 위한 가정이며 실장치에서 이전 Object를 재사용하라는 절차가 아닙니다.

## queueRequest의 선행 검사 순서 {#validity}

queueRequest()는 activeStreams_를 가장 먼저 확인하지 않습니다. 그러므로 앞선 검사에서 반환한 오류만으로 A의 Stream이 남았는지 판단할 수 없습니다.

모든 선행 검사를 통과해 0을 반환하더라도 Handler Thread에 Request를 전달했다는 뜻입니다. 이후 장치 제출에 실패하면 Request는 취소될 수 있습니다.

### A의 Request가 만나는 검사 지점 {#fig-developers-validity}

A를 중지한 뒤 start() 없이 제출하면 연결된 Camera는 상태 검사에서 -EACCES를 반환합니다. start()가 성공했다고 가정해도 완료되거나 취소된 Request를 reuse() 없이 제출하면 Pending 검사에서 -EINVAL이 됩니다. reuse()와 Buffer 구성까지 마쳐 나머지 조건을 모두 갖추면, Handler 실패 뒤 activeStreams_에 남은 A의 Stream 때문에 0을 반환하며 접수될 수 있습니다. 이 접수는 A의 Object가 유효하거나 안전하다는 보장이 아닙니다.

~~~mermaid
flowchart TB
  v1["상태 · 연결과 실행 확인 · 분리된 Camera는 -ENODEV, 실행 중이 아닌 Camera는 -EACCES를 반환합니다."]
  v2["소속 · 생성 Camera 확인 · 다른 Camera에서 만든 Request는 -EXDEV를 반환합니다."]
  v1 --> v2
  v3["Request · Pending과 controls 확인 · Pending이 아니거나 controls의 기준 맵이 다르면 -EINVAL을 반환합니다."]
  v2 --> v3
  v4["Buffer · Buffer 존재 확인 · Buffer가 하나도 없으면 -EINVAL을 반환합니다."]
  v3 --> v4
  v5["흐름 · Stream 주소 조회 · Stream Pointer가 activeStreams_에 없으면 -EINVAL을 반환합니다."]
  v4 --> v5
~~~

## 실패 지점에 따른 상태 변화 {#configure-failures}

configure()는 상태 검사를 통과한 뒤 입력 설정의 Stream Pointer를 비우고 설정을 다시 검증합니다. 재검증 결과가 Adjusted여도 설정은 거절됩니다. 입력값이 조정되었을 수 있으므로 실패한 Object를 A의 정상 설정으로 간주하지 않습니다.

UVC는 setFormat()이 성공한 뒤 반환된 Format이 요청과 다르면 -EINVAL을 반환합니다. 이 Function에는 이전 Format으로 되돌리는 처리가 없습니다. UVC는 USB 영상 장치 규격이며, 이 경우 Camera가 보관한 A의 설정과 장치의 실제 Format이 다를 수 있습니다.

Handler가 성공했는데 Stream을 연결하지 않으면 LOG(Camera, Fatal)이 std::abort()까지 이어집니다. 코드 뒤에 적힌 목록 정리와 -EINVAL 반환은 이 실행에서 도달하지 않으며, ASSERT를 끄는 NDEBUG와 LOG(Fatal)은 같은 장치가 아닙니다.

| 실패 지점 | Camera 상태 | activeStreams_ | 입력 설정과 결과 |
| --- | --- | --- | --- |
| 연결 또는 상태 검사 | 기존 상태 | 갱신 없음 | Pointer 초기화 전의 반환 |
| 재검증 | Acquired 또는 Configured | 갱신 없음 | Pointer 초기화와 값 조정 가능성 |
| Handler의 오류 | Acquired 또는 Configured | 갱신 없음 | 일부 값이나 Pointer 변경 가능성 |
| 성공 뒤 Stream 누락 | Process 종료 | 사후 관측 불가 | Fatal 로그 |

### configure 내부의 갱신 경계 {#fig-developers-configure-failures}

~~~mermaid
flowchart TB
  v1["진입 · 상태 조건 확인 · Acquired 또는 Configured 상태의 연결된 Camera만 다음으로 진행합니다."]
  v2["초기화 · Stream Pointer 제거 · 입력 설정의 Stream 연결을 nullptr로 바꿉니다."]
  v1 --> v2
  v3["검증 · 입력 설정 재검증 · Valid인 결과만 Handler에 전달합니다."]
  v2 --> v3
  v4["적용 · Handler 설정 수행 · 0이 아닌 값은 그대로 호출자에게 반환합니다."]
  v3 --> v4
  v5["갱신 · 활성 목록 교체 · 성공한 Handler의 Stream으로 목록과 설정을 채운 뒤 Configured로 바꿉니다."]
  v4 --> v5
~~~

## Object 차이와 설정 차이의 비교 {#stream-identity}

A와 B가 다른 Stream Object라고 가정해도 B의 Handler가 실패하면 B Object가 activeStreams_에 새로 등록되지는 않습니다. B가 성공한 경우와 실패한 경우를 나누어야 A의 Request가 거절되는 이유를 바르게 읽을 수 있습니다.

같은 Stream Pointer가 B에서 다시 연결되면 소속 검사는 설정 변경을 구별하지 못합니다. 예를 들어 UVC 성공 경로는 같은 stream_ Object를 연결하지만, 이 사실은 A의 Buffer가 B의 크기와 Format에 맞는다는 증거가 아닙니다.

| 가정 | A의 Stream 조회 | 해석 한계 |
| --- | --- | --- |
| 다른 Object의 B 설정 성공 | -EINVAL | 앞선 검사를 통과해야 함 |
| 다른 Object의 B Handler 실패 | 통과 가능 | 이전 목록의 잔존 |
| 같은 Object의 B 설정 성공 | 통과 가능 | 크기와 Format 비교 없음 |
| 같은 Object의 B Handler 실패 | 통과 가능 | 실제 장치 설정의 불확실성 |

## 호환 계층의 상태와 오류 변환 {#error-conversion}

V4L2Camera의 configure()는 Camera를 호출하기 전에 내부 config_를 새 값으로 바꾸며, 호출이 실패해도 config_를 이전 값으로 복원하지 않습니다. UVC Handler가 실패하면 내부 설정의 Stream이 nullptr일 수 있습니다. 이전 Buffer가 할당된 상태에서 QBUF를 호출하면 qbuf()가 addBuffer()로 검사하기 전에 빈 Buffer 목록의 범위 밖을 읽어 Process가 비정상 종료할 수 있습니다. S_FMT이 실패하면 새 설정이 성공하고 Buffer를 다시 할당하기 전까지 QBUF를 호출하지 않아야 하며, 이 반례는 시험 대역에서만 확인합니다.

V4L2CameraProxy는 S_FMT에서 vcam_의 configure() 오류를 모두 -EINVAL로 바꾸고 최종적으로 errno를 EINVAL로 설정합니다. 앞선 획득이나 Format 확인의 오류는 다른 경로이므로 모든 S_FMT의 EINVAL을 같은 원인으로 분류하지 않습니다.

streamOn()에서는 start() 성공 뒤 대기 Request 제출이 중간에 실패해도 실행 표시가 남습니다. 다음 STREAMON이 0을 반환할 수 있으므로, 이 반환값을 모든 대기 Request가 접수되었다는 뜻으로 해석하지 않습니다.

| 호출 경계 | 변환 전 결과 | Application에 전달되는 분류 |
| --- | --- | --- |
| S_FMT의 configure() | 음수 오류 | EINVAL |
| STREAMON의 start() 또는 제출 | -EACCES | EBUSY |
| QBUF의 제출 | -EACCES | EBUSY |
| STREAMON 또는 QBUF의 제출 | -EXDEV 또는 -EINVAL | 각각 EXDEV와 EINVAL로 유지 |
| QBUF의 addBuffer() | -EEXIST 등 addBuffer()가 반환한 음수 오류 | ENOMEM |

## 원인을 좁히는 코드 읽기 {#reader-guide}

먼저 Camera의 configure() 반환값과 실패 지점을 확인하세요. 다음으로 queueRequest()에서 처음 걸린 검사를 확인하세요. libcamera API를 직접 호출할 때 addBuffer()가 nullptr Stream을 거절하며 반환한 -EINVAL은 queueRequest()의 Stream 조회에 도달한 결과가 아닙니다. V4L2 호환 경로의 QBUF는 이 거절에 도달하기 전에 빈 Buffer 목록에 접근할 수 있으므로 같은 방식으로 해석하지 않습니다.

수정할 때는 새 configure()가 성공한 뒤 그 설정의 stream()으로 Buffer와 Request를 구성하는 흐름을 사용합니다. 세부 배경은 4장의 재검증, 6장의 부분 적용, 9장의 제출, 10장의 재사용 설명에서 확인하세요.

[직접 추가한 설정의 검증과 configure 재검증](stream-candidates-pipeline-limits-developers.md#dev-configure-revalidation) · [구성 실패 후의 잔존 설정](media-links-format-negotiation-developers.md#dev-state-after-configure-failure) · [선두 Request의 준비와 제출 Queue](request-queue-completion-developers.md#queue) · [즉시 거절과 접수 후 취소의 재제출 실패](request-cancel-reuse-developers.md#resubmit-failure) · [Request 재개를 허용하는 시점](request-queue-completion-vendors.md#validity)

[파일별 제어 권한과 공유 풀](v4l2-buffer-request-pool-developers.md)
