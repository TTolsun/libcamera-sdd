# 라우트 탐색·링크 활성화·형식 전파의 호출 추적

링크는 모두 켜졌는데 카메라 구성이 형식 단계에서 실패하는 문제를 맡았다고 가정하겠습니다. 이때는 오류가 난 구간뿐 아니라 그 앞에서 이미 바뀐 설정까지 확인해야 합니다.

## 코드를 바꾸기 전에 {#reader-guide}

| 확인할 것 | 이 장에서 볼 내용 |
|---|---|
| 책임을 나눈 효과 | `imx8-isi`는 링크를 켜는 `initLinks`와 형식을 전파하는 `MediaPipeline::configure`가 나뉘어 있어 실패한 단계를 따로 추적할 수 있습니다. |
| 처음 열 코드 | `PipelineHandlerISI::configure`를 먼저 열고 `initLinks`, `sensor->setFormat`, `MediaPipeline::configure`의 호출 순서를 따라가십시오. |
| 변경 예시 | 색 공간 차이도 실패로 처리해 달라는 요구를 받으면, 코드와 크기만 비교하는 `MediaPipeline::configure`의 조건과 마지막 링크의 색 공간이 ISI 싱크 패드 요청에 다시 쓰이는 흐름을 함께 점검하십시오. |
| 영향 범위 | 공통 전파의 비교 조건을 바꾸면 `rkisp1`에도 영향이 미칠 수 있고, `simple`은 `setupFormats`에서 따로 비교하므로 같은 정책이 필요한지 별도로 확인해야 합니다. |
| 회귀 시험 | 마지막인 둘째 링크에서 코드와 크기는 같고 색 공간만 다른 입력으로 `-EINVAL`이 반환되고, 켠 링크와 조정된 형식에 복구 처리가 없으며, `enabledStreams_`의 이전 목록이 유지되는지 확인하는 방안을 제안합니다. 색 공간이 일치할 때 계속 성공하는지도 함께 확인하십시오. |

[해당 절부터 읽기](#dev-format-propagation-and-color-space)

## 활성 라우트가 후보와 호출 순서에 미치는 영향 {#dev-route-candidates-and-call-order}

구성 예시로 센서, 포매터, `crossbar`를 차례로 놓고 포매터에 소스 패드가 두 개 있다고 가정하겠습니다. 경로 선택, 라우트 적용, 형식 협상은 서로 다른 시점에 실행됩니다. `imx8-isi`에서는 `match`가 센서마다 `MediaPipeline::init`을 호출하여 경로를 기록합니다. 카메라를 획득할 때는 `acquireDevice`가 `crossbar` 라우트를 적용하고, 그 뒤에 `configure`가 링크를 켠 다음 형식을 전파합니다.

`imx8-isi`가 쓰는 `MediaPipeline::init`은 링크의 `ENABLED` 플래그를 보지 않으며 링크 상태를 바꾸지도 않습니다. 그러므로 꺼진 링크도 후보에서 빠지지 않고, 후보에 들었다고 해서 켜진 링크라는 뜻은 아닙니다.

탐색은 너비 우선 방식이므로 장치 수가 가장 적은 경로를 찾습니다. 시작점인 센서에는 들어온 싱크 패드가 없어 모든 소스 패드를 살핍니다. 그다음 장치부터 `routedSourcePads`가 들어온 싱크 패드의 활성 라우트를 확인합니다.

| 라우트 상황 | 탐색 후보 |
|---|---|
| A 쪽만 활성 | A 링크만 |
| 두 쪽 모두 비활성 | A와 B 모두 |
| 장치 열기 또는 라우트 조회 실패 | A와 B 모두 |
| stream을 지원하지 않음 | A와 B 모두 |
| 라우트의 소스 패드 번호가 잘못됨 | 모은 결과를 버리고 A와 B 모두 |

라우트가 존재하지만 잘못된 쪽을 가리키는 경우에는 그쪽만 탐색합니다. 그 결과 목표에 닿지 못하면 `-ENOLINK`를 반환하며, 버린 후보를 다시 살피지 않습니다. `match`는 그 센서를 건너뜁니다. 비교는 싱크 패드 번호와 `ACTIVE` 플래그로만 하고 stream 번호는 보지 않습니다. 장치 수가 같은 경로가 둘이면 먼저 기록된 부모가 남습니다. 라우트로 좁힌 후보의 순서는 라우팅 표의 순서를 따릅니다.

탐색은 `crossbar`에 도달하면 끝나므로 `crossbar` 자체의 라우트는 후보 선택에 쓰이지 않습니다. `match`는 탐색에 성공한 뒤에 `crossbar`용 활성 라우트 항목을 `routing_`에 추가합니다.

이 표는 `match`에서는 모으기만 합니다. 장치에 적용하는 곳은 `acquireDevice`이며, 이 핸들러에서 획득 중인 카메라가 없을 때(`useCount()`가 0일 때) `crossbar_->setRouting`을 호출합니다. 적용에 실패하면 `acquireDevice`가 `false`를 반환하여 획득이 실패하므로 `configure`로 진행하지 못합니다. 이미 획득 중인 카메라가 있으면 라우트를 다시 적용하지 않고 `true`를 반환합니다.

탐색 단계의 라우트가 없거나 잘못되면 후보가 달라집니다. 탐색이 실패하면 그 센서의 카메라가 등록되지 않으므로 그 카메라에는 획득과 `configure`가 이어지지 않습니다.

두 가지를 더 주의해야 합니다. 첫째, 소스에서 추론하면 같은 장치가 서로 다른 싱크 패드를 통해 대기열에 두 번 들어갈 때 실제 라우트로 이어지지 않는 부모 조합이 기록될 가능성이 있습니다. 이 현상은 재현하지 않았습니다. 둘째, `simple`의 `routedSourcePads`는 잘못된 소스 패드를 만나면 경고만 남기고 빈 포인터를 목록에 추가합니다. 공통 구현과 동작이 다르며, 이후 영향은 탐색 본문이 제공되지 않아 확인하지 못했습니다.

### imx8-isi의 탐색, 획득, 구성 순서 {#fig-dev-route-candidates-and-call-order}

구성 예시에서 첫 획득을 거치는 호출 순서이며 실행을 측정한 기록이 아닙니다.

~~~mermaid
flowchart TB
  v1["PipelineHandlerISI · match에서 경로 탐색과 기록"]
  v2["PipelineHandlerISI · acquireDevice에서 crossbar 라우트 적용"]
  v3["MediaPipeline · initLinks로 링크 활성화"]
  v4["CameraSensor · 센서 형식 설정"]
  v5["MediaPipeline · 첫 링크부터 형식 전파"]
  v1 -->|"카메라 획득 요청"| v2
  v2 -->|"획득 성공"| v3
  v3 -->|"성공"| v4
  v4 -->|"성공"| v5
~~~

## 링크를 켜는 호출자와 첫 실패 뒤의 상태 {#dev-link-activation-callers}

구성 예시의 경로에는 센서에서 포매터로 가는 첫 링크와 포매터에서 `crossbar`로 가는 둘째 링크가 있습니다. `PipelineHandlerISI::configure`가 `initLinks`를 호출하면 센서 쪽 링크부터 차례로 처리합니다.

이미 켜짐으로 기록된 링크는 건너뜁니다. 꺼진 링크는 `setEnabled`를 호출하며, `MediaDevice::setupLink`의 커널 요청이 성공해야 캐시 플래그가 갱신됩니다. 요청이 실패하면 `-errno`가 반환되고 그 링크의 플래그는 그대로입니다. 둘째 링크에서 실패하면 첫 링크는 켜진 채로 남고, 뒤의 링크는 시도하지 않으며, 센서 형식 설정에도 들어가지 않습니다. 이 함수는 경쟁 링크를 끄지 않습니다.

다른 handler는 순서가 다릅니다.

- **`rkisp1`:** `configure`가 handler의 `initLinks`를 호출합니다. 이 함수는 `disableLinks`로 변경 가능한 링크를 모두 끄고, 센서 경로를 켠 다음, 설정에 포함된 stream에 해당하는 path(main path 또는 self path)만 활성화합니다. self path는 장치에 self path가 있을 때만 대상이 됩니다. 뒤에서 실패해도 이전 링크 구성은 복원되지 않습니다. 끄는 도중에 실패하면 일부만 꺼진 상태가 남습니다. 알 수 없는 stream이면 링크를 바꾼 뒤에 `-EINVAL`을 반환합니다.
- **`simple`:** 초기화 과정과 `configure`에서 `setupLinks`를 호출합니다. 장치마다 들어오는 링크 이외의 켜진 링크를 끄고 들어오는 링크를 켭니다. `IMMUTABLE` 링크는 끄지 않으며, 라우팅을 지원하는 장치에서는 경로의 싱크 패드와 소스 패드만 정리합니다. 다음 구간의 링크가 잠시 꺼질 수 있으므로, 그 사이에 실패하면 경로가 끊긴 채 남을 수 있다고 추론합니다.

경로 탐색 절에서 설명한 '탐색은 링크 상태를 바꾸지 않는다'는 내용은 `MediaPipeline::init`에 해당합니다. `simple`은 초기화 중에 `setupLinks`를 호출하므로, 이 설명을 `simple`의 초기화 전체에 적용해서는 안 됩니다.

실패 뒤에 실제 링크 상태를 확인할 때는 캐시 플래그만으로 판단하지 말고 장치에서 다시 조회합니다. 아래 순서는 점검 절차 제안이며, 실제 장치에서 실행하여 확인하지는 않았습니다.

1. 오류 로그에서 실패한 링크를 확인합니다.
2. `media-ctl -p`처럼 커널의 media graph를 새로 읽는 도구로 현재 상태를 조회합니다.
3. 센서 쪽 링크부터 경로 순서대로 `ENABLED` 여부를 확인하고, 꺼졌어야 할 다른 링크도 함께 확인합니다.

### 둘째 링크에서 실패할 때 {#fig-dev-link-activation-callers}

구성 예시의 실패 상황입니다. 자동 복구 단계는 보이지 않습니다.

~~~mermaid
flowchart TB
  v1["MediaPipeline · 첫 링크 활성화 성공"]
  v2["MediaPipeline · 둘째 링크 활성화 실패"]
  v3["PipelineHandlerISI · 첫 링크를 켠 채 오류 반환"]
  v1 -->|"다음 링크"| v2
  v2 -->|"즉시 중단"| v3
~~~

## 첫 링크부터 형식을 전파하고 비교하기 {#dev-format-propagation-and-color-space}

구성 예시에서 센서가 요청한 크기를 낼 수 있어도 포매터가 다른 크기로 조정할 수 있습니다. 형식을 설정하는 함수가 성공했다는 것과 요청한 형식이 적용되었다는 것은 서로 다릅니다.

`imx8-isi`는 먼저 `sensor->setFormat`을 호출한 다음 `MediaPipeline::configure`를 실행합니다. 첫 링크에서는 센서 설정 결과를 싱크 패드에 그대로 요청합니다. 그 뒤의 링크에서는 소스 패드의 형식을 `getFormat`으로 읽고, 반대편 싱크 패드에 `setFormat`으로 요청합니다. 패드 번호만 넘기는 호출은 stream 0으로 위임되며 기본값은 `ActiveFormat`입니다.

반환된 값은 요청값과 다음과 같이 비교합니다.

- 코드나 크기가 다르면 `-EINVAL`을 반환합니다. 이때 해당 싱크 패드에는 조정된 형식이 이미 적용되어 있고, 앞 구간의 설정도 남습니다.
- 색 공간만 다르면 오류 없이 진행합니다. 다음 링크가 있으면 다음 소스 패드를 읽을 때 색 공간 값이 새로 덮어써집니다. 마지막 링크에서 돌려받은 색 공간은 덮어써지지 않고 `format`에 남으며, `imx8-isi`는 이 값을 첫 ISI 싱크 패드 설정의 요청값으로 다시 씁니다.

`setFormat`은 `colorSpace` 값이 있을 때만 그 값을 커널 요청에 반영하고, 소스 패드에 한하여 CSC 플래그를 설정합니다. 따라서 싱크 패드 요청에는 이 플래그가 붙지 않습니다. 읽은 결과가 `V4L2_COLORSPACE_DEFAULT`이면 `colorSpace`는 비게 됩니다. 색 공간을 비교에서 제외한 설계 이유는 제공된 자료로 확인할 수 없습니다.

`simple`의 `setupFormats`도 코드와 크기만 비교합니다. 다만 인자로 받은 `whence`를 사용하고, 싱크가 `MEDIA_ENT_F_IO_V4L`인 video node이면 subdev 형식 설정과 비교를 생략합니다. `configure`는 `setupLinks` 다음에 `ActiveFormat`으로 이 함수를 호출합니다.

`imx8-isi`는 공통 전파가 끝나면 카메라에 속한 모든 ISI 싱크 패드에 같은 `format` 변수를 차례로 설정합니다. 이 구간에서는 조정 결과를 비교하지 않으므로 앞 pipe에서 바뀐 값이 다음 pipe의 요청값이 됩니다. 이어지는 ISI 소스 패드와 capture 설정에도 값 비교가 보이지 않습니다.

### 형식 비교의 두 결과 {#fig-dev-format-propagation-and-color-space}

첫 링크는 센서 설정 결과를 요청값으로 사용합니다. 다음 링크가 없으면 돌려받은 색 공간이 format에 남아 imx8-isi의 ISI 싱크 패드 설정 요청에 쓰입니다.

~~~mermaid
flowchart TB
  v1["MediaPipeline · 싱크 패드에 형식 설정"]
  v2["MediaPipeline · 색 공간 차이를 허용하고 계속 진행"]
  v3["MediaPipeline · 조정 형식을 남기고 EINVAL 반환"]
  v1 -->|"일치"| v2
  v1 -->|"불일치"| v3
~~~

## 두 호출자에서 추적하는 실패 뒤의 상태 {#dev-state-after-configure-failure}

구성 예시의 둘째 링크에서 크기가 조정되어 실패했다면 켠 링크, 센서 설정, 앞 구간의 형식, 조정된 싱크 형식이 남을 수 있습니다. 제공된 코드에는 이를 되돌리는 처리가 보이지 않습니다. 남는 소프트웨어 상태는 호출자마다 따로 확인해야 합니다.

**`imx8-isi` 호출자**는 `enabledStreams_`를 ISI 싱크 설정이 모두 끝난 뒤에 비웁니다.

| 실패 시점 | `enabledStreams_` |
|---|---|
| 링크 활성화부터 ISI 싱크 설정까지 | 이전 목록이 그대로 남음 |
| stream별 설정 반복 중 | 비어 있거나 성공한 stream만 남음 |

**`simple` 호출자**는 `setupLinks`, `setupFormats` 순서로 호출하고 음수 결과를 받으면 반환합니다. `setupFormats`가 실패하면 링크는 이미 설정된 뒤이며, 이후의 `ScalerCropMaximum`과 `scalerCrop_` 갱신에는 도달하지 않습니다.

`setupFormats`는 센서를 먼저 설정하므로, `ActiveFormat` 전파 중에 실패하면 센서 설정과 앞 구간의 형식이 남을 수 있습니다. 코드·크기 비교에서 실패했다면 조정된 싱크 형식도 남습니다. 제공된 코드에는 복구 처리가 보이지 않습니다.

같은 공통 전파를 사용하는 `rkisp1`도 주의해야 합니다. 링크 설정 뒤에 `isRaw_`와 `usesDewarper_`를 갱신하고 센서를 설정하므로, `pipe_.configure`가 실패해도 이 값들은 되돌리지 않습니다.

상위의 `Camera::configure`는 handler가 실패를 반환하면 곧바로 끝납니다. `activeStreams_`, 각 stream의 `configuration_`, 카메라 상태는 갱신되지 않습니다. 반면 호출자가 전달한 설정의 stream 포인터는 호출 초기에 비워진 뒤 검증 과정을 거쳤으므로 처음 값이라고 가정해서는 안 됩니다. 실패 뒤에 `start`를 호출할 때의 동작과 커널이 형식을 유지하는지는 확인하지 않았습니다.

### 실패가 상위 호출자에 전달되는 순서 {#fig-dev-state-after-configure-failure}

상태를 갱신하지 않는 것과 하드웨어를 복구하는 것은 다릅니다.

~~~mermaid
flowchart TB
  v1["MediaPipeline · 형식 불일치 오류 반환"]
  v2["PipelineHandlerISI · 기존 stream 목록을 둔 채 반환"]
  v3["Camera · 카메라 상태 갱신 없이 반환"]
  v1 -->|"오류 전달"| v2
  v2 -->|"오류 전달"| v3
~~~

## 시험이 확인하는 범위 {#dev-test-coverage-limits}

시험 코드에 적힌 검사와 실제로 실행된 검사는 구분해야 합니다. 구성 예시의 비활성 라우트나 색 공간 차이는 아래 시험의 대상이 아닙니다.

| 시험 | 코드가 확인하려는 내용 | 제공된 실행 결과 |
|---|---|---|
| `color-space` | `ColorSpace`와 문자열 사이의 변환 | `OK` |
| `media_device_link_test` | vimc의 링크 켜기와 끄기, 전체 비활성화, `IMMUTABLE` 링크 끄기 거부 | SKIP 77 |
| `test_formats` | vimc Scaler의 패드 오류와 비현실적인 크기의 보정 | SKIP 77 |

SKIP 77은 통과가 아닙니다. 건너뛴 원인은 실행 기록에 없습니다. 제공된 시험은 `MediaPipeline`의 `init`, `initLinks`, `configure`를 호출하지 않습니다. 그러므로 라우트에 따른 후보 변화, 링크 활성화 실패 뒤의 상태, 색 공간만 다른 형식의 처리 결과는 코드를 읽어 확인한 내용입니다. 실제 카메라 하드웨어에서 검증한 결과가 아닙니다.

