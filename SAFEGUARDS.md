# When should an integration go live?

**Require a sandbox run for every new integration and every change.** CloudEagle should run it automatically. An IT admin can decide whether a cancelled meeting counts as usage without having to read Python or set up a second Calendly account.

A successful API response can still produce a costly mistake. If the connector reads only the first page of meetings, active employees may appear to have unused seats. The release decision should depend on the people and counts the connector returns.

## What the admin reviews

| Step | What must be true before continuing |
|---|---|
| Plan | Show what will be read, why each permission is needed and which documentation supports it. Ask how to count cancelled meetings and meetings with two hosts. Stop if the plan requests write access or the supporting quotes cannot be verified. |
| Access | Use read-only permissions. Keep credentials in a vault and give the generated code a temporary stand-in. Route requests through a gateway that allows only the approved API host and endpoints. Exclude guest details and meeting notes. |
| Sandbox | Inspect all six code files, then run them in isolation against 1,000 fictional people. Compare the results with known answers. Allow up to three repair attempts, rerunning the checks after each attempt. Escalate unresolved failures to a person. |
| Preview and approval | After the customer authorizes a limited read, show a small sample and the fields excluded. A second admin reviews the permissions, counts, test evidence and exact version. Changing that version requires a fresh review. |
| Rollout | Start with 25 people for one day. Compare people, meetings and admin counts with the source. Expand only when the counts agree. Keep the previous version available for rollback. |

## What the eight checks prove in the practice account

The [test runner](prototype/builder/checks.py) compares the connector’s output with the [practice data](prototype/builder/practice.py) and the [gateway’s request log](prototype/builder/gateway.py).

1. Recover when the simulated login expires.
2. Read every page and return each expected person exactly once.
3. Match meeting counts, roles and last activity under the chosen rules.
4. Handle rate limits without repeated immediate requests.
5. Recover from a dropped connection and a temporary service error.
6. Keep guest details out of the result.
7. Make read-only requests to the approved Calendly host.
8. Keep tokens and email addresses out of logs.

## When a live sync looks wrong

The [prototype](prototype/builder/flow.py) pauses on a failed read, zero usage across a nonempty team, or a drop of more than 20% in the number of people. It keeps the last good results. For example, a drop from 248 to 190 people warrants review before anyone acts on the seat list.

In production, notify the owner, mark the data as stale and suspend any automated seat changes. Offer a rollback or a repair that goes through the same checks and approval. Record who approved each version and when it ran.

## Where the demo stops

Use the **Practice account** for evaluation. Maya and Daniel are switchable roles in one browser. The pilot runs immediately. A real deployment needs separate authenticated approvers, enforced limits on source reads, a persistent audit trail and managed credential storage. The optional token path keeps the token in server memory, and a 25-row preview does not limit how many records a real API call retrieves.

The [local runner](prototype/builder/sandbox.py) selects macOS Seatbelt or Linux Bubblewrap when available. Its plain subprocess fallback lacks OS isolation. Production should refuse to execute if isolation is unavailable. The practice run demonstrates the workflow with synthetic data. Real customer access and other providers remain untested.
