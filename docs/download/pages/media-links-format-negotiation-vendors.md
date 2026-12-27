# 경로 설정 실패 시 상태 확인과 재시도 판단

검토용 문서

카메라 경로를 다시 설정했는데도 영상이 나오지 않는다면, 앞선 실패가 장치를 어느 상태에 남겼는지부터 확인해야 합니다. 이 장에서는 후보 경로와 실제 연결을 구분하고, 경로 채택과 재시험에 필요한 조건을 살펴봅니다.

<details open>
<summary>이 문서의 용어: Color Space, Format, Pad, Kernel 외 11개</summary>

- **Color Space**: 색의 원색, 전달 Function, YCbCr 인코딩, 값의 범위를 정하는 정보입니다.
- **Format**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 흘려보낼 수 있습니다.
- **Pad**: 장치에서 데이터가 들어오거나 나가는 연결 지점입니다. 들어오는 쪽이 Sink Pad이고 나가는 쪽이 Source Pad입니다.
- **Kernel**: 운영체제의 중심 부분입니다. 프로그램의 요청을 받아 Driver를 통해 Hardware를 움직입니다.
- **Sensor**: 빛을 받아 Pixel 값으로 바꾸어 영상 데이터를 내보내는 부품입니다.
- **Media Link**: 한 장치의 Source Pad와 다른 장치의 Sink Pad를 잇는 연결이며, 활성화 상태를 Flag로 나타냅니다.
- **Active Route**: 한 subdev 내부에서 Sink 쪽 Stream과 Source 쪽 Stream이 현재 이어지도록 설정된 Route입니다.
- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **Pipeline Handler**: 장치 종류마다 다른 처리를 맡는 담당자입니다. 예를 들어 \`uvcvideo\` Handler는 USB 비디오 Class 카메라를 맡습니다.
- **Formatter**: Sensor에서 영상 입력 장치로 가는 경로 중간에서 Pixel 데이터의 Format을 맞추는 장치입니다. 제품 구성에 따라 없을 수 있습니다.
- **ISI**: i.MX8 계열에서 영상 입력을 받아 크기와 Format을 처리하는 Image Sensing Interface입니다.
- **V4L2**: Linux에서 프로그램이 카메라 같은 영상 장치를 제어하고 영상 데이터를 주고받을 때 사용하는 Kernel Interface입니다.
- **RGB**: 빨강, 초록, 파랑의 세 가지 색 성분을 조합하여 Pixel의 색을 나타내는 방식입니다.
- **Crossbar**: 여러 Sensor 입력을 ISI Pipe에 연결하는 전환 장치입니다.
- **Competing Link**: 사용할 경로의 장치에 이어져 있지만 그 경로에는 쓰지 않는 다른 Media Link입니다. 어떤 장치는 여러 Media Link를 함께 켤 수 없어서 이런 Media Link를 먼저 꺼야 합니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

같은 코드와 크기로 설정한 두 시험에서도 한쪽은 요구한 Color Space와 다를 수 있습니다. 공통 Format 전파는 Color Space 차이만으로 오류를 반환하지 않으므로, 설정 성공 여부와 별도로 각 Pad의 Color Space를 읽어 비교해야 합니다.

**경로 설정이 실패하면 재시도 전에 무엇을 확인하나요?**

[카메라 발견부터 촬영 시작까지 · 설정 적용](https://ttolsun.github.io/libcamera-sdd/index.html#fig-discovery) · [Kernel 조회, Cache 대조, 복구 검토의 순서](#d1-fig-vendor-retry-and-test-trust)

[코드와 크기 불일치 및 Color Space 차이의 처리 분기](https://ttolsun.github.io/libcamera-sdd/media-links-format-negotiation-developers.html#dev-format-propagation-and-color-space)

## 카메라 경로의 구성 요소와 정상 조건

Sensor가 내보낸 영상 데이터는 여러 장치를 차례로 지나 영상 입력 장치에 도착합니다. 장치에서 데이터가 들어오거나 나가는 연결 지점을 Pad라고 합니다. 들어오는 쪽은 Sink Pad이고, 나가는 쪽은 Source Pad입니다.

한 장치의 Source Pad와 다른 장치의 Sink Pad를 잇는 연결이 Media Link입니다. Media Link는 켜거나 끈 상태를 가집니다.

Route는 한 장치 안에서 Sink Pad와 Source Pad를 이어 주는 설정입니다. 지금 이어지도록 설정된 Route를 Active Route라고 합니다.

Format은 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 보낼 수 있습니다.

libcamera는 Linux 등에서 카메라를 다루는 Open Source Library입니다. libcamera에서 장치 종류별 처리를 맡는 부분을 Pipeline Handler라고 하며, 줄여서 Handler라고 부릅니다.

정상이라고 판단하려면 필요한 Media Link가 켜져 있어야 합니다. 각 Pad에서 다시 읽은 Format도 요구와 맞아야 합니다. 이 값들은 정해지는 시점이 서로 다르므로 알맞은 시점에 읽어야 합니다.

경로 설정이 한 번 실패한 뒤 다시 시도해도 필요한 Media Link가 꺼져 있을 수 있습니다. 그러므로 재시도 횟수를 늘리기 전에 장치의 실제 상태를 확인해야 합니다.

## 후보 경로와 실제 장치 상태의 대조

여기에서 판단할 것은 경로를 찾았다는 결과가 실제 장치 상태와도 맞는지입니다.

### 후보 경로와 Media Link 활성화의 구분

다음은 설명을 위한 구성 예시이며 실제 보드가 아닙니다. 이 예시에서는 Sensor가 Formatter에 연결되어 있습니다. Formatter는 경로 중간에서 Pixel 데이터의 Format을 맞추는 장치입니다.

`crossbar`는 여러 Sensor 입력을 영상 처리 통로에 연결하는 전환 장치입니다. 예시의 Formatter에는 Source Pad가 두 개 있습니다. 두 Pad는 각각 Media Link A와 Media Link B로 `crossbar`에 이어져 있습니다.

MediaPipeline이 찾은 후보 경로는 실제로 켜진 경로와 다릅니다. 탐색이 도달한 Sink Pad에서 A 쪽 Route만 활성이면 A만 후보가 되지만, Active Route를 얻지 못하면 모든 Source Pad가 후보가 됩니다. A Media Link를 켜더라도 장치가 요청한 Format을 그대로 받아들이는지는 따로 확인해야 합니다.

### Formatter Active Route에 따른 Media Link 후보 선택

구성 예시입니다. 후보 선택은 Media Link가 켜졌는지와 관계가 없습니다.

```mermaid
flowchart TB
  v1["MediaPipeline · Formatter의 Active Route 조회"]
  v2["MediaPipeline · Media Link A만 후보로 선택"]
  v3["MediaPipeline · Media Link A와 B를 모두 후보로 확장"]
  v1 -->|"A만 활성"| v2
  v1 -->|"이 Sink의 Active Route를 얻지 못함"| v3
```

### ISI Route, Media Link, Format의 확정 시점

ISI는 i.MX8 계열에서 영상 입력을 받아 크기와 Format을 처리하는 장치입니다. ISI를 맡는 Handler에서는 장치 상태가 세 시점에 나누어 정해집니다.

1. 장치를 찾는 `match` 단계에서는 경로를 기록하고, `crossbar`에 적용할 Route 목록인 Route 표를 만듭니다. 경로를 기록하는 `MediaPipeline`의 처리는 Media Link와 Route를 바꾸지 않습니다. 이 단계에서는 Route 표를 `crossbar` 장치에 쓰지 않습니다.
2. 카메라 사용권을 얻는 것을 획득이라고 합니다. 처음 획득할 때 Route 표를 장치에 적용합니다.
3. 카메라를 설정하는 `configure` 단계에서는 Media Link를 먼저 켭니다. 그다음 Sensor Format을 설정하고 뒤의 장치들에 차례로 전달합니다.

Route 표 적용이 실패하면 카메라 획득도 실패합니다. 이미 획득한 카메라가 있으면 Route 표를 다시 적용하지 않습니다.

따라서 `crossbar`의 Route는 획득이 성공한 뒤에 읽어 판정합니다. Media Link와 Format은 `configure`가 성공한 뒤에 읽어 판정합니다. `configure` 전에 Media Link가 꺼져 있다는 사실만으로는 결함이라고 판정할 수 없습니다.

### Route와 Format의 적용 시점

```mermaid
flowchart TB
  v1["탐색 · 경로 기록과 표 작성 · 이때 Media Link와 Route를 바꾸거나 Route 표를 장치에 쓰지 않습니다."]
  v2["처음 · 첫 획득의 표 적용 · Route 표 적용에 실패하면 카메라 획득도 실패합니다."]
  v1 --> v2
  v3["이후 · 이미 획득한 경우 · 이미 획득한 카메라가 있으면 Route 표를 다시 적용하지 않습니다."]
  v1 --> v3
  v4["구성 · Media Link와 Format 설정 · Media Link를 먼저 켜고 Sensor Format을 뒤의 장치들에 전달합니다."]
  v2 --> v4
  v3 --> v4
  v5["확인 · 성공 뒤 상태 판정 · Route는 획득 성공 뒤에, Media Link와 Format은 구성 성공 뒤에 확인합니다."]
  v4 --> v5
```

### Route, Media Link, 실제 Format의 판정 항목

Kernel은 운영체제의 중심 부분이며 Driver를 통해 Hardware를 움직입니다. `media-ctl -p`처럼 Kernel에 다시 조회하는 방법을 쓰면 실제 Media Link 상태를 알 수 있습니다.

Media Link의 상태를 나타내는 표시를 Flag라고 합니다. `MEDIA_LNK_FL_ENABLED` Flag는 Media Link가 켜진 상태를 나타냅니다. `MEDIA_LNK_FL_IMMUTABLE` Flag는 프로그램에서 켜짐 상태를 바꿀 수 없음을 나타냅니다.

Format에는 데이터 표현 방식을 나타내는 값인 코드가 들어 있습니다. Color Space는 색의 기준과 값의 범위 등을 정하는 정보입니다.

아래 표의 첫 열은 확인할 값이고, 둘째 열은 그 값에서 볼 내용입니다.

| 확인할 값 | 볼 내용 |
| --- | --- |
| Route 상태 | 장치 안에서 활성으로 이어진 Sink Pad와 Source Pad |
| Media Link 상태 | 장치 사이 Media Link의 두 Flag |
| 실제 Format | 각 Pad에서 다시 읽은 코드, 크기, Color Space |

기대하는 결과는 필요한 경로가 이어져 있고 Format이 요구와 맞는 것입니다. 결과가 다르면 경로 탐색에 성공했더라도 정상으로 판정하지 않습니다.

### Format 전달에서 빠지는 Color Space 비교

Format을 차례로 전달하는 공통 처리는 코드와 크기만 비교합니다. 따라서 Color Space가 달라도 통과합니다.

요구하는 Color Space가 있다면 Pad마다 Format을 읽어 비교해야 합니다. 이때 읽는 대상은 장치에 적용 중인 Format이며, 코드에서는 `ActiveFormat`으로 가리킵니다.

### Route 후보 확장과 Color Space 변환의 특수 조건

다음 경우에는 탐색이 모든 Source Pad를 후보로 삼습니다. 다른 Sink Pad에 Active Route가 있어도 결과는 같습니다.

- 장치가 라우팅을 지원하지 않는 경우
- 도달한 Sink Pad의 Active Route가 없는 경우
- 장치 열기나 조회가 실패한 경우
- Route의 Source Pad 번호가 잘못된 경우

그러므로 경로 탐색에 성공했다는 사실만으로 Route가 올바르다고 판단해서는 안 됩니다.

V4L2는 Linux에서 프로그램이 영상 장치를 제어할 때 사용하는 Kernel Interface입니다. Driver가 Color Space로 `V4L2_COLORSPACE_DEFAULT`를 돌려주면 libcamera의 Color Space 값은 비어 있는 상태(`std::nullopt`)가 됩니다.

RGB는 빨강, 초록, 파랑으로 색을 나타내는 방식입니다. libcamera가 알 수 없는 코드에 기본값이 아닌 Color Space가 붙어 있으면, libcamera는 경고를 남기고 RGB 인코딩으로 가정하여 변환합니다.

## <a id="d1-vendor-retry-and-test-trust"></a>설정 실패 후 재시도 조건과 시험 범위

여기에서 판단할 것은 같은 설정을 그대로 다시 시도해도 되는지입니다.

### 부분 적용된 설정과 Media Link 상태 Cache

예시에서 Sensor 쪽 Media Link를 켠 뒤 Crossbar 쪽 Media Link 활성화에 실패하면 앞서 켠 Media Link가 남습니다. Format 전파 중 실패한 경우에도 이미 적용한 설정은 되돌리지 않으므로 실패가 원상 복구를 뜻하지 않습니다.

libcamera는 Media Link 상태를 따로 저장해 두며, 이 저장된 값을 여기에서는 Cache라고 부릅니다. `flags()`는 장치를 다시 조회하지 않고 Cache의 Media Link 상태를 반환합니다.

Cache는 libcamera가 Media Link를 켜거나 끄는 데 성공할 때 갱신됩니다. 그러므로 `flags()`만 확인해서는 다른 주체가 바꾼 장치 상태를 발견할 수 없습니다.

### 실패 단계 식별과 장치 상태 재조회

다음 순서로 확인하십시오.

1. 실패한 단계를 로그와 반환값으로 구분합니다. 예를 들어 ISI를 맡는 Handler는 Media Link를 켜지 못하면 `Failed to set up pipe links`라는 로그를 남깁니다.
2. `media-ctl -p`처럼 Kernel에 다시 조회하는 방법으로 실제 Media Link 상태를 확인합니다. Route와 활성 Format도 장치에서 다시 조회합니다.
3. 조회한 Media Link 상태를 `flags()` 값과 비교합니다.
4. 사용하는 Handler가 재시도 때 Media Link를 어떻게 다루는지 확인합니다.

### <a id="d1-fig-vendor-retry-and-test-trust"></a>Kernel 조회, Cache 대조, 복구 검토의 순서

권장하는 점검 순서이며 코드가 자동으로 수행하는 복구 절차가 아닙니다.

실패 단계와 반환값을 확인하고 Media Link와 Route 및 Format을 Kernel에서 다시 조회합니다. Media Link 상태를 flags() Cache와 비교한 뒤 Handler의 Media Link 재설정 방식을 확인합니다.

```mermaid
flowchart TB
  v1["개발자 · 실패한 단계와 반환값 확인"]
  v2["개발자 · Media Link와 Route와 Format을 Kernel에서 다시 조회"]
  v3["개발자 · 조회한 Media Link 상태와 flags#40;#41; Cache 비교"]
  v4["개발자 · Handler의 Media Link 재설정 방식 확인"]
  v1 -->|"장치 재조회"| v2
  v2 -->|"Cache 대조"| v3
  v3 -->|"복구 방법 검토"| v4
```

### Cache와 장치의 Media Link 상태 불일치 복구

`initLinks`는 Cache에 켜짐으로 기록된 Media Link를 건너뜁니다. 그러므로 Cache는 켜짐인데 장치는 꺼짐이면, `initLinks`만 재시도해서는 그 Media Link가 다시 켜지지 않을 수 있습니다.

이때는 `rkisp1` Handler의 방식을 검토합니다. 이 Handler는 Rockchip의 영상 처리 장치를 맡습니다.

이 방식은 `disableLinks`로 변경 가능한 Media Link를 모두 꺼서 장치 상태와 Cache를 맞춘 뒤, 필요한 Media Link를 다시 켭니다.

다만 `disableLinks`는 Media Device 전체에 적용됩니다. Media Device는 Kernel이 관련 장치와 연결을 묶어 관리하는 Media Device입니다. 따라서 같은 Media Device를 다른 카메라가 사용 중인지 먼저 확인해야 합니다.

### 시험별 검증 범위와 미수행 항목

시험마다 확인하는 범위가 다르므로, 시험 결과는 그 범위 안에서만 믿어야 합니다. 예를 들어 `color-space` 시험은 Color Space 값과 문자열 사이의 변환만 검사합니다. 이 시험은 Pad 사이에서 Format을 맞추는 과정을 검사하지 않습니다.

필요한 조건이 갖추어지지 않으면 시험이 검사를 수행하지 못할 수 있습니다. 이런 결과는 통과로 보지 않아야 합니다. 예를 들어 Media Link Flag 변경을 검사하는 `media_device_link_test`가 검사를 수행하지 못하면 그 동작은 검증되지 않은 것입니다. 크기 보정을 검사하는 `test_formats`도 마찬가지입니다.

자사 보드에서는 다음 세 가지를 각각 시험 항목으로 두어야 합니다.

- 활성화 실패
- 비활성 Route
- Color Space만 다른 Format

### Handler별 잔여 상태와 Object 상태의 한계

Handler마다 실패 뒤에 남는 상태가 다릅니다. 예를 들어 `simple` Handler는 Competing Link를 끄면서 경로를 설정합니다. Competing Link는 사용할 경로의 장치에 이어져 있지만 그 경로에는 쓰지 않는 Media Link입니다.

`configure`가 실패하면 카메라 Object의 상태는 갱신되지 않습니다. 이전 상태가 설정 완료를 뜻하는 Configured였더라도 Hardware가 이전 구성으로 돌아갔다는 뜻은 아닙니다.

## 경로 채택 판단을 위한 조건과 성공 기준

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 해결할 문제 | 실제 Media Link 상태와 구간별 Format을 다시 조회하면 설정이 원상 복구되었다고 잘못 가정한 채 경로 채택 여부를 판단하는 일을 줄일 수 있습니다. |
| 적용 조건 | 실패한 단계의 로그와 반환값을 남기고, 같은 Media Device를 사용하는 다른 카메라가 있는지 확인할 수 있어야 합니다. |
| 시작할 곳 | 먼저 `media-ctl -p`처럼 Kernel에 다시 조회하는 방법으로 필요한 경로의 Media Link가 켜져 있는지 확인하시기 바랍니다. |
| 성공 기준 | `configure`가 성공한 뒤 필요한 Media Link가 모두 켜져 있고, 각 Pad에서 다시 읽은 코드, 크기, Color Space가 정해 둔 요구와 일치해야 합니다. |
| 다음 확인 | 재시도가 다시 실패하면 조회한 Media Link 상태와 libcamera의 `flags()` 값을 비교한 기록을 공급자에게 전달하고, 사용하는 Handler의 재시도 처리 방식을 확인해 달라고 요청하시기 바랍니다. |

[해당 절부터 읽기](#d1-vendor-retry-and-test-trust)
