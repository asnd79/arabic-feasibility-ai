# Tax-loss carryforward reconciliation

When the optional generic tax-loss carryforward scenario is enabled, each annual model row reports EBIT, tax loss used, and the closing tax-loss balance.

The annual roll-forward identity is:

`Closing balance = Opening balance + max(0, -EBIT) - Tax loss used`

The reconciliation helper validates this identity year by year and rejects incomplete, negative, non-finite, or inconsistent schedules. The bilingual PDF/Excel report summary exposes cumulative losses generated, cumulative losses used, and the closing balance; the annual table retains the year-by-year audit trail.

This is a generic uncapped, non-expiring scenario assumption. It is not a statement of Egyptian, Saudi, or any other jurisdiction's tax law. Local tax treatment, utilization limits, expiry, ownership-change rules, and deferred-tax accounting require jurisdiction-specific professional review.

When carryforward is disabled, existing annual tax calculations remain unchanged and the report summary shows zero loss-pool totals.


## Schedule integrity

The audit also requires each row to carry its expected sequential integer year (1 through the project horizon). This prevents a schedule with duplicated, skipped, reordered, or boolean year labels from being accepted as a complete annual roll-forward. The model's generated rows already use this convention; no existing persisted project schema is changed.


## Strict utilization limit

The audit does not apply a positive tolerance when checking whether tax losses used exceed the opening pool or current positive EBIT. Even a very small overuse is rejected; reconciliation tolerance is reserved for comparing the reported closing balance with the computed roll-forward, not for authorizing additional tax deductions.
