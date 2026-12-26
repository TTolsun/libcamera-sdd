# Camera HAL SDD

[새 한글판](https://ttolsun.github.io/libcamera-sdd/) · [English edition](https://ttolsun.github.io/libcamera-sdd/en/)

공개 libcamera를 기준으로 다시 쓰는 문서입니다. 현재 8장 **펜스 등록과 소유권 이동**까지 발행합니다.

- [For Vendors · 빈 카메라 목록의 지원 판단 조건과 대처](https://ttolsun.github.io/libcamera-sdd/first-camera-check-vendors.html)에서 장치가 보이지 않을 때 도입 판단에 필요한 증거를 확인하세요.
- [For Developers · CameraManager 목록 생성과 획득 실패 경로](https://ttolsun.github.io/libcamera-sdd/first-camera-check-developers.html)에서 장치 선택과 사용권 획득이 실패하는 경로를 따라가세요.

다운로드 메뉴에서 현재 페이지나 발행된 전체 문서를 선택하세요. PDF는 인쇄 화면에서 저장하고 Markdown은 파일로 내려받습니다.

## 2장 팩토리 선택과 핸들러 수명

[For Vendors · 공급사 handler의 도입 판정과 장치 점유 수명](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-vendors.html) · [For Developers · 팩토리 등록부터 match() 반복과 장치 반환까지의 추적](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-developers.html)

## 3장 외장 카메라 알림과 배타 사용

[For Vendors · 외장 카메라 알림·분류 조건과 열기 실패 대처](https://ttolsun.github.io/libcamera-sdd/hotplug-exclusive-access-vendors.html) · [For Developers · 카메라 알림·열기·제거의 실행 흐름과 실패 조건](https://ttolsun.github.io/libcamera-sdd/hotplug-exclusive-access-developers.html)

## 4장 스트림 후보와 파이프라인 한계

[For Vendors · Raw·미리보기 동시 수신 조건과 중단 기준](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-vendors.html) · [For Developers · 후보 생성·검증 순서와 스트림 배정 실패 추적](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-developers.html)

## 5장 센서 설정과 검증·적용의 순서

[For Vendors · 새 보드 센서 도입의 지원 조건과 설정 실패 점검](https://ttolsun.github.io/libcamera-sdd/sensor-configuration-validation-vendors.html) · [For Developers · pipeline handler의 센서 형식 선택·적용과 실패 후 상태](https://ttolsun.github.io/libcamera-sdd/sensor-configuration-validation-developers.html)

## 6장 링크 활성화와 형식 협상

[For Vendors · 경로 설정 실패 시 상태 확인과 재시도 판단](https://ttolsun.github.io/libcamera-sdd/media-links-format-negotiation-vendors.html) · [For Developers · 라우트 탐색·링크 활성화·형식 전파의 호출 추적](https://ttolsun.github.io/libcamera-sdd/media-links-format-negotiation-developers.html)

## 7장 버퍼 플레인과 임포트 실패

[For Vendors · 첫 프레임 미수신에 대비한 버퍼 책임과 인수 확인 조건](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-vendors.html) · [For Developers · UVC 버퍼 처리의 호출 순서와 단계별 실패 원인](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html)

## 8장 펜스 등록과 소유권 이동

[For Vendors · 펜스 결과별 책임과 타임아웃 뒤 회수 조건](https://ttolsun.github.io/libcamera-sdd/fence-ownership-vendors.html) · [For Developers · addBuffer의 조건부 이동과 펜스 처리 흐름](https://ttolsun.github.io/libcamera-sdd/fence-ownership-developers.html)

## 발행 절차

공개 libcamera 커밋 `9b18b4427c28a51ceb895f92847adc5f60cfbdfd`를 기준으로 작성했습니다. 자동 검토와 사람의 내용 승인은 구분합니다. 이전 판은 Git 이력에 남아 있습니다. 이전 북마크는 자동으로 이동하지 않으므로 위의 한국어 또는 영어 주소를 다시 저장하세요.

[생성기](https://github.com/TTolsun/camera-hal-sdd-generator)의 Python 환경에서 검토한 한영 원고와 그림으로 별도 스테이징 폴더를 빌드합니다. 생성기의 `src`를 `PYTHONPATH`에 지정하고 이 저장소 루트에서 실행합니다.

```sh
python -m sdd.edition_review titles "$STAGE" "$TITLES" "$LINKS" --groups "$MENU_GROUPS" > publication/titles.new && mv publication/titles.new publication/titles.sha256
python -m sdd.publish_site "$GENERATOR/examples/libcamera/publication.json" . --stage "$STAGE"
python publication/check_edition.py
```

MENU_GROUPS는 검토한 메뉴 그룹 이름의 한영 배열 파일입니다. TITLES와 LINKS에는 독립 검토를 마친 한영 제목 목록과 그림 순서 파일의 경로를 지정합니다. 목록과 소스 근거는 내부에 보관합니다. 검증이 성공한 경우에만 지문을 반영합니다. 게시 검사 모듈은 생성기의 src/sdd/editorial_titles.py와 같은 버전을 사용합니다.

PR의 검사를 통과한 뒤 병합하면 GitHub Pages가 `main`의 `docs/`를 발행합니다. 배포 후 같은 환경에서 다음 명령으로 첫 응답과 전체 산출물을 대조합니다.

```sh
python -m sdd.publish_site "$GENERATOR/examples/libcamera/publication.json" . --check-live
```

사내 소스와 그로부터 파생된 자료는 이 저장소에 올리지 않습니다.
