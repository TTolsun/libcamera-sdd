# 재설정 실패 후의 Request 유효성

검토용 문서

A 설정으로 촬영한 뒤 B 설정을 적용하다 실패했는데, A의 Request가 검사를 통과할 수 있습니다. 접수됐다는 결과만으로 A의 설정과 Object를 계속 안전하게 사용할 수 있다고 판단하면 안 됩니다.

<details open>
<summary>이 문서의 용어: Request, Stream, Pipeline Handler, Thread 외 19개</summary>

- **Request**: Request는 촬영에 쓸 Buffer와 Control 값을 담아 카메라 Queue에 제출하는 작업 단위입니다. Camera::queueRequest가 0을 반환해도 촬영 처리가 끝난 것은 아닙니다. 완료 결과는 따로 확인하세요.
- **Stream**: Stream은 카메라가 영상을 내보내는 출력 하나를 나타내는 Object입니다. Request는 이 출력에 사용할 Buffer와 Control 값을 담는 별도의 작업 단위입니다. 둘의 역할을 구분해 보세요.
- **Pipeline Handler**: 장치 종류마다 다른 처리를 맡는 담당자입니다. 예를 들어 \`uvcvideo\` Handler는 USB 비디오 Class 카메라를 맡습니다.
- **Thread**: Process 안에서 작업을 순서대로 실행하는 흐름입니다. 한 Process에 여러 개가 있을 수 있습니다.
- **EACCES**: Camera::queueRequest는 카메라가 Running 상태가 아니면 Request를 Queue에 넣지 않고 -EACCES를 반환합니다. 다만 연결이 끊겼는지를 상태보다 먼저 확인하므로, 연결이 끊긴 카메라에는 -ENODEV를 반환합니다.
- **EINVAL**: Function에 전달한 값이나 요청 내용이 올바르지 않을 때 이를 알리는 오류 이름이며, 반환값에는 음수 부호를 붙여 나타내기도 합니다.
- **UVC**: 웹캠 같은 영상 장치가 범용 직렬 버스 연결을 통해 컴퓨터와 통신하는 방법을 정한 표준입니다.
- **Format**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 흘려보낼 수 있습니다.
- **USB**: 컴퓨터와 주변 장치를 연결하여 데이터를 주고받고 전원을 공급할 수 있게 하는 표준 규격입니다.
- **LOG**: 심각도에 따라 Message를 기록하는 Macro이며, Fatal 심각도는 디버그 검사와 달리 NDEBUG 정의 여부와 관계없이 Process를 중단합니다.
- **ASSERT**: 조건이 거짓이면 Fatal 로그를 남기고 Process를 중단하는 디버그 검사 Macro이며, NDEBUG를 정의한 빌드에서는 조건을 평가하지 않습니다.
- **NDEBUG**: 정의하면 ASSERT의 디버그 검사를 비활성화하지만 LOG의 Fatal 중단 동작은 끄지 않는 빌드 Macro입니다.
- **Process**: 실행 중인 프로그램 하나입니다. 같은 프로그램을 두 번 실행하면 Process도 두 개가 됩니다.
- **QBUF**: V4L2에서 Buffer를 Queue에 넣도록 요청하는 동작입니다. 호환 계층은 Buffer를 Request에 담아 바로 제출하거나 시작 전까지 보관합니다.
- **S_FMT**: V4L2에서 영상 Format의 설정을 요청하는 동작이며, 호환 계층은 Format을 확인한 뒤 Camera의 configure()로 적용합니다.
- **STREAMON**: V4L2에서 영상 Stream의 시작을 요청하는 동작이며, 호환 계층은 Camera를 시작한 뒤 대기 중인 Request를 제출합니다.
- **EBUSY**: EBUSY는 현재 상태에서 Request를 처리할 수 없을 때 전달되는 오류입니다. Android 카메라 열기 경로에서는 카메라가 Available 상태가 아니거나 PipelineHandler가 카메라 획득에 실패했을 때 아래 계층에서 전달됩니다. V4L2 호환 계층에서는 예를 들어 Buffer 제어 권한이 없는 파일이 QBUF를 호출하거나, 더 높은 우선순위의 파일이 있는 상태에서 S_FMT을 호출하거나, Mapping이나 실행 상태가 남은 채 count 0의 REQBUFS를 호출할 때 받을 수 있습니다.
- **EXDEV**: 여기서는 Request를 만든 Camera와 Request를 제출받은 Camera가 다름을 나타내는 오류 코드입니다.
- **EEXIST**: 이미 존재하는 항목 때문에 작업을 거절할 때 쓰는 오류 코드입니다.
- **ENOMEM**: 필요한 Memory나 Buffer를 확보하지 못했음을 나타내는 오류 코드입니다.
- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **API**: 프로그램이 다른 Software의 기능을 정해진 방식으로 요청하고 사용할 수 있게 하는 접점입니다.
- **V4L2**: Linux에서 프로그램이 카메라 같은 영상 장치를 제어하고 영상 데이터를 주고받을 때 사용하는 Kernel Interface입니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

Camera::configure()는 Handler의 적용이 성공한 뒤에 활성 Stream 목록을 교체하므로, Handler 단계에서 실패하면 A의 Stream이 목록에 남을 수 있습니다. queueRequest()는 카메라 상태, 소속, Request 상태와 설정 목록, Buffer를 확인한 뒤 Buffer의 Stream Pointer가 활성 목록에 있는지 검사합니다. 따라서 stop() 뒤 B의 configure()가 실패했더라도, start()에 다시 성공하고 A의 Request를 재준비해 제출하면 검사를 통과할 수 있습니다. 이는 내부 검사의 한계를 보여 주는 대역 사례이므로 실제 장치에서 시도하지 마십시오. 같은 Stream Pointer는 크기나 Format이 바뀌었는지 알려 주지 않고 장치에는 B의 설정 일부가 이미 적용됐을 수 있으므로, 검사 통과를 안전한 사용으로 보면 안 됩니다. 안전하게 재개하려면 사용할 설정의 configure()가 0을 반환한 뒤 그 설정의 Stream으로 Buffer와 Request를 새로 준비하고, start()까지 성공한 다음에 제출해 주십시오.

[설정과 Request Object의 참조와 수명 · Camera](https://ttolsun.github.io/libcamera-sdd/index.html#fig-objects) · [A의 Request가 만나는 검사 지점](#d1-fig-developers-validity)

[Request 처리와 복구](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html)

## 그대로 제출한다는 말의 조건

Camera의 stop()이 끝난 뒤 B의 configure()가 Pipeline Handler에서 실패했다고 가정합니다. Pipeline Handler는 장치 종류별 설정과 촬영을 담당하며, A에서 성공했던 Camera는 이 실패 뒤에도 Configured 상태로 남습니다.

Configured 상태는 start() 호출의 상태 검사를 통과할 수 있다는 뜻일 뿐 시작 성공이나 A의 장치 설정 보존을 뜻하지 않습니다. 아래의 제출 분석은 코드의 판단을 읽기 위한 가정이며 실장치에서 이전 Object를 재사용하라는 절차가 아닙니다.

## queueRequest의 선행 검사 순서

queueRequest()는 activeStreams\_를 가장 먼저 확인하지 않습니다. 그러므로 앞선 검사에서 반환한 오류만으로 A의 Stream이 남았는지 판단할 수 없습니다.

모든 선행 검사를 통과해 0을 반환하더라도 Handler Thread에 Request를 전달했다는 뜻입니다. 이후 장치 제출에 실패하면 Request는 취소될 수 있습니다.

### <a id="d1-fig-developers-validity"></a>A의 Request가 만나는 검사 지점

A를 중지한 뒤 start() 없이 제출하면 연결된 Camera는 상태 검사에서 -EACCES를 반환합니다. start()가 성공했다고 가정해도 완료되거나 취소된 Request를 reuse() 없이 제출하면 Pending 검사에서 -EINVAL이 됩니다. reuse()와 Buffer 구성까지 마쳐 나머지 조건을 모두 갖추면, Handler 실패 뒤 activeStreams\_에 남은 A의 Stream 때문에 0을 반환하며 접수될 수 있습니다. 이 접수는 A의 Object가 유효하거나 안전하다는 보장이 아닙니다.

```mermaid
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
```

## 실패 지점에 따른 상태 변화

configure()는 상태 검사를 통과한 뒤 입력 설정의 Stream Pointer를 비우고 설정을 다시 검증합니다. 재검증 결과가 Adjusted여도 설정은 거절됩니다. 입력값이 조정되었을 수 있으므로 실패한 Object를 A의 정상 설정으로 간주하지 않습니다.

UVC는 setFormat()이 성공한 뒤 반환된 Format이 요청과 다르면 -EINVAL을 반환합니다. 이 Function에는 이전 Format으로 되돌리는 처리가 없습니다. UVC는 USB 영상 장치 규격이며, 이 경우 Camera가 보관한 A의 설정과 장치의 실제 Format이 다를 수 있습니다.

Handler가 성공했는데 Stream을 연결하지 않으면 LOG(Camera, Fatal)이 std::abort()까지 이어집니다. 코드 뒤에 적힌 목록 정리와 -EINVAL 반환은 이 실행에서 도달하지 않으며, ASSERT를 끄는 NDEBUG와 LOG(Fatal)은 같은 장치가 아닙니다.

| 실패 지점 | Camera 상태 | activeStreams\_ | 입력 설정과 결과 |
| --- | --- | --- | --- |
| 연결 또는 상태 검사 | 기존 상태 | 갱신 없음 | Pointer 초기화 전의 반환 |
| 재검증 | Acquired 또는 Configured | 갱신 없음 | Pointer 초기화와 값 조정 가능성 |
| Handler의 오류 | Acquired 또는 Configured | 갱신 없음 | 일부 값이나 Pointer 변경 가능성 |
| 성공 뒤 Stream 누락 | Process 종료 | 사후 관측 불가 | Fatal 로그 |

### configure 내부의 갱신 경계

```mermaid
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
```

## Object 차이와 설정 차이의 비교

A와 B가 다른 Stream Object라고 가정해도 B의 Handler가 실패하면 B Object가 activeStreams\_에 새로 등록되지는 않습니다. B가 성공한 경우와 실패한 경우를 나누어야 A의 Request가 거절되는 이유를 바르게 읽을 수 있습니다.

같은 Stream Pointer가 B에서 다시 연결되면 소속 검사는 설정 변경을 구별하지 못합니다. 예를 들어 UVC 성공 경로는 같은 stream\_ Object를 연결하지만, 이 사실은 A의 Buffer가 B의 크기와 Format에 맞는다는 증거가 아닙니다.

| 가정 | A의 Stream 조회 | 해석 한계 |
| --- | --- | --- |
| 다른 Object의 B 설정 성공 | -EINVAL | 앞선 검사를 통과해야 함 |
| 다른 Object의 B Handler 실패 | 통과 가능 | 이전 목록의 잔존 |
| 같은 Object의 B 설정 성공 | 통과 가능 | 크기와 Format 비교 없음 |
| 같은 Object의 B Handler 실패 | 통과 가능 | 실제 장치 설정의 불확실성 |

## 호환 계층의 상태와 오류 변환

V4L2Camera의 configure()는 Camera를 호출하기 전에 내부 config\_를 새 값으로 바꾸며, 호출이 실패해도 config\_를 이전 값으로 복원하지 않습니다. UVC Handler가 실패하면 내부 설정의 Stream이 nullptr일 수 있습니다. 이전 Buffer가 할당된 상태에서 QBUF를 호출하면 qbuf()가 addBuffer()로 검사하기 전에 빈 Buffer 목록의 범위 밖을 읽어 Process가 비정상 종료할 수 있습니다. S_FMT이 실패하면 새 설정이 성공하고 Buffer를 다시 할당하기 전까지 QBUF를 호출하지 않아야 하며, 이 반례는 시험 대역에서만 확인합니다.

V4L2CameraProxy는 S_FMT에서 vcam\_의 configure() 오류를 모두 -EINVAL로 바꾸고 최종적으로 errno를 EINVAL로 설정합니다. 앞선 획득이나 Format 확인의 오류는 다른 경로이므로 모든 S_FMT의 EINVAL을 같은 원인으로 분류하지 않습니다.

streamOn()에서는 start() 성공 뒤 대기 Request 제출이 중간에 실패해도 실행 표시가 남습니다. 다음 STREAMON이 0을 반환할 수 있으므로, 이 반환값을 모든 대기 Request가 접수되었다는 뜻으로 해석하지 않습니다.

| 호출 경계 | 변환 전 결과 | Application에 전달되는 분류 |
| --- | --- | --- |
| S_FMT의 configure() | 음수 오류 | EINVAL |
| STREAMON의 start() 또는 제출 | -EACCES | EBUSY |
| QBUF의 제출 | -EACCES | EBUSY |
| STREAMON 또는 QBUF의 제출 | -EXDEV 또는 -EINVAL | 각각 EXDEV와 EINVAL로 유지 |
| QBUF의 addBuffer() | -EEXIST 등 addBuffer()가 반환한 음수 오류 | ENOMEM |

## 원인을 좁히는 코드 읽기

먼저 Camera의 configure() 반환값과 실패 지점을 확인하세요. 다음으로 queueRequest()에서 처음 걸린 검사를 확인하세요. libcamera API를 직접 호출할 때 addBuffer()가 nullptr Stream을 거절하며 반환한 -EINVAL은 queueRequest()의 Stream 조회에 도달한 결과가 아닙니다. V4L2 호환 경로의 QBUF는 이 거절에 도달하기 전에 빈 Buffer 목록에 접근할 수 있으므로 같은 방식으로 해석하지 않습니다.

수정할 때는 새 configure()가 성공한 뒤 그 설정의 stream()으로 Buffer와 Request를 구성하는 흐름을 사용합니다. 세부 배경은 4장의 재검증, 6장의 부분 적용, 9장의 제출, 10장의 재사용 설명에서 확인하세요.

[직접 추가한 설정의 검증과 configure 재검증](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-developers.html#dev-configure-revalidation) · [구성 실패 후의 잔존 설정](https://ttolsun.github.io/libcamera-sdd/media-links-format-negotiation-developers.html#dev-state-after-configure-failure) · [선두 Request의 준비와 제출 Queue](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html#queue) · [즉시 거절과 접수 후 취소의 재제출 실패](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html#resubmit-failure) · [Request 재개를 허용하는 시점](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html#validity)

[파일별 제어 권한과 공유 풀](https://ttolsun.github.io/libcamera-sdd/v4l2-buffer-request-pool-developers.html)
