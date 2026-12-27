# Fence 결과별 책임과 Timeout 뒤 회수 조건

검토용 문서

화면 장치가 아직 읽고 있는 영상 Buffer를 카메라에 다시 넘겨야 할 때가 있습니다. Fence는 앞선 작업이 끝났다는 준비 신호를 전달해 두 장치가 Buffer를 사용하는 시점을 맞춥니다.

<details open>
<summary>이 문서의 용어: Buffer, FrameBuffer, File Descriptor, libcamera 외 4개</summary>

- **Buffer**: 데이터를 담아 두는 Memory 영역입니다. 영상 전체가 항상 하나의 Buffer에 담긴다고 가정하지 말고, 용도와 Format에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.
- **FrameBuffer**: FrameBuffer는 Frame을 담는 각 Plane의 Memory 배치와 촬영이 끝난 뒤의 Metadata를 함께 가진 Object입니다. 저장 영역의 배치와 촬영 결과는 서로 다른 정보이므로 각각 확인하세요.
- **File Descriptor**: File Descriptor는 프로그램이 연 파일이나 장치를 가리키는 번호입니다. 예를 들어 DMA-BUF를 공유하거나 이미 열린 장치를 전달할 때 이 번호가 무엇을 가리키는지 확인하세요.
- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **std::move**: Object를 이동할 수 있는 대상으로 바꾸는 형변환이며, 그 자체로는 이동을 수행하지 않습니다.
- **Request**: Request는 촬영에 쓸 Buffer와 Control 값을 담아 카메라 Queue에 제출하는 작업 단위입니다. Camera::queueRequest가 0을 반환해도 촬영 처리가 끝난 것은 아닙니다. 완료 결과는 따로 확인하세요.
- **EINVAL**: Function에 전달한 값이나 요청 내용이 올바르지 않을 때 이를 알리는 오류 이름이며, 반환값에는 음수 부호를 붙여 나타내기도 합니다.
- **EEXIST**: 이미 존재하는 항목 때문에 작업을 거절할 때 쓰는 오류 코드입니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

두 Buffer에 각각 유효한 Fence가 붙은 Request를 생각해 보세요. 두 신호가 모두 처리된 경우와 하나만 처리된 뒤 대기 시간이 만료된 경우에는 완료 후 각 Buffer에서 Fence를 회수한 결과가 다릅니다. 후자의 경우 Request가 취소되어도 신호가 처리된 Buffer의 회수 결과는 null입니다. 따라서 Buffer 하나만 확인하면 다른 Buffer에 남은 Fence를 처리할 책임을 놓칠 수 있습니다.

**두 Buffer 중 A의 신호만 처리된 채 시간이 만료되면 Fence는 어떻게 되나요?**

[설정과 Request Object의 참조와 수명 · FrameBuffer](https://ttolsun.github.io/libcamera-sdd/index.html#fig-objects) · [두 Buffer의 서로 다른 Fence 상태](#d1-fig-vendor-partial-signal)

[신호 처리와 만료 후 Request 취소 확정의 시점 차이](https://ttolsun.github.io/libcamera-sdd/fence-ownership-developers.html#dev-signal-cancel)

## Fence의 의미와 결과별 책임

Fence를 정리할 책임은 등록 결과와 신호 결과에 따라 정해집니다.

### Buffer, Fence, fd의 책임 관계

Buffer는 영상 데이터를 담는 Memory이고, Fence는 앞선 사용이 끝났음을 알리는 신호입니다. Fence가 감싼 File Descriptor는 운영체제 자원을 가리키는 번호이며, 빠뜨리거나 중복해 닫지 않도록 정리 책임자를 한쪽으로 정해야 합니다.

### Request와 Buffer 등록의 관계

Request는 촬영에 사용할 Buffer와 Control 값을 담아 카메라에 넣는 작업 단위입니다. 카메라를 다루는 Library인 libcamera가 이 Request를 처리합니다.

등록은 Application이 Buffer를 Request에 연결하는 호출입니다. 이때 Fence를 함께 넘길 수 있으며, 등록 Function을 부르는 쪽을 호출자라고 합니다.

등록 Function은 결과를 반환값으로 알려 줍니다. `0`은 성공이고 음수는 실패입니다.

### 등록 성공과 신호 도착 시의 Fence 처리

정상이라면 등록이 `0`을 반환하고, Library는 Fence의 신호를 기다립니다. 신호가 도착하면 Library가 Fence를 닫습니다.

대기에는 시간 제한이 있으며, 제한 시간이 지나 만료되는 상황을 Timeout이라고 합니다. Request의 처리가 끝나면 Library는 Application이 미리 등록해 둔 Function을 호출하는데, 이를 Request 완료 Callback이라고 합니다.

회수는 Buffer에 남은 Fence를 꺼내어 그 책임을 호출자가 가져오는 일입니다. `releaseFence()`가 이 일을 하며, Buffer에 Fence가 없으면 아무것도 가리키지 않는 값인 null을 반환합니다.

### 등록 및 신호 결과별 Fence 책임

아래 표의 각 행은 하나의 결과입니다. 둘째 열은 그때 Fence를 가진 쪽이고, 셋째 열은 Application이 할 일입니다.

| 결과 | Fence를 가진 쪽 | Application의 책임 |
| --- | --- | --- |
| 등록 성공: 반환값 `0`, 유효한 Fence | Buffer | 넘긴 Fence를 따로 닫지 않고, Request가 완료될 때까지 Buffer를 유지합니다. |
| 등록 실패: 음수 반환값 | 이름 있는 Variable로 보관했다면 호출자 | Fence를 다시 사용하거나 닫습니다. |
| 신호 도착 | Library가 Buffer에서 꺼내 닫음 | 그 Fence를 회수하거나 닫지 않습니다. |
| Timeout | 신호가 오지 않은 Fence는 Buffer에 남음 | Request 완료 뒤에 회수하고 처리 방법을 정합니다. |

모든 신호가 도착하는 상황을 시험하면, Request가 완료되고 `releaseFence()`가 null을 반환하는 결과를 기대합니다.

다만 Buffer 하나에서 null이 반환되었다는 것만으로 모든 신호가 도착했다고 판단해서는 안 됩니다. 일부 신호만 도착해 Request가 취소된 경우에도 신호를 받은 Buffer에서는 null이 반환됩니다.

### 등록 실패나 무효 Fence의 호출자 잔류

std::move()는 C++에서 이동을 허용하는 표현이지만 그 자체로 이동하지는 않습니다. 이름 있는 Fence Variable을 넘겼다면 등록 실패 뒤에도 호출자가 그 Fence를 갖고 있습니다. 등록에 성공해도 Fence가 유효하지 않으면 이동하지 않으므로 반환값과 Fence의 유효성을 함께 확인합니다.

반환값이 `0`이어도 Fence가 null이거나 유효하지 않으면 Buffer로 옮겨지지 않습니다.

## 등록 반환값에 따른 소유권 계약

등록 호출에서 Fence의 소유권, 곧 Fence를 정리할 책임이 옮겨지는 조건을 설명합니다.

Request::addBuffer()가 성공하고 Fence도 유효할 때만 Buffer가 Fence를 맡습니다. 실패하면 호출자는 보관한 Fence를 다시 사용하거나 정리할 수 있습니다.

### Fence 전달과 Buffer Pointer의 계약 조건

Application을 연동할 때 지킬 규칙에는 다음 조건을 적는 것을 권장합니다. 아래의 Stream은 카메라가 영상을 내보내는 출력 하나를 뜻하고, Pointer는 Object를 가리키는 값을 뜻합니다.

- 호출자는 Fence를 이름 있는 Variable에 보관한 뒤 넘깁니다.
- 호출자는 반환값을 확인하고, Variable이 비었는지도 확인합니다.
- Buffer Pointer는 null이 아니어야 합니다. 구현은 Buffer가 null인지 검사하지 않습니다.

### -EINVAL과 -EEXIST의 거절 조건

`-EINVAL`은 Stream Pointer가 null인 경우입니다. 구현은 Stream이 null인지만 검사합니다.

`-EEXIST`는 이미 있는 것 때문에 등록을 거절했다는 값입니다. Buffer에 이전 Fence가 남았거나, 같은 Stream에 Buffer가 이미 있는 경우에 반환됩니다.

### 이동되지 않은 임시 Fence의 파괴

임시 Fence는 이름 있는 Variable에 담지 않고 호출 자리에서 바로 만든 Fence입니다. 임시 Fence가 이동하지 않으면 그 호출 문장이 끝날 때 파괴되고, Fence가 가진 fd가 유효했다면 함께 닫힙니다.

호출자는 그 Fence를 다시 얻을 수 없습니다.

### 등록 결과와 전달 형태별 Fence 책임

Fence의 책임자는 반환값과 전달 형태에 따라 갈립니다.

```mermaid
flowchart TB
  v1["Application · Fence 등록 요청"]
  v2["Buffer · Fence 소유"]
  v3["Application · Fence 유지"]
  v4["임시 Object · 파괴와 fd 닫힘"]
  v1 -->|"등록 성공"| v2
  v1 -->|"실패, 이름 보관"| v3
  v1 -->|"실패, 임시 전달"| v4
```

### fd 번호에 한정된 Fence 유효성 검사

여기서 "유효하다"는 fd 번호가 0 이상이라는 뜻일 뿐입니다. 이 검사는 fd의 실제 열림 상태와 Fence로 쓸 수 있는 종류를 확인하지 않습니다.

따라서 Fence를 생성하는 쪽은 열려 있고 Fence로 쓸 수 있는 fd를 넘기도록 보장해야 합니다.

## 신호 대기와 Timeout의 적용 범위

`300ms` 시간 제한이 적용되는 구간과 적용되지 않는 구간을 설명합니다.

Request를 카메라에 넣으면 Library는 장치에 제출하기 전에 Buffer의 Fence 신호를 기다립니다. 장치에 제출한다는 것은 Request를 카메라 장치에 넘겨 촬영에 쓰게 하는 일입니다.

Pipeline Handler는 장치 종류마다 다른 처리를 맡는 Library의 담당자입니다. Pipeline Handler는 이 대기에 `300ms`를 적용합니다.

정상이라면 제한 시간 안에 모든 신호가 도착하고, Request는 장치에 제출할 대상이 됩니다.

아래 표는 왼쪽 열의 항목별로 타이머가 동작하는 방식을 보여 줍니다. Queue는 Request가 처리 차례를 기다리는 목록입니다.

| 항목 | 동작 |
| --- | --- |
| 시작 시점 | Request가 Queue에 들어와 대기 준비를 시작할 때입니다. |
| 적용 단위 | Fence마다가 아니라 Request 하나에 타이머 하나입니다. |
| 일부 신호 도착 | 타이머를 다시 시작하지 않습니다. |
| Fence가 없는 Request | 타이머 없이 바로 준비를 마칩니다. |

### 신호 도착 여부에 따른 장치 제출과 Request 취소

Request 하나의 타이머가 모든 Fence의 대기를 제한합니다.

```mermaid
flowchart TB
  v1["Library · Fence 대기 시작"]
  v2["Library · 장치 제출 대상"]
  v3["Library · Request 취소 처리"]
  v1 -->|"모든 신호 도착"| v2
  v1 -->|"일부 신호 없음"| v3
```

### 300ms Fence 대기 상한의 적용 한계

`300ms`는 Fence 대기의 상한입니다. 장치의 촬영 시간이나 Request 완료 Callback까지의 시간을 제한하지 않습니다.

완료 Callback은 Request를 넣은 순서를 따릅니다. 따라서 만료 시점보다 늦게 올 수 있습니다.

Library는 Fence의 fd를 읽을 수 있다는 알림이 생겼는지를 보고 신호를 판단합니다. Fence의 오류 상태를 따로 조회하는 처리는 없습니다.

신호를 만드는 쪽은 제한 시간 안에 신호가 도착하도록 책임져야 합니다.

## 일부 신호와 만료의 관측 결과

일부 신호만 도착했을 때 Request와 Buffer가 어떤 상태로 완료되는지 설명합니다.

Stream 두 개의 Buffer A와 B에 각각 Fence를 붙인 Request를 예로 듭니다. A의 신호는 `300ms` 안에 도착하고 B의 신호는 도착하지 않는 경우입니다.

이 경우 Request 전체는 취소 상태를 뜻하는 `RequestCancelled`로 완료됩니다. A는 신호를 받았어도 장치에 제출되기 전이므로 함께 취소됩니다. Fence가 없는 Buffer가 Request에 더 있어도 마찬가지입니다.

아래 표의 왼쪽 열은 관측할 항목이고, 나머지 두 열은 Buffer별 결과입니다.

| 관측 항목 | Buffer A | Buffer B |
| --- | --- | --- |
| Fence | 신호 시점에 닫힘 | Buffer에 남음 |
| Buffer 결과 | 취소 | 취소 |
| 완료 뒤 `releaseFence()` | null | 남은 Fence |

### <a id="d1-fig-vendor-partial-signal"></a>두 Buffer의 서로 다른 Fence 상태

두 Buffer는 함께 취소되지만 남은 Fence는 다릅니다.

A와 B가 같은 Request에 속하고 각각 유효한 Fence를 가진 경우를 봅니다. A의 신호를 알림으로 처리해 Fence가 해제된 뒤에도 B가 기다리고 있다면, 준비 타이머 300ms가 만료될 때 두 Buffer가 함께 취소됩니다. Request 완료 뒤 A의 회수 결과는 null이고 B의 Fence는 회수할 수 있습니다. 아래 그림도 이 조건을 전제로 합니다.

```mermaid
flowchart TB
  v1["Library · A Fence 닫기"]
  v2["Library · 두 Buffer 취소"]
  v3["Application · A 회수 결과 null"]
  v4["Application · B Fence 회수"]
  v1 -->|"300ms 만료"| v2
  v2 -->|"Buffer A 확인"| v3
  v2 -->|"Buffer B 확인"| v4
```

### Fence 신호와 Buffer·Request 완료의 구분

Fence 신호는 Buffer 완료가 아닙니다. 신호는 장치에 제출할 준비 조건 하나를 채운 것입니다.

Library는 Buffer 하나의 처리가 끝나면 Buffer 완료 알림을 보냅니다. 이 알림이 먼저 올 때에는 Request가 아직 처리 중 상태인 `RequestPending`일 수 있습니다.

따라서 Request 완료 Callback이 호출된 뒤 Fence를 회수하기로 정합니다.

### 카메라 정지 취소 시의 미신호 Fence 잔류

카메라를 정지해 대기 Request가 취소될 때에도 신호가 오지 않은 Fence는 Buffer에 남습니다. 따라서 회수 절차는 Timeout에만 두지 말고 취소 처리에도 두어야 합니다.

## <a id="d1-vendor-recovery"></a>남은 Fence의 회수와 재등록 조건

취소된 Request의 Buffer를 다음 촬영에 다시 쓰기 위한 조건을 설명합니다.

Library는 신호가 오지 않은 Fence를 닫지 않고 Buffer에 남깁니다. 남은 Fence를 어떻게 처리할지는 Application이 결정합니다.

### 회수와 재등록의 순서

1. Request 완료 Callback에서 취소 상태를 확인합니다.
2. Buffer Pointer를 따로 보관합니다.
3. 각 Buffer에 `releaseFence()`를 호출합니다. null이 아니면 그 Fence의 책임이 호출자에게 넘어옵니다.
4. 앞선 작업이 끝났는지 확인하거나, 같은 Fence를 다음 등록에 다시 넘길지 정합니다.
5. 해당 Stream이 비어 있는 Request에 Buffer를 추가하고 반환값을 확인합니다. 정상이라면 `0`이 반환됩니다.

### 남은 Fence의 책임 이동

회수는 책임 이동이며 Memory 사용의 안전 확인은 별도 단계입니다.

```mermaid
flowchart TB
  v1["Application · 취소 완료 확인"]
  v2["Application · releaseFence 회수"]
  v3["Application · 처리 방법 결정"]
  v4["Application · 빈 Request에 재등록"]
  v1 -->|"완료 뒤"| v2
  v2 -->|"소유권 확보"| v3
  v3 -->|"대기 방법 확정"| v4
```

### 회수, 닫기, 안전 확인의 차이

세 동작은 서로 다릅니다. 아래 표는 각 동작이 뜻하는 범위를 보여 줍니다.

| 동작 | 의미 |
| --- | --- |
| 회수 | 책임이 Buffer에서 호출자로 옮겨집니다. fd는 열린 채입니다. |
| 닫기 | 호출자의 fd를 정리합니다. 신호를 보내는 동작이 아닙니다. |
| 안전 확인 | 앞선 작업이 Buffer 사용을 끝냈는지 판단합니다. |

회수했거나 닫았다고 해서 Memory를 써도 안전한 것은 아닙니다. 신호가 오지 않았다면 앞선 작업이 아직 Buffer를 사용하고 있을 수 있습니다.

### -EEXIST로 거절되는 재등록 조건

재등록이 -EEXIST로 거절되면 Buffer에 이전 Fence가 남아 있는지 확인합니다. 회수한 뒤에도 같은 Stream에 Buffer가 이미 등록된 Request라면 같은 오류가 반환됩니다.

### Fence 사용 Request의 재사용 조건

`reuse()`는 Request를 새로 만들지 않고 다시 쓸 수 있게 초기화합니다. Fence를 쓰는 Request는 Buffer를 비우는 기본 `reuse()`를 사용하거나 Request를 새로 만듭니다.

`ReuseBuffers`는 앞서 넣은 Buffer를 유지한 채 Request를 다시 쓰는 선택값입니다. 이 방식은 Fence 검사를 거치지 않으므로 사용하지 않기로 약속합니다.

## 연동 시험의 관찰 항목

Fence 연동이 정상인지 판단할 수 있는 시험 상황과 기대 결과를 설명합니다.

연동 시험은 Library의 내부 상태 대신 밖에서 보이는 결과를 확인합니다. 아래 표의 왼쪽 열은 만들 상황이고, 오른쪽 열은 기대하는 결과입니다.

| 상황 | 확인할 결과 |
| --- | --- |
| 중복 Stream 등록 | `-EEXIST`가 반환되고 호출자 Variable에 Fence가 남습니다. |
| 모든 신호 도착 | Request가 완료되고 `releaseFence()`가 null을 반환합니다. |
| 일부 신호 뒤 만료 | Request가 취소되고, 신호가 없던 Buffer에서만 Fence가 회수됩니다. |
| 회수 없이 재등록 | `-EEXIST`가 반환됩니다. |
| 회수 뒤 빈 Request에 등록 | `0`이 반환됩니다. |

실제 사용하는 Fence 종류와 장치 구성으로 직접 실행해 확인해야 합니다.

### 함께 제공되는 시험 코드의 검사 범위

함께 제공되는 Fence 시험 코드의 범위는 좁습니다. 이 코드는 만료된 Request의 취소 상태와 남은 Fence의 회수를 검사하도록 작성되어 있습니다.

등록 실패, 일부 신호, 재등록은 검사하지 않습니다. 신호를 받는 경로에는 코드상 Fence가 붙지 않습니다.

시험 코드에 검사 항목이 있다는 것과 대상 장치에서 실행해 통과했다는 것은 다릅니다.

## Timeout 뒤 Fence 회수의 적용 조건과 성공 기준

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 해결할 문제 | 신호가 오지 않은 Fence를 누가 회수하고 처리할지 정해 두면, 취소된 Buffer를 다시 쓸 때 자원 정리의 누락과 중복을 줄일 수 있습니다. |
| 적용 조건 | Application은 Buffer Pointer를 보관하고, Request 완료 Callback을 받을 때까지 Buffer를 유지한 뒤에 Fence를 회수해야 합니다. |
| 시작할 곳 | Request 완료 Callback에서 취소 상태를 확인한 뒤 각 Buffer에 `releaseFence()`를 호출하고, null이 아닌 반환값은 호출자가 맡도록 연동 계약에 정합니다. |
| 성공 기준 | Fence를 회수하고 앞선 작업이 Buffer 사용을 끝냈는지 확인한 다음, 해당 Stream이 비어 있는 Request에 등록했을 때 `0`이 반환되는지 관찰합니다. |
| 다음 확인 | 회수한 뒤에도 `-EEXIST`가 반환되면 Request의 같은 Stream에 Buffer가 남아 있는지와 `ReuseBuffers`를 사용했는지를 확인합니다. |

[해당 절부터 읽기](#d1-vendor-recovery)
