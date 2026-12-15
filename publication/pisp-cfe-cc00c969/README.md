# PiSP가 다음 프레임을 처리할 수 있는 조건

[한국어](https://ttolsun.github.io/libcamera-sdd/validation/pisp-cfe-cc00c969/) · [English](https://ttolsun.github.io/libcamera-sdd/validation/pisp-cfe-cc00c969/en/) · [관련 변경](https://github.com/TTolsun/libcamera-sdd/commit/3c8337a0e6d358e6cb21eb6fc22099c93c056208)

## 확인한 소스

공식 upstream `cc00c969`에서 [작업 완료 조건](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/src/libcamera/pipeline/rpi/pisp/pisp.cpp#L837-L842), [버퍼 수집](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/src/libcamera/pipeline/rpi/pisp/pisp.cpp#L1715-L1744), [실행 판단](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/src/libcamera/pipeline/rpi/pisp/pisp.cpp#L2334-L2347)을 확인했습니다. 실행 판단 이후의 처리와 실제 장치 동작은 검증 범위에서 제외했습니다.

본 사이트의 소스 기준은 `adfa719f`로 유지했습니다. 별도 경로의 두 페이지는 `cc00c969`에서 추출해 둔 311개 번역 단위의 facts를 재사용했습니다. [생성기](https://github.com/TTolsun/camera-hal-sdd-generator/commit/6a1b6a42)와 [빌드 명세](../../docs/validation/pisp-cfe-cc00c969/site-manifest.json), [질문과 소스 범위](sections.yaml), [그림 지시](visuals.yaml), [영문 카탈로그](en.json)를 함께 확인할 수 있습니다.

## 검증

생성·번역과 별도 근거 대조에 각각 Codex CLI의 `gpt-6.1-terra`와 `model_reasoning_effort="high"`를 사용했습니다. [호출 기록](calls.json)은 재시도와 중간 결과를 포함합니다.

[첫 검토](review-initial.json)에서 버퍼 요건을 실행 후 검사하는 것으로 보이는 문제를, [두 번째 검토](review-second.json)에서 큐가 버퍼를 보내는 것으로 보이는 문제를 발견했습니다. 그림을 질문에서 두 답으로 분기하도록 다시 생성했습니다. [최종 대조](independent.json)에서 한영 각 두 항목은 그림을 공유하고 나머지 각 세 항목은 생략 사유를 기록했습니다. 사람 검토는 대기 중입니다.

[Chrome 표시 확인](browser.json)에서 언어별 노드 3개와 연결선 2개를 확인했습니다. 두 페이지의 링크와 파일 해시를 검사했고, 용어집에 `CFE`와 `LLM` 풀이가 없다는 경고가 남았습니다.
