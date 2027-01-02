# 노출 계산과 센서 반영 시점

미리보기를 보며 사진을 밝게 하려고 노출을 바꿔도 바로 다음 화면은 그대로일 수 있습니다. 밝기를 계산하는 일과 센서에 값을 쓰는 일이 서로 다른 시점에 일어나고, 센서도 새 값을 반영하기까지 시간이 필요하기 때문입니다.

[RkISP1 비RAW 영상의 제어 되먹임](index.md#fig-feedback) · [노출값의 생성과 사용 시점](#fig-developers-request-value-path)
{: .chapter-route}

## 이번 요청과 다음 자동 계산값 {#request-value-path}

RkISP1의 자동 노출 제어인 AGC는 영상의 밝기 통계를 이용해 노출 시간과 아날로그 게인을 계산합니다. 노출 시간은 센서가 빛을 모으는 시간이고, 아날로그 게인은 센서 신호를 증폭하는 배율입니다.

RAW는 센서 원본 영상입니다. AGC가 활성인 비RAW 촬영에서 queueRequestDevice는 요청을 접수한 뒤 prepare를 실행합니다. prepare는 여러 요청에 걸친 자동 상태인 activeState를 읽어 이번 요청의 기록인 frameContext에 값을 정합니다.

이후 processStats가 유효한 통계로 다음 자동값을 계산해도 이미 준비된 Request는 바뀌지 않습니다. 같은 호출에서 센서 제어로 보내는 값도 새 계산값이 아니라 이번 frameContext에 이미 정한 값입니다. 통계 항목이 빠지면 이전 자동값을 유지하고, 통계 버퍼가 취소되면 processStats 자체를 호출하지 않습니다.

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

[장치 제어와 화질 계산의 경계](ipa-loading-isolation-developers.md#call-boundary)

## 자동과 수동의 선택 {#mode-manual-values}

노출 시간과 게인의 모드는 따로 정합니다. ExposureTimeMode만 Manual로 바꾸면 노출은 고정되지만 AnalogueGainMode가 Auto인 동안 AGC는 게인을 계속 조절하므로 화면 밝기는 달라질 수 있습니다.

`Camera::patchControlList`는 AeEnable을 광고된 모드로 바꾸되 같은 요청에 직접 지정한 모드는 유지합니다. 수동 값은 해당 모드가 Manual일 때만 받아들이며, 자동 상태에서 보낸 값은 나중을 위해 보관하지 않습니다.

값 없이 Auto에서 Manual로 전환하면 prepare가 그때의 자동값을 복사합니다. 새로 구성한 뒤 첫 요청에서 전환하고 아직 통계를 처리하지 않았다면 초기값이 복사됩니다. 반대로 Manual에서 Auto로 돌아갈 때는 마지막 수동값을 복사하지 않고 저장된 자동 상태를 사용하므로, 마지막 수동값에서 시작한다는 제어 계약이 성립하지 않을 수 있습니다. RAW 세션은 두 모드에 Manual만 광고하고 자동 계산을 하지 않습니다.

### 값 없는 수동 전환의 값 복사 {#fig-developers-manual-switch-values}

~~~mermaid
flowchart TB
  v1["접수 · 전환 플래그 기록 · queueRequest가 값이 없는 전환임을 frameContext에 남깁니다."]
  v2["준비 · 자동 값 복사 · prepare가 현재 자동 값을 수동 상태와 이번 프레임에 씁니다."]
  v1 --> v2
  v3["후속 · 수동 값 유지 · 다음 Request는 새 값을 주기 전까지 복사된 값을 씁니다."]
  v2 --> v3
~~~

## 프레임 시작과 센서 쓰기 {#frame-start-write}

RkISP1에서는 영상 알고리즘 모듈인 IPA가 보낸 센서 제어를 DelayedControls에 쌓습니다. `PipelineHandlerRkISP1::createCamera`에서 센서별 지연을 등록하고 프레임 시작 신호를 `DelayedControls::applyControls`에 연결하는 코드를 먼저 볼 수 있습니다.

예를 들어 imx219의 노출 지연을 2 프레임, 게인 지연을 1 프레임으로 두고 순번 0 시작 뒤 노출 2000과 게인 200을 넣습니다. applyControls는 노출을 순번 1에, 게인을 순번 2에 쓰므로 두 값은 순번 3에 반영되는 것으로 계산됩니다.

이 계산은 연속된 순번과 실제 센서에 맞는 지연값을 전제로 하며 장치 관찰 결과는 아닙니다. 제어가 프레임보다 많이 쌓이면 반영이 더 늦어질 수 있고, VBLANK는 노출 범위에 영향을 줄 수 있어 다른 값보다 먼저 따로 씁니다.

### 노출 2000과 게인 200의 쓰기 및 반영 순서 {#fig-developers-frame-start-write}

~~~mermaid
flowchart TB
  v1["순번 0 · A 적재 · 시작 처리 뒤 색인 1에 2000과 200이 대기합니다."]
  v2["순번 1 · 노출 쓰기 · 2000을 쓰고 게인 200은 아직 기다립니다."]
  v1 --> v2
  v3["순번 2 · 게인 쓰기 · 200을 쓰며 B의 노출 3000도 함께 씁니다."]
  v2 --> v3
  v4["순번 3 · A 반영 예정 · 노출 2000과 게인 200이 같은 프레임에 맞춰집니다."]
  v3 --> v4
~~~

[프레임 시간과 제어 반영 확인](pipeline-factory-handler-lifetime-vendors.md#vendor-control-delay)

## 번호와 이력의 한계 {#history-read}

frame_은 Request 처리와 IPA 호출을 연결하는 제어 번호이고 `Request::sequence`는 요청이 카메라에 들어간 순서입니다. 장치 순번은 프레임 이벤트와 버퍼에 붙으며, DelayedControls의 이력 색인은 값이 저장된 자리이므로 세 번호를 서로 바꿔 쓸 수 없습니다.

다음으로 statBufferReady와 `imageBufferReady`를 보면 비RAW에서는 취소되지 않은 통계 버퍼의 장치 순번으로, RAW에서는 취소되지 않은 영상 버퍼의 장치 순번으로 이력을 조회합니다. 해당 버퍼가 취소되면 조회와 processStats 호출을 건너뜁니다. get은 센서를 다시 읽지 않으며, 얻은 값은 processStats의 계산 입력이지 노출과 게인 메타데이터의 출처가 아닙니다.

순번을 건너뛰면 대기 중인 쓰기를 놓쳐 이력과 센서에 마지막으로 요청한 값이 달라질 수 있습니다. 같은 제어를 다시 push하면 쓰기 대상이 되지만, setControls가 실패해도 이력과 센서 값은 일치하지 않을 수 있습니다. 이력은 16칸 순환 버퍼이므로 너무 오래되었거나 아직 채우지 않은 순번의 값도 보장하지 않습니다. 이력 조회나 메타데이터만으로 실제 반영 프레임을 확정할 수는 없습니다.

### 순번 건너뜀에 따른 이력과 센서 Request의 분리 {#fig-developers-history-limits}

~~~mermaid
flowchart TB
  v1["순번 0 · A와 B 적재 · 시작 처리 뒤 두 값이 연달아 대기합니다."]
  v2["순번 3 · A 노출 쓰기 · 노출 2000만 쓰고 빈 항목에 B를 복사합니다."]
  v1 --> v2
  v3["순번 4 · 쓰기 대상 없음 · B의 값과 A의 게인은 센서에 요청되지 않습니다."]
  v2 --> v3
  v4["순번 5 · 이력 읽기 · get은 B의 3000과 300을 돌려줍니다."]
  v3 --> v4
~~~

[RkISP1 영상 뒤의 완료 조건](request-queue-completion-developers.md#why-request-remains)
