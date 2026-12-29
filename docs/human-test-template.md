# Please test {{scope}} · {{candidate}}

**Why this checkpoint matters** — {{reason}}

**What changed** — [feature, affected behavior, relevant differences from the prior test]
**Time needed** — [estimate based on the verified steps]
**Verified environment** — [platform, version and how to confirm the candidate ID]
**Start** — [tested local URL or exact run command, setup and restart instructions]
**Test data** — [safe synthetic fixture and roles, how to switch roles and reset state]

For multiple apps, give one entry point, role and device per application. Identify
the frozen version set and explain which action should become visible in another app.

## Try these steps

| Criterion | Action | Expected |
| --- | --- | --- |
{{rows}}

**Failure and recovery** — [one tested failure, recovery and reset]

 For UI, check layout, ease of use, keyboard access and
agreed screen sizes. For a service, use a copyable example request and its expected response.
For a technical slice, give an observable smoke check and evidence to inspect.

**Please flag** any confusing steps, missing behavior or unexpected outcomes. Avoid private
data in screenshots. Include the step number, what happened and what you expected.

## Reply as {{tester}} via {{channel}}

- `APPROVE {{scope}} {{candidate}}`
- `CHANGES {{scope}} {{candidate}} — describe the changes`
- `REJECT {{scope}} {{candidate}} — describe the blocking issue`

**Evidence and shutdown** — [evidence location, how to stop the preview and known limitations]
