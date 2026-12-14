# Project progress and handoff

**Last updated 13 December 2026.** Phases 1 and 2 are verified locally. Phase 3 is verified locally and against live Azure. **Current stage is Phase 4, Step 4.1, manual deployment and validation of the grounded-answer chat model.** The user has received the deployment instructions. The chat deployment and its structured-output test remain unverified. Neither `.env` nor `.env.example` currently contains `AZURE_OPENAI_CHAT_DEPLOYMENT`, based on a check of variable names only.

Read `AGENTS.md` for the original brief, architecture, phase scope, and acceptance criteria. The separate authoritative client problem statement remains outstanding. No reviewer scores, end-to-end core acceptance results, or production compliance claims have been recorded.

## Stage history and test evidence

| Stage | Status | Evidence and outcome |
| --- | --- | --- |
| 1.1–1.2 · Windows setup and dependencies | Verified locally | Python 3.12.6 and an isolated `.venv` were verified. All six direct packages imported and `pip check` passed. |
| 1.3 · FastAPI and schemas | Verified locally | Live health returned HTTP 200. Valid chat input returned HTTP 200 with a trimmed acknowledgement. Whitespace-only input returned 422. In-process checks also covered mixed-language text, 2,000-character boundaries, missing and invalid fields, and unexpected account-ID input. |
| 1.4 · Streamlit and environment settings | Verified locally | Streamlit and FastAPI health endpoints responded. AppTest using the saved frontend exercised the acknowledgement and invalid input against live FastAPI. Additional tests covered unreachable API and invalid timeout settings. The misplaced local config files were moved into the project root and the empty sample was repaired. |
| 2.1–2.2 · Approved synthetic knowledge | Verified locally | Two approved documents contain 11 complete units, four shared across prepaid and postpaid. The data-pack expiry, roaming allowance/expiry, and support-hours boundaries were checked. |
| 2.3 · Negative knowledge examples | Verified locally | Three cases cover expired evidence, two current prices in conflict, and incomplete eSIM information. Baseline source references, archive dates, and the INR 299 versus INR 349 conflict were checked. The cases are outside the normal corpus. |
| 2.4 · Synthetic accounts | Verified locally | Three profiles cover active prepaid, active postpaid, and suspended prepaid. Checked unique scopes and IDs, known plan and subscription references, invoice due dates and outstanding amounts, and suspended-line ineligibility. |
| 3.1–3.2 · Azure services | Verified on Azure for the required connectivity | Search admin access returned HTTP 200. The suggested OpenAI deployment alias `telecom-embedding-large` returned HTTP 404 `DeploymentNotFound`. The resource responded successfully with `text-embedding-3-large`, so only the deployment variable was corrected in `.env` and `.env.example` and then reverified. |
| 3.3 · Configuration and loader | Verified locally | Saved modules matched the reviewed implementation and loaded 2 documents and 11 units. Tests rejected blank answers, invalid dates and scopes, duplicate IDs and versions, bad provenance, and insecure Azure URL schemes. Tested credential masking with fake values. |
| 3.4 · Selection and embedding | Verified locally and on Azure | The fixed date `2026-12-13` selected 11 current approved units. Local cases covered draft, expired, and future exclusion, version precedence, shared scope, exact text, response ordering, dimensions, and duplicate indexes. The saved code generated 11 live Azure embeddings of 3,072 dimensions in one batch. |
| 3.5 · Search upload | Verified on Azure | User ran ingestion. A read-only query returned HTTP 200 and 11 visible records, with exact text, scopes, versions, and source fields matching the expected units. Isolated tests covered create, same-snapshot reuse, incompatible snapshot refusal, and per-item failure in a partial response. |
| 3.6 · Hybrid retrieval | Verified locally and on Azure | Five live tests returned the intended prepaid pack, postpaid plan, and shared support-hours article, plus zero hits for an absent version and a pre-effective date. Returned evidence matched the saved corpus. The saved retrieval module matched the live-tested reference and passed import and filter checks. |
| 4.1 · Structured chat deployment | In progress | Portal instructions and smoke test supplied. Await deployment, local alias configuration, and a successful live structured chat response. |
| 4.2 and later | Pending | Grounded evidence selection and response validation come next. Nemotron, fallback routing, Cosmos DB, mock account REST integration, confirmation journeys, handover, full Streamlit, enterprise work, deployment, and final evaluation remain pending. |

During the documentation handoff, a fresh local check again reported Python 3.12.6, no broken package requirements, 2 documents and 11 complete units, and 11 publishable units as of 13 December 2026. Azure results in the table reflect the recorded live runs, not a new remote run during this handoff.

## Existing files and roles

| Path | Purpose |
| --- | --- |
| `AGENTS.md` | Project requirements, architecture, milestone plan, acceptance criteria, and working instructions. |
| `PROGRESS.md` | Current handoff, evidence, unresolved checks, and requirement traceability. |
| `requirements.txt` | Direct dependencies for FastAPI, Uvicorn, Pydantic, Pydantic Settings, Streamlit, and HTTPX. |
| `.env.example`, `.env`, `.gitignore` | Public configuration template, ignored per-machine configuration, and exclusions for `.venv`, `.env`, and Python caches. Restore secrets privately on the other workstation. |
| `backend/main.py`, `backend/schemas.py` | Minimal async `/health` and `/chat` routes and their request/response contracts. Chat still returns a transport acknowledgement. |
| `backend/config.py` | Typed Azure OpenAI settings and separate Azure Search ingestion and runtime credential settings. |
| `backend/services/embeddings.py` | Async Azure OpenAI v1 embedding client with model, order, dimensions, and response-index checks. |
| `backend/services/retrieval.py` | Async hybrid retrieval using the query key, OData filters, typed evidence, and a CLI. |
| `frontend/app.py` | Streamlit foundation test screen with an async HTTPX call bridged by `asyncio.run`, local URL/timeout settings, and friendly transport errors. |
| `ingestion/knowledge.py` | Pydantic knowledge validation and loading of `data/knowledge/*.json` with source-path and duplicate-version checks. |
| `ingestion/prepare.py` | Approval/date/version selection, complete knowledge-unit preparation, dry run, and asynchronous embedding batches. |
| `ingestion/ingest.py` | Creates and validates an Azure Search snapshot, maps knowledge to index fields, and uploads with per-document outcome checks. |
| `data/knowledge/plans-and-packs.v1.json` | Three approved plan and pack units. |
| `data/knowledge/policies-and-support.v1.json` | Eight approved policy, eligibility, support, and troubleshooting units. |
| `data/knowledge_validation/cases.json` | Isolated expired, conflicting, and incomplete evidence fixtures. |
| `data/accounts.json` | Three fictional seed accounts, with balances, invoices, subscription, eligibility, and varied line states. Phase 7 will expose them through REST. |

## Decisions that affect the next implementation

- `POST /chat` currently accepts a trimmed nonblank message of at most 2,000 characters and forbids extra fields. The 2,000-character limit is a prototype default. Full chat behavior will replace the acknowledgement through the normal FastAPI route in later work.
- Knowledge source IDs are stable. The document version and unit ID identify the exact answer. Source metadata carries the publisher and repository-relative source path. Quotes, prices, validity, earlier-expiry conditions, and step ordering survive unchanged in the original unit text.
- Each complete FAQ or procedure is one semantic chunk. Embedding input is the question plus the original answer. The indexed record retains the originals separately. Scope `all` expands to the scopes declared by the document. Effective dates are inclusive and indexed as midnight UTC markers for date comparisons.
- Selecting a publishable corpus picks the highest approved and effective version per document ID. Separate document IDs can represent conflicting evidence. The demo corpus uses INR, India Standard Time, and fixed synthetic snapshots. The index uses HNSW with cosine similarity and dimension 3072. Search service API version is `2025-09-01`. Embedding and chat REST endpoints use Azure OpenAI v1.
- Index record keys are hashes of document ID, version, and unit ID. An index description fingerprints schema and corpus. Re-running an identical snapshot reuses the same keys. A changed corpus or schema requires a new index name, preventing stale units from being mixed into an existing snapshot. Upload results are checked per document, including partial success. Prototype ingestion uses batches of 16 and a 30-second HTTPX timeout. Retrieval requests up to 20 vector candidates and defaults to 3 returned results with a 20-second timeout. These are prototype defaults and have not been benchmarked.
- Runtime uses the Azure Search query key with a service-scope filter. References come from document ID, version, unit ID, publisher, and source path. A search score ranks candidates. Phase 4 must validate that the selected source actually answers the question before presenting a claim. Use the separate negative fixtures to test missing and conflicting evidence without polluting the approved index.
- Seed amounts use INR minor units. Zero prepaid balance represents an actual zero, while `null` on postpaid represents an unavailable prepaid capability. Seed customer references and account IDs are synthetic identifiers. Phase 7 must derive scope from verified server-side identity and use eligibility data as a starting point for runtime decisions.

## Azure inventory and open checks

| Resource or deployment | Status |
| --- | --- |
| Project resource group `rg-telecom-ai-dev` | User showed it in Azure Portal. The exact subscription identifier is kept outside this documentation. |
| Azure OpenAI `telecom-openai-dev-southindia-01` | South India resource verified through live requests. Embedding deployment `text-embedding-3-large` is active and returned 3,072 dimensions. Its earlier alias mismatch is resolved. |
| Azure AI Search and index `telecom-knowledge-v1` | Admin and distinct read-only query credentials passed live checks. The index has 11 matching documents. Search region and tier were not independently recorded. Free was recommended. Record Portal confirmation when available. |
| Chat deployment `telecom-grounded-chat` | Proposed `gpt-5.4-mini`, Global Standard, on the existing South India resource. Portal deployment, quota and credit eligibility, local config, and structured-output response remain to be confirmed. Global deployment processing can occur outside the resource region. |
| Nemotron and configured Foundry fallback | Pending Phase 5. Confirm availability, tool-use capability, quota, credit eligibility, and cost. Assess the Phase 4 chat deployment as fallback. |
| Cosmos DB for NoSQL | Pending Phase 6. Serverless is a candidate for intermittent prototype traffic. |
| API Management, Key Vault, Azure Monitor, Application Insights, Log Analytics, messaging provider | Pending Phase 12. Choose the gateway tier only after checking required policies and diagnostics. Live provider integration depends on credentials. |
| AKS and reachable container registry | Pending Phase 13. Consider Azure Container Registry if a suitable registry is unavailable. Include worker-node costs in the deployment estimate. |

Current blockers are the unverified Phase 4 chat deployment and the unavailable separate authoritative client document. Tests for full evidence sufficiency, response faithfulness, and instruction-like retrieved text are pending Phase 4. Final human review, end-to-end security tests, and agreed-load performance targets remain pending their phases. Subscriptions, billing, eligibility, and handover fixtures are synthetic.

## Resume on either computer

1. Open the directory containing `AGENTS.md` and `requirements.txt` in VS Code. Copy source, fixtures, root documentation, and the configuration template to the other machine. Leave the old `.venv` and caches behind. You can recreate `.env` privately on the new machine using the same Azure resources and environment variable names.
2. Run these setup commands once for a fresh Windows environment. Select the new `.venv\Scripts\python.exe` through **Python: Select Interpreter** in VS Code.

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
   .\.venv\Scripts\python.exe -m pip check
   ```

3. Restore local settings from `.env.example` and Azure Portal values through a secure channel. Normal settings are `TELECOM_API_BASE_URL`, `TELECOM_API_TIMEOUT_SECONDS`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_EMBEDDING_DEPLOYMENT`, `AZURE_SEARCH_ENDPOINT`, `AZURE_SEARCH_INDEX_NAME`, `AZURE_SEARCH_ADMIN_KEY`, and `AZURE_SEARCH_QUERY_KEY`. Add `AZURE_OPENAI_CHAT_DEPLOYMENT` once deployed. Keep endpoint values as base resource URLs. The validated embedding deployment is `text-embedding-3-large` and the existing index is `telecom-knowledge-v1`.
4. Optional local checks and demo commands:

   ```powershell
   .\.venv\Scripts\python.exe -m ingestion.knowledge
   .\.venv\Scripts\python.exe -m ingestion.prepare --as-of 2026-12-13 --dry-run
   .\.venv\Scripts\python.exe -m backend.services.retrieval "How long does Prepaid Data 49 last?" --scope prepaid --as-of 2026-12-13 --limit 1
   ```

   The retrieval command uses configured Azure services. Expect the `prepaid-data-49` FAQ from `TEL-KB-PLANS-PACKS` v1. For the local foundation demo, run `python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000` and `python -m streamlit run frontend/app.py --server.address 127.0.0.1 --server.port 8501` in separate terminals using the selected virtual-environment interpreter. The web demo is at `http://127.0.0.1:8501`.

## Exact next step · Phase 4, Step 4.1

1. In **Microsoft Foundry classic → View all resources → telecom-openai-dev-southindia-01 → Deployments**, check whether `telecom-grounded-chat` already exists. If it exists, confirm it is **Succeeded**. Otherwise the **user** selects **Deploy model → Deploy base model**, chooses `gpt-5.4-mini`, sets the deployment name to `telecom-grounded-chat`, selects Global Standard, and deploys with suitable quota. Record a Portal blocker if the model or quota is unavailable. Check current [Microsoft deployment instructions](https://learn.microsoft.com/en-us/azure/foundry-classic/openai/how-to/create-resource?pivots=web-portal) and [regional model availability](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability) before provisioning.
2. Add `AZURE_OPENAI_CHAT_DEPLOYMENT=telecom-grounded-chat` to `.env` and `.env.example`, adjusted to the actual deployment name. Reuse the existing Azure OpenAI base endpoint and API key if the deployment is on the same resource. Keep `.env` private.
3. Run this one-request structured-output check from PowerShell, or use it as the exact reference for a user-authorized check. The only request content is synthetic test text.

   ```powershell
   @'
   import json
   import os

   import httpx
   from dotenv import dotenv_values
   from backend.config import AzureOpenAISettings, PROJECT_ROOT

   settings = AzureOpenAISettings()
   values = dotenv_values(PROJECT_ROOT / ".env", encoding="utf-8-sig")
   name = "AZURE_OPENAI_CHAT_DEPLOYMENT"
   deployment = os.getenv(name) or values.get(name)
   if not deployment:
       raise SystemExit(f"Set {name} in .env.")

   endpoint = str(settings.endpoint).rstrip("/")
   try:
       response = httpx.post(
           f"{endpoint}/openai/v1/chat/completions",
           headers={"api-key": settings.api_key.get_secret_value()},
           json={
               "model": deployment,
               "messages": [
                   {"role": "user", "content": "Return a JSON object with ready set to true."}
               ],
               "max_completion_tokens": 512,
               "response_format": {
                   "type": "json_schema",
                   "json_schema": {
                       "name": "deployment_check",
                       "strict": True,
                       "schema": {
                           "type": "object",
                           "properties": {"ready": {"type": "boolean"}},
                           "required": ["ready"],
                           "additionalProperties": False,
                       },
                   },
               },
           },
           timeout=30.0,
       )
       response.raise_for_status()
   except httpx.HTTPStatusError as error:
       raise SystemExit(f"Chat deployment returned HTTP {error.response.status_code}.") from None
   except httpx.RequestError as error:
       raise SystemExit(f"Chat connection failed: {type(error).__name__}.") from None

   choice = response.json()["choices"][0]
   content = choice["message"].get("content")
   if choice.get("finish_reason") != "stop" or not content:
       raise SystemExit("Chat deployment returned no completed structured response.")
   result = json.loads(content)
   if not isinstance(result, dict) or set(result) != {"ready"} or result["ready"] is not True:
       raise SystemExit("Chat response did not match the expected JSON.")
   print(f"Azure OpenAI structured chat verified | deployment: {deployment} | ready: true")
   '@ | & '.\.venv\Scripts\python.exe' -
   ```

4. Expect `Azure OpenAI structured chat verified | deployment: telecom-grounded-chat | ready: true`. A 404 warrants checking the exact deployment name, resource endpoint, and provisioning state. A 429 warrants checking quota or rate limits. Record the actual status and move to **Phase 4, Step 4.2** only after verification or an explicit user deferral.
5. Step 4.2 will introduce the grounded-answer prompt and async model integration. Reuse `retrieve_knowledge()` and its typed `Evidence`. Validate evidence selection, exact-source references, and output before displaying claims. Design missing and conflicting evidence behavior and test the isolated Phase 2 fixtures plus instruction-like content. Keep this step distinct from Phase 5 intent routing.

## Requirement traceability

| ID | Requirement | Phase | Status and evidence |
| --- | --- | --- | --- |
| P-01 | Local Python, async FastAPI, typed schemas, environment settings and Streamlit HTTP call | 1 | Verified locally. See the foundation checks above. |
| P-02 | Synthetic telecom knowledge with approval, version, effective dates, provenance, negative cases and varied account profiles | 2 | Verified locally. See `data/knowledge/`, `data/knowledge_validation/cases.json`, and `data/accounts.json`. |
| P-03 | Live Search and Azure OpenAI embedding, ingestion, hybrid retrieval, filters and source preservation | 3 | Verified locally and on Azure. See the Phase 3 evidence above. |
| P-04 | Grounded answers with exact facts, steps, conditions and sources, plus missing/conflicting evidence handling and untrusted-document safeguards | 4, 11, 13 | In progress. Structured chat is pending. Evidence selection, output validation and adversarial content tests remain open. |
| P-05 | Nemotron primary intent and tool use with Azure AI Foundry fallback, including typos, shorthand and mixed-language input | 5, 11, 13 | Planned. Measure routing and test timeout, service failure, and invalid model output. |
| P-06 | Cosmos DB persistence and isolation, follow-ups, topic changes, ambiguity and safe updates | 6, 11, 13 | Planned. Test restart persistence, customer isolation and follow-up accuracy. |
| P-07 | Mock REST identity, scope, protected reads, catalog and eligibility | 7, 11, 13 | Planned. Test cross-account denials and authorized context on every protected read. |
| P-08 | Confirmation-based actions with eligibility, expiry, decline, replay and deduplication, and authoritative outcomes | 8, 11–13 | Planned. Verify explicit confirmation for every tested sensitive action and zero unsupported completion claims. |
| P-09 | Consent-based contextual handover with hours, availability, and verified queue state | 9, 11, 13 | Planned. Exercise consent, availability, operational context and queue acknowledgement. |
| P-10 | Full Streamlit identity, history, sources, buttons, streaming, errors, status and handover | 10, 11, 13 | Planned. Validate web journeys through FastAPI. |
| P-11 | Core replay, actual execution evidence, latency and gap report | 11 | Planned. Measure routing, context and failure outcomes and record core gaps. |
| P-12 | API Management, Key Vault, Azure Monitor, Application Insights, messaging adapter and live provider when available | 12–13 | Planned. Verify gateway, secret access, traces and transport. Track provider blockers. |
| P-13 | Bounded concurrency, advanced retries and timeouts, trace correlation, durable reconciliation, publishing and rollback, Responsible AI and reviewer workflows | 12–13 | Planned. Test reliability, load, traceability and repeatable rollback. |
| P-14 | Docker, AKS, repeatable deployment, testing pack, reports, technical/user/operations guidance | 13 | Planned. Validate deployment and original final deliverables under the current documentation scope. |
| P-15 | Final acceptance and separate operational metrics | 13 | Planned. Use the exact targets in `AGENTS.md`. Distinguish automated, live Azure, and reviewer evidence. Keep operational metrics and any remaining gaps visible. |
