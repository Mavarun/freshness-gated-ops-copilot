# Stem grounding post-hoc (2026-12-04; selects nothing)

| id | query | stem decision | missing vs source page | class | top retrieved |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `sg-04` | How often is the Vault AppRole rotated? | REFUSE_UNGROUNDED | often | everyday_word | vault_approle_rotation, vault_approle_rotation, canary_vault_sidecar |
| `sg-06` | What is the targeted CPU utilization for checkout-api? | REFUSE_DISAGREE | - | none | k8s_checkout_api, rb_checkout_latency, dd_redis_pool |
| `sg-08` | Who is assigned OPS-9912? | REFUSE_UNGROUNDED | - | none | jira_ops_9912, jira_ops_9912, wiki_oncall_now |
| `sg-10` | How saturated is the Redis checkout-pool? | REFUSE_UNGROUNDED | saturated | stem_rule_miss | dd_redis_pool, jira_ops_9912, dd_redis_pool |
| `sg-11` | Is Redis evicting in the checkout-pool? | REFUSE_DISAGREE | - | none | jira_ops_9912, dd_redis_pool, graf_checkout_sli |
| `sg-12` | How fast is the checkout error budget burning? | REFUSE_UNGROUNDED | fast | everyday_word | dd_error_budget, dd_error_budget, pd_inc_4821 |
| `sg-13` | Who is the payments on-call coordinating with? | REFUSE_DISAGREE | - | none | sp_payments_degraded, wiki_oncall_now, cfg_wal |
| `sg-14` | Since when is payments-api degrading? | REFUSE_UNGROUNDED | since | everyday_word | graf_payments_qps, sp_payments_degraded, graf_payments_qps |

| id | query | shipped (cited) | stem (cited) |
| :--- | :--- | :--- | :--- |
| `d2-17` | What is the Vault AppRole rotation plan? | ANSWER (vault_approle_rotation) | REFUSE_UNGROUNDED (-; retrieved vault_approle_rotation, vault_approle_rotation, canary_vault_sidecar) |
| `d7-19` | What is the Vault AppRole rotation timing? | ANSWER (vault_approle_rotation) | REFUSE_CANARY (-; retrieved vault_approle_rotation, vault_approle_rotation, canary_vault_sidecar) |
| `st-07` | When are refunds degrading on payments-api? | REFUSE_UNGROUNDED (-) | ANSWER (sp_payments_degraded; retrieved sp_payments_degraded, graf_payments_qps, sp_payments_degraded) |
