# libcamera 한눈에 보기

정본 · 사람 검토 대기

같은 앱에서 노트북의 USB 카메라와 보드에 연결한 이미지 센서를 쓴다고 해 보자. 앱이 원하는 것은 미리보기 영상 한 줄기다. 하지만 보드에서는 센서가 내보낼 형식을 정하고, 영상 처리 장치까지 이어진 링크도 열어야 한다. 앱이 이 과정을 모두 직접 다루면 장치가 바뀔 때마다 앱도 달라진다.

libcamera는 Linux 카메라 장치를 공통 API로 다루는 오픈 소스 라이브러리다. 앱은 원하는 영상의 용도를 밝히고, 장치별 파이프라인 핸들러가 그 용도를 실제 하드웨어 설정으로 옮긴다. 덕분에 앱은 같은 순서로 카메라를 열고 구성을 요청할 수 있다. 어떤 해상도와 출력 조합까지 가능한지는 장치마다 다르다.

### 고객사 · 제품 기획

장치 지원과 동시 출력 조건을 확인합니다.

[도입 검토 항목 보기 →](#d1-section-3)

### 신입 개발자

미리보기 요청 하나를 코드에서 따라갑니다.

[첫 미리보기 따라가기 →](#d1-section-4)

## 전체 아키텍처

앱에서 보는 Camera 하나가 보드 위의 장치 하나와 꼭 일치하지는 않는다. 센서와 영상 신호 처리기(ISP)가 따로 있어도 앱에는 카메라 하나로 보일 수 있다. 이들을 한데 묶어 앱에 등록하는 주체가 PipelineHandler다.

화살표는 제어를 요청하는 방향이다. 영상 데이터가 지나가는 경로나 함수 호출 순서를 나타내지는 않는다. 오른쪽 IPA는 파이프라인에 따라 사용하는 영상 처리 알고리즘 모듈이다.

```mermaid
flowchart TB
  A["카메라 앱"] --> C["공통 API<br/>CameraManager · Camera"]
  G["GStreamer 앱"] --> S["libcamerasrc"]
  S --> C
  C --> P["PipelineHandler<br/>장치별 선택과 구성"]
  P <-->|통계와 제어값| I["IPA<br/>영상 처리 알고리즘"]
  P --> V["Media Controller · V4L2<br/>링크와 형식 설정"]
  V --> K["Linux 커널 드라이버<br/>센서 · ISP · 캡처 장치"]
```

**앱과 공통 API.** CameraManager는 사용 가능한 카메라 목록을 제공한다. 앱이 하나를 선택한 뒤에는 Camera가 구성과 촬영의 창구가 된다. GStreamer 앱은 파이프라인에 libcamerasrc를 넣어 이 API에 접근한다.

**장치별 구현.** PipelineHandler는 지원하는 장치를 찾아 카메라를 등록한다. 구성 단계에서는 어떤 출력들이 함께 가능한지 판단하고 장치에 설정을 적용한다. IPA를 쓰는 파이프라인에서는 통계를 바탕으로 노출 같은 제어값을 정하는 일을 알고리즘 모듈과 나눈다.

**커널과의 경계.** Media Controller로 어떤 장치들이 연결되는지 파악하고 링크를 관리한다. V4L2 인터페이스로 영상 형식 등을 설정한다. 링크가 열려 있어도 양쪽에서 기대하는 형식이 어긋날 수 있다. [형식 전파](https://ttolsun.github.io/libcamera-sdd/chapter-07.html)에서 두 조건을 따로 확인하는 이유를 볼 수 있다.

## 핵심 동작 흐름

앱이 미리보기를 요청하면 먼저 원하는 출력이 가능한지 확인한다. 검증 과정에서 크기나 형식이 바뀌었다면 앱이 조정된 값을 수용할지 결정한다. 설정을 적용하는 단계에서도 오류가 생길 수 있다.

```mermaid
flowchart TB
  A["Camera 획득 성공"] --> B["Viewfinder 기본 구성 생성"]
  B -->|구성 반환| C["원하는 크기 지정 후 validate"]
  C -->|Invalid| D["요구 조건 다시 검토"]
  C -->|Adjusted| E["변경된 크기와 형식 확인"]
  E -->|수용 불가| D
  E -->|수용| F["configure 호출"]
  C -->|Valid| F
  F -->|성공| G["버퍼 준비 단계로 이동"]
  F -->|실패| H["반환값과 장치 설정 확인"]
```

## <a id="d1-section-3"></a>고객사의 도입 검토

예를 들어 제품에 미리보기와 녹화가 동시에 필요하다면, 두 기능을 각각 지원한다는 사실만으로는 부족하다. 두 출력을 **하나의 구성으로 함께** 요청해야 한다. 아래 세 단계를 나눠 보면 어느 팀이 무엇을 확인할지 분명해진다.

| 검토 항목 | 확인할 결과 | 관련 장 |
| --- | --- | --- |
| 장치 지원 | 대상 보드에서 카메라가 등록되고 앱이 열 수 있는가 | [장치 검색](https://ttolsun.github.io/libcamera-sdd/chapter-01.html) · [등록과 수명](https://ttolsun.github.io/libcamera-sdd/chapter-02.html) |
| 동시 출력 | 두 스트림을 요청했을 때 개수와 크기, 픽셀 형식이 제품 요구와 맞는가 | [스트림 제한](https://ttolsun.github.io/libcamera-sdd/chapter-04.html) · [센서 설정](https://ttolsun.github.io/libcamera-sdd/chapter-05.html) |
| 앱 연동 | GStreamer에서 실행 중 출력 조건을 바꿔도 원하는 영상이 계속 전달되는가 | [재협상](https://ttolsun.github.io/libcamera-sdd/chapter-06.html) · [링크와 형식](https://ttolsun.github.io/libcamera-sdd/chapter-07.html) |

공통 API를 쓰면 장치별 설정 코드를 앱 밖에 둘 수 있다. 제품 도입을 결정할 때는 보드에서 반환된 구성과 실제 출력도 함께 기록하자. 여기까지의 소스 분석만으로 프레임 속도나 화질, 특정 보드의 지원 여부를 보증할 수는 없다.

## <a id="d1-section-4"></a>신입 개발자의 첫 실행

앱에서 미리보기 크기를 1920 × 1080으로 요청했다고 가정하자. 디버거에서 처음 살펴볼 값은 요청 직후의 크기와 검증을 마친 뒤의 크기다.

1. CameraManager를 시작하고 카메라 목록을 확인한다. 목록이 비어 있으면 [장치 검색과 획득](https://ttolsun.github.io/libcamera-sdd/chapter-01.html)과 [팩토리와 핸들러 수명](https://ttolsun.github.io/libcamera-sdd/chapter-02.html)에서 장치가 선택되고 등록되는 조건을 찾는다. 연결을 해제했다가 다시 꽂는 경우는 [외부 카메라와 버퍼 소유권](https://ttolsun.github.io/libcamera-sdd/chapter-03.html)으로 이어진다.
2. 카메라를 획득하고 Viewfinder 역할로 기본 구성을 만든다. 원하는 크기를 적은 뒤 validate()를 호출한다. [스트림 후보와 제한](https://ttolsun.github.io/libcamera-sdd/chapter-04.html)에서 스트림 후보가 어떻게 좁혀지는지 살펴본다.
3. 결과가 Adjusted라면 바뀐 값을 다시 읽는다. 예를 들어 1280 × 720으로 조정됐다면 앱이 그 크기를 허용하는지 결정해야 한다. Invalid라면 요청 조합을 바꾼다. [센서와 스트림 구성](https://ttolsun.github.io/libcamera-sdd/chapter-05.html)에서 실제 장치 설정과 비교해 보자.
4. 수용할 수 있는 구성이면 configure()의 반환값을 확인한다. 실패하면 [링크와 형식 협상](https://ttolsun.github.io/libcamera-sdd/chapter-07.html)에서 링크와 형식을 따로 추적한다. GStreamer가 실행 중 조건을 다시 제안했다면 [GStreamer 재협상](https://ttolsun.github.io/libcamera-sdd/chapter-06.html)이 출발점이다.

### 코드 진입점

같은 ‘획득’이라는 말도 누가 호출하느냐에 따라 대상이 다르다. 장치를 찾는 중에 핸들러가 MediaDevice를 확보하는 일과, 앱이 이미 등록된 Camera의 사용권을 얻는 일은 서로 다른 단계다.

| 관찰한 현상 | 처음 열 파일과 함수 | 다음에 확인할 내용 |
| --- | --- | --- |
| 카메라가 목록에 없다 | src/libcamera/camera_manager.cpp · CameraManager::start | [팩토리와 등록](https://ttolsun.github.io/libcamera-sdd/chapter-02.html)에서 시작해 [장치 검색](https://ttolsun.github.io/libcamera-sdd/chapter-01.html)으로 거슬러 간다. |
| 목록에는 있지만 열리지 않는다 | src/libcamera/camera.cpp · Camera::acquire | 앱의 획득 결과와 [장치 획득](https://ttolsun.github.io/libcamera-sdd/chapter-01.html)의 실패를 구분한다. |
| 출력 크기가 바뀐다 | src/libcamera/camera.cpp · Camera::generateConfiguration, Camera::configure | [스트림 후보](https://ttolsun.github.io/libcamera-sdd/chapter-04.html)와 [센서 설정](https://ttolsun.github.io/libcamera-sdd/chapter-05.html)을 비교한다. |
| 실행 중 해상도 변경이 거절된다 | src/gstreamer/gstlibcamerasrc.cpp · libcamerasrc | [GStreamer 재협상](https://ttolsun.github.io/libcamera-sdd/chapter-06.html)에서 허용 여부를 묻는 단계와 변경을 적용하는 단계를 구분한다. |

## 이 판의 범위

이 설계서는 소스 9b18b4427c28을 기준으로 장치 검색부터 촬영 종료까지 23장을 다룬다. 여러 출력을 함께 쓸 때는 [스트림 후보와 제한](https://ttolsun.github.io/libcamera-sdd/chapter-04.html), 요청이 밀릴 때는 [대기열과 완료 순서](https://ttolsun.github.io/libcamera-sdd/chapter-11.html), 버퍼를 돌려받지 못할 때는 [요청별 소유권](https://ttolsun.github.io/libcamera-sdd/chapter-19.html)에서 시작하면 된다.

읽기 안내의 근거는 소스 9b18b4427c28의 Documentation/libcamera_architecture.rst와 Documentation/guides/application-developer.rst다.

한국어 전 23장 중 6장과 입문을 영어로도 읽을 수 있습니다.
