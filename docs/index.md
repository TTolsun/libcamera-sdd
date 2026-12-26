# 문서 안내

libcamera는 Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 오픈 소스 라이브러리입니다. 이 문서를 읽으면 카메라 장치의 도입과 지원 여부를 판단하는 기준을 확인하거나, 코드를 따라가며 문제의 원인을 좁힐 수 있습니다.

## 하드웨어 추상화와 지원 조건 {#product-overview}

구조가 복잡한 카메라는 여러 하드웨어를 함께 제어해야 영상을 얻을 수 있습니다. 예를 들어 센서는 빛을 받아 영상 데이터를 내보내고, 수신부는 센서가 보낸 신호를 해석합니다. `ISP`는 센서의 원본 데이터를 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.

이러한 하드웨어의 구성은 장치마다 달라서 장치에 맞춘 처리가 필요한 경우가 많습니다. libcamera의 설계 목적은 하드웨어의 차이를 감추고, 카메라를 쓰는 프로그램에 일관된 사용 방법을 제공하는 것입니다. 이 페이지에서는 그런 프로그램을 앱이라고 부릅니다.

예를 들어 영상 한 장을 받으려는 앱은 다음 순서를 따릅니다.

1. libcamera에 카메라 목록을 요청해서 받습니다.
2. 카메라 하나를 골라 사용권을 얻습니다. 이 단계를 획득이라고 합니다.
3. 받을 영상의 설정을 정하고 촬영을 요청합니다.
4. 요청한 영상 한 장이 처리를 마치고 돌아오면 받습니다. 이 상태를 프레임 하나가 완료되었다고 합니다.

다만 모든 장치를 지원한다는 뜻은 아닙니다. 지원 여부는 장치별 조건에 따라 달라집니다. 예를 들면 다음 조건이 있습니다.

- 커널 드라이버: 운영체제의 중심 부분에서 하드웨어를 움직이는 코드입니다.
- pipeline handler: libcamera 안에서 장치 종류마다 다른 처리를 맡는 코드이며, 줄여서 handler라고 합니다.
- 빌드 구성: 소스 코드를 실행 파일과 라이브러리로 만드는 과정인 빌드에서 정한 설정입니다.

## 앱 지원 기능과 연결 경로 {#key-features}

libcamera를 쓰는 앱에는 다음과 같은 기능이 제공됩니다.

- 시스템에 있는 카메라를 확인합니다. 커널 장치가 지원하면 카메라가 연결되거나 분리될 때 알림도 받습니다.
- 카메라 한 대를 한 번에 한 프로세스, 즉 실행 중인 프로그램 하나만 사용합니다.
- 카메라 한 대에서 시스템이 허용하는 범위 안의 여러 영상 출력을 동시에 받습니다. 이 출력 하나를 스트림이라고 합니다.
- 영상 한 장마다 촬영 설정값을 지정합니다. 적용할 수 있는 정도는 하드웨어와 그 아래 소프트웨어의 능력에 따라 다릅니다.
- 카메라가 어떤 기능을 지원하는지 조회합니다.
- `3A` 알고리즘을 사용합니다. `3A`는 자동 노출, 자동 화이트 밸런스, 자동 초점을 말합니다.

libcamera를 직접 호출하지 않고 연결하는 경로도 있습니다.

- `GStreamer`: 영상을 받아 전송하는 것과 같은 처리를 연결해 구성하는 프레임워크에서 사용합니다.
- `V4L2` 호환 계층: Linux의 영상 장치용 커널 인터페이스인 `V4L2`를 쓰던 기존 앱에서 사용합니다.
- `Android Camera HAL`: Android의 시스템 코드와 카메라 구현 사이를 잇는 계층에서 사용합니다.

위의 내용은 프로젝트가 밝힌 의도와 범위입니다. 가능한 스트림 조합과 설정 항목은 장치마다 확인해야 합니다.

## 카메라 관리·장치 처리·영상 알고리즘의 분담 {#architecture}

libcamera는 카메라 관리, 장치별 처리, 영상 알고리즘의 책임을 나눕니다. 장치마다 다른 부분을 공통 부분과 분리하려는 구조입니다.

각 부분은 다음과 같이 이어집니다.

1. `CameraManager`는 앱이 libcamera를 처음 사용하는 창구입니다. 카메라 목록을 관리하며, 커널 장치가 지원하면 연결과 분리를 알립니다.
2. `pipeline handler`는 자신이 맡을 장치를 찾고, 그 장치를 카메라로 구성합니다. 맡을 장치를 찾는 일을 매칭이라고 합니다.
3. 앱은 목록에서 고른 `Camera`를 통해 획득, 설정, 촬영을 요청합니다. `Camera`는 카메라 한 대를 나타내며, 앱이 기능을 요청하는 접점인 API를 제공합니다.
4. 영상 데이터가 여러 하드웨어를 거쳐 처리되는 경로를 파이프라인이라고 합니다. `pipeline handler`는 이 경로를 설정하고 실행합니다.
5. 필요한 플랫폼에서는 `IPA`가 `3A` 등의 알고리즘으로 `ISP`를 제어합니다. `IPA`는 화질 설정값을 계산하는 영상 처리 알고리즘 모듈이고, 플랫폼은 칩, 보드, 드라이버를 묶어 가리키는 말입니다.

모든 요청이 위의 구성 요소를 전부 거치는 것은 아닙니다. 특히 `IPA`는 컴퓨터의 중앙 처리 장치인 CPU가 `ISP`를 제어하는 플랫폼에만 필요합니다. `ISP`가 내장된 센서는 `IPA` 모듈로 제어하지 않습니다.

### 카메라 제어와 영상 데이터의 전체 구조 {#fig-architecture}

첫 프레임이 오지 않으면 앱과 카메라 하드웨어 사이의 어느 구간에서 멈췄는지 좁혀야 합니다. 아래 그림은 명령이 전달되는 제어 경로와 영상이 버퍼에 담기는 데이터 결과를 구분해 보여 줍니다.

~~~mermaid
flowchart TB
  v1["앱"]
  v2["CameraManager"]
  v3["Camera"]
  v4["Pipeline Handler"]
  v5["IPA"]
  v6["V4L2 드라이버"]
  v7["카메라 하드웨어"]
  v8["FrameBuffer"]
  v1 -->|"목록 조회"| v2
  v1 -->|"설정과 촬영"| v3
  v3 -->|"처리 위임"| v4
  v4 -->|"필요 시 연동"| v5
  v4 -->|"V4L2 제어"| v6
  v6 -->|"장치 구동"| v7
  v7 -->|"캡처 결과"| v8
~~~

앱은 라이브러리의 공개 API까지만 사용하며, 장치마다 다른 처리는 라이브러리 안의 Pipeline Handler가 맡고 그 아래의 장치 제어는 커널이 담당합니다. IPA는 호스트 CPU가 제어하는 ISP(영상 처리 장치)가 있을 때만 필요하므로, IPA 동작이 없다는 사실만으로 고장이라고 판단하면 안 됩니다. 첫 진입점인 CameraManager에서 카메라 조회를 확인한 다음, Camera의 획득과 설정, 버퍼 제출을 차례로 확인합니다. 모든 내용을 순서대로 읽기보다는 진행이 멈춘 구간에 해당하는 부분만 골라 읽으면 됩니다.

### UVC의 한 프레임 요청과 완료 {#fig-frame}

UVC(USB Video Class)는 USB 카메라 같은 영상 장치를 위한 표준 규격입니다. 여기서는 실행 중인 UVC 카메라의 단일 스트림에 앱이 펜스 없는 버퍼 한 개를 담은 촬영 요청인 Request를 보내는 정상 사례를 따라갑니다. 첫 프레임이 오지 않을 때는 요청 접수, 장치 제출, 버퍼 회수, 요청 완료를 서로 다른 확인 지점으로 보아야 합니다.

~~~mermaid
flowchart TB
  v1["앱"]
  v2["Request"]
  v3["Camera"]
  v4["Pipeline Handler"]
  v5["V4L2 드라이버"]
  v6["카메라 하드웨어"]
  v7["FrameBuffer"]
  v1 -->|"버퍼를 담아 구성"| v2
  v1 -->|"요청 큐 등록"| v3
  v3 -->|"비동기 처리 전달"| v4
  v4 -->|"버퍼 제출"| v5
  v6 -->|"캡처 영상이 담김"| v7
  v5 -->|"dequeue 뒤 준비 통지"| v4
  v4 -->|"요청 완료 처리"| v3
  v3 -->|"완료 신호 전달"| v1
~~~

queueRequest의 0 반환은 비동기 처리를 넘겼다는 뜻이며, 장치 제출이나 캡처 성공을 뜻하지 않습니다. 버퍼 완료 신호인 bufferCompleted와 요청 완료 신호인 requestCompleted는 서로 다르며, 앱은 통지를 받아도 Request의 상태와 FrameBuffer의 메타데이터 상태에서 취소나 오류 여부를 확인해야 합니다.

통지가 없으면 요청 준비와 버퍼 제출을 확인한 다음, V4L2VideoDevice가 처리된 버퍼를 dequeue로 돌려받았는지 확인합니다. 이어서 V4L2VideoDevice가 그 버퍼를 bufferReady 신호로 UVC의 Pipeline Handler에 중계했는지 확인합니다. 완료한 Request를 다시 제출하려면 Pending 상태와 사용할 버퍼를 다시 갖추어야 합니다.

아래 표에서 영역에 맞는 장을 찾을 수 있습니다.

| 구성 요소 | For Vendors | For Developers |
| --- | --- | --- |
| CameraManager | [지원 첫 점검](first-camera-check-vendors.md) | [카메라 목록과 획득](first-camera-check-developers.md) |
| Pipeline Handler | [공급사 handler 도입](pipeline-factory-handler-lifetime-vendors.md) | [handler 매칭과 점유](pipeline-factory-handler-lifetime-developers.md) |
| CameraManager | [외장 카메라 알림·열기](hotplug-exclusive-access-vendors.md) | [카메라 알림·열기](hotplug-exclusive-access-developers.md) |
| Camera | [동시 스트림 조합](stream-candidates-pipeline-limits-vendors.md) | [스트림 후보 생성·검증](stream-candidates-pipeline-limits-developers.md) |
| 카메라 하드웨어 | [새 센서 도입 조건](sensor-configuration-validation-vendors.md) | [센서 형식 선택·적용](sensor-configuration-validation-developers.md) |
| V4L2 드라이버 | [경로 설정과 재시도](media-links-format-negotiation-vendors.md) | [링크 활성화·형식 전파](media-links-format-negotiation-developers.md) |
| FrameBuffer | [dmabuf 공급과 회수](buffer-planes-import-vendors.md) | [버퍼 처리](buffer-planes-import-developers.md) |
| FrameBuffer | [펜스 책임 분담](fence-ownership-vendors.md) | [Fence 소유권과 회수](fence-ownership-developers.md) |

## 설치와 첫 프레임 확인 {#first-steps}

터미널에서 명령을 실행할 줄 알면 따라 할 수 있습니다. 아래 순서는 Debian/Ubuntu를 기준으로 합니다.

1. 다음 패키지를 설치합니다.
   - 컴파일러: `g++` 또는 `clang`
   - 빌드 도구: `meson`(1.0.1 이상), `ninja-build`, `pkg-config`
   - libcamera에 필요한 패키지: `libyaml-dev`, `python3-yaml`, `python3-ply`, `python3-jinja2`
   - 시험 프로그램 `cam`에 필요한 패키지: `libevent-dev`
2. `git clone`으로 https://gitlab.freedesktop.org/camera/libcamera.git 저장소를 받고, 받은 `libcamera` 폴더로 이동합니다.
3. 빌드를 설정합니다.

```bash
meson setup build
```

4. 빌드하고 설치합니다.

```bash
ninja -C build install
```

5. 카메라 목록을 확인합니다. `cam`은 libcamera를 시험하는 명령행 프로그램입니다.

```bash
cam -l
```

`Available cameras:`만 나오고 항목이 없을 수 있습니다. 이 출력만으로는 원인이나 미지원 여부를 확정할 수 없습니다.

첫 성공은 다음 세 가지를 차례로 확인해 기록한 상태를 기준으로 삼습니다. 단계를 나누면 어디까지 되었는지 구분할 수 있습니다.

1. `cam -l`의 출력에 카메라 항목이 보입니다.
2. 그 카메라의 획득이 성공합니다.
3. 프레임 1개가 완료됩니다.

[획득과 프레임 완료의 상세 확인 방법](first-camera-check-vendors.md#first-success-boundaries)

## 고객사용 도입·지원 판단 {#vendor-path}

장치의 도입이나 지원 여부를 판단하려면 아래의 고객사용 장을 읽으시면 됩니다. 고객사용 장은 판단 조건과 실패했을 때의 대처를 중심으로 다룹니다. 같은 주제의 개발자용 장은 코드의 실행 순서와 실패 원인을 추적합니다.

도입 후보 장치가 있다면, 그 장치가 지원 범위의 어디에 속하는지 먼저 분류해야 합니다. 그래서 후보 장치가 있는 담당자는 아래 목록에서 [카메라 목록과 지원 범위를 다루는 장](first-camera-check-vendors.md)을 먼저 읽으시면 됩니다.

- [카메라 목록이 비어 있어 지원 여부를 알 수 없을 때](first-camera-check-vendors.md): 지원 범위를 분류하고 첫 성공의 조건을 판단할 수 있습니다. 관찰한 결과에 따라 다음에 할 행동도 정할 수 있습니다.
- [공급사가 만든 handler를 도입하려 할 때](pipeline-factory-handler-lifetime-vendors.md): 도입의 성공 조건과 장치가 인식되지 않을 때의 확인 사항을 판단할 수 있습니다. 장치가 반환되는 시점도 판단할 수 있습니다.
- [외장 카메라의 제공 여부를 정하려 할 때](hotplug-exclusive-access-vendors.md): Android에서의 외장·내장 분류와 동시 사용 범위를 판단할 수 있습니다. 카메라 알림을 받은 뒤 열기에 실패할 때의 대처도 확인할 수 있습니다.
- [원본 영상과 화면 표시용 영상을 함께 받아야 할 때](stream-candidates-pipeline-limits-vendors.md): 대상 보드가 이 조합을 지원하는지와 적용을 중단할 조건을 판단할 수 있습니다. 센서의 원본 데이터는 Raw라고 합니다.
- [새 보드에 새 센서를 도입하려 할 때](sensor-configuration-validation-vendors.md): 영상 출력 외에 더 받아야 하는 자료를 판단할 수 있습니다. 도입을 결정하기 전에 남은 확인 항목도 판단할 수 있습니다.
- [센서에서 영상 입력 장치까지의 경로 설정이 실패할 때](media-links-format-negotiation-vendors.md): 설정 결과를 정상으로 볼 조건과 재시도 전의 확인 사항을 판단할 수 있습니다. 시험 결과를 믿을 수 있는 범위도 판단할 수 있습니다.
- [첫 프레임이 오지 않는 상황에 대비해 인수 조건을 정할 때](buffer-planes-import-vendors.md): USB 웹캠 같은 영상 장치의 통신 표준인 UVC를 쓰는 카메라가 대상입니다. 영상 한 장을 담는 메모리인 버퍼의 인수 조건과 실패 뒤의 회수 책임, 공급사에 요청할 실제 값을 판단할 수 있습니다.
- [영상 메모리를 써도 된다는 신호가 제때 오지 않을 때](fence-ownership-vendors.md): 이 준비 신호인 펜스(fence)를 누가 정리해야 하는지와, 시간 초과로 촬영 요청이 취소된 뒤에 영상 메모리를 다시 사용할 수 있는 조건을 판단할 수 있습니다.

## 개발자용 실행 흐름·실패 추적 {#developer-path}

코드를 따라가며 원인을 좁히려면 아래의 개발자용 장을 읽으시면 됩니다.

- [카메라 목록이 비거나 획득이 실패할 때](first-camera-check-developers.md): 목록이 만들어지고 카메라의 사용권을 얻는 순서를 추적할 수 있습니다. 사용권을 반환할 책임이 어디에 있는지도 확인할 수 있습니다.
- [handler가 장치를 찾고 사용하는 과정을 알아야 할 때](pipeline-factory-handler-lifetime-developers.md): handler의 등록과 생성부터 장치를 차지해 쓰다가 반환하기까지를 추적할 수 있습니다. 카메라의 식별 이름인 ID가 중복될 때의 처리도 확인할 수 있습니다.
- [Android에서 외장 카메라의 알림이나 열기에 문제가 있을 때](hotplug-exclusive-access-developers.md): 카메라의 등록, 알림, 열기, 제거 순서를 추적할 수 있습니다. 실패한 뒤의 상태와 동시 실행의 위험도 확인할 수 있습니다.
- [요청한 영상 출력의 설정이나 배정이 실패할 때](stream-candidates-pipeline-limits-developers.md): 설정 후보를 생성하고 검증하는 순서와 하드웨어별 출력 배정 규칙을 추적할 수 있습니다. 촬영 요청의 처리 순서도 확인할 수 있습니다.
- [센서에 영상의 크기와 데이터 표현 방식을 적용하지 못할 때](sensor-configuration-validation-developers.md): 플랫폼별 선택·적용 순서와 실패 뒤에 남는 상태를 추적할 수 있습니다. 새 센서의 요구사항도 확인할 수 있습니다.
- [장치 사이의 연결을 켠 뒤 형식 설정이 실패할 때](media-links-format-negotiation-developers.md): 데이터 경로를 찾고 연결을 켠 뒤 형식을 맞추는 호출 순서를 추적할 수 있습니다. 형식은 영상의 크기와 데이터 표현 방식이며, 실패한 뒤에 남는 상태도 확인할 수 있습니다.
- [UVC 카메라의 버퍼 처리가 실패할 때](buffer-planes-import-developers.md): 영상을 담을 메모리를 마련해 장치에 맡기고 돌려받는 호출 순서를 추적할 수 있습니다. 단계별 실패 원인과 실패한 뒤에 남는 상태도 확인할 수 있습니다.
- [영상 메모리의 등록이 거절되거나 준비 신호를 기다리던 촬영 요청이 취소될 때](fence-ownership-developers.md): 앞선 작업이 메모리 사용을 끝냈음을 알리는 펜스(fence)의 등록, 대기, 회수 순서를 추적하고 결과별로 누가 정리해야 하는지 확인할 수 있습니다.

## 기준 버전과 확인 한계 {#document-basis}

이 문서는 공개 libcamera v0.8.0, 커밋 `9b18b442`를 기준으로 설명합니다. AI가 생성한 비공식 SDD, 즉 소프트웨어의 구조와 동작을 정리한 설계 문서입니다. 실제 장치의 지원 여부와 동작은 적용할 제품에서 확인해야 합니다.
