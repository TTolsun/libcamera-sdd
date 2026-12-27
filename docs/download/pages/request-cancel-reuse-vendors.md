# 중지 뒤 Request 회수와 반복 재시작의 합격 판정

검토용 문서

중지 호출이 반환됐다는 사실만으로는 모든 Request를 곧바로 다시 쓸 수 있다고 판단하기 어렵습니다. 이 장에서는 Request의 통지, Buffer에 남은 Fence, 이전 촬영에서 늦게 이어지는 처리를 따로 확인해야 하는 이유를 살펴봅니다.

<details open>
<summary>이 문서의 용어: Buffer, UVC, Request, libcamera 외 1개</summary>

- **Buffer**: 데이터를 담아 두는 Memory 영역입니다. 영상 전체가 항상 하나의 Buffer에 담긴다고 가정하지 말고, 용도와 Format에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.
- **UVC**: 웹캠 같은 영상 장치가 범용 직렬 버스 연결을 통해 컴퓨터와 통신하는 방법을 정한 표준입니다.
- **Request**: Request는 촬영에 쓸 Buffer와 Control 값을 담아 카메라 Queue에 제출하는 작업 단위입니다. Camera::queueRequest가 0을 반환해도 촬영 처리가 끝난 것은 아닙니다. 완료 결과는 따로 확인하세요.
- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **Thread**: Process 안에서 작업을 순서대로 실행하는 흐름입니다. 한 Process에 여러 개가 있을 수 있습니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

**중지할 때 세 Request가 모두 취소되어 돌아와도 왜 한 Request만 다시 시작한 뒤 또 취소될 수 있을까요?**

[UVC의 한 Frame Request와 완료 · Request](https://ttolsun.github.io/libcamera-sdd/index.html#fig-frame) · [세 Request의 회수 결과 차이](#d1-fig-vendors-stop)

## 즉시 재시작의 예상과 관찰 결과

한 카메라에서 Request A와 B는 장치에 들어가 있고, Request C는 Buffer를 써도 된다는 신호인 Fence를 기다린다고 가정해 보겠습니다. 사용자는 중지를 누른 직후 다시 시작을 누르고, 제품은 돌려받은 Request를 그대로 재사용합니다.

세 Request가 모두 돌아왔으니 같은 상태라고 예상하기 쉽습니다. 그러나 취소 통지는 Request 처리가 끝났다는 뜻이며, 다시 제출할 준비가 끝났다는 뜻은 아닙니다.

| 확인 대상 | 흔한 예상 | 실제 판단 기준 |
| --- | --- | --- |
| 중지 호출의 반환 | 장치 정지 성공 | 장치 오류 기록의 별도 확인 |
| 취소 통지 | 즉시 재사용 가능 | Request 초기화와 Fence 회수의 확인 |
| 다시 시작 | 이전 Request의 자동 복귀 | 제품의 명시적인 재제출 |

## 중지 직후의 회수 누락 판정

Request를 회수했는지 판단할 때는 제출에 성공한 Request마다 완료 통지인 requestCompleted가 한 번씩 왔는지 확인하는 것이 좋습니다. 누락과 중복을 구분하려면 접수 건수와 통지 건수뿐 아니라 제품이 붙인 Request 식별값도 하나씩 대조해야 합니다.

queueRequest Function이 즉시 오류를 반환하면 해당 Request는 접수되지 않습니다. 따라서 이 Request는 완료 통지를 기다리는 목록에서 빼야 합니다. 반면 queueRequest가 0을 반환한 Request는 이후 장치 등록에 실패하더라도 취소 통지를 확인할 대상으로 남깁니다.

### <a id="d1-fig-vendors-stop"></a>세 Request의 회수 결과 차이

셋째 Request의 Buffer에 연결된 Fence에 아직 신호가 오지 않았다고 가정해 보겠습니다. Buffer의 사용 가능 여부를 알리는 이 Fence는 Request를 초기화해도 사라지지 않습니다. Buffer 연결을 유지한 채 다시 제출하면 남은 Fence를 또 기다리고, 준비 제한 시간 안에 신호가 오지 않으면 다시 취소됩니다. 따라서 통지 회수와 Fence 회수를 별도의 합격 항목으로 두어야 합니다.

```mermaid
flowchart TB
  v1["중지 전 · 서로 다른 대기 위치 · A와 B는 장치에 있고 C는 Fence를 기다립니다."]
  v2["장치 정지 · A와 B의 취소 회수 · 장치에 있던 Buffer가 취소 상태로 처리되고 두 Request의 통지가 전달됩니다."]
  v1 --> v2
  v3["대기 정리 · C의 취소 회수 · 장치에 넣지 않은 C도 취소 통지를 받지만 Buffer의 Fence는 남습니다."]
  v2 --> v3
  v4["회수 판정 · 통지와 Fence의 분리 확인 · 세 통지를 확인하고 C의 Fence를 회수한 뒤, 앞선 Buffer 사용이 끝났는지도 확인해야 재사용할 수 있습니다."]
  v3 --> v4
```

## 늦은 후속 처리가 섞이는 반복 재시작

제품이 완료 통지의 후속 작업을 자체 작업 Queue에 넘기는 구조라면, 이전 촬영의 작업이 다시 시작한 뒤에 실행될 수 있습니다. 이때 카메라는 실행 중이므로 올바르게 초기화된 이전 Request가 새 촬영에 접수될 수 있습니다.

중지 뒤 순번은 0으로 돌아가므로 순번만으로 촬영 회차를 구분하면 안 됩니다. 제품이 시작할 때마다 회차 번호를 정하고, Request를 제출할 때의 회차를 그 Request와 함께 보관하는 정책을 검토해 보세요. 후속 작업은 재제출 직전에 보관한 회차를 현재 값과 비교하고, 다르면 재제출하지 않습니다. 늦은 작업이 실행될 때 회차를 새로 기록하면 이전 Request를 가려낼 수 없습니다.

### 이전 회차 작업의 두 가지 처리

```mermaid
flowchart TB
  v1["중지 중 · 후속 작업의 보관 · 완료 통지를 받은 제품이 Request의 재제출 작업을 자체 Queue에 둡니다."]
  v2["재시작 · 새 촬영 회차의 시작 · 카메라가 다시 실행 중 상태가 됩니다."]
  v1 --> v2
  v3["회차 없음 · 이전 작업의 재제출 · 다른 접수 조건을 만족하면 이전 Request가 새 촬영에 섞일 수 있습니다."]
  v2 --> v3
  v4["회차 확인 · 이전 작업의 폐기 · 제품이 회차 불일치를 확인하고 재제출 없이 자원을 회수합니다."]
  v2 --> v4
```

## 적용을 보류할 관찰 조건

아래 조건 가운데 하나라도 관찰되면 반복 재시작의 합격 판정을 보류하는 것이 좋습니다. 이는 제품의 인수 기준에 관한 제안이며 libcamera가 모든 항목을 자동으로 검사한다는 뜻은 아닙니다.

특히 UVC의 stopDevice Function은 장치 정지의 실패를 호출자에게 전달하지 않습니다. 중지 반환값이 0이라는 기록만으로 장치 정지가 정상이라고 확정하지 마세요. 카메라 분리 뒤처럼 실행 중이 아닌 상태에서 0이 반환되었다면 중지 작업 없이 호출이 끝났을 수도 있습니다.

| 관찰 조건 | 위험 | 보류를 풀 근거 |
| --- | --- | --- |
| 접수 Request의 통지 누락 | 자원의 회수 누락 | Request별 통지의 대조 |
| 장치 정지 실패 로그 | 불완전한 장치 상태 | 원인 수정과 반복 시험 |
| 미회수 Fence | 반복 대기와 재취소 | Buffer별 회수 기록 |
| 이전 회차의 재제출 | 촬영 결과의 혼입 | 회차별 폐기 확인 |
| 분리 뒤 0 반환만 확보 | 미회수 Request의 간과 | 분리 상황의 별도 회수 확인 |

## 반복 시험의 조건과 남길 기록

중지 시점은 Request가 장치에 있는 경우, Fence를 기다리는 경우, 완료 후속 작업이 남은 경우로 나누어 시험해 보세요. 장치 등록 실패와 정지 실패는 제품의 시험 장치로 주입할 수 있는 범위를 먼저 정해야 합니다.

반복 횟수와 최대 회수 시간은 이 소스가 정하지 않으므로 고객사의 사용 방식에 맞춰 합의하세요. 시험하지 못한 시점은 통과가 아니라 미확인으로 남깁니다.

| 기록 항목 | 남길 값 | 합격 판단 |
| --- | --- | --- |
| 촬영 회차 | 시작과 중지의 순서 | 회차별 Request의 분리 |
| 접수 결과 | Request 식별값과 반환값 | 접수 대상의 확정 |
| 완료 통지 | Request 상태와 도착 시각 | 누락과 중복의 부재 |
| Fence 회수 | Buffer별 회수 여부 | 남은 Fence의 처리 확인 |
| 장치 상태 | 정지와 시작의 오류 로그 | 오류의 원인 확인 |

## 도입 전에 확정할 회수 계약

중지 버튼의 성공 기준에는 접수한 Request의 통지, Fence 처리, 이전 회차 작업의 차단을 각각 적어 두는 것이 좋습니다. 어느 구성 요소가 Timeout을 감시하고 누락을 보고할지도 제품에서 정해야 합니다.

공개 코드의 흐름을 확인한 것만으로 대상 장치의 반복 재시작을 보증할 수는 없습니다. 실제 장치와 제품의 Thread 구성에서 얻은 기록을 근거로 적용 여부를 결정하세요.

[인수 판단에 필요한 실제 장치 기록](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-vendors.html#vendor-acceptance-values) · [남은 Fence의 회수와 재등록 조건](https://ttolsun.github.io/libcamera-sdd/fence-ownership-vendors.html#vendor-recovery) · [용량과 통지 순서의 시험 판정](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html#acceptance) · [장치 Request와 대기 Request의 취소 책임](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html#stop)
