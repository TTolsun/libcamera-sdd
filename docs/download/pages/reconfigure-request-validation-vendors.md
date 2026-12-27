# 설정 전환 실패 뒤의 복구 시험 기준

검토용 문서

설정 B로 전환하지 못했더라도 미리보기 A의 장치 설정과 Request가 그대로 유효하다고 볼 수는 없습니다. 제품은 새 configure()가 0을 반환하고 새 Stream, Buffer, Request를 준비하기 전까지 촬영 재개를 보류하는 기준을 두는 것이 안전합니다.

<details open>
<summary>이 문서의 용어: Stream, Request, Format, Process 외 5개</summary>

- **Stream**: Stream은 카메라가 영상을 내보내는 출력 하나를 나타내는 Object입니다. Request는 이 출력에 사용할 Buffer와 Control 값을 담는 별도의 작업 단위이므로 둘을 구분해 보세요.
- **Request**: Request는 촬영에 쓸 Buffer와 Control 값을 담아 카메라 Queue에 넣는 작업 단위입니다. Camera::queueRequest가 0을 반환해도 실제 처리가 끝났다는 뜻은 아니므로, 완료 결과는 따로 확인하세요.
- **Format**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 흘려보낼 수 있습니다.
- **Process**: 실행 중인 프로그램 하나입니다. 같은 프로그램을 두 번 실행하면 Process도 두 개가 됩니다.
- **EACCES**: Camera::queueRequest는 카메라가 Running 상태가 아니면 Request를 Queue에 넣지 않고 -EACCES를 반환합니다. 다만 연결이 끊겼는지를 상태보다 먼저 확인하므로, 연결이 끊긴 카메라에는 -ENODEV를 반환합니다.
- **ENODEV**: Camera::queueRequest에서 -ENODEV는 카메라 연결이 끊어졌을 때 반환되는 오류입니다. 연결 상태를 Running 상태보다 먼저 확인하므로, 이 오류를 받았다면 먼저 카메라 연결을 살펴보세요.
- **V4L2**: Linux에서 프로그램이 카메라 같은 영상 장치를 제어하고 영상 데이터를 주고받을 때 사용하는 Kernel Interface입니다.
- **EINVAL**: Function에 전달한 값이나 요청 내용이 올바르지 않을 때 이를 알리는 오류 이름이며, 반환값에는 음수 부호를 붙여 나타내기도 합니다.
- **ID**: 여러 대상 가운데 특정한 하나를 구별하기 위해 붙이는 이름이나 번호입니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

**미리보기 A를 중지하고 B로 전환하다 실패한 제품은 언제 다시 Request를 제출해도 될까요?**

[설정과 Request Object의 참조와 수명 · Camera](https://ttolsun.github.io/libcamera-sdd/index.html#fig-objects) · [전환 실패 뒤의 제품 복구 분기](#d1-fig-vendors-validity)

## 실패 화면 뒤에 남는 판단

사용자가 미리보기 A를 멈추고 설정 B를 선택했는데 전환이 실패했다고 가정합니다. 화면을 A로 되돌리면 된다고 생각하기 쉽지만, 실패 반환은 장치가 A 설정으로 돌아갔다는 뜻이 아닙니다.

공개 계약에서 Stream의 유효 기간은 다음 configure() 또는 release() 호출까지이며, 성공한 호출로 한정하지 않습니다. 따라서 실패한 뒤에도 A의 Stream과 Request를 계속 사용할 수 있다고 약속해서는 안 됩니다. 여기서 Stream은 영상 출력 흐름을, Request는 Buffer와 설정을 묶어 촬영을 요청하는 Object를 뜻합니다.

## Request 재개를 허용하는 시점

제품의 재개 조건은 이전 Request가 거절되는지가 아니라 새 설정이 확정되었는지로 정하시기 바랍니다. 내부 검사를 통과할 수 있는 이전 Object가 있더라도 크기와 Format, 장치 상태까지 맞는다는 증거는 아닙니다.

### <a id="d1-fig-vendors-validity"></a>전환 실패 뒤의 제품 복구 분기

제품은 A 복귀와 B 재시도 가운데 복구할 설정을 먼저 정해야 합니다. Camera가 연결되어 있고 A의 중지가 끝났다는 전제에서, 어느 쪽이든 새 configure()가 0을 반환하고 그 결과로 Stream, Buffer, Request를 다시 준비한 뒤에 시작하기를 권합니다. Request는 start()도 0을 반환한 뒤에만 제출합니다. 결과 영상은 선택한 설정의 크기와 Format에 대조합니다. 이는 Library가 모두 강제하는 동작이 아니라 제품 정책 제안입니다.

```mermaid
flowchart TB
  v1["중지 · A 촬영 종료 · stop()의 반환값과 이전 Request의 회수 결과를 확인합니다."]
  v2["전환 · B 적용 실패 · configure()의 오류를 기록하고 촬영 재개를 보류합니다."]
  v1 --> v2
  v3["성공 · 새 Object 준비 · A 또는 B 가운데 선택한 설정의 configure()가 0이면 그 결과의 Stream으로 Buffer와 Request를 준비하고, start()가 0을 반환한 뒤 제출합니다."]
  v2 --> v3
  v4["실패 · 촬영 중단 유지 · 선택한 설정의 configure()나 그 뒤의 start()가 실패하면 제출하지 않고 장애 대응 절차로 넘깁니다."]
  v2 --> v4
```

## 합격 조건과 즉시 중단 조건

configure()가 0을 반환한 것만으로는 합격을 정하지 않습니다. 새 Request의 완료 상태와 결과 영상의 크기 및 Format까지 확인해야 합니다.

내부에서 Fatal 로그가 발생하면 Process가 종료되므로 오류 값을 받아 복구하는 사례로 분류하지 않습니다. Fatal은 계속 실행할 수 없다고 판단한 치명적 오류를 뜻합니다.

| 관찰 조건 | 시험 판정 | 후속 조치 |
| --- | --- | --- |
| 새 설정 성공과 새 Request의 정상 완료 | 합격 후보 | 크기와 Format의 대조 |
| 설정 재시도 실패 | 중단 | Request 제출 보류와 원인 기록 |
| 새 configure() 성공 전의 시작 또는 제출 | 불합격 | 제품 상태 제어의 수정 |
| Process 종료 | 중단 | 로그와 backtrace의 보존 |
| 결과 크기나 Format의 불일치 | 불합격 | 장치 설정의 재조회 |

## 실장치를 보호하는 시험 진행

설정 실패를 유도하는 시험과 이전 Request의 오용 시험을 분리하시기 바랍니다. 실장치에서는 이전 Buffer나 Request를 다시 제출하지 않으며, 이 반례는 Hardware에 도달하지 않는 시험 대역에서 확인합니다.

재검증 거절과 장치 적용 실패는 아래 그림의 순서로 시험합니다. 상태 거절은 A를 중지하기 전에 configure()를 호출하는 별도 시험이며, -EACCES를 확인한 뒤 A를 중지하고 마칩니다. 장치 분리도 별도 시험으로 두고, configure()의 -ENODEV를 확인하면 같은 Camera로 재설정을 시도하지 않고 중단으로 판정합니다. 첫 설정의 장치 적용 실패와 성공 이력이 있는 Camera의 재설정 실패도 따로 확인하며, 실패 주입 방법과 장치 보호 조건은 대상 제품에서 먼저 승인합니다.

### 보호 조건을 갖춘 시험의 진행

```mermaid
flowchart TB
  v1["준비 · 중단 조건 확정 · 장치 보호 조건과 기록 항목을 정한 뒤 시험을 시작합니다."]
  v2["기준 · A 정상 촬영 · A의 Request 완료와 영상 Format을 기준값으로 남깁니다."]
  v1 --> v2
  v3["실패 · B 전환 실패 유도 · A를 중지하고 선택한 실패 지점 하나를 적용한 뒤 반환값을 확인합니다."]
  v2 --> v3
  v4["복구 · 새 설정 적용 · configure()가 0일 때만 새 Object를 준비하고, start()가 0을 반환한 뒤 새 Request를 제출합니다."]
  v3 --> v4
  v5["확인 · 새 촬영 판정 · 새 Request의 완료 상태와 영상 크기 및 Format을 대조합니다."]
  v4 --> v5
```

## 시도별 식별값과 관측 결과

시험 한 번마다 제품이 정한 회차 번호를 붙여 전환 전 촬영과 복구 뒤 촬영을 구분합니다. Stream 주소가 같거나 다르다는 관측은 남길 수 있지만 주소만으로 설정의 동일성을 판정하지 않습니다.

V4L2 호환 경로를 사용하면 Application이 받은 errno와 변환 전 로그를 함께 보관합니다. errno는 실패한 호출의 원인 분류를 전달하는 값이며, 설정 요청에서는 서로 다른 원인이 EINVAL로 합쳐질 수 있습니다.

| 기록 대상 | 식별값 | 결과 |
| --- | --- | --- |
| 시험 시도 | 회차 번호와 Camera ID | 실패 지점 |
| 설정 호출 | A 또는 B와 요청한 Format | 원래 반환값 |
| 호환 계층 호출 | 호출 이름 | errno와 변환 전 로그 |
| Stream | 관측한 주소 | 설정 크기와 Format |
| Request | cookie와 회차 번호 | 반환값과 완료 상태 |
| 장치 | 다시 조회한 설정 | A, B 또는 기타 상태 |

## 제품 인수 전에 확정할 약속

고객사는 전환 실패 중에 보일 화면, 재시도 횟수, 촬영을 중단할 조건을 제품 계약으로 정하시기 바랍니다. release()와 재획득 또는 장치 재시작이 복구를 보장한다고 미리 가정하지 말고 대상 장치에서 확인해야 합니다.

설정 재검증은 4장, 부분 적용 상태는 6장, Request 제출은 9장, 중지와 재사용은 10장의 내용을 기준으로 함께 확인합니다.

[영상 조합의 설정 단계와 확인 순서](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-vendors.html#vendor-basics) · [설정 실패 후 재시도 조건과 시험 범위](https://ttolsun.github.io/libcamera-sdd/media-links-format-negotiation-vendors.html#vendor-retry-and-test-trust) · [용량과 통지 순서의 시험 판정](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html#acceptance) · [늦은 후속 처리가 섞이는 반복 재시작](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-vendors.html#repeat-verdict) · [queueRequest의 선행 검사 순서](https://ttolsun.github.io/libcamera-sdd/reconfigure-request-validation-developers.html#validity)
