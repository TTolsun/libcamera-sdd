---
generated_at: 2026-12-15T15:02:57+00:00
source_commit: cc00c9690257ca82f311a62af3a7c5d7056cfe3b
status: ok
section: pisp-cfe
generation_method: facts-and-llm
evidence_fingerprint: 9e5e97daec601f8f532b6245ea7837921faa62011bbeafa1186fa8e5becfe56d
semantic_review: human-review-required
agent: cli/codex/gpt-6.1-terra
generated_design: {"schema": 1, "input_fingerprint": "9e5e97daec601f8f532b6245ea7837921faa62011bbeafa1186fa8e5becfe56d", "answers": {"queue": [{"text": "`PiSPCameraData::tryRunPipeline()`은 상태가 `State::Idle`이 아니거나 요청 큐 또는 CFE 작업 큐가 비어 있으면 반환합니다. 두 큐에 항목이 있으면 CFE 큐의 앞 작업을 검사하며, `Output0`과 `Stats` 버퍼가 모두 있고 `sensorMetadata_`가 켜진 경우에는 `Embedded` 버퍼도 있어야 해당 작업이 완료된 것으로 판단합니다. 앞 작업이 완료되지 않았으면 반환하며, 앞 작업이 완료되고 뒤 작업이 미완성이더라도 뒤 작업의 완성 여부는 이 실행 판단에 사용하지 않습니다. `PiSPCameraData::cfeBufferDequeue()`는 실행 중일 때 CFE 큐가 비었거나 뒤 작업이 완료되었으면 새 작업을 추가한 뒤 큐의 뒤 작업에 버퍼를 기록합니다.", "evidence": ["run", "ready", "collect"], "covers": ["cfe"], "kind": "behavior", "quote": "void PiSPCameraData::tryRunPipeline()\n{\n\t/*\n\t * If any of our request or buffer queues are empty, we cannot proceed.\n\t * Also, check that the next job is complete and ready to run.\n\t */\n\tif (state_ != State::Idle || requestQueue_.empty() ||\n\t    cfeJobQueue_.empty() || !cfeJobComplete(cfeJobQueue_.front()))\n\t\treturn;"}]}, "topic_inputs": {"queue": "6689ac62b8861b650256d973e235612ccbe6bd427cac2e0a66b6d24c3fc3128c"}, "reused_topics": [], "replayed_units": [], "generated_topics": ["queue"], "topic_agents": {"queue": "cli/codex/gpt-6.1-terra"}, "grounding_review": "passed", "grounding_policy": "3c9673abb403dee9aa554ee5b3c549ebfe95bb18ec0e9cd7bf6e495e060439c2", "validation_policy": {"manuscript": "367d18b95f8f0d01a15ae0f4d1b70f7e13e4d0298df4215e2c449ac4905db6f9", "semantic": "571896e4854c21322a1ce4580107c235cae5a9f94e71adc8c97a7e2897405968", "duplicates": "93f0e8b5bdc1b40bf4ab38168e92c2772aa36747bec6add25921fbb90b909e38", "design_contracts": "9f54ecddce57c7a9caa6c02af77904b57eff2471f2a052951c1cffd18256a4f0", "validate": "434377186c836fa9d0ea02f9e7b91f624da454b0602ec710fa2993ed69fe1e38", "reader_profiles": "ad9005d08295212371f59e8934ace86786c0683f7a4c416301ee0e0cadc8b797", "contract_schema": "2d2dc9df6416f77ee293d9402e1a9d62d914c767ee35a7aee45418e47d091008", "answer_contracts": "a39c9a8818afc47e059141d486337c0f12a7fd34319e2b6f7674fc428bc83e2b", "reader_scope": "1b9c26b10b74ae8cf034f5863cbac2114e1d844e5d8332eb1f10562a18371782", "product_context": "050c20aa2fdcceae10c6275fbb5f850f616ab5051bb67ccbcb4a204877a238d9", "explanation": "69bcaa207ef39d20f6a47ac201c3edf119f59b333e85131dea1bce85eef4006b", "design_response": "3ef988745637b7197bef9e6fe42e690f4f9c0ea3ea931068190dafeb1e560473", "design_validation": "c032149123ca398305b7a57dced785b6505d49db971779d1caf5f79d121ac4ba"}, "validation_model": "6c2b44f9a9e9b0fe7e7d26127fbd842b0cf4ca5063dacd7ae9d5470c6e0535a7", "style_policy": {"fluent-korean.md": "ce5aa71e58371e3fc02ff8cb165e07c9234f5166f6541423a91cc4cb40878975", "i-have-adhd.md": "3170b16ace00aecb0dd7feb54c0b5aa642e7502acda06ecd24fd89a11c7127e9", "README.md": "0901dc69782e0f342af44c307d106ba7c4d56a3d32c7fed93fbd832d83158e58"}, "checkpoint_units": [{"checkpoint": "cabc4ba9067d414c76906e3c97f004ecc2acd928e6c8fe322e5f6b7288767305.json", "topic": "queue", "part": null, "subpart": null, "revalidated": false, "new_grounding_review": false, "receipts": ["3845eb1ac062401db639db9c149e414c/001.receipt.json", "3845eb1ac062401db639db9c149e414c/002.receipt.json"]}], "body_sha256": "403d8c37c1dbe6c2154c14e98fe95d7d312407238e5533850f6145f7312be1d2"}
generated_visuals: {"schema": 1, "records": {"cfe-queue": {"input_fingerprint": "9a2d526dccd2153b364e7fb1439f555ccece15c35df89cf8b86e98d0e4d3efce", "draft": {"nodes": [{"id": "question", "symbol": "void", "label": "언제 어느 쪽 작업을 확인할까요?", "label_en": "Which end do we check and when?", "shape": "box", "quote_ids": ["collect:0", "run:0"]}, {"id": "collect", "symbol": "cfeBufferDequeue", "label": "cfeBufferDequeue: 실행 중 큐가 비었거나 뒤 작업이 완료되면 새 작업을 추가하고, 뒤 작업에 CFE 스트림 버퍼를 저장합니다.", "label_en": "cfeBufferDequeue: While running, adds a new job if the queue is empty or the back job is complete, and stores the CFE stream buffer in the back job.", "shape": "box", "quote_ids": ["collect:0", "collect:1", "collect:2", "collect:3", "collect:4", "collect:5", "collect:7"]}, {"id": "run", "symbol": "tryRunPipeline", "label": "tryRunPipeline: Idle이고 요청이 있으며 큐 앞 작업이 완료돼야 진행합니다.", "label_en": "tryRunPipeline: Proceeds only when Idle, a request is available, and the job at the front of the queue is complete.", "shape": "box", "quote_ids": ["run:0"]}], "edges": [{"from": "question", "to": "collect", "label": "버퍼를 모을 때", "label_en": "When collecting buffers", "condition_ref": "always", "quote_ids": ["collect:0", "collect:3", "collect:4", "collect:7"]}, {"from": "question", "to": "run", "label": "실행을 판단할 때", "label_en": "When deciding whether to run", "condition_ref": "always", "quote_ids": ["run:0"]}]}, "graph": {"id": "cfe-queue", "topic": "queue", "kind": "flow", "title": "CFE 작업 큐의 앞과 뒤를 확인하는 조건", "question": "버퍼를 모으는 작업과 실행 여부를 판단하는 작업은 어떻게 다릅니까?", "nodes": [{"id": "question", "label": "언제 어느 쪽 작업을 확인할까요?", "label_en": "Which end do we check and when?", "shape": "box", "evidence": [{"source": "queue/collect", "sha256": "9da8349b91867ec63c16c316deb8e09839cffe879ed3dddcee5b49b4ac76c4e3", "quote": "void PiSPCameraData::cfeBufferDequeue(FrameBuffer *buffer)\n{\n\tRPi::Stream *stream = nullptr;\n\tint index = 0;"}, {"source": "queue/run", "sha256": "80980e6b38a8a0892b238a3c66ab08d2e5d6f458229400e17e09a06db2655031", "quote": "void PiSPCameraData::tryRunPipeline()\n{\n\t/*\n\t * If any of our request or buffer queues are empty, we cannot proceed.\n\t * Also, check that the next job is complete and ready to run.\n\t */\n\tif (state_ != State::Idle || requestQueue_.empty() ||\n\t    cfeJobQueue_.empty() || !cfeJobComplete(cfeJobQueue_.front()))\n\t\treturn;"}]}, {"id": "collect", "label": "cfeBufferDequeue: 실행 중 큐가 비었거나 뒤 작업이 완료되면 새 작업을 추가하고, 뒤 작업에 CFE 스트림 버퍼를 저장합니다.", "label_en": "cfeBufferDequeue: While running, adds a new job if the queue is empty or the back job is complete, and stores the CFE stream buffer in the back job.", "shape": "box", "evidence": [{"source": "queue/collect", "sha256": "9da8349b91867ec63c16c316deb8e09839cffe879ed3dddcee5b49b4ac76c4e3", "quote": "void PiSPCameraData::cfeBufferDequeue(FrameBuffer *buffer)\n{\n\tRPi::Stream *stream = nullptr;\n\tint index = 0;"}, {"source": "queue/collect", "sha256": "9da8349b91867ec63c16c316deb8e09839cffe879ed3dddcee5b49b4ac76c4e3", "quote": "if (!isRunning())\n\t\treturn;"}, {"source": "queue/collect", "sha256": "9da8349b91867ec63c16c316deb8e09839cffe879ed3dddcee5b49b4ac76c4e3", "quote": "for (RPi::Stream &s : cfe_) {\n\t\tindex = s.getBufferId(buffer);\n\t\tif (index) {\n\t\t\tstream = &s;\n\t\t\tbreak;\n\t\t}\n\t}"}, {"source": "queue/collect", "sha256": "9da8349b91867ec63c16c316deb8e09839cffe879ed3dddcee5b49b4ac76c4e3", "quote": "/* If the last CFE job has completed, we need a new job entry in the queue. */\n\tif (cfeJobQueue_.empty() || cfeJobComplete(cfeJobQueue_.back()))\n\t\tcfeJobQueue_.push({});"}, {"source": "queue/collect", "sha256": "9da8349b91867ec63c16c316deb8e09839cffe879ed3dddcee5b49b4ac76c4e3", "quote": "CfeJob &job = cfeJobQueue_.back();"}, {"source": "queue/collect", "sha256": "9da8349b91867ec63c16c316deb8e09839cffe879ed3dddcee5b49b4ac76c4e3", "quote": "/* The buffer must belong to one of our streams. */\n\tASSERT(stream);"}, {"source": "queue/collect", "sha256": "9da8349b91867ec63c16c316deb8e09839cffe879ed3dddcee5b49b4ac76c4e3", "quote": "job.buffers[stream] = buffer;"}]}, {"id": "run", "label": "tryRunPipeline: Idle이고 요청이 있으며 큐 앞 작업이 완료돼야 진행합니다.", "label_en": "tryRunPipeline: Proceeds only when Idle, a request is available, and the job at the front of the queue is complete.", "shape": "box", "evidence": [{"source": "queue/run", "sha256": "80980e6b38a8a0892b238a3c66ab08d2e5d6f458229400e17e09a06db2655031", "quote": "void PiSPCameraData::tryRunPipeline()\n{\n\t/*\n\t * If any of our request or buffer queues are empty, we cannot proceed.\n\t * Also, check that the next job is complete and ready to run.\n\t */\n\tif (state_ != State::Idle || requestQueue_.empty() ||\n\t    cfeJobQueue_.empty() || !cfeJobComplete(cfeJobQueue_.front()))\n\t\treturn;"}]}], "edges": [{"from": "question", "to": "collect", "label": "버퍼를 모을 때", "label_en": "When collecting buffers", "evidence": [{"source": "queue/collect", "sha256": "9da8349b91867ec63c16c316deb8e09839cffe879ed3dddcee5b49b4ac76c4e3", "quote": "void PiSPCameraData::cfeBufferDequeue(FrameBuffer *buffer)\n{\n\tRPi::Stream *stream = nullptr;\n\tint index = 0;"}, {"source": "queue/collect", "sha256": "9da8349b91867ec63c16c316deb8e09839cffe879ed3dddcee5b49b4ac76c4e3", "quote": "/* If the last CFE job has completed, we need a new job entry in the queue. */\n\tif (cfeJobQueue_.empty() || cfeJobComplete(cfeJobQueue_.back()))\n\t\tcfeJobQueue_.push({});"}, {"source": "queue/collect", "sha256": "9da8349b91867ec63c16c316deb8e09839cffe879ed3dddcee5b49b4ac76c4e3", "quote": "CfeJob &job = cfeJobQueue_.back();"}, {"source": "queue/collect", "sha256": "9da8349b91867ec63c16c316deb8e09839cffe879ed3dddcee5b49b4ac76c4e3", "quote": "job.buffers[stream] = buffer;"}]}, {"from": "question", "to": "run", "label": "실행을 판단할 때", "label_en": "When deciding whether to run", "evidence": [{"source": "queue/run", "sha256": "80980e6b38a8a0892b238a3c66ab08d2e5d6f458229400e17e09a06db2655031", "quote": "void PiSPCameraData::tryRunPipeline()\n{\n\t/*\n\t * If any of our request or buffer queues are empty, we cannot proceed.\n\t * Also, check that the next job is complete and ready to run.\n\t */\n\tif (state_ != State::Idle || requestQueue_.empty() ||\n\t    cfeJobQueue_.empty() || !cfeJobComplete(cfeJobQueue_.front()))\n\t\treturn;"}]}], "producer": "cli/codex/gpt-6.1-terra"}, "producer": "cli/codex/gpt-6.1-terra", "generation_commit": "cc00c9690257ca82f311a62af3a7c5d7056cfe3b", "citation_binding_policy": "identifier-and-guard-boundaries-v2", "reused": false}}, "body_sha256": "403d8c37c1dbe6c2154c14e98fe95d7d312407238e5533850f6145f7312be1d2"}
---

# PiSP가 다음 프레임을 처리할 수 있는 조건

**PiSP에서 다음 프레임을 처리하지 못할 때 어떤 버퍼와 요청이 준비됐는지 확인하세요.**



## 새 버퍼를 넣을 때와 실행할 때 확인하는 작업

`PiSPCameraData::tryRunPipeline()`은 상태가 `State::Idle`이 아니거나 요청 큐 또는 CFE 작업 큐가 비어 있으면 반환합니다. 두 큐에 항목이 있으면 CFE 큐의 앞 작업을 검사하며, `Output0`과 `Stats` 버퍼가 모두 있고 `sensorMetadata_`가 켜진 경우에는 `Embedded` 버퍼도 있어야 해당 작업이 완료된 것으로 판단합니다. 앞 작업이 완료되지 않았으면 반환하며, 앞 작업이 완료되고 뒤 작업이 미완성이더라도 뒤 작업의 완성 여부는 이 실행 판단에 사용하지 않습니다. `PiSPCameraData::cfeBufferDequeue()`는 실행 중일 때 CFE 큐가 비었거나 뒤 작업이 완료되었으면 새 작업을 추가한 뒤 큐의 뒤 작업에 버퍼를 기록합니다. `src/libcamera/pipeline/rpi/pisp/pisp.cpp:2334`, `src/libcamera/pipeline/rpi/pisp/pisp.cpp:837`, `src/libcamera/pipeline/rpi/pisp/pisp.cpp:1715`

<!-- sdd:visual:cfe-queue -->
### CFE 작업 큐의 앞과 뒤를 확인하는 조건

```mermaid
flowchart TB
%% sdd:translations {"cfeBufferDequeue: 실행 중 <br/>큐가 비었거나 뒤 작업이 <br/>완료되면 새 작업을 <br/>추가하고, 뒤 작업에 CFE <br/>스트림 버퍼를 저장합니다.": "cfeBufferDequeue: While <br/>running, adds a new job if <br/>the queue is empty or the <br/>back job is complete, and <br/>stores the CFE stream <br/>buffer in the back job.", "tryRunPipeline: Idle이고 <br/>요청이 있으며 큐 앞 작업이 <br/>완료돼야 진행합니다.": "tryRunPipeline: Proceeds <br/>only when Idle, a request <br/>is available, and the job <br/>at the front of the queue <br/>is complete.", "버퍼를 모을 때": "When collecting buffers", "실행을 판단할 때": "When deciding whether to run", "언제 어느 쪽 작업을 <br/>확인할까요?": "Which end do we check and <br/>when?"}
  v_question["언제 어느 쪽 작업을 <br/>확인할까요?"]
  v_collect["cfeBufferDequeue: 실행 중 <br/>큐가 비었거나 뒤 작업이 <br/>완료되면 새 작업을 <br/>추가하고, 뒤 작업에 CFE <br/>스트림 버퍼를 저장합니다."]
  v_run["tryRunPipeline: Idle이고 <br/>요청이 있으며 큐 앞 작업이 <br/>완료돼야 진행합니다."]
  v_question -->|"버퍼를 모을 때"| v_collect
  v_question -->|"실행을 판단할 때"| v_run
```

[Mermaid 원문](index.cfe-queue.mmd)

??? note "그림 근거와 확인 범위"
    버퍼를 모으는 작업과 실행 여부를 판단하는 작업은 어떻게 다릅니까?
    
    소스에 연결한 설계 해석입니다. 자동 연결 검사는 의미 승인이나 기기 실행 검증이 아닙니다.
    
    LLM 그림 초안 · 사람 검토 전
    
    작성 모델: `cli/codex/gpt-6.1-terra`
    
    | 요소·전이 | 소스 근거 |
    |---|---|
    | <span data-sdd-label-en="Which end do we check and when?">언제 어느 쪽 작업을 확인할까요?</span> | [src/libcamera/pipeline/rpi/pisp/pisp.cpp:1715](#source-b86f35f5f77e5f05) · [src/libcamera/pipeline/rpi/pisp/pisp.cpp:2334](#source-c9d70ae5c2c4998e) |
    | <span data-sdd-label-en="cfeBufferDequeue: While running, adds a new job if the queue is empty or the back job is complete, and stores the CFE stream buffer in the back job.">cfeBufferDequeue: 실행 중 큐가 비었거나 뒤 작업이 완료되면 새 작업을 추가하고, 뒤 작업에 CFE 스트림 버퍼를 저장합니다.</span> | [src/libcamera/pipeline/rpi/pisp/pisp.cpp:1715](#source-b86f35f5f77e5f05) |
    | <span data-sdd-label-en="tryRunPipeline: Proceeds only when Idle, a request is available, and the job at the front of the queue is complete.">tryRunPipeline: Idle이고 요청이 있으며 큐 앞 작업이 완료돼야 진행합니다.</span> | [src/libcamera/pipeline/rpi/pisp/pisp.cpp:2334](#source-c9d70ae5c2c4998e) |
    | <span data-sdd-label-en="When collecting buffers">버퍼를 모을 때</span> | [src/libcamera/pipeline/rpi/pisp/pisp.cpp:1715](#source-b86f35f5f77e5f05) |
    | <span data-sdd-label-en="When deciding whether to run">실행을 판단할 때</span> | [src/libcamera/pipeline/rpi/pisp/pisp.cpp:2334](#source-c9d70ae5c2c4998e) |
<!-- /sdd:visual:cfe-queue -->

근거 원문: [src/libcamera/pipeline/rpi/pisp/pisp.cpp:837](#source-1f5fa7bea7cf3de8) · [src/libcamera/pipeline/rpi/pisp/pisp.cpp:1715](#source-b86f35f5f77e5f05) · [src/libcamera/pipeline/rpi/pisp/pisp.cpp:2334](#source-c9d70ae5c2c4998e)

??? note "설계 질문과 검증 범위"
    질문별 답변과 근거 연결을 검사했습니다. 의미와 실행 결과는 사람 검토가 필요합니다.
    
    | 설계 질문 | 설명 위치 | 확인 범위 |
    |---|---|---|
    | PiSP가 실행을 보류하면 CFE 큐의 어느 작업과 어떤 버퍼를 확인해야 합니까? | [새 버퍼를 넣을 때와 실행할 때 확인하는 작업](#새-버퍼를-넣을-때와-실행할-때-확인하는-작업) | 코드 근거와 설명 연결 |

## 소스 근거

같은 발췌는 한 번만 싣습니다. 필요한 원문을 펼쳐 설명과 대조하세요.

<a id="source-1f5fa7bea7cf3de8"></a>

??? note "소스 근거: src/libcamera/pipeline/rpi/pisp/pisp.cpp:837"
    `src/libcamera/pipeline/rpi/pisp/pisp.cpp:837`에서 시작하는 발췌입니다. 종료 줄은 842이며, 아래 원문을 설명과 대조할 수 있습니다.
    
    SHA-256: `682ace33c9b5cee865b9e9db42ae027111fc3312dabe5bf5d5f0259f5f71ee31`
    
    ```text
    bool cfeJobComplete(const CfeJob &job) const
    	{
    		return job.buffers.count(&cfe_[Cfe::Output0]) &&
    		       job.buffers.count(&cfe_[Cfe::Stats]) &&
    		       (!sensorMetadata_ ||
    			job.buffers.count(&cfe_[Cfe::Embedded]));
    ```

<a id="source-b86f35f5f77e5f05"></a>

??? note "소스 근거: src/libcamera/pipeline/rpi/pisp/pisp.cpp:1715"
    `src/libcamera/pipeline/rpi/pisp/pisp.cpp:1715`에서 시작하는 발췌입니다. 종료 줄은 1744이며, 아래 원문을 설명과 대조할 수 있습니다.
    
    SHA-256: `9da8349b91867ec63c16c316deb8e09839cffe879ed3dddcee5b49b4ac76c4e3`
    
    ```text
    void PiSPCameraData::cfeBufferDequeue(FrameBuffer *buffer)
    {
    	RPi::Stream *stream = nullptr;
    	int index = 0;
    
    	if (!isRunning())
    		return;
    
    	for (RPi::Stream &s : cfe_) {
    		index = s.getBufferId(buffer);
    		if (index) {
    			stream = &s;
    			break;
    		}
    	}
    
    	/* If the last CFE job has completed, we need a new job entry in the queue. */
    	if (cfeJobQueue_.empty() || cfeJobComplete(cfeJobQueue_.back()))
    		cfeJobQueue_.push({});
    
    	CfeJob &job = cfeJobQueue_.back();
    
    	/* The buffer must belong to one of our streams. */
    	ASSERT(stream);
    
    	LOG(RPI, Debug) << "Stream " << stream->name() << " buffer dequeue"
    			<< ", buffer id " << index
    			<< ", timestamp: " << buffer->metadata().timestamp;
    
    	job.buffers[stream] = buffer;
    ```

<a id="source-c9d70ae5c2c4998e"></a>

??? note "소스 근거: src/libcamera/pipeline/rpi/pisp/pisp.cpp:2334"
    `src/libcamera/pipeline/rpi/pisp/pisp.cpp:2334`에서 시작하는 발췌입니다. 종료 줄은 2347이며, 아래 원문을 설명과 대조할 수 있습니다.
    
    SHA-256: `80980e6b38a8a0892b238a3c66ab08d2e5d6f458229400e17e09a06db2655031`
    
    ```text
    void PiSPCameraData::tryRunPipeline()
    {
    	/*
    	 * If any of our request or buffer queues are empty, we cannot proceed.
    	 * Also, check that the next job is complete and ready to run.
    	 */
    	if (state_ != State::Idle || requestQueue_.empty() ||
    	    cfeJobQueue_.empty() || !cfeJobComplete(cfeJobQueue_.front()))
    		return;
    
    	CfeJob &job = cfeJobQueue_.front();
    
    	/* Take the first request from the queue and action the IPA. */
    	Request *request = requestQueue_.front();
    ```

??? note "근거와 검토 정보"
    - 생성 방식: 추출 사실과 LLM 설명
    - 검증 범위: 표·그림은 facts로 만들고 설명은 LLM이 작성합니다. 인용·문장 및 설정된 구조 검사를 적용합니다.
    - 근거 파일: `src/libcamera/pipeline/rpi/pisp/pisp.cpp`
    - 근거 수준: 코드 확인 (정적 분석, simple_compdb 구성, commit `cc00c96902`)
    - 자동 검사 (인용·문장 및 설정된 구조 검사): 통과
    - 검토 상태 기록일: 2026-12-16 · 사람 검토 전

다음 단계: [PiSP의 실행 조건 코드](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/src/libcamera/pipeline/rpi/pisp/pisp.cpp#L2334-L2347)
