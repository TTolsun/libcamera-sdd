# 기존 V4L2 앱의 libcamera 연결

검토용 문서

잘 동작하던 V4L2 촬영 앱을 libcamera 카메라에 붙인다고 생각해 보겠습니다. libcamerify로 실행하면 앱 코드를 그대로 써 볼 수 있습니다. 다만 앱의 호출 방식이 호환 계층의 지원 범위 안에 있어야 합니다.

[앱에서 카메라까지의 연결 경로](https://ttolsun.github.io/libcamera-sdd/index.html#fig-stack) · [원본 fd 하나의 캡처 흐름](#d1-fig-vendors-normal-capture-flow)

## 앱에서 먼저 확인할 호출 지점

`libcamerify`로 앱을 실행하면 호환 계층이 C 라이브러리의 open과 openat 계열 호출을 가로챕니다. 카메라에 연결된 시스템 장치 번호 목록이 `SystemDevices`입니다. 연 노드의 장치 번호가 이 목록에 있어야 해당 카메라에 연결됩니다.

일치하는 카메라가 없으면 실제 장치가 그대로 열리고, libcamerify -d 로그에 No camera found for 메시지와 경로가 남습니다. dup2나 fcntl로 fd를 복제하는 코드는 가로채기 대상이 아니므로 피해야 합니다.

먼저 앱이 장치를 여는 코드를 살펴보고, 연결되지 않았다면 libcamerify -d 로그의 메시지와 경로를 확인하십시오.

지원 대상은 단일 평면 VIDEO_CAPTURE, MMAP 메모리, 스트림 하나입니다. USERPTR, DMABUF 입력, 다중 평면 캡처, 여러 스트림이 필요한 앱은 그대로 연결할 수 없습니다.

QUERYCTRL, G_CTRL, S_CTRL 같은 제어 호출을 포함해 지원 목록에 없는 ioctl은 ENOTTY로 실패합니다. 이런 기능이 꼭 필요하면 libcamera API를 직접 사용하는 구현을 검토하십시오.

앱이 쓰는 ioctl 호출을 아래 지원 목록과 대조하십시오.

meson의 v4l2 옵션이 disabled가 아니면 호환 계층을 빌드합니다. 기본값은 auto이며, 활성화를 명시하려면 -Dv4l2=enabled를 지정합니다.

설치한 뒤에는 libcamerify -d 다음에 앱 실행 명령을 붙여 실행합니다. -d는 호환 계층 로그를 켭니다.

`QUERYCAP`의 driver가 libcamera이면 호환 계층에 연결된 것입니다. 이 결과와 `open` 성공만으로는 카메라 사용권을 얻었는지 판별할 수 없습니다.

촬영을 어디까지 진행했는지에 따라 정리 방법이 달라집니다. `QBUF` 뒤 `STREAMON` 전에 멈췄다면 `STREAMOFF`만으로는 대기 목록이 비지 않습니다. 매핑을 해제하고 count 0의 `REQBUFS`로 버퍼를 해제한 뒤 재구성하십시오.

다른 프로세스가 카메라를 쓰는 상황은 종료해도 되는 별도의 시험 프로세스에서만 확인해 주세요.

로그에 Failed to acquire camera가 있으면 이후 설정 호출을 하지 말고 프로세스를 종료한 뒤 다시 시작해야 합니다. 같은 프로세스에서 닫고 다시 여는 방식은 내부 참조 수가 어긋나 회복 수단이 되지 않습니다.

| 용도 | 지원하는 ioctl, VIDIOC\_ 접두어 생략 |
| --- | --- |
| 장치와 입력 확인 | QUERYCAP, ENUMINPUT, G_INPUT, S_INPUT |
| 우선순위 | G_PRIORITY, S_PRIORITY |
| 포맷 | ENUM_FMT, ENUM_FRAMESIZES, G_FMT, TRY_FMT, `S_FMT` |
| 버퍼 | `REQBUFS`, QUERYBUF, PREPARE_BUF, `QBUF`, `DQBUF`, EXPBUF |
| 스트림과 프레임 간격 | `STREAMON`, `STREAMOFF`, G_PARM, S_PARM |

## 정상 캡처의 호출 순서

앱이 영상 한 장을 받기까지의 순서를 따라가 보겠습니다. 버퍼 설정, 대기, 해제는 처음에 연 원본 fd 하나로 처리하는 것이 안전합니다.

`S_FMT` 뒤에는 돌려받은 포맷과 크기를 다시 읽어야 합니다. 요청한 값이 조정될 수 있기 때문입니다.

`QBUF`는 색인 0부터 차례로 넣습니다. `DQBUF`는 실제 완료된 버퍼를 골라내지 않고 색인을 순서대로 돌려줍니다. 따라서 받은 순서 그대로 같은 색인을 다시 `QBUF`해야 합니다. 영상 처리가 늦게 끝난다는 이유로 반납 순서를 바꾸면 반환 색인과 영상 내용이 어긋날 수 있으므로, 색인과 영상이 맞는지도 시험해 주세요.

### <a id="d1-fig-vendors-normal-capture-flow"></a>원본 fd 하나의 캡처 흐름

```mermaid
flowchart TB
  v1["준비 · 장치와 포맷 설정 · open, QUERYCAP, 포맷과 크기 열거, S_FMT 순으로 호출합니다."]
  v2["버퍼 · MMAP 버퍼 확보 · REQBUFS 뒤 버퍼마다 QUERYBUF와 MMAP을 호출하며 PROT_READ와 MAP_SHARED를 지정합니다."]
  v1 --> v2
  v3["시작 · 버퍼 접수와 시작 · 색인 0부터 QBUF한 뒤 STREAMON을 호출합니다."]
  v2 --> v3
  v4["반복 · 영상 수신과 반납 · poll, DQBUF, 영상 처리, 같은 색인의 QBUF를 반복합니다."]
  v3 --> v4
  v5["종료 · 정지와 자원 해제 · STREAMOFF, 모든 munmap, count 0의 REQBUFS, close 순으로 호출합니다."]
  v4 --> v5
```

## 반환 count와 해제 조건

`REQBUFS`에 네 개를 요청해도 앱의 배열 크기와 반복 횟수는 반환된 `count`로 정합니다. 영상을 다른 처리부에 넘겼다면 그쪽 사용이 끝난 뒤에만 `QBUF`로 다시 넣거나 해제하십시오.

오류가 나면 실패한 호출과 오류 코드를 호환 계층 로그에서 함께 확인합니다. · [파일별 버퍼 제어 권한](https://ttolsun.github.io/libcamera-sdd/v4l2-buffer-request-pool-developers.html#buffer-ownership)

정지 후 재시작과 해상도 변경은 앱의 실제 호출 순서로 각각 시험합니다. 재시작 중 `STREAMON`이 실패하면 반복하지 말고 `STREAMOFF`, 모든 매핑의 `munmap`, count 0의 `REQBUFS` 순으로 반환값을 확인하며 정리합니다. 성공했다면 첫 `DQBUF`의 완료 기록이 이번 회차이고 영상도 B인지 확인합니다. 이전 회차 기록이나 영상 A가 나오면 실패이며, 기록의 출처를 추적할 수 없으면 판정을 보류합니다. 아래 시험에서는 중지 전후를 A와 B로 표시합니다.

정지 전에 앱이 받아 가지 않은 완료 기록이 있으면 버퍼를 다시 할당해도 첫 `DQBUF`에 이전 회차의 결과가 섞일 수 있습니다. 새 `count`가 더 작으면 내부 배열의 범위를 벗어날 위험도 있습니다.

**재시작 시험**에서는 버퍼 수를 그대로 유지합니다. 정지 전에는 표식 A를 촬영합니다. 촬영을 멈춘 사이에 표식을 B로 바꾼 뒤 다시 시작합니다. 앱 로그에 회차와 버퍼 색인을 남기고 첫 영상의 표식을 확인합니다. B가 보이더라도 완료 기록까지 새것인지는 영상만으로 알 수 없습니다.

시험용 호환 계층에 로그를 추가합니다. Request를 제출할 때 회차를 저장합니다. `requestComplete()`에서는 콜백이 실행된 시점의 회차 대신 저장해 둔 회차를 완료 기록에 붙이고, `updateBuffers()`에서 그 기록이 어느 색인에 반영되는지 추적합니다. 첫 `DQBUF`가 돌려준 색인에 반영된 기록의 회차를 현재 회차와 대조합니다. 두 회차가 일치하고 영상에 B가 보이면 통과입니다. 이전 기록이나 A가 확인되면 실패로 기록합니다. 같은 색인이 다시 쓰일 수 있으므로 기록의 출처를 추적할 수 없다면 판정을 보류합니다.

| 상황 | 앱이 할 일 | 확인할 점 |
| --- | --- | --- |
| `REQBUFS` 성공 | 반환 count만큼 QUERYBUF와 MMAP 수행 | 요청한 개수를 그대로 쓰지 않기 |
| 버퍼를 할당하는 `REQBUFS`의 실패 | 같은 카메라를 연 모든 fd에서 버퍼 ioctl과 MMAP을 중단하고 프로세스 재시작 | 닫고 다시 열기로 회복됐다고 보지 않기 |
| `DQBUF`의 `EAGAIN` | 논블로킹 fd라면 poll로 다시 대기 | 블로킹 여부는 open 때의 설정 기준 |
| ERROR 플래그 | 해당 영상을 정상 결과로 쓰지 않기 | `DQBUF` 성공과 영상 정상 여부 구분 |
| EXPBUF fd 전달 | 받는 쪽 사용 종료 뒤 fd를 따로 닫기 | 반환값이 0이어도 fd 값 확인 |
| `STREAMON` 실패 | `STREAMON` 반복 대신 `STREAMOFF`, munmap, count 0의 `REQBUFS` 수행 | 해제 호출의 반환값도 확인 |
| `STREAMON` 전에 `QBUF`만 하고 정지 | 다시 `QBUF`하기 전에 count 0의 `REQBUFS`로 해제하고 다시 구성 | `STREAMOFF`만으로는 대기 목록이 비지 않음 |
| 캡처 중 정지한 뒤 재시작 | `STREAMOFF`, 모든 munmap, count 0의 `REQBUFS`, `S_FMT`, 새 `REQBUFS`, QUERYBUF와 MMAP, `QBUF`, `STREAMON` 순으로 다시 구성 | 정지 직후 바로 `QBUF`하면 취소된 버퍼에서 ENOMEM이 날 수 있으며, 다시 구성해도 이전 완료 기록이 남을 수 있으므로 재시작을 따로 시험 |
| 버퍼 해제, count 0 | `STREAMOFF`와 모든 munmap 뒤에 요청 | 매핑이나 실행 상태가 남으면 `EBUSY` |
| 해상도 변경과 재설정 | `STREAMOFF`, 모든 munmap, count 0의 `REQBUFS`, `S_FMT`, 새 `REQBUFS` 순으로 호출 | `S_FMT`과 count가 0보다 큰 `REQBUFS`는 매핑과 실행 상태를 대신 막아 주지 않음 |

[앱 지원 기능과 연결 경로](https://ttolsun.github.io/libcamera-sdd/index.html#key-features) · [파일별 제어 권한과 공유 풀](https://ttolsun.github.io/libcamera-sdd/v4l2-buffer-request-pool-developers.html)
