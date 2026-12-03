# Intake

Setup follows the person. There is no default stack: the answers below set a **profile** (see `profiles/`), and the
profile decides the harness, model provider, memory store, connectors and approval rules. Write the result to
`config/profile.toml` in your repo: the choices and the reasons, never the data itself.

## The nine questions

1. **Who and what.** Is this for a business, a person, or a site? How many people and roles? What are the three to five
   jobs it should do first?
2. **Data.** What kinds of data will the agents touch? Name regulated data on its own: health information, payment
   card data, client legal files, children's data, employee records, financial account data.
3. **Rules you're under.** A health-privacy law, a professional board, a contract with a client, an insurer's
   requirement, or none you know of. Who is your compliance officer or counsel, if any?
4. **Accounts you already have.** Email and calendar, file storage, password manager, model-provider accounts, and any
   signed vendor agreements (for example business associate or data processing agreements).
5. **Where it runs, and which agent.** A cloud server, a machine you own (and its hardware), or a site with poor
   internet? Do you need GPUs? Which agent harnesses and plans do you already pay for or prefer?
6. **Budget.** Monthly, for the model, the server and add-ons. Any spend limit per instance.
7. **Who touches it.** Who approves posts, sends and payments? Who may see what? Are minors involved?
8. **Risk tolerance.** What must never happen (a wrong email to a patient, a post without review)? This sets the
   draft-first and approval rules.

9. **In two weeks.** Ask it last, in these words: **"What do you want it doing for you in two weeks?"** Map the answer to at
   most **two** branches of the guide, say why in one sentence, and ask for a yes. Only then run
   `python3 tools/guide branch <letters> "<why, in their words>"`. A no means ask again, not pick for them.

   | They say something like | Branches |
   |---|---|
   | a business: customers, quotes, mail | D and F, or D and E for a website, or D and G for ordering |
   | making videos or posts, and the computer has an NVIDIA card | B and C |
   | making videos or posts, no such card | C |
   | home and family | H and I |
   | "I like computers", servers | K |
   | nothing that fits | D |

   Then write `config/team.json`: a main chat and one project chat for each job they named (at most 7, usually 2 or 3), and ask only
   what to call the main one. Leave Chrome off: add `"chrome": true` only if they ask for it. `guide/your-team.md` says the rest.

   Show them the file for each branch you picked (the list is in `guide/README.md`, under Branches) and say what it is: short
   lessons, principles and practice, that you read and do together after the whole trunk (0.1 to 4.4). They have no check of their own. Each
   lesson names its own test to look at, and many point to a recipe in `recipes/` they can use straight away.

## The rules files

The same answers fill the blanks in `CLAUDE.md` and `AGENTS.md` (lesson 1.2 copies the templates and checks `CLAUDE.md`). Ask only
about a blank the answers above don't cover, so nobody is interviewed twice.

## Taking them through the guide

When they say "continue the guide": run `python3 tools/guide next`, open the lesson it names, do the part called **Your agent**,
hand them the part called **You** one step at a time, then run the **Check** yourself. If it isn't passed, say what it said and stay
on that lesson. Never edit `guide/progress.md`, never answer an account question for them, and never move on without a pass.

## Compliance wording

We configure. Your compliance officer or counsel decides whether it meets your obligations. Nothing here is a
compliance claim. A profile whose research has not been read by counsel is not ready to use with regulated data.

## What the answers pick

See `profiles/README.md`.
