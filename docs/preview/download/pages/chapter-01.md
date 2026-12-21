# 외부 사용자가 처음 호출하는 공개 API 순서와 반환값

초안 · 검토 중

**초안** · 공개 API의 호출 순서와 반환값을 수정한 뒤 독자·기술·설계 자동 검토를 통과했습니다. 사람 검토는 아직 받지 않았습니다. [기존판에서 공개판 입문 보기 ↗](https://ttolsun.github.io/libcamera-sdd/index.html)

## 공개 API 호출 순서와 갈라지는 반환값

외부 애플리케이션은 CameraManager를 시작해 id로 Camera를 얻고, acquire(), 구성 생성과 적용, start(), 요청 생성과 제출 순서로 부릅니다. 이 순서를 id가 없거나 다른 프로세스가 이미 점유한 상태에서 반복하면 조회는 nullptr, acquire()는 -EBUSY를 돌려주고, 뒤따르는 호출은 Camera 상태에 따라 서로 다른 값을 돌려줍니다. 다른 프로세스의 점유는 주석과 로그로 볼 때 파이프라인 점유 실패 경로에 대응하는 것으로 읽힙니다.

```mermaid
flowchart TB
  v1["관리자 시작"]
  v2["카메라 조회"]
  v3["조회 결과 없음"]
  v4["점유 획득 호출"]
  v5["연결 해제 거절"]
  v6["상태 검사 거절"]
  v7["파이프라인 점유 실패"]
  v8["구성 생성과 검증"]
  v9["구성 적용"]
  v10["구성 단계 거절"]
  v11["캡처 시작"]
  v12["요청 제출"]
  v1 -->|"0 반환 후 get 호출"| v2
  v2 -->|"id 없음: nullptr"| v3
  v2 -->|"id 있음: Camera 반환"| v4
  v4 -->|"연결 해제: -ENODEV"| v5
  v4 -->|"이미 획득한 Camera: -EBUSY, <br/>상태 유지"| v6
  v4 -->|"파이프라인 점유 실패: <br/>-EBUSY, Available 유지"| v7
  v4 -->|"점유 성공: 0 반환, Acquired"| v8
  v6 -->|"현재 상태가 허용하면 이어 <br/>갈 수 있음"| v8
  v7 -->|"generateConfiguration만 <br/>구성 반환"| v8
  v7 -->|"configure와 start와 <br/>queueRequest: -EACCES"| v10
  v8 -->|"Acquired 또는 <br/>Configured에서 configure <br/>호출"| v9
  v9 -->|"내부 재검증이 Valid 아님: <br/>-EINVAL"| v10
  v9 -->|"0 반환: Configured 후 start <br/>호출"| v11
  v11 -->|"0 반환: Running 후 <br/>queueRequest 호출"| v12
```

조회가 nullptr을 돌려주면 이후 호출할 Camera가 없으므로 호출자가 get() 직후에 직접 확인해야 합니다. acquire()의 -EBUSY는 상태 검사 거절과 파이프라인 점유 실패 두 곳에서 나옵니다. 이미 획득한 Camera에 다시 부르면 상태 검사가 거절하고 상태를 바꾸지 않으므로 현재 상태가 허용하는 호출은 이어 갈 수 있습니다. 다른 프로세스의 점유로 파이프라인이 거절하면 Camera는 Available에 남고, 그 뒤 generateConfiguration()은 Camera 계층에서 거절되지 않아 구성을 돌려주지만 configure(), start(), queueRequest()는 -EACCES를, createRequest()는 nullptr을, stop()은 0을 돌려줍니다. 연결이 끊긴 Camera에서는 acquire(), configure(), start(), queueRequest()가 -ENODEV를 돌려주고 generateConfiguration()과 createRequest()는 nullptr을 돌려주며, stop()은 Running이 아니면 상태 검사 전에 0을 돌려주므로 -ENODEV로 일반화할 수 없습니다. configure()는 내부에서 validate()를 다시 호출해 Valid가 아니면 Adjusted도 -EINVAL로 거절합니다. createRequest()가 성공하면 호출자가 소유하는 unique_ptr을 받고, queueRequest()의 0은 접수만 뜻합니다. 이 호출은 촬영 완료를 기다리지 않습니다.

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

acquire()의 -EBUSY는 이미 획득한 Camera에 대한 상태 검사 거절과 파이프라인 점유 실패에서 나오며, 다른 프로세스가 획득한 경우는 뒤쪽 경로에 대응하는 것으로 읽힙니다. 앞의 경로는 기존 상태를 유지하고 뒤의 경로는 Available에 남아 이후 반환값이 갈립니다.

```mermaid
flowchart TB
  v1["연결 해제 검사"]
  v2["상태 검사"]
  v3["파이프라인 점유 요청"]
  v4["-ENODEV 반환"]
  v5["상태 거절 -EBUSY"]
  v6["점유 실패 -EBUSY"]
  v7["Acquired 전이"]
  v8["0 반환"]
  v9["점유 실패 뒤 후속 호출"]
  v1 -->|"연결 해제됨"| v4
  v1 -->|"연결됨"| v2
  v2 -->|"Available 아님: -EACCES를 <br/>-EBUSY로 변환, 상태 유지"| v5
  v2 -->|"Available"| v3
  v3 -->|"점유 실패: Info 로그"| v6
  v3 -->|"점유 성공"| v7
  v7 -->|"0 반환"| v8
  v6 -->|"Available 유지"| v9
```

연결이 끊긴 Camera의 -ENODEV는 -EBUSY로 바뀌지 않고 그대로 나옵니다. 같은 Camera에 acquire()를 반복하면 상태 검사가 Error 로그를 남기고 거절하며 상태를 바꾸지 않으므로, 이후 호출 결과는 현재 상태에 따라 달라집니다. acquire() 주석은 같은 프로세스든 다른 프로세스든 이미 획득했으면 -EBUSY를 돌려준다고 설명하고, 파이프라인 거절 로그는 "Pipeline handler in use by another process"이므로 다른 프로세스의 점유는 파이프라인 점유 실패 경로로 읽힙니다. 이 경로는 setState()를 부르지 않아 Camera가 Available에 남고, 그 뒤 generateConfiguration()은 구성을 돌려주지만 configure()와 start()와 queueRequest()는 -EACCES를, createRequest()는 nullptr을 돌려줍니다. 파이프라인 acquire가 false를 돌려주는 다른 원인이 있는지는 발췌로 확인되지 않습니다. 두 -EBUSY는 반환값이 같으므로 호출자는 Error 로그와 Info 로그로 구별하거나 이미 획득했는지를 스스로 추적해야 합니다.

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
  v9 -->|"stream이 null인 항목 있음: <br/>상태 불변"| v11
  v9 -->|"모든 stream 설정됨"| v10
  v10 -->|"0 반환"| v12
```

validate()는 Valid, Adjusted, Invalid를 돌려주고, 호출자가 보정된 구성을 수락할지 다시 시도할지 정합니다. 호출자의 validate()가 Adjusted여도 구성이 제자리에서 보정되었다면 configure() 안의 재검증이 Valid가 되어 통과할 수 있습니다. 다만 validate() 뒤에 호출자가 구성을 다시 바꾸면 Adjusted로 거절될 수 있고, 재검증이 항상 Valid가 되는지는 validate() 구현이 발췌에 없어 확인되지 않습니다. 파이프라인 적용이 실패하면 Camera의 activeStreams\_와 상태는 바뀌지 않지만, 장치가 일부 바뀌었는지는 파이프라인에 달려 있습니다. UVC는 setFormat() 뒤에 결과를 비교하므로 장치 포맷이 이미 바뀐 채 -EINVAL이 나올 수 있고, virtual은 항상 0을 돌려줍니다. 스트림 확인에서 실패해 -EINVAL이 나올 때는 activeStreams\_만 비워지고 Camera 상태는 그대로이므로, Acquired에서 처음 구성하다 실패했다면 Acquired에 남아 start()가 -EACCES로 거절합니다. 이미 Configured였던 Camera를 다시 구성하다 실패한 경우에만 Configured가 유지되어 start()로 이어질 수 있습니다.

## 캡처 시작과 요청 생성 조건

start()는 정확히 Configured 상태에서만 파이프라인을 시작하고, 파이프라인이 실패하면 Running으로 넘어가지 않습니다. createRequest()는 Configured나 Running이 아니면 오류 코드 없이 nullptr을 돌려줍니다.

```mermaid
flowchart TB
  v1["start 상태 검사"]
  v2["start 거절"]
  v3["controls 복사 후 보정"]
  v4["파이프라인 시작"]
  v5["start 오류 반환"]
  v6["Running 전이"]
  v7["start 0 반환"]
  v8["createRequest 상태 검사"]
  v9["nullptr 반환"]
  v10["요청 생성과 등록"]
  v11["unique#95;ptr 반환"]
  v1 -->|"Configured 아님: -EACCES, <br/>연결 해제: -ENODEV"| v2
  v1 -->|"Configured이고 controls 있음"| v3
  v1 -->|"Configured이고 controls <br/>없음: nullptr 전달"| v4
  v3 -->|"복사본 전달"| v4
  v4 -->|"0 아닌 값: Configured 유지"| v5
  v4 -->|"0 반환"| v6
  v6 -->|"0 반환"| v7
  v7 -->|"다음 호출: createRequest, <br/>Configured에서도 호출 가능"| v8
  v8 -->|"범위 밖 또는 연결 해제"| v9
  v8 -->|"Configured부터 Running 범위 <br/>안"| v10
  v10 -->|"소유권을 호출자에게 넘김"| v11
```

점유 획득이 파이프라인에서 거절된 채 구성을 건너뛰고 start()를 부르면 Camera가 Available이므로 -EACCES를 받습니다. 같은 상태에서 createRequest()는 Configured나 Running이 아니므로 nullptr을 돌려주고, 연결이 끊긴 경우도 같은 nullptr이라서 호출자가 직접 확인해야 하며 두 원인은 Error 로그 유무로만 구별됩니다. createRequest()가 성공하면 호출자가 소유하는 unique_ptr을 받고, 요청은 파이프라인 핸들러에 등록됩니다. start() 전에도 요청을 만들 수 있지만 queueRequest()에 넘기려면 Running이어야 합니다. UVC는 시작 실패 때 버퍼를 해제하고 오류를 돌려주고, virtual은 항상 0을 돌려줍니다. 실패 뒤 재시도할 수 있는지는 파이프라인별 정리에 달려 있어 Camera 계층만으로는 보장할 수 없습니다.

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

이미 Configured였던 Camera를 다시 구성하다 스트림 확인에서 실패해 활성 스트림이 비워졌고 그 뒤 start()가 성공해 Running이 되었다면, 모든 버퍼가 스트림 검사에서 -EINVAL로 거절됩니다. Acquired에서 처음 구성하다 실패했다면 상태가 Configured로 바뀌지 않아 start()가 -EACCES로 거절하므로 queueRequest()까지 도달하지 않습니다. 앞의 경로에서 start()가 실제로 성공하는지는 파이프라인 구현에 달려 있어 발췌로 확인하지 못했습니다. 접수 뒤의 처리 오류는 이 반환값에 나타나지 않고 요청 완료 통지로 전달됩니다. 정확한 비동기 실행 방식은 호출 전달 구현이 발췌에 없어 확인하지 못했습니다.

## 테스트가 확인하는 범위

제공된 테스트는 공개 헤더가 내부 정의를 노출하지 않는지 컴파일 시점에 확인할 뿐 위의 반환값을 하나도 실행하지 않습니다.

이 테스트는 카메라를 열거하지도 Camera 메서드를 호출하지도 않습니다. 따라서 앞에서 정리한 반환값과 상태 유지 규칙은 소스와 주석에서 읽은 내용이고, 실행으로 확인한 관찰값이 아닙니다. 실제 카메라나 virtual 파이프라인으로 같은 호출 순서를 실행해 각 단계의 반환값을 비교하면 이 정리를 검증할 수 있습니다.
