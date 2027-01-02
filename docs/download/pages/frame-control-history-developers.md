# 센서 제어의 적용 지연과 프레임 이력

검토용 문서

밝기를 높이려고 노출을 바꿨는데, 값을 보낸 무렵의 영상은 그대로일 수 있습니다. 센서가 새 값을 반영하기까지 걸리는 프레임 수는 제어값과 센서에 따라 다를 수 있습니다. RkISP1은 영상 알고리즘 모듈 IPA가 보낸 노출과 세로 공백 줄 수 VBLANK 같은 제어값을 `DelayedControls`에 쌓습니다. 프레임이 시작될 때 각 제어값의 지연에 맞춰 그때 쓸 값을 선택해 센서에 씁니다.

RAW(센서 원본 영상) 경로에서는 원본 영상 버퍼가 취소되지 않았을 때 장치 순번으로 해당 프레임의 이력을 조회합니다. RAW가 아닌 경로에서는 통계 버퍼가 취소되지 않았을 때 그 장치 순번으로 이력을 조회합니다. 조회한 값은 IPA의 `processStats`에 전달하며, 해당 버퍼가 취소되면 조회와 전달을 건너뜁니다. 여기서는 노출값 2000 하나를 따라가겠습니다.

[설정과 Request 객체의 참조와 수명](https://ttolsun.github.io/libcamera-sdd/index.html#fig-objects) · [노출 2000과 게인 200의 쓰기 및 반영 순서](#d1-fig-developers-frame-start-write)

## 파이프라인 제어 번호, 장치 순번, 이력 색인의 구분

세 번호는 모두 0 근처에서 시작해 비슷해 보이지만 세는 대상이 다릅니다. 제어 번호 frame_은 RkISP1 파이프라인이 요청을 접수할 때 늘리며, IPA 호출과 프레임 처리 정보를 연결합니다. 카메라에 Request가 큐에 들어간 순서를 나타내는 `Request::sequence`와는 별도의 값입니다. 장치 순번 sequence는 프레임 시작 이벤트와 버퍼에 붙어 옵니다. 이력 색인은 DelayedControls 안에서 값이 놓인 자리입니다. 예를 들어 제어 번호가 5인 요청의 영상에 장치 순번 8이 붙었다면, 적용 이력을 조회할 때 사용할 번호는 8입니다. 5에 지연을 더해 이력 색인을 만들지 않습니다.

frame\_은 순수한 요청 누계가 아닙니다. RAW가 아닌 경로에서는 통계의 sequence가 frame\_ 이상이면 frame\_을 sequence보다 1 큰 값으로 건너뛰며, RAW 경로에는 이 보정이 없습니다. 이력 색인에도 초기값 자리와 빈 항목이 포함되므로 제어 번호나 장치 순번으로 읽으면 안 됩니다.

처음 열 코드는 `PipelineHandlerRkISP1::createCamera`입니다. 센서 모델의 지연값으로 게인, 노출, VBLANK를 등록하고 isp\_의 frameStart를 `DelayedControls::applyControls`에 연결합니다. HBLANK는 등록하지 않으며, 장치가 노출하지 않는 제어는 Error 로그를 남기고 제외합니다.

| 번호 | 답하는 질문 |
| --- | --- |
| frame\_ | 어느 Request의 처리인가 |
| sequence | 장치의 몇 번째 프레임인가 |
| 이력 색인 | 값이 이력의 어느 자리에 있는가 |

## IPA가 보낸 값이 이력에 쌓이는 순서

IPA는 통계를 처리하는 `IPARkISP1::processStats` 안에서 setSensorControls 신호를 냅니다. 이를 받은 `RkISP1CameraData::setSensorControls`는 프레임 인자를 쓰지 않고 목록만 `DelayedControls::push`에 넘깁니다. 따라서 값에는 어느 요청의 것인지 표시가 남지 않습니다.

push는 직전 항목을 복사하고, 새로 받은 값에 아직 써야 한다는 updated 표시를 한 뒤 queueCount\_를 늘립니다. 알 수 없거나 등록하지 않은 제어가 있으면 `false`를 반환하고 queueCount\_를 늘리지 않는데, 호출한 쪽은 이 결과를 확인하지 않습니다.

시작 상태는 reset이 만듭니다. 장치에서 읽은 값을 색인 0에 두고 queueCount\_를 1, writeCount\_를 0으로 맞춥니다. 이 초기값은 센서에 다시 쓰지 않습니다.

## 프레임 시작 이벤트와 센서 쓰기 시점

applyControls는 지연이 긴 제어를 먼저, 짧은 제어를 나중에 씁니다. 제어마다 writeCount\_에서 maxDelay\_와 자기 지연의 차이를 뺀 색인을 고르며, 음수면 0을 씁니다. 그 항목이 updated일 때만 씁니다.

imx219의 노출 지연 2, 게인 지연 1을 예로 들겠습니다. 값은 가정한 V4L2 코드이고 VBLANK는 바꾸지 않습니다. 초기 노출과 게인은 1000과 100입니다. 순번 0 시작 뒤 A(2000, 200)를, 순번 1 시작 뒤 B(3000, 300)를 push합니다.

노출 2000은 순번 1에 쓰고 게인 200은 순번 2에 씁니다. 위에서 가정한 노출 지연 2프레임과 게인 지연 1프레임을 각각 더하면 노출은 `1 + 2 = 3`, 게인은 `2 + 1 = 3`입니다. 두 값 모두 순번 3에 반영된다는 계산은 이 지연값이 실제 센서와 맞을 때만 성립합니다.

쓰기 뒤에는 writeCount\_를 sequence보다 1 큰 값으로 바꾸고, queueCount\_가 모자라면 빈 push로 채웁니다. VBLANK는 노출 범위에 영향을 줄 수 있어 다른 값보다 먼저 따로 씁니다. 반대로 push가 프레임보다 많이 쌓이면 반영은 더 늦어집니다.

imx219 지연값과 연속된 순번을 가정한 코드 계산이며 장치 관찰 결과가 아닙니다.

### <a id="d1-fig-developers-frame-start-write"></a>노출 2000과 게인 200의 쓰기 및 반영 순서

```mermaid
flowchart TB
  v1["순번 0 · A 적재 · 시작 처리 뒤 색인 1에 2000과 200이 대기합니다."]
  v2["순번 1 · 노출 쓰기 · 2000을 쓰고 게인 200은 아직 기다립니다."]
  v1 --> v2
  v3["순번 2 · 게인 쓰기 · 200을 쓰며 B의 노출 3000도 함께 씁니다."]
  v2 --> v3
  v4["순번 3 · A 반영 예정 · 노출 2000과 게인 200이 같은 프레임에 맞춰집니다."]
  v3 --> v4
```

## 장치 순번으로 지난 값을 읽는 방법

`get()`은 센서를 다시 읽지 않고 이력에서 값을 찾습니다. 장치 순번 `sequence`에서 `maxDelay_`를 뺀 값을 색인으로 쓰되 음수이면 0을 씁니다. 이 예에서 `get(2)`는 초기값 1000과 100, `get(3)`은 A의 2000과 200, `get(4)`는 B의 3000과 300을 반환합니다.

RAW가 아닌 경로의 statBufferReady는 통계 버퍼의 sequence로 get한 값을, info의 프레임 필드에 담긴 제어 번호와 함께 processStats에 넘깁니다. RAW 경로의 `imageBufferReady`는 영상 버퍼의 sequence를 쓰고 bufferId에 0을 넣습니다. 해당 버퍼가 취소되면 get과 processStats를 건너뛰고 metadataProcessed만 설정합니다.

다음 확인 지점은 processStats입니다. get이 돌려준 값은 V4L2 단위이므로 노출은 라인 수이고 게인은 센서 게인 코드입니다. libipa의 `agc::extractControls`는 노출 라인 수를 그대로 두고, 게인 코드는 `CameraSensorHelper`를 통해 배율로 바꿔 frameContext.sensor에 담습니다. 이 값은 AGC 계산의 입력이며, frameContext의 compress가 켜져 있으면 게인에 quantizationGain을 곱해 넘깁니다. 하지만 Request의 메타데이터에 실리는 노출과 게인은 frameContext.sensor가 아니라 frameContext.agc에서 옵니다. `AgcAlgorithm::fillMetadata`는 ExposureTime에 frameContext.agc의 노출 라인 수와 라인 시간을 곱한 마이크로초 값을 기록하고, AnalogueGain에는 frameContext.agc의 게인 배율을 quantizationGain을 곱하지 않은 채 기록합니다. 이 메타데이터는 metadataReady를 거쳐 Request에 병합됩니다. 이 값은 그 영상에서 측정한 값이 아닙니다. 제어가 안정되면 실제 적용값과 같을 수도 있지만, RkISP1의 노출·게인 메타데이터로는 반영 프레임을 판정할 수 없습니다. 요청 N의 값은 N의 processStats가 setSensorControls로 보낸 뒤에야 이력에 쌓여 센서 쓰기 대상이 됩니다. 그러므로 값이 바뀌는 구간에서 영상의 밝기와 메타데이터가 어긋나도 정상 동작일 수 있습니다.

## 순번 건너뜀과 이력의 보장 한계

get이 돌려주는 값은 센서를 다시 읽은 결과가 아닙니다. 순번 0 뒤에 A와 B를 연달아 push하고 다음 이벤트가 순번 3이라고 해 보겠습니다. 이때는 노출 2000만 쓰고, 이어지는 순번 4에는 새로 쓸 값이 없습니다. 그런데 get(5)는 B의 3000과 300을 돌려줍니다. 센서에 마지막으로 요청한 값은 노출 2000과 초기 게인 100이므로 이력과 어긋납니다.

이는 코드를 추적한 결과이며 장치에서 재현하지 않았습니다. 건너뛴다고 모든 값이 빠지는 것은 아니고, 대기 중인 updated 항목을 지나칠 때 문제가 됩니다. 같은 제어를 다시 push하면 다시 쓰기 대상이 됩니다.

재시작에도 주의해야 합니다. 현재 RkISP1에서는 객체를 만들 때만 reset하며 start와 configure는 다시 부르지 않습니다. 장치 순번이 새로 시작한다면 남은 색인과 어긋날 수 있다는 것이 소스에서 추론한 위험입니다.

순번 0 다음 이벤트가 3인 경우를 코드로 추적했습니다.

| 조건 | 보장하지 않는 것 |
| --- | --- |
| 너무 오래되었거나 아직 채우지 않은 순번 | 16칸 순환 이력의 유효한 값 |
| setControls 실패 | 이력과 센서 값의 일치 |
| 순번 건너뜀 | 대기하던 값의 센서 쓰기 |
| 정지 후 재시작 | 새 순번과 이력 색인의 대응 |

### 순번 건너뜀에 따른 이력과 센서 Request의 분리

```mermaid
flowchart TB
  v1["순번 0 · A와 B 적재 · 시작 처리 뒤 두 값이 연달아 대기합니다."]
  v2["순번 3 · A 노출 쓰기 · 노출 2000만 쓰고 빈 항목에 B를 복사합니다."]
  v1 --> v2
  v3["순번 4 · 쓰기 대상 없음 · B의 값과 A의 게인은 센서에 요청되지 않습니다."]
  v2 --> v3
  v4["순번 5 · 이력 읽기 · get은 B의 3000과 300을 돌려줍니다."]
  v3 --> v4
```

## RPi 파이프라인과의 차이

RPi는 ExposureTime, AnalogueGain, FrameDurationLimits, AeEnable, ExposureTimeMode, AnalogueGainMode를 바로 IPA 인자에 넣고, 나머지는 요청 sequence와 함께 보류합니다. 여기서 바로 넣는다는 말은 센서에 즉시 반영된다는 뜻이 아닙니다. 보류 항목은 번호가 delayContext 이하가 되면 순서대로 병합하고, 같은 제어는 뒤의 값이 덮어씁니다.

RPi의 DelayedControls는 RkISP1이 쓰는 것과 별도 구현입니다. push는 현재 항목을 갱신하고 start에서 reset을 호출하므로, 앞에서 설명한 누적과 재시작 동작을 RPi에 그대로 적용하면 안 됩니다. RPi에 한해서는 Request 메타데이터의 `rpi::ControlListSequence`로 방금 적용된 것으로 처리한 제어 목록의 Request 번호를 확인할 수 있습니다. 이 번호는 `Request::sequence` 기준이며, 파이프라인이 지연 이력을 바탕으로 기록한 값이지 센서를 다시 읽은 결과가 아닙니다.

[센서 제어의 반영 지연 확인과 제품 시험](https://ttolsun.github.io/libcamera-sdd/sensor-configuration-validation-vendors.html#vendor-control-delay) · [센서 모드](https://ttolsun.github.io/libcamera-sdd/sensor-configuration-validation-developers.html) · [Request 제출과 완료](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html) · [IPA 선택과 격리](https://ttolsun.github.io/libcamera-sdd/ipa-loading-isolation-developers.html)

[ISP 완료 조건](https://ttolsun.github.io/libcamera-sdd/isp-completion-conditions-developers.html)

[자동 노출 값 결정](https://ttolsun.github.io/libcamera-sdd/auto-exposure-isp-features-developers.html)
