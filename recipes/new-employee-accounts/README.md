# Recipe: open accounts like a new employee

Every account your agents need is opened **for the business, on the agents' mailbox**, never as the owner. Every credential goes into a vault collection the agents can *use* without *reading*. Think of how a company onboards a hire: a work address, a badge for the doors they need, nothing from the boss's own wallet.

Needs [`../agent-email/`](../agent-email/) first: the accounts below sign up with that mailbox.

- **Tier:** free (your own agent follows the checklists); do-with-us (we sit in on connection day); do-for-you (we open and connect the accounts, you do the owner-only steps).
- **Time:** 1-2 hours to set up the vault and rules once; 10-30 minutes per service on its connection day.
- **Money:** a self-hosted Vaultwarden costs about $0-6 a month on hardware you have or a small server; hosted Bitwarden has a free tier and paid plans for shared collections (check current pricing, as of 2026-11 about $4-6 per user per month for teams). The services themselves cost what they cost: agents spend only under a budget you set.
- **Hardware:** one always-on machine to run the agents and the sync job.

## The pattern

1. **One mailbox, one identity.** The business account's login email is the agents' mailbox. Billing and legal owner may still be the owner's name where the service requires a person; the *login* is the business's.
2. **One vault, per-agent collections.** Make one collection per lane (for example `agents-core`, `agents-sales`, `agents-ops`), plus an **intake** collection agents can add to, plus an **owner-only** collection agents cannot see.
3. **A machine identity**, its own vault account, never the owner's. It gets read-only access to the agents' collections and edit access to the intake collection only.
4. **A sync step** copies selected items into a root-only env file that a wrapper (`<your-secret-wrapper>`) loads for one command. The agent runs the command and gets the result; it never sees the value. Output filters hide values, but they are a safety net, not the boundary.
5. **A name map**, kept by the agents, says which vault item id becomes which `UPPER_SNAKE` variable. Items not in the map are never exported, so the owner's personal logins in the same vault stay unreachable. `name_check.py` lints the map.
6. **Policy:** no agent reads a password, TOTP seed or recovery code. Say it plainly in the rules file. Know what is policy and what is enforcement: a root process that holds the machine identity can decrypt what that identity can see, so keep that identity's reach small.

## Least privilege

- An agent gets the collections for its lane and no others. The sales agent does not hold the payment-processor key; the payments agent does not hold the social-media login.
- Prefer the narrowest credential a service offers: a **restricted API key** (read-only or one resource) over a full key; a **service account** over a user login; an **OAuth app with named scopes** over a password.
- A key that can spend money has a cap at the service (a monthly limit, a hard stop), and a named human approves the cap.
- Intake is a backup, not a source. An item an agent created lands in intake; the owner moves it to a lane's collection to widen its use. That move is one click and is the audit trail.
- Never put a value in chat, git, a prompt or a log. Print only named, safe fields from any API response (never "the response minus the secret").

## Onboarding checklist (a new account)

- [ ] Name it: `UPPER_SNAKE`, one name per credential (`<SERVICE>_<PURPOSE>`, e.g. `PAYMENTS_RESTRICTED_KEY`).
- [ ] Open the account **for the business**, with the agents' mailbox as login and recovery that loops to nobody but the owner.
- [ ] Turn on 2FA. Authenticator app where possible; the TOTP seed goes in the owner-only collection or the one lane that needs it.
- [ ] Create the narrowest key or OAuth app; set any spending cap.
- [ ] Deposit the value into the vault (intake) from a file or the sign-up flow, **not** by pasting into chat.
- [ ] Add the name-map entry, run `name_check.py`, wait for the next sync, then confirm with a status call that prints names and a pass/fail only.
- [ ] Add a row to live facts: service, account, which mailbox, which collection, date, owner agent.
- [ ] Note the rotation date and who rotates it.

## Offboarding and rotation checklist

Use when an agent leaves a lane, a person who knew a credential leaves, a key may have leaked, or on schedule (every 90 days for keys that spend money, yearly for the rest).

- [ ] **Revoke first, reversible:** remove the name-map entry (or the vault item). It leaves the agents' copy at the next sync. Do not delete the vault item yet: it may be the only copy, and you may need it to sign in and rotate.
- [ ] **Rotate at the service:** make a new key, store it as a new vault item, map it. Do not reuse the burned name's value anywhere.
- [ ] **Prove the old one is dead:** one call with the old value must fail; one call with the new must succeed (print status only). Only then delete the old vault item.
- [ ] **Check where else it lives:** env files, deployed apps, CI secrets, a cached copy in an agent's home folder, git history. Redact in history where possible and rotate anyway.
- [ ] **Remove the agent's access:** take the lane's collection away from the machine identity if the whole lane is closed; archive the agent's session; close its sub-accounts.
- [ ] **Mark history, don't delete it:** record in live facts what was rotated, when, why; never the value.
- [ ] If the machine identity itself leaked, change its password and master credentials first, then everything it could see, owner-reviewed.

## Connection day: what each service needs

Do one service at a time. "Owner's hands" marks steps only a person can do.

| Service | Account | 2FA | Credential for agents | Notes |
|---|---|---|---|---|
| **Google** (Workspace or a free account, Cloud, Search Console, YouTube) | Business account on the agents' mailbox; for a company workspace the owner is the first super-admin | Authenticator app or phone prompt (owner's hands when a phone is the factor) | A **service account** key (JSON) for APIs; OAuth client for user-consent flows; share each property (Search Console, calendar, a Drive folder) with the service account's address | Brand channels and some APIs insist on a person-owned account: owner's hands once. Keep API quotas and billing off unless needed |
| **Microsoft** (365, Azure, Graph) | Tenant on the business domain; agents' mailbox as a normal user | Authenticator app; admin accounts always | An **app registration** with named Graph permissions and a client secret or certificate; admin consent is owner's hands | Client secrets expire: put the expiry date in live facts |
| **Stripe** (payments) | Business account, legal owner is a person (identity check, bank details: owner's hands) | Owner's phone for the owner login; agents never get this login | A **restricted key** with only the resources the lane needs; a separate webhook signing secret; test-mode key for builds | Never hand agents a full secret key. Live-mode is switched on by the owner once; refunds and payouts stay with the owner unless you set a written limit |
| **Social** (Instagram, Facebook, TikTok, X, LinkedIn, YouTube) | Business or brand account on the agents' mailbox | Platform 2FA; often a phone number | Mostly **no API for new accounts**: use a scheduling or posting service's API key, or the platform's developer app in dev mode on your own account | Sign-up forms often show captchas or demand a phone: owner's hands. Some platforms need a personal profile as page admin; that is the owner's account, so do it once and write down what it can do |
| **Hosting and DNS** (cloud servers, Cloudflare, registrar) | Account on the business mailbox; registrar owner of record is the business or owner | Authenticator app; hardware key for the registrar if offered | **Scoped API tokens**: DNS-edit on one zone, deploy on one project; an SSH key per host | Domain registration and card are owner's hands. Turn on registrar lock. Never share a global API key |
| **Email sending** (a send-only service) | Business account | Authenticator app | API key limited to sending | Keep cold email on its own lookalike domain, see the email recipe |
| **AI model provider** | Business account, billing on a company card or prepaid | Owner's phone for billing | An API key with a hard monthly cap | The cap is the control. One key per lane, so spend can be traced |

## Where the owner's own hands are unavoidable

- **Money:** adding a card, bank details, top-ups, spend caps, approving a purchase beyond the budget.
- **Identity checks:** government ID, notarized forms (such as a mail-forwarding authorization), business verification, tax forms.
- **2FA on the owner's phone:** an approval prompt, an SMS code, a hardware key.
- **A person's word:** signing, agreeing to terms on behalf of a legal entity, and anything said to a customer in the owner's own voice.
- **Captchas and "are you human" walls** on brand-new accounts that automation cannot pass.
- **Logins that belong to the owner:** the owner's own accounts are not used by agents, even to "just click".

When one of these appears, ask the owner **one thing at a time**, with the exact link and clicks, and finish everything else first. Do not route around a refused permission another way.

## Verification

- [ ] `python3 -I name_check.py map.json --collections agents-core,agents-sales` prints OK.
- [ ] Under the wrapper, its list command (for example `<your-secret-wrapper> --list`) shows names and no values.
- [ ] An agent in lane A cannot see a name that only lane B holds.
- [ ] Deleting a test item removes it from the agents' copy within two sync cycles.
- [ ] Every account in live facts logs in with the agents' mailbox; none with the owner's.

## Failure modes

- **Accounts made on the owner's address.** They cannot be handed over or closed cleanly. Move them to the business mailbox, or recreate.
- **Secrets pasted in chat.** Treat as leaked: rotate at once.
- **One shared key for everything.** A leak costs everything. Split by lane and service.
- **An item left in a collection after the agent left.** Taking it out of one collection may not revoke it if the sync reads the whole organization: remove the map entry and rotate.
- **Expired key or secret** (OAuth client secrets, provider keys): the lane silently fails. Keep expiry dates in live facts and add a cheap check that warns early.
- **Free-tier limits and changed prices:** date every cost claim and re-check on renewal.
- **Vault unreachable:** keep the last copy for a few days, then fail closed. Set the limit on purpose.

## Files

- `name_check.py`: lints the name map (names, denylist, duplicates, pasted values, collection scope).
- `test_recipe.py`: tests. Run `python3 -I test_recipe.py`.
