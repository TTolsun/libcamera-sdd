# ISP 통계·매개변수와 Request 완료의 합류

검토용 문서

화면에 쓸 영상은 이미 도착했는데, 앱은 촬영 한 건을 나타내는 Request의 완료를 아직 기다립니다. RkISP1의 정상 비RAW 경로에서는 영상 버퍼가 끝나는 것만으로 Request가 완료되지 않습니다.

영상 처리 장치 ISP의 매개변수 버퍼도 돌아와야 합니다. 통계에 이어 영상 알고리즘 모듈 IPA의 메타데이터 처리도 끝나야 합니다. 이 세 조건을 한 Request에서 확인하면 앱은 영상 버퍼의 완료와 촬영 전체의 완료를 구분할 수 있습니다. 어느 조건이 마지막에 채워지는지는 콜백의 도착 순서에 따라 달라집니다.

[설정과 Request 객체의 참조와 수명](https://ttolsun.github.io/libcamera-sdd/index.html#fig-objects) · [비RAW Request 한 건의 처리 경로](#d1-fig-developers-parameter-to-metadata)

## 영상 버퍼가 끝나도 Request가 남는 이유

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

### <a id="d1-fig-developers-parameter-to-metadata"></a>비RAW Request 한 건의 처리 경로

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

세 조건이 모두 모였는데도 앱에 통지가 없다면 같은 카메라의 선두 Request를 확인합니다. 완료 신호는 순서대로 나가므로 앞선 한 건이 뒤의 통지를 막을 수 있습니다. RkISP1의 장치 제출 한도 4개가 차면 추가 제출도 멈춥니다. IPA 무응답에 따른 지연은 코드에서 추론한 가능성이며 실장치 재현 결과는 아닙니다. · [선두 Request가 통지를 막는 이유](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html#order)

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

[공급사 IPA의 결과 반환 의무와 완료 확인](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-vendors.html#vendor-ipa-results) · [Request 제출과 완료](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html) · [Request 취소와 재사용](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html) · [IPA 선택과 격리](https://ttolsun.github.io/libcamera-sdd/ipa-loading-isolation-developers.html) · [제어 적용 지연](https://ttolsun.github.io/libcamera-sdd/frame-control-history-developers.html)

[자동 노출 값 결정](https://ttolsun.github.io/libcamera-sdd/auto-exposure-isp-features-developers.html)
