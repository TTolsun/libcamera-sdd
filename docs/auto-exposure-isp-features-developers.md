# 자동 노출 값의 결정과 전환

자동 촬영 중에 노출 시간만 고정했는데도 화면 밝기가 달라질 수 있습니다. RkISP1에서 AGC는 영상 통계를 바탕으로 노출 시간과 아날로그 게인 중 자동으로 설정된 항목을 계산합니다. 노출 시간은 센서가 빛을 모으는 시간이고, 아날로그 게인은 센서 신호를 증폭하는 배율입니다.

RkISP1의 자동 노출 제어 알고리즘인 AGC는 여러 요청에 걸친 자동 계산값을 `activeState`에 보관하고, `prepare`는 이번 촬영에 쓸 값을 요청별 기록인 `frameContext`에 정합니다. 이후 `processStats`가 영상 통계로 다음 자동 값을 계산해도 이미 준비된 요청의 값은 바뀌지 않으며, 새 값은 이후에 실행되는 `prepare`에서 사용할 수 있습니다. 다만 요청별 기록에 값이 정해졌다는 사실만으로 그 값이 센서에 적용된 프레임까지 확인할 수는 없습니다.

`ExposureTimeMode`만 `Manual`로 바꾸고 `AnalogueGainMode`를 `Auto`로 두면 AGC가 계속 게인을 조절합니다. 한 Request를 따라가며 앱이 지정한 값과 AGC가 계산한 값이 각각 언제 쓰이는지 살펴보겠습니다. 수동 노출 시간은 라인 수로 바꾼 뒤 프레임 시간 범위로 제한됩니다. 자동 계산은 AGC가 켜진 비RAW 촬영에서 유효한 통계가 들어왔을 때의 동작입니다. AE나 히스토그램 통계가 빠지면 이전 값을 유지하고, 통계 버퍼가 취소되면 `processStats` 호출 자체가 없습니다.

[설정과 Request 객체의 참조와 수명](index.md#fig-objects) · [노출값의 생성과 사용 시점](#fig-developers-request-value-path)
{: .chapter-route}

## 한 Request의 값 경로 {#request-value-path}

AGC는 AE 평균과 히스토그램, DelayedControls에서 얻은 센서 노출·게인, Request의 제어를 입력으로 받습니다. 비RAW 처리에서 queueRequestDevice는 한 Request에 대해 `queueRequest`와 computeParams를 차례로 호출합니다. 따라서 이번 프레임의 노출·게인은 통계가 도착하기 전에 prepare에서 정해집니다.

processStats가 새로 계산한 자동 값은 activeState에 저장됩니다. 같은 호출의 setControls는 새 값이 아니라 해당 frameContext에 이미 정해 둔 값을 보냅니다. Request를 여러 개 미리 넣었다면 먼저 준비된 Request에는 새 계산이 반영되지 않습니다.

AGC가 활성인 비RAW 구성에서 유효한 통계가 도착한 경우입니다.

### 노출값의 생성과 사용 시점 {#fig-developers-request-value-path}

~~~mermaid
flowchart TB
  v1["접수 · 제어 상태 기록 · queueRequest가 모드와 수동 값을 반영합니다."]
  v2["준비 · 이번 값 확정 · prepare가 자동 항목을 activeState의 자동 값으로 채웁니다."]
  v1 --> v2
  v3["통계 · 자동 상태 갱신 · processStats가 다음 값을 계산하고 이번 값을 메타데이터와 센서 제어로 보냅니다."]
  v2 --> v3
  v4["이후 · 갱신 값 사용 · 뒤에 실행되는 prepare가 새 자동 값을 읽습니다."]
  v3 --> v4
~~~

## helper와 tuning의 전제 {#helper-tuning-conditions}

`CameraSensorHelper`는 센서의 게인 코드를 실제 배율로 바꾸고, 출력할 때 배율을 다시 코드로 바꿉니다. RkISP1 IPA는 helper를 만들지 못하면 초기화에서 `-ENODEV`를 반환합니다. libipa에 helper가 없을 때의 AgcMSV 분기가 있어도 이 초기화에서는 도달하지 않습니다. helper는 있고 노출 여유 값만 없으면 경고를 남기고 4라인을 사용합니다.

튜닝 파일을 열거나 해석하지 못하거나, version이 1이 아니거나, algorithms 항목이 없으면 초기화에 실패합니다. 측광 모드를 하나도 읽지 못하면 matrix 가중치를 기본으로 씁니다. 이 장의 설명은 tuning에서 AGC가 활성인 구성을 전제하며, AGC가 빠지거나 꺼진 구성의 동작은 다루지 않습니다.

## 모드 지정과 수동 값 수용 {#mode-manual-values}

AgcAlgorithm의 `queueRequest`는 AeEnable을 직접 읽지 않습니다. 그 전에 `Camera::patchControlList`가 AeEnable을 ExposureTimeMode와 AnalogueGainMode로 바꿉니다. 카메라가 광고하는 모드에만 채우며, 같은 Request에 직접 지정한 모드가 있으면 그 모드를 유지합니다.

ExposureTime과 AnalogueGain은 해당 항목이 Manual일 때만 저장됩니다. 모드 전환과 값을 같은 Request에 넣으면 그 값을 바로 씁니다. Auto 상태에서 보낸 값은 무시되고 나중을 위해 보관되지도 않습니다. 수동 노출 시간은 라인 수로 바뀐 뒤 프레임 시간 범위에 맞게 제한됩니다.

## 한쪽 수동의 결정 주체 {#partial-manual-ownership}

노출과 게인의 모드는 서로 독립입니다. 통계를 처리할 때 AGC는 수동인 항목의 상한과 하한을 같은 값으로 두고, 자동인 항목만 센서나 프레임 시간의 범위에서 정합니다.

그래서 노출 시간을 고정해도 장면이 변하면 게인이 따라 움직일 수 있습니다. 밝기를 정하는 두 값을 모두 앱이 정해야 한다면 두 모드를 함께 Manual로 지정합니다.

| 모드 조합 | 노출 시간 | 아날로그 게인 |
| --- | --- | --- |
| 둘 다 Auto | AGC | AGC |
| 노출만 Manual | 앱의 수동 상태 | AGC |
| 게인만 Manual | AGC | 앱의 수동 상태 |
| 둘 다 Manual | 앱의 수동 상태 | 앱의 수동 상태 |

## 초기값과 값 없는 전환 {#manual-switch-values}

수동 상태의 초기값은 노출이 센서 기본값이고 게인이 센서 최소 배율입니다. 광고되는 AnalogueGain 기본값과 같다고 가정하면 안 됩니다. 자동을 허용하지 않는 구성은 이 초기값에서 수동으로 시작합니다.

Auto에서 Manual로 바꾸면서 값을 주지 않으면 전환 플래그가 기록되고, prepare가 그 시점의 자동 값을 수동 값으로 복사합니다. 첫 Request에서 전환했고 아직 통계를 처리하지 않았다면 복사되는 값도 초기값입니다. 앱이 마지막으로 받은 메타데이터와 같다는 보장은 없습니다.

자동 상태에서 수동 값을 넣지 않고 모드만 바꾸는 비RAW Request입니다.

### 값 없는 수동 전환의 값 복사 {#fig-developers-manual-switch-values}

~~~mermaid
flowchart TB
  v1["접수 · 전환 플래그 기록 · queueRequest가 값이 없는 전환임을 frameContext에 남깁니다."]
  v2["준비 · 자동 값 복사 · prepare가 현재 자동 값을 수동 상태와 이번 프레임에 씁니다."]
  v1 --> v2
  v3["후속 · 수동 값 유지 · 다음 Request는 새 값을 주기 전까지 복사된 값을 씁니다."]
  v2 --> v3
~~~

## 자동 복귀의 시작값 {#return-to-auto}

Manual에서 Auto로 돌아갈 때 수동 값을 자동 상태로 복사하는 코드는 없습니다. prepare는 activeState에 있는 자동 값을 읽습니다. 이 값은 수동 제한 아래에서 통계를 처리하며 갱신됩니다.

수동 구간의 통계가 아직 처리되지 않았다면 마지막 수동 값에서 시작한다는 제어 계약이 성립하지 않을 수 있습니다. IPA의 stop은 frameContext만 지우므로, 다시 configure하지 않고 재시작하면 activeState의 모드와 값이 남습니다. 첫 Request라고 해서 항상 초기값인 것은 아닙니다.

수동으로 촬영하던 비RAW 세션이 Auto를 지정하는 경우입니다.

### 자동 복귀 때의 상태 의존 {#fig-developers-return-to-auto}

~~~mermaid
flowchart TB
  v1["수동 · 통계 처리 확인 · 수동 제한 아래 유효 통계를 처리하면 자동 값이 갱신되고, 처리하지 않으면 이전 값이 유지됩니다."]
  v2["접수 · 자동 모드 기록 · queueRequest는 수동 값을 자동 상태로 옮기지 않습니다."]
  v1 --> v2
  v3["준비 · 저장된 값 사용 · prepare가 그때까지 갱신된 자동 값을 씁니다."]
  v2 --> v3
~~~

## 제어 계약과 구현의 차이 {#control-contract-gaps}

제어 정의는 앱이 기대할 의미를 설명하고, RkISP1의 실제 동작은 AGC 코드가 정합니다. 두 설명이 갈리는 지점은 제품 시험에서 따로 확인해야 합니다.

AgcAlgorithm은 수동 게인을 범위 제한하거나 센서 코드 단위로 맞추지 않은 채 frameContext에 둡니다. 센서에는 helper가 변환한 코드가 전달되므로 요청한 배율과 센서 배율이 다를 수 있습니다.

| 항목 | 제어 계약 | 현재 구현 |
| --- | --- | --- |
| 메타데이터 노출값 | 센서에 적용한 값 | frameContext에 정한 값 |
| 자동 복귀 | 마지막 수동 값에서 시작 | 저장된 자동 상태 사용 |
| AeState | AGC 상태 보고 | libipa 메타데이터에서 설정하지 않음 |

## 통계 공백과 호출 누락 {#missing-statistics}

processStats가 호출됐지만 AE나 히스토그램 통계가 빠졌다면 새 자동 값을 계산하지 않고 이전 자동 상태를 유지합니다. 프레임 시간 처리와 메타데이터 작성, 센서 제어 전달은 계속합니다.

통계 버퍼가 취소된 경우는 다릅니다. statBufferReady가 metadataProcessed만 표시하고 processStats를 호출하지 않습니다. Request는 완료 조건을 채울 수 있지만 AGC 메타데이터가 있다고 가정하면 안 됩니다.

| 상황 | 자동 상태 | AGC 메타데이터와 센서 전달 |
| --- | --- | --- |
| 유효 통계 | 새로 계산 | 수행 |
| 통계 항목 누락 | 이전 값 유지 | 수행 |
| 통계 버퍼 취소 | 갱신 없음 | 호출 누락 |

## 노출 메타데이터의 해석 한계 {#exposure-metadata-limits}

메타데이터의 ExposureTime과 AnalogueGain은 frameContext의 AGC 값으로 작성합니다. DelayedControls에서 읽어 frameContext의 센서에 둔 값은 AGC 계산의 입력이며 이 두 메타데이터의 출처가 아닙니다. 따라서 메타데이터만으로 센서 적용을 확인할 수 없습니다.

압축을 지원하는 구성에서는 quantizationGain이 ISP에도 반영되므로 AnalogueGain을 영상 전체의 게인으로 읽으면 안 됩니다. 또한 setControls에 넘기는 프레임 번호는 아직 센서 지연을 충분히 반영한다고 볼 수 없으므로, 이 번호만으로 값이 적용되는 프레임을 단정하면 안 됩니다.

## RAW 세션의 수동 제한 {#raw-session-limits}

RAW 세션은 자동 제어를 허용하지 않고 두 모드에 Manual만 광고합니다. `queueRequest`가 수동 상태를 frameContext에 넣으며, queueRequestDevice는 computeParams를 호출하지 않습니다.

취소되지 않은 영상 버퍼가 도착하면 통계 없이 processStats를 호출해 프레임 시간, 메타데이터, 센서 제어를 처리합니다. 영상 버퍼가 취소되면 이 호출도 없습니다. 비RAW 세션의 자동 동작 시험 결과를 RAW 세션에 옮기지 않습니다.

[ISP 지원 범위와 노출·게인 전환 시험](sensor-configuration-validation-vendors.md#vendor-exposure-tests) · [센서 모드](sensor-configuration-validation-developers.md) · [IPA 선택과 격리](ipa-loading-isolation-developers.md) · [제어 적용 지연](frame-control-history-developers.md) · [ISP 완료 조건](isp-completion-conditions-developers.md)
