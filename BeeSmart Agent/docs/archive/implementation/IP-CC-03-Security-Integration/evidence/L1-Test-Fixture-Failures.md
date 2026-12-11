# L1 测试夹具失败原始记录

本记录保留 CC-03 定向测试首次准备阶段的两次失败，未将其归类为产品安全缺陷。

## Attempt 1 — ORM insert hit legacy NOT NULL column

- Command: `docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' run --rm --no-deps odoo -d odoo18e_llm -u wd_agent --test-enable --test-tags /wd_agent:TestWdAgentSecurityIntegration --stop-after-init --http-port=8092 --max-cron-threads=0`
- Result: test setup aborted; `res.partner` INSERT received PostgreSQL `NotNullViolation` because the database retains `res_partner.autopost_bills NOT NULL`, but the active Registry has no such field.
- Relevant original diagnostic:

```text
ERROR: null value in column "autopost_bills" of relation "res_partner" violates not-null constraint
DETAIL: Failing row contains (..., CC03-HIDDEN-eefa372612, ...)
ERROR: setUpClass (odoo.addons.wd_agent.tests.test_security_integration.TestWdAgentSecurityIntegration)
ValueError: Invalid field 'autopost_bills' on model 'res.partner'
```

## Attempt 2 — attempted ORM workaround rejected by Registry

- Result: test setup aborted before tests ran.
- Relevant original diagnostic:

```text
KeyError: 'autopost_bills'
ValueError: Invalid field 'autopost_bills' on model 'res.partner'
```

- Resolution: the shared test DB schema was read-only inspected. Existing values are `ask`; the test fixture now conditionally sets a transaction-scoped SQL default for this unmodeled legacy column. The DDL is inside Odoo's test transaction and is rolled back with the test. No persistent database schema change was intended or retained.
