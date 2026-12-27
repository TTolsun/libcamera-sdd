# 출력 조합과 Stream 설정

검토용 문서

미리보기와 RAW를 함께 요청했는데 설정 후보 대신 nullptr이 돌아오는 상황을 생각해 보십시오. 항목을 직접 추가해도 검증을 거치면서 한쪽이 사라지거나 Format이 바뀔 수 있습니다.

<details open>
<summary>이 문서의 용어: Stream, RAW, libcamera, CameraConfiguration 외 16개</summary>

- **Stream**: Stream은 카메라가 영상을 내보내는 출력 하나를 나타내는 Object입니다. Request는 이 출력에 사용할 Buffer와 Control 값을 담는 별도의 작업 단위입니다. 둘의 역할을 구분해 보세요.
- **RAW**: Sensor가 내보낸 데이터를 완성된 영상 Format으로 처리하기 전의 영상 데이터입니다. Sensor에 따라 Bayer 데이터나 단색 데이터 등이 될 수 있습니다.
- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **CameraConfiguration**: CameraConfiguration은 여러 StreamConfiguration을 순서대로 담아 함께 검증하는 Object입니다. CameraConfiguration::validate가 Adjusted를 반환하면 설정이 조정된 것입니다. 적용하기 전에 바뀐 내용을 확인하세요.
- **RkISP1**: Rockchip의 일부 칩 등에 들어가는 ISP와 이를 움직이는 Kernel Driver의 이름입니다. libcamera에는 이 ISP를 맡는 같은 이름의 Pipeline Handler가 있습니다.
- **Platform**: 카메라를 사용할 칩과 보드, 그 위에서 동작하는 Driver를 묶어 가리키는 말입니다.
- **Sensor**: 빛을 받아 Pixel 값으로 바꾸어 영상 데이터를 내보내는 부품입니다.
- **ISP**: 이미지 Sensor가 내보낸 원시 데이터를 색 보정과 잡음 제거 등을 거쳐 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.
- **Format**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 흘려보낼 수 있습니다.
- **Pipeline Handler**: 장치 종류마다 다른 처리를 맡는 담당자입니다. 예를 들어 \`uvcvideo\` Handler는 USB 비디오 Class 카메라를 맡습니다.
- **ISI**: i.MX8 계열에서 영상 입력을 받아 크기와 Format을 처리하는 Image Sensing Interface입니다.
- **YUV**: 영상의 색을 밝기 성분 하나와 색 차이 성분 두 개로 나누어 나타내는 방식입니다.
- **RGB**: 빨강, 초록, 파랑의 세 가지 색 성분을 조합하여 Pixel의 색을 나타내는 방식입니다.
- **EINVAL**: Function에 전달한 값이나 요청 내용이 올바르지 않을 때 이를 알리는 오류 이름이며, 반환값에는 음수 부호를 붙여 나타내기도 합니다.
- **Kernel**: 운영체제의 중심 부분입니다. 프로그램의 요청을 받아 Driver를 통해 Hardware를 움직입니다.
- **VC4**: 라즈베리 파이의 일부 모델에 들어 있는 브로드컴 영상 처리 Hardware 계열을 가리키는 이름이며, 이 장에서는 해당 계열용 카메라 Platform을 구분할 때 씁니다.
- **PiSP**: Raspberry Pi 5에 쓰이는 영상 처리 Hardware의 이름입니다. libcamera는 VC4 계열과 별도의 Pipeline Handler로 다룹니다.
- **Packing**: Pixel 값을 Memory에 담는 방식입니다. 비트를 빈틈없이 이어 담는 방식, 압축해 담는 방식, 따로 묶지 않는 방식이 있습니다. Bit Depth가 같아도 이 방식이 다르면 데이터의 배치가 다릅니다.
- **Buffer**: 데이터를 담아 두는 Memory 영역입니다. 영상 전체가 항상 하나의 Buffer에 담긴다고 가정하지 말고, 용도와 Format에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.
- **Request**: Request는 촬영에 쓸 Buffer와 Control 값을 담아 카메라 Queue에 제출하는 작업 단위입니다. Camera::queueRequest가 0을 반환해도 촬영 처리가 끝난 것은 아닙니다. 완료 결과는 따로 확인하세요.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

libcamera는 원하는 용도인 역할로 설정 후보를 만들고, validate()로 조정하며, configure()로 적용하는 흐름을 제공합니다. 고객사 Application은 원래 요청을 기록해 두고 CameraConfiguration의 validate() 전후로 Stream 수, Format, 크기를 비교한 뒤 Camera::configure()가 0을 반환하는지 확인해 주십시오. RkISP1과 imx8-isi의 현재 구성에서는 처리 영상과 RAW를 동시에 받을 수 없습니다. 이 조합이 필수라면 Platform 내부 코드를 살펴야 합니다. RkISP1CameraConfiguration::validate()는 첫 Stream이 RAW면 그 하나만 남기고, 처리 영상이면 RAW 항목을 지웁니다. ISICameraConfiguration::validate()는 첫 Stream의 종류에 따라 validateRaw()나 validateYuv()를 호출해 모든 Stream을 RAW 또는 처리 영상 한 종류로 맞춥니다. 장치에 설정을 적용하는 코드는 PipelineHandlerRkISP1::configure()와 PipelineHandlerISI::configure()입니다. 이 Platform Function들은 Application이 직접 호출하는 대상이 아니라 Platform을 수정할 때 여는 코드입니다. 검증만 바꾸면 된다고 가정하지 말고 장치의 경로 지원과 적용 코드까지 확인해 주십시오. 후보의 항목 수가 둘이거나 Stream 상한 이내라는 사실만으로 원하는 조합이 지원된다고 판단해서도 안 됩니다.

[카메라 발견부터 촬영 시작까지 · 설정 검증](https://ttolsun.github.io/libcamera-sdd/index.html#fig-discovery) · [후보 유무와 검사 결과에 따른 시험 분기](#d1-fig-vendor-raw-and-preview)

[Stream 후보와 경로](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-developers.html)

## 영상 조합의 설정 단계와 확인 순서

판단 대상은 원하는 영상 조합이 실제 카메라 설정까지 이어지는지입니다.

Sensor의 원시 데이터는 ISP를 거칩니다. ISP는 색 보정 등을 적용해 이 데이터를 사용할 수 있는 영상으로 바꾸는 처리 장치입니다. 이렇게 바뀐 영상이 처리 영상이며, 미리보기는 처리 영상으로 받습니다.

RAW는 처리 영상 Format으로 바꾸기 전의 Sensor 데이터입니다. 이 데이터는 Bayer Format입니다. Bayer Format은 빨강, 초록, 파랑 Pixel이 정해진 순서로 배열된 Format입니다.

Stream은 카메라가 영상을 내보내는 출력 하나입니다. 따라서 RAW와 미리보기를 함께 받으려면 Stream이 두 개 필요합니다.

영상 조합은 libcamera에 요청합니다. libcamera는 구조가 복잡한 카메라를 다루는 Open Source Library입니다.

libcamera 안에서는 Pipeline Handler가 장치 종류마다 다른 처리를 맡습니다. 아래에서는 줄여서 Handler라고도 부릅니다. `rkisp1`과 `imx8-isi`는 서로 다른 Handler이므로 같은 요청에도 결과가 다를 수 있습니다.

요청은 역할에서 시작합니다. 역할은 원하는 용도를 뜻합니다. 예를 들어 `Viewfinder`는 미리보기 역할이고 `Raw`는 RAW 역할입니다.

libcamera는 역할을 받아 설정의 후보를 만듭니다. 후보에는 Stream마다 하나씩 설정 항목이 순서대로 담기며, 각 항목은 Format과 크기를 가집니다. 후보를 만들 수 없으면 빈 값인 `nullptr`을 돌려줍니다.

후보는 `validate()`로 검사합니다. 이 Function은 설정을 필요에 따라 고치고 다음 상태 가운데 하나를 알려 줍니다.

- `Valid`: 설정이 유효합니다.
- `Adjusted`: 구성할 수는 있지만 요청과 다를 수 있습니다.
- `Invalid`: 설정이 유효하지 않습니다.

마지막으로 `configure()`가 설정을 카메라에 적용합니다. 이 Function이 0을 반환하면 성공이고 음수를 반환하면 실패입니다.

정상이라면 필요한 Stream이 모두 남습니다. Format과 크기는 제품의 허용 범위 안에 있고, `configure()`는 0을 반환합니다.

확인은 다음 순서로 합니다.

1. 원래 요청을 적습니다.
2. 후보를 받습니다.
3. `validate()`를 호출하기 전과 후의 설정을 비교합니다.
4. `configure()`의 반환값을 기록합니다.

## RkISP1·imx8-isi의 RAW·미리보기 동시 구성 제약

여기에서는 같은 카메라에서 RAW와 미리보기를 한 번에 받을 수 있는지를 판단합니다. 결론은 `rkisp1`과 `imx8-isi` 모두 이 조합을 구성할 수 없다는 것입니다.

`imx8-isi`는 항목이 두 개인 후보를 돌려줄 수 있습니다. 그러나 두 항목을 모두 RAW로 맞추거나 RAW 항목을 처리 영상 Format으로 바꿉니다. 따라서 항목 수만 보고 동시 수신이 된다고 판단하면 안 됩니다.

### 출력 경로, ISI Pipe와 영상 Format

`rkisp1`의 ISP에는 Main Path와 Self Path라는 출력 경로가 있습니다. Self Path는 구성에 따라 있을 수도 있고 없을 수도 있습니다.

ISI는 i.MX8 계열에서 영상 입력을 받아 크기와 Format을 처리하는 장치입니다. Pipe는 ISI 안에서 Sensor 입력을 연결받는 처리 단위입니다.

후보에 항목을 더할 때는 `addConfiguration()`을 사용합니다. 아래에서는 이 방법을 직접 추가라고 부릅니다.

처리 영상의 Format에는 YUV 방식과 RGB 방식이 있습니다. YUV는 색을 밝기 하나와 색 차이 둘로 나타냅니다. RGB는 색을 빨강, 초록, 파랑으로 나타냅니다.

`YUYV`는 처리 영상 Format 하나의 이름이며, 표에서 RAW 항목이 바뀌는 Format입니다.

### 요청 순서와 추가 방식별 조정 결과

표의 왼쪽 열은 확인할 상황이며, 나머지 두 열은 각 Handler의 결과입니다. 중괄호 안의 순서는 역할을 요청하는 순서입니다.

| 확인 항목 | `rkisp1` | `imx8-isi` |
| --- | --- | --- |
| 카메라 한 대의 Stream 상한 | Self Path가 있으면 2, 없으면 1입니다 | Pipe 수를 카메라 수로 나눈 몫과 3 가운데 작은 값입니다 |
| `{Viewfinder, Raw}` 순서로 요청 | 후보를 받지 못합니다(`nullptr`) | Sensor가 YUV와 Bayer를 모두 지원하면 RAW 항목이 `YUYV`로 바뀝니다 |
| `{Raw, Viewfinder}` 순서로 요청 | 후보를 받지 못합니다(`nullptr`) | 미리보기 항목의 Format과 크기가 첫 RAW 항목에 맞춰집니다 |
| 직접 추가한 뒤 처리 영상이 첫 항목인 경우 | RAW 항목이 삭제됩니다 | RAW 항목이 `YUYV`로 바뀝니다 |
| 직접 추가한 뒤 RAW가 첫 항목인 경우 | RAW 항목 하나만 남습니다 | 뒤 항목의 Format과 크기가 모두 RAW에 맞춰집니다 |
| 추가 제약 | 경로마다 받을 수 있는 Format과 크기가 다릅니다 | 항목이 2개 이상이면 입력 폭이 2048로 제한됩니다 |

### 역할 요청과 직접 추가의 보드 시험

보드에서는 역할 요청 시험과 직접 추가 시험을 모두 진행합니다. 위 표와 같은 결과가 나오면 두 Stream의 동시 수신은 되지 않는 것입니다.

먼저 역할 요청 시험을 다음 순서로 합니다.

1. `{Viewfinder, Raw}`와 `{Raw, Viewfinder}`를 각각 요청하고 후보를 받았는지 기록합니다.
2. 후보를 받았다면 항목 수, Format, 크기를 원래 요청과 항목별로 비교합니다.
3. `nullptr`이면 직접 추가 시험으로 넘어갑니다.

역할 요청으로 받은 후보는 이미 한 번 조정된 값입니다. 그래서 다시 호출한 `validate()`가 `Valid`여도 조정이 없었다는 뜻은 아닙니다. 이 때문에 원래 요청과 직접 비교해야 합니다.

이어서 직접 추가 시험을 다음 순서로 합니다.

1. 한 역할로 후보를 만듭니다.
2. 다른 역할로 따로 만든 후보의 항목을 `addConfiguration()`으로 추가합니다. 처리 영상이 첫 항목인 순서와 RAW가 첫 항목인 순서를 모두 시험합니다.
3. `validate()` 전후의 항목 수, Format, 크기와 반환된 상태를 기록합니다.
4. 결과가 제품 요구를 충족하면 `configure()`를 호출하고 반환값을 기록합니다.

후보를 바꾸지 않았더라도 validate()를 호출하고 결과를 확인해야 합니다. configure()는 카메라 상태 검사를 통과하면 다시 검증하며 결과가 Valid가 아니면 잘못된 요청을 뜻하는 -EINVAL로 거절합니다.

### <a id="d1-fig-vendor-raw-and-preview"></a>후보 유무와 검사 결과에 따른 시험 분기

역할 요청이 nullptr을 반환해도 직접 추가 시험은 이어서 진행합니다.

역할 조합 요청이 nullptr을 반환해도 각 단일 역할의 후보를 모두 확보할 수 있다면, 한 후보에 다른 후보의 항목을 직접 추가해 두 순서로 시험합니다. 필요한 단일 역할 후보도 nullptr이면 이 직접 추가 시험은 수행할 수 없습니다. validate() 결과가 Invalid이거나 요구를 충족하지 못하면 해당 구성의 시험을 중단합니다. 아래 그림의 직접 추가 경로도 필요한 단일 역할 후보를 모두 확보한 경우에만 적용됩니다.

```mermaid
flowchart TB
  v1["시험 담당자 · 두 순서의 역할 조합을 요청합니다"]
  v2["시험 담당자 · 후보를 원래 요청과 항목별로 비교합니다"]
  v3["시험 담당자 · 한 역할 후보에 다른 항목을 직접 추가합니다"]
  v4["시험 담당자 · 구성마다 validate#40;#41;를 호출하고 비교합니다"]
  v5["시험 담당자 · configure#40;#41;를 호출합니다"]
  v6["시험 담당자 · 해당 구성의 시험을 중단합니다"]
  v1 -->|"후보 있음"| v2
  v1 -->|"nullptr"| v3
  v2 -->|"비교 기록 후"| v3
  v3 -->|"두 순서 각각"| v4
  v4 -->|"요구 충족"| v5
  v4 -->|"Invalid 또는 요구 미충족"| v6
  v5 -->|"반환값이 0이 아님"| v6
```

### 동시 수신의 필수 여부에 따른 대응

동시 수신이 필수라면 이 두 구성으로는 요구를 충족할 수 없습니다.

필수가 아니라면 미리보기 구성과 RAW 구성을 번갈아 설정하는 방안을 검토할 수 있습니다. 이때 전환 시간과 화면이 끊기는 정도는 보드에서 측정해야 합니다.

### imx8-isi의 Stream 상한·Sensor 출력 예외

표의 두 항목 결과는 Stream 상한이 2 이상일 때의 결과입니다. 상한이 1이면 역할 두 개의 요청은 `nullptr`이 되고, 직접 추가한 둘째 항목은 잘립니다.

다음 경우도 확인해야 합니다.

- Sensor가 RAW만 출력하면 미리보기 역할의 후보도 RAW가 됩니다.
- Sensor에 지원되는 Bayer Format이 없으면 RAW 역할의 요청은 `nullptr`이 됩니다.
- 처리 영상이 첫 항목인데 Sensor가 호환되는 YUV/RGB 출력을 만들 수 없으면 `Invalid`가 됩니다.
- 제한된 폭 안에서 알맞은 Sensor 크기를 찾지 못해도 `Invalid`가 됩니다.

## 보드 구성별 카메라당 Stream 상한

여기에서는 대상 보드의 카메라 한 대가 Stream을 최대 몇 개까지 받을 수 있는지 판단합니다.

상한은 Platform 이름만으로 정해지지 않으므로 보드의 구성을 먼저 확인해야 합니다. Platform은 카메라를 사용하는 칩, 보드, Driver를 묶어 가리키는 말입니다. Driver는 Hardware를 움직이는 Software입니다.

### Self Path 유무에 따른 RkISP1 상한

Kernel은 운영체제의 중심 부분입니다. Kernel은 카메라를 이루는 장치들의 연결 관계를 Media Graph로 제공합니다.

`rkisp1`은 이 Graph에 `rkisp1_selfpath` 항목이 있는지를 봅니다. 있으면 상한이 2이고, 없으면 1입니다.

### Pipe·카메라 수에 따른 imx8-isi 배정

`imx8-isi`는 Pipe 수를 카메라 수로 정수 나눗셈하며 소수점 아래는 버립니다. 그 값과 3 가운데 작은 값을 카메라마다 배정합니다.

아래 표에서 왼쪽 두 열은 셋째 열의 상한을 계산할 때 사용한 가정입니다. 마지막 열은 그 결과의 뜻을 보여 줍니다. 숫자는 계산 방식을 보여 주는 가정이며 특정 칩의 사양이 아닙니다.

표의 matching은 Handler가 맡을 장치를 찾아 카메라를 구성해 보는 단계입니다.

| Pipe 수 | 카메라 수 | 카메라 한 대의 상한 | 해석 |
| --- | --- | --- | --- |
| 2 | 1 | 2 | 한 카메라가 두 개를 모두 씁니다 |
| 2 | 2 | 1 | 카메라마다 Stream 하나만 받습니다 |
| 8 | 1 | 3 | Pipe가 남아도 3을 넘지 않습니다 |
| 8 | 3 | 2 | 6개를 배정하고 2개는 어느 카메라에도 배정하지 않습니다 |
| 2 | 3 | 없음 | 카메라가 Pipe보다 많아 장치 matching이 실패합니다 |

### 개수 판정의 범위와 다중 카메라 재확인

보드의 Self Path 유무, Pipe 수, 카메라 수를 확인해 위 규칙에 넣습니다.

필요한 Stream 수가 상한보다 많으면 그 조합은 개수 조건을 통과하지 못합니다. 상한 이내라는 결과는 개수 조건을 통과했다는 뜻일 뿐입니다. 크기와 Format 때문에 구성이 거절될 수 있습니다.

`imx8-isi`에서는 카메라를 추가하면 기존 카메라의 상한이 줄 수 있습니다. 따라서 카메라 한 대로 시험해 통과한 조합은 카메라 두 대를 장착한 제품에서 다시 확인해야 합니다.

이 상한들은 두 Handler의 규칙이며 libcamera 전체의 한계가 아닙니다.

## Raspberry Pi의 RAW·처리 영상 혼합

여기에서는 Raspberry Pi에서 RAW 항목과 처리 영상 항목을 직접 함께 넣었을 때의 결과를 판단합니다.

Raspberry Pi의 카메라 Platform은 영상 처리 Hardware에 따라 VC4 계열과 PiSP로 나뉩니다. VC4는 일부 모델에 들어 있는 브로드컴 영상 처리 Hardware 계열입니다. PiSP는 Raspberry Pi 5에 쓰이는 영상 처리 Hardware입니다.

Raspberry Pi Handler는 RAW 항목 하나와 처리 영상 항목 하나를 직접 추가했을 때, 두 종류를 섞었다는 이유로 항목을 지우지 않습니다. `rkisp1`은 같은 입력에서 한쪽을 지웁니다. 따라서 Platform을 바꾸면 남는 Stream 수가 달라집니다.

아래 표의 왼쪽 열은 확인할 상황이며, 나머지 두 열은 Platform별 처리입니다. `Adjusted`와 `Invalid`는 `validate()`가 알려 주는 상태입니다.

| 확인 항목 | `rkisp1` | Raspberry Pi (VC4, PiSP) |
| --- | --- | --- |
| RAW 1개와 처리 영상 1개 | 첫 항목의 종류에 맞춰 다른 종류를 지웁니다 | 개수 검사를 통과하고 두 항목을 나누어 다룹니다 |
| 개수 초과 | 뒤 항목을 잘라 `Adjusted`로 만듭니다 | RAW가 2개 이상이거나 처리 영상이 3개 이상이면 `Invalid`입니다 |
| RAW의 크기와 Format | 처리 영상이 첫 항목이면 RAW 항목이 남지 않습니다 | Sensor Format에 맞춰 바뀔 수 있습니다 |

### 혼합 설정의 요청·결과 비교

대상 보드에서 RAW와 처리 영상을 직접 추가합니다. 그다음 `validate()` 상태와 항목별 Format 및 크기를 기록합니다. 기록한 결과는 원래 요청과 항목별로 비교합니다.

### VC4·PiSP의 RAW 조정과 실패 조건

개수 검사 통과가 구성 성공을 뜻하지는 않습니다. Sensor 설정이 맞지 않거나 장치의 Format 시험이 실패하면 `Invalid`가 됩니다. 처리 영상의 크기와 Format도 조정될 수 있습니다.

VC4와 PiSP는 RAW의 Format을 서로 다르게 고칩니다. PiSP는 RAW를 16비트 계열 Format으로 바꿉니다.

고객 요구서에는 RAW의 Bit Depth와 Packing이 적혀 있을 수 있습니다. Bit Depth는 Pixel 값 하나를 나타내는 비트 수입니다. Packing은 Pixel 값을 Memory에 담는 방식입니다. 요구서에 이 두 가지가 적혀 있다면 `validate()` 뒤의 값과 비교해야 합니다.

## 개수의 의미와 적용 중단 판단

여기에서는 결과를 받아들일지 적용을 중단할지를 판단합니다.

### 역할·Stream 설정·Buffer·Request 수

"두 개"나 "네 개"라는 말은 무엇을 세는지에 따라 뜻이 달라집니다.

Buffer는 영상 한 장의 데이터를 담는 Memory입니다. `Request`는 Buffer와 Control 값을 담아 카메라의 Queue에 넣는 작업 단위입니다.

아래 표는 각 값이 무엇을 세는지와 가정한 제품에서의 예를 보여 줍니다.

| 값 | 세는 대상 | 가정한 제품에서의 예 |
| --- | --- | --- |
| 역할 수 | 처음에 원하는 용도 | 미리보기와 RAW, 2개입니다 |
| Stream 설정 수 | 조정을 거친 뒤 남은 출력 | 1개로 줄 수 있습니다 |
| Buffer 수(`bufferCount`) | Stream 하나에 쓸 Buffer | `rkisp1`은 최소 4개입니다 |
| Request 수 | Capture를 위해 Queue에 넣는 `Request` | Application이 정합니다 |

Buffer가 4개라고 해서 Stream을 4개 받을 수 있는 것은 아닙니다. `Request`를 여러 개 넣어도 Stream은 늘지 않습니다.

### validate 결과 비교와 configure 재검증

validate()가 Adjusted를 반환하면 바뀐 항목을 원래 요청과 비교해 제품 요구를 충족하는지 판단합니다.

### 재검사의 설정 조정과 Adjusted 반환

앞서 조정을 수용한 설정을 configure가 다시 검사했을 때 Adjusted가 나오는 상황을 가정한 사례입니다. 이때 Camera는 호출자에게 -EINVAL을 반환해 거절합니다. 앞선 첫 검사의 Adjusted 자체는 영구 실패가 아닙니다. 재검사의 Valid는 설정을 적용하기 위한 전제일 뿐이며 성공을 보장하지 않습니다.

```mermaid
flowchart TB
  v1["Camera · validate 호출"]
  v2["설정 · Adjusted 반환"]
  v1 -->|"검사에서 조정이 발생한 경우"| v2
```

### Stream 결과와 configure 실패의 중단 기준

제품에서는 다음 가운데 하나라도 해당하면 중단하도록 정하는 것을 권합니다.

1. 후보를 받지 못했거나 상태가 `Invalid`입니다.
2. Stream 설정 수가 필요한 수보다 적습니다.
3. RAW여야 하는 항목이 처리 영상 Format으로 바뀌었거나, 처리 영상 Format이어야 하는 항목이 RAW가 되었습니다.
4. 크기나 Format이 제품의 허용 범위를 벗어났습니다.
5. `configure()`가 0이 아닌 값을 반환합니다.

Buffer 수만 늘어난 경우처럼 허용할 수 있는 조정도 있습니다. 따라서 상태 값 하나로 판단하지 말고 원래 요청과 결과를 항목별로 비교합니다.

다음으로 보드의 상한을 확인하고, 위 다섯 조건에 제품의 허용 크기와 Format을 채워 넣습니다.

### --strict-formats 검사의 한계

`cam`은 libcamera의 검증 도구입니다. 이 도구의 `--strict-formats` 옵션은 `validate()`가 설정을 조정하면 진행을 막습니다.

그러나 후보를 만드는 단계에서 이미 바뀐 값은 잡아내지 못할 수 있습니다. 따라서 이 옵션에만 기대어서는 안 됩니다.
