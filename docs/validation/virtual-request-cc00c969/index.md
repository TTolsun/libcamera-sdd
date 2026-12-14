---
generated_at: 2026-12-14T17:40:02+00:00
source_commit: cc00c9690257ca82f311a62af3a7c5d7056cfe3b
status: ok
section: virtual-request
generation_method: facts-and-llm
evidence_fingerprint: 1dfb5acded01c5e377f569bfed5c0ec5d278a925012879dd96281f24c8da72cb
semantic_review: human-review-required
agent: cli/codex/gpt-6.1-terra
generated_design: {"schema": 1, "input_fingerprint": "1dfb5acded01c5e377f569bfed5c0ec5d278a925012879dd96281f24c8da72cb", "answers": {"snapshot": [{"text": "마지막 `bufferCompleted.emit()`에서 돌아오기 전에 요청이 완료되어 애플리케이션이 관리할 수 있으므로, `VirtualCameraData::processRequest`가 요청의 버퍼 맵을 직접 계속 순회하는 것은 안전하지 않습니다. 첫 번째 반복문은 요청의 각 스트림에 일치하는 스트림 설정을 찾아 스트림 설정 포인터와 버퍼 포인터의 쌍을 배열에 복사하고, 두 번째 반복문은 그 배열을 순회합니다. 두 번째 반복문은 메타데이터를 설정하고 `generateFrame()`이 실패를 나타내는 값을 반환하면 상태를 `FrameError`로 바꾼 뒤, 각 버퍼에 대해 `bufferCompleted.emit(buffer)`를 호출합니다.", "evidence": ["process"], "covers": ["lifetime"], "kind": "behavior", "quote": "void VirtualCameraData::processRequest(Request *request,\n\t\t\t\t       uint64_t targetTimestamp)\n{\n\t/*\n\t * A copy of the (stream, buffer) pairs is made because by the time the\n\t * last `bufferCompleted.emit()` returns, the request may already be\n\t * completed and managed by the application, so iterating its buffer\n\t * map directly is not safe.\n\t */\n\tstd::array<std::pair<StreamConfig *, FrameBuffer *>, kMaxStream> buffers;\n\tsize_t bufferCount = 0;\n\tconst auto targetTime = std::chrono::steady_clock::time_point{\n\t\tstd::chrono::nanoseconds(targetTimestamp)\n\t};\n\tstd::this_thread::sleep_until(targetTime);"}]}, "topic_inputs": {"snapshot": "750bf257ff42cb375ed245ba1462176b89bb989f7b029327736db88fa2212a87"}, "reused_topics": [], "replayed_units": [], "generated_topics": ["snapshot"], "topic_agents": {"snapshot": "cli/codex/gpt-6.1-terra"}, "grounding_review": "passed", "grounding_policy": "3c9673abb403dee9aa554ee5b3c549ebfe95bb18ec0e9cd7bf6e495e060439c2", "validation_policy": {"manuscript": "367d18b95f8f0d01a15ae0f4d1b70f7e13e4d0298df4215e2c449ac4905db6f9", "semantic": "571896e4854c21322a1ce4580107c235cae5a9f94e71adc8c97a7e2897405968", "duplicates": "93f0e8b5bdc1b40bf4ab38168e92c2772aa36747bec6add25921fbb90b909e38", "design_contracts": "9f54ecddce57c7a9caa6c02af77904b57eff2471f2a052951c1cffd18256a4f0", "validate": "434377186c836fa9d0ea02f9e7b91f624da454b0602ec710fa2993ed69fe1e38", "reader_profiles": "ad9005d08295212371f59e8934ace86786c0683f7a4c416301ee0e0cadc8b797", "contract_schema": "2d2dc9df6416f77ee293d9402e1a9d62d914c767ee35a7aee45418e47d091008", "answer_contracts": "a39c9a8818afc47e059141d486337c0f12a7fd34319e2b6f7674fc428bc83e2b", "reader_scope": "1b9c26b10b74ae8cf034f5863cbac2114e1d844e5d8332eb1f10562a18371782", "product_context": "050c20aa2fdcceae10c6275fbb5f850f616ab5051bb67ccbcb4a204877a238d9", "explanation": "69bcaa207ef39d20f6a47ac201c3edf119f59b333e85131dea1bce85eef4006b", "design_response": "3ef988745637b7197bef9e6fe42e690f4f9c0ea3ea931068190dafeb1e560473", "design_validation": "c032149123ca398305b7a57dced785b6505d49db971779d1caf5f79d121ac4ba"}, "validation_model": "17027f8b7e9642a8a958cbda28684e82f6966244c6b6c4555c117d01fa678698", "style_policy": {"fluent-korean.md": "ce5aa71e58371e3fc02ff8cb165e07c9234f5166f6541423a91cc4cb40878975", "i-have-adhd.md": "3170b16ace00aecb0dd7feb54c0b5aa642e7502acda06ecd24fd89a11c7127e9", "README.md": "0901dc69782e0f342af44c307d106ba7c4d56a3d32c7fed93fbd832d83158e58"}, "checkpoint_units": [{"checkpoint": "8812fa97c27fa41f40415781694e09b54c4a70c050605801f9b80b313e471190.json", "topic": "snapshot", "part": null, "subpart": null, "revalidated": false, "new_grounding_review": false, "receipts": ["1fcd7769baeb4432b0b794cb639f15e7/001.receipt.json", "1fcd7769baeb4432b0b794cb639f15e7/002.receipt.json"]}], "body_sha256": "932d76a9c3167ba199180e155e7e1a6d33d59c4b88399c31e07fd7e305f17f1e"}
generated_visuals: {"schema": 1, "records": {"request-snapshot": {"input_fingerprint": "764a33b1c03197c8f2ea816e0ae7d75d04e2da3e1201d0f15c3760d1ff03ddc5", "draft": {"nodes": [{"id": "request", "symbol": "request", "label": "첫 번째 반복문은 request->buffers()와 streamConfigs_를 읽어 일치하는 스트림을 찾습니다.", "label_en": "The first loop reads request->buffers() and streamConfigs_ to find matching streams.", "shape": "process", "quote_ids": ["process:1"]}, {"id": "buffers", "symbol": "buffers", "label": "일치하는 streamConfig와 buffer의 포인터 쌍을 로컬 buffers에 모읍니다.", "label_en": "It collects pairs of pointers to matching streamConfig and buffer objects in the local buffers array.", "shape": "process", "quote_ids": ["process:0", "process:1"]}, {"id": "buffer", "symbol": "buffer", "label": "두 번째 반복문은 원본 request 맵을 순회하지 않고 로컬 buffers에서 각 쌍을 읽습니다.", "label_en": "The second loop reads each pair from the local buffers array without traversing the original request map.", "shape": "process", "quote_ids": ["process:0", "process:2"]}, {"id": "generate", "symbol": "generateFrame", "label": "generateFrame으로 프레임을 생성하고 반환값이 참이면 상태를 FrameError로 설정합니다.", "label_en": "It generates a frame with generateFrame and sets the status to FrameError if the return value is true.", "shape": "process", "quote_ids": ["process:5"]}, {"id": "completion", "symbol": "bufferCompleted", "label": "상태를 결정한 뒤 실패한 경우에도 같은 buffer의 완료를 알립니다.", "label_en": "After the status decision, it signals completion for the same buffer, even on failure.", "shape": "process", "quote_ids": ["process:5", "process:6"]}], "edges": [{"from": "request", "to": "buffers", "label": "일치하는 쌍의 포인터를 저장합니다.", "label_en": "It stores the pointers for the matching pair.", "condition_ref": "c0:true", "quote_ids": ["process:1"]}, {"from": "buffers", "to": "buffer", "label": "로컬 배열에서 쌍을 읽습니다.", "label_en": "It reads a pair from the local array.", "condition_ref": "always", "quote_ids": ["process:2"]}, {"from": "buffer", "to": "generate", "label": "읽은 buffer를 프레임 생성에 전달합니다.", "label_en": "It passes the retrieved buffer to frame generation.", "condition_ref": "always", "quote_ids": ["process:2", "process:5"]}, {"from": "generate", "to": "completion", "label": "상태를 결정한 뒤 같은 buffer의 완료를 알립니다.", "label_en": "After the status decision, it signals completion for the same buffer.", "condition_ref": "always", "quote_ids": ["process:5", "process:6"]}]}, "graph": {"id": "request-snapshot", "topic": "snapshot", "kind": "flow", "title": "요청의 버퍼 목록을 읽는 시점과 완료를 알리는 시점", "question": "원본 목록에 접근하는 반복문과 완료 알림을 보내는 반복문은 무엇을 읽습니까?", "nodes": [{"id": "request", "label": "첫 번째 반복문은 request->buffers()와 streamConfigs_를 읽어 일치하는 스트림을 찾습니다.", "label_en": "The first loop reads request->buffers() and streamConfigs_ to find matching streams.", "shape": "box", "evidence": [{"source": "snapshot/process", "sha256": "3a86e15dbff54cc5a3bcb368accb61533307de76ba9a52445e8ba864ca6ce84d", "quote": "for (const auto &[stream, buffer] : request->buffers()) {\n\t\tbool found = false;\n\t\tfor (auto &streamConfig : streamConfigs_) {\n\t\t\tif (stream == &streamConfig.stream) {\n\t\t\t\tbuffers[bufferCount++] = { &streamConfig, buffer };\n\t\t\t\tfound = true;\n\t\t\t\tbreak;\n\t\t\t}\n\t\t}\n\t\tASSERT(found);\n\t}"}]}, {"id": "buffers", "label": "일치하는 streamConfig와 buffer의 포인터 쌍을 로컬 buffers에 모읍니다.", "label_en": "It collects pairs of pointers to matching streamConfig and buffer objects in the local buffers array.", "shape": "box", "evidence": [{"source": "snapshot/process", "sha256": "3a86e15dbff54cc5a3bcb368accb61533307de76ba9a52445e8ba864ca6ce84d", "quote": "void VirtualCameraData::processRequest(Request *request,\n\t\t\t\t       uint64_t targetTimestamp)\n{\n\t/*\n\t * A copy of the (stream, buffer) pairs is made because by the time the\n\t * last `bufferCompleted.emit()` returns, the request may already be\n\t * completed and managed by the application, so iterating its buffer\n\t * map directly is not safe.\n\t */\n\tstd::array<std::pair<StreamConfig *, FrameBuffer *>, kMaxStream> buffers;\n\tsize_t bufferCount = 0;\n\tconst auto targetTime = std::chrono::steady_clock::time_point{\n\t\tstd::chrono::nanoseconds(targetTimestamp)\n\t};\n\tstd::this_thread::sleep_until(targetTime);"}, {"source": "snapshot/process", "sha256": "3a86e15dbff54cc5a3bcb368accb61533307de76ba9a52445e8ba864ca6ce84d", "quote": "for (const auto &[stream, buffer] : request->buffers()) {\n\t\tbool found = false;\n\t\tfor (auto &streamConfig : streamConfigs_) {\n\t\t\tif (stream == &streamConfig.stream) {\n\t\t\t\tbuffers[bufferCount++] = { &streamConfig, buffer };\n\t\t\t\tfound = true;\n\t\t\t\tbreak;\n\t\t\t}\n\t\t}\n\t\tASSERT(found);\n\t}"}]}, {"id": "buffer", "label": "두 번째 반복문은 원본 request 맵을 순회하지 않고 로컬 buffers에서 각 쌍을 읽습니다.", "label_en": "The second loop reads each pair from the local buffers array without traversing the original request map.", "shape": "box", "evidence": [{"source": "snapshot/process", "sha256": "3a86e15dbff54cc5a3bcb368accb61533307de76ba9a52445e8ba864ca6ce84d", "quote": "void VirtualCameraData::processRequest(Request *request,\n\t\t\t\t       uint64_t targetTimestamp)\n{\n\t/*\n\t * A copy of the (stream, buffer) pairs is made because by the time the\n\t * last `bufferCompleted.emit()` returns, the request may already be\n\t * completed and managed by the application, so iterating its buffer\n\t * map directly is not safe.\n\t */\n\tstd::array<std::pair<StreamConfig *, FrameBuffer *>, kMaxStream> buffers;\n\tsize_t bufferCount = 0;\n\tconst auto targetTime = std::chrono::steady_clock::time_point{\n\t\tstd::chrono::nanoseconds(targetTimestamp)\n\t};\n\tstd::this_thread::sleep_until(targetTime);"}, {"source": "snapshot/process", "sha256": "3a86e15dbff54cc5a3bcb368accb61533307de76ba9a52445e8ba864ca6ce84d", "quote": "for (size_t i = 0; i < bufferCount; i++) {\n\t\tconst auto &[stream, buffer] = buffers[i];\n\t\tFrameMetadata &fmd = buffer->_d()->metadata();"}]}, {"id": "generate", "label": "generateFrame으로 프레임을 생성하고 반환값이 참이면 상태를 FrameError로 설정합니다.", "label_en": "It generates a frame with generateFrame and sets the status to FrameError if the return value is true.", "shape": "box", "evidence": [{"source": "snapshot/process", "sha256": "3a86e15dbff54cc5a3bcb368accb61533307de76ba9a52445e8ba864ca6ce84d", "quote": "if (stream->frameGenerator->generateFrame(stream->stream.configuration(), buffer))\n\t\t\tfmd.status = FrameMetadata::Status::FrameError;"}]}, {"id": "completion", "label": "상태를 결정한 뒤 실패한 경우에도 같은 buffer의 완료를 알립니다.", "label_en": "After the status decision, it signals completion for the same buffer, even on failure.", "shape": "box", "evidence": [{"source": "snapshot/process", "sha256": "3a86e15dbff54cc5a3bcb368accb61533307de76ba9a52445e8ba864ca6ce84d", "quote": "if (stream->frameGenerator->generateFrame(stream->stream.configuration(), buffer))\n\t\t\tfmd.status = FrameMetadata::Status::FrameError;"}, {"source": "snapshot/process", "sha256": "3a86e15dbff54cc5a3bcb368accb61533307de76ba9a52445e8ba864ca6ce84d", "quote": "bufferCompleted.emit(buffer);\n\t}\n}"}]}], "edges": [{"from": "request", "to": "buffers", "label": "일치하는 쌍의 포인터를 저장합니다. · stream == &streamConfig.stream [true]", "label_en": "It stores the pointers for the matching pair. · stream == &streamConfig.stream [true]", "evidence": [{"source": "snapshot/process", "sha256": "3a86e15dbff54cc5a3bcb368accb61533307de76ba9a52445e8ba864ca6ce84d", "quote": "for (const auto &[stream, buffer] : request->buffers()) {\n\t\tbool found = false;\n\t\tfor (auto &streamConfig : streamConfigs_) {\n\t\t\tif (stream == &streamConfig.stream) {\n\t\t\t\tbuffers[bufferCount++] = { &streamConfig, buffer };\n\t\t\t\tfound = true;\n\t\t\t\tbreak;\n\t\t\t}\n\t\t}\n\t\tASSERT(found);\n\t}"}]}, {"from": "buffers", "to": "buffer", "label": "로컬 배열에서 쌍을 읽습니다.", "label_en": "It reads a pair from the local array.", "evidence": [{"source": "snapshot/process", "sha256": "3a86e15dbff54cc5a3bcb368accb61533307de76ba9a52445e8ba864ca6ce84d", "quote": "for (size_t i = 0; i < bufferCount; i++) {\n\t\tconst auto &[stream, buffer] = buffers[i];\n\t\tFrameMetadata &fmd = buffer->_d()->metadata();"}]}, {"from": "buffer", "to": "generate", "label": "읽은 buffer를 프레임 생성에 전달합니다.", "label_en": "It passes the retrieved buffer to frame generation.", "evidence": [{"source": "snapshot/process", "sha256": "3a86e15dbff54cc5a3bcb368accb61533307de76ba9a52445e8ba864ca6ce84d", "quote": "for (size_t i = 0; i < bufferCount; i++) {\n\t\tconst auto &[stream, buffer] = buffers[i];\n\t\tFrameMetadata &fmd = buffer->_d()->metadata();"}, {"source": "snapshot/process", "sha256": "3a86e15dbff54cc5a3bcb368accb61533307de76ba9a52445e8ba864ca6ce84d", "quote": "if (stream->frameGenerator->generateFrame(stream->stream.configuration(), buffer))\n\t\t\tfmd.status = FrameMetadata::Status::FrameError;"}]}, {"from": "generate", "to": "completion", "label": "상태를 결정한 뒤 같은 buffer의 완료를 알립니다.", "label_en": "After the status decision, it signals completion for the same buffer.", "evidence": [{"source": "snapshot/process", "sha256": "3a86e15dbff54cc5a3bcb368accb61533307de76ba9a52445e8ba864ca6ce84d", "quote": "if (stream->frameGenerator->generateFrame(stream->stream.configuration(), buffer))\n\t\t\tfmd.status = FrameMetadata::Status::FrameError;"}, {"source": "snapshot/process", "sha256": "3a86e15dbff54cc5a3bcb368accb61533307de76ba9a52445e8ba864ca6ce84d", "quote": "bufferCompleted.emit(buffer);\n\t}\n}"}]}], "producer": "cli/codex/gpt-6.1-terra"}, "producer": "cli/codex/gpt-6.1-terra", "generation_commit": "cc00c9690257ca82f311a62af3a7c5d7056cfe3b", "citation_binding_policy": "identifier-and-guard-boundaries-v2", "reused": false}}, "body_sha256": "932d76a9c3167ba199180e155e7e1a6d33d59c4b88399c31e07fd7e305f17f1e"}
---

# 가상 카메라의 요청 처리와 버퍼 수명

**마지막 버퍼를 완료한 뒤에도 요청의 버퍼 목록을 읽는 코드가 있는지 확인하세요.**



## 버퍼를 완료하기 전에 어떤 정보를 보관할까

마지막 `bufferCompleted.emit()`에서 돌아오기 전에 요청이 완료되어 애플리케이션이 관리할 수 있으므로, `VirtualCameraData::processRequest`가 요청의 버퍼 맵을 직접 계속 순회하는 것은 안전하지 않습니다. 첫 번째 반복문은 요청의 각 스트림에 일치하는 스트림 설정을 찾아 스트림 설정 포인터와 버퍼 포인터의 쌍을 배열에 복사하고, 두 번째 반복문은 그 배열을 순회합니다. 두 번째 반복문은 메타데이터를 설정하고 `generateFrame()`이 실패를 나타내는 값을 반환하면 상태를 `FrameError`로 바꾼 뒤, 각 버퍼에 대해 `bufferCompleted.emit(buffer)`를 호출합니다. `src/libcamera/pipeline/virtual/virtual.cpp:138`

<!-- sdd:visual:request-snapshot -->
### 요청의 버퍼 목록을 읽는 시점과 완료를 알리는 시점

```mermaid
flowchart TB
%% sdd:translations {"generateFrame으로 프레임을 <br/>생성하고 반환값이 참이면 <br/>상태를 FrameError로 <br/>설정합니다.": "It generates a frame with <br/>generateFrame and sets the <br/>status to FrameError if the <br/>return value is true.", "두 번째 반복문은 원본 <br/>request 맵을 순회하지 않고 <br/>로컬 buffers에서 각 쌍을 <br/>읽습니다.": "The second loop reads each <br/>pair from the local buffers <br/>array without traversing <br/>the original request map.", "로컬 배열에서 쌍을 읽습니다.": "It reads a pair from the <br/>local array.", "상태를 결정한 뒤 같은 <br/>buffer의 완료를 알립니다.": "After the status decision, <br/>it signals completion for <br/>the same buffer.", "상태를 결정한 뒤 실패한 <br/>경우에도 같은 buffer의 <br/>완료를 알립니다.": "After the status decision, <br/>it signals completion for <br/>the same buffer, even on <br/>failure.", "일치하는 streamConfig와 <br/>buffer의 포인터 쌍을 로컬 <br/>buffers에 모읍니다.": "It collects pairs of <br/>pointers to matching <br/>streamConfig and buffer <br/>objects in the local <br/>buffers array.", "일치하는 쌍의 포인터를 <br/>저장합니다. · stream #61;#61; <br/>#38;streamConfig.stream #91;true#93;": "It stores the pointers for <br/>the matching pair. · stream <br/>#61;#61; #38;streamConfig.stream <br/>#91;true#93;", "읽은 buffer를 프레임 생성에 <br/>전달합니다.": "It passes the retrieved <br/>buffer to frame generation.", "첫 번째 반복문은 <br/>request-#62;buffers#40;#41;와 <br/>streamConfigs#95;를 읽어 <br/>일치하는 스트림을 찾습니다.": "The first loop reads <br/>request-#62;buffers#40;#41; and <br/>streamConfigs#95; to find <br/>matching streams."}
  v_request["첫 번째 반복문은 <br/>request-#62;buffers#40;#41;와 <br/>streamConfigs#95;를 읽어 <br/>일치하는 스트림을 찾습니다."]
  v_buffers["일치하는 streamConfig와 <br/>buffer의 포인터 쌍을 로컬 <br/>buffers에 모읍니다."]
  v_buffer["두 번째 반복문은 원본 <br/>request 맵을 순회하지 않고 <br/>로컬 buffers에서 각 쌍을 <br/>읽습니다."]
  v_generate["generateFrame으로 프레임을 <br/>생성하고 반환값이 참이면 <br/>상태를 FrameError로 <br/>설정합니다."]
  v_completion["상태를 결정한 뒤 실패한 <br/>경우에도 같은 buffer의 <br/>완료를 알립니다."]
  v_request -->|"일치하는 쌍의 포인터를 <br/>저장합니다. · stream #61;#61; <br/>#38;streamConfig.stream #91;true#93;"| v_buffers
  v_buffers -->|"로컬 배열에서 쌍을 읽습니다."| v_buffer
  v_buffer -->|"읽은 buffer를 프레임 생성에 <br/>전달합니다."| v_generate
  v_generate -->|"상태를 결정한 뒤 같은 <br/>buffer의 완료를 알립니다."| v_completion
```

[Mermaid 원문](index.request-snapshot.mmd)

??? note "그림 근거와 확인 범위"
    원본 목록에 접근하는 반복문과 완료 알림을 보내는 반복문은 무엇을 읽습니까?
    
    소스에 연결한 설계 해석입니다. 자동 연결 검사는 의미 승인이나 기기 실행 검증이 아닙니다.
    
    LLM 그림 초안 · 사람 검토 전
    
    작성 모델: `cli/codex/gpt-6.1-terra`
    
    | 요소·전이 | 소스 근거 |
    |---|---|
    | <span data-sdd-label-en="The first loop reads request-&gt;buffers() and streamConfigs_ to find matching streams.">첫 번째 반복문은 request-&gt;buffers&#40;&#41;와 streamConfigs&#95;를 읽어 일치하는 스트림을 찾습니다.</span> | [src/libcamera/pipeline/virtual/virtual.cpp:138](#source-a2abb063da3302a4) |
    | <span data-sdd-label-en="It collects pairs of pointers to matching streamConfig and buffer objects in the local buffers array.">일치하는 streamConfig와 buffer의 포인터 쌍을 로컬 buffers에 모읍니다.</span> | [src/libcamera/pipeline/virtual/virtual.cpp:138](#source-a2abb063da3302a4) |
    | <span data-sdd-label-en="The second loop reads each pair from the local buffers array without traversing the original request map.">두 번째 반복문은 원본 request 맵을 순회하지 않고 로컬 buffers에서 각 쌍을 읽습니다.</span> | [src/libcamera/pipeline/virtual/virtual.cpp:138](#source-a2abb063da3302a4) |
    | <span data-sdd-label-en="It generates a frame with generateFrame and sets the status to FrameError if the return value is true.">generateFrame으로 프레임을 생성하고 반환값이 참이면 상태를 FrameError로 설정합니다.</span> | [src/libcamera/pipeline/virtual/virtual.cpp:138](#source-a2abb063da3302a4) |
    | <span data-sdd-label-en="After the status decision, it signals completion for the same buffer, even on failure.">상태를 결정한 뒤 실패한 경우에도 같은 buffer의 완료를 알립니다.</span> | [src/libcamera/pipeline/virtual/virtual.cpp:138](#source-a2abb063da3302a4) |
    | <span data-sdd-label-en="It stores the pointers for the matching pair. · stream == &amp;streamConfig.stream [true]">일치하는 쌍의 포인터를 저장합니다. · stream == &amp;streamConfig.stream &#91;true&#93;</span> | [src/libcamera/pipeline/virtual/virtual.cpp:138](#source-a2abb063da3302a4) |
    | <span data-sdd-label-en="It reads a pair from the local array.">로컬 배열에서 쌍을 읽습니다.</span> | [src/libcamera/pipeline/virtual/virtual.cpp:138](#source-a2abb063da3302a4) |
    | <span data-sdd-label-en="It passes the retrieved buffer to frame generation.">읽은 buffer를 프레임 생성에 전달합니다.</span> | [src/libcamera/pipeline/virtual/virtual.cpp:138](#source-a2abb063da3302a4) |
    | <span data-sdd-label-en="After the status decision, it signals completion for the same buffer.">상태를 결정한 뒤 같은 buffer의 완료를 알립니다.</span> | [src/libcamera/pipeline/virtual/virtual.cpp:138](#source-a2abb063da3302a4) |
<!-- /sdd:visual:request-snapshot -->

근거 원문: [src/libcamera/pipeline/virtual/virtual.cpp:138](#source-a2abb063da3302a4)

??? note "설계 질문과 검증 범위"
    질문별 답변과 근거 연결을 검사했습니다. 의미와 실행 결과는 사람 검토가 필요합니다.
    
    | 설계 질문 | 설명 위치 | 확인 범위 |
    |---|---|---|
    | 마지막 버퍼의 완료를 알릴 때 요청의 버퍼 목록에 다시 접근하지 않으려면 어떻게 처리합니까? | [버퍼를 완료하기 전에 어떤 정보를 보관할까](#버퍼를-완료하기-전에-어떤-정보를-보관할까) | 코드 근거와 설명 연결 |

## 소스 근거

같은 발췌는 한 번만 싣습니다. 필요한 원문을 펼쳐 설명과 대조하세요.

<a id="source-a2abb063da3302a4"></a>

??? note "소스 근거: src/libcamera/pipeline/virtual/virtual.cpp:138"
    `src/libcamera/pipeline/virtual/virtual.cpp:138`에서 시작하는 발췌입니다. 종료 줄은 183이며, 아래 원문을 설명과 대조할 수 있습니다.
    
    SHA-256: `3a86e15dbff54cc5a3bcb368accb61533307de76ba9a52445e8ba864ca6ce84d`
    
    ```text
    void VirtualCameraData::processRequest(Request *request,
    				       uint64_t targetTimestamp)
    {
    	/*
    	 * A copy of the (stream, buffer) pairs is made because by the time the
    	 * last `bufferCompleted.emit()` returns, the request may already be
    	 * completed and managed by the application, so iterating its buffer
    	 * map directly is not safe.
    	 */
    	std::array<std::pair<StreamConfig *, FrameBuffer *>, kMaxStream> buffers;
    	size_t bufferCount = 0;
    	const auto targetTime = std::chrono::steady_clock::time_point{
    		std::chrono::nanoseconds(targetTimestamp)
    	};
    	std::this_thread::sleep_until(targetTime);
    
    	for (const auto &[stream, buffer] : request->buffers()) {
    		bool found = false;
    		for (auto &streamConfig : streamConfigs_) {
    			if (stream == &streamConfig.stream) {
    				buffers[bufferCount++] = { &streamConfig, buffer };
    				found = true;
    				break;
    			}
    		}
    		ASSERT(found);
    	}
    
    	for (size_t i = 0; i < bufferCount; i++) {
    		const auto &[stream, buffer] = buffers[i];
    		FrameMetadata &fmd = buffer->_d()->metadata();
    
    		fmd.status = FrameMetadata::Status::FrameSuccess;
    		fmd.sequence = stream->seq++;
    		fmd.timestamp = targetTimestamp;
    
    		std::span<const FrameBuffer::Plane> planes = buffer->planes();
    		for (const auto [j, p] : utils::enumerate(planes))
    			fmd.planes()[j].bytesused = p.length;
    
    		if (stream->frameGenerator->generateFrame(stream->stream.configuration(), buffer))
    			fmd.status = FrameMetadata::Status::FrameError;
    
    		bufferCompleted.emit(buffer);
    	}
    }
    ```

??? note "근거와 검토 정보"
    - 생성 방식: 추출 사실과 LLM 설명
    - 검증 범위: 표·그림은 facts로 만들고 설명은 LLM이 작성합니다. 인용·문장 및 설정된 구조 검사를 적용합니다.
    - 근거 파일: `src/libcamera/pipeline/virtual/virtual.cpp`
    - 근거 수준: 코드 확인 (정적 분석, simple_compdb 구성, commit `cc00c96902`)
    - 자동 검사 (인용·문장 및 설정된 구조 검사): 통과
    - 검토 상태 기록일: 2026-12-15 · 사람 검토 전

다음 단계: [가상 카메라의 요청 처리 코드](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/src/libcamera/pipeline/virtual/virtual.cpp#L138-L183)
