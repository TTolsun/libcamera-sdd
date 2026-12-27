# Media Link와 Format 전파

검토용 문서

카메라 구성이 실패해 다시 시도하려는데 장치의 연결 일부가 이미 켜져 있을 수 있습니다. Function이 오류를 반환해도 그 전에 적용한 Media Link와 Format까지 자동으로 되돌아갔다고 가정하면 안 됩니다.

<details open>
<summary>이 문서의 용어: API, Format, EINVAL, Sensor 외 18개</summary>

- **API**: 프로그램이 다른 Software의 기능을 정해진 방식으로 요청하고 사용할 수 있게 하는 접점입니다.
- **Format**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 흘려보낼 수 있습니다.
- **EINVAL**: Function에 전달한 값이나 요청 내용이 올바르지 않을 때 이를 알리는 오류 이름이며, 반환값에는 음수 부호를 붙여 나타내기도 합니다.
- **Sensor**: 빛을 받아 Pixel 값으로 바꾸어 영상 데이터를 내보내는 부품입니다.
- **ISI**: i.MX8 계열에서 영상 입력을 받아 크기와 Format을 처리하는 Image Sensing Interface입니다.
- **Formatter**: Sensor에서 영상 입력 장치로 가는 경로 중간에서 Pixel 데이터의 Format을 맞추는 장치입니다. 제품 구성에 따라 없을 수 있습니다.
- **Pad**: 장치에서 데이터가 들어오거나 나가는 연결 지점입니다. 들어오는 쪽이 Sink Pad이고 나가는 쪽이 Source Pad입니다.
- **Media Link**: 한 장치의 Source Pad와 다른 장치의 Sink Pad를 잇는 연결이며, 활성화 상태를 Flag로 나타냅니다.
- **Active Route**: 한 subdev 내부에서 Sink 쪽 Stream과 Source 쪽 Stream이 현재 이어지도록 설정된 Route입니다.
- **Pipeline Handler**: 장치 종류마다 다른 처리를 맡는 담당자입니다. 예를 들어 \`uvcvideo\` Handler는 USB 비디오 Class 카메라를 맡습니다.
- **match**: Handler가 자신이 맡을 장치를 찾아 카메라를 구성해 보는 단계입니다.
- **Crossbar**: 여러 Sensor 입력을 ISI Pipe에 연결하는 전환 장치입니다.
- **Kernel**: 운영체제의 중심 부분입니다. 프로그램의 요청을 받아 Driver를 통해 Hardware를 움직입니다.
- **RkISP1**: Rockchip의 일부 칩 등에 들어가는 ISP와 이를 움직이는 Kernel Driver의 이름입니다. libcamera에는 이 ISP를 맡는 같은 이름의 Pipeline Handler가 있습니다.
- **ISP**: 이미지 Sensor가 내보낸 원시 데이터를 색 보정과 잡음 제거 등을 거쳐 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.
- **Color Space**: 색의 원색, 전달 Function, YCbCr 인코딩, 값의 범위를 정하는 정보입니다.
- **Media Bus Code**: Sensor와 Hardware 블록 사이에서 주고받는 데이터 Format을 나타내는 값입니다.
- **CSC**: Color Space 변환을 뜻합니다. 여기에서는 Source Pad에 Color Space 지정을 요청하는 Flag와 관련됩니다.
- **Video Node**: 프로그램이 영상 데이터를 주고받을 때 여는 V4L2 Device Node입니다.
- **RAW**: Sensor가 내보낸 데이터를 완성된 영상 Format으로 처리하기 전의 영상 데이터입니다. Sensor에 따라 Bayer 데이터나 단색 데이터 등이 될 수 있습니다.
- **Dewarper**: 렌즈 Distortion Correction 등을 위해 ISP 출력 뒤에서 영상을 다시 처리하는 장치입니다.
- **vimc**: 실제 카메라 없이 시험하는 데 쓰는 가상 미디어 Driver입니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

Media Link는 장치의 출력 지점과 다음 장치의 입력 지점을 잇는 연결이며, imx8-isi에서는 MediaPipeline::init()이 Sensor부터 처리 장치까지의 경로를 찾아 기록합니다. 이 탐색은 Link를 켜지 않으며, 구성 단계의 initLinks()가 Link를 활성화한 뒤 CameraSensor가 Sensor Format을 설정하고 MediaPipeline::configure()가 뒤쪽 장치로 전달합니다. 둘째 Link의 활성화가 실패하면 첫 Link는 켜진 채 남을 수 있고, Format 전파 중 크기 조정이 발견되면 이미 적용한 Format이 남을 수 있습니다. 경로 기록과 장치 적용이 분리되어 있으므로 어느 호출에서 실패했는지에 따라 다시 조회할 상태를 정하면 됩니다.

[공개 API와 장치별 처리의 책임 · Pipeline Handler](https://ttolsun.github.io/libcamera-sdd/index.html#fig-architecture) · [Format 비교에 따른 계속 진행과 -EINVAL 반환](#d1-fig-dev-format-propagation-and-color-space)

[새 보드와 Handler](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-vendors.html)

## Sensor에서 ISI까지의 연결 요소와 처리 순서

Sensor는 빛을 받아 영상 데이터를 내보내는 부품입니다. 이 장의 구성 예시에서는 Sensor, Formatter, `crossbar`가 차례로 이어집니다.

Formatter는 경로 중간에서 Pixel 데이터의 Format을 맞추는 장치이며, 제품 구성에 따라 없을 수도 있습니다. `crossbar`는 여러 Sensor 입력을 ISI의 처리 경로에 연결하는 전환 장치입니다. ISI는 i.MX8 계열에서 영상 입력을 받아 크기와 Format을 처리하는 부분입니다.

Pad는 장치에서 데이터가 드나드는 연결 지점입니다. 데이터가 들어오는 쪽을 Sink Pad, 나가는 쪽을 Source Pad라고 부릅니다. Media Link는 한 장치의 Source Pad와 다음 장치의 Sink Pad를 잇는 연결이며, 켜짐과 꺼짐 상태가 있습니다.

예시의 Formatter에는 Source Pad가 두 개 있습니다. 장치 안에서 Sink Pad와 Source Pad를 잇는 설정은 Route라고 합니다. 지금 사용하도록 설정된 Route가 Active Route입니다.

Format은 장치끼리 주고받는 영상의 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 흘려보낼 수 있습니다. 카메라가 영상을 내보내는 출력 하나는 Stream이라고 합니다.

이 과정은 Pipeline Handler(이하 Handler)가 실행합니다. Handler는 장치 종류마다 다른 처리를 맡는 담당자이며, 이 장에는 `imx8-isi`, `rkisp1`, `simple`이 나옵니다.

`imx8-isi`에서는 다음 순서로 동작합니다.

1. 자신이 맡을 장치를 찾는 단계에서 Sensor마다 경로를 찾아 기록합니다.
2. 카메라의 사용권을 얻는 획득 단계에서 `crossbar`의 Route를 적용합니다.
3. 카메라를 설정하는 구성 단계에서 Media Link를 켭니다.
4. 이어서 Sensor부터 Format을 설정하여 뒤쪽 장치로 전달합니다. 이를 Format 전파라고 합니다.

### 영상이 지나는 장치

```mermaid
flowchart TB
  v1["Sensor · 영상 데이터 출력 · Sensor가 빛을 받아 영상 데이터를 내보냅니다."]
  v2["중간 · Formatter의 Format 조정 · Formatter가 있는 구성에서는 중간에서 Pixel 데이터의 Format을 맞춥니다."]
  v1 --> v2
  v3["전환 · Crossbar의 경로 연결 · Crossbar가 Sensor 입력을 ISI의 처리 경로에 연결합니다."]
  v2 --> v3
  v4["처리 · ISI의 크기와 Format 처리 · ISI가 영상 입력을 받아 크기와 Format을 처리합니다."]
  v3 --> v4
```

## Sensor 경로 탐색과 Active Route

경로 탐색은 Sensor에서 목표 장치까지 이어지는 연결을 찾는 일입니다. 이렇게 찾은 데이터 경로는 `MediaPipeline` Object에 저장됩니다.

### 경로 기록부터 Format 전파까지의 호출

imx8-isi의 match는 Sensor마다 MediaPipeline::init을 호출해 Crossbar까지의 경로를 기록합니다. 획득 단계의 acquireDevice는 사용 횟수가 0일 때 Route를 적용하며, 이미 사용 중이면 다시 적용하지 않습니다. 이후 PipelineHandlerISI::configure는 initLinks로 Media Link를 켜고 CameraSensor를 통해 Sensor Format을 설정한 다음 뒤쪽 장치로 전파합니다.

```
match: Sensor마다 경로를 찾아 기록
acquireDevice: Crossbar Route 적용
configure: Media Link 켜기
configure: Sensor Format 설정
configure: Format 전파
```

### imx8-isi의 탐색, 획득, 구성 순서

구성 예시에서 첫 획득을 거치는 호출 순서입니다.

```mermaid
flowchart TB
  v1["PipelineHandlerISI · match에서 경로 탐색과 기록"]
  v2["PipelineHandlerISI · acquireDevice에서 Crossbar Route 적용"]
  v3["MediaPipeline · initLinks로 Media Link 활성화"]
  v4["CameraSensor · Sensor Format 설정"]
  v5["MediaPipeline · 첫 Media Link부터 Format 전파"]
  v1 -->|"카메라 획득 요청"| v2
  v2 -->|"획득 성공"| v3
  v3 -->|"성공"| v4
  v4 -->|"성공"| v5
```

### Active Route를 반영한 너비 우선 탐색

탐색은 가까운 장치부터 차례로 살피는 너비 우선 방식입니다. 따라서 장치 수가 가장 적은 경로를 찾습니다.

시작점인 Sensor에는 들어온 Sink Pad가 없으므로 모든 Source Pad를 살핍니다. 그다음 장치부터는 `routedSourcePads`가 Active Route를 확인합니다. 탐색이 도달한 Sink Pad의 Route를 확인합니다.

탐색은 Media Link의 켜짐을 나타내는 표시인 `ENABLED` Flag를 보지 않으며 Media Link 상태를 바꾸지도 않습니다. 그러므로 꺼진 Media Link도 후보에 남습니다. 후보에 들었다는 것이 켜진 Media Link라는 뜻은 아닙니다. 이 설명은 `imx8-isi`가 쓰는 `MediaPipeline::init`에 해당합니다.

Route의 양 끝은 Pad 번호와 Stream 번호를 함께 써서 지정합니다. 여기서 Stream 번호는 장치 내부의 Route에 붙는 번호입니다. 카메라의 영상 출력을 뜻하는 Stream과는 구분해서 읽어야 합니다.

Formatter의 두 Source Pad 쪽 Media Link를 A와 B라고 하겠습니다. A 쪽 Route만 활성이면 A Media Link만 후보가 됩니다. 다음 경우에는 A와 B가 모두 후보가 됩니다.

- 두 쪽 Route가 모두 비활성인 경우입니다.
- 장치 열기나 Route 조회에 실패한 경우입니다.
- 장치가 Route의 Stream 기능을 지원하지 않는 경우입니다.
- Route의 Source Pad 번호가 잘못된 경우입니다. 이때는 그때까지 모은 결과를 버립니다.

Route를 비교할 때는 Sink Pad 번호와 활성 표시인 `ACTIVE` Flag만 봅니다. Route에 붙는 Stream 번호는 보지 않습니다.

Route를 기준으로 좁힌 후보의 순서는 라우팅 표의 순서를 따릅니다. 장치 수가 같은 경로가 둘이면, 각 장치 앞에 어떤 장치가 있었는지를 먼저 기록한 쪽이 남습니다.

### Formatter Media Link의 후보 판정

```mermaid
flowchart TB
  v1["탐색 · Sensor부터 가까운 장치 확인 · Sensor는 모든 Source Pad를 살피고 다음 장치부터 들어온 Sink Pad의 Route를 확인합니다."]
  v2["A만 · A Media Link만 후보 · Formatter의 A 쪽 Route만 활성이면 A Media Link만 후보가 됩니다."]
  v1 --> v2
  v3["둘 다 · A와 B 모두 후보 · 양쪽이 비활성이거나 장치 열기 또는 Route 조회에 실패해도 두 Media Link가 후보가 됩니다."]
  v1 --> v3
  v4["둘 다 · 지원과 번호 예외 · Stream 기능을 지원하지 않거나 Source Pad 번호가 잘못된 경우에도 두 Media Link가 후보가 됩니다."]
  v1 --> v4
  v5["선택 · 가장 짧은 경로 · Media Link의 켜짐은 확인하지 않으며 장치 수가 같으면 앞 장치를 먼저 기록한 경로가 남습니다."]
  v2 --> v5
  v3 --> v5
  v4 --> v5
```

### Crossbar Route의 수집과 적용 시점

탐색은 `crossbar`에 도달하면 끝납니다. 따라서 `crossbar` 자체의 Route는 후보 선택에 쓰이지 않습니다.

`match`는 탐색에 성공한 뒤에 `crossbar`용 Active Route 항목을 Handler의 `routing_` 목록에 추가합니다. 이 단계에서는 모으기만 합니다.

장치에 적용하는 호출은 `crossbar_->setRouting`입니다. `acquireDevice`는 이 Handler에서 획득 중인 카메라가 없을 때 이 호출을 실행합니다. 즉, 사용 중인 수를 알려 주는 `useCount()`가 0일 때입니다. 코드의 주석은 사용 가능한 모든 Sensor의 라우팅을 한 번에 켠다고 적고 있습니다.

### Route 오류 처리와 구현상 한계

- Route가 있지만 잘못된 쪽을 가리키면 그쪽만 탐색합니다. 목표에 닿지 못해도 버린 후보를 다시 살피지 않습니다.
- 경로를 찾지 못하면 `MediaPipeline::init`은 `-ENOLINK` 오류를 반환합니다. `match`는 그 Sensor를 건너뜁니다. 그 카메라는 등록되지 않으므로 획득과 구성도 이어지지 않습니다.
- Route 적용에 실패하면 `acquireDevice`가 `false`를 반환합니다. 획득이 실패하므로 `configure`로 진행하지 못합니다.
- 이미 획득 중인 카메라가 있으면 Route를 다시 적용하지 않고 `true`를 반환합니다.
- 같은 장치가 서로 다른 Sink Pad를 통해 탐색 Queue에 두 번 들어가면, 실제 Route로 이어지지 않는 조합이 기록될 가능성이 있습니다.
- `simple`의 `routedSourcePads`는 공통 구현과 다르게 동작합니다. 잘못된 Source Pad를 만나면 경고만 남기고 빈 Pointer를 목록에 추가합니다.

## Media Link 활성화와 부분 실패 상태

Media Link 활성화는 기록한 경로의 Media Link를 켜는 일입니다. 구성 예시에는 Sensor에서 Formatter로 가는 첫 Media Link와, Formatter에서 `crossbar`로 가는 둘째 Media Link가 있습니다.

### 꺼진 Media Link의 순차 활성화

`imx8-isi`의 구성 Function인 `PipelineHandlerISI::configure`는 `initLinks`를 호출합니다. 이 Function은 Sensor 쪽 Media Link부터 차례로 처리합니다.

Library는 Media Link가 켜져 있는지 Flag로 저장해 둡니다. 저장된 Flag가 켜짐을 나타내면 그 Media Link는 건너뜁니다. 꺼진 Media Link에는 `setEnabled`를 호출합니다.

실제 변경은 `MediaDevice::setupLink`가 Kernel에 요청합니다. Kernel은 운영체제의 중심 부분입니다. 이 요청이 성공해야 저장해 둔 Flag가 갱신됩니다.

### Kernel 요청 실패 후의 Media Link 상태

Kernel 요청이 실패하면 오류 번호에 음수 부호를 붙인 `-errno` 형태의 값이 반환됩니다. 그 Media Link의 Flag는 그대로입니다. 둘째 Media Link에서 실패하면 다음과 같은 상태가 됩니다.

- 첫 Media Link는 켜진 채로 남습니다.
- 뒤의 Media Link는 시도하지 않습니다.
- Sensor Format 설정에 들어가지 않습니다.

이 Function은 같은 장치를 두고 경쟁하는 다른 Media Link를 끄지 않습니다.

### 둘째 Media Link 실패 후에도 켜진 첫 Media Link

구성 예시의 실패 상황입니다. 자동 복구 단계는 보이지 않습니다.

```mermaid
flowchart TB
  v1["MediaPipeline · 첫 Media Link 활성화 성공"]
  v2["MediaPipeline · 둘째 Media Link 활성화 실패"]
  v3["PipelineHandlerISI · 첫 Media Link를 켠 채 오류 반환"]
  v1 -->|"다음 Media Link"| v2
  v2 -->|"즉시 중단"| v3
```

### Kernel에서 다시 읽는 실제 Media Link 상태

실패 뒤에는 저장해 둔 Flag만으로 판단하지 말고 장치에서 다시 조회합니다. 다음 절차를 제안합니다.

1. 오류 로그에서 실패한 Media Link를 확인합니다.
2. `media-ctl -p`처럼 장치들의 연결 관계를 Kernel에서 새로 읽는 도구로 현재 상태를 조회합니다.
3. Sensor 쪽 Media Link부터 경로 순서대로 `ENABLED` 여부를 확인합니다. 꺼졌어야 할 다른 Media Link도 함께 확인합니다.

### RkISP1과 simple의 Media Link 전환 순서

**`rkisp1`**의 `configure`는 이 Handler가 따로 가진 `initLinks`를 호출합니다. 처리 순서는 다음과 같습니다.

1. `disableLinks`로 변경할 수 있는 Media Link를 모두 끕니다.
2. Sensor 경로를 켭니다.
3. 설정에 포함된 출력에 해당하는 path만 활성화합니다.

여기서 path는 영상을 처리하는 장치인 ISP의 출력 경로이며, Main Path와 Self Path가 있습니다. Self Path는 장치에 있을 때만 대상이 됩니다.

뒤에서 실패해도 이전 Media Link 구성은 복원되지 않습니다. 끄는 도중에 실패하면 일부만 꺼진 상태가 남습니다. 알 수 없는 Stream이 있으면 Media Link를 바꾼 뒤에 `-EINVAL` 오류를 반환합니다. 이 오류는 전달한 값이나 요청이 올바르지 않음을 알립니다.

**`simple`**은 초기화 과정과 `configure`에서 `setupLinks`를 호출합니다. 이 Function은 장치마다 경로상 들어오는 Media Link가 아닌 켜진 Media Link를 먼저 끄고, 그다음에 들어오는 Media Link를 켭니다.

`IMMUTABLE` Media Link는 켜짐 상태를 바꿀 수 없는 Media Link이므로 끄지 않습니다. 라우팅을 지원하는 장치에서는 경로의 Sink Pad와 Source Pad만 정리합니다. 다음 구간의 Media Link가 잠시 꺼질 수 있으므로, 그 사이에 실패하면 경로가 끊긴 채 남을 가능성이 있습니다.

`simple`은 초기화 중에도 Media Link를 바꿉니다. 따라서 '탐색은 Media Link 상태를 바꾸지 않는다'는 설명을 `simple`의 초기화 전체에 적용해서는 안 됩니다.

## <a id="d1-dev-format-propagation-and-color-space"></a>Format 전파의 코드·크기·Color Space 처리

Format 전파는 Sensor가 내보내는 Format을 첫 Media Link부터 뒤쪽 장치에 차례로 설정하는 일입니다. Format 설정 Function이 성공해도 요청한 값이 그대로 적용되었다는 뜻은 아닙니다. 예를 들어 Sensor가 요청한 크기를 낼 수 있어도 Formatter가 다른 크기로 조정할 수 있습니다.

### Sensor Format의 Media Link별 전달과 즉시 비교

`imx8-isi`는 먼저 `sensor->setFormat`으로 Sensor의 Format을 설정합니다. 그다음에 `MediaPipeline::configure`를 실행합니다.

이 Function은 Format을 전파하면서 Driver가 원하는 Format을 조정하지 않았는지 확인합니다. Driver는 Kernel에서 Hardware를 움직이는 Software입니다.

확인할 때 비교하는 값은 Media Bus Code와 크기입니다. Media Bus Code는 장치 사이에서 주고받는 데이터 Format을 나타내는 값이며, 소스 코드를 뜻하지 않습니다. 아래에서 Format의 '코드'라고 쓴 것은 이 값입니다.

```
Sensor Format 설정
Media Link마다 차례로 반복:
  첫 Media Link가 아니면 Source Pad의 Format 읽기
  그 Format을 반대편 Sink Pad에 요청
  돌려받은 Media Bus Code와 크기를 바로 비교
  다르면 -EINVAL 반환 (다음 Media Link는 설정하지 않음)
```

첫 Media Link에서는 Sensor 설정 결과를 Sink Pad에 요청합니다. 그 뒤의 Media Link에서는 `getFormat`으로 Source Pad의 Format을 읽습니다. 그 값을 반대편 Sink Pad에 `setFormat`으로 요청합니다.

Pad 번호만 넘기면 Stream 0을 대상으로 호출합니다. 이 0은 장치 내부의 Stream 번호이며, 카메라의 영상 출력을 가리키지 않습니다. 이때 설정 대상의 기본값은 `ActiveFormat`이며, 시험만 하지 않고 실제 상태에 적용하는 방식입니다.

### 코드·크기 불일치와 Color Space 차이

Color Space는 색을 해석하는 방법과 값의 범위를 정하는 정보입니다. 코드와 크기의 차이, Color Space의 차이는 다음과 같이 다르게 처리됩니다.

- 코드나 크기가 다르면 `-EINVAL`을 반환합니다. 이때 해당 Sink Pad에는 조정된 Format이 이미 적용되어 있고, 앞 구간의 설정도 남습니다.
- Color Space만 다르면 오류 없이 진행합니다. 다음 Media Link가 있으면 다음 Source Pad를 읽을 때 Color Space 값이 새로 덮어써집니다.
- 마지막 Media Link에서 돌려받은 Color Space는 덮어쓰지 않고 `format` Variable에 남습니다. `imx8-isi`는 이 값을 첫 ISI Sink Pad 설정의 요청값으로 다시 사용합니다.

### <a id="d1-fig-dev-format-propagation-and-color-space"></a>Format 비교에 따른 계속 진행과 -EINVAL 반환

첫 Media Link는 Sensor 설정 결과를 요청값으로 사용합니다. 다음 Media Link가 없으면 돌려받은 Color Space가 Format에 남아 imx8-isi의 ISI Sink Pad 설정 요청에 쓰입니다.

setFormat이 성공한 뒤 code나 크기가 다르면 조정된 Format을 남기고 -EINVAL을 반환합니다. code와 크기가 같으면 Color Space가 달라도 계속 진행합니다.

```mermaid
flowchart TB
  v1["MediaPipeline · Sink Pad에 Format 설정"]
  v2["MediaPipeline · Color Space 차이를 허용하고 계속 진행"]
  v3["MediaPipeline · 조정 Format을 남기고 -EINVAL 반환"]
  v1 -->|"일치"| v2
  v1 -->|"불일치"| v3
```

### Color Space의 Kernel 요청과 CSC Flag

`setFormat`은 `colorSpace` 값이 있을 때만 그 값을 Kernel 요청에 반영합니다. Color Space 변환(CSC)을 위한 Flag는 Source Pad에 한하여 설정합니다. 따라서 Sink Pad 요청에는 이 Flag가 붙지 않습니다.

읽은 결과가 `V4L2_COLORSPACE_DEFAULT`면 `colorSpace`는 비게 됩니다.

### 전체 ISI Sink Pad의 후속 설정

`imx8-isi`는 공통 전파가 끝나면 카메라에 속한 모든 ISI Sink Pad에 Format을 설정합니다. 코드의 주석에 따르면 `crossbar` 출력 Media Link는 바꿀 수 없습니다. 그래서 사용하지 않는 출력의 ISI 처리 경로(Pipe)까지 연결에 포함됩니다. 모두 설정하는 이유는 영상 전송을 시작할 때 Media Link 검증이 실패하는 것을 피하기 위해서입니다.

이때 모든 Pipe에 같은 `format` Variable을 차례로 사용합니다. 조정 결과를 비교하지 않으므로, 앞 Pipe에서 바뀐 값이 다음 Pipe의 요청값이 됩니다. 이어지는 ISI Source Pad 설정과 영상을 Capture하는 쪽의 설정에서도 값을 비교하지 않습니다.

### simple의 Format 비교와 Video Node 예외

`simple`은 `setupFormats`라는 자체 Function으로 전파하며, 코드와 크기만 비교합니다. 설정 대상은 Argument로 받은 `whence` 값을 따릅니다. `configure`는 `setupLinks` 다음에 `ActiveFormat`으로 이 Function을 호출합니다.

경로 끝에서 영상을 받는 장치를 Video Node라고 합니다. Sink 쪽이 `MEDIA_ENT_F_IO_V4L`로 분류된 Video Node면 장치 내부 부품용 Format 설정과 비교를 생략합니다.

## 구성 실패 후의 잔존 설정

Format 단계에서 실패하면 오류가 난 구간뿐 아니라 그 앞에서 이미 바뀐 설정까지 확인해야 합니다. 예시의 둘째 Media Link에서 크기가 조정되어 실패했다면 다음 상태가 남을 수 있습니다.

- 켠 Media Link
- Sensor 설정
- 앞 구간의 Format
- 조정된 Sink Format

이 코드에는 이를 되돌리는 처리가 보이지 않습니다. Hardware와 별도로, Software가 기억하는 상태는 호출하는 쪽마다 따로 확인해야 합니다.

### Camera::configure 실패 후의 Object 상태와 전달 설정

Camera::configure에서 Handler가 실패하면 activeStreams\_ 목록과 각 Stream의 configuration\_ 값 및 카메라 상태는 갱신되지 않습니다. 다만 전달받은 설정의 Stream Pointer는 호출 초기에 비워진 뒤 검증을 거치므로 실패 후에도 처음 값이라고 가정할 수 없습니다.

### Format 불일치 오류의 Camera 전달 경로

상태를 갱신하지 않는 것과 Hardware를 복구하는 것은 다릅니다.

```mermaid
flowchart TB
  v1["MediaPipeline · Format 불일치 오류 반환"]
  v2["PipelineHandlerISI · 기존 Stream 목록을 둔 채 반환"]
  v3["Camera · 카메라 상태 갱신 없이 반환"]
  v1 -->|"오류 전달"| v2
  v2 -->|"오류 전달"| v3
```

### imx8-isi의 enabledStreams\_ 갱신 시점

`enabledStreams_`는 `imx8-isi` 쪽에서 관리하는 영상 출력 목록입니다. 이 목록은 ISI Sink 설정이 모두 끝난 뒤에 비웁니다. 그 뒤에 Stream별 설정을 반복합니다.

따라서 Media Link 활성화부터 ISI Sink 설정까지의 단계에서 실패하면 이전 목록이 그대로 남습니다. Stream별 설정 반복 중에 실패하면 목록은 비어 있거나 성공한 Stream만 담고 있습니다.

### simple의 잔존 Format과 자르기 상태

`simple`은 Media Link 설정과 Format 설정을 차례로 호출하고 음수 결과를 받으면 바로 그 결과를 반환합니다. `setupFormats`가 실패한 시점에는 Media Link가 이미 설정되어 있습니다.

이 경우에는 `ScalerCropMaximum` 갱신에 도달하지 않습니다. 이 값은 영상을 잘라 낼 수 있는 최대 사각형 영역을 알려 주는 카메라 속성입니다. 내부 값인 `scalerCrop_`도 갱신되지 않습니다.

`setupFormats`는 Sensor를 먼저 설정합니다. 따라서 `ActiveFormat` 전파 중에 실패하면 Sensor 설정과 앞 구간의 Format이 남을 수 있습니다. 코드와 크기 비교에서 실패했다면 조정된 Sink Format도 남습니다. 이 코드에는 복구 처리가 보이지 않습니다.

### RkISP1에 남는 RAW·Dewarper 선택값

`rkisp1`도 같은 공통 전파를 사용합니다. 이 Handler는 Media Link를 설정한 뒤에 `isRaw_` 값을 갱신합니다. 이 값은 요청한 출력이 가공 전 Sensor 데이터인 RAW인지를 나타냅니다.

함께 갱신하는 `usesDewarper_`는 영상의 왜곡을 보정하는 장치를 사용할지를 나타냅니다. 그다음에 Sensor를 설정합니다. 따라서 공통 전파인 `pipe_.configure`가 실패해도 두 값은 되돌리지 않습니다.

### 실패 후 Capture 시작과 Kernel Format의 검증

실패 뒤의 상태에 의존하는 코드를 바꾼다면 다음 두 가지를 직접 시험해야 합니다.

- 구성에 실패한 뒤 Capture를 시작하는 `start`를 호출하면 어떻게 동작하는지 시험합니다.
- 실패 뒤에 Kernel이 Format을 유지하는지 시험합니다.

## 기존 시험 범위와 경로 처리의 검증 공백

아래 표는 관련 시험 코드가 무엇을 확인하는지 보여 줍니다. 표의 vimc는 실제 카메라 없이 시험하는 데 쓰는 가상 Driver입니다.

| 시험 | 코드가 확인하려는 내용 |
| --- | --- |
| `color-space` | `ColorSpace`와 문자열 사이의 변환 |
| `media_device_link_test` | vimc의 Media Link 켜기와 끄기, 전체 비활성화, `IMMUTABLE` Media Link 끄기 거부 |
| `test_formats` | vimc Scaler의 Pad 오류와 비현실적인 크기의 보정 |

비활성 Route나 Color Space 차이는 이 시험들의 대상이 아닙니다. 이 시험들은 `MediaPipeline`의 `init`, `initLinks`, `configure`도 호출하지 않습니다.

그러므로 다음 동작을 바꿀 때는 이 시험들의 결과만으로 판단하지 말고 따로 시험해야 합니다.

- Route에 따른 후보 변화
- Media Link 활성화 실패 뒤의 상태
- Color Space만 다른 Format의 처리 결과

Color Space만 다른 Format을 시험할 때는 기대하는 결과를 구분해야 합니다. 현재 코드는 오류 없이 진행하므로 `-EINVAL`을 기대해서는 안 됩니다. `-EINVAL`을 기대하는 시험은 Color Space 차이도 실패로 처리하도록 코드를 변경한 뒤에만 적용합니다.

## Color Space 검사 변경의 영향과 회귀 시험

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 책임을 나눈 효과 | `imx8-isi`는 Media Link를 켜는 `initLinks`와 Format을 전파하는 `MediaPipeline::configure`를 나누어 사용하므로 실패한 단계를 따로 추적할 수 있습니다. |
| 처음 열 코드 | `PipelineHandlerISI::configure`를 먼저 열고 `initLinks`, `sensor->setFormat`, `MediaPipeline::configure`의 호출 순서를 따라가십시오. |
| 변경 예시 | Color Space 차이도 실패로 처리해 달라는 요구를 받으면, 코드와 크기만 비교하는 `MediaPipeline::configure`의 조건과 마지막 Media Link의 Color Space가 ISI Sink Pad 요청에 다시 쓰이는 흐름을 함께 점검하십시오. |
| 영향 범위 | 공통 전파의 비교 조건을 바꾸면 `rkisp1`에도 영향이 미칠 수 있고, `simple`은 `setupFormats`에서 따로 비교하므로 같은 정책이 필요한지 별도로 확인해야 합니다. |
| 회귀 시험 | 마지막인 둘째 Media Link에서 코드와 크기는 같고 Color Space만 다른 입력으로 `-EINVAL`이 반환되고, 켠 Media Link와 조정된 Format에 복구 처리가 없으며, `enabledStreams_`의 이전 목록이 유지되는지 확인하는 방안을 제안합니다. Color Space가 일치할 때 계속 성공하는지도 함께 확인하십시오. |

[해당 절부터 읽기](#d1-dev-format-propagation-and-color-space)
