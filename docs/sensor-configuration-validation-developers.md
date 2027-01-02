# 센서 모드의 선택과 적용

앱이 1920×1080 영상을 요청해도 센서는 더 큰 크기로 영상을 내보낼 수 있으므로, 센서가 내보낼 크기와 포맷을 정하는 센서 모드 선택이 필요합니다. RkISP1에서 앱이 요청한 출력 포맷을 `tryFormat()`으로 시험하는 곳은 앱에 전달할 영상을 받는 장치의 접근 지점인 영상 노드입니다. 이 시험이 성공해도 센서가 내보낼 포맷까지 적용된 것은 아닙니다.

시험은 현재 설정을 바꾸지 않습니다. 실제 설정을 적용할 때는 영상 노드와 센서를 구분하고, 각 장치의 `setFormat()`이 돌려준 크기와 포맷을 그 장치에 요청한 값과 대조합니다. 실패하면 먼저 실패한 호출을 확인합니다. 센서 포맷을 설정하기 전에 바꾼 반전 상태나 RkISP1의 링크가 남을 수 있습니다. Raspberry Pi에서는 센서 설정 전에 버퍼를 해제하므로 재할당 경로도 확인합니다. 앱이 먼저 `validate()`의 조정 결과를 확인하십시오. `configure()` 안에서 다시 검사할 때는 `Valid`만 통과하며 `Adjusted`도 `-EINVAL`로 거절됩니다.

센서 모드는 센서가 내보내는 영상의 크기와 포맷 같은 조건입니다. 앱이 받을 스트림 크기와 다를 수 있습니다. 앱은 `SensorConfiguration`으로 센서 조건을 요청할 수 있고, 장치별 처리를 맡은 핸들러가 적용 경로를 정합니다. RkISP1과 Raspberry Pi는 지정된 설정을 `applyConfiguration()`으로 적용하지만 imx8-isi는 검증 중 계산한 센서 포맷을 `setFormat()`에 넘깁니다.

앱이 센서 조건을 지정하지 않으면 핸들러가 센서 포맷을 선택합니다. 따라서 앱에 보이는 출력 크기만으로 센서 모드를 단정할 수 없습니다.

핸들러는 선택을, `CameraSensor`는 센서 제어를 맡으므로 차이가 생긴 지점을 선택과 적용으로 나누어 추적할 수 있습니다.

지정한 값이 반영되는지는 대상 핸들러의 `configure()`에서 확인하십시오. 실제 포맷은 마지막에 커널의 장치 드라이버가 정하므로 반환값과 돌려받은 포맷도 함께 확인해야 합니다.

[공개 API와 장치별 처리의 책임 · 파이프라인 핸들러](index.md#fig-architecture) · [포맷 후보 유무에 따른 설정과 오류 분기](#fig-developer-sensor-apply-configuration)
{: .chapter-route}

[센서 연결과 튜닝](sensor-configuration-validation-vendors.md)

## 스트림 요청에서 센서 설정까지의 담당 흐름 {#developer-sensor-format-overview}

앱은 카메라 출력 하나를 뜻하는 스트림의 설정을 `CameraConfiguration`에 담습니다. 장치별 처리는 파이프라인 핸들러가 맡으며, 여기서는 RkISP1과 Raspberry Pi를 살펴봅니다. 센서 뒤의 ISP는 센서의 원시 데이터를 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.

정상 동작은 다음 순서로 진행합니다.

1. 앱이 `validate`를 호출해 설정을 검증합니다. 결과는 그대로 유효한 `Valid`, 값을 조정한 `Adjusted`, 구성할 수 없는 `Invalid`로 나뉩니다.
2. 앱이 조정된 값을 확인합니다.
3. 앱이 `Camera::configure`를 호출해 설정을 적용합니다.
4. 파이프라인 핸들러가 센서와 나머지 장치를 설정합니다.

앱은 센서의 비트 깊이와 출력 크기를 직접 지정할 수도 있습니다. 비트 깊이는 픽셀 값 하나를 나타내는 비트 수입니다. 이렇게 지정하는 값 묶음의 이름은 `SensorConfiguration`입니다.

libcamera에서 센서를 다루는 객체는 `CameraSensor`입니다. RkISP1과 Raspberry Pi는 `SensorConfiguration`이 있으면 `applyConfiguration()`으로 적용합니다. 없으면 핸들러가 고른 포맷을 `setFormat()`에 넘깁니다. 앞에서 본 imx8-isi는 이 분기를 따르지 않습니다.

```text
validate: Application의 요청을 검증하고 필요하면 조정
Camera::configure: 다시 검증하고 Valid일 때만 진행
SensorConfiguration이 있으면: Sensor Object의 applyConfiguration 호출
없으면: 고른 Format으로 Sensor Object의 setFormat 호출
나머지 장치 설정: 순서는 Platform마다 다름
```

## 센서 모드의 결정 주체 {#developer-sensor-mode-model}

센서 모드는 센서가 내보내는 프레임의 조건입니다. 프레임은 영상 한 장입니다.

스트림 크기는 앱이 받으려는 최종 영상의 크기입니다. 센서 모드의 크기와 스트림 크기는 서로 다른 것이므로, 1920×1080 영상을 요청해도 센서는 더 큰 모드로 동작할 수 있습니다.

센서 모드를 정하는 주체는 상황에 따라 다릅니다.

- 앱이 `SensorConfiguration`을 채우면 비트 깊이와 출력 크기를 직접 지정합니다. 앱이 SensorConfiguration을 채운 경우, 이를 처리하는 핸들러는 일치하는 모드가 있는지 확인합니다. imx8-isi는 이 필드를 읽지 않고 스트림을 기준으로 결정합니다.
- 이 묶음을 채우지 않으면 파이프라인 핸들러가 요청한 스트림을 보고 센서 포맷을 고릅니다.
- 어느 경우든 실제 포맷은 마지막에 커널 드라이버가 받아서 정합니다. 커널 드라이버는 운영체제의 중심 부분에서 하드웨어를 움직이는 프로그램입니다.

### 픽셀 영역 선택과 축소의 참조 모델 {#developer-sensor-mode-model-part-1}

공식 문서는 앱이 센서를 정밀하게 제어할 수 있도록 공통 참조 모델을 제공한다고 설명합니다. 이 모델은 다음 순서로 화면을 만듭니다.

1. 픽셀 배열은 센서에 놓인 전체 픽셀의 격자입니다.
2. 아날로그 크롭은 그 활성 영역에서 읽어 낼 부분을 고릅니다.
3. 비닝은 같은 색의 인접 픽셀을 합치거나 평균해 크기를 줄입니다. 스키핑은 일부 픽셀을 건너뛰어 크기를 줄입니다.
4. 디지털 크롭은 축소한 데이터의 일부를 다시 잘라 냅니다.
5. 센서가 결과를 출력합니다.

### 픽셀 배열부터 프레임 출력까지의 영역 변화 {#fig-developer-sensor-mode-model}

공식 문서의 개념 모델입니다. 현재 applyConfiguration이 각 단계를 모두 설정한다는 뜻은 아닙니다.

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

설명을 위해 숫자를 가정하겠습니다. 4000×3000 픽셀 배열에서 아날로그 크롭으로 3840×2160을 고릅니다. 여기에 2×2 비닝을 적용하면 1920×1080이 됩니다. 디지털 크롭이 없으면 이 크기로 출력합니다.

### 여백과 픽셀 전송률에 따른 프레임 시간 {#developer-sensor-mode-model-part-2}

프레임 시간은 출력 너비에 수평 여백 HBLANK를 더한 줄 길이와 출력 높이에 수직 여백 VBLANK를 더한 프레임 길이를 곱한 뒤, 그 결과를 초당 픽셀 수인 픽셀 전송률로 나누어 구합니다.

예를 들어 HBLANK가 280, VBLANK가 45이고 픽셀 전송률이 초당 148,500,000 픽셀이라면 2200에 1125를 곱해 나눈 결과는 약 16.67ms입니다.

### 개념 모델과 현재 구현의 적용 범위 차이 {#developer-sensor-mode-model-part-3}

위 숫자는 특정 센서를 측정한 값이 아닙니다. 공식 문서의 픽셀 전송률 공식은 D-PHY에만 적용됩니다. D-PHY는 카메라와 칩 사이에서 영상 신호를 주고받는 물리 계층의 표준입니다.

개념 모델과 현재 구현은 같지 않습니다. `SensorConfiguration`에는 `analogCrop`, `binning`, `skipping` 필드가 있습니다. 그러나 센서에 설정을 적용하는 `applyConfiguration`은 이 값들을 센서에 설정하지 않습니다.

다음에는 원하는 모드의 비트 깊이와 출력 크기를 적어 두세요. 그 조합이 센서가 알려 주는 포맷 목록에 있는지 확인하세요.

## SensorConfiguration의 센서 적용 동작 {#developer-sensor-apply-configuration}

`applyConfiguration`은 센서 객체가 `SensorConfiguration`을 장치에 적용하는 함수입니다. 구조체에 값을 담는 것과 센서에 적용하는 것은 다른 일입니다.

### isValid의 필드 검사 범위 {#developer-sensor-apply-configuration-part-1}

설정이 채워졌는지는 `SensorConfiguration::isValid` 함수가 확인합니다. 검사하는 것은 다음뿐입니다.

- `bitDepth`, `binX`, `binY`, 네 개의 odd·even increment가 0이 아닌지 검사합니다.
- `outputSize`가 비어 있지 않은지 검사합니다.

`analogCrop`, 센서의 지원 여부, 값들 사이의 계산이 맞는지는 검사하지 않습니다. 클래스 주석은 모든 필드를 채워야 한다는 방향을 할 일(todo)로 적고 있습니다. 이 내용은 현재 함수의 동작과 구분해야 합니다.

### 비트 깊이와 출력 크기 기반의 포맷 설정 {#developer-sensor-apply-configuration-part-2}

센서를 구현한 클래스는 `CameraSensorRaw`와 `CameraSensorLegacy` 두 가지입니다. 두 클래스의 적용 함수는 같은 순서로 동작합니다.

1. `isValid`를 확인합니다.
2. `bitDepth`가 같은 베이어 미디어 버스 코드만 남깁니다. 미디어 버스 코드는 하드웨어 블록 사이의 데이터 포맷을 나타내는 값이고, 베이어는 센서의 빨강, 초록, 파랑 픽셀 배열을 뜻합니다.
3. 남은 code에서 너비와 높이가 `outputSize`와 정확히 같은 크기를 찾습니다.
4. `setFormat`으로 반전과 subdev 포맷을 설정합니다. 반전은 영상을 좌우나 상하로 뒤집는 동작이고, subdev는 센서 같은 부품을 따로 제어하는 장치입니다.

앞의 세 단계에서 유효한 설정이나 후보를 얻지 못하면 `-EINVAL`을 돌려줍니다. `EINVAL`은 값이나 요청이 올바르지 않다는 오류 이름입니다.

### 포맷 후보 유무에 따른 설정과 오류 분기 {#fig-developer-sensor-apply-configuration}

반전을 지원하지 않으면 반전 설정 없이 포맷을 설정합니다. isValid 실패도 `-EINVAL`입니다.

유효한 설정에서 요청한 비트 깊이에 맞는 code와 정확한 출력 크기의 후보가 없으면 `-EINVAL`을 반환합니다. 반전을 지원하지 않으면 반전 설정 없이 포맷을 설정합니다.

`setFormat`이 성공해도 이 함수는 드라이버가 돌려준 code와 크기를 선택한 값과 비교하지 않으므로 호출자가 확인해야 합니다. `sensorFormat`을 제공했다면 성공 시 실제 적용 포맷이 그곳에 반환됩니다. 반전으로 베이어 순서와 code가 바뀔 수도 있습니다.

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

적용 함수가 설정에서 사용하는 값은 `bitDepth`와 `outputSize`입니다. 뒤집기 방향은 별도의 `transform` 인자로 받습니다. Transform은 회전이나 뒤집기처럼 영상의 방향에 적용할 변환입니다.

### 검증 단계와 적용 단계의 포맷 선택 차이 {#developer-sensor-apply-configuration-part-3}

센서 설정이 있으면 RkISP1과 Raspberry Pi의 `configure`는 포맷을 담는 변수의 포인터를 `applyConfiguration`에 넘깁니다. 적용에 성공하면 적용 함수가 비트 깊이와 정확한 크기를 기준으로 다시 고른 결과로 그 변수를 덮어씁니다.

검증에서는 `getFormat`이나 `findBestFormat`이라는 선택 함수를 씁니다. 선택 규칙이 다르므로, 검증에서 고른 code와 적용한 code가 같다고 가정하지 않습니다.

### 성공 반환값과 실제 적용 포맷의 불일치 {#developer-sensor-apply-configuration-part-4}

- 크기 탐색의 `break`는 안쪽 반복만 끝냅니다. 같은 크기를 지원하는 code가 여럿이면 목록에서 마지막 code가 남습니다.
- 드라이버가 크기나 code를 바꾸어 돌려주어도 `V4L2Subdevice::setFormat`은 0을 반환할 수 있습니다. 적용 함수는 돌려받은 값을 요청과 다시 비교하지 않습니다.
- 출력 인자 `sensorFormat`은 성공한 경우에만 기록됩니다.

따라서 반환값 0만으로 요청한 모드가 그대로 적용되었다고 판단하면 안 됩니다. 다음에는 적용 뒤의 `sensorFormat`에서 code와 크기를 읽어 요청과 비교하세요.

code를 비교할 때에는 반전의 영향을 고려해야 합니다. 센서에 따라 반전을 적용하면 베이어 순서가 바뀌고, code도 달라질 수 있습니다. `CameraSensorRaw`의 소스 주석은 방향 변환으로 베이어 순서가 바뀐 경우에 실제 적용 포맷을 돌려주는 것이 의미가 있다고 적고 있습니다. 그러므로 code가 다르다는 사실만으로는 오류인지 판단할 수 없습니다.

## RkISP1의 출력 경로 포맷과 센서 포맷 결정 {#developer-rkisp1-path-format}

RkISP1의 Main Path와 Self Path는 지원하는 출력 포맷과 크기가 다를 수 있습니다. 각 경로의 출력 조건과 두 경로에 영상을 공급할 센서의 포맷을 나누어 살펴봅니다. · [두 출력 경로의 배정 순서](stream-candidates-pipeline-limits-developers.md#dev-rkisp1-paths)

### 스트림 조합 검증과 경로 배정 {#developer-rkisp1-path-format-part-1}

RkISP1의 스트림 설정 전체는 `RkISP1CameraConfiguration::validate` 함수가 검증합니다. 다음 순서로 동작합니다.

1. 센서 설정이 있으면 `isValid` 검사와 비트 깊이 검사를 합니다. `isValid`를 통과하지 못하거나 비트 깊이가 8, 10, 12가 아니면 `Invalid`입니다.
2. 스트림 수를 경로 수에 맞춥니다.
3. RAW와 처리 영상이 섞여 있으면 첫 스트림의 종류에 맞춰 정리합니다. RAW는 ISP가 처리 영상 포맷으로 바꾸기 전의 센서 베이어 데이터입니다. 두 종류는 동시에 촬영할 수 없습니다.
4. 스트림마다 경로를 배정합니다.

### RkISP1Path의 RAW 후보 선택과 크기 검사 {#developer-rkisp1-path-format-part-2}

출력 경로 하나를 다루는 객체는 `RkISP1Path`입니다. 이 객체의 `validate` 함수는 경로가 지원하는 포맷 목록을 앞에서부터 하나씩 확인합니다. 그러면서 요청 포맷을 찾는 일과 RAW 후보를 모으는 일을 함께 합니다. RAW 후보는 요청한 RAW 포맷을 쓸 수 없을 때 대신 고를 수 있는 포맷입니다.

센서가 지원하는 RAW 포맷만 후보로 삼습니다. 센서 설정이 있으면 그중에서 비트 수가 설정의 비트 깊이와 같은 포맷만 남깁니다. 센서 설정이 없으면 비트 수로 후보를 거르지 않습니다.

요청 포맷이 위 조건을 통과하고 목록의 항목과 일치하면 확인을 멈춥니다. 따라서 목록에서 그 뒤에 있는 RAW 포맷은 후보에 들어가지 않습니다.

요청한 RAW 포맷이 위 조건에 맞지 않으면 탐색은 그 포맷에서 멈추지 않고 뒤의 포맷을 계속 확인합니다. 이렇게 제외된 요청 포맷은 지원하지 않는 포맷으로 처리합니다.

아래 표의 `NV12`는 처리 영상 포맷의 하나입니다. 영상 노드는 운영체제가 제공하는 영상 장치 접근 지점이고, `tryFormat`은 이 장치에 포맷을 시험하는 호출입니다.

| 상황 | 처리 결과 |
| --- | --- |
| 센서 설정이 있고, 비트 수가 맞는 RAW 후보가 없습니다 | `Invalid`입니다 |
| 요청 포맷을 지원하지 않고, RAW 요청이며 RAW 후보가 있습니다 | 후보 중 비트 수가 가장 큰 RAW로 바꿉니다 |
| 요청 포맷을 지원하지 않고, 그 밖의 경우입니다 | `NV12`로 바꿉니다 |
| 센서 설정이 있는 RAW 경로에서 센서 조회 크기가 `outputSize`와 다릅니다 | `Invalid`입니다 |
| 센서 설정이 있는 처리 영상 경로에서 크기가 경로 해상도를 넘거나 조회 결과와 다릅니다 | `Invalid`입니다 |
| 센서 설정이 없고 크기가 맞지 않습니다 | 크기를 조정합니다 |

`NV12`를 대신 쓰는 이유는 모든 버전의 ISP가 두 경로에서 이 포맷을 지원하기 때문입니다.

지원하지 않는 RAW 요청을 대신할 포맷은 RAW 후보에서 고릅니다. 센서 설정이 있으면 이 후보는 설정의 비트 깊이에 맞는 포맷뿐입니다. 그래서 10-bit 센서 설정을 주고 12-bit RAW 스트림을 요청하면 바로 실패하지 않을 수 있습니다. 경로가 10-bit RAW 포맷으로 바꾸고 `Adjusted`를 돌려줄 수 있습니다.

### RAW 후보와 크기 검사에서 포맷 시험까지의 분기 {#fig-developer-rkisp1-path-format}

센서 설정이 있는 경우만 나타냈습니다. tryFormat 호출이 실패해도 `Invalid`입니다.

~~~mermaid
flowchart TB
  v1["RkISP1Path · RAW 후보 선택"]
  v2["RkISP1Path · RAW 후보가 없어 Invalid 반환"]
  v3["RkISP1Path · 센서 크기 대조"]
  v4["RkISP1Path · 크기 조건 불일치로 Invalid 반환"]
  v5["영상 노드 · tryFormat"]
  v1 -->|"없음"| v2
  v1 -->|"있음"| v3
  v3 -->|"불일치"| v4
  v3 -->|"통과"| v5
~~~

센서 조회에는 센서 객체의 `getFormat`을 씁니다. 센서 구현이 `CameraSensorRaw`이면 정확히 같은 크기만 찾지 않습니다. 요청 이상의 크기 중 가로세로 비율이 가깝고 면적 차이가 작은 것을 고릅니다. 센서 설정이 있으면 경로가 조회 결과와 `outputSize`를 다시 비교합니다.

### 경로 크기를 반영한 구성 공통의 센서 포맷 {#developer-rkisp1-path-format-part-3}

경로 배정이 끝나면 구성 전체에서 센서 포맷을 한 번 고릅니다. 첫 스트림이 RAW면 그 포맷의 code를 쓰고, 아니면 RAW code 전체를 후보로 삼습니다.

크기 인자는 `accumulatedSensorSize`라는 변수입니다. 스트림 검증에 성공할 때마다 기존 값과 해당 경로의 크기를 `std::max`로 비교해 갱신합니다.

Dewarper는 ISP 출력 뒤에서 렌즈 왜곡 보정 등을 하는 장치입니다. Dewarper를 쓰는 경우에도 이 변수에는 최종 출력 크기로 되돌리기 전의 경로 크기를 사용합니다.

크기 상한은 Main Path의 최대 해상도입니다. 조회한 크기가 비어 있으면 크기만 센서 해상도로 채우며, code까지 채우지는 않습니다.

센서 설정이 있으면 `configure`는 여기서 고른 포맷을 적용 code로 쓰지 않습니다. `applyConfiguration`이 다시 고른 값으로 덮어쓰므로 두 code가 같다고 가정하지 않습니다.

### 크기·포맷 목록과 RAW 후보의 경계 조건 {#developer-rkisp1-path-format-part-4}

`RkISP1Path::filterSensorResolution`은 경로의 ISP 한도를 넘는 센서 크기를 걸러 내고 남은 목록의 마지막 항목을 돌려주는 함수입니다.

모든 센서 크기가 한도를 넘는 경우를 막는 코드는 보이지 않습니다. 이때는 빈 목록에 `back()`을 호출하게 될 수 있습니다.

드라이버가 열거한 포맷 목록이 비어 있으면 이 경로에서는 기본 포맷 목록을 대신 사용합니다. 해상도 한도는 경로에 미리 지정한 값을 유지합니다.

센서 설정이 있는 상태에서 처리 영상 포맷을 요청할 때도 포맷 목록 확인은 요청 포맷에서 끝납니다. 요청한 처리 영상 포맷이 비트 수가 맞는 RAW보다 목록에서 먼저 나오면, 그 RAW는 확인되지 않아 RAW 후보가 빈 채로 남습니다. 이때는 처리 영상을 요청했더라도 위 표의 첫 번째 상황에 해당하여 `Invalid`가 될 수 있습니다.

다음에는 `accumulatedSensorSize`가 갱신되는 위치에서 어떤 스트림의 크기가 반영되는지 확인하세요.

## Raspberry Pi의 점수 기반 센서 포맷 검증 {#developer-raspberry-pi-validation}

Raspberry Pi의 스트림 설정은 `RPiCameraConfiguration::validate` 함수가 검증합니다. 먼저 기준이 되는 비트 깊이와 크기를 다음 우선순위로 정합니다.

1. 센서 설정이 있으면 그 값을 씁니다.
2. 없으면 가장 큰 RAW 스트림의 비트 깊이와 크기를 씁니다.
3. RAW 스트림도 없으면 기본 비트 깊이와 가장 큰 출력 스트림의 크기를 씁니다.

다음으로 `findBestFormat` 함수가 센서 포맷 후보마다 점수를 매깁니다. 이 함수는 `CameraData` 객체에 속합니다. 점수가 낮을수록 좋습니다.

점수에는 너비, 높이, 가로세로 비율의 차이를 반영합니다. 비트 수 차이에도 벌점을 더합니다. 요청보다 작은 후보는 큰 후보보다 불리합니다.

예를 들어 너비 1920을 요청했다고 가정합니다. 후보 너비 2028의 너비 점수는 27이고, 1640의 너비 점수는 560입니다.

그다음 RAW 스트림의 베이어 순서를 방향 변환에 맞게 고칩니다. 이어서 플랫폼별 검증 함수인 `platformValidate`를 실행합니다.

마지막으로 영상 노드에서 `tryFormat`을 호출합니다. 돌려받은 결과는 스트림 설정에 반영합니다.

### 기준 결정부터 영상 노드 시험까지의 흐름 {#fig-developer-raspberry-pi-validation}

성공 경로의 주요 순서입니다. RAW 베이어 순서 조정은 platformValidate 앞에서 이루어집니다.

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

### SensorConfiguration 유무별 일치 조건과 적용 포맷 {#developer-raspberry-pi-validation-part-1}

센서 설정이 있으면 고른 포맷의 비트 깊이와 크기가 설정과 정확히 같아야 합니다. 다르면 `Invalid`입니다. 설정이 없으면 이 비교를 하지 않습니다. 그래서 정확히 같은 크기가 센서에 없어도 검증이 통과할 수 있습니다.

설정이 없으면 `configure`가 점수로 고른 포맷을 센서의 `setFormat`에 넘깁니다.

설정이 있으면 점수로 고른 code는 적용 code를 정하지 않습니다. `configure`에서 `applyConfiguration`이 다시 고른 값으로 덮어쓰기 때문입니다. 두 선택 규칙이 다르므로 code가 같다고 가정하지 않습니다.

### 동점 후보 선택과 프레임 속도 미반영 {#developer-raspberry-pi-validation-part-2}

점수가 같으면 나중에 평가한 후보가 남습니다. 이 함수의 점수에는 프레임 속도 항목이 없습니다. 프레임 속도는 1초에 만드는 프레임의 수입니다.

RAW 스트림과 출력 스트림은 별도 목록에 담습니다. 두 종류를 섞는 동작을 바꿀 때에는 `platformValidate`까지 읽으시기 바랍니다.

다음으로 검증 로그의 `Format`과 `Score`를 보고 어떤 후보가 왜 선택되었는지 확인하세요.

## tryFormat 시험과 setFormat 적용의 차이 {#developer-try-versus-set-format}

`tryFormat()`은 포맷을 시험하고 `setFormat()`은 장치에 적용합니다. 검증 결과가 `Valid`여도 `configure()`가 실패할 수 있으므로 적용 후 반환된 포맷을 확인합니다.

| 대상 | 시험 | 적용 |
| --- | --- | --- |
| 센서 subdev | `TryFormat`으로 포맷만 시험합니다 | 반전 설정 항목을 먼저 바꾼 뒤 포맷을 설정합니다 |
| RkISP1 영상 노드 | 호출이 실패하면 `Invalid`이고, 성공하면 `stride`와 `frameSize`를 옮깁니다 | 결과의 크기나 FourCC가 다르면 `-EINVAL`입니다 |
| Raspberry Pi 영상 노드 | 돌려받은 포맷을 스트림 설정에 반영합니다 | 플랫폼별 설정 단계에서 진행합니다 |

`stride`는 영상 한 줄의 시작부터 다음 줄의 시작까지의 바이트 수입니다. FourCC는 픽셀 포맷을 식별하는 네 문자 코드입니다.

### Camera::configure의 Valid 진행 조건 {#developer-try-versus-set-format-part-1}

`Camera::configure`는 각 스트림 연결을 지운 뒤 `validate`를 호출합니다. 결과가 `Valid`가 아니면 `Adjusted`도 `-EINVAL`로 거절합니다. 그러므로 앱은 먼저 `validate`를 직접 호출해 조정된 값을 확인해야 합니다.

### 검증에서 드러나지 않는 적용 오류 {#developer-try-versus-set-format-part-2}

RkISP1 검증은 `tryFormat`이 제안한 크기와 FourCC를 비교하지 않습니다. `Adjusted` 여부도 시험 전에 정한 설정과 원래 요청을 비교해 판단합니다.

따라서 드라이버가 다른 값을 제안해도 검증에서는 드러나지 않을 수 있습니다. 다만 시험에서 값이 달랐다고 해서 적용이 반드시 실패한다고 단정할 수는 없습니다.

RkISP1과 Raspberry Pi의 검증 코드에는 센서의 `tryFormat`이나 `applyConfiguration` 호출이 보이지 않습니다. 반전 설정이나 subdev 포맷 설정의 오류는 적용 단계에서 처음 나타날 수 있습니다.

반전을 먼저 설정하므로, 뒤의 포맷 설정이 실패하면 반전 값만 바뀐 채 남을 수 있습니다.

다음에는 로그를 먼저 보고, `validate` 결과에서 난 오류와 `configure` 안의 장치 설정에서 난 오류를 구분하세요.

## RkISP1의 미디어 링크·센서·경로 설정과 실패 상태 {#developer-rkisp1-configure-failure}

검증한 구성을 RkISP1 장치에 적용하는 함수는 `PipelineHandlerRkISP1::configure`입니다. 센서보다 미디어 링크를 먼저 설정합니다. 미디어 링크는 장치의 데이터 연결 지점을 서로 잇는 연결입니다.

적용 순서는 다음과 같습니다.

1. `initLinks`로 미디어 링크를 설정합니다.
2. 센서 설정이 있으면 `applyConfiguration`, 없으면 `setFormat`을 호출합니다.
3. Internal 파이프와 ISP를 설정합니다. Internal 파이프는 센서부터 ISP까지 영상 데이터가 지나가는 장치와 미디어 링크의 묶음입니다.
4. 스트림마다 경로를 설정합니다. Dewarper를 쓰는 Main Path는 Dewarper를 먼저 설정합니다.

### 미디어 링크 설정 이후의 센서 성패별 흐름 {#fig-developer-rkisp1-configure-failure}

센서 실패 시점에는 미디어 링크 설정 단계를 이미 지난 상태입니다.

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

### 실패 단계별 미디어 링크·크기 조절기 잔여 설정 {#developer-rkisp1-configure-failure-part-1}

센서 단계가 실패해도 앞서 변경한 미디어 링크를 되돌리는 코드는 해당 함수에서 보이지 않습니다. 따라서 장치가 호출 전 그대로라고 가정할 수 없습니다.

경로 단계에서 실패하면 센서와 ISP 설정은 이미 끝난 상태입니다.

한 경로 안에서는 크기 조절기를 설정한 뒤 영상 노드를 설정합니다. 크기 조절기는 ISP가 보낸 영상을 자르거나 크기를 바꾸는 장치입니다. 이 순서 때문에 마지막 포맷 비교에서 실패하면 크기 조절기 설정이 남을 수 있습니다.

다음에는 마지막 성공 로그를 찾아 센서, ISP, 경로 중 어느 단계에서 멈추었는지 확인하세요. 장치와 미디어 링크의 연결 관계를 나타내는 미디어 그래프에서 미디어 링크 상태도 함께 확인하세요.

## Raspberry Pi의 버퍼·센서·브리지 설정과 실패 상태 {#developer-raspberry-pi-configure-failure}

Raspberry Pi의 구성을 장치에 적용하는 함수는 `PipelineHandlerBase::configure`입니다. 이 함수는 센서를 설정하기 전에 버퍼를 해제합니다. 버퍼는 영상 한 장의 데이터를 담는 메모리입니다.

같은 시점에 `External` 스트림 플래그도 지웁니다. 이후 순서는 다음과 같습니다.

1. 센서 설정이 있으면 `applyConfiguration`을 호출합니다. 없으면 검증에서 `findBestFormat`으로 고른 포맷을 `setFormat`에 넘깁니다. 어느 쪽이든 반환값이 0이 아니면 바로 반환합니다.
2. 플랫폼별 설정 함수인 `platformConfigure`를 실행합니다.
3. `configureIPA`를 실행합니다. IPA는 카메라 통계로 노출이나 색 같은 화질 설정값을 계산하는 모듈입니다.
4. 속성과 제어 정보를 갱신합니다. 제어는 드라이버의 설정값을 읽거나 바꾸는 항목입니다.
5. 브리지 장치의 미디어 링크와 패드 포맷을 설정합니다. 브리지는 센서와 영상 수신부 사이에서 영상 데이터를 이어 주는 중간 장치입니다. 패드는 장치에서 데이터가 들어오거나 나가는 연결 지점입니다.

### 버퍼 정리부터 브리지 설정까지의 흐름 {#fig-developer-raspberry-pi-configure-failure}

버퍼 정리가 센서 적용보다 먼저이고 브리지 설정이 마지막입니다. 센서 설정이 있으면 applyConfiguration을, 없으면 `setFormat`을 호출합니다.

~~~mermaid
flowchart TB
  v1["파이프라인 · 버퍼·플래그 정리"]
  v2["CameraSensor · 설정 적용 또는 setFormat"]
  v3["파이프라인 · 중단, 버퍼 복원 안 보임"]
  v4["플랫폼 · platformConfigure"]
  v5["IPA · configureIPA"]
  v6["브리지 · 미디어 링크·패드 설정"]
  v1 -->|"정리 뒤 적용"| v2
  v2 -->|"실패"| v3
  v2 -->|"성공"| v4
  v4 -->|"IPA 설정"| v5
  v5 -->|"마지막 설정"| v6
~~~

### 실패 단계에 따른 버퍼와 브리지 상태 {#developer-raspberry-pi-configure-failure-part-1}

어느 단계에서 실패해도 해제한 버퍼와 지운 플래그를 복원하는 코드는 보이지 않습니다. 그러므로 실패한 뒤에 이전 버퍼를 계속 쓸 수 있다고 가정하면 안 됩니다.

브리지 설정은 마지막 단계입니다. 센서나 IPA 단계에서 실패하면 브리지 설정은 아직 실행되지 않은 상태입니다.

반대로 브리지의 패드 포맷 설정에서 실패하면 센서, 플랫폼, IPA 설정과 일부 미디어 링크 변경이 남을 수 있습니다. 미디어 링크를 켜고 끄는 `setEnabled`의 반환값은 이 부분에서 검사하지 않습니다.

RkISP1은 센서 반환값이 음수일 때 중단하고, Raspberry Pi는 0이 아니면 중단합니다. 이 조건을 바꿀 때에는 하위 함수의 반환 규칙을 확인하세요.

다음에는 실패 뒤의 코드가 이전 버퍼를 다시 사용하지 않는지 확인하세요. 구성과 버퍼 할당을 다시 수행하는 흐름도 점검하세요.

## 새 센서의 통합 요구사항과 시험 범위 {#developer-sensor-exceptions-test-scope}

새 센서를 통합할 때는 드라이버 요구사항과 시험이 확인하는 범위를 따로 봐야 합니다. 센서가 지원 목록에 있어도 플랫폼별 검증 상태까지 알 수 있는 것은 아닙니다.

### Selection API 지원과 필수 제어 조건 {#developer-sensor-exceptions-test-scope-part-1}

공식 문서는 일관된 센서 인터페이스를 제공하려는 목적으로 드라이버 요구사항을 설명합니다. 사각형 범위를 조회하거나 지정하는 Selection API는 선택 사항이며, 앞으로 필수가 될 예정이라고 밝힙니다.

구현의 조건은 더 엄격할 수 있습니다.

- `CameraSensorRaw`는 `ANALOGUE_GAIN`, `CAMERA_ORIENTATION`, `EXPOSURE`, `HBLANK`, `PIXEL_RATE`, `VBLANK` 제어 중 하나라도 없으면 `-EINVAL`로 실패합니다. 픽셀 배열의 크롭 정보를 읽지 못해도 실패합니다.
- `CameraSensorLegacy`는 rotation 제어가 없으면 DEBUG 로그를 남깁니다. Bayer 센서에서 ANALOGUE_GAIN, EXPOSURE, HBLANK, PIXEL_RATE, VBLANK 중 하나라도 없으면 -EINVAL로 실패하지만, orientation 누락만으로 실패한다고 단정할 수는 없습니다. orientation 제어가 없으면 경고를 남기고 오류 값을 `-EINVAL`로 둡니다.

### 드라이버·속성·튜닝 파일·영상 조건 점검 {#developer-sensor-exceptions-test-scope-part-2}

새 센서는 다음 항목을 각각 **확인함**, **미확인**, **해당 없음**으로 기록하시기 바랍니다.

| 점검 항목 | 확인할 내용 |
| --- | --- |
| 커널 드라이버 | 필수 제어와 selection을 제공하는지 확인합니다 |
| `CameraSensorHelper`와 센서 속성 | 게인 변환과 속성이 등록되었는지 확인합니다 |
| 튜닝 파일 | 사용할 플랫폼의 파일이 있는지 확인합니다 |
| 영상 조건 | 필요한 해상도와 프레임 속도가 가능한지 확인합니다 |

`CameraSensorHelper`는 센서의 게인 설정 코드와 실제 배율을 변환하며, 튜닝 파일은 영상 처리를 조정하는 값을 담습니다.

### camera-sensor와 bayer-format의 확인 범위 {#developer-sensor-exceptions-test-scope-part-3}

- `camera-sensor` 시험은 가상 미디어 드라이버인 `vimc`의 센서를 사용합니다. 모델명, code, 크기, 해상도, `getFormat`의 선택을 비교하고, 렌즈 장치가 있으면 초점 설정도 확인합니다.
- `bayer-format` 시험은 베이어 포맷의 처리를 확인하며 센서 적용을 확인하지는 않습니다.

### 크기·제어·적용 실패의 추가 시험 사례 {#developer-sensor-exceptions-test-scope-part-4}

다음에는 아래 상황을 각각 별도 시험 사례로 만들고 반환값과 남은 상태를 확인하세요.

- 지원하지 않는 출력 크기를 요청합니다.
- 필수 제어가 없습니다.
- 시험에 성공한 뒤 적용에 실패합니다.
- RkISP1에서 모든 센서 크기가 경로 한도를 넘어 크기 목록이 빕니다.

## 적용 결과 비교 추가의 영향과 회귀 시험 {#reader-guide}

| 확인할 것 | 이 장에서 볼 내용 |
|---|---|
| 책임을 나눈 효과 | 파이프라인 핸들러의 포맷 선택과 센서 구현의 포맷 적용을 나누어 살피면, 선택 규칙의 문제와 장치에 설정할 때의 문제를 따로 좁힐 수 있습니다. |
| 처음 열 코드 | `CameraSensorRaw::applyConfiguration`을 먼저 열고, 같은 순서로 동작하는 `CameraSensorLegacy::applyConfiguration`을 이어서 확인하세요. |
| 변경 예시 | 돌려받은 code나 크기가 요청과 다를 때 실패로 처리해야 한다면, 두 적용 함수에서 `setFormat` 뒤의 결과를 비교하세요. 반전에 따른 베이어 순서 변화를 허용할지도 함께 정하세요. |
| 영향 범위 | 새 오류를 반환하는 시점에는 반전과 센서 포맷이 이미 바뀌었을 수 있고, RkISP1의 미디어 링크 변경이나 Raspberry Pi의 버퍼 해제도 앞서 실행된 상태입니다. |
| 회귀 시험 | 드라이버가 다른 크기를 돌려주는 시험 사례를 만들어 새 오류가 반환되는지와 남은 장치 상태를 확인하세요. 요청과 같은 크기를 돌려주는 사례는 계속 성공하는지도 시험하세요. |

[SensorConfiguration의 센서 적용 동작](#developer-sensor-apply-configuration)

[제어 적용 지연](frame-control-history-developers.md)

[자동 노출 값 결정](auto-exposure-isp-features-developers.md)
