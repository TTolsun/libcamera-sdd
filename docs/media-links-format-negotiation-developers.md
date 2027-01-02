# 미디어 링크와 포맷 전파

미리보기 화면을 켜려는데 카메라 설정이 실패하면, 아무것도 바뀌지 않았으리라 생각하기 쉽습니다. 실제로는 영상이 지나갈 연결이나 영상 포맷이 일부 적용된 뒤 실패할 수 있어, 다시 시도하기 전에 남은 상태를 살펴야 합니다.

[공개 API와 장치별 처리의 책임](index.md#fig-architecture) · [영상이 지나는 장치](#map-parts-and-connections)
{: .chapter-route}

## imx8-isi의 영상 연결 요소 {#parts-and-connections}

미리보기의 한 프레임은 빛을 영상 데이터로 바꾸는 센서에서 출발합니다. 예시에서는 픽셀 포맷을 맞추는 포매터를 거쳐 여러 센서 입력을 처리 경로에 연결하는 크로스바로 갑니다. 포매터는 구성에 따라 없을 수도 있습니다.

크로스바 뒤의 ISI는 영상 입력의 크기와 포맷을 처리합니다. 장치에서 데이터가 드나드는 지점을 패드라고 하며, 미디어 링크는 앞 장치의 출력 패드와 다음 장치의 입력 패드를 잇습니다.

ISI는 센서의 빨강, 초록, 파랑 픽셀 배열을 담은 베이어 원시 데이터를 처리 영상으로 변환하지 못합니다. 따라서 처리 영상을 요청할 때 센서가 호환되는 YUV 또는 RGB 포맷을 내보내지 못하면 구성이 실패합니다. YUV와 RGB는 색을 나타내는 방식입니다. 이 조건은 `ISICameraData::getYuvMediaBusFormat`과 `ISICameraConfiguration::validateYuv`에서 확인할 수 있습니다.

### 영상이 지나는 장치 {#map-parts-and-connections}

~~~mermaid
flowchart TB
  v1["센서 · 영상 데이터 출력 · 센서가 빛을 받아 영상 데이터를 내보냅니다."]
  v2["중간 · 포매터의 포맷 조정 · 포매터가 있는 구성에서는 중간에서 픽셀 데이터의 포맷을 맞춥니다."]
  v1 --> v2
  v3["전환 · 크로스바의 경로 연결 · 크로스바가 센서 입력을 ISI의 처리 경로에 연결합니다."]
  v2 --> v3
  v4["처리 · ISI의 크기와 포맷 처리 · ISI가 영상 입력을 받아 크기와 포맷을 처리합니다."]
  v3 --> v4
~~~

[센서 설정의 결정과 적용](sensor-configuration-validation-developers.md#developer-sensor-mode-model)

## 탐색 후보와 라우트 적용 {#dev-route-candidates-and-call-order}

PipelineHandlerISI의 match부터 열면 `MediaPipeline::init()`이 센서마다 크로스바까지의 경로를 가까운 장치부터 찾아 기록합니다. 이 탐색은 미디어 링크를 켜거나 켜짐 상태를 확인하지 않으므로, 꺼진 미디어 링크도 후보가 됩니다.

장치 내부에서 입력 패드와 출력 패드를 잇는 설정을 라우트라고 합니다. 센서 다음 장치부터 routedSourcePads는 활성 라우트로 후보를 좁히지만, 활성 라우트가 없거나 조회에 실패하면 모든 출력 패드를 후보로 둡니다. 잘못된 활성 라우트로 목표에 닿지 못하면 버린 후보를 다시 살피지 않습니다.

경로가 없으면 `MediaPipeline::init()`은 `-ENOLINK`를 반환하고 match는 그 센서를 건너뜁니다. 경로를 찾으면 크로스바용 라우트를 모아 두었다가 acquireDevice에서 `useCount()`가 0일 때 적용합니다. 적용에 실패하면 획득이 실패하고 구성으로 넘어가지 않습니다.

### imx8-isi의 탐색, 획득, 구성 순서 {#fig-dev-route-candidates-and-call-order}

~~~mermaid
flowchart TB
  v1["PipelineHandlerISI · match에서 경로 탐색과 기록"]
  v2["PipelineHandlerISI · acquireDevice에서 크로스바 라우트 적용"]
  v3["MediaPipeline · initLinks로 미디어 링크 활성화"]
  v4["CameraSensor · 센서 포맷 설정"]
  v5["MediaPipeline · 첫 미디어 링크부터 포맷 전파"]
  v1 -->|"카메라 획득 요청"| v2
  v2 -->|"획득 성공"| v3
  v3 -->|"성공"| v4
  v4 -->|"성공"| v5
~~~

## 둘째 미디어 링크 실패 뒤의 상태 {#dev-link-activation-callers}

획득에 성공하면 `PipelineHandlerISI::configure`가 `initLinks()`를 호출합니다. 센서 쪽부터 이미 켜진 미디어 링크는 건너뛰고 꺼진 미디어 링크는 setEnabled로 켜며, 커널 요청이 성공한 뒤에만 저장된 상태를 갱신합니다.

둘째 미디어 링크에서 실패하면 첫째 미디어 링크는 켜진 채 남고 센서 포맷 설정은 시작되지 않습니다. 재시도 전에 media-ctl -p로 커널의 연결 상태를 다시 읽어 선택한 경로와 경쟁 경로를 확인합니다. 저장된 상태와 실제 상태가 다르면 장치를 안전하게 다시 열거하고 차이가 남는 동안 촬영을 재개하지 않습니다.

### 둘째 미디어 링크 실패 후에도 켜진 첫 미디어 링크 {#fig-dev-link-activation-callers}

~~~mermaid
flowchart TB
  v1["MediaPipeline · 첫 미디어 링크 활성화 성공"]
  v2["MediaPipeline · 둘째 미디어 링크 활성화 실패"]
  v3["PipelineHandlerISI · 첫 미디어 링크를 켠 채 오류 반환"]
  v1 -->|"다음 미디어 링크"| v2
  v2 -->|"즉시 중단"| v3
~~~

[재설정 실패 뒤 남은 스트림](request-cancel-reuse-developers.md#configure-failures)

## 포맷 전파와 색 공간 검사 {#dev-format-propagation-and-color-space}

미디어 링크가 준비되면 sensor->`setFormat`이 센서의 영상 크기와 데이터 표현 방식을 설정하고 `MediaPipeline::configure()`가 그 결과를 뒤로 전달합니다. 각 입력 패드에 실제 포맷을 적용한 뒤 장치 간 데이터 표현을 나타내는 미디어 버스 코드와 크기를 비교합니다. 둘 중 하나가 달라지면 조정된 포맷을 남긴 채 `-EINVAL`을 반환합니다.

색을 해석하는 방법과 값의 범위를 나타내는 색 공간만 달라졌다면 이 비교는 오류를 내지 않습니다. 마지막 미디어 링크에서 돌려받은 색 공간은 남아서 첫 ISI 입력 패드의 요청에 쓰입니다. 이후 ISI 입력 패드들은 같은 포맷 변수를 차례로 사용하지만 조정 결과를 비교하지 않습니다.

실패 후에는 켜진 미디어 링크와 센서 및 앞 구간의 포맷을 장치에서 다시 확인하고, 호출자가 보관한 값과 구분합니다. 색 공간 검사 변경을 살핀다면 공통 `MediaPipeline::configure()`가 RkISP1에도 쓰인다는 점과 simple이 setupFormats에서 따로 비교한다는 점까지 확인합니다.

### 포맷 비교에 따른 계속 진행과 -EINVAL 반환 {#fig-dev-format-propagation-and-color-space}

~~~mermaid
flowchart TB
  v1["MediaPipeline · 싱크 패드에 포맷 설정"]
  v2["MediaPipeline · 색 공간 차이를 허용하고 계속 진행"]
  v3["MediaPipeline · 조정 포맷을 남기고 -EINVAL 반환"]
  v1 -->|"일치"| v2
  v1 -->|"불일치"| v3
~~~
