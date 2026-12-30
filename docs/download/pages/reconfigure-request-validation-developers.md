# 재설정 실패 후의 Request 유효성

검토용 문서

Request는 각 출력 경로(Stream)에 촬영용 버퍼를 연결합니다. 직전 설정을 A, 새로 시도할 설정을 B라고 하겠습니다. A 설정으로 촬영한 뒤 B 설정을 적용하다 실패해도 A의 Request가 검사를 통과할 수 있습니다. Request가 접수됐다는 결과만으로 A 설정과 객체를 계속 안전하게 사용할 수 있다고 판단하면 안 됩니다.

`Camera::configure()`는 핸들러의 적용이 성공한 뒤 활성 스트림 목록을 교체합니다. `queueRequest()`는 카메라 상태, 소속, Request 상태와 설정 목록, 버퍼를 확인한 뒤 각 버퍼의 스트림 포인터가 활성 목록에 있는지 검사합니다.

다음은 장치가 어떻게 응답할지 가정하고 Camera의 검사만 따라가는 예입니다. 실제 장치와 통신하는 핸들러 대신 시험용 핸들러가 B 설정에는 오류를, 그 뒤의 시작 요청에는 성공을 반환한다고 가정합니다. 이 예로 확인할 수 있는 것은 A의 Request가 검사에 통과할 수 있다는 점까지입니다. **실제 장치에 이전 Request를 다시 제출해 시험하지 마십시오.**

핸들러 단계에서 설정이 실패하면 A의 스트림이 목록에 남을 수 있습니다. 따라서 `stop()` 뒤 B의 `configure()`가 실패했더라도 `start()`에 다시 성공하고 A의 Request를 다시 준비해 제출하면 검사를 통과할 수 있습니다.

이 검사가 비교하는 것은 스트림 포인터입니다. 포인터가 같아도 크기와 포맷은 달라질 수 있고, 장치에는 이미 B의 일부가 적용됐을 수 있습니다. 이전 객체를 실장치에 다시 제출하지 마십시오.

안전하게 재개하려면 사용할 설정의 `configure()`가 0을 반환한 뒤 그 설정의 스트림으로 버퍼와 Request를 새로 준비하십시오. `start()`까지 성공한 다음에 제출하십시오.

[설정과 Request 객체의 참조와 수명 · Camera](https://ttolsun.github.io/libcamera-sdd/index.html#fig-objects) · [A의 Request가 만나는 검사 지점](#d1-fig-developers-validity)

[Request 처리와 복구](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html)

## 그대로 제출한다는 말의 조건

Camera의 `stop()`이 끝난 뒤 B의 `configure()`가 파이프라인 핸들러에서 실패했다고 가정합니다. 파이프라인 핸들러는 장치 종류별 설정과 촬영을 담당하며, A에서 성공했던 Camera는 이 실패 뒤에도 `Configured` 상태로 남습니다.

`Configured` 상태는 `start()`를 호출할 때 상태 검사를 통과할 수 있다는 뜻일 뿐, 시작에 성공하거나 A의 장치 설정이 보존된다는 뜻은 아닙니다. 아래의 제출 분석은 코드가 어떻게 판단하는지 읽기 위한 가정이며, 실장치에서 이전 객체를 재사용하라는 절차가 아닙니다.

## queueRequest의 선행 검사 순서

`queueRequest()`는 `activeStreams_`를 가장 먼저 확인하지 않습니다. 그러므로 앞선 검사에서 반환한 오류만으로 A의 스트림이 남았는지 판단할 수 없습니다.

모든 선행 검사를 통과해 0을 반환하더라도 핸들러 스레드에 Request를 전달했다는 뜻입니다. 이후 장치 제출에 실패하면 Request는 취소될 수 있습니다.

### <a id="d1-fig-developers-validity"></a>A의 Request가 만나는 검사 지점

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

## 실패 지점에 따른 상태 변화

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

## 호환 계층의 상태와 오류 변환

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

[직접 추가한 설정의 검증과 configure 재검증](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-developers.html#dev-configure-revalidation) · [구성 실패 후의 잔존 설정](https://ttolsun.github.io/libcamera-sdd/media-links-format-negotiation-developers.html#dev-state-after-configure-failure) · [선두 Request의 준비와 제출 큐](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html#queue) · [즉시 거절과 접수 후 취소의 재제출 실패](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html#resubmit-failure) · [Request 재개를 허용하는 시점](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html#validity)

[파일별 제어 권한과 공유 풀](https://ttolsun.github.io/libcamera-sdd/v4l2-buffer-request-pool-developers.html)

[GStreamer 재협상](https://ttolsun.github.io/libcamera-sdd/gstreamer-negotiation-developers.html)
