# Stream 후보와 경로 배정

검토용 문서

미리보기용 설정 후보를 받아 크기 하나를 바꾼 뒤 적용했더니 거절될 수 있습니다. 후보는 확정된 구성이 아니라 검증을 시작하기 위한 출발점입니다.

<details open>
<summary>이 문서의 용어: Stream, StreamRole, CameraConfiguration, RAW 외 21개</summary>

- **Stream**: Stream은 카메라가 영상을 내보내는 출력 하나를 나타내는 Object입니다. Request는 이 출력에 사용할 Buffer와 Control 값을 담는 별도의 작업 단위입니다. 둘의 역할을 구분해 보세요.
- **StreamRole**: 미리보기, 녹화, 정지 영상, RAW처럼 원하는 용도를 알려 주는 값입니다.
- **CameraConfiguration**: CameraConfiguration은 여러 StreamConfiguration을 순서대로 담아 함께 검증하는 Object입니다. CameraConfiguration::validate가 Adjusted를 반환하면 설정이 조정된 것입니다. 적용하기 전에 바뀐 내용을 확인하세요.
- **RAW**: Sensor가 내보낸 데이터를 완성된 영상 Format으로 처리하기 전의 영상 데이터입니다. Sensor에 따라 Bayer 데이터나 단색 데이터 등이 될 수 있습니다.
- **Sensor**: 빛을 받아 Pixel 값으로 바꾸어 영상 데이터를 내보내는 부품입니다.
- **ISP**: 이미지 Sensor가 내보낸 원시 데이터를 색 보정과 잡음 제거 등을 거쳐 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.
- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **Format**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 흘려보낼 수 있습니다.
- **Buffer**: 데이터를 담아 두는 Memory 영역입니다. 영상 전체가 항상 하나의 Buffer에 담긴다고 가정하지 말고, 용도와 Format에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.
- **Pipeline Handler**: 장치 종류마다 다른 처리를 맡는 담당자입니다. 예를 들어 \`uvcvideo\` Handler는 USB 비디오 Class 카메라를 맡습니다.
- **ISI**: i.MX8 계열에서 영상 입력을 받아 크기와 Format을 처리하는 Image Sensing Interface입니다.
- **YUV**: 영상의 색을 밝기 성분 하나와 색 차이 성분 두 개로 나누어 나타내는 방식입니다.
- **RkISP1**: Rockchip의 일부 칩 등에 들어가는 ISP와 이를 움직이는 Kernel Driver의 이름입니다. libcamera에는 이 ISP를 맡는 같은 이름의 Pipeline Handler가 있습니다.
- **Dewarper**: 렌즈 Distortion Correction 등을 위해 ISP 출력 뒤에서 영상을 다시 처리하는 장치입니다.
- **Crossbar**: 여러 Sensor 입력을 ISI Pipe에 연결하는 전환 장치입니다.
- **Media Bus Code**: Sensor와 Hardware 블록 사이에서 주고받는 데이터 Format을 나타내는 값입니다.
- **RGB**: 빨강, 초록, 파랑의 세 가지 색 성분을 조합하여 Pixel의 색을 나타내는 방식입니다.
- **Platform**: 카메라를 사용할 칩과 보드, 그 위에서 동작하는 Driver를 묶어 가리키는 말입니다.
- **VC4**: 라즈베리 파이의 일부 모델에 들어 있는 브로드컴 영상 처리 Hardware 계열을 가리키는 이름이며, 이 장에서는 해당 계열용 카메라 Platform을 구분할 때 씁니다.
- **PiSP**: Raspberry Pi 5에 쓰이는 영상 처리 Hardware의 이름입니다. libcamera는 VC4 계열과 별도의 Pipeline Handler로 다룹니다.
- **bufferCount**: Stream 하나에 사용할 Buffer의 수를 나타내는 설정 값입니다.
- **Mapping**: Buffer를 프로그램이나 출력 장치가 사용할 수 있도록 연결하는 일입니다. 예를 들어 cam이 Buffer의 내용을 파일로 저장할 때는 내용을 읽을 수 있도록 Buffer를 프로그램의 Memory 주소에 연결합니다.
- **vimc**: 실제 카메라 없이 시험하는 데 쓰는 가상 미디어 Driver입니다.
- **File Descriptor**: File Descriptor는 프로그램이 연 파일이나 장치를 가리키는 번호입니다. 예를 들어 DMA-BUF를 공유하거나 이미 열린 장치를 전달할 때 이 번호가 무엇을 가리키는지 확인하세요.
- **lc-compliance**: 카메라가 libcamera에서 기대하는 대로 동작하는지 시험하는 libcamera의 명령행 프로그램입니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

Camera::generateConfiguration()은 원하는 용도를 뜻하는 StreamRole 목록을 받아, Handler가 만든 CameraConfiguration 후보를 돌려줍니다. Stream은 카메라의 영상 출력 하나이며, Application은 후보를 고친 뒤 validate()로 그대로 사용 가능한 Valid, 값이 바뀐 Adjusted, 구성할 수 없는 Invalid를 확인합니다. Camera::configure()는 그사이 달라진 값이 장치에 전달되지 않도록 다시 검증하고 Valid인 설정만 Handler에 넘깁니다. 상태 검사는 Camera가, 출력 조합과 경로 배정은 장치별 Handler가 맡으므로 거절 원인은 이 두 단계를 나누어 찾으면 됩니다.

[카메라 발견부터 촬영 시작까지 · 설정 적용](https://ttolsun.github.io/libcamera-sdd/index.html#fig-discovery) · [configure의 거절 분기와 Active Stream 갱신](#d1-fig-dev-configure-revalidation)

[출력 조합과 Stream](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-vendors.html)

## Stream 설정의 Object 관계와 적용 순서

### RAW와 처리 영상의 데이터 구분

Sensor는 빛을 영상 데이터로 바꾸며 RAW는 처리 전의 Sensor Bayer 데이터입니다. Bayer는 빨강과 초록과 파랑 Pixel의 배열 방식이며 ISP는 원시 데이터에 색 보정과 잡음 제거 등을 적용해 처리 영상을 만듭니다.

### Camera, Stream 설정, Handler의 연결

libcamera는 이 장에 나오는 Object들을 제공하는 카메라 Software입니다. Application이 카메라 하나를 다룰 때 호출하는 Object는 `Camera`입니다.

카메라의 영상 출력 하나는 `Stream`이라는 Object로 나타냅니다.

원하는 용도는 `StreamRole`이라는 값으로 알립니다. 이 값을 아래에서는 역할이라고 부릅니다. 미리보기 역할은 `Viewfinder`입니다. 녹화 역할은 `VideoRecording`입니다. 정지 영상 역할은 `StillCapture`입니다. 원시 데이터 역할은 `Raw`입니다.

Stream 설정을 순서대로 담고 함께 검증하는 Object는 `CameraConfiguration`입니다. Object 안의 설정 하나를 항목이라고 부릅니다. 항목에는 Format, 크기, Buffer 수가 들어갑니다. Buffer는 촬영한 영상 한 장을 담는 Memory입니다.

Pipeline Handler는 장치 종류에 따라 다른 처리를 맡는 Object이며, 줄여서 Handler라고 부릅니다. `Camera`는 Application의 요청을 받아 Handler를 호출합니다.

이 장에 나오는 `rkisp1` Handler는 Main Path와 Self Path라는 출력 경로를 가진 ISP를 맡습니다.

ISI는 i.MX8 계열에서 영상 입력을 받아 크기와 Format을 처리하는 장치입니다. 이 장치는 `imx8-isi` Handler가 맡습니다.

### 사용권 획득부터 Request Queueing까지의 단계

```
카메라의 사용권을 얻습니다
generateConfiguration(): 역할에 맞는 설정 후보를 만듭니다
Application이 필요하면 후보의 값을 고칩니다
validate(): 설정을 검사하고 필요하면 조정합니다
configure(): 검증된 설정을 장치에 적용합니다
Capture를 시작하고 Request를 Queue에 넣습니다
```

여기서 Request는 영상을 Capture해 달라고 카메라에 맡기는 작업 단위입니다. Queue는 처리할 작업을 들어온 순서대로 모아 두는 목록입니다.

사용권을 얻는 단계를 획득이라고 합니다. 이 단계는 `acquire()` Function이 맡습니다. 카메라가 목록에 보인다고 해서 획득까지 된 것은 아닙니다.

`validate()`의 결과는 세 가지입니다.

1. `Valid`는 설정을 그대로 쓸 수 있다는 뜻입니다.
2. `Adjusted`는 값을 바꾸었다는 뜻입니다.
3. `Invalid`는 설정을 받아들일 수 없다는 뜻입니다.

## 역할별 설정 후보의 생성과 선택

`generateConfiguration()`은 역할 목록을 받아 설정 후보를 만듭니다. 돌려받는 Object는 확정된 구성이 아니라 출발점이 되는 후보입니다. 후보를 만드는 일, 설정을 직접 고치는 일, 검증하고 적용하는 일은 서로 다른 단계입니다.

### Camera의 선행 검사와 Handler의 후보 생성

Camera의 generateConfiguration()은 카메라 상태를 확인한 뒤 역할 수가 streams()의 크기를 넘으면 nullptr을 반환합니다. 이 선행 검사를 통과해야 Handler의 후보 생성과 그 안의 상한 검사에 도달합니다.

`rkisp1`과 `imx8-isi`는 후보를 만든 뒤 내부에서 `validate()`를 호출하고, 반환 상태는 버립니다. 그래서 돌려받은 Object에는 조정이 이미 반영되어 있을 수 있습니다. `Invalid`인 Object가 반환될 수도 있습니다.

### cam의 역할 재시도와 후보 수락 조건

`cam`은 명령행 옵션을 받아 카메라를 설정하고 영상을 Capture하는 프로그램입니다. 그중 Stream 옵션은 원하는 Stream의 역할과 설정을 적는 옵션입니다.

1. Stream 옵션이 하나라도 있으면 그 옵션으로 만든 역할 목록 하나만 시험합니다. 코드 주석은 역할을 명시한 경우에는 다른 역할을 시험할 필요가 없다고 설명합니다. 역할을 적지 않았거나 잘못 적은 항목의 역할은 `Viewfinder`가 됩니다.
2. Stream 옵션이 전혀 없으면 `Viewfinder` 하나를 먼저 시험합니다. 실패하면 `Raw` 하나를 시험합니다. 두 역할을 함께 요청하는 것은 아닙니다.
3. 후보가 있고 항목 수가 역할 수와 같으면 수락합니다. 이 단계에서는 Format과 크기를 비교하지 않습니다.
4. 영상의 방향 옵션과 Stream 옵션을 후보에 반영한 뒤 `validate()`를 호출합니다.
5. 결과가 `Invalid`이면 중단합니다. `Adjusted`이면 `--strict-formats` 옵션이 있을 때만 중단합니다.

### 역할 목록 시험에서 설정 보관까지의 분기

Stream 옵션이 있으면 역할 목록은 하나이며 RAW를 다시 시도하지 않습니다.

```mermaid
flowchart TB
  v1["cam · 역할 목록 결정"]
  v2["Handler · 후보 생성"]
  v3["cam · 항목 수 비교"]
  v4["cam · 옵션 반영·validate"]
  v5["cam · 설정 보관"]
  v6["cam · 중단"]
  v1 -->|"목록 하나 시험"| v2
  v2 -->|"결과 반환"| v3
  v3 -->|"실패하고 다음 목록 있음"| v2
  v3 -->|"개수 일치"| v4
  v3 -->|"남은 목록 없음"| v6
  v4 -->|"Valid 또는 Adjusted 허용"| v5
  v4 -->|"반영 실패, Invalid, strict의 Adjusted"| v6
```

### 빈 역할 목록과 숨은 Format 조정

빈 역할 목록을 주면 `rkisp1`과 `imx8-isi`는 빈 설정을 반환하며, 이것은 실패가 아닙니다.

크기만 지정해도 Stream 옵션이 있는 것으로 칩니다. 이때는 `Raw`를 다시 시도하지 않습니다. RAW가 필요하면 역할에 `raw`를 직접 지정해야 합니다.

Handler의 내부 검증에서 이미 반영한 조정은 cam이 검증할 때 Adjusted로 다시 나타나지 않을 수 있습니다. 따라서 --strict-formats를 통과해도 항목마다 Format인 pixelFormat과 크기인 size를 원래 요청과 비교해야 합니다.

예를 들어 `imx8-isi`에서는 RAW 요청이 `YUYV`라는 처리 Format의 후보로 바뀔 수 있습니다. 이 Format은 색을 밝기 성분과 색 차이 성분으로 나누어 나타내는 YUV 방식입니다. 이렇게 바뀐 후보도 항목 수가 같으면 수락될 수 있습니다. 처리 영상 역할에 RAW가 들어간 후보도 마찬가지입니다.

`cam`은 화면 출력 옵션 `--display`를 지원하도록 빌드되기도 합니다. 이 옵션을 사용하면 `Viewfinder` Stream 하나만 허용합니다.

## 직접 추가한 설정의 검증과 configure 재검증

`addConfiguration()`은 설정 Object에 항목을 직접 추가합니다. 아무 검사 없이 목록 뒤에 붙입니다. 따라서 역할 요청으로는 후보를 받지 못하는 조합도 직접 만들 수는 있습니다. 그 조합의 판정은 `validate()`에서 이루어집니다.

### 원래 요청 보존과 조정 결과의 수락

직접 구성할 때는 다음 순서를 권합니다.

1. 원래 요청의 항목 수, Format, 크기, Buffer 수를 따로 저장합니다. `validate()`가 Object의 값을 그 자리에서 고치기 때문입니다.
2. `validate()`를 호출하고 결과가 `Invalid`이면 중단합니다.
3. 결과를 저장해 둔 요청과 비교해 수락할지 정합니다.
4. 수락한 Object를 다시 검증해 `Valid`인지 확인합니다.
5. 획득한 카메라에 `configure()`를 호출하고 반환값을 검사합니다.

### 상태 검사와 Valid 전용 재검증

`configure()`는 검증된 설정을 장치에 적용합니다. 먼저 카메라 상태를 확인합니다. 카메라 연결이 해제되었으면 `-ENODEV` 오류를 돌려줍니다. 획득 전처럼 구성할 수 없는 상태이면 오류는 `-EACCES`입니다.

그다음 모든 항목에서 `Stream` 연결을 지우고 `validate()`를 다시 호출합니다.

여기서는 `Valid`만 통과합니다. `Adjusted`도 `-EINVAL` 오류가 됩니다. 이 오류는 전달한 값이나 요청이 올바르지 않다는 뜻입니다.

libcamera의 Handler 작성 안내는 `validate()`가 입력을 신뢰하지 않아야 한다고 설명합니다. `configure()`의 재검증도 같은 취지로 해석할 수 있습니다. 다만 이것은 해석이며, 안내가 재검증의 이유를 직접 밝힌 것은 아닙니다.

재검증을 통과하면 Handler가 Hardware를 구성합니다. Handler가 성공한 뒤에 `Camera`는 Active Stream 목록을 갱신합니다. Active Stream은 이번 구성에 참여하는 Stream입니다. 카메라 상태도 이때 설정 완료를 뜻하는 `Configured`가 됩니다.

### <a id="d1-fig-dev-configure-revalidation"></a>configure의 거절 분기와 Active Stream 갱신

validate가 Adjusted를 반환하면 Application은 조정 내용을 검토할 수 있습니다. configure는 Adjusted를 거절합니다.

Camera는 configure()에서 다시 검증하며 Valid만 통과시킵니다. 재검증 결과가 Adjusted 또는 Invalid이면 오류를 반환합니다.

```mermaid
flowchart TB
  v1["Application · configure 호출"]
  v2["Camera · 상태 확인"]
  v3["Camera · 재검증"]
  v4["Handler · Hardware 구성"]
  v5["Camera · Active Stream 갱신"]
  v6["Camera · 오류 반환"]
  v1 -->|"상태 검사"| v2
  v2 -->|"허용 상태"| v3
  v2 -->|"EACCES 또는 ENODEV"| v6
  v3 -->|"Valid"| v4
  v3 -->|"Adjusted 또는 Invalid"| v6
  v4 -->|"성공"| v5
  v4 -->|"실패"| v6
```

### Hardware와 첫 항목에 따른 RAW 추가 결과

미리보기 후보에 RAW 항목을 직접 추가하면 결과가 다음과 같이 갈립니다.

| 조건 | 추가한 RAW 항목 |
| --- | --- |
| `rkisp1`, 첫 항목이 처리 영상 | 제거합니다 |
| `imx8-isi`, 카메라의 Stream이 1개 | 상한을 넘으므로 잘라 냅니다 |
| `imx8-isi`, Stream이 2개 이상이고 첫 항목이 처리 영상 | `YUYV`로 바꿉니다 |
| `imx8-isi`, Stream이 2개 이상이고 첫 항목이 RAW | 첫 항목의 RAW Format과 크기로 맞춥니다 |

`imx8-isi`에서는 Bayer 데이터만 내는 Sensor의 미리보기 후보가 RAW일 수 있습니다. 따라서 항목을 추가하기 전에 첫 항목의 Format을 확인해야 합니다.

항목이 둘이 되면 폭 상한이 2048로 줄어듭니다. 이때 알맞은 Sensor 크기가 없으면 `Invalid`입니다.

### configure 실패별 오류와 점검 대상

| 실패 지점 | 결과 | 확인할 것 |
| --- | --- | --- |
| 카메라 연결 해제 | `-ENODEV` | 장치 상태입니다 |
| 획득 전이거나 허용되지 않는 상태 | `-EACCES` | `acquire()` 여부입니다 |
| 재검증 결과가 `Valid`가 아님 | `-EINVAL` | Object가 바뀌었는지 비교합니다 |
| Handler의 `configure` 실패 | Handler의 오류 값 | Handler 로그와 장치 상태입니다 |
| Handler가 `Stream`을 연결하지 않음 | `Fatal` 로그를 남깁니다 | Handler 구현 오류입니다 |

빈 설정은 `rkisp1`과 `imx8-isi` 모두 `Invalid`로 판정합니다.

## <a id="d1-dev-rkisp1-paths"></a>RkISP1의 Main Path와 Self Path 배정

`rkisp1`의 `validate()`는 각 항목을 Main Path나 Self Path에 배정합니다. 두 경로는 받을 수 있는 Format과 크기가 다를 수 있습니다.

항목의 순서가 곧 경로가 되는 것은 아닙니다. 역할로 후보를 만들 때는 첫 항목을 Main Path, 둘째 항목을 Self Path 기준으로 만듭니다. 최종 배정은 `validate()`가 다시 정합니다.

### Self Path 유무와 동시 출력 상한

운영체제는 카메라를 이루는 장치들의 연결을 Media Device라는 Graph로 나타냅니다. 이 Graph의 구성 요소 하나를 entity라고 합니다.

`rkisp1_selfpath`라는 entity가 있으면 사용할 수 있는 경로는 2개입니다. 없으면 Main Path 1개입니다.

카메라는 `createCamera()` Function이 만듭니다. 이 Function은 Self Path가 없어도 두 경로의 Stream을 모두 카메라에 등록합니다. 따라서 `streams()`의 크기가 2라고 해서 두 Stream을 함께 받을 수 있는 것은 아닙니다.

### 상한 절단과 RAW 혼합 제거

`validate()`는 먼저 목록을 정리합니다. 여기에 나오는 Sensor 설정은 Application이 Sensor의 Bit Depth나 출력 크기 등을 지정하는 설정 묶음입니다. Bit Depth는 Pixel 값 하나를 나타내는 비트 수입니다.

1. 빈 설정이나 잘못된 Sensor 설정은 `Invalid`입니다. Sensor 설정의 Bit Depth는 8, 10, 12만 받습니다.
2. 경로 수를 넘는 항목을 뒤에서부터 잘라 내고 `Adjusted`로 표시합니다. 경로가 하나이면 첫 항목만 남습니다.
3. 남은 첫 항목이 RAW면 그 하나만 남깁니다. 아니면 RAW 항목을 모두 지웁니다.

3번의 이유는 RAW와 처리 영상을 동시에 Capture할 수 없기 때문입니다. 코드 주석은 첫 Stream이 종류를 정하게 한다고 설명합니다.

상한에 따른 절단은 RAW 정리보다 먼저입니다. 그래서 경로가 둘일 때 `[YUV, Raw, YUV]`를 넣으면 셋째가 먼저 잘립니다. 이어서 RAW가 지워져 `YUV` 하나만 남습니다. 처리 영상 두 개와 RAW 하나를 넣어도 처리 영상 하나만 남을 수 있는 것입니다. `[Raw, YUV]`를 넣으면 RAW만 남습니다.

### 항목 평가 순서와 경로별 조정 시도

항목이 두 개이고 첫 항목이 두 경로에 모두 맞으면 둘째 항목부터 평가합니다. 첫 항목은 둘째 항목이 쓰지 않는 경로에서도 처리할 수 있기 때문입니다. 두 항목이 모두 어느 경로에나 맞으면 둘째가 Main Path를, 첫째가 Self Path를 받습니다.

항목마다 다음 순서로 시험합니다. Self Path가 없으면 Main Path만 시험합니다.

1. 값을 조정하지 않고 Main Path를 시험합니다.
2. 조정 없이 Self Path에서 시험합니다.
3. 조정을 허용하고 Main Path에서 시험합니다.
4. Self Path에 조정을 허용해 시험합니다.

남은 경로가 모두 거절하면 `Invalid`입니다. 앞에서 정한 배정을 되돌려 다시 찾는 코드는 없습니다.

Buffer 수가 4보다 작은 항목은 조정 없이 시험하면 통과하지 못합니다. 조정을 허용한 시도에서는 Buffer 수를 4로 올리고 `Adjusted`가 됩니다.

### 경로 수용, 조정, 거절의 분기

항목이 둘이고 첫 항목이 두 경로에 모두 맞으면 둘째 항목을 먼저 평가합니다.

```mermaid
flowchart TB
  v1["validate · 개수·RAW 정리"]
  v2["validate · 평가 순서 결정"]
  v3["validate · 무조정 시도"]
  v4["validate · 조정 시도"]
  v5["validate · 경로 확정"]
  v6["validate · Invalid 반환"]
  v1 -->|"남은 항목"| v2
  v2 -->|"항목별 평가"| v3
  v3 -->|"그대로 수용"| v5
  v3 -->|"두 경로 불가"| v4
  v4 -->|"조정해 수용"| v5
  v4 -->|"모두 거절"| v6
  v5 -->|"다음 항목 있음"| v3
```

### Dewarper 사용 시 조정 판정 기준

Dewarper는 렌즈 Distortion Correction 등을 위해 ISP 출력 뒤에서 영상을 다시 처리하는 장치입니다. 처리 영상에 Dewarper를 쓰면 위의 1번과 2번 시도에서 판정 기준이 다릅니다. 이 두 시도를 이 장에서는 조정 없는 시도라고 부릅니다.

이때는 값을 검사하는 곳이 두 군데입니다. 먼저 Main Path나 Self Path가 ISP 출력의 값을 검사합니다. 그다음 Dewarper가 자신이 내보낼 영상의 값을 검사합니다. Dewarper 출력은 ISP 경로와 별개이므로, 출력 크기를 원래 요청한 값으로 되돌린 뒤 검사합니다.

조정 없는 시도의 판정은 Dewarper를 쓰는지에 따라 다릅니다. Dewarper를 쓰지 않을 때는 경로의 검사에서 값이 바뀌면 그 시도가 실패하며, Dewarper 출력은 검사하지 않습니다.

Dewarper를 쓸 때는 경로의 검사에서 값이 바뀌었다는 이유로는 실패하지 않습니다. 그 대신 Dewarper 출력의 검사에서 값이 바뀌면 그 시도가 실패합니다.

경로가 항목을 `Invalid`로 판정한 시도는 Dewarper를 써도 실패합니다.

시도 하나가 실패해도 설정이 곧바로 `Invalid`가 되는 것은 아닙니다. 위의 순서에 따라 다음 시도로 넘어갑니다. 조정을 허용하는 3번과 4번 시도에서는 Dewarper 출력이 조정되었다는 이유로 실패하지 않습니다.

### 역할 수와 RAW 혼합에 따른 후보 거절

거절하는 위치와 로그는 역할 수와 경로 수에 따라 다릅니다. 아래 표는 카메라 상태 검사를 통과한 요청을 기준으로 합니다.

| 요청 | 먼저 거절하는 곳 | `rkisp1` 로그 |
| --- | --- | --- |
| 경로가 하나이고 역할이 두 개 | `rkisp1`의 `generateConfiguration()`에 있는 경로 수 검사 | `Too many stream roles requested` |
| 경로가 둘이고 RAW와 다른 역할이 하나씩 | 같은 Function의 RAW 역할 검사 | `Can't capture both raw and processed streams` |
| 역할이 세 개 이상 | `Camera`의 Stream 수 검사 | Handler를 호출하지 않으므로 남지 않음 |

세 경우 모두 `nullptr`을 반환합니다. 예를 들어 `[Viewfinder, Raw]` 요청은 경로가 둘인 장치에서는 RAW 혼합 로그를 남깁니다. 경로가 하나인 장치에서는 경로 수 검사에 먼저 걸립니다.

어느 쪽도 조정된 후보를 돌려주지 않습니다. 따라서 위의 RAW 정리 규칙은 직접 만들거나 수정한 설정에 적용됩니다.

`configure()`의 코드 주석은 i.MX8 계열의 하나인 i.MX8MP에 경로가 하나만 있다고 설명합니다. 다만 상한을 계산하는 코드는 칩의 리비전, 즉 Hardware 버전이 아니라 `rkisp1_selfpath`의 유무를 확인합니다.

## imx8-isi의 Pipe 분배와 지원 불가 조합

`imx8-isi`는 설정 조합을 검사하기 전에 카메라별 Stream 수의 상한을 먼저 고정합니다. 고정하는 시점은 matching 단계입니다. matching은 Handler가 자신이 맡을 장치를 찾아 카메라를 구성하는 단계입니다.

### 카메라별 Pipe 몫과 Stream 상한

Pipe는 ISI에서 Stream의 Buffer를 받아 처리하는 단위입니다. Pipe 수를 카메라 수로 정수 나눗셈한 값이 카메라별 몫입니다.

카메라 하나의 데이터를 담는 Object는 `ISICameraData`입니다. 이 Object는 카메라별 몫과 Constant `kNumStreams`의 값 3 가운데 작은 값만큼 Stream을 만듭니다.

Crossbar는 여러 Sensor 입력을 ISI Pipe에 연결하는 전환 장치입니다. Handler는 카메라마다 Crossbar 출력의 시작 위치를 겹치지 않게 잡고 연결 경로를 등록합니다. 카메라 수가 Pipe 수보다 많으면 matching이 실패합니다.

### 첫 항목 Format에 따른 RAW·YUV 검증

`imx8-isi`의 `validate()`는 상한을 넘는 항목을 잘라 내고 `Adjusted`로 표시합니다. 그다음 남은 첫 항목의 Format으로 검증 방법을 고릅니다. 그래서 항목의 순서를 바꾸면 결과가 달라집니다.

첫 항목이 RAW면 `validateRaw` Function이 검증합니다. 첫 항목이 처리 영상이면 `validateYuv` Function이 맡습니다.

Media Bus Code는 Sensor와 Hardware 블록 사이에서 주고받는 데이터 Format을 나타내는 값이며, 아래에서는 code라고 부릅니다. RGB는 빨강, 초록, 파랑 성분으로 색을 나타내는 방식입니다.

| 구분 | 첫 항목이 RAW (`validateRaw`) | 첫 항목이 처리 영상 (`validateYuv`) |
| --- | --- | --- |
| 첫 항목 확인 | 지원하는 RAW Format으로 조정하고, 대응할 code가 없으면 `Invalid`입니다 | Sensor에 알맞은 YUV 또는 RGB code가 없으면 `Invalid`입니다 |
| 다른 항목의 Format | 모두 첫 항목의 RAW Format이 됩니다 | RAW와 미지원 Format은 `YUYV`가 되고, 지원하는 처리 Format은 유지합니다 |
| 크기 | 첫 항목의 크기를 상한에 맞춘 뒤 모두 같은 크기로 바꿉니다 | 항목마다 따로 상한에 맞춥니다 |

값이 하나라도 바뀌면 `Adjusted`입니다. Stream은 항목 순서대로 연결합니다.

### 다중 Stream 폭 제한과 Sensor 크기 선택

항목이 두 개 이상이면 입력 폭의 상한이 2048이 됩니다. 크기 제한은 폭과 높이에 각각 적용됩니다. 그래서 큰 크기를 요청하면 폭만 줄고 높이는 그대로일 수 있으므로, 화면 비율까지 확인해야 합니다.

Sensor 크기는 첫 항목의 Format에 맞는 code에서 고릅니다. 가장 큰 요청의 폭과 높이 이상이면서 폭 상한 이내인 크기를 목록에서 처음 만나는 대로 선택합니다.

### 첫 항목별 Format 조정과 Sensor 크기 판정

항목 순서에 따라 RAW 경로와 처리 영상 경로가 갈립니다.

```mermaid
flowchart TB
  v1["validate · 개수·폭 제한"]
  v2["validateRaw · 모두 첫 RAW에 맞춤"]
  v3["validateYuv · 항목별 처리 Format 조정"]
  v4["validate · Sensor 크기 탐색"]
  v5["validate · Valid 또는 Adjusted"]
  v6["validate · Invalid 반환"]
  v1 -->|"첫 항목 RAW"| v2
  v1 -->|"첫 항목 처리 영상"| v3
  v2 -->|"RAW code 있음"| v4
  v2 -->|"RAW code 없음"| v6
  v3 -->|"YUV·RGB code 있음"| v4
  v3 -->|"YUV·RGB code 없음"| v6
  v4 -->|"크기 있음"| v5
  v4 -->|"크기 없음"| v6
```

### 2048 폭 제한과 RAW 후보 대체

두 Stream을 요청했는데 Sensor의 출력 폭이 모두 2048보다 크면 알맞은 크기가 없어 `Invalid`입니다.

역할로 후보를 만들 때 처리 영상 설정을 만들지 못하는 경우가 있습니다. 예를 들어 Sensor가 YUV 계열 code를 제공하지 않는 경우입니다. 이때는 `StillCapture`, `Viewfinder`, `VideoRecording` 역할에도 RAW 설정이 들어갑니다. 따라서 받은 후보의 Format을 확인해야 합니다.

2048 제한을 항목이 둘 이상일 때 적용하는 것은 Channel이 2개인 i.MX8MP를 기준으로 한 것입니다. Channel은 ISI 안에서 영상 입력을 처리하는 Hardware 단위입니다. 이 점은 코드에 할 일 주석으로 남아 있습니다. 따라서 Channel이 더 많은 칩에 같은 결론을 일반화하면 안 됩니다.

## Raspberry Pi의 RAW·처리 영상 혼합 판정

Raspberry Pi의 카메라 Platform은 이 장에서 VC4와 PiSP로 구분합니다. VC4는 일부 모델의 영상 처리 Hardware 계열이고, PiSP는 Raspberry Pi 5의 영상 처리 Hardware입니다.

직접 넣은 RAW 1개와 처리 영상 1개는 두 Platform의 개수 검사를 모두 통과합니다. 이 검사는 항목을 지우지 않으므로, RAW를 지우는 `rkisp1`과 다릅니다.

### Sensor Format 선택과 Platform 검사 순서

판정에는 두 Platform에 공통인 `validate()`를 사용합니다. 이 Function 안에서 Platform별 검사를 하는 `platformValidate()`를 호출합니다.

1. 설정이 비었거나 Sensor 설정이 잘못되었으면 `Invalid`입니다.
2. 항목을 RAW 목록과 출력 목록으로 나누고, 각 목록을 큰 크기부터 정렬합니다.
3. Sensor Format을 고릅니다. Sensor 설정을 명시하지 않았고 RAW가 있으면 RAW의 Bit Depth와 크기가 기준이 됩니다. 명시한 Sensor 설정의 Bit Depth나 크기가 선택 결과와 다르면 `Invalid`입니다.
4. Platform에 맞는 개수 검사와 RAW 조정을 수행합니다.
5. RAW와 처리 영상의 Format을 장치에 시험하고, 바뀐 값을 설정에 반영합니다.

3번 때문에 RAW 항목을 추가하면 Sensor Format의 선택 기준이 바뀔 수 있습니다.

### 혼합 설정의 검사별 수용과 거절

RAW와 처리 영상의 혼합은 개수 검사를 통과해도 뒤 검사에서 거절될 수 있습니다.

```mermaid
flowchart TB
  v1["validate · 기본 검사"]
  v2["validate · 항목 분류·Sensor Format 선택"]
  v3["platformValidate · 개수 검사·RAW 조정"]
  v4["validate · 장치 Format 시험"]
  v5["validate · Valid 또는 Adjusted"]
  v6["validate · Invalid"]
  v1 -->|"통과"| v2
  v1 -->|"빈 설정 또는 잘못된 설정"| v6
  v2 -->|"Sensor 설정 일치"| v3
  v2 -->|"Sensor 설정 불일치"| v6
  v3 -->|"RAW 1개, 출력 2개 이하"| v4
  v3 -->|"개수 초과"| v6
  v4 -->|"성공"| v5
  v4 -->|"Format 시험 실패"| v6
```

### 후보 미검증과 역할별 Buffer 초기값

RAW의 크기와 Format은 Sensor Format과 Platform 제약에 맞추어 바뀔 수 있으며, 그러면 `Adjusted`입니다. 이후 장치의 Format 시험이 실패하면 `Invalid`입니다.

후보를 만드는 과정도 `rkisp1`, `imx8-isi`와 다릅니다. Raspberry Pi의 `generateConfiguration()`은 후보를 반환하기 전에 `validate()`를 호출하지 않습니다. 따라서 `[Viewfinder, Raw]` 후보 두 개가 돌아와도 Platform 검사를 통과한 것은 아닙니다. Application이 검증 Function을 호출해야 합니다.

역할별 Buffer 수의 초기값도 다릅니다. `Raw`는 2, `StillCapture`는 1, `VideoRecording`과 `Viewfinder`는 4입니다.

VC4의 코드 주석은 RAW 하나 "또는" 처리 영상 두 개라고 적고 있습니다. 그러나 개수 검사 조건 자체는 RAW 1개와 처리 영상의 혼합을 거절하지 않습니다.

## Request Queue의 전달 한도와 Stream Buffer 수

`Request`는 Capture에 사용할 Buffer와 Control 값을 담아 카메라 Queue에 넣는 작업 단위입니다. 구성이 끝난 뒤에 다루는 Request 수는 Stream 수와 별개의 값입니다.

### 준비 상태와 Queue 순서에 따른 장치 전달

Application은 원하는 만큼 Request를 Queue에 넣을 수 있습니다. Handler는 Request를 대기 Queue에 두고, 준비가 끝난 것부터 넣은 순서대로 장치에 보냅니다. 맨 앞의 Request가 준비되지 않았으면 뒤의 Request도 앞지르지 않습니다.

Handler는 장치에 동시에 보내는 Request의 한도를 `maxQueuedRequestsDevice_`에 가지고 있습니다. 장치에 들어간 Request의 수가 이 값에 이르면 나머지는 기다립니다.

```
Request를 대기 Queue 뒤에 넣습니다
장치의 Request 수가 한도이면 기다립니다
맨 앞 Request의 준비가 끝나지 않았으면 기다립니다
맨 앞 Request를 꺼내 장치에 보냅니다
전달에 실패하면 그 Request를 취소합니다
```

### 대기 Queue와 장치 처리 사이의 전달 조건

Queue에 넣은 Request 수와 장치에서 처리 중인 Request 수는 다를 수 있습니다.

```mermaid
flowchart TB
  v1["Application · Request Queueing"]
  v2["Handler · 대기 Queue 보관"]
  v3["Handler · 전달 조건 확인"]
  v4["장치 · Request 처리"]
  v1 -->|"접수"| v2
  v2 -->|"맨 앞 Request"| v3
  v3 -->|"미준비 또는 한도 도달"| v2
  v3 -->|"준비됨, 여유 있음"| v4
```

### Handler별 Request 한도와 bufferCount

Stream 하나에 사용할 Buffer의 수는 `bufferCount`라는 설정 값으로 나타냅니다.

`rkisp1`은 장치에 보내는 Request 한도를 4로 지정합니다. 이 Handler의 최소 Buffer 수도 4이지만 두 Constant는 역할이 다릅니다. `rkisp1`은 후보의 `bufferCount`를 4로 만들고, 이보다 작은 값은 검증할 때 4로 올립니다.

`imx8-isi`는 Constructor에서 Request 한도를 따로 지정하지 않습니다. 후보의 `bufferCount`는 4로 만들지만, 처리 영상 검증에는 최소값 검사가 없습니다. Buffer를 내보내고 가져올 때는 각 Stream의 `bufferCount`를 그대로 사용합니다.

### Request 취소와 Stream 시작의 부분 실패

준비나 장치 전달에 실패한 Request는 취소됩니다.

`imx8-isi`의 `start()`는 Active Stream을 차례로 시작합니다. 중간에 실패하면 이 Function 안에서는 앞서 시작한 Stream을 되돌리지 않고 오류를 반환합니다. 따라서 오류를 일부러 일으키는 오류 주입 시험으로 실패 뒤의 상태를 확인해야 합니다.

## cam의 Request 생성과 재사용

`cam`은 정해진 수의 Request를 만들고, 완료된 Request를 다시 사용합니다. Request 수는 `nbuffers`이며, Stream별로 할당된 Buffer 수 가운데 최솟값입니다.

Request 하나에는 각 Stream에서 같은 순번의 Buffer를 담습니다. Buffer가 더 많은 Stream의 남는 Buffer는 이 Request들에 담기지 않습니다.

### Buffer 할당부터 최초 Queueing까지의 준비

Sink는 `cam`에서 완료된 Request를 넘겨받아 처리하는 Object입니다. 예를 들어 화면 출력이나 파일 옵션을 사용할 때 만들어집니다.

1. Stream마다 Buffer를 할당하고 Request 수를 정합니다.
2. Request를 만들어 Buffer를 담습니다. Sink가 있으면 Buffer를 Sink에 Mapping합니다. Mapping은 Buffer를 프로그램이나 출력 장치가 사용할 수 있게 연결하는 일입니다.
3. Sink를 시작한 뒤 카메라를 시작합니다.
4. Request를 Queue에 넣습니다. 여기서 실패하면 카메라와 Sink를 중지합니다.

### 취소, Capture 한도, Sink 보유의 판정

`cam`에서는 Capture할 횟수의 한도를 정할 수 있습니다. 이 한도에 도달했을 때 보내는 신호가 `captureDone`입니다.

Sink는 넘겨받은 Request를 한동안 보유할 수 있습니다. Request를 놓아줄 때는 `cam`의 `sinkRelease()` Function으로 이어집니다.

완료된 Request는 표에 나온 순서대로 판정합니다.

| 순서 | 판정 | 동작 |
| --- | --- | --- |
| 1 | Request가 취소됨 | 처리하지 않고 다시 넣지도 않습니다 |
| 2 | Capture 한도에 이미 도달함 | 바로 반환합니다 |
| 3 | Sink가 있음 | Request를 넘기고, Sink가 보유하는지 기록합니다 |
| 4 | 완료 횟수를 늘려 한도에 도달함 | `captureDone`을 보내고 반환합니다 |
| 5 | Sink가 Request를 보유함 | 반환하고, `sinkRelease()`에서 다시 넣기를 시도합니다 |
| 6 | 그 밖의 경우 | `reuse(Request::ReuseBuffers)`를 호출한 뒤 다시 넣어 봅니다. |

표의 마지막 줄에 있는 호출은 Buffer를 유지한 채 Request를 다시 쓰도록 합니다.

Sink가 보유한 Request도 완료 횟수에 포함됩니다. 따라서 Sink가 마지막 Request를 보유해도 종료 Signal은 전송됩니다.

### 완료 Request의 종료 Signal과 Requeueing 분기

한도 판정이 보유 여부 판정보다 먼저이며, 다시 넣을 때도 Queueing 한도를 확인합니다.

```mermaid
flowchart TB
  v1["cam · Request Queueing"]
  v2["cam · Sink 전달·완료 횟수 증가"]
  v3["cam · captureDone 전송"]
  v4["Sink · Request 보유"]
  v5["cam · 재사용·Queueing 시도"]
  v1 -->|"완료 알림"| v2
  v2 -->|"한도 도달"| v3
  v2 -->|"미도달, 보유"| v4
  v2 -->|"미도달, 미보유"| v5
  v4 -->|"sinkRelease"| v5
  v5 -->|"Queueing 횟수가 한도 미만"| v1
```

### Queueing 횟수 한도와 미확인 반환값

`cam`이 Request를 Queue에 넣은 횟수는 `queueCount_`입니다. 완료 횟수를 세는 `captureCount_`와는 서로 다른 값입니다.

Queue에 넣은 횟수가 한도에 이르면 `cam`의 `queueRequest()`는 아무것도 넣지 않고 0을 반환합니다. `sinkRelease()`에서 호출해도 같습니다. 그래서 한도가 Request 수보다 작으면 일부 Request는 Queue에 들어가지 않지만 오류가 되지 않습니다. 한도가 0이면 사용자가 중단할 때까지 Capture합니다.

Queue에 다시 넣을 때 반환값을 검사하지 않습니다. Queue에 넣은 횟수도 장치에 성공적으로 전달했는지 확인하기 전에 늘립니다. Request 수가 줄어드는 현상을 조사할 때는 이 두 지점을 확인해야 합니다.

## imx8-isi의 Buffer 전달 부분 실패

`imx8-isi`는 Request 하나에 담긴 Buffer를 Stream별 Pipe에 차례로 넣습니다. 첫 실패에서 바로 반환합니다.

### Buffer별 완료와 Request 완료 조건

정상 완료는 Buffer 단위로 도착합니다. `bufferReady()` Function은 완료된 Buffer를 받아 그 Buffer가 속한 Request를 찾습니다. 마지막 Buffer까지 완료되었을 때 Request 완료를 알립니다. 따라서 한 Stream의 Buffer가 도착한 것만으로는 Request가 끝나지 않습니다.

### Crossbar 시작 위치와 Pipe 번호

카메라마다 Crossbar에서 쓰는 시작 위치는 `xbarSourceOffset_`에 담깁니다. 이 값은 먼저 등록한 카메라 수에 카메라당 Stream 수를 곱한 것입니다.

Stream이 사용할 Pipe의 번호는 `pipeIndex()` Function이 구합니다. Stream의 순번에 시작 위치를 더한 값입니다.

Crossbar의 연결 경로는 사용 횟수가 0일 때 장치를 획득하면서 모든 카메라의 경로를 함께 적용합니다. 이 적용이 실패하면 획득이 실패합니다. 따라서 카메라 두 대를 쓰는 제품은 한 대씩 시험한 결과에 더해 동시 Capture도 확인해야 합니다.

### 이미 전달된 Buffer의 반환 시점 검증

Buffer를 차례로 넣는 Function 안에는 앞서 넣은 Buffer를 되돌리는 코드가 없습니다.

공통 Handler의 설명에 따르면 장치 전달에 실패한 Request는 취소됩니다. 이때 이미 장치에 들어간 Buffer의 반환 시점을 알아보려면, 두 Stream 가운데 둘째의 전달을 실패시키는 오류 주입 시험이 필요합니다.

### Buffer의 순차 전달과 첫 실패의 반환

오류를 반환하는 시점에도 앞서 수락된 Buffer는 장치에 남아 있을 수 있습니다.

```mermaid
flowchart TB
  v1["Handler · 다음 Buffer 전달"]
  v2["Pipe · Buffer 수락"]
  v3["Handler · 오류 반환"]
  v4["Handler · Request 완료 대기"]
  v1 -->|"성공"| v2
  v1 -->|"실패"| v3
  v2 -->|"남은 Buffer 있음"| v1
  v2 -->|"남은 Buffer 없음"| v4
```

## 기존 시험의 검증 범위와 보드 추가 시험

libcamera에 작성된 시험은 시험마다 확인하는 범위가 다릅니다. 시험 결과를 판단할 때는 그 범위를 함께 확인해야 합니다.

### vimc 대상 설정 시험의 한계

| 시험 | 작성된 검사 내용 | 다루지 않는 것 |
| --- | --- | --- |
| `configuration_default` | `VideoRecording` 하나와 빈 역할 목록입니다 | 여러 Stream과 RAW 혼합입니다 |
| `configuration_set` | 획득 전 거부, 크기 2배 설정, `0x0` 거부입니다 | Platform별 상한입니다 |
| `camera_reconfigure` | 단일 Stream 재구성 10회와 File Descriptor 수입니다 | 경로 배정과 Pipe 분배입니다 |

File Descriptor는 프로그램이 연 파일이나 장치를 가리키는 번호입니다.

이 세 시험의 대상은 `vimc`입니다. 이것은 실제 카메라 없이 시험하는 데 쓰는 가상 미디어 Driver입니다. Driver는 운영체제 안에서 장치를 움직이는 프로그램입니다. 따라서 세 시험이 통과하더라도 `rkisp1`이나 `imx8-isi`의 동작을 보증하지 않습니다.

`camera_reconfigure`는 자신이 호출하는 `startAndStop()` Function의 반환값을 확인하지 않습니다. 따라서 이 Function이 실패를 반환해도 시험에서는 그 반환값으로 실패를 확인하지 못합니다.

`camera-sensor` 시험도 `vimc` Sensor를 확인합니다. 확인하는 것은 code, 크기, Resolution, `getFormat()`의 선택이며, Pipeline의 Stream 판정은 다루지 않습니다.

### lc-compliance의 역할 조합과 Capture 범위

`lc-compliance`는 카메라가 libcamera에서 기대하는 대로 동작하는지 시험하는 명령행 프로그램입니다. Capture 시험의 내용은 다음과 같습니다.

1. 단일 역할 네 가지와 두 역할 조합 네 가지를 시험합니다.
2. Request 수 1, 2, 3, 5, 8, 89로 Capture, 반복 시작과 중지, Request가 남은 상태의 중지를 시험합니다.
3. 후보의 항목 수가 역할 수와 같아야 합니다.
4. Buffer 수는 Stream 가운데 가장 큰 값으로 맞춥니다. 따라서 Buffer 정책이 `cam`과 다릅니다.

`[Viewfinder, Raw]`와 세 역할 조합은 시험 목록에 없습니다.

후보를 받지 못한 역할 조합은 Capture 동작이 검증되지 않습니다. 따라서 그러한 결과를 해당 조합의 지원을 확인한 것으로 보면 안 됩니다.

### Viewfinder·RAW 조합과 동시 카메라 검증

대상 보드 한 대에서 다음 순서로 시험합니다.

1. `[Viewfinder, Raw]`를 요청하고 후보 유무, 항목 수, Format, 크기를 기록합니다.
2. 같은 조합을 직접 구성해 `validate()`와 `configure()`의 결과를 비교합니다.

카메라가 두 대인 제품은 두 카메라를 동시에 사용했을 때의 완료도 확인해야 합니다.

### 후보 요청에서 직접 구성 비교로 이어지는 절차

Application이 Viewfinder와 RAW를 직접 요청해 후보를 받는 성공 시나리오의 시험 계획입니다. 목적은 요청과 결과를 비교하는 것입니다. 후보가 없을 때는 설정을 직접 구성하는 별도의 시험을 진행합니다.

```mermaid
flowchart TB
  v1["시험 Application · 두 역할의 후보 요청"]
  v2["시험 Application · 후보 결과 기록"]
  v3["시험 Application · 같은 조합 직접 구성"]
  v4["시험 Application · validate 결과 비교"]
  v5["시험 Application · configure 결과 비교"]
  v1 -->|"후보를 받은 경우"| v2
  v2 -->|"후보 기록을 마친 뒤"| v3
  v3 -->|"직접 구성을 마친 뒤"| v4
  v4 -->|"결과가 Valid인 경우"| v5
```

## RkISP1 정리 규칙 변경의 영향과 회귀 시험

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 책임을 나눈 효과 | 후보 생성, `validate()`의 조정, `configure()`의 재검증을 나누어 보면 요청이 어느 단계에서 바뀌거나 거절되었는지 좁힐 수 있습니다. |
| 처음 열 코드 | `rkisp1`의 `validate()`를 먼저 열고, 경로 수를 넘는 항목의 절단, RAW 정리, 경로 배정의 순서를 따라가 주십시오. |
| 변경 예시 | 남길 항목의 우선순위를 바꾸어야 한다면 절단과 RAW 정리의 순서를 점검하고, `rkisp1_selfpath` 유무에 따른 경로 수도 함께 확인해 주십시오. |
| 영향 범위 | 정리 순서를 바꾸면 직접 만들거나 수정한 설정에서 남는 항목과 Main Path·Self Path 배정이 달라질 수 있습니다. 경로 수를 넘는 역할 요청과 RAW 혼합 역할 요청은 `nullptr`로 거절되므로, `cam`의 후보 수락 결과를 이 변경의 확인 수단으로 삼지 마십시오. |
| 회귀 시험 | 현재 동작을 유지한다면 경로가 둘인 장치에서 `[YUV, Raw, YUV]`는 `YUV` 하나, `[Raw, YUV]`는 RAW 하나가 남는지 시험해 주십시오. |

[해당 절부터 읽기](#d1-dev-rkisp1-paths)
