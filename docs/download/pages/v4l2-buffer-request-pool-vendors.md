# 기존 V4L2 Application의 libcamera 연결

검토용 문서

잘 동작하던 V4L2 촬영 Application을 libcamera 카메라에 붙인다고 생각해 보겠습니다. libcamerify로 실행하면 Application 코드를 그대로 써 볼 수 있습니다. 다만 Application의 호출 방식이 호환 계층의 지원 범위 안에 있어야 합니다.

<details open>
<summary>이 문서의 용어: V4L2, libcamera, libcamerify, fd 외 25개</summary>

- **V4L2**: Linux에서 프로그램이 카메라 같은 영상 장치를 제어하고 영상 데이터를 주고받을 때 사용하는 Kernel Interface입니다.
- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **libcamerify**: libcamerify는 V4L2 호환 계층을 미리 불러온 상태로 Application을 실행하는 스크립트입니다.
- **fd**: fd는 프로그램이 열어 둔 파일이나 장치를 가리키는 번호입니다.
- **ioctl**: ioctl은 프로그램이 장치에 설정이나 제어 요청을 보낼 때 쓰는 호출입니다.
- **MMAP**: V4L2 Driver가 할당한 Buffer를 사용하는 Memory 방식입니다.
- **Stream**: Stream은 카메라가 영상을 내보내는 출력 하나를 나타내는 Object입니다. Request는 이 출력에 사용할 Buffer와 Control 값을 담는 별도의 작업 단위입니다. 둘의 역할을 구분해 보세요.
- **USERPTR**: USERPTR은 Application이 마련한 Memory를 영상 Buffer로 쓰는 방식이며, 이 호환 계층은 지원하지 않습니다.
- **DMA-BUF**: 장치와 Process가 File Descriptor를 통해 같은 Memory를 공유할 수 있게 하는 Linux Buffer Object입니다. 장치가 만든 Buffer를 내보내는 경우와 이미 있는 DMA-BUF를 가져오는 경우를 구분해 확인하세요.
- **QUERYCTRL**: QUERYCTRL(VIDIOC_QUERYCTRL)은 V4L2에서 Control 정보를 조회하는 ioctl이지만, 이 호환 계층의 지원 목록에는 없어 호환 계층이 연 카메라 fd에 호출하면 ENOTTY로 실패합니다.
- **ENOTTY**: ENOTTY는 호환 계층이 지원하지 않는 ioctl 요청을 받았을 때 반환하는 오류입니다.
- **API**: 프로그램이 다른 Software의 기능을 정해진 방식으로 요청하고 사용할 수 있게 하는 접점입니다.
- **QUERYCAP**: QUERYCAP은 장치의 Driver 이름과 지원 기능을 확인하는 호출입니다.
- **Process**: 실행 중인 프로그램 하나입니다. 같은 프로그램을 두 번 실행하면 Process도 두 개가 됩니다.
- **ENUMINPUT**: 이 호환 계층에서 ENUMINPUT(VIDIOC_ENUMINPUT)은 Index 0인 입력 하나만 카메라 유형(V4L2_INPUT_TYPE_CAMERA)으로, QUERYCAP의 card 값을 이름으로 하여 알려 주며, 그 밖의 Index에는 EINVAL로 실패합니다.
- **Format**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 흘려보낼 수 있습니다.
- **S_FMT**: V4L2에서 영상 Format의 설정을 요청하는 동작이며, 호환 계층은 Format을 확인한 뒤 Camera의 configure()로 적용합니다.
- **Buffer**: 데이터를 담아 두는 Memory 영역입니다. 영상 전체가 항상 하나의 Buffer에 담긴다고 가정하지 말고, 용도와 Format에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.
- **REQBUFS**: REQBUFS는 영상 Buffer를 요청하는 호출이며, 개수를 0으로 지정하면 해제를 요청합니다.
- **QUERYBUF**: QUERYBUF는 Buffer의 길이, 위치 값, 상태를 확인하는 호출입니다.
- **QBUF**: V4L2에서 Buffer를 Queue에 넣도록 요청하는 동작입니다. 호환 계층은 Buffer를 Request에 담아 바로 제출하거나 시작 전까지 보관합니다.
- **DQBUF**: DQBUF는 처리가 끝난 영상 Buffer의 정보를 Application이 돌려받는 호출입니다.
- **EXPBUF**: EXPBUF는 영상 Buffer를 다른 처리부에 넘길 수 있도록 별도의 fd를 요청하는 호출입니다.
- **STREAMON**: V4L2에서 영상 Stream의 시작을 요청하는 동작이며, 호환 계층은 Camera를 시작한 뒤 대기 중인 Request를 제출합니다.
- **STREAMOFF**: STREAMOFF는 영상 Streaming을 멈춰 달라고 요청하는 호출입니다.
- **EAGAIN**: EAGAIN은 논블로킹으로 연 장치에서 DQBUF로 가져올 영상이 아직 없을 때 받을 수 있는 오류입니다.
- **ERROR**: ERROR Flag는 돌려받은 Buffer의 영상에 오류가 있어 정상 결과로 쓰면 안 된다는 표시입니다.
- **ENOMEM**: 필요한 Memory나 Buffer를 확보하지 못했음을 나타내는 오류 코드입니다.
- **EBUSY**: EBUSY는 현재 상태에서 Request를 처리할 수 없을 때 전달되는 오류입니다. Android 카메라 열기 경로에서는 카메라가 Available 상태가 아니거나 PipelineHandler가 카메라 획득에 실패했을 때 아래 계층에서 전달됩니다. V4L2 호환 계층에서는 예를 들어 Buffer 제어 권한이 없는 파일이 QBUF를 호출하거나, 더 높은 우선순위의 파일이 있는 상태에서 S_FMT을 호출하거나, Mapping이나 실행 상태가 남은 채 count 0의 REQBUFS를 호출할 때 받을 수 있습니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

[Application에서 카메라까지의 연결 경로](https://ttolsun.github.io/libcamera-sdd/index.html#fig-stack) · [원본 fd 하나의 Capture 흐름](#d1-fig-vendors-normal-capture-flow)

## Application에서 먼저 확인할 호출 지점

첫 번째로 볼 곳은 Application이 장치를 여는 코드입니다. 호환 계층은 C Library의 open과 openat 계열 호출을 가로챕니다. 연 Node의 장치 번호가 어떤 카메라의 SystemDevices 속성에 들어 있어야 연결됩니다. 일치하는 카메라가 없으면 실제 장치가 그대로 열리고, libcamerify -d 로그에 No camera found for Message와 경로가 남습니다. dup2나 fcntl로 fd를 복제하는 코드는 가로채기 대상이 아니므로 피해야 합니다.

두 번째로 볼 곳은 ioctl 호출입니다. 지원 대상은 단일 평면 VIDEO_CAPTURE, MMAP Memory, Stream 하나입니다. USERPTR, DMABUF 입력, multiplanar Capture, 여러 Stream이 필요한 Application은 그대로 연결할 수 없습니다. Application이 쓰는 ioctl을 아래 지원 목록과 대조해 주세요. QUERYCTRL, G_CTRL, S_CTRL 같은 Control 호출을 포함해 목록에 없는 ioctl은 ENOTTY로 실패합니다. 이런 기능이 꼭 필요하면 libcamera API를 직접 사용하는 구현을 검토해 주세요.

호환 계층은 meson의 v4l2 옵션이 disabled가 아닐 때 빌드됩니다. 기본값은 auto이며, 명시하려면 -Dv4l2=enabled를 지정합니다. 설치한 뒤에는 libcamerify -d 다음에 Application 실행 명령을 붙여 실행합니다. -d는 호환 계층 로그를 켭니다. 실행에 성공했다는 것만으로는 연결을 확인할 수 없습니다. QUERYCAP의 Driver 값이 libcamera인지 확인해 주세요.

open이나 QUERYCAP의 성공은 카메라 획득 성공을 보장하지 않으며, 이 반환값만으로는 Application이 실패를 가려낼 수 없습니다. 다른 Process가 카메라를 쓰는 상황은 종료해도 되는 별도의 시험 Process에서만 확인해 주세요. 로그에 Failed to acquire camera가 있으면 이후 설정 호출을 하지 말고 Process를 종료한 뒤 다시 시작해야 합니다. 같은 Process에서 닫고 다시 여는 방식은 내부 참조 수가 어긋나 회복 수단이 되지 않습니다.

| 용도 | 지원하는 ioctl, VIDIOC\_ 접두어 생략 |
| --- | --- |
| 장치와 입력 확인 | QUERYCAP, ENUMINPUT, G_INPUT, S_INPUT |
| 우선순위 | G_PRIORITY, S_PRIORITY |
| Format | ENUM_FMT, ENUM_FRAMESIZES, G_FMT, TRY_FMT, S_FMT |
| Buffer | REQBUFS, QUERYBUF, PREPARE_BUF, QBUF, DQBUF, EXPBUF |
| Stream과 Frame 간격 | STREAMON, STREAMOFF, G_PARM, S_PARM |

## 정상 Capture의 호출 순서

Application이 영상 한 장을 받기까지의 순서를 따라가 보겠습니다. Buffer 설정, 대기, 해제는 처음에 연 원본 fd 하나로 처리하는 것이 안전합니다.

S_FMT 뒤에는 돌려받은 Format과 크기를 다시 읽어야 합니다. 요청한 값이 조정될 수 있기 때문입니다. QBUF는 색인 0부터 차례로 넣습니다. DQBUF는 실제 완료된 Buffer를 골라내지 않고 색인을 순서대로 돌려줍니다. 따라서 받은 순서 그대로 같은 색인을 다시 QBUF해야 합니다. 영상 처리가 늦게 끝난다는 이유로 반납 순서를 바꾸면 반환 색인과 영상 내용이 어긋날 수 있으므로, 색인과 영상이 맞는지도 시험해 주세요.

### <a id="d1-fig-vendors-normal-capture-flow"></a>원본 fd 하나의 Capture 흐름

```mermaid
flowchart TB
  v1["준비 · 장치와 Format 설정 · open, QUERYCAP, Format과 크기 열거, S_FMT 순으로 호출합니다."]
  v2["Buffer · MMAP Buffer 확보 · REQBUFS 뒤 Buffer마다 QUERYBUF와 MMAP을 호출하며 PROT_READ와 MAP_SHARED를 지정합니다."]
  v1 --> v2
  v3["시작 · Buffer 접수와 시작 · 색인 0부터 QBUF한 뒤 STREAMON을 호출합니다."]
  v2 --> v3
  v4["반복 · 영상 수신과 반납 · poll, DQBUF, 영상 처리, 같은 색인의 QBUF를 반복합니다."]
  v3 --> v4
  v5["종료 · 정지와 자원 해제 · STREAMOFF, 모든 munmap, count 0의 REQBUFS, close 순으로 호출합니다."]
  v4 --> v5
```

## 반환 count와 해제 조건

REQBUFS에 네 개를 요청해도 돌아오는 count는 다를 수 있습니다. Application의 반복문과 배열 크기는 반드시 반환 count를 기준으로 잡아 주세요. 영상 데이터를 Application의 다른 처리부로 넘길 때는 그 사용이 끝난 뒤에 QBUF와 해제를 진행해야 합니다.

오류 코드 하나로 원인을 단정하지 말고 호환 계층 로그를 함께 확인해 주세요. 정지 뒤 다시 시작하는 흐름과 Resolution 변경은 실제 Application의 호출 순서로 따로 시험해야 합니다. 받지 않은 완료가 있는 상태에서 정지하면 Buffer를 다시 할당해도 이전 완료 기록이 남을 수 있습니다. 재시작 뒤 첫 DQBUF가 이전 결과를 반영할 수 있고, 새 count가 더 작으면 내부 배열의 범위를 벗어날 위험이 있습니다.

| 상황 | Application이 할 일 | 확인할 점 |
| --- | --- | --- |
| REQBUFS 성공 | 반환 count만큼 QUERYBUF와 MMAP 수행 | 요청한 개수를 그대로 쓰지 않기 |
| Buffer를 할당하는 REQBUFS의 실패 | 같은 카메라를 연 모든 fd에서 Buffer ioctl과 MMAP을 중단하고 Process 재시작 | 닫고 다시 열기로 회복됐다고 보지 않기 |
| DQBUF의 EAGAIN | 논블로킹 fd라면 poll로 다시 대기 | 블로킹 여부는 open 때의 설정 기준 |
| ERROR Flag | 해당 영상을 정상 결과로 쓰지 않기 | DQBUF 성공과 영상 정상 여부 구분 |
| EXPBUF fd 전달 | 받는 쪽 사용 종료 뒤 fd를 따로 닫기 | 반환값이 0이어도 fd 값 확인 |
| STREAMON 실패 | STREAMON 반복 대신 STREAMOFF, munmap, count 0의 REQBUFS 수행 | 해제 호출의 반환값도 확인 |
| STREAMON 전에 QBUF만 하고 정지 | 다시 QBUF하기 전에 count 0의 REQBUFS로 해제하고 다시 구성 | STREAMOFF만으로는 대기 목록이 비지 않음 |
| Capture 중 정지한 뒤 재시작 | STREAMOFF, 모든 munmap, count 0의 REQBUFS, S_FMT, 새 REQBUFS, QUERYBUF와 MMAP, QBUF, STREAMON 순으로 다시 구성 | 정지 직후 바로 QBUF하면 취소된 Buffer에서 ENOMEM이 날 수 있으며, 다시 구성해도 이전 완료 기록이 남을 수 있으므로 재시작을 따로 시험 |
| Buffer 해제, count 0 | STREAMOFF와 모든 munmap 뒤에 요청 | Mapping이나 실행 상태가 남으면 EBUSY |
| Resolution 변경과 재설정 | STREAMOFF, 모든 munmap, count 0의 REQBUFS, S_FMT, 새 REQBUFS 순으로 호출 | S_FMT과 count가 0보다 큰 REQBUFS는 Mapping과 실행 상태를 대신 막아 주지 않음 |

[Application 지원 기능과 연결 경로](https://ttolsun.github.io/libcamera-sdd/index.html#key-features) · [파일별 제어 권한과 공유 풀](https://ttolsun.github.io/libcamera-sdd/v4l2-buffer-request-pool-developers.html)
