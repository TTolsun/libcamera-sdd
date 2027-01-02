# 센서 모드의 선택과 적용

미리보기에서 1920×1080 영상을 요청해도 센서가 내보내는 영상은 더 클 수 있습니다. 센서 모드 선택은 사진 한 장의 재료가 되는 영상의 크기와 포맷을 정하며, 앱이 받는 최종 크기와는 별도로 살펴봐야 합니다.

[설정과 Request 객체의 참조와 수명](index.md#fig-objects) · [픽셀 배열부터 프레임 출력까지의 영역 변화](#fig-developer-sensor-mode-model)
{: .chapter-route}

## 출력 크기와 센서 모드의 차이 {#developer-sensor-format-overview}

앱이 받는 스트림은 카메라 출력 하나를 뜻하고, 센서 모드는 센서가 내보내는 프레임 곧 영상 한 장의 크기와 포맷 같은 조건입니다. 센서 뒤의 영상 처리 장치인 ISP가 원시 데이터를 사용할 수 있는 영상으로 바꾸므로, 스트림 크기만 보고 센서 모드를 단정할 수 없습니다.

센서 영역을 설명하는 공통 참조 모델에서는 전체 픽셀 격자에서 읽을 부분을 고르고, 이웃 픽셀을 합치거나 일부를 건너뛰어 줄인 뒤 다시 잘라낼 수 있습니다. 예를 들어 3840×2160 영역을 2×2로 합치면 1920×1080이 되지만, 이는 설명을 위한 가정이며 실제 센서의 측정값은 아닙니다.

이 모델의 모든 단계가 현재 적용 함수에서 설정되는 것은 아닙니다. SensorConfiguration에 아날로그 크롭과 비닝, 스키핑 필드가 있어도 `applyConfiguration()`은 이 값들을 센서에 설정하지 않습니다.

### 픽셀 배열부터 프레임 출력까지의 영역 변화 {#fig-developer-sensor-mode-model}

~~~mermaid
flowchart TB
  v1["센서 · 픽셀 배열 준비"]
  v2["센서 · 아날로그 크롭"]
  v3["센서 · 비닝·스키핑"]
  v4["센서 · 디지털 크롭"]
  v5["센서 · 프레임 출력"]
  v1 -->|"픽셀 영역"| v2
  v2 -->|"잘라낸 영역"| v3
  v3 -->|"축소 결과"| v4
  v4 -->|"최종 영역"| v5
~~~

[RAW 센서 드라이버 요구사항](pipeline-factory-handler-lifetime-vendors.md#vendor-driver-requirements)

## 센서 설정의 결정과 적용 {#developer-sensor-mode-model}

앱은 픽셀 값의 비트 수인 비트 깊이와 출력 크기를 SensorConfiguration으로 지정할 수 있습니다. RkISP1과 Raspberry Pi는 이 설정이 있으면 `applyConfiguration()`으로 적용하고, 없으면 장치별 처리를 맡는 파이프라인 핸들러가 고른 포맷을 `setFormat()`에 넘깁니다. imx8-isi는 이 필드를 읽지 않고 스트림을 기준으로 계산한 센서 포맷을 `setFormat()`에 넘깁니다.

먼저 `CameraSensorRaw::applyConfiguration`을 열고 같은 순서로 동작하는 `CameraSensorLegacy::applyConfiguration`을 이어서 보세요. 두 함수는 `isValid()`로 일부 필드를 검사한 뒤 같은 비트 깊이의 베이어 포맷과 정확히 일치하는 출력 크기를 찾습니다. 베이어는 센서의 빨강, 초록, 파랑 픽셀 배열이며, 유효한 설정이나 후보가 없으면 `-EINVAL`을 반환합니다. 아래 그림의 반전 설정은 지원되는 경우에만 수행하며, 지원하지 않으면 반전 설정 없이 포맷을 설정합니다.

핸들러의 선택과 `CameraSensor`의 적용을 나누어 보면 후보를 고른 문제와 장치 설정 문제를 따로 좁힐 수 있습니다. 다만 적용 함수는 `setFormat()`이 돌려준 크기와 포맷을 선택한 값과 비교하지 않으므로, 성공 뒤 `sensorFormat`을 확인하고 영상 반전으로 베이어 순서가 달라질 가능성도 살펴야 합니다.

### 포맷 후보 유무에 따른 설정과 오류 분기 {#fig-developer-sensor-apply-configuration}

~~~mermaid
flowchart TB
  v1["CameraSensor · 설정값 확인"]
  v2["CameraSensor · code와 크기 선택"]
  v3["CameraSensor · 반전 설정"]
  v4["subdev · 포맷 설정"]
  v5["CameraSensor · -EINVAL 반환"]
  v1 -->|"유효"| v2
  v2 -->|"후보 있음"| v3
  v3 -->|"이어서 설정"| v4
  v2 -->|"후보 없음"| v5
~~~

## 영상 노드 시험과 센서 적용 {#developer-try-versus-set-format}

앱은 먼저 `validate()`를 호출해 조정된 설정을 확인해야 합니다. `Camera::configure()`는 설정을 다시 검증하고 `Valid`만 통과시키므로, 값이 조정된 `Adjusted`도 `-EINVAL`로 거절합니다. 검증을 통과해도 실제 장치 설정까지 성공한 것은 아닙니다.

RkISP1에서 `tryFormat()`을 호출하는 영상 노드는 앱에 전달할 영상을 받는 장치의 접근 지점입니다. 이 시험은 현재 설정을 바꾸지 않으며, 검증 코드는 시험에서 돌려준 크기와 픽셀 포맷 식별자인 FourCC를 비교하지 않습니다. 나중에 영상 노드의 `setFormat()`이 돌려준 크기나 FourCC가 요청과 다르면 적용은 `-EINVAL`로 실패합니다.

Raspberry Pi는 센서 설정이 있으면 그 값을, 없으면 가장 큰 RAW 스트림을, RAW도 없으면 가장 큰 출력 스트림을 기준으로 `findBestFormat()`에서 센서 포맷을 고릅니다. RAW는 처리 영상으로 바꾸기 전의 센서 데이터입니다. 이어 플랫폼 검증과 영상 노드의 `tryFormat()`을 거치며, 센서 설정이 있으면 선택한 비트 깊이와 크기가 그 설정과 정확히 같아야 합니다.

### 기준 결정부터 영상 노드 시험까지의 흐름 {#fig-developer-raspberry-pi-validation}

~~~mermaid
flowchart TB
  v1["설정 검증 · 기준 결정: 센서 설정, 가장 큰 RAW, 가장 큰 출력 순"]
  v2["CameraData · findBestFormat"]
  v3["설정 검증 · 설정 일치 확인"]
  v4["플랫폼 · platformValidate"]
  v5["video device · tryFormat과 반영"]
  v1 -->|"요청 조건"| v2
  v2 -->|"선택 포맷"| v3
  v3 -->|"검증 계속"| v4
  v4 -->|"스트림 시험"| v5
~~~

[RkISP1의 출력 경로 배정](stream-candidates-pipeline-limits-developers.md#dev-rkisp1-paths)

## 적용 실패 뒤의 장치 상태 {#developer-rkisp1-configure-failure}

RkISP1의 `PipelineHandlerRkISP1::configure`는 장치 사이의 데이터 연결인 미디어 링크를 먼저 설정하고 센서를 적용합니다. 센서 단계에서 실패해도 이 함수에는 앞서 바꾼 미디어 링크를 되돌리는 코드가 보이지 않습니다. 마지막 성공 로그와 미디어 링크 상태를 함께 확인해 멈춘 지점을 찾으세요.

센서의 `setFormat()`은 지원되는 경우 영상 반전을 먼저 설정하므로, 뒤의 포맷 설정이 실패하면 반전만 바뀐 채 남을 수 있습니다. RkISP1에서 경로 설정까지 진행했다면 센서와 ISP는 이미 설정되었고, 영상 노드의 최종 비교에서 실패할 때는 앞서 설정한 크기 조절기도 남을 수 있습니다.

Raspberry Pi의 `PipelineHandlerBase::configure`는 센서 설정 전에 영상 데이터를 담는 버퍼를 해제하고 External 플래그를 지웁니다. 실패 시 이를 복원하는 코드가 보이지 않으므로 이전 버퍼를 계속 사용한다고 가정하지 말고, 구성과 버퍼 할당을 다시 수행하는 흐름을 확인하세요. 브리지 설정에서 늦게 실패하면 센서와 플랫폼 설정, 일부 미디어 링크 변경도 남을 수 있습니다.

### 미디어 링크 설정 이후의 센서 성패별 흐름 {#fig-developer-rkisp1-configure-failure}

~~~mermaid
flowchart TB
  v1["파이프라인 · initLinks"]
  v2["CameraSensor · 센서 적용"]
  v3["파이프라인 · 중단, 미디어 링크 복원 안 보임"]
  v4["파이프라인 · 파이프·ISP 설정"]
  v5["RkISP1Path · 경로 설정"]
  v1 -->|"미디어 링크 뒤 센서"| v2
  v2 -->|"실패"| v3
  v2 -->|"통과"| v4
  v4 -->|"포맷 전달"| v5
~~~

[포맷 전파와 색 공간 검사](media-links-format-negotiation-developers.md#dev-format-propagation-and-color-space)
