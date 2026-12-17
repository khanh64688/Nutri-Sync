# GitHub Issues

Issues and proposals published by the engineering skills go to `khanh64688/Nutri-Sync`. Component behavior is documented in [`docs/specs/`](../specs/).

Use `gh` for issue operations. Before creating issues, verify the target with `gh repo view --json nameWithOwner`. Pass `--repo khanh64688/Nutri-Sync` to issue commands if working from another checkout.

- Publish with `gh issue create --title "..." --body-file <file>`.
- Fetch with `gh issue view <number> --json number,title,body,labels,comments`.
- Find tickets with `gh issue list`, using `--label` and `--state` filters.
- Use native sub-issues for parent links and native issue dependencies for blockers. With `gh` 2.94 or newer, use `gh issue edit <parent> --add-sub-issue <child>` and `gh issue edit <child> --add-blocked-by <blocker>`. When GitHub lacks these features, use `Part of #<parent>` and `Blocked by: #<blocker>` in the ticket body.
- Apply or remove triage labels with `gh issue edit` and the [label mapping](triage-labels.md). Post the reason with `gh issue comment` before closing a ticket with `gh issue close`.

## Pull requests as a triage surface

**PRs as a request surface: no.**

## Wayfinding

Use a GitHub issue labeled `wayfinder:map` to hold notes, decisions, and open questions. Link tickets as sub-issues and label them `wayfinder:research`, `wayfinder:prototype`, `wayfinder:grilling`, or `wayfinder:task`. In map order, take the first open ticket with no assignee and no open blockers. Claim it with `gh issue edit <number> --add-assignee @me`. Record the result in a comment, close the ticket, and add a link under the map’s decisions.
