# pipeline handler의 센서 형식 선택·적용 순서와 실패 원인

검토용 문서

적용 함수가 0을 반환했는데 장치에서 읽은 센서 형식이 요청과 다를 수 있습니다. 반환값만 검사하는 코드를 고치는 작업을 맡았다면 요청값과 적용값이 갈리는 지점부터 확인해야 합니다.

<details open>
<summary>이 문서의 용어: pipeline handler, flip, analog crop, binning 외 19개</summary>

- **pipeline handler**: 장치 종류마다 다른 처리를 맡는 담당자입니다. 예를 들어 \`uvcvideo\` handler는 USB 비디오 클래스 카메라를 맡습니다.
- **flip**: 영상을 좌우 또는 상하로 뒤집는 동작입니다. 센서에 따라 Bayer 순서가 바뀔 수 있습니다.
- **analog crop**: pixel array의 활성 영역 가운데 센서가 읽어 내는 부분을 고르는 것입니다.
- **binning**: 같은 색의 인접 화소 값을 평균하거나 합해 영상 크기를 줄이는 방식입니다.
- **skipping**: 인접한 일부 화소를 읽지 않고 건너뛰어 영상 크기를 줄이는 방식입니다.
- **digital crop**: 축소한 영상 데이터에서 일부 영역을 다시 잘라 내는 것입니다.
- **line length**: 센서가 한 줄을 처리하는 길이를 pixel 단위로 나타낸 값이며, 출력 너비와 HBLANK의 합입니다.
- **frame length**: 한 프레임의 전체 길이를 line 단위로 나타낸 값이며, 출력 높이와 VBLANK의 합입니다.
- **pixel rate**: 센서 출력의 타이밍 계산에 쓰는 초당 화소 수입니다.
- **SensorConfiguration**: 애플리케이션이 센서의 bit depth, crop, 축소 방식, 출력 크기를 지정하는 설정 묶음입니다.
- **media bus code**: 센서와 하드웨어 블록 사이에서 주고받는 데이터 형식을 나타내는 값입니다.
- **subdev**: 센서처럼 영상 장치를 구성하는 부품을 사용자 공간에서 개별로 제어하도록 드러낸 V4L2 장치입니다.
- **EINVAL**: 함수에 전달한 값이나 요청 내용이 올바르지 않을 때 이를 알리는 오류 이름이며, 반환값에는 음수 부호를 붙여 나타내기도 합니다.
- **Raw**: ISP의 처리 영상 형식으로 바꾸기 전의 센서 Bayer 데이터입니다.
- **ISP**: 이미지 센서가 내보낸 원시 데이터를 색 보정과 잡음 제거 등을 거쳐 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.
- **dewarper**: 렌즈 왜곡 보정 등을 위해 ISP 출력 뒤에서 영상을 다시 처리하는 장치입니다.
- **media graph**: 카메라를 이루는 장치와 패드, 링크의 연결 관계를 나타낸 그래프입니다.
- **pad**: 장치에서 데이터가 들어오거나 나가는 연결 지점입니다. 들어오는 쪽이 싱크 패드이고 나가는 쪽이 소스 패드입니다.
- **IPA**: 카메라에서 얻은 통계를 바탕으로 노출이나 색 같은 화질 설정값을 계산하는 영상 처리 알고리즘 모듈입니다.
- **Selection API**: 센서의 읽기 가능 영역, 활성 영역, crop 영역 같은 사각형 범위를 조회하거나 지정하는 V4L2 인터페이스입니다.
- **API**: 프로그램이 다른 소프트웨어의 기능을 정해진 방식으로 요청하고 사용할 수 있게 하는 접점입니다.
- **tuning file**: 특정 센서와 플랫폼의 영상 처리를 조정하는 값을 담은 파일입니다.
- **WSL**: Windows 안에서 Linux 환경과 프로그램을 실행할 수 있게 하는 Microsoft의 기능입니다.

다른 용어는 용어집에서 찾을 수 있습니다.

</details>

## 코드를 바꾸기 전에

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 책임을 나눈 효과 | pipeline handler의 형식 선택과 센서 구현의 형식 적용을 나누어 살피면, 선택 규칙의 문제와 장치에 설정할 때의 문제를 따로 좁힐 수 있습니다. |
| 처음 열 코드 | `CameraSensorRaw::applyConfiguration`을 먼저 열고, 같은 순서로 동작하는 `CameraSensorLegacy::applyConfiguration`을 이어서 확인하시기 바랍니다. |
| 변경 예시 | 돌려받은 code나 크기가 요청과 다를 때 실패로 처리해야 한다면, 두 적용 함수에서 `setFormat` 뒤의 결과를 비교하고 flip에 따른 Bayer 순서 변화를 허용할지 함께 정하시기 바랍니다. |
| 영향 범위 | 새 오류를 반환하는 시점에는 flip과 센서 형식이 이미 바뀌었을 수 있고, RkISP1의 링크 변경이나 Raspberry Pi의 버퍼 해제도 앞서 실행된 상태입니다. |
| 회귀 시험 | 드라이버가 다른 크기를 돌려주는 시험 사례를 만들어 새 오류가 반환되는지와 남은 장치 상태를 확인하고, 요청과 같은 크기를 돌려주는 사례는 계속 성공하는지 시험하시기 바랍니다. |

[해당 절부터 읽기](#d1-developer-sensor-apply-configuration)

## 센서 모드는 누가 정합니까

애플리케이션에 1920×1080 영상을 요청했는데, 센서는 그보다 큰 모드로 동작할 수 있습니다. 스트림 크기는 애플리케이션이 받고 싶은 최종 영상의 크기이고, 센서 모드는 센서가 내보내는 프레임의 조건이기 때문입니다.

센서 모드를 정하는 주체는 상황에 따라 다릅니다.

- 애플리케이션이 `SensorConfiguration`을 채우면 bit depth와 출력 크기를 직접 지정합니다. 플랫폼 코드는 맞는 모드가 있는지 확인합니다.
- 채우지 않으면 pipeline handler가 요청한 스트림을 보고 센서 형식을 고릅니다.
- 어느 경우든 실제 형식은 마지막에 커널 드라이버가 받아서 정합니다.

공식 문서는 애플리케이션이 센서를 정밀하게 제어할 수 있도록 공통 참조 모델을 제공한다고 설명합니다. 이 모델에서 화면은 pixel array, analog crop, binning·skipping, digital crop, 출력의 순서로 만들어집니다.

설명을 위해 가정한 숫자로 계산해 보겠습니다. pixel array 4000×3000에서 analog crop으로 3840×2160을 고르고 2×2 binning을 하면 1920×1080이 됩니다. digital crop이 없으면 이 크기가 출력입니다.

프레임 시간은 `line length × frame length ÷ pixel rate`로 계산합니다. line length는 출력 너비에 `HBLANK`를 더한 값이고, frame length는 출력 높이에 `VBLANK`를 더한 값입니다. `HBLANK`가 280, `VBLANK`가 45, pixel rate가 초당 148,500,000 pixel이라고 가정하면 `2200 × 1125 ÷ 148,500,000`이므로 1/60초(약 16.67ms)입니다. 특정 센서를 측정한 값은 아닙니다. 공식 문서의 pixel rate 공식은 D-PHY에만 적용된다는 점도 함께 기억해야 합니다.

여기서 주의할 점은 개념 모델과 현재 구현이 같지 않다는 것입니다. `SensorConfiguration`에는 `analogCrop`, `binning`, `skipping` 필드가 있지만, 다음 절에서 보는 적용 함수는 이 값들을 센서에 설정하지 않습니다.

다음에는 원하는 모드의 bit depth와 출력 크기를 적어 두고, 그 조합이 센서가 알려 주는 형식 목록에 있는지 확인하시기 바랍니다.

### 센서 개념 모델의 처리 순서

공식 문서의 개념 모델입니다. 현재 applyConfiguration이 각 단계를 모두 설정한다는 뜻은 아닙니다.

```mermaid
flowchart TB
  v1["센서 · pixel array 준비"]
  v2["센서 · analog crop"]
  v3["센서 · binning·skipping"]
  v4["센서 · digital crop"]
  v5["센서 · frame 출력"]
  v1 -->|"화소 영역"| v2
  v2 -->|"잘라낸 영역"| v3
  v3 -->|"축소 결과"| v4
  v4 -->|"최종 영역"| v5
```

## <a id="d1-developer-sensor-apply-configuration"></a>SensorConfiguration은 어떻게 적용됩니까

`analogCrop`까지 꼼꼼히 채웠는데 화각이 바뀌지 않는 장면을 생각해 보겠습니다. 값을 구조체에 담는 것과 센서에 적용하는 것은 다른 일입니다.

먼저 `SensorConfiguration::isValid`는 다음만 검사합니다.

- `bitDepth`, `binX`, `binY`, 네 개의 odd·even increment가 0이 아닌지 검사합니다.
- `outputSize`가 비어 있지 않은지 검사합니다.

`analogCrop`, 센서의 지원 여부, 값들 사이의 계산이 맞는지는 검사하지 않습니다. 클래스 주석은 모든 필드를 채워야 한다는 방향을 할 일(todo)로 적고 있지만, 현재 함수의 동작과는 구분해야 합니다.

`CameraSensorRaw::applyConfiguration`과 `CameraSensorLegacy::applyConfiguration`은 같은 순서로 동작합니다.

1. `isValid`를 확인합니다.
2. `bitDepth`가 같은 Bayer media bus code만 남깁니다.
3. 남은 code에서 `outputSize`와 너비, 높이가 정확히 같은 크기를 찾습니다.
4. `setFormat`으로 flip과 subdev 형식을 설정합니다.

앞의 세 단계에서 후보를 찾지 못하면 `-EINVAL`을 돌려줍니다. 적용 함수가 설정에서 사용하는 값은 `bitDepth`와 `outputSize`이며, 방향은 별도의 `transform` 인자로 받습니다.

**검증에서 고른 센서 형식이 그대로 적용되는 것은 아닙니다.** 센서 설정이 있으면 두 플랫폼의 `configure`는 형식 변수의 포인터를 `applyConfiguration`에 넘깁니다. 적용에 성공하면 그 변수는 적용 함수가 bit depth와 정확한 크기로 다시 고른 결과로 덮어써집니다. 검증에 쓰는 `getFormat`이나 `findBestFormat`은 선택 규칙이 다르므로, 검증에서 고른 code와 적용한 code가 같다고 가정하지 않습니다.

경계 조건도 세 가지 있습니다.

- 크기 탐색의 `break`는 안쪽 반복만 끝냅니다. 같은 크기를 지원하는 code가 여럿이면 목록에서 마지막 code가 남습니다.
- 드라이버가 크기나 code를 바꾸어 돌려주어도 `V4L2Subdevice::setFormat`은 0을 반환할 수 있습니다. 적용 함수는 돌려받은 값을 요청과 다시 비교하지 않습니다.
- 출력 인자 `sensorFormat`은 성공한 경우에만 기록됩니다.

따라서 반환값 0만으로 요청한 모드가 그대로 적용되었다고 판단하면 안 됩니다. 다음에는 적용 뒤의 `sensorFormat`에서 code와 크기를 읽어 요청과 비교하시기 바랍니다.

### applyConfiguration의 적용 순서

flip을 지원하지 않으면 flip 설정 없이 형식을 설정합니다. isValid 실패도 -EINVAL입니다.

```mermaid
flowchart TB
  v1["CameraSensor · 설정값 확인"]
  v2["CameraSensor · code와 크기 선택"]
  v3["CameraSensor · flip 설정"]
  v4["subdev · 형식 설정"]
  v5["CameraSensor · -EINVAL 반환"]
  v1 -->|"유효"| v2
  v2 -->|"후보 있음"| v3
  v3 -->|"이어서 설정"| v4
  v2 -->|"후보 없음"| v5
```

## RkISP1은 경로 형식과 센서 형식을 어떻게 고릅니까

10-bit 센서 설정을 주고 12-bit RAW 스트림을 요청하면, 곧바로 실패할 것처럼 보입니다. 그러나 RkISP1 경로는 10-bit RAW 형식으로 바꾸고 `Adjusted`를 돌려줄 수 있습니다.

4장을 짧게 복습하면, `RkISP1CameraConfiguration::validate`는 스트림 수를 경로 수에 맞추고 RAW와 처리 영상의 혼합을 첫 스트림의 종류에 맞춰 정리한 뒤 경로를 배정합니다. 그보다 앞서 센서 설정이 `isValid`를 통과하지 못하거나 bit depth가 8, 10, 12가 아니면 `Invalid`입니다.

경로 안에서는 `RkISP1Path::validate`가 다음과 같이 고릅니다.

| 상황 | 처리 결과 |
| --- | --- |
| 센서 설정이 있고, 비트 수가 맞는 RAW 후보가 없습니다 | `Invalid`입니다 |
| 요청 형식을 지원하지 않고, RAW 요청이며 RAW 후보가 있습니다 | 후보 중 비트 수가 가장 큰 RAW로 바꿉니다 |
| 요청 형식을 지원하지 않고, 그 밖의 경우입니다 | `NV12`로 바꿉니다 |
| 센서 설정이 있는 RAW 경로에서 센서 조회 크기가 `outputSize`와 다릅니다 | `Invalid`입니다 |
| 센서 설정이 있는 처리 영상 경로에서 크기가 경로 해상도를 넘거나 조회 결과와 다릅니다 | `Invalid`입니다 |
| 센서 설정이 없고 크기가 맞지 않습니다 | 크기를 조정합니다 |

**크기 목록이 비는 경우는 따로 주의해야 합니다.** `RkISP1Path::filterSensorResolution`은 경로의 ISP 한도를 넘는 센서 크기를 걸러 낸 뒤 목록의 마지막 항목을 돌려줍니다. 모든 센서 크기가 한도를 넘는 경우를 막는 코드가 보이지 않으며, 이때 빈 목록에 `back()`을 호출하게 됩니다. 실행으로는 확인하지 않았습니다. 또한 드라이버의 형식 열거가 비면 경로는 기본 형식 목록으로 대체하고, 해상도 한도는 경로에 미리 지정한 값을 유지합니다.

`CameraSensorRaw::getFormat`은 정확히 같은 크기만 찾는 함수가 아닙니다. 요청 이상의 크기 중에서 가로세로 비율이 가깝고 면적 차이가 작은 것을 고릅니다. 그래서 센서 설정이 있을 때는 경로가 조회 결과와 `outputSize`를 다시 비교합니다.

구조상 확인이 필요한 부분도 있습니다. 형식 반복은 요청 형식을 만나면 끝납니다. 처리 영상 형식이 비트 수가 맞는 RAW보다 먼저 나오면 RAW 후보가 비어 `Invalid`가 될 수 있습니다. 이는 코드에서 추론한 내용이며, 실제 형식 순서에서 발생하는지는 실행으로 확인하지 않았습니다.

경로 배정이 끝나면 구성 전체에서 센서 형식을 한 번 고릅니다. 첫 스트림이 RAW이면 그 형식의 code를 쓰고, 아니면 RAW code 전체를 후보로 삼습니다. 크기 인자는 `accumulatedSensorSize`이고, 상한은 main path의 최대 해상도입니다. 이름으로 보면 스트림들의 요구를 모은 크기로 추정되지만, 값을 누적하는 계산식은 이번에 확인한 소스 범위에 없습니다. 조회한 크기가 비어 있으면 크기만 센서 해상도로 채우며, code까지 채우지는 않습니다.

다만 센서 설정이 있으면 `configure`는 여기서 고른 형식을 적용 code로 쓰지 않습니다. `applyConfiguration`이 다시 고른 값으로 덮어쓰므로 두 code가 같다고 가정하지 않습니다.

다음에는 `accumulatedSensorSize`가 갱신되는 위치를 찾아, 어떤 스트림의 크기가 반영되는지 확인하시기 바랍니다.

### RkISP1 경로의 센서 설정 검증

센서 설정이 있는 경우만 나타냈습니다. tryFormat 호출이 실패해도 Invalid입니다.

```mermaid
flowchart TB
  v1["RkISP1Path · RAW 후보 선택"]
  v2["RkISP1Path · RAW 후보가 없어 Invalid 반환"]
  v3["RkISP1Path · 센서 크기 대조"]
  v4["RkISP1Path · 크기 조건 불일치로 Invalid 반환"]
  v5["video node · tryFormat"]
  v1 -->|"없음"| v2
  v1 -->|"있음"| v3
  v3 -->|"불일치"| v4
  v3 -->|"통과"| v5
```

## Raspberry Pi는 센서 형식을 어떻게 검증합니까

센서에 정확히 같은 크기가 없어도 검증이 통과할 때가 있고, `Invalid`가 될 때가 있습니다. 차이는 애플리케이션이 `SensorConfiguration`을 지정했는지에 있습니다.

`RPiCameraConfiguration::validate`는 기준이 되는 bit depth와 크기를 다음 우선순위로 정합니다.

1. 센서 설정이 있으면 그 값을 씁니다.
2. 없으면 가장 큰 RAW 스트림의 bit depth와 크기를 씁니다.
3. RAW 스트림도 없으면 기본 bit depth와 가장 큰 출력 스트림의 크기를 씁니다.

`CameraData::findBestFormat`은 후보마다 점수를 매기며, 점수가 낮을수록 좋습니다. 너비, 높이, 가로세로 비율의 차이를 반영하고 비트 수 차이에도 벌점을 더합니다. 요청보다 작은 후보는 큰 후보보다 불리합니다. 예를 들어 너비 1920을 요청한 경우, 가정한 후보 2028의 너비 점수는 27이고 1640의 너비 점수는 560입니다. 점수가 같으면 나중에 평가한 후보가 남습니다. 이 함수의 점수에는 프레임률 항목이 없습니다.

센서 설정이 있으면 고른 형식의 비트 깊이와 크기가 설정과 정확히 같아야 하며, 다르면 `Invalid`입니다. 설정이 없으면 이 비교를 하지 않습니다.

점수로 고른 형식이 적용에 쓰이는지도 센서 설정의 유무에 따라 다릅니다. 설정이 없으면 `configure`가 이 형식을 센서의 `setFormat`에 넘깁니다. 설정이 있으면 점수로 고른 code는 적용 code를 정하지 않습니다. `configure`에서 `applyConfiguration`이 bit depth와 정확한 크기로 다시 고른 값으로 덮어쓰기 때문입니다. 두 선택 규칙이 다르므로 code가 같다고 가정하지 않습니다.

그다음 RAW 스트림의 Bayer 순서를 방향 변환에 맞게 고치고, `platformValidate`를 실행한 뒤, video device의 `tryFormat` 결과를 스트림 설정에 반영합니다. RAW와 출력 스트림은 별도 목록에 담지만, 두 종류의 혼합을 플랫폼이 허용하는지는 `platformValidate`까지 읽어야 확정할 수 있습니다.

다음에는 검증 로그의 `Format`과 `Score`를 보고 어떤 후보가 왜 선택되었는지 확인하시기 바랍니다.

### Raspberry Pi의 검증 순서

성공 경로의 주요 순서입니다. RAW Bayer 순서 조정은 platformValidate 앞에서 이루어집니다.

```mermaid
flowchart TB
  v1["설정 검증 · 기준 결정: 센서 설정, 가장 큰 RAW, 가장 큰 출력 순"]
  v2["CameraData · findBestFormat"]
  v3["설정 검증 · 설정 일치 확인"]
  v4["플랫폼 · platformValidate"]
  v5["video device · tryFormat과 반영"]
  v1 -->|"요청 조건"| v2
  v2 -->|"선택 형식"| v3
  v3 -->|"검증 계속"| v4
  v4 -->|"스트림 시험"| v5
```

## tryFormat이 성공해도 적용은 실패할 수 있습니까

검증에서 `Valid`를 받았는데 `configure`가 오류를 돌려주는 장면이 있을 수 있습니다. `tryFormat`은 형식을 시험하는 호출이고, `setFormat`은 장치 상태를 바꾸는 호출이기 때문입니다.

| 구분 | 시험 | 적용 |
| --- | --- | --- |
| 센서 subdev | `TryFormat`으로 형식만 시험합니다 | flip control을 설정한 뒤 형식을 설정합니다 |
| RkISP1 video node | 호출이 실패하면 `Invalid`이고, 성공하면 `stride`와 `frameSize`를 옮깁니다 | 결과의 크기나 fourcc가 다르면 `-EINVAL`입니다 |
| Raspberry Pi video device | 돌려받은 형식을 스트림 설정에 반영합니다 | 플랫폼별 설정 단계에서 진행합니다 |

RkISP1 검증은 `tryFormat`이 제안한 크기와 fourcc를 비교하지 않습니다. `Adjusted` 여부도 시험 전에 정한 설정과 원래 요청을 비교해 판단합니다. 따라서 드라이버가 다른 값을 제안해도 검증에서는 드러나지 않을 수 있습니다. 다만 시험에서 값이 달랐다고 해서 적용이 반드시 실패한다고 단정할 수는 없습니다.

센서 쪽도 차이가 있습니다. 이번에 확인한 두 플랫폼의 검증 코드에는 센서의 `tryFormat`이나 `applyConfiguration` 호출이 보이지 않습니다. flip 설정이나 subdev 형식 설정의 오류는 적용 단계에서 처음 나타날 수 있습니다. 또한 flip을 먼저 설정하므로, 뒤의 형식 설정이 실패하면 flip 값만 바뀐 채 남을 수 있습니다.

공개 함수인 `Camera::configure`의 조건도 확인해야 합니다. 이 함수는 각 스트림 연결을 지운 뒤 `validate`를 호출하며, 결과가 `Valid`가 아니면 `Adjusted`도 `-EINVAL`로 거절합니다. 애플리케이션은 먼저 `validate`를 직접 호출해 조정된 값을 확인해야 합니다.

다음에는 오류가 `validate` 결과에서 났는지, `configure` 안의 장치 설정에서 났는지를 로그로 먼저 구분하시기 바랍니다.

## RkISP1에서 적용이 실패하면 무엇이 남습니까

센서 설정이 실패했으니 장치는 호출 전 그대로일 것이라고 예상하기 쉽습니다. 그러나 `PipelineHandlerRkISP1::configure`는 센서보다 링크를 먼저 설정합니다.

적용 순서는 다음과 같습니다.

1. `initLinks`로 링크를 설정합니다.
2. 센서 설정이 있으면 `applyConfiguration`, 없으면 `setFormat`을 호출합니다.
3. 내부 pipe와 ISP를 설정합니다.
4. 스트림마다 경로를 설정합니다. dewarper를 쓰는 main path는 dewarper를 먼저 설정합니다.

센서 단계가 실패하면 앞에서 바꾼 링크를 되돌리는 코드는 이 함수에 보이지 않습니다. 경로 단계에서 실패하면 센서와 ISP 설정도 이미 끝난 상태입니다. 한 경로 안에서도 resizer를 설정한 뒤 video node를 설정하므로, 마지막 형식 비교에서 실패하면 resizer 설정이 남을 수 있습니다.

`initLinks` 안의 동작은 이번에 확인하지 않았습니다. 따라서 실패 뒤 각 링크가 어떤 상태인지는 단정하지 않습니다.

다음에는 마지막 성공 로그를 찾아 센서, ISP, 경로 중 어느 단계에서 멈추었는지 확인하고, media graph의 링크 상태를 함께 확인하시기 바랍니다.

### RkISP1의 적용 순서

센서 실패 시점에는 링크 설정 단계를 이미 지난 상태입니다.

```mermaid
flowchart TB
  v1["pipeline · initLinks"]
  v2["CameraSensor · 센서 적용"]
  v3["pipeline · 중단, 링크 복원 안 보임"]
  v4["pipeline · pipe·ISP 설정"]
  v5["RkISP1Path · 경로 설정"]
  v1 -->|"링크 뒤 센서"| v2
  v2 -->|"실패"| v3
  v2 -->|"통과"| v4
  v4 -->|"형식 전달"| v5
```

## Raspberry Pi에서 적용이 실패하면 무엇이 남습니까

`configure`가 실패한 뒤 이전 버퍼를 계속 쓸 수 있다고 예상하면 어긋날 수 있습니다. `PipelineHandlerBase::configure`는 센서를 건드리기 전에 버퍼를 해제하고 `External` 스트림 플래그를 지웁니다.

이후 순서는 다음과 같습니다.

1. 센서 설정이 있으면 `applyConfiguration`을 호출합니다. 설정이 없으면 검증에서 `findBestFormat`으로 고른 형식을 `setFormat`에 넘깁니다. 어느 쪽이든 반환값이 0이 아니면 바로 반환합니다.
2. `platformConfigure`를 실행합니다.
3. `configureIPA`를 실행합니다.
4. 속성과 control 정보를 갱신합니다.
5. bridge 장치의 링크와 pad 형식을 설정합니다.

어느 단계에서 실패해도 해제한 버퍼와 지운 플래그를 복원하는 코드는 확인한 범위에 없습니다. bridge 설정이 마지막이므로 센서나 IPA 단계에서 실패하면 bridge 설정은 아직 실행되지 않은 상태입니다. 반대로 bridge의 pad 형식 설정에서 실패하면 센서, 플랫폼, IPA 설정과 일부 링크 변경이 남을 수 있습니다. 링크를 켜고 끄는 `setEnabled`의 반환값은 이 부분에서 검사하지 않습니다.

RkISP1은 센서 반환값이 음수일 때 중단하고, Raspberry Pi는 0이 아니면 중단합니다. 이 차이가 실제 결과를 바꾸는지는 하위 함수의 반환 규칙을 확인해야 합니다.

다음에는 실패 뒤의 코드가 이전 버퍼를 다시 사용하지 않는지 확인하고, 구성과 버퍼 할당을 다시 수행하는 흐름을 점검하시기 바랍니다.

### Raspberry Pi의 적용 순서

버퍼 정리가 센서 적용보다 먼저이고 bridge 설정이 마지막입니다. 센서 설정이 있으면 applyConfiguration을, 없으면 setFormat을 호출합니다.

```mermaid
flowchart TB
  v1["pipeline · 버퍼·플래그 정리"]
  v2["CameraSensor · 설정 적용 또는 setFormat"]
  v3["pipeline · 중단, 버퍼 복원 안 보임"]
  v4["플랫폼 · platformConfigure"]
  v5["IPA · configureIPA"]
  v6["bridge · 링크·pad 설정"]
  v1 -->|"정리 뒤 적용"| v2
  v2 -->|"실패"| v3
  v2 -->|"성공"| v4
  v4 -->|"IPA 설정"| v5
  v5 -->|"마지막 설정"| v6
```

## 센서 예외와 시험은 어디까지 확인합니까

센서가 지원 목록에 있고 시험 명령도 오류 없이 끝났다면 통합이 완료된 것처럼 보일 수 있습니다. 그러나 목록은 플랫폼별 검증 상태를 알려 주지 않으며, 건너뛴 시험은 동작을 확인한 것이 아닙니다.

공식 문서는 일관된 센서 인터페이스를 제공하려는 목적으로 드라이버 요구사항을 설명하며, Selection API를 선택 사항으로 두되 앞으로 필수가 될 예정이라고 밝힙니다. 구현의 조건은 더 엄격할 수 있습니다.

- `CameraSensorRaw`는 `ANALOGUE_GAIN`, `CAMERA_ORIENTATION`, `EXPOSURE`, `HBLANK`, `PIXEL_RATE`, `VBLANK` 중 하나라도 없으면 `-EINVAL`로 실패합니다. pixel array의 crop 정보를 읽지 못해도 실패합니다.
- `CameraSensorLegacy`는 rotation control이 없으면 Debug 로그를 남깁니다. orientation control이 없으면 경고를 남기고 오류 값을 `-EINVAL`로 둡니다. 이 값이 센서 생성 실패로 이어지는지는 확인하지 못했습니다.

새 센서는 다음 항목을 각각 **확인함**, **미확인**, **해당 없음**으로 기록하시기 바랍니다.

| 점검 항목 | 확인할 내용 |
| --- | --- |
| 커널 드라이버 | 필수 control과 selection을 제공하는지 확인합니다 |
| `CameraSensorHelper`와 센서 속성 | 게인 변환과 속성이 등록되었는지 확인합니다 |
| tuning file | 사용할 플랫폼의 파일이 있는지 확인합니다 |
| 영상 조건 | 필요한 해상도와 프레임률이 가능한지 확인합니다 |

시험 범위는 다음과 같습니다.

- `camera-sensor` 시험은 `vimc` 센서의 모델명, code, 크기, 해상도, `getFormat`의 선택을 비교하고, lens가 있으면 초점 설정도 확인합니다. 이번에 확인한 WSL 실행 결과는 `SKIP`(77)이었습니다.
- `bayer-format` 시험은 통과했습니다. Bayer 형식의 처리를 확인하는 시험이며 센서 적용을 확인하지는 않습니다.

`applyConfiguration`, 두 플랫폼의 `validate`와 `configure`, 프레임 시간은 이 결과로 확인되지 않습니다. 실제 보드에서는 시험하지 않았습니다.

다음에는 지원하지 않는 출력 크기, 필수 control 누락, 시험 성공 뒤의 적용 실패, RkISP1 경로의 빈 크기 목록(모든 센서 크기가 경로 한도를 넘는 경우)을 각각 별도 시험 사례로 만들고 반환값과 남은 상태를 확인하시기 바랍니다.
