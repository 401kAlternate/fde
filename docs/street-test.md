# Street test: synthetic adversarial routing

Ten manually labeled synthetic examples evaluated using a JavaScript reproduction of the Python classifier regex rules. This is not a Python runtime test or a customer trial.

| Message | Expected | Predicted |
|---|---|---|
| My card was declined | billing | general |
| Cannot sign in | technical | general |
| The app freezes | technical | general |
| Where is my order? | general | general |
| Please refund me | billing | billing |
| Password reset failed | technical | technical |
| I have no billing issue but cannot login | technical | billing |
| I was charged twice | billing | billing |
| How do I change my address? | general | general |
| The website shows an error | technical | technical |

Result: 6/10. Failure modes: vocabulary gaps and negation with billing-first precedence. Preserve this set as a regression benchmark; do not treat it as independent validation after tuning. Database contention, production traffic and customer ROI remain untested.
