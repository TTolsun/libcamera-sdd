# 새 보드 Sensor 도입의 지원 조건과 설정 실패 점검

검토용 문서

새 보드에서 Sensor 영상이 나오더라도 원하는 Field of View와 Frame 간격까지 확보된 것은 아닙니다. 도입을 결정하기 전에 Driver와 Sensor별 자료를 확인하고 대상 보드에서 요구한 Mode를 시험해야 합니다.

<details open>
<summary>이 문서의 용어: Sensor, Field of View, Binning, Skipping 외 16개</summary>

- **Sensor**: 빛을 받아 Pixel 값으로 바꾸어 영상 데이터를 내보내는 부품입니다.
- **Field of View**: Field of View는 카메라가 한 번에 담는 장면의 범위입니다. 같은 출력 크기라도 Sensor에서 읽는 영역이 다르면 이 범위가 달라질 수 있으므로, Resolution만 보고 원하는 장면이 담긴다고 판단하지 마세요.
- **Binning**: 같은 색의 인접 Pixel 값을 평균하거나 합해 영상 크기를 줄이는 방식입니다.
- **Skipping**: 인접한 일부 Pixel을 읽지 않고 건너뛰어 영상 크기를 줄이는 방식입니다.
- **Format**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 흘려보낼 수 있습니다.
- **Kernel**: 운영체제의 중심 부분입니다. 프로그램의 요청을 받아 Driver를 통해 Hardware를 움직입니다.
- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **Selection API**: Sensor의 읽기 가능 영역, 활성 영역, crop 영역 같은 사각형 범위를 조회하거나 지정하는 V4L2 Interface입니다.
- **API**: 프로그램이 다른 Software의 기능을 정해진 방식으로 요청하고 사용할 수 있게 하는 접점입니다.
- **Platform**: 카메라를 사용할 칩과 보드, 그 위에서 동작하는 Driver를 묶어 가리키는 말입니다.
- **Pixel Array**: Sensor에 놓인 전체 Pixel의 격자입니다. 영상에 쓰지 않는 Pixel도 포함합니다.
- **RAW**: Sensor가 내보낸 데이터를 완성된 영상 Format으로 처리하기 전의 영상 데이터입니다. Sensor에 따라 Bayer 데이터나 단색 데이터 등이 될 수 있습니다.
- **Bit Depth**: Pixel 값 하나를 나타내는 데 쓰는 비트 수입니다.
- **Analog Crop**: Pixel Array의 활성 영역 가운데 Sensor가 읽어 내는 부분을 고르는 것입니다.
- **Pipeline Handler**: 장치 종류마다 다른 처리를 맡는 담당자입니다. 예를 들어 \`uvcvideo\` Handler는 USB 비디오 Class 카메라를 맡습니다.
- **RkISP1**: Rockchip의 일부 칩 등에 들어가는 ISP와 이를 움직이는 Kernel Driver의 이름입니다. libcamera에는 이 ISP를 맡는 같은 이름의 Pipeline Handler가 있습니다.
- **ISP**: 이미지 Sensor가 내보낸 원시 데이터를 색 보정과 잡음 제거 등을 거쳐 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.
- **Pixel Rate**: Sensor 출력의 타이밍 계산에 쓰는 초당 Pixel 수입니다.
- **Media Link**: 한 장치의 Source Pad와 다른 장치의 Sink Pad를 잇는 연결이며, 활성화 상태를 Flag로 나타냅니다.
- **Buffer**: Buffer는 데이터를 담아 두는 Memory 영역입니다. 영상 전체가 항상 하나의 Buffer에 담긴다고 가정하지 말고, 용도와 Format에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

같은 출력 크기라도 실제 읽어낸 영역이 다르면 Field of View가 달라질 수 있습니다. Binning과 Skipping은 Field of View를 유지하면서 크기를 줄입니다. 현재 Sensor 설정 적용 구현은 crop과 축소를 크기 계산에 반영하지 않으므로 요청값이 적용되었다고 가정하지 말고 대상 보드의 실제 영역을 확인합니다. 현재 여백과 Pixel 속도로 계산한 Frame 시간도 실측 간격과 비교해 도입 조건을 판단합니다.

**계산한 Frame 간격과 실측값이 다르면 무엇을 확인하나요?**

[카메라 발견부터 촬영 시작까지 · 설정 적용](https://ttolsun.github.io/libcamera-sdd/index.html#fig-discovery) · [요청 기록부터 Frame 간격 실측까지](#d1-fig-vendor-device-comparison)

[Format 시험과 적용 사이의 반전 설정 실패 및 적용 후 반환 Format](https://ttolsun.github.io/libcamera-sdd/sensor-configuration-validation-developers.html#developer-try-versus-set-format)

## Sensor 도입 판단의 준비 항목과 점검 순서

이 절에서는 도입 판단에 필요한 준비 항목, 항목 사이의 관계, 확인 순서를 설명합니다.

Sensor를 사용하려면 Hardware를 움직이는 Kernel Driver가 필요합니다. libcamera가 Driver에서 영상의 크기와 데이터 표현 방식인 Format과 설정 항목인 Control을 읽을 수 있는지 확인합니다. Sensor 영역 정보는 Driver의 Selection API 지원 여부도 확인합니다.

Driver가 준비되어도 두 가지를 따로 확인해야 합니다. 첫째는 helper라는 구성 요소이며, Sensor마다 다른 설정값을 해석합니다.

둘째는 영상 처리를 조정하는 값을 담은 Tuning File입니다. Tuning File은 Platform별로 확인합니다. Platform은 칩과 보드, 그 위의 Driver를 묶어 가리키는 말입니다.

마지막으로 Sensor Mode를 확인합니다. Sensor Mode는 Sensor가 어느 영역을 읽고 어떤 크기와 방식으로 영상을 내보낼지 정해지는 동작 조합입니다.

Sensor Mode에서 확인할 것은 필요한 Resolution과 Frame Rate가 나오는지입니다. Resolution은 영상의 가로와 세로 Pixel 수이고, Pixel은 영상을 이루는 점 하나입니다. Frame Rate는 1초에 내보내는 영상 장수입니다.

점검 순서는 다음과 같습니다.

1. Sensor와 보드의 물리적 연결을 확인합니다.
2. Kernel Driver가 제공하는 Control과 영역 정보를 확인합니다.
3. Sensor별 helper를 확인합니다.
4. 대상 Platform용 Tuning File을 확인합니다.
5. 필요한 Resolution과 Frame Rate를 확인합니다.

## 지원 Sensor 목록의 보장 범위

이 절에서는 지원 목록에 Sensor 이름이 있을 때 판단할 수 있는 범위를 설명합니다.

지원 목록은 libcamera가 지원하는 Sensor를 제조사와 모델별로 적은 것입니다. 특정 보드에서 통합한 결과를 적은 목록은 아닙니다.

아래 표에서는 왼쪽 열에서 제조사를 찾고, 오른쪽 열에서 도입하려는 Sensor의 모델 이름을 찾습니다.

| 제조사 | 목록에 있는 모델 |
| --- | --- |
| Sony | `IMX214`, `IMX219`, `IMX258`, `IMX283`, `IMX290`, `IMX296`, `IMX327`, `IMX335`, `IMX415`, `IMX462`, `IMX477`, `IMX519`, `IMX708` |
| Omnivision | `OV2685`, `OV2740`, `OV4689`, `OV5640`, `OV5647`, `OV5670`, `OV5675`, `OV5693`, `OV7251`, `OV8858`, `OV8865`, `OV9281`, `OV13858`, `OV64A40` |
| On-Semi | `AR0144`, `AR0521` |
| ST-Microelectronics | `VD56G3` |
| Galaxy Core | `GC05A2`, `GC08A3` |

공식 설명에 따르면 물리적 연결이 올바르게 처리되면 지원 Platform에서 사용할 수 있습니다. 다만 통합 작업이 필요할 수 있다는 설명도 함께 있습니다.

따라서 목록에 이름이 있어도 다음 세 가지는 알 수 없습니다.

- 원하는 Sensor Mode
- 화질을 조정하는 tuning의 상태
- 대상 Platform에서 검증했는지 여부

목록에서 이름을 찾았더라도 앞의 다섯 가지 점검 항목을 각각 확인하시기 바랍니다.

목록에 없는 Sensor도 Linux Kernel이 지원하면 확장할 수 있다고 안내되어 있습니다. 이때 필요한 작업량은 따로 확인해야 합니다.

## <a id="d1-vendor-driver-requirements"></a>Driver 정보 부족과 Sensor 초기화 실패

이 절에서는 Driver가 libcamera의 Sensor 초기화에 필요한 정보를 제공하는지 판단하는 방법을 설명합니다. 다른 프로그램에서 영상이 나온 Driver라도 안심할 수 없습니다. libcamera는 Format 외의 정보를 더 읽어야 하기 때문입니다.

필요한 정보에는 노출과 게인이 있습니다. 노출은 Sensor가 빛을 받는 시간에 관한 설정입니다. 게인은 Sensor 신호를 키우는 배율에 관한 설정입니다.

출력 타이밍에 관한 정보도 필요합니다. 수평 여백은 한 줄에서 보이는 Pixel 뒤에 더해지는 길이입니다. 수직 여백은 한 장에서 보이는 줄 뒤에 더해지는 줄 수입니다. Pixel 속도는 타이밍 계산에 쓰는 초당 Pixel 수입니다.

배치 정보는 카메라가 기기의 어디에 놓였는지 알리는 값입니다.

영역 정보에서 Pixel Array는 Sensor에 놓인 전체 Pixel의 격자를 뜻합니다. crop 영역은 그 격자에서 잘라 사용하는 사각형 범위입니다.

RAW는 영상 처리 장치를 거치기 전의 Sensor 데이터입니다. RAW Sensor를 다루는 구현은 `CameraSensorRaw`이며, 아래 여섯 Control을 필수로 검사합니다. 표의 왼쪽 열은 Control의 이름이고, 오른쪽 열은 그 Control의 쓰임입니다.

| Control | 쓰임 |
| --- | --- |
| `V4L2_CID_ANALOGUE_GAIN` | 아날로그 게인 |
| `V4L2_CID_EXPOSURE` | 노출 |
| `V4L2_CID_HBLANK` | 수평 여백 |
| `V4L2_CID_VBLANK` | 수직 여백 |
| `V4L2_CID_PIXEL_RATE` | Pixel 속도 |
| `V4L2_CID_CAMERA_ORIENTATION` | 카메라의 배치 정보 |

정상이라면 `CameraSensorRaw`는 기본 crop 영역과 현재 crop 영역을 읽습니다. 그리고 여섯 Control을 모두 확인한 뒤 다음 초기화를 진행합니다.

Control이 하나라도 없으면 오류를 반환합니다. 이때 Kernel Driver를 수정해야 한다는 안내가 로그에 남습니다. 로그는 프로그램이 남기는 동작 기록입니다. 두 crop 영역 중 하나를 읽지 못해도 초기화는 실패합니다.

### RAW Sensor의 영역 조회와 필수 Control 검사

영역 조회나 필수 Control 검사에서 실패하면 Sensor 초기화가 진행되지 않습니다.

```mermaid
flowchart TB
  v1["CameraSensorRaw · crop 영역 조회"]
  v2["CameraSensorRaw · 필수 Control 확인"]
  v3["CameraSensorRaw · 초기화 실패"]
  v4["CameraSensorRaw · 다음 초기화 진행"]
  v5["CameraSensorRaw · 오류 반환"]
  v1 -->|"조회 성공"| v2
  v1 -->|"조회 실패"| v3
  v2 -->|"모두 있음"| v4
  v2 -->|"하나라도 없음"| v5
```

Driver 공급자에게 다음을 확인하시기 바랍니다.

- 어느 Sensor 구현 경로를 사용하는지
- 여섯 Control과 영역 조회를 지원하는지
- 노출 값의 단위가 무엇인지

노출 값의 단위는 image line, 곧 영상의 줄 수여야 합니다. 이를 지키지 않는 Driver는 잘못된 결과를 냅니다. 위의 검사는 Control이 있는지만 보고 단위는 판별하지 않습니다. 따라서 검사를 통과했다고 값이 올바른 것은 아닙니다.

영상의 상하좌우 반전이 필요하면 확인할 것이 더 있습니다. 반전 Control에 값을 쓸 수 있어야 합니다.

RAW Sensor에서 색 Pixel이 배열되는 순서는 Bayer Pattern이라고 합니다. 반전으로 이 배열이 바뀌는 경우에는 Driver가 그 변화를 올바르게 알려야 합니다.

문서와 구현 사이에는 차이가 있습니다. Driver 요구사항 문서는 `V4L2_CID_CAMERA_ORIENTATION`과 Selection API를 선택 요구사항으로 분류합니다. Selection API는 crop 같은 사각형 범위를 조회하거나 지정하는 접점입니다. 그러나 `CameraSensorRaw`는 위와 같이 문서보다 엄격하게 검사합니다.

Sensor 구현에는 `CameraSensorLegacy`라는 다른 종류도 있습니다. 이 구현은 Driver에 배치 정보가 없으면 경고를 남기고 오류 값을 설정합니다. 영역을 읽지 못하면 기본값으로 대신합니다.

## Sensor별 게인 변환과 Platform별 화질 조정

이 절에서는 필수 Control 외에 밝기와 화질을 위해 준비할 항목을 설명합니다. Control이 있는 것, 값을 올바르게 해석하는 것, 화질을 조정하는 것은 서로 다른 준비 항목입니다.

아날로그 게인의 Control 값은 gain code라고 하며, Sensor마다 단위가 다릅니다. 예를 들어 code가 100이라고 해서 게인이 100배라는 뜻은 아닙니다.

code와 실제 배율을 서로 변환하려면 Sensor별 helper가 필요합니다. 코드에서 이 구성 요소의 이름은 `CameraSensorHelper`입니다.

Tuning File은 Platform의 영상 처리에 맞춰 따로 확인해야 합니다. 한 Platform에서 쓰는 파일이 있다고 해서 다른 Platform의 준비가 끝난 것은 아닙니다.

아래 표의 왼쪽 열은 점검할 항목이고, 오른쪽 열은 공급자에게 요청할 자료입니다.

| 점검 항목 | 공급자에게 요청할 확인 자료 |
| --- | --- |
| helper | 해당 Sensor 모델의 등록 여부와 게인 변환 규칙 |
| tuning | 대상 Platform과 Sensor 모델에 맞는 파일 |
| 화질 | 대상 조명과 Mode에서 평가한 결과 |

helper와 Tuning File은 사용할 libcamera 버전에서 Sensor 모델 이름으로 확인하시기 바랍니다. 파일이 있더라도 대상 보드에서 화질을 평가해야 합니다.

## Sensor Mode 요청의 반영 범위

이 절에서는 요청한 Sensor Mode가 그대로 선택된다고 볼 수 있는지 설명합니다.

Application은 `SensorConfiguration`이라는 설정 묶음에 Sensor Mode의 조건을 적을 수 있습니다. 이는 Sensor를 잘 아는 Application을 위한 방법입니다. 적을 수 있는 항목은 다음과 같습니다.

- bit depth: Pixel 값 하나를 나타내는 비트 수입니다.
- analog crop: Sensor의 Pixel 중에서 읽어 낼 부분을 고르는 것입니다.
- binning: 같은 색의 인접 Pixel 값을 평균하거나 합해 영상 크기를 줄이는 방식입니다.
- skipping: 인접한 일부 Pixel을 읽지 않고 건너뛰어 크기를 줄이는 방식입니다.
- 출력 크기: Sensor가 내보내는 영상의 가로와 세로 크기입니다.

적은 항목이 모두 실제 선택에 쓰이는 것은 아닙니다. 먼저 `SensorConfiguration`의 `isValid`가 기본 검사를 합니다. 이 검사는 Bit Depth, Binning 계수, Skipping 증분이 0이 아닌지와 출력 크기가 비어 있지 않은지를 봅니다.

그다음 Sensor 구현의 `applyConfiguration`이 설정을 적용합니다. `CameraSensorRaw`와 `CameraSensorLegacy` 모두 기본 검사 후 Bit Depth가 맞는 Format을 고릅니다. 그리고 출력 크기의 폭과 높이가 정확히 같은 Format을 찾습니다.

정상적으로 일치하는 Format이 있으면 Sensor 구현은 반전과 Format 설정을 시도합니다. 기본 검사에 실패하거나 일치하는 Format이 없으면 `-EINVAL`을 반환합니다. 이 값은 전달한 값이나 요청이 올바르지 않다는 오류입니다.

### Bit Depth·출력 크기 대조와 Format 적용

Format 선택은 Bit Depth와 출력 크기를 대조하며, Analog Crop과 축소 계수는 반영하지 않습니다.

```mermaid
flowchart TB
  v1["Sensor 구현 · 기본 유효성 검사"]
  v2["Sensor 구현 · Bit Depth와 출력 크기 대조"]
  v3["Sensor 구현 · 유효성 검사 실패로 -EINVAL 반환"]
  v4["Sensor 구현 · 반전과 Format 설정 시도"]
  v5["Sensor 구현 · 일치 항목이 없어 -EINVAL 반환"]
  v1 -->|"통과"| v2
  v1 -->|"거부"| v3
  v2 -->|"일치"| v4
  v2 -->|"불일치"| v5
```

Analog Crop은 검사하지 않습니다. Binning과 Skipping은 0이 아닌지만 확인하며, Format을 고르거나 Sensor에 적용할 때는 사용하지 않습니다.

따라서 crop이나 Binning이 달라도 출력 크기가 같은 Mode는 이 단계에서 구분되지 않습니다. `isValid`가 참이라는 결과도 Sensor가 그 조합을 지원한다는 뜻은 아닙니다.

그러므로 출력 크기만 승인 기준으로 삼지 마시기 바랍니다. 필요한 Field of View와 crop, 축소 방식을 요구사항에 적으십시오. Field of View는 카메라가 한 번에 담는 장면의 범위입니다. 그런 다음 Driver 공급자에게 해당 Mode의 근거를 요청하시기 바랍니다.

Application이 Sensor 설정을 지정하지 않으면 Pipeline Handler가 Mode를 고릅니다. Pipeline Handler는 장치 종류별 처리를 맡는 구성 요소이며, 고르는 규칙은 Platform에 따라 다릅니다.

Raspberry Pi는 가장 큰 RAW 출력을 기준으로 삼습니다. RAW 출력이 없으면 기본 Bit Depth와 가장 큰 출력의 크기를 기준으로 삼습니다. 이 기준으로 Format을 고르는 Function은 `findBestFormat`입니다.

RkISP1은 Rockchip의 일부 칩 등에 들어가는 ISP와 그 Driver의 이름입니다. ISP는 Sensor의 원시 데이터를 사용할 수 있는 영상으로 바꾸는 처리 장치입니다. libcamera에서는 같은 이름의 Pipeline Handler가 이 ISP를 맡습니다. 이 Handler는 영상이 나갈 경로를 배정한 뒤에 Sensor Format을 고릅니다.

## 여백과 Pixel Rate에 따른 Frame 시간

이 절에서는 출력 크기가 같은 Mode의 Frame Rate가 같다고 볼 수 있는지 설명합니다.

Frame은 영상 한 장이고, Frame 시간은 한 장을 내보내는 데 걸리는 시간입니다. Frame 시간은 보이는 Pixel에 여백까지 더한 총 길이와 Pixel Rate로 정해집니다. Pixel Rate는 앞에서 설명한 Pixel 속도입니다.

다음은 계산 방법을 보이기 위해 **가정한 값**이며, 특정 Sensor의 사양이나 측정 결과가 아닙니다. 목록의 Digital Crop은 축소한 영상에서 일부를 다시 잘라 내는 것입니다.

- analog crop: 3840×2160
- binning: 가로와 세로 각각 2
- skipping: 1(건너뛰지 않음)
- 별도의 Digital Crop은 적용하지 않습니다.
- 출력 크기: 1920×1080
- 수평 여백: 280 Pixel
- 수직 여백: 45줄
- Pixel rate: 초당 74,250,000 Pixel

이 예에서는 Skipping과 Digital Crop이 크기를 바꾸지 않습니다. 따라서 crop의 가로와 세로를 각각 2로 나눈 값이 출력 크기입니다.

- 출력 폭 = 3840 ÷ 2 = 1920
- 출력 높이 = 2160 ÷ 2 = 1080
- 총 줄 길이 = 1920 + 280 = 2200 Pixel
- 총 Frame 길이 = 1080 + 45 = 1125 줄
- Frame 시간 = 2200 × 1125 ÷ 74,250,000 = 약 0.03333초(33.33 ms)
- Frame Rate = 약 30 FPS

FPS는 1초당 Frame 수를 뜻합니다.

### 가정한 crop·Binning Mode의 Frame 시간 계산

별도의 Digital Crop이 없다고 가정한 계산입니다.

```mermaid
flowchart TB
  v1["검토자 · crop 3840×2160 가정"]
  v2["검토자 · 출력 1920×1080 계산"]
  v3["검토자 · 총 길이 2200×1125 계산"]
  v4["검토자 · 약 33.33 ms 계산"]
  v1 -->|"크기 축소"| v2
  v2 -->|"여백 추가"| v3
  v3 -->|"Pixel Rate로 나눔"| v4
```

한 줄의 시간은 2200 ÷ 74,250,000초로 약 29.63 µs입니다. 노출을 줄 수로 표현하는 Driver에서는 이 값이 노출 시간을 해석하는 기준이 됩니다. 같은 출력 크기라도 여백이나 Pixel Rate가 다르면 결과가 달라집니다.

따라서 실제 장치에서 현재 `V4L2_CID_HBLANK`, `V4L2_CID_VBLANK`, `V4L2_CID_PIXEL_RATE` 값을 읽어 다시 계산하시기 바랍니다.

`CameraSensorRaw`가 만드는 Sensor 타이밍 정보를 볼 때는 주의가 필요합니다. 이 정보의 총 길이 범위는 여백의 최솟값과 최댓값으로 만든 것입니다. 지금 적용 중인 여백을 나타내지 않습니다.

## 설정 검증 성공과 적용 결과의 차이

이 절에서는 설정 검증을 통과한 결과를 적용 성공으로 볼 수 있는지 설명합니다.

`Camera`는 libcamera에서 카메라를 다루는 Object입니다. 설정 처리에는 설정을 검증하는 `validate` 단계가 있습니다. 검증한 설정을 적용하는 단계는 `configure`입니다.

`Camera`의 `configure`는 접근 상태를 확인하고 `validate`를 호출합니다. 검증 결과에는 그대로 유효하다는 `Valid`와 값이 조정되었다는 `Adjusted` 등이 있습니다. 결과가 `Valid`가 아니면 `Adjusted`인 경우에도 `-EINVAL`을 반환합니다.

`Valid`이면 이어서 Pipeline Handler의 `configure`를 호출합니다. 여기에서 실패하면 그 오류 값이 그대로 전달됩니다.

### Camera의 검증 결과와 Pipeline 적용 오류

검증을 통과한 뒤에도 Pipeline 적용 단계에서 별도의 오류가 반환될 수 있습니다.

```mermaid
flowchart TB
  v1["Camera · validate 호출"]
  v2["Camera · Pipeline configure 호출"]
  v3["Camera · -EINVAL 반환"]
  v4["Camera · 적용 오류 반환"]
  v1 -->|"Valid"| v2
  v1 -->|"그 밖의 결과"| v3
  v2 -->|"적용 실패"| v4
```

Format 시험을 통과해도 실제 적용은 반전 설정 단계에서 실패할 수 있습니다. 이후 Format 적용이 실패하면 이미 변경된 반전 값이 남을 수 있으므로 대상 보드에서 실패 후 상태도 확인합니다.

성공 반환도 요청과 결과가 같다는 뜻은 아닙니다. Driver는 크기와 Format code를 바꾸어 돌려줄 수 있습니다. Format code는 데이터 Format을 나타내는 값입니다.

Sensor 설정을 적용하는 `applyConfiguration`은 돌려받은 값을 요청과 다시 비교하지 않고 성공을 반환합니다. 반전에 따라 Bayer Pattern 순서가 달라질 수도 있습니다.

실패하면 로그에서 `validate`, 반전 설정, Format 설정 중 어느 단계인지 나누어 확인하시기 바랍니다. 성공한 경우에도 반환된 크기와 Format을 요청값과 비교하시기 바랍니다.

Platform에 따라서는 적용에 실패한 뒤에 부작용이 남을 수 있습니다.

RkISP1 Pipeline Handler는 Sensor보다 Media Link를 먼저 설정합니다. Media Link는 장치와 장치를 잇는 연결입니다. `configure`에는 Media Link를 되돌리는 코드가 보이지 않으므로, Sensor 단계가 실패하면 바뀐 Media Link가 남을 수 있습니다. 영상 출력 경로의 설정 단계에서 실패하면 Sensor와 ISP의 설정은 이미 끝난 상태입니다.

Raspberry Pi는 Sensor를 설정하기 전에 Buffer를 해제합니다. Buffer는 영상 한 장의 데이터를 담는 Memory입니다. 또한 영상 출력에 붙어 있던 `External` 표시를 지웁니다. 실패한 뒤에 이를 복원하는 코드는 보이지 않으므로, 해제되고 지워진 상태가 남을 수 있습니다.

## 적용 조건과 Frame 시간의 실측 대조

이 절에서는 계산한 Frame 시간과 실제 장치의 값이 다를 때의 확인 순서를 설명합니다. 계산식을 의심하기 전에, 계산에 넣은 조건이 장치에 실제로 적용되었는지부터 확인해야 합니다.

1. 요청한 Bit Depth, crop, Binning·Skipping, 출력 크기를 기록합니다.
2. 적용 후 돌려받은 출력 크기와 Format code를 기록합니다.
3. 현재 Analog Crop을 읽습니다. Binning·Skipping은 Driver 설정 자료로 따로 확인합니다.
4. 현재 수평·수직 여백과 Pixel Rate를 읽어 Frame 시간을 다시 계산합니다.
5. 연속 Frame의 간격을 측정해 계산값과 비교합니다.

### <a id="d1-fig-vendor-device-comparison"></a>요청 기록부터 Frame 간격 실측까지

도입 시 수행할 비교 순서입니다.

요청값과 적용된 Format 및 영역을 확인한 뒤 현재 타이밍 값으로 다시 계산합니다. 영상 출력 중 Frame 간격을 측정해 계산값과 비교합니다.

```mermaid
flowchart TB
  v1["검토자 · 요청값 기록"]
  v2["검토자 · 적용 Format과 영역 확인"]
  v3["검토자 · 현재 타이밍 값으로 계산"]
  v4["검토자 · Frame 간격 측정·비교"]
  v1 -->|"적용 후"| v2
  v2 -->|"조건 확인"| v3
  v3 -->|"실측 대조"| v4
```

차이가 나면 앞 단계의 기록부터 대조하시기 바랍니다. crop이나 축소 방식이 요청과 다르면 Field of View가 달라질 수 있습니다. 여백이나 Pixel Rate가 다르면 Frame 시간이 달라집니다.

노출 설정처럼 Frame 길이에 영향을 줄 수 있는 조건도 함께 기록해 두면 원인을 좁히는 데 도움이 됩니다.

libcamera의 `camera-sensor` 시험은 Sensor 설정의 적용을 확인하는 근거로 삼을 수 없습니다. 이 시험 코드에는 `applyConfiguration` 호출이 없기 때문입니다. 따라서 Sensor 설정의 적용은 위 순서에 따라 대상 보드에서 확인하시기 바랍니다.

## Sensor 도입 결정의 적용 조건과 성공 기준

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 해결할 문제 | Driver Control, Sensor별 helper, Tuning File, 실제 Mode를 나누어 확인하면 영상 출력만 보고 도입을 결정할 때 놓치기 쉬운 준비 항목을 미리 드러낼 수 있습니다. |
| 적용 조건 | RAW Sensor를 `CameraSensorRaw`로 다루는지부터 공급자에게 확인하고, 대상 Platform과 libcamera 버전, 필요한 Resolution과 Frame Rate를 정해 두셔야 합니다. |
| 시작할 곳 | 먼저 Driver 공급자에게 `V4L2_CID_EXPOSURE`를 비롯한 여섯 필수 Control과 영역 조회의 지원 여부, 노출 값의 단위를 요청하시기 바랍니다. |
| 성공 기준 | 대상 보드에서 돌려받은 출력 크기와 Format이 요청과 같고, 현재 Analog Crop을 읽은 값과 Driver 설정 자료로 확인한 Binning·Skipping이 요구와 일치하며, 측정한 Frame 간격과 화질이 정해 둔 요구를 충족하는지를 성공 기준으로 삼으시기 바랍니다. |
| 다음 확인 | Sensor 초기화가 거부되면 로그를 공급자에게 전달하여 어느 Control 또는 영역 조회가 빠졌는지 확인을 요청하시기 바랍니다. |

[해당 절부터 읽기](#d1-vendor-driver-requirements)
