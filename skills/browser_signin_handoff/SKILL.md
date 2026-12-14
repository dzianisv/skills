# Browser Sign-In Handoff

## Recognize a failed sign-in

- Treat a sign-in attempt as failed when a saved login fill leaves the username field empty or leaves the password field empty.

- Treat a sign-in attempt as failed when the site rejects the fill or shows a verification challenge the agent cannot complete.

- Treat a sign-in attempt as failed when the filled account differs from the account the task named.

- Stop after the second failed attempt on the same sign-in page and do not start a third attempt.

## Name the account before the task starts

- Pass the exact account email the task needs as the task's account hint, taken from memory or the records.

- Never submit the credentials of the wrong account, even when the login agent already filled them in. (2026-12-13: the ReVid production release task filled the personal Google account instead of the developer account owner named in the assignment, and the user caught the wrong account.)

## Hand the tab to the user

- Leave the browser tab open on the sign-in page and do not close the tab or navigate away from it.

- Tell the user in short form which site needs sign-in and which single task will resume after sign-in.

- State plainly that no credentials were submitted and nothing in the account was changed when that is true.

- Ask the user to sign in personally in the live browser and to confirm when sign-in succeeds.

- Do not guess a verification code and do not search another mailbox for it unless the user names that mailbox.

## Resume after sign-in

- Resume only after the user confirms sign-in succeeded.

- Verify the signed-in state in the same tab before acting, and act only on the task the user already approved.

- If the user cannot sign in, report the task as blocked, leave the tab in place, and do not retry the login in a background loop.

- When the user says he cannot sign in at all, that is the blocked state itself — do not dispatch a browser sign-in task for that account; use the non-sign-in route (phone, in person) instead. (2026-12-14: two United MileagePlus browser checks dispatched after "I can't sign in. That is the problem"; both ended before opening the browser.)

## Available connectors

- [1Password](/opt/hatch/connectors/onepassword/CONNECTOR.md) for choosing a saved login when the browser sign-in flow offers one.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Ask the user to sign in before starting a browser task that will need account access when the task is long or time sensitive.

- Keep the resumed task to the one approved action so a fresh sign-in is not wasted on unrelated work.
