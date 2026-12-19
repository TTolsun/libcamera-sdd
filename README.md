# libcamera SDD

## 한국어 설계서 미리보기

[전체 아키텍처와 핵심 동작 흐름](https://ttolsun.github.io/libcamera-sdd/upstream/reader-preview-9b18b442/index.html) · [한국어 원고 22장](https://ttolsun.github.io/libcamera-sdd/upstream/reader-preview-9b18b442/ko-22.zip)

장치 검색부터 지연된 프레임 메모리 반환까지 살펴봅니다. Android Direct 버퍼의 펜스 반환 경로는 교차 검토 중이라 이번 미리보기에서 제외했습니다. 아래에서 기존 한영판도 계속 이용할 수 있습니다.

## 카메라가 요청을 거절하면 어떤 상태가 남을까요?

[한국어 23장](https://ttolsun.github.io/libcamera-sdd/upstream/design-decisions-9b18b442/) · [English edition](https://ttolsun.github.io/libcamera-sdd/upstream/design-decisions-9b18b442/en/) · [한국어 PDF](https://ttolsun.github.io/libcamera-sdd/upstream/design-decisions-9b18b442/download/full.pdf) · [English Markdown](https://ttolsun.github.io/libcamera-sdd/upstream/design-decisions-9b18b442/en/download/full.md)

장치 검색부터 버퍼 반환까지 조건 하나를 바꾸면 어떤 결과가 달라지는지 살펴봅니다. 공개 설계서 세 판에서 이전 질문을 모아 컴파일러의 헤더 의존성을 참고해 현재 소스를 대조했습니다. 양쪽 언어에서 장별·전권 PDF와 Markdown을 제공합니다.

기준 소스는 9b18b442입니다. [장별 조사 범위와 자동 검토 결과](publication/design-decisions-9b18b442.json)를 함께 공개합니다. 실제 장치 시험과 사람 검토는 진행하지 않았습니다.

## 한 번의 촬영 요청이 장치를 거쳐 돌아오는 과정

센서가 요청한 크기를 받아들이지 않으면 어디서 설정을 조정할까요? 버퍼에 펜스가 남아 있거나 장치를 중단할 때는 누가 요청을 마무리할까요? [한국어 13장](https://ttolsun.github.io/libcamera-sdd/upstream/source-design-9b18b442/)과 [English edition](https://ttolsun.github.io/libcamera-sdd/upstream/source-design-9b18b442/en/)에서 설정 검증, 큐 처리와 취소, 프레임 제어를 따라갑니다. 두 언어 모두 페이지별·전권 PDF와 Markdown을 제공합니다.

공개 소스 9b18b442를 빌드 없이 읽은 별도 판입니다. [장별 소스 구간과 자동 검토 기록](publication/source-design-9b18b442.json)에 미확인 범위를 남겼습니다. 실제 장치 실행과 사람 검토는 진행하지 않았습니다.

## 기존 본편과 보충 자료

- [요청 재사용, 카메라 발견과 제거, Android 장치 열기](https://ttolsun.github.io/libcamera-sdd/upstream/camera-conditions-9b18b442/) · [근거와 자동 검토 범위](publication/camera-conditions-9b18b442.json) · 9b18b442 기준 보충 자료

- [정지 중 취소한 요청이 왜 다시 큐에 들어갈까요?](https://ttolsun.github.io/libcamera-sdd/upstream/stop-9b18b442/) · [근거와 검토 범위](publication/stop-9b18b442.json) · 9b18b442 기준 보충 자료

- [설계 개념별 목차](https://ttolsun.github.io/libcamera-sdd/) · [다중 카메라 라우팅](https://ttolsun.github.io/libcamera-sdd/chapter-03.html#section-6) · [Android 정지와 버퍼 수명](https://ttolsun.github.io/libcamera-sdd/chapter-11.html#section-1) · [추가 탐색과 전권 검토 기록](publication/concept-8b48f906/README.md)

- [자동 노출에서 수동으로 전환할 때 왜 밝기가 깜박일까요?](https://ttolsun.github.io/libcamera-sdd/chapter-09.html) · [목차와 원고를 다시 구성한 과정](publication/replan-cc00c969/README.md)

- [소프트웨어 설계서 · 개요와 11장](https://ttolsun.github.io/libcamera-sdd/) · [English](https://ttolsun.github.io/libcamera-sdd/en/) · [전체 PDF](docs/download/full.pdf) · [Markdown](docs/download/full.md) · [설계 배경과 검토 범위](publication/origins-cc00c969/README.md) · [기존 원고 검토](publication/edited-cc00c969/README.md)

- [이전 11장 검증본](docs/validation/book-cc00c969/book.md) · [이전 검토 기록](publication/book-cc00c969/README.md) · `cc00c969` 기준

- [마지막 버퍼가 채워졌는데 요청이 끝나지 않았다면?](publication/architecture-cc00c969/README.md) · [아키텍처와 조건](docs/validation/architecture-cc00c969/architecture.md) · [11개 장의 목차](docs/validation/architecture-cc00c969/outline.md) · [8장. 센서 제어 시점](docs/validation/architecture-cc00c969/chapter-08.md) · `cc00c969` 기준

- [카메라가 나타나고 한 프레임이 완성되기까지](publication/discovery-cc00c969/README.md) · [자동 기획한 목차](docs/validation/discovery-cc00c969/outline.md) · [카메라 탐색](docs/validation/discovery-cc00c969/chapter-01.md) · [ISP 색상 통계](docs/validation/discovery-cc00c969/chapter-07.md) · `cc00c969` 기준

- [PiSP에서 다음 프레임을 기다릴 때 확인할 작업과 버퍼](https://ttolsun.github.io/libcamera-sdd/validation/pisp-cfe-cc00c969/) · [English](https://ttolsun.github.io/libcamera-sdd/validation/pisp-cfe-cc00c969/en/) · [검토 기록](publication/pisp-cfe-cc00c969/README.md) · `cc00c969` 기준 별도 문서

- [버퍼가 먼저 끝나도 요청을 기다리는 이유](docs/validation/design-study-cc00c969/request.md) · [장치 없는 가상 카메라의 등록 과정](docs/validation/design-study-cc00c969/pipeline.md) · [독립 독자 시험](publication/design-study-cc00c969/README.md) · `cc00c969` 기준 한국어 설계 원고

- [가상 카메라가 요청의 버퍼 목록을 두 번 순회하는 이유](https://ttolsun.github.io/libcamera-sdd/validation/virtual-request-cc00c969/) · [English](https://ttolsun.github.io/libcamera-sdd/validation/virtual-request-cc00c969/en/) · [검증 기록](publication/virtual-request-cc00c969/README.md) · `cc00c969` 기준 별도 문서

- [R-Car Gen4 빌드와 지원 조건](https://ttolsun.github.io/libcamera-sdd/device-integration.html#build-support) · [English](https://ttolsun.github.io/libcamera-sdd/en/device-integration.html#build-support) · [빌드 근거](publication/rcar-gen4-build-conditions/README.md)

- [공개 시작 화면](https://ttolsun.github.io/libcamera-sdd/) · [English](https://ttolsun.github.io/libcamera-sdd/en/) · [장치 검증과 취소 코드 경로](publication/issue347-reader-entries/README.md)

- [실제 UVC 장치에서 요청을 대조하는 절차](https://ttolsun.github.io/libcamera-sdd/request-lifecycle.html#실제-uvc-장치에서-같은-요청의-완료-기록을-대조하는-절차) · [English field procedure](https://ttolsun.github.io/libcamera-sdd/en/request-lifecycle.html#실제-uvc-장치에서-같은-요청의-완료-기록을-대조하는-절차) · [검증 기록](publication/uvc-device-request-observation/README.md)

- [연결 해제와 요청 완료 상태](https://ttolsun.github.io/libcamera-sdd/request-lifecycle.html#연결-해제와-요청-완료-상태) · [English](https://ttolsun.github.io/libcamera-sdd/en/request-lifecycle.html#연결-해제와-요청-완료-상태) · [Publication evidence](publication/disconnect-completion-state/README.md)

- [UVC 정지 중 특정 버퍼가 돌아오지 않을 때](https://ttolsun.github.io/libcamera-sdd/request-lifecycle.html#uvc-정지-중-버퍼-하나가-돌아오지-않을-때) · [English](https://ttolsun.github.io/libcamera-sdd/en/request-lifecycle.html#uvc-정지-중-버퍼-하나가-돌아오지-않을-때) · [Publication evidence](publication/uvc-stop-diagnosis/README.md)

- [#323 excerpt and figure-note labels: render-time label replacement, contract audit and figure-review carryover](publication/issue323-labels/README.md)
- [Supplied-fence condition and pretranslation/pre-merge validation evidence](publication/publication-preflight/README.md)

Public source-bound design documents and generator validation evidence.

- [Public site](https://ttolsun.github.io/libcamera-sdd/)
- [Upstream ColourTemperature supplement and first-run evidence](publication/issue304/README.md)
- [Issue214 release evidence](publication/issue214/README.md)
- [Seven automatic findings: source review and minimal correction](publication/issue214-unresolved/README.md)
- [Original official cam reader/runtime evidence](publication/issue211-reader/README.md)

The earlier contract review used analysis source `be7e83e91348250c015aad6d6f59f1468555bae8` and upstream mirror `c19d05128f3ae1f0ebe63acb4deaca9fbb1dde78`. The four source files for this contract review are byte-identical across those commits. The configured build was extracted again across 294 translation units, with no parsing errors. LC-compliance test-tool units were excluded; the resulting class inventory is 1,403 rather than the previous 1,412. Original virtual CPU trials remain at 293d751a814e0d4c34e85ad457ccd9d5eefd1a61 and were not rerun. Automatic checks remain separate from human approval and hardware/internal HAL validation.

- [Request submission diagnosis evidence](publication/submission-diagnosis/README.md)
- [Issue242: receipt-linked reuse decisions, native CLI sample and publication verification](publication/issue242/README.md)
- [Issue241: preserved publication contract, bilingual addBuffer validation and actual execution evidence](publication/issue241/README.md)
- [Issue243: causal repair, native evidence and publication checkpoint](publication/issue243/README.md)

- [Reader task and resumption study — human evaluation pending](publication/issue248/README.md)

- [요청을 보내고 완료 알림을 받기까지](https://ttolsun.github.io/libcamera-sdd/validation/reader-first-prose/capture.html) · 미리보기와 저장 버퍼가 함께 있는 촬영 요청을 세 문단으로 설명합니다.

공통 근거에서 작업·의사결정을 찾는 공개 사례와 대리 평가·사람 평가의 경계는 [#250 검증 기록](publication/issue250/README.md)에 있습니다.

- [Issue242 follow-up: verified source defaults and defined probe terms](publication/review-followup-242/README.md)
- [Conditional completion, ownership and reuse decisions — representative automatic evaluation](publication/issue249/README.md)

- [Issue243 followup: parameter association and access-default evidence](publication/issue243-followup/README.md)

- [Issue250 follow-up: conditions, direct navigation and ordered search — agent proxy evaluation; human evaluation unverified](publication/issue250-followup/README.md)

- [Public request contract corrections and verification](publication/contract-ambiguities/README.md)
