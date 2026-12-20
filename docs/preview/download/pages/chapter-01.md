# 공개 API 호출 순서와 단계별 반환값

초안 · 검토 중

**초안** · 기술 검토에서 오류가 발견됐습니다. 연결이 끊겼을 때 모든 호출이 -ENODEV를 반환하지는 않습니다. 구성과 요청 생성은 nullptr을 반환할 수 있습니다. [기존판에서 공개판 입문 보기 ↗](https://ttolsun.github.io/libcamera-sdd/index.html)

## 호출 순서와 갈라지는 반환값

같은 순서로 호출해도 id가 없으면 돌려받을 Camera가 없고, acquire()의 -EBUSY도 원인에 따라 뒤따르는 반환값이 달라집니다. 파이프라인 점유가 실패해 Available에 남은 경우에만 configure()와 start()가 -EACCES로 이어지고, 이미 획득한 Camera라면 현재 상태에서 호출을 계속할 수 있습니다.

```mermaid
flowchart TB
  v1["관리자 시작"]
  v2["카메라 조회"]
  v3["포인터 없음 종료"]
  v4["점유 획득"]
  v5["연결 해제 후 -ENODEV"]
  v6["상태 검사 거절"]
  v7["점유 실패 후 -EACCES"]
  v8["구성 생성과 검증"]
  v9["구성 적용 호출"]
  v10["구성 거절"]
  v11["캡처 시작"]
  v12["요청 제출"]
  v1 -->|"0 반환"| v2
  v2 -->|"id 없음: nullptr"| v3
  v2 -->|"id 있음: Camera 반환"| v4
  v4 -->|"연결 해제: -ENODEV, 이후 <br/>호출도 -ENODEV"| v5
  v4 -->|"이미 획득한 상태: -EBUSY, <br/>상태 유지"| v6
  v4 -->|"파이프라인 점유 실패: <br/>-EBUSY, Available 유지"| v7
  v4 -->|"점유 성공: 0 반환, Acquired"| v8
  v6 -->|"Acquired 또는 <br/>Configured이면 이어 갈 수 <br/>있음"| v8
  v8 -->|"Valid 또는 제자리 보정된 <br/>Adjusted"| v9
  v9 -->|"내부 재검증이 Valid 아님: <br/>-EINVAL"| v10
  v9 -->|"0 반환: Configured"| v11
  v11 -->|"0 반환: Running"| v12
```

호출을 순서대로 부르면 끝까지 성공하거나 단계마다 같은 종류의 오류가 나오리라 예상하기 쉽지만, 조회 단계는 오류 코드 없이 nullptr로 끝납니다. 이 분기에서는 호출할 Camera가 없으므로 이후 반환값 자체가 존재하지 않아서, 호출자가 get() 직후 nullptr을 직접 확인해야 합니다. acquire()의 -EBUSY는 두 곳에서 나오고 이후 결과가 다릅니다. 상태 검사가 거절한 Camera는 기존 상태를 유지하므로 Acquired나 Configured라면 configure()로 이어 갈 수 있고, 파이프라인 점유가 실패한 Camera는 Available에 남아 configure()와 start()가 -EACCES를 돌려줍니다. 연결이 끊긴 Camera는 어느 단계에서든 -ENODEV가 우선합니다. 구성 단계에서는 호출자가 validate()로 Valid, Adjusted, Invalid를 확인한 뒤에도 configure()가 내부에서 validate()를 다시 호출하고, Valid가 아니면 Adjusted도 -EINVAL로 거절합니다. 구성이 제자리에서 보정되었다면 재검증이 통과할 수 있지만, validate() 뒤에 구성을 다시 바꾸면 거절될 수 있습니다. 마지막 요청 제출이 0을 돌려줘도 촬영이 끝난 것은 아니며, 이 호출은 촬영 완료를 기다리지 않습니다.

## 관리자 시작과 id 조회

start()는 초기화에 실패하면 -ENODEV를 돌려주고, get()은 id가 없으면 오류 코드 대신 nullptr을 돌려줍니다.

```mermaid
flowchart TB
  v1["스레드 시작"]
  v2["초기화 실행"]
  v3["열거자 생성과 열거"]
  v4["-ENODEV 반환"]
  v5["0 반환"]
  v6["id 조회"]
  v7["nullptr 반환"]
  v8["Camera 반환"]
  v9["이후 호출 대상 없음"]
  v10["점유 획득 진행"]
  v1 -->|"초기화 완료까지 대기"| v2
  v2 -->|"init 호출"| v3
  v3 -->|"열거자 없음 또는 열거 실패: <br/>스레드 종료 후 반환"| v4
  v3 -->|"둘 다 통과"| v5
  v5 -->|"get 호출"| v6
  v6 -->|"id 없음"| v7
  v6 -->|"id 일치"| v8
  v7 -->|"호출자가 nullptr 확인"| v9
  v8 -->|"nullptr 아님"| v10
```

id가 없는 분기에서 get()이 nullptr을 돌려주면 acquire() 이후에는 호출할 대상이 없으므로, 이 분기에는 뒤 단계 반환값 자체가 존재하지 않습니다. acquire()는 첫 줄에서 \_d()로 멤버에 접근하고 nullptr 검사가 없으므로, nullptr로 호출하는 경로는 이 코드가 반환값을 정의하지 않은 동작입니다. 따라서 호출자가 get() 직후 nullptr을 직접 확인해야 합니다. 카메라가 하나도 없을 때 start()가 0을 돌려주는지는 발췌에 없어 확인하지 못했습니다.

## 점유 획득의 두 거절 경로

acquire()의 -EBUSY는 상태 검사 거절과 파이프라인 점유 실패에서 나오고, 앞은 기존 상태를 유지하며 뒤는 Available에 남아 이후 반환값이 서로 다릅니다.

```mermaid
flowchart TB
  v1["연결 해제 검사"]
  v2["상태 검사"]
  v3["파이프라인 점유 요청"]
  v4["-ENODEV 반환"]
  v5["-EBUSY 반환 기존 상태 유지"]
  v6["-EBUSY 반환 Available 유지"]
  v7["Acquired 전이"]
  v8["0 반환"]
  v1 -->|"연결 해제됨"| v4
  v1 -->|"연결됨"| v2
  v2 -->|"Available 아님: -EACCES를 <br/>-EBUSY로 변환"| v5
  v2 -->|"Available"| v3
  v3 -->|"점유 실패: Info 로그"| v6
  v3 -->|"점유 성공"| v7
  v7 -->|"0 반환"| v8
```

연결이 끊긴 Camera의 -ENODEV는 -EBUSY로 바뀌지 않고 그대로 나오며, 이후 호출도 -ENODEV를 돌려줍니다. 이미 Acquired, Configured, Running인 Camera에서 다시 호출하면 상태 검사가 거절하고 상태를 바꾸지 않습니다. 이때 뒤따르는 호출은 현재 상태에 따라 달라지는데, configure()는 Acquired와 Configured에서 허용되고 start()는 Configured에서만 허용되므로 -EACCES가 보장되지 않습니다. 반면 파이프라인이 점유를 거절하면 상태 변경 호출이 실행되지 않아 Camera가 Available에 남고, 그 뒤 configure()와 start()는 -EACCES를 돌려줍니다. 호출자는 이 경우 acquire() 반환값에서 멈춰야 합니다. 다른 프로세스의 점유가 이 경로에 해당할 수 있지만, 파이프라인 acquire가 false를 돌려주는 원인이 그것뿐인지는 발췌로 확인되지 않습니다. 두 경로는 반환값이 같아서 호출자가 이미 획득했는지 스스로 아는지, 그리고 상태 거절은 Error 로그를 남기고 파이프라인 거절은 Info 로그를 남긴다는 점으로 구별합니다.

## 구성 생성이 nullptr을 돌려주는 조건

generateConfiguration()은 오류 코드 없이 nullptr 하나로 세 가지 거절을 알리고, 상태 검사 범위가 Available부터 Running까지여서 acquire() 없이도 호출할 수 있습니다.

```mermaid
flowchart TB
  v1["연결 해제 검사"]
  v2["역할 수 검사"]
  v3["파이프라인 생성"]
  v4["nullptr 연결 해제"]
  v5["nullptr 역할 초과"]
  v6["nullptr 생성 실패"]
  v7["구성 반환"]
  v1 -->|"연결 해제됨"| v4
  v1 -->|"연결됨"| v2
  v2 -->|"roles 수가 streams 수 초과"| v5
  v2 -->|"초과 아님"| v3
  v3 -->|"파이프라인이 nullptr 반환"| v6
  v3 -->|"구성 반환"| v7
```

상태 검사의 허용 범위는 이름 배열의 순서상 모든 상태를 포함하므로, 상태 불일치로 nullptr이 나오거나 Error 로그가 남는 경로는 없다고 읽힙니다. 다만 열거형 선언이 발췌에 없어 이 판단은 이름 배열 순서에서 추정한 것입니다. 반환값만으로는 세 원인을 구별할 수 없고, 로그로는 파이프라인 실패만 Debug 로그로 가려집니다. 연결 해제와 roles 초과는 로그가 없어서 로그로도 구별되지 않습니다. UVC는 스트림이 하나뿐이라 roles를 둘 이상 넘기면 파이프라인에 닿기 전에 거절되고, roles가 비어 있으면 빈 구성을 돌려줍니다. 빈 구성은 오류가 아닙니다.

## 구성 검증과 적용의 이중 검사

configure()는 호출자가 이미 validate()를 했더라도 내부에서 validate()를 다시 호출하고, Valid가 아니면 Adjusted도 -EINVAL로 거절합니다.

```mermaid
flowchart TB
  v1["호출자 검증"]
  v2["상태 검사"]
  v3["-EACCES 또는 -ENODEV"]
  v4["스트림 연결 지우기"]
  v5["내부 재검증"]
  v6["-EINVAL 반환"]
  v7["파이프라인 적용"]
  v8["파이프라인 오류 반환"]
  v9["스트림 확인"]
  v10["Configured 전이"]
  v11["-EINVAL 반환, 활성 스트림 <br/>비움"]
  v12["0 반환"]
  v1 -->|"구성 전달"| v2
  v2 -->|"Acquired 또는 Configured <br/>아님"| v3
  v2 -->|"상태 통과"| v4
  v4 -->|"모든 항목에 setStream <br/>nullptr"| v5
  v5 -->|"Valid 아님: Adjusted 포함"| v6
  v5 -->|"Valid"| v7
  v7 -->|"0 아닌 값: activeStreams#95;와 <br/>상태 불변"| v8
  v7 -->|"0 반환"| v9
  v9 -->|"stream이 null인 항목 있음"| v11
  v9 -->|"모든 stream 설정됨"| v10
  v10 -->|"0 반환"| v12
```

validate()는 Valid, Adjusted, Invalid를 돌려주고, 호출자가 보정된 구성을 수락할지 다시 시도할지 정합니다. 호출자의 validate()가 Adjusted여도 구성이 제자리에서 보정되었다면 configure() 안의 재검증이 Valid가 되어 통과할 수 있습니다. 다만 validate() 뒤에 호출자가 구성을 다시 바꾸면 Adjusted로 거절될 수 있고, 재검증이 항상 Valid가 되는지는 validate() 구현이 발췌에 없어 확인되지 않습니다. 파이프라인 적용이 실패하면 Camera의 activeStreams\_와 상태는 바뀌지 않지만, 장치가 일부 바뀌었는지는 파이프라인에 달려 있습니다. UVC는 setFormat() 뒤에 결과를 비교하므로 장치 포맷이 이미 바뀐 채 -EINVAL이 나올 수 있고, virtual은 항상 0을 돌려줍니다.

## 캡처 시작과 요청 생성 조건

start()는 정확히 Configured 상태에서만 파이프라인을 시작하고, 파이프라인이 실패하면 Running으로 넘어가지 않습니다.

```mermaid
flowchart TB
  v1["상태 검사"]
  v2["거절 반환"]
  v3["controls 복사 후 보정"]
  v4["파이프라인 시작"]
  v5["오류 반환"]
  v6["Running 전이"]
  v7["0 반환"]
  v1 -->|"Configured 아님: -EACCES <br/>또는 -ENODEV"| v2
  v1 -->|"Configured이고 controls 있음"| v3
  v1 -->|"Configured이고 controls <br/>없음: nullptr 전달"| v4
  v3 -->|"복사본 전달"| v4
  v4 -->|"0 아닌 값: 상태는 <br/>Configured 유지"| v5
  v4 -->|"0 반환"| v6
  v6 -->|"0 반환"| v7
```

점유 획득이 거절된 채 구성을 건너뛰고 start()를 부르면 Available 상태라 -EACCES를 받습니다. UVC는 시작 실패 때 버퍼를 해제하고 오류를 돌려주고, virtual은 항상 0을 돌려줍니다. 실패 뒤 재시도할 수 있는지는 파이프라인별 정리에 달려 있어 Camera 계층만으로는 보장할 수 없습니다. createRequest()는 Configured부터 호출할 수 있어 start() 전에도 요청을 만들 수 있지만, 만든 요청을 제출하려면 Running이어야 합니다.

## 요청 제출의 검사 순서와 0의 의미

queueRequest()는 여섯 가지 검사를 순서대로 통과해야 하며, 0은 요청이 접수되었다는 뜻이지 촬영이 끝났다는 뜻이 아닙니다.

```mermaid
flowchart TB
  v1["상태 검사"]
  v2["소유 카메라 검사"]
  v3["요청 상태 검사"]
  v4["controls 검사"]
  v5["버퍼 존재 검사"]
  v6["스트림 검사"]
  v7["비동기 접수"]
  v8["0 반환"]
  v9["-EACCES 또는 -ENODEV"]
  v10["-EXDEV"]
  v11["-EINVAL"]
  v1 -->|"Running 아님"| v9
  v1 -->|"Running"| v2
  v2 -->|"다른 카메라가 만든 요청"| v10
  v2 -->|"같은 카메라"| v3
  v3 -->|"RequestPending 아님"| v11
  v3 -->|"대기 상태"| v4
  v4 -->|"controls 정보 다름"| v11
  v4 -->|"일치"| v5
  v5 -->|"버퍼 없음"| v11
  v5 -->|"버퍼 있음"| v6
  v6 -->|"활성 스트림 밖 버퍼"| v11
  v6 -->|"모두 활성 스트림"| v7
  v7 -->|"접수 직후 반환"| v8
```

앞선 단계에서 구성 적용이 중간에 실패해 활성 스트림이 비워졌다면 모든 버퍼가 스트림 검사에서 -EINVAL로 거절됩니다. 접수 뒤의 처리 오류는 이 반환값에 나타나지 않고 요청 완료 통지로 전달됩니다. 정확한 비동기 실행 방식은 호출 전달 구현이 발췌에 없어 확인하지 못했습니다.

## 테스트가 확인하는 범위

제공된 테스트는 공개 헤더가 내부 정의를 노출하지 않는지 컴파일 시점에 확인할 뿐 위의 반환값을 하나도 실행하지 않습니다.

이 테스트는 카메라를 열거하지도 Camera 메서드를 호출하지도 않습니다. 따라서 앞에서 정리한 반환값과 상태 유지 규칙은 소스와 주석에서 읽은 내용이고, 실행으로 확인한 관찰값이 아닙니다. 실제 카메라나 virtual 파이프라인으로 같은 호출 순서를 실행해 각 단계의 반환값을 비교하면 이 정리를 검증할 수 있습니다.
