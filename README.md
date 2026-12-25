# Camera HAL SDD

[새 한글판](https://ttolsun.github.io/libcamera-sdd/edition/) · [English edition](https://ttolsun.github.io/libcamera-sdd/edition/en/)

공개 libcamera를 기준으로 다시 쓰는 문서입니다. 현재 6장 **링크 활성화와 형식 협상**까지 발행합니다.

- [For Vendors · 빈 카메라 목록의 지원 판단 조건과 대처](https://ttolsun.github.io/libcamera-sdd/edition/first-camera-check-vendors.html)에서 장치가 보이지 않을 때 도입 판단에 필요한 증거를 확인하세요.
- [For Developers · CameraManager 목록 생성과 획득 실패 경로](https://ttolsun.github.io/libcamera-sdd/edition/first-camera-check-developers.html)에서 장치 선택과 사용권 획득이 실패하는 경로를 따라가세요.

다운로드 메뉴에서 현재 페이지나 발행된 전체 문서를 선택하세요. PDF는 인쇄 화면에서 저장하고 Markdown은 파일로 내려받습니다.

## 2장 팩토리 선택과 핸들러 수명

[For Vendors · 공급사 handler 도입의 판정 기준과 장치 인식 실패 대처](https://ttolsun.github.io/libcamera-sdd/edition/pipeline-factory-handler-lifetime-vendors.html) · [For Developers · 팩토리 등록부터 match() 반복과 장치 반환까지의 추적](https://ttolsun.github.io/libcamera-sdd/edition/pipeline-factory-handler-lifetime-developers.html)

## 3장 외장 카메라 알림과 배타 사용

[For Vendors · 외장 카메라 알림·분류 조건과 열기 실패 대처](https://ttolsun.github.io/libcamera-sdd/edition/hotplug-exclusive-access-vendors.html) · [For Developers · CameraHalManager 알림·열기 흐름과 실패 원인](https://ttolsun.github.io/libcamera-sdd/edition/hotplug-exclusive-access-developers.html)

## 4장 스트림 후보와 파이프라인 한계

[For Vendors · Raw·미리보기 동시 수신 조건과 중단 기준](https://ttolsun.github.io/libcamera-sdd/edition/stream-candidates-pipeline-limits-vendors.html) · [For Developers · 후보 생성·검증 순서와 스트림 배정 실패 추적](https://ttolsun.github.io/libcamera-sdd/edition/stream-candidates-pipeline-limits-developers.html)

## 5장 센서 설정과 검증·적용의 순서

[For Vendors · 새 보드 센서 도입의 지원 조건과 설정 실패 점검](https://ttolsun.github.io/libcamera-sdd/edition/sensor-configuration-validation-vendors.html) · [For Developers · pipeline handler의 센서 형식 선택·적용 순서와 실패 원인](https://ttolsun.github.io/libcamera-sdd/edition/sensor-configuration-validation-developers.html)

## 6장 링크 활성화와 형식 협상

[For Vendors · 경로 설정 실패 시 상태 확인과 재시도 판단](https://ttolsun.github.io/libcamera-sdd/edition/media-links-format-negotiation-vendors.html) · [For Developers · 라우트 탐색·링크 활성화·형식 전파의 호출 추적](https://ttolsun.github.io/libcamera-sdd/edition/media-links-format-negotiation-developers.html)

## 구판 보관

[한국어](https://ttolsun.github.io/libcamera-sdd/) · [English](https://ttolsun.github.io/libcamera-sdd/en/) · [한영 원고 ZIP](https://ttolsun.github.io/libcamera-sdd/manuscripts.zip)

구판의 기준은 [한국어 입문과 23장](publication/canonical/ko)입니다. [영문판](publication/canonical/en)은 같은 원고의 입문과 6장을 제공합니다. 언어를 바꾸면 같은 장의 같은 절로 이동합니다. 다운로드 메뉴에서 현재 페이지와 선택한 언어의 전체 문서를 PDF 또는 Markdown으로 받을 수 있습니다.

## 구판 갱신 기록

- 분석 대상은 공개 libcamera 커밋 `9b18b4427c28a51ceb895f92847adc5f60cfbdfd`입니다. 자동 검토와 사람의 내용 승인은 구분합니다.
- [목차와 언어별 메뉴](publication/canonical/edition.json) 및 원고를 기준으로 갱신합니다. 이전 판의 영문으로 대체하지 않습니다. 같은 원고의 번역 대조가 끝난 페이지에만 영문을 추가합니다.
- [사이트 빌드](publication/canonical/render.py)는 camera-hal-sdd-generator 26ff469e의 Python 환경과 로컬 Mermaid 자산 및 PDF 렌더러를 사용합니다. 빈 출력 폴더에서 생성한 뒤 링크, 언어 전환, PDF와 무결성 검사를 확인합니다.

```sh
python publication/canonical/render.py publication/canonical build/site "$PROFILE" "$MERMAID_DIR"
```

소스 이력과 과거 검증 자료는 별도로 유지합니다. 사내 소스와 그로부터 파생된 자료는 이 저장소에 올리지 않습니다.
