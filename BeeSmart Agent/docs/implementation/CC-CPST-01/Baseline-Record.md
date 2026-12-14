# CC-CPST-01 Baseline and Approval Record

| Item | Value |
|---|---|
| Project | Create Private Skill from Thread |
| CC | CC-CPST-01 v0.2 Frozen |
| Record date | 2026-12-13 |
| Source repository revision reviewed | 8242296 |
| User approval reference | User instruction in this conversation: “冻结文档，进入实施” |

## Frozen baselines

| Authority | Version | Status | Canonical file |
|---|---|---|---|
| SRS | v0.3 | Frozen | BeeSmart Agent/docs/design/create-private-skill-from-thread/SRS-BeeSmart-Agent-v0.3.md |
| DDD | N/A | Not triggered | This work adds no domain entity, lifecycle, or business invariant. |
| Technical Verification | N/A | Not triggered | The design reuses the existing Responses Conversation, Runtime, ORM, and Knowledge Catalog; source review confirmed the relevant persistence boundaries. |
| TDD | v0.2 | Frozen | BeeSmart Agent/docs/design/create-private-skill-from-thread/TDD-Create-Private-Skill-from-Thread-v0.2.md |
| Implementation Plan | v0.2 | Frozen; baseline validity VALID | BeeSmart Agent/docs/implementation/CC-CPST-01/Implementation-Plan-Create-Private-Skill-from-Thread-v0.2.md |
| Coding Contract | CC-CPST-01 v0.2 | Frozen | BeeSmart Agent/docs/design/create-private-skill-from-thread/CC-CPST-01-Create-Private-Skill-from-Thread-v0.2.md |

## Approved implementation boundary

- Add the Thread-header Create Skill button and its dedicated generation operation.
- Reuse the same Responses Conversation and existing Runtime transport.
- Reassemble only the necessary, currently authorized Thread Manifest knowledge, local attachments, and visible published Public Skill/Business Mapping candidate metadata.
- Generate Name, Description, Markdown Content, Public Skill reference suggestions, and Business Mapping reference suggestions.
- Prefill the existing Private Skill Document and Draft Version, then reuse existing editing, saving, publishing, versioning, and sharing.
- Validate with targeted automated and local integration tests after confirming the project Docker test environment and non-production database.
- Do not add a generation engine, extractor, knowledge validator, wizard, version mechanism, task-success gate, permission model, or Agent Security component.
- Do not modify unrelated Mapping, Skill, Prompt, model strategy, or product code.

## Authorization boundary

The instruction authorizes implementation and the targeted automated/local verification within CC-CPST-01. It does not identify a real CMR task or authorize transmitting its Odoo business data to an LLM. Any live model/CMR acceptance will be performed only after the specific task and required data-transfer authorization are confirmed.

## Gate result

**READY FOR IMPLEMENTATION.** The user explicitly froze the reviewed documents and authorized implementation. The local Docker/database readiness check is a prerequisite for database-changing test and upgrade commands; it does not block source edits that do not depend on that environment.
