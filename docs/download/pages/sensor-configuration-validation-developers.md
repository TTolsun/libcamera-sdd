# Sensor Mode의 선택과 적용

검토용 문서

tryFormat() 시험이 성공한 Format을 적용했는데 돌려받은 값이 예상과 다를 수 있습니다. 시험은 장치의 현재 설정을 바꾸는 적용과 다르므로 setFormat()의 결과를 다시 확인해야 합니다.

<details open>
<summary>이 문서의 용어: Format, Stream, SensorConfiguration, RkISP1 외 37개</summary>

- **Format**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 흘려보낼 수 있습니다.
- **Stream**: Stream은 카메라가 영상을 내보내는 출력 하나를 나타내는 Object입니다. Request는 이 출력에 사용할 Buffer와 Control 값을 담는 별도의 작업 단위입니다. 둘의 역할을 구분해 보세요.
- **SensorConfiguration**: Application이 Sensor의 Bit Depth, crop, 축소 방식, 출력 크기를 지정하는 설정 묶음입니다.
- **RkISP1**: Rockchip의 일부 칩 등에 들어가는 ISP와 이를 움직이는 Kernel Driver의 이름입니다. libcamera에는 이 ISP를 맡는 같은 이름의 Pipeline Handler가 있습니다.
- **API**: 프로그램이 다른 Software의 기능을 정해진 방식으로 요청하고 사용할 수 있게 하는 접점입니다.
- **Sensor**: 빛을 받아 Pixel 값으로 바꾸어 영상 데이터를 내보내는 부품입니다.
- **CameraConfiguration**: CameraConfiguration은 여러 StreamConfiguration을 순서대로 담아 함께 검증하는 Object입니다. CameraConfiguration::validate가 Adjusted를 반환하면 설정이 조정된 것입니다. 적용하기 전에 바뀐 내용을 확인하세요.
- **Pipeline Handler**: 장치 종류마다 다른 처리를 맡는 담당자입니다. 예를 들어 \`uvcvideo\` Handler는 USB 비디오 Class 카메라를 맡습니다.
- **ISP**: 이미지 Sensor가 내보낸 원시 데이터를 색 보정과 잡음 제거 등을 거쳐 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.
- **Bit Depth**: Pixel 값 하나를 나타내는 데 쓰는 비트 수입니다.
- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **Platform**: 카메라를 사용할 칩과 보드, 그 위에서 동작하는 Driver를 묶어 가리키는 말입니다.
- **Kernel**: 운영체제의 중심 부분입니다. 프로그램의 요청을 받아 Driver를 통해 Hardware를 움직입니다.
- **Pixel Array**: Sensor에 놓인 전체 Pixel의 격자입니다. 영상에 쓰지 않는 Pixel도 포함합니다.
- **Analog Crop**: Pixel Array의 활성 영역 가운데 Sensor가 읽어 내는 부분을 고르는 것입니다.
- **Binning**: 같은 색의 인접 Pixel 값을 평균하거나 합해 영상 크기를 줄이는 방식입니다.
- **Skipping**: 인접한 일부 Pixel을 읽지 않고 건너뛰어 영상 크기를 줄이는 방식입니다.
- **Digital Crop**: 영상 데이터에서 필요한 일부 영역을 잘라 내는 것입니다.
- **Pixel Rate**: Sensor 출력의 타이밍 계산에 쓰는 초당 Pixel 수입니다.
- **HBLANK**: 한 줄에서 보이는 Pixel 뒤에 더해지는 수평 여백입니다.
- **VBLANK**: 한 Frame에서 보이는 줄 뒤에 더해지는 수직 여백입니다.
- **D-PHY**: 카메라와 칩 사이에서 영상 신호를 주고받는 물리 계층의 표준입니다. MIPI가 정한 여러 물리 계층 가운데 하나입니다.
- **Media Bus Code**: Sensor와 Hardware 블록 사이에서 주고받는 데이터 Format을 나타내는 값입니다.
- **Flip**: 영상을 좌우 또는 상하로 뒤집는 동작입니다. Sensor에 따라 Bayer 순서가 바뀔 수 있습니다.
- **subdev**: Sensor처럼 영상 장치를 구성하는 부품을 사용자 공간에서 개별로 제어하도록 드러낸 V4L2 장치입니다.
- **EINVAL**: Function에 전달한 값이나 요청 내용이 올바르지 않을 때 이를 알리는 오류 이름이며, 반환값에는 음수 부호를 붙여 나타내기도 합니다.
- **Transform**: 회전이나 뒤집기처럼 영상의 방향에 적용할 변환입니다.
- **RAW**: Sensor가 내보낸 데이터를 완성된 영상 Format으로 처리하기 전의 영상 데이터입니다. Sensor에 따라 Bayer 데이터나 단색 데이터 등이 될 수 있습니다.
- **Video Node**: 프로그램이 영상 데이터를 주고받을 때 여는 V4L2 Device Node입니다.
- **Dewarper**: 렌즈 Distortion Correction 등을 위해 ISP 출력 뒤에서 영상을 다시 처리하는 장치입니다.
- **Media Link**: 한 장치의 Source Pad와 다른 장치의 Sink Pad를 잇는 연결이며, 활성화 상태를 Flag로 나타냅니다.
- **Internal Pipe**: RkISP1에서 영상 데이터가 Sensor부터 ISP까지 지나가는 장치와 Media Link의 묶음입니다. Pipeline Handler는 Sensor에 설정한 Format을 이 경로를 따라 ISP까지 전달합니다.
- **Resizer**: RkISP1의 출력 경로에서 ISP가 보낸 영상을 자르거나 크기를 바꾸는 장치입니다. 영상을 받는 Video Node 앞에 있습니다. i.MX8MP처럼 여기에서 자르기를 지원하지 않는 칩도 있습니다.
- **Media Graph**: 카메라를 이루는 장치와 Pad, Media Link의 연결 관계를 나타낸 Graph입니다.
- **Buffer**: 데이터를 담아 두는 Memory 영역입니다. 영상 전체가 항상 하나의 Buffer에 담긴다고 가정하지 말고, 용도와 Format에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.
- **Bridge**: Sensor와 영상 수신부 사이에 놓여 영상 데이터를 이어 주는 중간 장치입니다. Raspberry Pi의 구성에서는 여러 개가 이어져 있을 수 있습니다.
- **IPA**: 카메라에서 얻은 통계를 바탕으로 노출이나 색 같은 화질 설정값을 계산하는 Module입니다. 영상 처리 Algorithm이 이 계산을 수행합니다.
- **Pad**: 장치에서 데이터가 들어오거나 나가는 연결 지점입니다. 들어오는 쪽이 Sink Pad이고 나가는 쪽이 Source Pad입니다.
- **Selection API**: Sensor의 읽기 가능 영역, 활성 영역, crop 영역 같은 사각형 범위를 조회하거나 지정하는 V4L2 Interface입니다.
- **Tuning File**: 특정 Sensor와 Platform의 영상 처리를 조정하는 값을 담은 파일입니다.
- **CameraSensorHelper**: Sensor별 gain code와 실제 게인 배율을 서로 변환하는 구성 요소입니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

Sensor Mode는 Sensor가 내보내는 영상의 크기와 Format 같은 조건이며, Application이 받으려는 Stream 크기와 다를 수 있습니다. Application이 SensorConfiguration을 지정하지 않으면 Handler가 Sensor Format을 골라 CameraSensor의 setFormat()에 넘깁니다. 지정한 경우의 처리는 Handler마다 다릅니다. RkISP1은 applyConfiguration()으로 적용하지만, imx8-isi의 configure()는 검증 단계에서 계산한 Sensor Format을 setFormat()에 넘깁니다. 따라서 지정한 값이 반영되는지는 대상 Handler의 configure()에서 확인해 주십시오. 실제 Format은 마지막에 Kernel의 장치 Driver가 정하므로 반환값과 돌려받은 Format을 함께 확인해야 합니다. 선택은 Handler가, Sensor 제어는 CameraSensor가 맡아 차이가 생긴 지점을 선택과 적용으로 나누어 추적할 수 있습니다.

[공개 API와 장치별 처리의 책임 · Pipeline Handler](https://ttolsun.github.io/libcamera-sdd/index.html#fig-architecture) · [Format 후보 유무에 따른 설정과 오류 분기](#d1-fig-developer-sensor-apply-configuration)

[Sensor 연결과 튜닝](https://ttolsun.github.io/libcamera-sdd/sensor-configuration-validation-vendors.html)

## Stream 요청에서 Sensor 설정까지의 담당 흐름

Application은 카메라 출력 하나를 뜻하는 Stream의 설정을 CameraConfiguration에 담습니다. 장치별 처리는 Pipeline Handler가 맡으며, 여기서는 RkISP1과 Raspberry Pi를 살펴봅니다. Sensor 뒤의 ISP는 Sensor의 원시 데이터를 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.

정상 동작은 다음 순서로 진행합니다.

1. Application이 `validate`를 호출해 설정을 검증합니다. 결과는 그대로 유효한 `Valid`, 값을 조정한 `Adjusted`, 구성할 수 없는 `Invalid`로 나뉩니다.
2. Application이 조정된 값을 확인합니다.
3. Application이 `Camera::configure`를 호출해 설정을 적용합니다.
4. Pipeline Handler가 Sensor와 나머지 장치를 설정합니다.

Application은 Sensor의 Bit Depth와 출력 크기를 직접 지정할 수도 있습니다. Bit Depth는 Pixel 값 하나를 나타내는 비트 수입니다. 이렇게 지정하는 값 묶음의 이름은 `SensorConfiguration`입니다.

Sensor를 설정할 때 Pipeline Handler는 libcamera 안에서 Sensor를 다루는 Object의 Function을 호출합니다. 이 Object의 Class 이름은 `CameraSensor`입니다. 값 묶음이 있으면 `applyConfiguration` Function으로 적용합니다. 없으면 Pipeline Handler가 고른 Format을 `setFormat` Function에 넘깁니다.

```
validate: Application의 요청을 검증하고 필요하면 조정
Camera::configure: 다시 검증하고 Valid일 때만 진행
SensorConfiguration이 있으면: Sensor Object의 applyConfiguration 호출
없으면: 고른 Format으로 Sensor Object의 setFormat 호출
나머지 장치 설정: 순서는 Platform마다 다름
```

## Sensor Mode의 결정 주체

Sensor Mode는 Sensor가 내보내는 Frame의 조건입니다. Frame은 영상 한 장입니다.

Stream 크기는 Application이 받으려는 최종 영상의 크기입니다. Sensor Mode의 크기와 Stream 크기는 서로 다른 것이므로, 1920×1080 영상을 요청해도 Sensor는 더 큰 Mode로 동작할 수 있습니다.

Sensor Mode를 정하는 주체는 상황에 따라 다릅니다.

- Application이 `SensorConfiguration`을 채우면 Bit Depth와 출력 크기를 직접 지정합니다. Platform 코드는 맞는 Mode가 있는지 확인합니다.
- 이 묶음을 채우지 않으면 Pipeline Handler가 요청한 Stream을 보고 Sensor Format을 고릅니다.
- 어느 경우든 실제 Format은 마지막에 Kernel Driver가 받아서 정합니다. Kernel Driver는 운영체제의 중심 부분에서 Hardware를 움직이는 프로그램입니다.

### Pixel 영역 선택과 축소의 참조 모델

공식 문서는 Application이 Sensor를 정밀하게 제어할 수 있도록 공통 참조 모델을 제공한다고 설명합니다. 이 모델은 다음 순서로 화면을 만듭니다.

1. Pixel Array는 Sensor에 놓인 전체 Pixel의 격자입니다.
2. Analog Crop은 그 활성 영역에서 읽어 낼 부분을 고릅니다.
3. Binning은 같은 색의 인접 Pixel을 합치거나 평균해 크기를 줄입니다. Skipping은 일부 Pixel을 건너뛰어 크기를 줄입니다.
4. Digital Crop은 축소한 데이터의 일부를 다시 잘라 냅니다.
5. Sensor가 결과를 출력합니다.

### Pixel Array부터 Frame 출력까지의 영역 변화

공식 문서의 개념 모델입니다. 현재 applyConfiguration이 각 단계를 모두 설정한다는 뜻은 아닙니다.

```mermaid
flowchart TB
  v1["Sensor · Pixel Array 준비"]
  v2["Sensor · Analog Crop"]
  v3["Sensor · Binning·Skipping"]
  v4["Sensor · Digital Crop"]
  v5["Sensor · Frame 출력"]
  v1 -->|"Pixel 영역"| v2
  v2 -->|"잘라낸 영역"| v3
  v3 -->|"축소 결과"| v4
  v4 -->|"최종 영역"| v5
```

설명을 위해 가정한 숫자를 사용하겠습니다. 4000×3000 Pixel Array에서 Analog Crop으로 3840×2160을 고릅니다. 여기에 2×2 Binning을 하면 1920×1080이 됩니다. Digital Crop이 없으면 이 크기가 출력입니다.

### 여백과 Pixel Rate에 따른 Frame 시간

Frame 시간은 출력 너비에 수평 여백 HBLANK를 더한 줄 길이와 출력 높이에 수직 여백 VBLANK를 더한 Frame 길이를 곱한 뒤, 그 결과를 초당 Pixel 수인 Pixel Rate로 나누어 구합니다. 예를 들어 HBLANK가 280, VBLANK가 45이고 Pixel Rate가 초당 148,500,000 Pixel이라면 2200에 1125를 곱해 나눈 결과는 약 16.67ms입니다.

### 개념 모델과 현재 구현의 적용 범위 차이

위 숫자는 특정 Sensor를 측정한 값이 아닙니다. 공식 문서의 Pixel Rate 공식은 D-PHY에만 적용됩니다. D-PHY는 카메라와 칩 사이에서 영상 신호를 주고받는 물리 계층의 표준입니다.

개념 모델과 현재 구현은 같지 않습니다. `SensorConfiguration`에는 `analogCrop`, `binning`, `skipping` 필드가 있습니다. 그러나 Sensor에 설정을 적용하는 `applyConfiguration`은 이 값들을 Sensor에 설정하지 않습니다.

다음에는 원하는 Mode의 Bit Depth와 출력 크기를 적어 두세요. 그 조합이 Sensor가 알려 주는 Format 목록에 있는지 확인하세요.

## <a id="d1-developer-sensor-apply-configuration"></a>SensorConfiguration의 Sensor 적용 동작

`applyConfiguration`은 Sensor Object가 `SensorConfiguration`을 장치에 적용하는 Function입니다. Struct에 값을 담는 것과 Sensor에 적용하는 것은 다른 일입니다.

### isValid의 필드 검사 범위

설정이 채워졌는지는 `SensorConfiguration::isValid` Function이 확인합니다. 검사하는 것은 다음뿐입니다.

- `bitDepth`, `binX`, `binY`, 네 개의 odd·even increment가 0이 아닌지 검사합니다.
- `outputSize`가 비어 있지 않은지 검사합니다.

`analogCrop`, Sensor의 지원 여부, 값들 사이의 계산이 맞는지는 검사하지 않습니다. Class 주석은 모든 필드를 채워야 한다는 방향을 할 일(todo)로 적고 있습니다. 이 내용은 현재 Function의 동작과 구분해야 합니다.

### Bit Depth와 출력 크기 기반의 Format 설정

Sensor를 구현한 Class는 `CameraSensorRaw`와 `CameraSensorLegacy` 두 가지입니다. 두 Class의 적용 Function은 같은 순서로 동작합니다.

1. `isValid`를 확인합니다.
2. `bitDepth`가 같은 Bayer Media Bus Code만 남깁니다. Media Bus Code는 Hardware 블록 사이의 데이터 Format을 나타내는 값이고, Bayer는 Sensor의 빨강, 초록, 파랑 Pixel 배열을 뜻합니다.
3. 남은 code에서 너비와 높이가 `outputSize`와 정확히 같은 크기를 찾습니다.
4. `setFormat`으로 Flip과 subdev Format을 설정합니다. Flip은 영상을 좌우나 상하로 뒤집는 동작이고, subdev는 Sensor 같은 부품을 따로 제어하는 장치입니다.

앞의 세 단계에서 유효한 설정이나 후보를 얻지 못하면 `-EINVAL`을 돌려줍니다. `EINVAL`은 값이나 요청이 올바르지 않다는 오류 이름입니다.

### <a id="d1-fig-developer-sensor-apply-configuration"></a>Format 후보 유무에 따른 설정과 오류 분기

Flip을 지원하지 않으면 Flip 설정 없이 Format을 설정합니다. isValid 실패도 -EINVAL입니다.

유효한 설정에서 요청한 Bit Depth에 맞는 code와 정확한 출력 크기를 가진 후보가 없으면 -EINVAL을 반환합니다. Flip을 지원하지 않으면 Flip 설정 없이 Format을 설정합니다. setFormat이 성공해도 이 Function은 Driver가 돌려준 code와 크기를 선택한 값과 비교하지 않으므로 호출자가 확인해야 합니다. sensorFormat을 제공했다면 성공 시 실제 적용된 Format이 그곳에 반환됩니다. Flip으로 Bayer 순서와 code가 바뀔 수도 있습니다.

```mermaid
flowchart TB
  v1["CameraSensor · 설정값 확인"]
  v2["CameraSensor · code와 크기 선택"]
  v3["CameraSensor · Flip 설정"]
  v4["subdev · Format 설정"]
  v5["CameraSensor · -EINVAL 반환"]
  v1 -->|"유효"| v2
  v2 -->|"후보 있음"| v3
  v3 -->|"이어서 설정"| v4
  v2 -->|"후보 없음"| v5
```

적용 Function이 설정에서 사용하는 값은 `bitDepth`와 `outputSize`입니다. 뒤집기 방향은 별도의 `transform` Argument로 받습니다. Transform은 회전이나 뒤집기처럼 영상의 방향에 적용할 변환입니다.

### 검증 단계와 적용 단계의 Format 선택 차이

Sensor 설정이 있으면 두 Platform의 `configure`는 Format을 담는 Variable의 Pointer를 `applyConfiguration`에 넘깁니다. 적용에 성공하면 적용 Function이 Bit Depth와 정확한 크기를 기준으로 다시 고른 결과로 그 Variable을 덮어씁니다.

검증에서는 `getFormat`이나 `findBestFormat`이라는 선택 Function을 씁니다. 선택 규칙이 다르므로, 검증에서 고른 code와 적용한 code가 같다고 가정하지 않습니다.

### 성공 반환값과 실제 적용 Format의 불일치

- 크기 탐색의 `break`는 안쪽 반복만 끝냅니다. 같은 크기를 지원하는 code가 여럿이면 목록에서 마지막 code가 남습니다.
- Driver가 크기나 code를 바꾸어 돌려주어도 `V4L2Subdevice::setFormat`은 0을 반환할 수 있습니다. 적용 Function은 돌려받은 값을 요청과 다시 비교하지 않습니다.
- 출력 Argument `sensorFormat`은 성공한 경우에만 기록됩니다.

따라서 반환값 0만으로 요청한 Mode가 그대로 적용되었다고 판단하면 안 됩니다. 다음에는 적용 뒤의 `sensorFormat`에서 code와 크기를 읽어 요청과 비교하세요.

code를 비교할 때에는 Flip의 영향을 고려해야 합니다. Sensor에 따라 Flip을 적용하면 Bayer 순서가 바뀌고, code도 달라질 수 있습니다. `CameraSensorRaw`의 소스 주석은 방향 변환으로 Bayer 순서가 바뀐 경우에 실제 적용 Format을 돌려주는 것이 의미가 있다고 적고 있습니다. 그러므로 code가 다르다는 사실만으로는 오류인지 판단할 수 없습니다.

## RkISP1의 출력 경로 Format과 Sensor Format 결정

RkISP1의 ISP에는 Main Path와 Self Path라는 출력 경로가 있습니다. 두 경로는 받을 수 있는 Format과 크기가 다를 수 있습니다.

### Stream 조합 검증과 경로 배정

RkISP1의 Stream 설정 전체는 `RkISP1CameraConfiguration::validate` Function이 검증합니다. 다음 순서로 동작합니다.

1. Sensor 설정이 있으면 `isValid` 검사와 Bit Depth 검사를 합니다. `isValid`를 통과하지 못하거나 Bit Depth가 8, 10, 12가 아니면 `Invalid`입니다.
2. Stream 수를 경로 수에 맞춥니다.
3. RAW와 처리 영상이 섞여 있으면 첫 Stream의 종류에 맞춰 정리합니다. RAW는 ISP가 처리 영상 Format으로 바꾸기 전의 Sensor Bayer 데이터입니다. 두 종류는 동시에 촬영할 수 없습니다.
4. Stream마다 경로를 배정합니다.

### RkISP1Path의 RAW 후보 선택과 크기 검사

출력 경로 하나를 다루는 Object는 `RkISP1Path`입니다. 이 Object의 `validate` Function은 경로가 지원하는 Format 목록을 앞에서부터 하나씩 확인합니다. 그러면서 요청 Format을 찾는 일과 RAW 후보를 모으는 일을 함께 합니다. RAW 후보는 요청한 RAW Format을 쓸 수 없을 때 대신 고를 수 있는 Format입니다.

Sensor가 지원하는 RAW Format만 후보로 삼습니다. Sensor 설정이 있으면 그중에서 비트 수가 설정의 Bit Depth와 같은 Format만 남깁니다. Sensor 설정이 없으면 비트 수로 후보를 거르지 않습니다.

요청 Format이 위의 조건을 통과하고 목록에서 일치하는 Format을 찾으면 확인을 멈춥니다. 이 경우 목록에서 뒤에 있는 RAW Format은 후보에 들어가지 않습니다.

반면 요청한 RAW Format이 위의 조건에 맞지 않으면, 그 Format을 만나도 멈추지 않고 뒤의 Format을 계속 확인합니다. 이렇게 제외된 요청 Format은 지원하지 않는 Format으로 처리합니다.

아래 표의 `NV12`는 처리 영상 Format의 하나입니다. Video Node는 운영체제가 제공하는 영상 장치 접근 지점이고, `tryFormat`은 이 장치에 Format을 시험하는 호출입니다.

| 상황 | 처리 결과 |
| --- | --- |
| Sensor 설정이 있고, 비트 수가 맞는 RAW 후보가 없습니다 | `Invalid`입니다 |
| 요청 Format을 지원하지 않고, RAW 요청이며 RAW 후보가 있습니다 | 후보 중 비트 수가 가장 큰 RAW로 바꿉니다 |
| 요청 Format을 지원하지 않고, 그 밖의 경우입니다 | `NV12`로 바꿉니다 |
| Sensor 설정이 있는 RAW 경로에서 Sensor 조회 크기가 `outputSize`와 다릅니다 | `Invalid`입니다 |
| Sensor 설정이 있는 처리 영상 경로에서 크기가 경로 Resolution을 넘거나 조회 결과와 다릅니다 | `Invalid`입니다 |
| Sensor 설정이 없고 크기가 맞지 않습니다 | 크기를 조정합니다 |

`NV12`를 대신 쓰는 이유는 모든 버전의 ISP가 두 경로에서 이 Format을 지원하기 때문입니다.

지원하지 않는 RAW 요청을 대신할 Format은 RAW 후보에서 고릅니다. Sensor 설정이 있으면 이 후보는 설정의 Bit Depth에 맞는 Format뿐입니다. 그래서 10-bit Sensor 설정을 주고 12-bit RAW Stream을 요청하면 바로 실패하지 않을 수 있습니다. 경로가 10-bit RAW Format으로 바꾸고 `Adjusted`를 돌려줄 수 있습니다.

### RAW 후보와 크기 검사에서 Format 시험까지의 분기

Sensor 설정이 있는 경우만 나타냈습니다. tryFormat 호출이 실패해도 Invalid입니다.

```mermaid
flowchart TB
  v1["RkISP1Path · RAW 후보 선택"]
  v2["RkISP1Path · RAW 후보가 없어 Invalid 반환"]
  v3["RkISP1Path · Sensor 크기 대조"]
  v4["RkISP1Path · 크기 조건 불일치로 Invalid 반환"]
  v5["Video Node · tryFormat"]
  v1 -->|"없음"| v2
  v1 -->|"있음"| v3
  v3 -->|"불일치"| v4
  v3 -->|"통과"| v5
```

Sensor 조회에는 Sensor Object의 `getFormat`을 씁니다. Sensor 구현이 `CameraSensorRaw`인 경우, 이 Function은 정확히 같은 크기만 찾지 않고 요청 이상의 크기 중 가로세로 비율이 가깝고 면적 차이가 작은 것을 고릅니다. 그래서 Sensor 설정이 있으면 경로가 조회 결과와 `outputSize`를 다시 비교합니다.

### 경로 크기를 반영한 구성 공통의 Sensor Format

경로 배정이 끝나면 구성 전체에서 Sensor Format을 한 번 고릅니다. 첫 Stream이 RAW면 그 Format의 code를 쓰고, 아니면 RAW code 전체를 후보로 삼습니다.

크기 Argument는 `accumulatedSensorSize`라는 Variable입니다. Stream 검증에 성공할 때마다 기존 값과 해당 경로의 크기를 `std::max`로 비교해 갱신합니다.

Dewarper는 ISP 출력 뒤에서 렌즈 Distortion Correction 등을 하는 장치입니다. Dewarper를 쓰는 경우에도 이 Variable에는 최종 출력 크기로 되돌리기 전의 경로 크기를 사용합니다.

크기 상한은 Main Path의 최대 Resolution입니다. 조회한 크기가 비어 있으면 크기만 Sensor Resolution으로 채우며, code까지 채우지는 않습니다.

Sensor 설정이 있으면 `configure`는 여기서 고른 Format을 적용 code로 쓰지 않습니다. `applyConfiguration`이 다시 고른 값으로 덮어쓰므로 두 code가 같다고 가정하지 않습니다.

### 크기·Format 목록과 RAW 후보의 경계 조건

`RkISP1Path::filterSensorResolution`은 경로의 ISP 한도를 넘는 Sensor 크기를 걸러 내고 남은 목록의 마지막 항목을 돌려주는 Function입니다.

모든 Sensor 크기가 한도를 넘는 경우를 막는 코드는 보이지 않습니다. 이때는 빈 목록에 `back()`을 호출하게 될 수 있습니다.

Driver가 열거한 Format 목록이 비어 있으면 이 경로에서는 기본 Format 목록을 대신 사용합니다. Resolution 한도는 경로에 미리 지정한 값을 유지합니다.

Sensor 설정이 있는 상태에서 처리 영상 Format을 요청할 때도 Format 목록 확인은 요청 Format에서 끝납니다. 요청한 처리 영상 Format이 비트 수가 맞는 RAW보다 목록에서 먼저 나오면, 그 RAW는 확인되지 않아 RAW 후보가 빈 채로 남습니다. 이때는 처리 영상을 요청했더라도 위 표의 첫 번째 상황에 해당하여 `Invalid`가 될 수 있습니다.

다음에는 `accumulatedSensorSize`가 갱신되는 위치에서 어떤 Stream의 크기가 반영되는지 확인하세요.

## Raspberry Pi의 점수 기반 Sensor Format 검증

Raspberry Pi의 Stream 설정은 `RPiCameraConfiguration::validate` Function이 검증합니다. 먼저 기준이 되는 Bit Depth와 크기를 다음 우선순위로 정합니다.

1. Sensor 설정이 있으면 그 값을 씁니다.
2. 없으면 가장 큰 RAW Stream의 Bit Depth와 크기를 씁니다.
3. RAW Stream도 없으면 기본 Bit Depth와 가장 큰 출력 Stream의 크기를 씁니다.

다음으로 `findBestFormat` Function이 Sensor Format 후보마다 점수를 매깁니다. 이 Function은 `CameraData` Object에 속합니다. 점수가 낮을수록 좋습니다.

점수에는 너비, 높이, 가로세로 비율의 차이를 반영합니다. 비트 수 차이에도 벌점을 더합니다. 요청보다 작은 후보는 큰 후보보다 불리합니다.

예를 들어 너비 1920을 요청했다고 가정합니다. 후보 너비 2028의 너비 점수는 27이고, 1640의 너비 점수는 560입니다.

그다음 RAW Stream의 Bayer 순서를 방향 변환에 맞게 고칩니다. 이어서 Platform별 검증 Function인 `platformValidate`를 실행합니다.

마지막으로 Video Node에서 `tryFormat`을 호출합니다. 돌려받은 결과는 Stream 설정에 반영합니다.

### 기준 결정부터 Video Node 시험까지의 흐름

성공 경로의 주요 순서입니다. RAW Bayer 순서 조정은 platformValidate 앞에서 이루어집니다.

```mermaid
flowchart TB
  v1["설정 검증 · 기준 결정: Sensor 설정, 가장 큰 RAW, 가장 큰 출력 순"]
  v2["CameraData · findBestFormat"]
  v3["설정 검증 · 설정 일치 확인"]
  v4["Platform · platformValidate"]
  v5["video device · tryFormat과 반영"]
  v1 -->|"요청 조건"| v2
  v2 -->|"선택 Format"| v3
  v3 -->|"검증 계속"| v4
  v4 -->|"Stream 시험"| v5
```

### SensorConfiguration 유무별 일치 조건과 적용 Format

Sensor 설정이 있으면 고른 Format의 Bit Depth와 크기가 설정과 정확히 같아야 합니다. 다르면 `Invalid`입니다. 설정이 없으면 이 비교를 하지 않습니다. 그래서 정확히 같은 크기가 Sensor에 없어도 검증이 통과할 수 있습니다.

설정이 없으면 `configure`가 점수로 고른 Format을 Sensor의 `setFormat`에 넘깁니다.

설정이 있으면 점수로 고른 code는 적용 code를 정하지 않습니다. `configure`에서 `applyConfiguration`이 다시 고른 값으로 덮어쓰기 때문입니다. 두 선택 규칙이 다르므로 code가 같다고 가정하지 않습니다.

### 동점 후보 선택과 Frame Rate 미반영

점수가 같으면 나중에 평가한 후보가 남습니다. 이 Function의 점수에는 Frame Rate 항목이 없습니다. Frame Rate는 1초에 만드는 Frame의 수입니다.

RAW Stream과 출력 Stream은 별도 목록에 담습니다. 두 종류를 섞는 동작을 바꿀 때에는 `platformValidate`까지 읽으시기 바랍니다.

다음으로 검증 로그의 `Format`과 `Score`를 보고 어떤 후보가 왜 선택되었는지 확인하세요.

## tryFormat 시험과 setFormat 적용의 차이

`tryFormat`은 Format을 시험하는 호출입니다. `setFormat`은 장치 상태를 바꾸는 호출입니다. 따라서 검증에서 `Valid`를 받아도 `configure`가 오류를 돌려줄 수 있습니다.

| 대상 | 시험 | 적용 |
| --- | --- | --- |
| Sensor subdev | `TryFormat`으로 Format만 시험합니다 | Flip 설정 항목을 먼저 바꾼 뒤 Format을 설정합니다 |
| RkISP1 Video Node | 호출이 실패하면 `Invalid`이고, 성공하면 `stride`와 `frameSize`를 옮깁니다 | 결과의 크기나 FourCC가 다르면 `-EINVAL`입니다 |
| Raspberry Pi Video Node | 돌려받은 Format을 Stream 설정에 반영합니다 | Platform별 설정 단계에서 진행합니다 |

`stride`는 영상 한 줄의 시작부터 다음 줄의 시작까지의 Byte 수입니다. FourCC는 Pixel Format을 식별하는 네 문자 코드입니다.

### Camera::configure의 Valid 진행 조건

`Camera::configure`는 각 Stream 연결을 지운 뒤 `validate`를 호출합니다. 결과가 `Valid`가 아니면 `Adjusted`도 `-EINVAL`로 거절합니다. 그러므로 Application은 먼저 `validate`를 직접 호출해 조정된 값을 확인해야 합니다.

### 검증에서 드러나지 않는 적용 오류

RkISP1 검증은 `tryFormat`이 제안한 크기와 FourCC를 비교하지 않습니다. `Adjusted` 여부도 시험 전에 정한 설정과 원래 요청을 비교해 판단합니다.

따라서 Driver가 다른 값을 제안해도 검증에서는 드러나지 않을 수 있습니다. 다만 시험에서 값이 달랐다고 해서 적용이 반드시 실패한다고 단정할 수는 없습니다.

두 Platform의 검증 코드에는 Sensor의 `tryFormat`이나 `applyConfiguration` 호출이 보이지 않습니다. Flip 설정이나 subdev Format 설정의 오류는 적용 단계에서 처음 나타날 수 있습니다.

Flip을 먼저 설정하므로, 뒤의 Format 설정이 실패하면 Flip 값만 바뀐 채 남을 수 있습니다.

다음에는 로그를 먼저 보고, `validate` 결과에서 난 오류와 `configure` 안의 장치 설정에서 난 오류를 구분하세요.

## RkISP1의 Media Link·Sensor·경로 설정과 실패 상태

검증한 구성을 RkISP1 장치에 적용하는 Function은 `PipelineHandlerRkISP1::configure`입니다. Sensor보다 Media Link를 먼저 설정합니다. Media Link는 장치의 데이터 연결 지점을 서로 잇는 연결입니다.

적용 순서는 다음과 같습니다.

1. `initLinks`로 Media Link를 설정합니다.
2. Sensor 설정이 있으면 `applyConfiguration`, 없으면 `setFormat`을 호출합니다.
3. Internal Pipe와 ISP를 설정합니다. Internal Pipe는 Sensor부터 ISP까지 영상 데이터가 지나가는 장치와 Media Link의 묶음입니다.
4. Stream마다 경로를 설정합니다. Dewarper를 쓰는 Main Path는 Dewarper를 먼저 설정합니다.

### Media Link 설정 이후의 Sensor 성패별 흐름

Sensor 실패 시점에는 Media Link 설정 단계를 이미 지난 상태입니다.

```mermaid
flowchart TB
  v1["Pipeline · initLinks"]
  v2["CameraSensor · Sensor 적용"]
  v3["Pipeline · 중단, Media Link 복원 안 보임"]
  v4["Pipeline · Pipe·ISP 설정"]
  v5["RkISP1Path · 경로 설정"]
  v1 -->|"Media Link 뒤 Sensor"| v2
  v2 -->|"실패"| v3
  v2 -->|"통과"| v4
  v4 -->|"Format 전달"| v5
```

### 실패 단계별 Media Link·Resizer 잔여 설정

Sensor 단계가 실패해도 앞에서 바꾼 Media Link를 되돌리는 코드는 이 Function에 보이지 않습니다. 따라서 장치가 호출 전 그대로라고 가정할 수 없습니다.

경로 단계에서 실패하면 Sensor와 ISP 설정은 이미 끝난 상태입니다.

한 경로 안에서는 Resizer를 설정한 뒤 Video Node를 설정합니다. Resizer는 ISP가 보낸 영상을 자르거나 크기를 바꾸는 장치입니다. 이 순서 때문에 마지막 Format 비교에서 실패하면 Resizer 설정이 남을 수 있습니다.

다음에는 마지막 성공 로그를 찾아 Sensor, ISP, 경로 중 어느 단계에서 멈추었는지 확인하세요. 장치와 Media Link의 연결 관계를 나타내는 Media Graph에서 Media Link 상태도 함께 확인하세요.

## Raspberry Pi의 Buffer·Sensor·Bridge 설정과 실패 상태

Raspberry Pi의 구성을 장치에 적용하는 Function은 `PipelineHandlerBase::configure`입니다. 이 Function은 Sensor를 설정하기 전에 Buffer를 해제합니다. Buffer는 영상 한 장의 데이터를 담는 Memory입니다.

같은 시점에 `External` Stream Flag도 지웁니다. 이후 순서는 다음과 같습니다.

1. Sensor 설정이 있으면 `applyConfiguration`을 호출합니다. 없으면 검증에서 `findBestFormat`으로 고른 Format을 `setFormat`에 넘깁니다. 어느 쪽이든 반환값이 0이 아니면 바로 반환합니다.
2. Platform별 설정 Function인 `platformConfigure`를 실행합니다.
3. `configureIPA`를 실행합니다. IPA는 카메라 통계로 노출이나 색 같은 화질 설정값을 계산하는 Module입니다.
4. 속성과 Control 정보를 갱신합니다. Control은 Driver의 설정값을 읽거나 바꾸는 항목입니다.
5. Bridge 장치의 Media Link와 Pad Format을 설정합니다. Bridge는 Sensor와 영상 수신부 사이에서 영상 데이터를 이어 주는 중간 장치입니다. Pad는 장치에서 데이터가 들어오거나 나가는 연결 지점입니다.

### Buffer 정리부터 Bridge 설정까지의 흐름

Buffer 정리가 Sensor 적용보다 먼저이고 Bridge 설정이 마지막입니다. Sensor 설정이 있으면 applyConfiguration을, 없으면 setFormat을 호출합니다.

```mermaid
flowchart TB
  v1["Pipeline · Buffer·Flag 정리"]
  v2["CameraSensor · 설정 적용 또는 setFormat"]
  v3["Pipeline · 중단, Buffer 복원 안 보임"]
  v4["Platform · platformConfigure"]
  v5["IPA · configureIPA"]
  v6["Bridge · Media Link·Pad 설정"]
  v1 -->|"정리 뒤 적용"| v2
  v2 -->|"실패"| v3
  v2 -->|"성공"| v4
  v4 -->|"IPA 설정"| v5
  v5 -->|"마지막 설정"| v6
```

### 실패 단계에 따른 Buffer와 Bridge 상태

어느 단계에서 실패해도 해제한 Buffer와 지운 Flag를 복원하는 코드는 보이지 않습니다. 그러므로 실패한 뒤에 이전 Buffer를 계속 쓸 수 있다고 가정하면 안 됩니다.

Bridge 설정은 마지막 단계입니다. Sensor나 IPA 단계에서 실패하면 Bridge 설정은 아직 실행되지 않은 상태입니다.

반대로 Bridge의 Pad Format 설정에서 실패하면 Sensor, Platform, IPA 설정과 일부 Media Link 변경이 남을 수 있습니다. Media Link를 켜고 끄는 `setEnabled`의 반환값은 이 부분에서 검사하지 않습니다.

RkISP1은 Sensor 반환값이 음수일 때 중단하고, Raspberry Pi는 0이 아니면 중단합니다. 이 조건을 바꿀 때에는 하위 Function의 반환 규칙을 확인하세요.

다음에는 실패 뒤의 코드가 이전 Buffer를 다시 사용하지 않는지 확인하세요. 구성과 Buffer 할당을 다시 수행하는 흐름도 점검하세요.

## 새 Sensor의 통합 요구사항과 시험 범위

새 Sensor를 통합할 때는 Driver 요구사항과 시험이 확인하는 범위를 따로 봐야 합니다. Sensor가 지원 목록에 있어도 Platform별 검증 상태까지 알 수 있는 것은 아닙니다.

### Selection API 지원과 필수 Control 조건

공식 문서는 일관된 Sensor Interface를 제공하려는 목적으로 Driver 요구사항을 설명합니다. 사각형 범위를 조회하거나 지정하는 Selection API는 선택 사항이며, 앞으로 필수가 될 예정이라고 밝힙니다.

구현의 조건은 더 엄격할 수 있습니다.

- `CameraSensorRaw`는 `ANALOGUE_GAIN`, `CAMERA_ORIENTATION`, `EXPOSURE`, `HBLANK`, `PIXEL_RATE`, `VBLANK` Control 중 하나라도 없으면 `-EINVAL`로 실패합니다. Pixel Array의 crop 정보를 읽지 못해도 실패합니다.
- `CameraSensorLegacy`는 rotation Control이 없으면 DEBUG 로그를 남깁니다. orientation Control이 없으면 경고를 남기고 오류 값을 `-EINVAL`로 둡니다.

### Driver·속성·Tuning File·영상 조건 점검

새 Sensor는 다음 항목을 각각 **확인함**, **미확인**, **해당 없음**으로 기록하시기 바랍니다.

| 점검 항목 | 확인할 내용 |
| --- | --- |
| Kernel Driver | 필수 Control과 selection을 제공하는지 확인합니다 |
| `CameraSensorHelper`와 Sensor 속성 | 게인 변환과 속성이 등록되었는지 확인합니다 |
| Tuning File | 사용할 Platform의 파일이 있는지 확인합니다 |
| 영상 조건 | 필요한 Resolution과 Frame Rate가 가능한지 확인합니다 |

CameraSensorHelper는 Sensor의 게인 설정 코드와 실제 배율을 변환하며, Tuning File은 영상 처리를 조정하는 값을 담습니다.

### camera-sensor와 bayer-format의 확인 범위

- `camera-sensor` 시험은 가상 미디어 Driver인 `vimc`의 Sensor를 사용합니다. 모델명, code, 크기, Resolution, `getFormat`의 선택을 비교하고, 렌즈 장치가 있으면 초점 설정도 확인합니다.
- `bayer-format` 시험은 Bayer Format의 처리를 확인하며 Sensor 적용을 확인하지는 않습니다.

### 크기·Control·적용 실패의 추가 시험 사례

다음에는 아래 상황을 각각 별도 시험 사례로 만들고 반환값과 남은 상태를 확인하세요.

- 지원하지 않는 출력 크기를 요청합니다.
- 필수 Control이 없습니다.
- 시험에 성공한 뒤 적용에 실패합니다.
- RkISP1에서 모든 Sensor 크기가 경로 한도를 넘어 크기 목록이 빕니다.

## 적용 결과 비교 추가의 영향과 회귀 시험

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 책임을 나눈 효과 | Pipeline Handler의 Format 선택과 Sensor 구현의 Format 적용을 나누어 살피면, 선택 규칙의 문제와 장치에 설정할 때의 문제를 따로 좁힐 수 있습니다. |
| 처음 열 코드 | `CameraSensorRaw::applyConfiguration`을 먼저 열고, 같은 순서로 동작하는 `CameraSensorLegacy::applyConfiguration`을 이어서 확인하세요. |
| 변경 예시 | 돌려받은 code나 크기가 요청과 다를 때 실패로 처리해야 한다면, 두 적용 Function에서 `setFormat` 뒤의 결과를 비교하세요. Flip에 따른 Bayer 순서 변화를 허용할지도 함께 정하세요. |
| 영향 범위 | 새 오류를 반환하는 시점에는 Flip과 Sensor Format이 이미 바뀌었을 수 있고, RkISP1의 Media Link 변경이나 Raspberry Pi의 Buffer 해제도 앞서 실행된 상태입니다. |
| 회귀 시험 | Driver가 다른 크기를 돌려주는 시험 사례를 만들어 새 오류가 반환되는지와 남은 장치 상태를 확인하세요. 요청과 같은 크기를 돌려주는 사례는 계속 성공하는지도 시험하세요. |

[해당 절부터 읽기](#d1-developer-sensor-apply-configuration)
