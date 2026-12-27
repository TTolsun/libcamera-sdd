# Android 카메라 알림과 열기

외장 카메라를 연결하자 PRESENT 알림은 왔는데 열기에서 오류가 돌아올 수 있습니다. 알림을 받은 뒤 카메라가 제거되었거나 다른 Process가 사용권을 얻었다면 연결 성공과 사용 성공이 갈립니다.

Android HAL의 Adapter는 카메라 등록에 성공하고 Callback이 있을 때 PRESENT를 알리며, Callback 등록 전에 연결되어 남아 있는 외장 카메라는 Callback 등록 시 알립니다. 고객사는 HAL 설정 파일의 카메라별 위치 항목을 확인해야 하며, 내장 후보에 항목이 없으면 등록되지 않고 외장으로 보고된 카메라에 앞면이나 뒷면을 지정하면 내장으로 분류됩니다. Adapter는 열 때 Callback, 카메라 목록, 독점 사용권을 다시 확인하므로 알림 수신과 열기 성공을 각각 시험해 주십시오. 알림이 없으면 먼저 HAL 초기화 로그를 확인해 주십시오. 설정 파일이 있지만 유효하지 않으면 HAL configuration file is not valid가 남고 초기화가 실패합니다. 초기화를 통과했다면 등록 로그에서 HAL configuration file is mandatory for internal cameras, HAL configuration entry for internal camera, Failed to initialize camera를 찾으십시오. 열기에 실패하면 오류 코드를 기록한 뒤 재시도와 사용자 안내를 제품에서 정해야 합니다.

[Application에서 카메라까지의 연결 경로 · Android HAL](index.md#fig-stack) · [등록 시점별 알림과 열기 결과](#fig-vendor-present-not-open)
{: .chapter-route}

[연결 알림과 사용권](hotplug-exclusive-access-developers.md)

## 외장 카메라의 알림·열기 구조 {#vendor-parts}

제품에서 정할 일은 외장 카메라의 제공 여부와 동시 사용 범위입니다. Hotplug는 제품이 동작하는 중에 장치를 연결하거나 분리하는 것입니다. 요구서에 'Hotplug 지원'이라고만 적혀 있으면 어디까지를 합격으로 볼지 따로 정해야 합니다.

### Adapter와 Framework의 Callback 관계 {#vendor-parts-part-1}

Android Framework와 카메라 구현을 잇는 HAL에서 Adapter는 Framework와 libcamera를 연결합니다. Callback이 등록된 상태에서 카메라가 추가되면 PRESENT를 알리고, 외장 카메라가 제거되면 NOT_PRESENT를 알립니다. Callback 등록 전에 추가된 외장 카메라는 Callback 등록 시 PRESENT로 알립니다.

### 카메라 등록부터 독점 사용권 획득까지 {#vendor-parts-part-2}

카메라 식별자는 libcamera가 카메라를 구별하는 이름입니다. HAL ID는 Adapter가 카메라에 붙이는 번호입니다. 내장 카메라의 번호는 0부터, 외장 카메라의 번호는 1000부터 시작합니다.

연결된 카메라는 다음 순서로 사용하게 됩니다.

1. Adapter가 카메라를 확인해 자신의 카메라 목록에 넣습니다. 이 일을 등록이라고 합니다.
2. Adapter가 `PRESENT`를 알립니다.
3. Framework가 카메라를 사용하겠다고 Adapter에 요청합니다. 이 요청이 열기입니다.
4. Adapter가 그 시점의 조건을 다시 검사하고, 카메라를 혼자 사용할 수 있는 권한을 얻습니다. 이 권한이 독점 사용권이며, 이를 얻는 일을 획득이라고 합니다.

외장 카메라가 정상적으로 연결되면 `PRESENT` 알림을 받고 카메라 열기에도 성공합니다. 열기는 알림과 별개의 단계이므로 알림을 받았더라도 실패할 수 있습니다. 따라서 대상 제품에서 카메라를 연결하고 두 결과를 각각 확인해야 합니다.

Callback이 등록되기 전에 연결된 카메라는 외장과 내장의 처리가 다릅니다. 외장 카메라가 목록에 남아 있으면 Adapter는 Callback을 등록할 때 `PRESENT`를 알립니다. 내장 카메라에는 이때 알림을 보내지 않습니다. Android Framework가 Adapter를 불러오는 시점에 내장 카메라는 이미 있다고 간주하기 때문입니다.

## 위치 보고와 설정에 따른 내장·외장 분류 {#vendor-classification-exceptions}

이 절에서는 카메라가 외장이나 내장으로 처리되는 조건과 예외를 설명합니다. USB는 컴퓨터와 주변 장치를 연결하는 표준 규격입니다. USB로 연결된 카메라가 항상 외장으로 처리되는 것은 아닙니다.

UVC는 웹캠 같은 영상 장치가 USB로 통신하는 방법을 정한 표준입니다. 노트북에 내장된 UVC 카메라처럼 장치에 고정되어 있는데도 외장으로 보고되는 경우가 있습니다. 코드 설명에는 이런 경우를 바로잡기 위해 설정 파일에 위치를 지정한다는 의도가 적혀 있습니다.

### 새 카메라의 위치·설정별 등록 결과 {#vendor-classification-exceptions-part-1}

새 카메라는 현재 Process에서 아직 등록에 성공한 적이 없는 카메라입니다. 내장 후보는 내장 카메라로 등록할지를 검토하는 카메라입니다. 위치 정보가 아예 없는 새 카메라도 내장 후보로 처리합니다.

이미 등록에 성공한 적이 있는 카메라는 다시 분류하지 않고, 이전 ID와 분류로 다시 등록을 시도합니다.

아래 표의 '상황' 열은 장치가 보고한 값과 설정 상태를, '결과' 열은 Adapter의 처리를 보여 줍니다. 설정에 따른 분류는 새 카메라에 적용합니다. 표의 `init`은 HAL Module을 초기화할 때 호출하는 Function입니다.

| 상황 | 결과 |
|---|---|
| 외장으로 보고되고 설정 항목이 없습니다. | 외장으로 등록을 시도합니다. |
| 외장으로 보고되지만 설정에 앞면 또는 뒷면이 지정되어 있습니다. | 내장으로 분류해 등록을 시도합니다. |
| 내장 후보인데 설정 파일이나 해당 항목이 없습니다. | 등록하지 않으며 알림도 없습니다. |
| 설정 파일의 내용이 잘못되었습니다. | 내부 초기화가 중단되어 내장과 외장 카메라가 모두 등록되지 않습니다. |

설정 파일이 잘못된 경우에도 Module `init`은 성공(0)을 반환합니다. 오류 코드로는 드러나지 않으므로 `HAL configuration file is not valid` 로그를 확인해야 합니다.

### 식별자 이력과 위치 설정의 등록 분기 {#fig-vendor-classification-exceptions}

이미 본 카메라는 다시 분류하지 않으며, 등록을 시도해도 초기화에 실패하면 알림이 없습니다.

~~~mermaid
flowchart TB
  v1["Adapter · 카메라 식별자 확인"]
  v2["Adapter · 이전 ID·분류로 재등록 시도"]
  v3["Adapter · 위치와 설정 확인"]
  v4["Adapter · 외장 등록 시도"]
  v5["Adapter · 내장 등록 시도"]
  v6["Adapter · 등록 안 함"]
  v1 -->|"이미 본 식별자"| v2
  v1 -->|"새 식별자"| v3
  v3 -->|"외장 유지"| v4
  v3 -->|"내장 분류"| v5
  v3 -->|"항목 없음"| v6
~~~

### 내장 카메라의 위치 설정과 등록 점검 {#vendor-classification-exceptions-part-2}

내장으로 다룰 카메라가 있으면 설정 파일의 위치 항목을 개발팀과 확인합니다. 표의 결과와 같이 등록되면 정상입니다. 다르게 등록되거나 알림이 없으면 설정 항목과 로그를 확인합니다.

### 장치 보고 위치와 설정 위치의 우선순위 {#vendor-classification-exceptions-part-3}

장치가 앞면이나 뒷면이라고 보고하는데 설정 값이 다르면, Adapter는 장치가 보고한 값을 사용합니다. 이때 남는 경고 로그는 `Camera location does not match configuration file`입니다. 설정 값이 우선하는 것은 장치가 외장이라고 보고한 경우입니다.

### 재연결 카메라의 ID·분류와 알림 {#vendor-classification-exceptions-part-4}

같은 Process 안에서 카메라가 같은 식별자로 다시 연결되면 이전 ID와 분류를 유지합니다. Callback이 있고 재등록에 성공하면 Adapter는 내장 카메라에 대해서도 `PRESENT` 알림을 보냅니다.

내장으로 분류된 카메라는 다시 연결되어도 Adapter가 보고하는 카메라 개수를 다시 늘리지 않습니다. 내장 카메라는 제거해도 `NOT_PRESENT` 알림을 보내지 않으며, 보고하는 카메라 개수도 줄지 않습니다.

## PRESENT 알림과 열기 성공의 차이 {#vendor-present-not-open}

PRESENT는 등록된 카메라가 있다는 알림이므로 열기 성공과 별도로 시험해야 합니다.

### PRESENT 전달을 위한 등록 조건 {#vendor-present-not-open-part-1}

알림을 보내려면 먼저 등록이 성공해야 합니다. Adapter는 등록 중에 카메라를 잠시 획득해 기능 정보를 읽습니다. 이때 Stream과 Metadata도 초기화합니다.

Stream은 카메라가 영상을 내보내는 출력 하나입니다. Metadata는 여기에서 카메라의 특성을 담는 정보입니다.

획득이나 초기화에 실패하면 카메라는 목록에 추가되지 않고 알림도 없습니다.

등록할 때 Callback이 이미 있으면 `PRESENT`를 바로 받습니다. Callback보다 먼저 등록된 외장 카메라는 목록에 남아 있다면 Callback을 등록할 때 `PRESENT`를 받습니다. 따라서 먼저 연결했다는 이유만으로 알림을 놓치지는 않습니다.

### 열기 시점의 Callback·목록·사용권 재검사 {#vendor-present-not-open-part-2}

Adapter는 열기 요청을 받을 때 다음 조건을 다시 검사합니다.

1. 알림 Callback이 등록되어 있어야 합니다.
2. 요청한 ID의 카메라가 목록에 남아 있어야 합니다.
3. 카메라의 독점 사용권을 그때 새로 얻어야 합니다.

알림을 받은 뒤에 이 조건 가운데 하나라도 충족되지 않으면 Adapter는 오류를 돌려줍니다.

### 등록 시점별 알림과 열기 결과 {#fig-vendor-present-not-open}

등록 중 획득이나 초기화에 실패하면 알림이 없으며, 알림을 받은 뒤에도 열기는 실패할 수 있습니다.

알림 뒤에도 카메라 ID가 목록에 없거나 사용권 획득에 실패하면 열기 오류가 반환됩니다. 등록 중 획득이나 초기화에 실패하면 알림 자체가 없습니다.

~~~mermaid
flowchart TB
  v1["Adapter · 외장 카메라 등록"]
  v2["Adapter · 바로 PRESENT 알림"]
  v3["Adapter · setCallbacks에서 PRESENT 알림"]
  v4["Framework · 열기 요청"]
  v5["Adapter · 열기 성공"]
  v6["Adapter · 오류 반환"]
  v1 -->|"Callback 있음"| v2
  v1 -->|"Callback 없음"| v3
  v2 -->|"알림 수신 후"| v4
  v3 -->|"알림 수신 후"| v4
  v4 -->|"검사 통과"| v5
  v4 -->|"검사 실패"| v6
~~~

### 알림 수신과 열기 성공의 개별 시험 {#vendor-present-not-open-part-3}

대상 제품에서 카메라를 연결하고 여는 시험을 개발팀에 요청합니다. `PRESENT` 수신과 열기 성공은 따로 기록합니다. 두 결과가 모두 나와야 정상입니다.

알림이 없으면 등록 과정의 로그를 확인합니다. 로그는 프로그램이 동작 중에 남기는 기록입니다. 열기가 실패하면 오류 코드를 확인합니다. 오류 코드는 요청이 어떤 이유로 실패했는지 알려 주는 값입니다.

### 알림 후 열기 실패의 제품 동작 {#vendor-present-not-open-part-4}

알림을 받은 뒤 열기에 실패하는 경우를 제품 동작에 포함해야 합니다. 다시 시도할지와 사용자에게 어떻게 안내할지는 제품에서 정해야 합니다.

## 알림·열기 실패의 진단과 출시 위험 {#vendor-first-checks}

이 절에서는 알림이 없거나 열기가 실패할 때 먼저 확보할 정보와 출시 전에 검토할 위험을 설명합니다.

### 알림 누락의 등록 단계 로그 {#vendor-first-checks-part-1}

다음 로그가 있는지 확인합니다. 각 로그는 등록이 어느 단계에서 멈췄는지를 알려 줍니다.

- `Failed to temporarily acquire the camera`: 등록 중에 카메라를 잠시 획득하지 못했습니다.
- `Failed to initialize camera`: 카메라 초기화에 실패해 목록 추가와 알림이 생략되었습니다.
- `HAL configuration file is not valid`: 설정 파일이 잘못되어 내부 초기화가 중단되었습니다. 이때도 Module `init`은 성공(0)을 반환합니다.

### 열기 오류 코드별 확인 대상 {#vendor-first-checks-part-2}

실패한 시점의 오류 코드와 직전 로그를 함께 확보합니다. 아래 표의 왼쪽 열은 Adapter가 열기 요청에 돌려준 값이고, 오른쪽 열은 먼저 확인할 내용입니다.

| 열기 요청의 결과 | 먼저 확인할 것 |
|---|---|
| `-EUSERS` | 이미 열린 카메라인지, 다른 Process가 사용 중인지, 장치 자원 획득이 실패했는지 확인합니다. |
| `-ENODEV` | Callback 등록 여부, ID, 카메라 분리 여부를 확인합니다. |
| 그 밖의 값 | 값을 그대로 기록하고 개발팀에 전달합니다. |

`-EUSERS`라는 값만으로 다른 Application이 사용 중이라고 단정해서는 안 됩니다. 여러 원인이 같은 값으로 바뀌기 때문입니다.

### 연결부터 재연결까지의 시험 기록 {#vendor-first-checks-part-3}

대상 제품에서 연결, 알림, 열기, 분리, 재연결을 순서대로 한 번 실행하도록 개발팀에 요청합니다. 연결할 때마다 다음 항목을 기록해 달라고 요청합니다.

- 카메라 식별자
- HAL ID
- 받은 알림
- 오류 코드와 로그

HAL ID가 로그에 남으려면 HAL의 DEBUG 로그를 켜야 합니다. DEBUG 로그는 프로그램의 내부 동작까지 자세히 남기는 기록입니다.

### Callback 등록 전 분리와 사용 중 분리의 위험 {#vendor-first-checks-part-4}

다음 두 위험은 출시 전에 반드시 검토해야 합니다.

- 알림 Callback을 등록하기 전에 외장 카메라가 분리되면, 코드상 잘못된 Memory 접근이 일어나는 경로가 있습니다.
- 열려 있는 카메라가 분리될 때의 안전한 종료는 구현이 남은 과제로 표시되어 있습니다.
