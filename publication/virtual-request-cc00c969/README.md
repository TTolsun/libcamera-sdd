# 가상 카메라가 버퍼 목록을 두 번 순회하는 이유

[한국어](https://ttolsun.github.io/libcamera-sdd/validation/virtual-request-cc00c969/) · [English](https://ttolsun.github.io/libcamera-sdd/validation/virtual-request-cc00c969/en/) · [검토한 소스](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/src/libcamera/pipeline/virtual/virtual.cpp#L138-L183)

## 확인 범위

공식 upstream의 `7ae183f5..cc00c969` 사이에 커밋 9개가 들어왔습니다. 이 문서는 [요청의 버퍼 맵 순회를 바꾼 커밋](https://github.com/TTolsun/libcamera-sdd/commit/5944ea56612caf61c814ddede241922c2d0e332a)을 대상으로 합니다. 다른 8개 변경의 문서 영향과 실제 장치 동작은 확인하지 않았습니다.

기존 사이트는 `adfa719f`에서 추출한 사실을 사용합니다. 별도 경로의 두 페이지는 `cc00c969` 소스와 자체 [빌드 명세](../../docs/validation/virtual-request-cc00c969/site-manifest.json)를 사용합니다.

## 생성과 검증

- Meson과 Ninja로 libcamera를 빌드하고 컴파일 명령 311개에서 구조를 추출했습니다. Clang 파싱 오류는 없었습니다. 이번 문서에는 그중 `virtual.cpp`의 컴파일 명령 하나로 별도 추출한 사실을 사용했습니다. 시나리오 추적은 수행하지 않았습니다.
- [질문과 근거 범위](sections.yaml), [그림 지시](visuals.yaml), [영문 카탈로그](english.json), [검증 결과와 프로필](verification.json)을 함께 보관합니다. [호출 기록](calls.json)에는 공개 입력과 응답의 해시를 남겼습니다.
- 생성과 번역, 독립 검토 모두 Codex CLI에서 `gpt-6.1-terra`와 high 설정으로 실행했습니다. [첫 검토](review-initial.json)에서 프레임 생성과 완료 알림이 병렬로 보이는 문제를 찾아, 검증된 본문을 재사용하고 그림을 다시 생성했습니다. Chrome에서 한영 그림에 각각 노드 5개와 연결선 4개가 표시되고 비교식과 주소 연산자가 원래 문자로 보이는지 확인했습니다.
- [최종 검토](review-final.json)는 각 언어의 본문과 하위 질문에 같은 그림 하나가 답하는지 확인했습니다. 도입, 근거 안내와 검토 정보에는 그림을 생략한 사유를 남겼습니다. 열 항목 중 네 항목은 그림으로 설명하고 여섯 항목은 생략했습니다. 사람 검토는 대기 중입니다.
- [생성기 PR #386](https://github.com/TTolsun/camera-hal-sdd-generator/pull/386) 병합 후 같은 입력으로 다시 추출한 결과는 생성 시각을 제외하고 일치했습니다. 별도 경로로 재빌드한 사이트 명세도 동일했습니다. 끊어진 링크는 없었고 검토 정보의 약어 `LLM`에 용어집 설명이 없다는 경고 한 건이 남았습니다.
