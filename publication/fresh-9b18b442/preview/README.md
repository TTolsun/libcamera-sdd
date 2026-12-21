# 한국어 비교판 재생성

[비교판](https://ttolsun.github.io/libcamera-sdd/preview/)은 네 편의 미완성 원고를 별도로 검토하는 공간입니다. 공개 정본은 그대로 유지합니다. 원고 교체 시 검토 상태와 비교 대상 링크를 render_preview.py에서 함께 갱신하세요.

생성기 cc7d7ab2의 Python 환경에서 PDF 의존성과 Chromium을 준비하고, 생성기 src를 PYTHONPATH에 지정합니다. 이 저장소 루트에서 공개 자료용 CLI 프로필 경로를 PROFILE로 지정하고 빈 출력 경로를 사용하세요. 렌더링에 모델 호출은 없습니다.

~~~sh
src=publication/fresh-9b18b442/preview
python "$src/render_preview.py" "$src" docs/assets/mermaid "$PROFILE" build/preview
~~~

각 페이지의 검토 표시와 기존판 링크, 목차·검색, 그림 확대, PDF·Markdown·ZIP을 확인한 뒤 검증한 출력만 docs/preview에 반영합니다. docs 루트의 기존 페이지와 publication/canonical은 교체하지 않습니다.

2장은 기존 한글 원고와 같은 소스 창을 사용한 Codex 시험본입니다. 집필과 독자 과제는 gpt-6.2-sol medium, 원문과 기존 예외 대조는 gpt-6.2-sol high, 최종 설계 검토는 gpt-6.3-astra high로 진행했습니다. 자동 검토를 통과했고 사람 검토는 남아 있습니다. 4장 원고는 이전 버전입니다.

단순한 순서와 분기는 빌드할 때 정적 SVG로 그립니다. 교차하거나 순환하는 흐름도에는 로컬 Mermaid를 사용합니다. 두 방식 모두 그림을 확대해 요소를 검색할 수 있고 Markdown에는 원래 연결이 남습니다.
