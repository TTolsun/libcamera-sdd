# 마지막 버퍼가 채워졌는데 요청이 끝나지 않았다면?

[설계 그림과 조건 표](../../docs/validation/architecture-cc00c969/architecture.md)에서 관계 3과 4를 따라가 보세요. 파이프라인이 요청 완료를 알리는 시점과 촬영 세션이 요청을 다시 쓸 수 있는 시점을 구분해서 읽을 수 있습니다. [11개 장의 목차](../../docs/validation/architecture-cc00c969/outline.md)는 카메라를 찾는 과정에서 시작해 Android와 GStreamer의 완료 처리까지 이어집니다.

[8장. 요청한 센서 제어값이 바로 그 프레임에 적용되지 않을 수 있는 이유](../../docs/validation/architecture-cc00c969/chapter-08.md)에서 프레임 번호와 실제 센서 적용 시점을 구분해 보세요. 첫 원고의 그림에는 RAW 버퍼가 취소된 경우가 빠져 있었습니다. 수정한 그림은 취소 여부에 따라 통계 처리 호출과 메타데이터 처리 완료 표시로 갈라집니다. 두 번째 원고가 독립 CLI의 독자 과제와 소스 대조를 통과했습니다. [8장 원문](https://ttolsun.github.io/libcamera-sdd/validation/architecture-cc00c969/chapter-08.md) 외 나머지 열 장은 기획 단계입니다.

## 추가 조사로 무엇이 달라졌나요?

[공개 libcamera 커밋](https://github.com/TTolsun/libcamera-sdd/tree/cc00c9690257ca82f311a62af3a7c5d7056cfe3b)의 Git 항목 1,567개를 분류하고 일반 C/C++ 파일 691개를 색인했습니다. 다섯 질문으로 시작해 20개 파일에서 개념 20개를 찾았습니다. 이후 두 차례에 걸쳐 질문을 세 개씩 조사했습니다. 처음 읽지 않은 구간에서 찾은 개념 여섯 개를 더해 총 27개 파일의 발췌를 사용했습니다.

| 처음 품은 의문 | 다시 읽은 내용 | 목차에서 찾아볼 곳 |
| --- | --- | --- |
| 파이프라인과 영상 처리 알고리즘은 무엇을 주고받을까? | rkisp1의 프레임 번호와 제어값 전달, 센서 제어 지연 | 8장, 개념 21과 24 |
| 센서와 장치의 제약이 스트림에 어떻게 반영될까? | 활성 경로별 버퍼 준비와 센서 크기를 반영한 형식 후보 | 4장과 5장, 개념 22와 26 |
| 서로 다른 실행 환경에서 버퍼를 어떻게 넘길까? | Android Direct 스트림에서 공통 요청에 버퍼를 연결하고 펜스를 넘기는 조건 | 10장, 개념 23과 25 |

두 차례 조사 한도에 도달했습니다. 실제 센서에 제어값이 적용되는 시점, Android와 GStreamer의 전체 버퍼 반환 경로, 검증한 센서 설정이 장치에 적용되는 과정은 추가 확인이 필요합니다. 그림의 일곱 화살표는 확인한 관계를 표시합니다. 위 표는 추가 조사와 장 번호를 찾는 용도라 별도 그림을 생략했습니다.

## 검증 범위

[생성기 PR #390](https://github.com/TTolsun/camera-hal-sdd-generator/pull/390)의 `--architecture --jobs 3 --gap-passes 2 --rounds 4` 실행 결과입니다. 집필과 별도 대조에 Codex CLI의 gpt-6.1-terra와 high를 사용했습니다. 아키텍처는 세 번째 대조에서, 목차는 첫 대조에서 통과했습니다. 아키텍처와 목차에 총 28회 호출했습니다. 앞선 실험 세 건은 두 번의 대조에서 지적이 남아 발행하지 않았습니다. 사람 검토와 장치 실행은 진행하지 않았습니다.

[개념과 근거 위치](architecture.json), [장별 배정과 독자 과제](plan.json), [발췌 범위와 검토 기록](verification.json)에서 조사 범위를 확인할 수 있습니다. 위치는 원문 첫 문자가 0이며 구간 끝은 제외합니다. 인용은 해시로 기록했습니다. 기존 사이트 본문과 별도로 [설계 설명 원문](https://ttolsun.github.io/libcamera-sdd/validation/architecture-cc00c969/architecture.md)과 [목차 원문](https://ttolsun.github.io/libcamera-sdd/validation/architecture-cc00c969/outline.md)을 제공합니다.
