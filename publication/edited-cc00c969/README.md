# 촬영 요청은 언제 끝날까?

[개정판 목차](https://ttolsun.github.io/libcamera-sdd/) · [English](https://ttolsun.github.io/libcamera-sdd/en/) · [Markdown](../../docs/download/full.md) · [PDF](../../docs/download/full.pdf)

마지막 버퍼에 이미지가 들어왔는데 완료 통지가 오지 않습니다. 어디까지 진행된 걸까요? [6장](https://ttolsun.github.io/libcamera-sdd/chapter-06.html)에서 핸들러가 요청을 완료하는 시점과 앞선 요청이 통지를 늦추는 조건을 살펴보세요. 통지를 받고도 같은 버퍼를 다시 쓰지 못한다면 [7장](https://ttolsun.github.io/libcamera-sdd/chapter-07.html)에서 버퍼를 보유한 쪽을 따라가면 됩니다. [11장](https://ttolsun.github.io/libcamera-sdd/chapter-11.html)은 Android의 후처리와 GStreamer의 완료 큐로 돌아와 첫 질문을 마무리합니다.

## 검토 범위

설계 개요와 11장은 [libcamera cc00c969](https://github.com/TTolsun/libcamera-sdd/commit/cc00c9690257ca82f311a62af3a7c5d7056cfe3b)를 기준으로 집필했습니다. [현재 사이트](../../docs/site-manifest.json)는 이 검토본을 첫 화면부터 제공합니다. 전체 문서를 내려받으면 개요와 11장이 함께 들어 있습니다. 검색을 위한 [코드 색인](https://ttolsun.github.io/libcamera-sdd/component-index.html)의 선언·정의 링크는 기존 색인 기준인 `adfa719f`를 가리킵니다. 아래 검토 기록의 빌드 ID는 이 원고를 처음 게시할 때의 값입니다.

[검토 기록](verification.json)에는 장별 독자 과제의 자동 판정, 그림을 넣거나 생략한 이유, 소스 발췌 범위와 해시, 추가 조사와 전권 편집 기록이 있습니다. 범위는 텍스트 시작부터 센 문자 위치이며 끝 위치는 포함하지 않습니다. 같은 파일에서 여러 구간을 읽으면 생략 표시로 연결합니다. 조사 중 남은 질문은 해당 시점의 판단입니다.

- 첫 집필에서 4장이 검토 한도에 도달했습니다. 앞선 지적을 모아 같은 소스에서 재집필하고 통과한 장과 합쳐 전권을 검토했습니다. 이후 수정은 별도 실행 스크립트에서 생성기의 집필·독립 대조·전권 검토 함수를 이어서 실행했습니다.
- 전권 검토에서 관련 장의 근거를 다시 읽고 3장의 설정 재검증, 5장의 버퍼 가져오기 준비, 11장의 완료 순서를 대조했습니다. 8장은 RAW와 비 RAW 경로에서 통계와 제어 이력을 넘기는 조건을 확인했습니다.
- Codex CLI의 `gpt-6.1-terra`와 추론 강도 `high`로 생성하고 별도 호출로 검토했습니다. 자동 대조는 기록된 소스 구간에 한정됩니다. 사람 검토와 실제 장치 시험은 진행하지 않았습니다.
